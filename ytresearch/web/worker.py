"""One durable worker, separate from HTTP. No automatic retry."""
from contextlib import contextmanager
import json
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

# The only run-phase codes shown to the owner; other text is never stored.
STOPS = {"DISK_SPACE_BLOCKED", "LOW_MEMORY_HEADROOM_BLOCKED", "QUOTA_STOPPED_NO_RETRY"}

def stop_code(exc):
    return str(exc) if str(exc) in STOPS else "OPERATION_STOPPED_NO_RETRY"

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
        if out.get("missing_chunks") and stop_reason is None:
            stop_reason = "CHUNK_FAILED_NO_RETRY"  # A reused export may be partial too.
        result = {"export": out, "usage": {"before": before, "after": after,
                  "observed_delta": usage.compare(before, after,
                     same_account_verified=self.cfg.exclusive_account_verified),
                  "program_prompt_attempts": attempts, "program_prompt_frames_written": frames,
                  "provider_model_requests": None, "exact_job_consumption": None},
                  "actual_accuracy_verified": False, "release": "HOLD"}
        self.store.update(key, "PACKAGING", "REVIEW_REQUIRED", result=result,
                          current_chunk=None, attempts=attempts, frames=frames, error=stop_reason)
        # Never retire a reused or incomplete job; the result is durable first.
        planned = len((self.store.get(key)["plan"] or {}).get("indices", ()))
        if self.cfg.low_memory and planned and attempts==frames==planned and stop_reason is None:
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

    def approved(self, job):
        """The newest approval must still match the plan, apart from job state."""
        with self.store.reading() as c:
            row = c.execute("SELECT * FROM approvals WHERE job_id=? ORDER BY id DESC LIMIT 1",
                            (job["id"],)).fetchone()
        indices = json.loads(row["indices"]) if row else []
        if (not row or row["plan_sha256"] != job["plan_sha256"] or row["attempt_limit"] != len(indices)
                or not set(indices) <= set(job["plan"]["indices"])):
            raise ValueError("APPROVAL_MISSING")
        return indices

    def permit(self, current):
        try:
            usage.permit(current, self.cfg.quota_group)
        except Exception:
            raise ValueError("QUOTA_STOPPED_NO_RETRY") from None

    def quota(self, key):
        try:
            current = self.snapshot(key, "BEFORE_CHUNK")
        except Exception:
            raise ValueError("QUOTA_STOPPED_NO_RETRY") from None
        self.permit(current)
        return current

    def prepare(self, job):
        key = job["id"]
        if job["source_kind"] == "LOCAL_MP4":
            prepared = self.engine.prepare_local(job["source_key"].removeprefix("sha256:"))
        else:
            prepared = self.engine.prepare(job["video_id"], job["url"],
                                           stage=lambda name: self.store.stage(key, name))
        if "existing" in prepared:
            ytr, directory = prepared["existing"]
            self.finish(key, "PREPARING", ytr, directory)
            return
        plan = prepared["plan"]
        title = {"title": prepared["title"]} if prepared.get("title") else {}
        self.store.update(key, "PREPARING", "WAITING_APPROVAL", plan=plan,
                          plan_sha256=prepared["plan_sha256"], ytr_job_id=plan["job_id"], **title)

    def run(self, job):
        key, plan, phase = job["id"], job["plan"], "RUNNING_AGY"
        self.cfg.require_live()
        if b.digest(b.json_bytes(plan)) != job["plan_sha256"]:
            raise ValueError("APPROVAL_DIGEST_CHANGED")
        approved = self.approved(job)
        ytr = plan["job_id"]
        captured, failed, uncertain = [], [], False
        # Settle chunks of earlier runs from sealed evidence; never resend one.
        for index, state in self.store.chunks(key).items():
            outcome = "CAPTURED" if state == "CAPTURED" else self.engine.outcome(ytr, index)
            if outcome == "CAPTURED":
                captured.append(index)
                if state != "CAPTURED":
                    self.store.captured(key, index)
            elif outcome == "NOT_STARTED":
                self.store.unreserve(key, index)
            else:
                failed.append(index)
                uncertain = uncertain or outcome != "FAILED"

        def counts():
            return {"attempts": len(self.store.chunks(key)), "frames": len(captured), "current_chunk": None}

        before = stop = None
        for index in approved:
            try:
                # Finish the expensive media check before asking for quota.
                self.engine.check_next(plan, index, captured, failed)
                current = self.quota(key)
            except Exception as exc:
                stop = stop_code(exc)
                break
            before = before or current
            # The submission is recorded BEFORE dispatch, even if it fails.
            self.store.reserve(key, index)
            try:
                self.engine.run(plan, index, captured, failed, quota_guard=lambda: self.permit(current))
                outcome = "CAPTURED"
            except Exception as exc:
                stop = stop_code(exc)
                outcome = self.engine.outcome(ytr, index)
            if outcome == "CAPTURED":
                self.store.captured(key, index)
                captured.append(index)
            elif outcome == "NOT_STARTED":
                self.store.unreserve(key, index)
            elif outcome == "FAILED":
                failed.append(index)
                stop = "CHUNK_FAILED_NO_RETRY"
            else:
                # The child may still be alive: stop the queue for the owner.
                self.store.update(key, phase, "REVIEW_REQUIRED", error="CHUNK_RESULT_UNCERTAIN",
                                  hold=1, **counts())
                return
            self.store.update(key, phase, phase, **counts())
            if stop:
                break
        captured.sort()
        after = None
        if before is not None:
            try:
                after = self.snapshot(key, "AFTER_RUN")
            except Exception:
                pass
        if uncertain and stop in (None, "CHUNK_FAILED_NO_RETRY"):
            stop = "CHUNK_RESULT_UNCERTAIN"  # Its evidence may be read again later.
        elif not stop and failed:
            stop = "CHUNK_FAILED_NO_RETRY"
        elif not stop and self.store.remaining(job):
            stop = "RUN_INCOMPLETE_CAN_CONTINUE"
        packaged = job["result"]["usage"]["program_prompt_frames_written"] if job["result"] else 0
        if not captured or stop and len(captured) <= packaged:
            # Nothing new to package. An earlier export stays as it is.
            self.store.update(key, phase, "REVIEW_REQUIRED", error=stop, **counts())
            return
        self.store.update(key, phase, "EXPORTING", **counts())
        directory = self.engine.export(ytr, captured, failed)
        done = counts()
        self.finish(key, "EXPORTING", ytr, directory, before, after, done["attempts"], done["frames"], stop)

    def once(self):
        job = self.store.claim()
        if not job:
            return False
        try:
            (self.prepare if job["state"] == "PREPARING" else self.run)(job)
        except Exception as exc:
            # Never expose arbitrary exceptions or raw provider stderr.
            current = self.store.get(job["id"])
            state, fields = current["state"], {"error": "OPERATION_STOPPED_NO_RETRY"}
            target = "REVIEW_REQUIRED"
            if state == "PREPARING":
                target = "BLOCKED"
                if isinstance(exc, acquisition.YouTubeInputError) and str(exc) in acquisition.AUTH_ERRORS:
                    fields["error"] = str(exc)
            elif state in ("EXPORTING", "PACKAGING"):
                fields["error"] = "EXPORT_FAILED"
                if not current["plan"]:
                    # Packaging a reused export is local; it may be registered again.
                    target, fields["ytr_job_id"] = "BLOCKED", None
            elif current["current_chunk"] is not None:
                fields["hold"] = 1  # A submission exists without a settled result.
            self.store.update(job["id"], state, target, **fields)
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
