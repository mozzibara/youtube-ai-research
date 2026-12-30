"""One durable worker, separate from HTTP. No automatic retry."""
from contextlib import contextmanager
import os
import time
from .config import load
from .db import Store
from .engine import Engine
from . import archive, usage
from ytresearch import research_batch as b, av_acquire as acquisition

@contextmanager
def worker_lock(data):
    path = b.safe_path(data, "worker.lock")
    with open(path, "a+b") as f:
        f.seek(0, 2)
        if not f.tell():
            f.write(b"0")
            f.flush()
        f.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            yield
        finally:
            if os.name == "nt":
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(f, fcntl.LOCK_UN)

class Worker:
    def __init__(self, cfg, store, engine, query=usage.query):
        self.cfg, self.store, self.engine, self.query = cfg, store, engine, query

    def snapshot(self, key, phase):
        value = self.query(self.cfg)
        self.store.snapshot(key, phase, value)
        return value

    def finish(self, key, state, ytr_key, directory, before=None, after=None,
               attempts=0, frames=0, stop_reason=None):
        self.store.update(key, state, "PACKAGING", ytr_job_id=ytr_key)
        out = archive.package(self.cfg.root, directory, ytr_key, self.cfg.archives)
        result = {"export": out, "usage": {"before": before, "after": after,
                  "observed_delta": usage.compare(before, after,
                     same_account_verified=self.cfg.exclusive_account_verified),
                  "program_prompt_attempts": attempts, "program_prompt_frames_written": frames,
                  "provider_model_requests": None, "exact_job_consumption": None},
                  "actual_accuracy_verified": False, "release": "HOLD"}
        self.store.update(key, "PACKAGING", "REVIEW_REQUIRED", result=result,
                          current_chunk=None, attempts=attempts, frames=frames, error=stop_reason)
        # Never retire a reused or failed job; the result is durable first.
        if self.cfg.low_memory and attempts==frames==1 and stop_reason is None:
            from . import media_retention
            try:
                media_retention.retire(self.cfg,self.store,key,ytr_key,directory,result)
                code="MEDIA_RETIRED_EXPORT_PRESERVED"
            except Exception:
                # A sealed result remains downloadable. Preserve any intent and
                # undeleted bytes; do not retry or mark AGY as unconsumed.
                code="MEDIA_RETIREMENT_REVIEW_REQUIRED"
            with self.store.tx() as conn:
                self.store.event(conn,key,"REVIEW_REQUIRED",code)

    def once(self):
        job = self.store.claim()
        if not job:
            return False
        key, phase = job["id"], job["state"]
        try:
            if phase == "PREPARING":
                prepared = self.engine.prepare(job["video_id"], job["url"])
                if "existing" in prepared:
                    ytr, directory = prepared["existing"]
                    self.finish(key, phase, ytr, directory)
                else:
                    plan = prepared["plan"]
                    self.store.update(key, phase, "WAITING_APPROVAL", plan=plan,
                                      plan_sha256=prepared["plan_sha256"], ytr_job_id=plan["job_id"])
                return True
            self.cfg.require_live()
            plan = job["plan"]
            if b.digest(b.json_bytes(plan)) != job["plan_sha256"]:
                raise ValueError("APPROVAL_DIGEST_CHANGED")
            # Approval record must still exactly match, independent of job state.
            with self.store.tx() as c:
                row = c.execute("SELECT * FROM approvals WHERE job_id=?", (key,)).fetchone()
                import json
                if (not row or row["plan_sha256"] != job["plan_sha256"]
                        or json.loads(row["indices"]) != plan["indices"]
                        or row["attempt_limit"] != len(plan["indices"])):
                    raise ValueError("APPROVAL_MISSING")
            before = None
            completed = []
            attempts = frames = 0
            stop_reason = None
            for index in plan["indices"]:
                # Complete the expensive media/source check before querying quota.
                self.engine.check_next(plan, index, completed)
                try:
                    current = self.snapshot(key, "BEFORE_CHUNK")
                    usage.permit(current, self.cfg.quota_group)
                except Exception:
                    if not completed:
                        raise
                    stop_reason = "QUOTA_STOPPED_NO_RETRY"
                    break
                if before is None:
                    before = current
                # Record a reserved program attempt BEFORE dispatch, even on failure.
                attempts += 1
                self.store.update(key, phase, phase, current_chunk=index, attempts=attempts)
                frames += self.engine.run(plan, index, completed,
                    quota_guard=lambda: usage.permit(current, self.cfg.quota_group))
                completed.append(index)
                self.store.update(key, phase, phase, frames=frames)
            try:
                after = self.snapshot(key, "AFTER_RUN")
            except Exception:
                after = None
            self.store.update(key, phase, "EXPORTING", current_chunk=None)
            directory = self.engine.export(plan["job_id"], completed)
            self.finish(key, "EXPORTING", plan["job_id"], directory, before, after, attempts, frames, stop_reason)
        except Exception as exc:
            # Never expose arbitrary exceptions or raw provider stderr.
            current = self.store.get(key)
            code = (str(exc) if current["state"] == "PREPARING"
                    and isinstance(exc, acquisition.YouTubeInputError)
                    and str(exc) in acquisition.AUTH_ERRORS else "OPERATION_STOPPED_NO_RETRY")
            self.store.update(key, current["state"], "REVIEW_REQUIRED" if current["state"] != "PREPARING"
                              else "BLOCKED", error=code)
        return True

def main():
    cfg = load()
    # Never activate a real worker during offline development.
    cfg.require_live()
    with worker_lock(cfg.data):
        engine = Engine(cfg)
        if cfg.low_memory:
            engine.pin()
        if cfg.youtube_auth_mode == "owner_cookie":
            acquisition.read_service_credential()
        store = Store(cfg.db)
        store.reconcile()
        worker = Worker(cfg, store, engine)
        while True:
            if not worker.once():
                time.sleep(2)

if __name__ == "__main__":
    main()
