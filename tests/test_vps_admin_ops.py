"""Offline operation tests for scripts/ytr-vps-admin.py.

Every external command goes through admin.run, which is replaced by a small
fake systemd/caddy/git boundary. Files live in a temporary directory. Nothing
here contacts a server or a provider.
"""
import contextlib
import hashlib
import importlib.util
import json
import os
from contextlib import closing, redirect_stdout
import io
from pathlib import Path
import re
import shutil
import signal
import sqlite3
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, Mock, patch

from ytresearch.web import worker as web_worker
from ytresearch.web.db import Store

REPO = Path(__file__).resolve().parents[1]


def load_admin():
    spec = importlib.util.spec_from_file_location("ytr_admin_ops_fixture", REPO / "scripts/ytr-vps-admin.py")
    module = importlib.util.module_from_spec(spec)
    # The launcher is Linux-only; no lock is taken by these fixtures.
    with patch.dict(sys.modules, {"fcntl": sys.modules.get("fcntl") or Mock()}):
        spec.loader.exec_module(module)
    return module


admin = load_admin()

ANCHOR = b"    reverse_proxy unix//run/ytr-web.sock {"
# Exactly the form written by ops commit 7d3fe2fe (the server already has it).
FENCED = (b"    @w03_read method GET HEAD\n"
          b"    @w03_write {\n"
          b"        not method GET HEAD\n"
          b"    }\n"
          b"    respond @w03_write 405\n"
          b"    reverse_proxy @w03_read unix//run/ytr-web.sock {")
SECRET = "5" * 64
DOMAIN = "ytr.example.com"
OLD_PIN, OLD_TREE = "a" * 40, "b" * 40
NEW_PIN, NEW_TREE = "c" * 40, "d" * 40
WORKER = "ytr-web-worker.service"
CADDY = "ytr-caddy.service"


def rendered_caddyfile():
    raw = (REPO / "config/ytr.Caddyfile.example").read_bytes().replace(b"\r\n", b"\n")
    for key, value in ((b"DOMAIN", DOMAIN.encode()), (b"OWNER", b"owner"),
                       (b"PASSWORD_HASH", b"$2a$14$" + b"a" * 53),
                       (b"PROXY_SECRET", SECRET.encode()), (b"AUTH_DIRECTIVE", b"basicauth")):
        raw = raw.replace(b"@" + key + b"@", value)
    return raw


def adapted_document(raw):
    """Stand-in for `caddy adapt`: only the routing facts the tool inspects."""
    proxy = {"handle": [{"handler": "reverse_proxy"}]}
    if b"reverse_proxy @w03_read " in raw:
        proxy["match"] = [{"method": ["GET", "HEAD"]}]
    return {"apps": {"http": {"servers": {"srv0": {"routes": [
        {"match": [{"host": [DOMAIN]}], "handle": [{"handler": "subroute", "routes": [proxy]}]}]}}}}}


class Host:
    """Temporary filesystem plus a fake systemd/caddy/git boundary."""

    def __init__(self, case):
        tmp = tempfile.TemporaryDirectory()
        case.addCleanup(tmp.cleanup)
        top = Path(tmp.name).resolve()
        self.top = top
        self.paths = dict(
            ROOT=top / "srv", ETC=top / "etc", APP=top / "srv/app", ENGINE=top / "srv/engine",
            DATA=top / "srv/data", HOME=top / "home", STATE=top / "etc/installation.json",
            CONF=top / "etc/web.toml", REPORT=top / "srv/acceptance", UNIT_DIR=top / "systemd",
            AUTH_DIR=top / "etc/credentials", LOG_DIR=top / "log", FAIL2BAN=top / "fail2ban",
            AUTH_DROP=top / "systemd/ytr-web-worker.service.d/80-ytr-youtube-auth.conf",
            SOCKET_PATH=top / "ytr-web.sock")
        for key in ("ROOT", "ETC", "APP", "ENGINE", "DATA", "HOME", "REPORT", "UNIT_DIR", "FAIL2BAN"):
            self.paths[key].mkdir(parents=True, exist_ok=True)
        (self.paths["FAIL2BAN"] / "filter.d").mkdir()
        (self.paths["FAIL2BAN"] / "jail.d").mkdir()
        self.active, self.enabled = set(), set()
        self.calls, self.faults = [], []
        self.hooks = {}
        for patcher in (patch.multiple(admin, create=True, run=self.run, **self.paths),
                        patch.object(admin.shutil, "chown")):
            patcher.start()
            case.addCleanup(patcher.stop)

    def __getattr__(self, name):
        try:
            return self.__dict__["paths"][name]
        except KeyError:
            raise AttributeError(name)

    # ----- fault injection -----
    def fail(self, text, times=1):
        """Make the next `times` commands containing text fail."""
        self.faults.append([text, times])

    def ran(self, text):
        return [c for c in self.calls if text in " ".join(c)]

    # ----- command boundary -----
    def run(self, *args, capture=False, input_text=None, timeout=None, cwd=None, check=True):
        a = [str(x) for x in args]
        line = " ".join(a)
        self.calls.append(a)
        for fault in self.faults:
            if fault[1] and fault[0] in line:
                fault[1] -= 1
                if check:
                    raise ValueError("COMMAND_FAILED:" + Path(a[0]).name)
                return subprocess.CompletedProcess(a, 1, "", "")
        code, out = self.dispatch(a)
        if check and code:
            raise ValueError("COMMAND_FAILED:" + Path(a[0]).name)
        return subprocess.CompletedProcess(a, code, out, "")

    def dispatch(self, a):
        if a[0] == "systemctl":
            return self.systemctl(a[1:])
        if a[0] == "git":
            return self.git(a[1:])
        if a[:3] == ["runuser", "-u", "caddy"]:
            return self.caddy(a[4:])
        if a[:3] == ["runuser", "-u", "ytr"]:
            rest = a[a.index("-i") + 1:]
            while rest and "=" in rest[0] and not rest[0].startswith("/"):
                rest = rest[1:]
            hook = self.hooks.get("ytr")
            return hook(rest) if hook else (0, "")
        hook = self.hooks.get(a[0])
        return hook(a) if hook else (0, "")

    def systemctl(self, a):
        verb, names = a[0], [x for x in a[1:] if x.endswith((".service", ".socket"))]
        if verb == "is-active":
            return (0 if names[-1] in self.active else 3), ""
        if verb == "stop":
            self.active.difference_update(names)
        elif verb in ("start", "restart"):
            self.active.update(names)
        elif verb == "enable":
            self.enabled.update(names)
            if "--now" in a:
                self.active.update(names)
        elif verb == "disable":
            self.enabled.difference_update(names)
            if "--now" in a:
                self.active.difference_update(names)
        elif verb == "show":
            if "InvocationID" in a:
                return 0, "e" * 32 + "\n"
            if "ActiveState" in a:
                return 0, ("active" if names[-1] in self.active else "inactive") + "\n"
            return 0, "\n"
        return 0, ""

    def caddy(self, a):
        config = Path(a[a.index("--config") + 1])
        if a[1] == "adapt":
            hook = self.hooks.get("adapt")
            return 0, json.dumps((hook or adapted_document)(config.read_bytes()))
        return 0, ""

    def git(self, a):
        hook = self.hooks.get("git")
        return hook(a) if hook else (0, "")


class FencePureTests(unittest.TestCase):
    def test_fence_on_writes_the_server_form_and_is_idempotent(self):
        plain = rendered_caddyfile()
        fenced = admin.fence_on(plain)
        self.assertEqual(fenced, plain.replace(ANCHOR, FENCED))
        self.assertEqual(admin.fence_on(fenced), fenced)

    def test_fence_off_restores_exact_bytes_and_is_idempotent(self):
        plain = rendered_caddyfile()
        self.assertEqual(admin.fence_off(admin.fence_on(plain)), plain)
        self.assertEqual(admin.fence_off(plain), plain)

    def test_unknown_forms_abort_both_directions(self):
        plain = rendered_caddyfile()
        fenced = plain.replace(ANCHOR, FENCED)
        unknown = {
            "no_proxy": plain.replace(ANCHOR, b"    respond 200 {"),
            "two_proxies": plain + ANCHOR + b"\n    }\n",
            "other_status": fenced.replace(b"405", b"403"),
            "partial": plain.replace(ANCHOR, b"    @w03_read method GET HEAD\n" + ANCHOR),
            "fenced_plus_open_proxy": fenced + ANCHOR + b"\n    }\n",
        }
        for name, raw in unknown.items():
            for function in (admin.fence_on, admin.fence_off):
                with self.subTest(name=name, function=function.__name__):
                    with self.assertRaisesRegex(ValueError, "CADDY_FENCE_FORM_UNKNOWN"):
                        function(raw)

    def test_adapted_document_reports_fence_state(self):
        plain = rendered_caddyfile()
        self.assertFalse(admin.adapted_fence(adapted_document(plain)))
        self.assertTrue(admin.adapted_fence(adapted_document(admin.fence_on(plain))))
        wider = adapted_document(admin.fence_on(plain))
        routes = wider["apps"]["http"]["servers"]["srv0"]["routes"][0]["handle"][0]["routes"]
        routes[0]["match"] = [{"method": ["GET", "HEAD", "POST"]}]
        for doc in (wider, {}, {"a": [{"handler": "reverse_proxy"}, {"handler": "reverse_proxy"}]}):
            with self.assertRaisesRegex(ValueError, "CADDY_ADAPT_UNEXPECTED"):
                admin.adapted_fence(doc)

    def test_upload_body_limit_upgrade_is_idempotent(self):
        new = rendered_caddyfile()
        old = new.replace(admin.BODY_NEW, admin.BODY_OLD)
        self.assertNotEqual(old, new)
        self.assertEqual(admin.body_limits(old), new)
        self.assertEqual(admin.body_limits(new), new)
        self.assertEqual(admin.body_limits(admin.fence_on(old)), admin.fence_on(new))
        with self.assertRaisesRegex(ValueError, "CADDY_BODY_LIMIT_FORM_UNKNOWN"):
            admin.body_limits(old.replace(b"64KB", b"1MB"))

    def test_example_limits_upload_route_only(self):
        text = rendered_caddyfile()
        self.assertIn(b"@ytr_upload path /api/v1/uploads\n    request_body @ytr_upload {\n        max_size 2200MB\n", text)
        self.assertIn(b"@ytr_other not path /api/v1/uploads\n    request_body @ytr_other {\n        max_size 64KB\n", text)


class InstallProfileTests(unittest.TestCase):
    def test_proxy_lets_the_product_judge_its_largest_allowed_upload(self):
        # Caddy counts MB as 10**6 bytes. The product allows up to 2048 MiB.
        for text in (rendered_caddyfile(), admin.BODY_NEW):
            limit = int(re.search(rb"max_size (\d+)MB\n", text)[1]) * 10**6
            self.assertGreater(limit, 2048 * 1024**2)

    def test_a_new_low_memory_host_starts_with_the_current_profile(self):
        self.assertEqual(admin.install_profile(True), "low_memory_v2")
        self.assertEqual(admin.install_profile(False), "standard")

    def test_repeated_install_accepts_either_low_memory_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            marker = Path(tmp) / "installation.json"
            marker.write_text("{}")
            for profile, low, same in (("low_memory_v1", True, True), ("low_memory_v2", True, True),
                                       ("standard", False, True), ("low_memory_v2", False, False),
                                       ("standard", True, False)):
                state = {"web_pin": "a" * 40, "web_tree": "b" * 40, "domain": "ytr.example.com",
                         "owner": "owner", "runtime_profile": profile}
                args = SimpleNamespace(low_memory=low, **{k: v for k, v in state.items()
                                                                if k != "runtime_profile"})
                with self.subTest(profile=profile, low=low), patch.object(admin, "STATE", marker), \
                        patch.object(admin, "target"), patch.object(admin, "verify_installed", return_value=state), \
                        redirect_stdout(io.StringIO()) as out:
                    if same:
                        admin.install(args)
                        self.assertIn("BASE_ALREADY_INSTALLED", out.getvalue())
                    else:
                        with self.assertRaisesRegex(ValueError, "EXISTING_INSTALLATION_MISMATCH"):
                            admin.install(args)


class FenceApplyTests(unittest.TestCase):
    def setUp(self):
        self.host = Host(self)
        self.path = self.host.ETC / "Caddyfile"
        self.path.write_bytes(rendered_caddyfile())

    def backups(self):
        return sorted((self.host.ROOT / "backups").glob("Caddyfile-*"))

    def test_apply_validates_adapts_backs_up_replaces_then_restarts(self):
        admin.apply_fence(True)
        self.assertEqual(self.path.read_bytes(), admin.fence_on(rendered_caddyfile()))
        self.assertEqual([p.read_bytes() for p in self.backups()], [rendered_caddyfile()])
        lines = [" ".join(c) for c in self.host.calls]
        order = [next(i for i, line in enumerate(lines) if word in line)
                 for word in ("caddy validate", "caddy adapt", "restart " + CADDY)]
        self.assertEqual(order, sorted(order))
        self.assertFalse((self.host.ETC / "Caddyfile.candidate").exists())

    def test_apply_twice_keeps_one_backup_and_still_restarts(self):
        admin.apply_fence(True)
        admin.apply_fence(True)
        self.assertEqual(len(self.backups()), 1)
        self.assertEqual(len(self.host.ran("restart " + CADDY)), 2)

    def test_rejected_candidate_keeps_the_running_file(self):
        for fault in ("caddy validate", "adapt-mismatch"):
            with self.subTest(fault=fault):
                if fault == "adapt-mismatch":
                    self.host.hooks["adapt"] = lambda raw: adapted_document(b"")
                    code = "CADDY_ADAPT_FENCE_MISMATCH"
                else:
                    self.host.fail(fault)
                    code = "COMMAND_FAILED:runuser"
                with self.assertRaisesRegex(ValueError, code):
                    admin.apply_fence(True)
                self.assertEqual(self.path.read_bytes(), rendered_caddyfile())
                self.assertEqual(self.host.ran("restart " + CADDY), [])
                self.assertFalse((self.host.ETC / "Caddyfile.candidate").exists())

    def test_configure_domain_starts_with_the_fence_on(self):
        self.path.unlink()
        shutil.copytree(REPO / "config", self.host.APP / "config")
        (self.host.ETC / "web.toml").write_text("live_enabled = false\n")
        self.host.hooks["caddy"] = lambda a: (0, "v2.6.2" if a[1] == "version" else "$2a$14$" + "a" * 53)
        records = [(None, None, None, None, ("1.1.1.1", 443))]
        with patch.object(admin, "verify_installed", return_value={"domain": DOMAIN, "owner": "owner"}), \
             patch.object(admin, "confirm"), patch.object(admin.socket, "getaddrinfo", return_value=records), \
             redirect_stdout(io.StringIO()):
            admin.configure(SimpleNamespace(public_ip="1.1.1.1"))
        raw = self.path.read_bytes()
        self.assertTrue(admin.fence_state(raw))
        self.assertIn(CADDY, self.host.active)


CADDY_BINARY = os.environ.get("YTR_TEST_CADDY") or shutil.which("caddy")


@unittest.skipUnless(CADDY_BINARY, "caddy binary not available (set YTR_TEST_CADDY)")
class RealCaddyAdaptTests(unittest.TestCase):
    def adapt(self, raw):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "Caddyfile"
            path.write_bytes(raw)
            cp = subprocess.run([CADDY_BINARY, "adapt", "--config", str(path), "--adapter", "caddyfile"],
                                capture_output=True, text=True, timeout=60, check=True)
        return json.loads(cp.stdout)

    def test_fence_state_as_seen_by_caddy(self):
        plain = rendered_caddyfile()
        self.assertFalse(admin.adapted_fence(self.adapt(plain)))
        self.assertTrue(admin.adapted_fence(self.adapt(admin.fence_on(plain))))

    def test_body_limits_as_seen_by_caddy(self):
        document = json.dumps(self.adapt(rendered_caddyfile()))
        self.assertIn('"max_size": 2200000000', document)
        self.assertIn('"max_size": 64000', document)


JOB_COLUMNS = ("id", "video_id", "url", "state", "created_at", "updated_at", "ytr_job_id", "plan",
               "plan_sha256", "result", "error", "current_chunk", "attempts", "frames")
V2_COLUMNS = ("source_kind", "source_key", "title", "external_stage", "hold")


def make_db(path, rows=(), version=2):
    columns = JOB_COLUMNS + (V2_COLUMNS if version == 2 else ())
    with closing(sqlite3.connect(path)) as db:
        db.execute("CREATE TABLE jobs(" + ",".join(columns) + ")")
        db.execute("CREATE TABLE usage_snapshots(id INTEGER PRIMARY KEY, job_id, phase, captured_at, normalized_json)")
        for index, row in enumerate(rows):
            values = dict(id="job%d" % index, video_id="vid%08d" % index, url="u", state="BLOCKED",
                          created_at="t", updated_at="t", attempts=0, frames=0)
            if version == 2:
                values.update(source_kind="YOUTUBE", external_stage="NONE", hold=0)
            values.update(row)
            db.execute("INSERT INTO jobs(%s) VALUES(%s)" % (",".join(values), ",".join("?" * len(values))),
                       list(values.values()))
        db.execute("PRAGMA user_version = %d" % version)
        db.commit()


VIDEO = "abcdefghijk"
QUOTA = {"buckets": [{"group": "g", "window": w, "remaining_fraction": 0.5, "reset_time": "t"}
                     for w in ("weekly", "5h")]}


# Windows has no SIGHUP; Ubuntu CI delivers the real one.
HANGUP = getattr(signal, "SIGHUP", signal.SIGTERM)


class InstalledCase(unittest.TestCase):
    """An installed low-memory host that is Live OFF with the fence on."""

    profile = "low_memory_v2"

    def setUp(self):
        # Turning off ignores these signals until the process ends.
        for number in (*admin.SIGNALS, signal.SIGINT):
            self.addCleanup(signal.signal, number, signal.getsignal(number))
        self.host = host = Host(self)
        self.confirmed = []
        self.state = {"schema": "ytr_vps_install_v1", "web_pin": OLD_PIN, "web_tree": OLD_TREE,
                      "domain": DOMAIN, "owner": "owner", "runtime_profile": self.profile,
                      "ci_run": "1", "base_web_installed": True}
        (host.ETC / "installation.json").write_text(json.dumps(self.state))
        self.config = {"data": str(host.DATA), "engine": str(host.ENGINE), "python": "/srv/py",
                       "agy": "/srv/agy", "owner": "owner", "origin": "https://" + DOMAIN,
                       "access_mode": "public_domain", "live_enabled": False, "gate0_accepted": False,
                       "paid_credits_off_verified": False, "exclusive_account_verified": False,
                       "quota_group": "", "max_attempts": 1, "max_duration_s": 300, "queue_limit": 1,
                       "acceptance_video_id": "", "runtime_profile": self.profile,
                       "media_retention": "export_only", "engine_pin": OLD_PIN, "engine_tree": OLD_TREE}
        self.write_config(self.config)
        (host.ETC / "Caddyfile").write_bytes(admin.fence_on(rendered_caddyfile()))
        (host.ETC / "proxy.env").write_text("YTR_PROXY_SECRET=" + SECRET + "\n")
        make_db(host.DATA / "web.sqlite3")
        (host.REPORT / "preflight.json").write_text(json.dumps(dict(
            self.state, low_memory_offline_attested=True)))
        host.active.update(("ytr-web.socket", "ytr-web.service", CADDY))
        roomy = {"available_bytes": 1024**3, "swap_free_bytes": 2 * 1024**3, "disk_free_bytes": 100 * 1024**3}
        for name, value in (("verify_installed", lambda: json.loads(admin.STATE.read_text())),
                            ("target", lambda low=False: dict(roomy)), ("resources", lambda: dict(roomy)),
                            ("quota", lambda: QUOTA), ("confirm", self.confirmed.append),
                            ("memory_sample", lambda: {})):
            patcher = patch.object(admin, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.output = io.StringIO()
        capture = redirect_stdout(self.output)
        capture.__enter__()
        self.addCleanup(capture.__exit__, None, None, None)

    def write_config(self, values):
        (self.host.ETC / "web.toml").write_text(
            "".join(k + " = " + json.dumps(v) + "\n" for k, v in values.items()))

    def set_rows(self, rows, version=2):
        (self.host.DATA / "web.sqlite3").unlink()
        make_db(self.host.DATA / "web.sqlite3", rows, version)

    def hang_up_at(self, text, times=1):
        """Deliver a real signal to this process while a command is running."""
        for number in admin.SIGNALS:
            signal.signal(number, signal.SIG_DFL)
        admin.handle_signals()
        real, left = self.host.dispatch, [times]

        def dispatch(a):
            answer = real(a)
            if left[0] and text in " ".join(a):
                left[0] -= 1
                signal.raise_signal(HANGUP)
            return answer

        self.host.dispatch = dispatch

    def caddyfile(self):
        return (self.host.ETC / "Caddyfile").read_bytes()

    def assert_live_off(self):
        self.assertFalse(admin.cfg()["live_enabled"])
        self.assertNotIn(WORKER, self.host.active)
        self.assertNotIn(WORKER, self.host.enabled)
        self.assertTrue(admin.fence_state(self.caddyfile()))
        self.assertIn(CADDY, self.host.active)
        self.assertIn("ytr-web.socket", self.host.active)

    def args(self, **extra):
        values = dict(production=False, video_id=VIDEO, quota_group="g", max_chunks=1,
                      interrupt_active=False)
        values.update(extra)
        return SimpleNamespace(**values)


class ActivationTests(InstalledCase):
    def test_acceptance_opens_the_fence_last_with_bounded_chunks(self):
        admin.activate(self.args(max_chunks=3))
        c = admin.cfg()
        self.assertEqual((c["live_enabled"], c["max_attempts"], c["max_duration_s"], c["queue_limit"],
                          c["acceptance_video_id"]), (True, 3, 900, 1, VIDEO))
        self.assertFalse(admin.fence_state(self.caddyfile()))
        self.assertIn(WORKER, self.host.active)
        lines = [" ".join(x) for x in self.host.calls]
        worker = next(i for i, line in enumerate(lines) if "enable --now " + WORKER in line)
        opened = max(i for i, line in enumerate(lines) if "restart " + CADDY in line)
        self.assertLess(worker, opened)
        slot = json.loads((self.host.REPORT / "activation.json").read_text())
        self.assertEqual(slot["max_program_attempts"], 3)

    def test_production_v2_limits(self):
        (self.host.REPORT / "operation.json").write_text(json.dumps(
            {"web_pin": OLD_PIN, "operational_acceptance": True}))
        admin.activate(self.args(production=True, video_id=None))
        c = admin.cfg()
        self.assertEqual((c["max_attempts"], c["max_duration_s"], c["queue_limit"], c["source_limit_mib"],
                          c["acceptance_video_id"]), (6, 1800, 10, 1024, ""))

    def test_max_chunks_bounds_are_checked_before_any_change(self):
        for chunks in (0, 7):
            with self.assertRaisesRegex(ValueError, "INVALID_MAX_CHUNKS"):
                admin.activate(self.args(max_chunks=chunks))
        self.assertEqual(self.host.ran("systemctl stop"), [])
        self.assertFalse((self.host.REPORT / "activation.json").exists())

    def test_v1_allows_only_one_chunk(self):
        self.state["runtime_profile"] = "low_memory_v1"
        (self.host.ETC / "installation.json").write_text(json.dumps(self.state))
        with self.assertRaisesRegex(ValueError, "MAX_CHUNKS_REQUIRES_LOW_MEMORY_V2"):
            admin.activate(self.args(max_chunks=2))

    def test_v2_headroom_floor(self):
        with patch.object(admin, "target", return_value={"available_bytes": 256 * 1024**2 - 1,
                                                        "swap_free_bytes": 1024**3}):
            with self.assertRaisesRegex(ValueError, "LOW_MEMORY_HEADROOM_BLOCKED"):
                admin.activate(self.args())

    def test_v2_hold_flag_and_legacy_conditions_block(self):
        cases = [(2, {"state": "REVIEW_REQUIRED", "hold": 1}), (2, {"state": "WAITING_APPROVAL"}),
                 (1, {"state": "REVIEW_REQUIRED", "error": "INTERRUPTED_NO_REPLAY"}),
                 (1, {"state": "REVIEW_REQUIRED", "error": "OPERATION_STOPPED_NO_RETRY", "attempts": 1})]
        for version, row in cases:
            with self.subTest(row=row):
                self.set_rows([row], version)
                with self.assertRaisesRegex(ValueError, "QUEUE_OR_HOLD_PRESENT"):
                    admin.activate(self.args())
        # In version 2 the flag decides, not the old error text.
        self.set_rows([{"state": "REVIEW_REQUIRED", "error": "INTERRUPTED_NO_REPLAY", "hold": 0}])
        admin.activate(self.args())
        self.assertTrue(admin.cfg()["live_enabled"])

    def test_any_failed_step_returns_to_live_off(self):
        for fault, code in (("stop ytr-caddy", "COMMAND_FAILED:systemctl"),
                            ("start ytr-web.socket", "COMMAND_FAILED:systemctl"),
                            ("enable --now " + WORKER, "COMMAND_FAILED:systemctl"),
                            ("show -p InvocationID", "COMMAND_FAILED:systemctl"),
                            ("caddy validate", "COMMAND_FAILED:runuser"),
                            ("restart " + CADDY, "COMMAND_FAILED:systemctl")):
            with self.subTest(fault=fault):
                self.host.fail(fault)
                with self.assertRaisesRegex(ValueError, code):
                    admin.activate(self.args())
                self.assert_live_off()
                # No submission was possible, so the single slot is released.
                self.assertFalse((self.host.REPORT / "activation.json").exists())
                self.assertFalse((self.host.REPORT / "activation-runtime.json").exists()
                                 and fault == "start ytr-web.socket")
                (self.host.REPORT / "activation-runtime.json").unlink(missing_ok=True)

    def test_the_slot_is_used_only_by_an_agy_submission(self):
        admin.activate(self.args())
        admin.deactivate(self.args())
        admin.activate(self.args())  # Nothing was submitted in between.
        admin.deactivate(self.args())
        other = self.args(video_id="ABCDEFGHIJK")
        self.set_rows([{"video_id": VIDEO, "state": "BLOCKED", "external_stage": "METADATA_REQUESTED"}])
        with self.assertRaisesRegex(ValueError, "NEW_ACCEPTANCE_VIDEO_REQUIRED"):
            admin.activate(self.args())
        admin.activate(other)
        self.assertEqual(json.loads((self.host.REPORT / "activation.json").read_text())["video_id"], "ABCDEFGHIJK")
        self.assertEqual(len(list(self.host.REPORT.glob("failed-*-activation.json"))), 2)
        admin.deactivate(self.args())
        for row in ({"external_stage": "AGY_SUBMITTED"}, {"external_stage": "UNKNOWN"},
                    {"external_stage": "DOWNLOAD_REQUESTED", "attempts": 1}):
            with self.subTest(row=row):
                self.set_rows([dict(row, video_id="ABCDEFGHIJK", state="REVIEW_REQUIRED")])
                with self.assertRaisesRegex(ValueError, "ACCEPTANCE_SLOT_ALREADY_ISSUED"):
                    admin.activate(self.args())
                self.assertTrue((self.host.REPORT / "activation.json").exists())

    def test_failed_config_write_and_interrupt_return_to_live_off(self):
        real = admin.set_cfg
        for error in (OSError("disk"), KeyboardInterrupt()):
            with self.subTest(error=type(error).__name__):
                calls = []

                def flaky(values):
                    calls.append(values)
                    if len(calls) == 1:
                        real(values)
                        raise error
                    real(values)

                with patch.object(admin, "set_cfg", flaky), self.assertRaises(type(error)):
                    admin.activate(self.args())
                self.assert_live_off()

    def test_unrecoverable_fence_closes_ingress_and_is_reported_separately(self):
        self.host.fail("restart " + CADDY, times=99)
        with self.assertRaisesRegex(ValueError, "^LIVE_OFF_RECOVERY_FAILED:FENCE$"):
            admin.activate(self.args())
        self.assertFalse(admin.cfg()["live_enabled"])
        self.assertNotIn(WORKER, self.host.active)
        self.assertNotIn(CADDY, self.host.active)
        self.assertNotIn("ytr-web.socket", self.host.active)

    def test_unstoppable_worker_is_reported_separately(self):
        self.host.fail("show -p InvocationID")
        self.host.fail("disable --now " + WORKER, times=99)
        with self.assertRaisesRegex(ValueError, "^LIVE_OFF_RECOVERY_FAILED:WORKER"):
            admin.activate(self.args())
        self.assertFalse(admin.cfg()["live_enabled"])
        self.assertNotIn(CADDY, self.host.active)


class DeactivateAndServiceTests(InstalledCase):
    def go_live(self):
        admin.activate(self.args())
        self.assertTrue(admin.cfg()["live_enabled"])

    def test_deactivate(self):
        self.go_live()
        admin.deactivate(self.args())
        self.assert_live_off()
        self.assertNotIn("INTERRUPT-ACTIVE-JOB", self.confirmed)

    def test_deactivate_refuses_active_job_without_flag_and_phrase(self):
        self.go_live()
        self.set_rows([{"state": "RUNNING_AGY", "attempts": 1}])
        with self.assertRaisesRegex(ValueError, "ACTIVE_JOB_PRESENT"):
            admin.deactivate(self.args())
        self.assertIn(WORKER, self.host.active)
        with patch.object(admin, "confirm", side_effect=ValueError("OWNER_CANCELLED")):
            with self.assertRaisesRegex(ValueError, "OWNER_CANCELLED"):
                admin.deactivate(self.args(interrupt_active=True))
        self.assertIn(WORKER, self.host.active)
        admin.deactivate(self.args(interrupt_active=True))
        self.assertIn("INTERRUPT-ACTIVE-JOB", self.confirmed)
        self.assert_live_off()

    def test_services_stop_and_start(self):
        admin.services_stop()
        self.assertEqual(self.host.active, set())
        (self.host.ETC / "Caddyfile").write_bytes(rendered_caddyfile())
        admin.services_start()
        self.assert_live_off()

    def test_services_refuse_while_live(self):
        self.go_live()
        for function in (admin.services_stop, admin.services_start):
            with self.assertRaisesRegex(ValueError, "REQUIRES_LIVE_OFF"):
                function()
        self.assertIn(WORKER, self.host.active)

    def test_credential_admin_accepts_v2(self):
        self.set_rows([{"state": "REVIEW_REQUIRED", "hold": 1}])
        admin.services_stop()
        with self.assertRaisesRegex(ValueError, "AUTH_QUEUE_OR_UNCERTAIN_HOLD"):
            admin.credential_admin("init")


class SettleJobsTests(InstalledCase):
    """The real queue behind the fence, closed by the owner without the Web."""

    PLAN = {"indices": [0, 1, 2], "duration_ms": 900000}

    def setUp(self):
        super().setUp()
        self.path = self.host.DATA / "web.sqlite3"
        self.path.unlink()
        self.store = Store(self.path)
        self.host.hooks["ytr"] = self.python

    def python(self, args):
        cfg = SimpleNamespace(data=self.host.DATA, db=self.path)
        with patch.object(web_worker, "load", return_value=cfg):
            exec(args[args.index("-c") + 1], {})
        return 0, ""

    def job(self, state):
        key = self.store.submit("Tst00000001", "https://youtu.be/Tst00000001", 10)[0]["id"]
        if state == "QUEUED_PREPARE":
            return key
        self.store.claim()
        if state == "PREPARING":
            return key
        self.store.stage(key, "DOWNLOAD_REQUESTED")
        self.store.update(key, "PREPARING", "WAITING_APPROVAL", plan=self.PLAN, plan_sha256="p", ytr_job_id="K")
        if state == "WAITING_APPROVAL":
            return key
        self.store.approve(key, "p", [0, 1, 2], 3)
        self.store.claim()
        self.store.reserve(key, 0)
        self.store.captured(key, 0)
        self.store.reserve(key, 1)
        if state == "HOLD":
            self.store.reconcile()
        return key

    def test_every_open_state_can_be_closed_while_the_fence_stays_on(self):
        for state, end in (("QUEUED_PREPARE", "CANCELLED"), ("PREPARING", "BLOCKED"),
                           ("WAITING_APPROVAL", "CANCELLED"), ("RUNNING_AGY", "REVIEW_REQUIRED"),
                           ("HOLD", "REVIEW_REQUIRED")):
            with self.subTest(state=state):
                self.doCleanups()
                self.setUp()
                admin.activate(self.args())
                key = self.job(state)
                admin.deactivate(self.args(interrupt_active=True))
                with self.assertRaisesRegex(ValueError, "QUEUE_OR_HOLD_PRESENT"):
                    admin.activate(self.args())
                chunks = self.store.chunks(key)
                admin.settle_jobs()
                self.assertIn("CANCEL-OPEN-JOBS-AND-RELEASE-HOLDS", self.confirmed)
                self.assert_live_off()
                row = self.store.get(key)
                self.assertEqual((row["state"], row["hold"]), (end, 0))
                self.assertEqual(self.store.chunks(key), chunks)
                admin.activate(self.args())
                self.assertTrue(admin.cfg()["live_enabled"])

    def test_refuses_while_live_or_without_the_phrase(self):
        key = self.job("WAITING_APPROVAL")
        with patch.object(admin, "confirm", side_effect=ValueError("OWNER_CANCELLED")):
            with self.assertRaisesRegex(ValueError, "OWNER_CANCELLED"):
                admin.settle_jobs()
        self.write_config(dict(self.config, live_enabled=True))
        with self.assertRaisesRegex(ValueError, "SETTLE_REQUIRES_LIVE_OFF"):
            admin.settle_jobs()
        self.assertEqual(self.store.get(key)["state"], "WAITING_APPROVAL")
        self.assertEqual(self.host.ran("runuser -u ytr"), [])

    def test_nothing_open_changes_nothing(self):
        admin.settle_jobs()
        self.assertEqual(self.confirmed, [])
        self.assertEqual(self.host.ran("runuser -u ytr"), [])

    def test_a_running_worker_process_is_not_overtaken(self):
        key = self.job("RUNNING_AGY")
        with web_worker.worker_lock(self.host.DATA), self.assertRaises(OSError):
            admin.settle_jobs()
        self.assertEqual(self.store.get(key)["state"], "RUNNING_AGY")


class AcceptTests(InstalledCase):
    ZIP = b"zip-bytes"

    def prepare(self, chunks=3, attempts=3, frames=3):
        admin.activate(self.args(max_chunks=3))
        export = {"integrity_verified": True, "zip_sha256": hashlib.sha256(self.ZIP).hexdigest(),
                  "size_bytes": len(self.ZIP)}
        self.result = {"export": export, "usage": {"before": {"a": 1}, "after": {"a": 1}}}
        self.set_rows([{"video_id": VIDEO, "state": "REVIEW_REQUIRED", "attempts": attempts, "frames": frames,
                        "ytr_job_id": "f" * 64, "plan": json.dumps({"indices": list(range(chunks))}),
                        "result": json.dumps(self.result)}])
        work = self.host.DATA / "local/av-manual" / ("f" * 64)
        work.mkdir(parents=True)
        (work / "retention-result.json").write_text('{"status": "MEDIA_RETIRED_EXPORT_PRESERVED"}')
        sample = {WORKER: {"memory.events": "oom 0\noom_kill 0", "memory.peak": "1", "memory.swap.current": "0"}}
        response = Mock(status=200)
        response.read.side_effect = [self.ZIP, b""]
        for name, value in (("auth", lambda: {}), ("memory_sample", lambda: sample),
                            ("request", lambda *a, **k: json.dumps(self.result).encode()),
                            ("https", lambda *a, **k: (Mock(), response))):
            patcher = patch.object(admin, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_planned_chunk_count_is_accepted_and_ends_live_off(self):
        self.prepare()
        admin.accept()
        self.assert_live_off()
        operation = json.loads((self.host.REPORT / "operation.json").read_text())
        self.assertEqual(operation["program_attempts"], 3)

    def test_acceptance_survives_a_failed_live_off(self):
        self.prepare()
        self.host.fail("restart " + CADDY)
        with self.assertRaisesRegex(ValueError, "^LIVE_OFF_RECOVERY_FAILED:FENCE$"):
            admin.accept()
        self.assertFalse(admin.cfg()["live_enabled"])
        self.assertTrue((self.host.REPORT / "operation.json").exists())
        admin.deactivate(self.args())
        self.assert_live_off()
        admin.activate(self.args(production=True, video_id=None))
        self.assertTrue(admin.cfg()["live_enabled"])

    def test_counts_must_equal_the_plan(self):
        for attempts, frames in ((2, 3), (3, 2), (4, 4)):
            with self.subTest(attempts=attempts, frames=frames):
                self.host.REPORT.joinpath("activation.json").unlink(missing_ok=True)
                self.host.REPORT.joinpath("activation-runtime.json").unlink(missing_ok=True)
                self.write_config(self.config)
                (self.host.ETC / "Caddyfile").write_bytes(admin.fence_on(rendered_caddyfile()))
                self.host.active.discard(WORKER)
                shutil.rmtree(self.host.DATA / "local", ignore_errors=True)
                self.set_rows([])
                self.prepare(attempts=attempts, frames=frames)
                with self.assertRaisesRegex(ValueError, "BOUNDED_RESULT_NOT_READY"):
                    admin.accept()
                self.assertFalse((self.host.REPORT / "operation.json").exists())


class ReadinessTests(InstalledCase):
    OWNER_ITEMS = ("usage_current", "paid_credits_off", "exclusive_account", "agy_login", "youtube_access")

    def setUp(self):
        super().setUp()
        for name in ("quota", "confirm", "set_cfg", "apply_fence"):
            patcher = patch.object(admin, name, side_effect=AssertionError(name))
            patcher.start()
            self.addCleanup(patcher.stop)

    def report(self):
        self.output.seek(0)
        self.output.truncate()
        admin.readiness()
        return json.loads(self.output.getvalue())

    def tree(self):
        return {str(p): p.read_bytes() for p in self.host.top.rglob("*") if p.is_file()}

    def test_healthy_host_is_reported_read_only(self):
        with closing(sqlite3.connect(self.host.DATA / "web.sqlite3")) as db:
            db.execute("INSERT INTO usage_snapshots(job_id,phase,captured_at,normalized_json) "
                       "VALUES('j','before','2026-12-30T01:02:03Z','{}')")
            db.commit()
        before = self.tree()
        report = self.report()
        checks = report["checks"]
        for name in self.OWNER_ITEMS:
            self.assertEqual(checks.pop(name), "UNVERIFIED", name)
        self.assertEqual(checks, dict.fromkeys(
            ("pin_tree", "live_off", "worker_stopped", "services", "fence", "db_integrity", "db_version",
             "queue", "disk", "memory", "credentials", "preflight"), "PASS"))
        self.assertEqual(report["observed"]["last_usage_observation"], "2026-12-30T01:02:03Z")
        self.assertEqual(report["observed"]["db_user_version"], 2)
        self.assertEqual(self.tree(), before)
        self.assertEqual({tuple(c[:2]) for c in self.host.calls}, {("systemctl", "is-active")})
        self.assertNotIn(SECRET, self.output.getvalue())

    def test_every_failure_is_reported_together(self):
        self.write_config(dict(self.config, live_enabled=True, youtube_auth_mode="owner_cookie"))
        (self.host.ETC / "Caddyfile").write_bytes(rendered_caddyfile())
        self.host.active = {WORKER}
        self.set_rows([{"state": "REVIEW_REQUIRED", "hold": 1}])
        (self.host.REPORT / "preflight.json").write_text(json.dumps(dict(self.state, web_pin="0" * 40)))
        low = {"available_bytes": 256 * 1024**2 - 1, "swap_free_bytes": 1024**3,
               "disk_free_bytes": 23 * 1024**3 - 1}
        with patch.object(admin, "resources", return_value=low), \
                patch.object(admin, "verify_installed", side_effect=ValueError("PIN_OR_TREE_CHANGED")):
            checks = self.report()["checks"]
        for name in ("pin_tree", "live_off", "worker_stopped", "services", "fence", "queue", "disk",
                     "memory", "credentials", "preflight"):
            self.assertEqual(checks[name], "FAIL", name)
        self.assertEqual(checks["db_integrity"], "PASS")

    def test_disk_floor_follows_the_source_limit(self):
        # 20 GiB + 2 * 1024 MiB + 1 GiB
        with patch.object(admin, "resources", return_value={"disk_free_bytes": 23 * 1024**3}):
            self.assertEqual(self.report()["checks"]["disk"], "PASS")
            self.write_config(dict(self.config, source_limit_mib=2048))
            self.assertEqual(self.report()["checks"]["disk"], "FAIL")

    def test_damaged_host_still_produces_the_whole_report(self):
        (self.host.ETC / "installation.json").unlink()
        (self.host.ETC / "web.toml").unlink()
        (self.host.DATA / "web.sqlite3").write_bytes(b"not a database" * 100)
        checks = self.report()["checks"]
        self.assertEqual(len(checks), 17)
        for name in ("live_off", "db_integrity", "db_version", "queue", "preflight"):
            self.assertEqual(checks[name], "FAIL", name)

    def test_command_line_skips_the_resource_floor(self):
        with patch.object(admin.os, "geteuid", return_value=0, create=True), \
                patch.object(admin, "target", side_effect=AssertionError("target")):
            # main() pins PATH for the server; keep that out of later tests.
            with patch.dict(os.environ):
                admin.main(["--readiness"])
        self.assertIn("checks", json.loads(self.output.getvalue()))


class VerifyTests(InstalledCase):
    MB = 1_000_000

    @staticmethod
    def digest(block, count):
        h = hashlib.sha256()
        for _ in range(count):
            h.update(block)
        return h.hexdigest()

    def setUp(self):
        super().setUp()
        self.requests, self.sent = [], []
        self.socket_replies = {}
        self.results = {}
        rows = []
        for job, key, block, count in (("small", "1" * 64, b"s" * self.MB, 100),
                                       ("big", "2" * 64, b"b" * self.MB, 101)):
            export = {"zip_sha256": self.digest(block, count), "size_bytes": count * self.MB}
            self.results[job] = ({"export": export}, [block] * count)
            rows.append({"id": job, "ytr_job_id": key, "result": json.dumps({"export": export})})
        self.set_rows(rows + [{"id": "empty", "ytr_job_id": "3" * 64}])
        self.write_measurement()
        self.host.hooks["fail2ban-regex"] = lambda a: (0, "Lines: 3 lines, 0 ignored, 1 matched, 2 missed")

        def forbidden(args):
            raise AssertionError("the Worker path must not run for a job already in the DB")

        self.host.hooks["ytr"] = forbidden
        for name, value in (("auth", lambda: {"Authorization": "Basic x"}), ("request", self.request),
                            ("https", self.https)):
            patcher = patch.object(admin, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        case = self

        class FakeSocket:
            def __init__(self, *args):
                self.data = b""

            def settimeout(self, value):
                pass

            def connect(self, path):
                assert path == str(case.host.SOCKET_PATH)

            def sendall(self, data):
                case.sent.append(data)
                self.data += data

            def recv(self, size):
                post = self.data.startswith(b"POST ")
                status, body = case.socket_replies.get(
                    post, (403, b'{"detail":{"code":"%s"}}' % (b"CSRF_REJECTED" if post else b"ACCESS_DENIED")))
                reply, self.data = b"HTTP/1.1 %d X\r\nConnection: close\r\n\r\n%s" % (status, body), b""
                if getattr(self, "done", False):
                    return b""
                self.done = True
                return reply

            def close(self):
                pass

        for patcher in (patch.object(admin.socket, "socket", FakeSocket),
                        patch.object(admin.socket, "AF_UNIX", 1, create=True)):
            patcher.start()
            self.addCleanup(patcher.stop)

    def write_measurement(self, **changes):
        report = {"web_pin": OLD_PIN, "web_tree": OLD_TREE, "measurement": {"status": "PASS"},
                  "cgroup": {"memory.events": "high 0\noom 0\noom_kill 0"}}
        report.update(changes)
        (self.host.REPORT / "resource.json").write_text(json.dumps(report))

    def request(self, path, expected, headers=None, method="GET", body=None):
        self.requests.append((method, path, expected))
        if path == "/api/v1/health":
            return b'{"live_config_enabled": false}'
        if path.endswith("/result"):
            return json.dumps(self.results[path.split("/")[-2]][0]).encode()
        return b""

    def https(self, path, method="GET", headers=None, body=None):
        response = Mock(status=200)
        response.read.side_effect = [*self.results[path.split("/")[-2]][1], b""]
        return Mock(), response

    def saved(self):
        return json.loads((self.host.REPORT / "preflight.json").read_text())

    def test_fenced_host_uses_405_outside_and_csrf_on_the_socket(self):
        admin.verify(SimpleNamespace(reuse_job=None))
        self.assertIn(("POST", "/api/v1/jobs", 405), self.requests)
        post = next(x for x in self.sent if x.startswith(b"POST "))
        for header in (b"X-YTR-Proxy-Secret: " + SECRET.encode(), b"Host: " + DOMAIN.encode(),
                       b"Origin: https://invalid.example.com", b"X-YTR-Action: 1"):
            self.assertIn(header, post)
        unsigned = next(x for x in self.sent if x.startswith(b"GET "))
        self.assertNotIn(SECRET.encode(), unsigned)
        self.assertNotIn(SECRET, self.output.getvalue())
        self.assertNotIn(SECRET, (self.host.REPORT / "preflight.json").read_text())
        # Largest export wins without any new submission.
        self.assertIn(("GET", "/api/v1/jobs/big/result", 200), self.requests)
        self.assertEqual(self.saved()["existing_zip_sha256"], self.results["big"][0]["export"]["zip_sha256"])
        self.assertIn("LOW-MEMORY-OFFLINE-QUALITY-AND-RESOURCES-VERIFIED", self.confirmed)

    def test_open_ingress_keeps_the_external_csrf_check(self):
        (self.host.ETC / "Caddyfile").write_bytes(rendered_caddyfile())
        admin.verify(SimpleNamespace(reuse_job=None))
        self.assertIn(("POST", "/api/v1/jobs", 403), self.requests)
        self.assertFalse([x for x in self.sent if x.startswith(b"POST ")])

    def test_socket_must_reject_for_the_csrf_reason(self):
        before = self.saved()
        for reply in ((200, b"{}"), (403, b'{"detail":{"code":"ACCESS_DENIED"}}')):
            with self.subTest(reply=reply[0]):
                self.socket_replies[True] = reply
                with self.assertRaisesRegex(ValueError, "CSRF_CHECK_FAILED"):
                    admin.verify(SimpleNamespace(reuse_job=None))
        self.assertEqual(self.saved(), before)

    def test_low_memory_needs_a_matching_measurement(self):
        before = self.saved()
        cases = [dict(web_pin="0" * 40), dict(measurement={"status": "FAILED"}),
                 dict(cgroup={"memory.events": "oom_kill 1"}), dict(cgroup={}), None]
        for case in cases:
            with self.subTest(case=case):
                if case is None:
                    (self.host.REPORT / "resource.json").unlink()
                else:
                    self.write_measurement(**case)
                with self.assertRaisesRegex(ValueError, "RESOURCE_MEASUREMENT_REQUIRED"):
                    admin.verify(SimpleNamespace(reuse_job=None))
        self.assertEqual(self.saved(), before)
        self.assertNotIn("LOW-MEMORY-OFFLINE-QUALITY-AND-RESOURCES-VERIFIED", self.confirmed)

    def test_small_export_is_still_refused(self):
        export = {"zip_sha256": hashlib.sha256(b"x").hexdigest(), "size_bytes": 99_999_999}
        self.results["only"] = ({"export": export}, [b"x"])
        self.set_rows([{"id": "only", "ytr_job_id": "4" * 64, "result": json.dumps({"export": export})}])
        with self.assertRaisesRegex(ValueError, "LARGE_EXPORT_REQUIRED"):
            admin.verify(SimpleNamespace(reuse_job=None))

    def test_no_stored_export(self):
        self.set_rows([])
        with self.assertRaisesRegex(ValueError, "EXISTING_JOB_REQUIRED"):
            admin.verify(SimpleNamespace(reuse_job=None))


NEW_PIN, NEW_TREE = "c" * 40, "d" * 40
REQUIREMENT_FILES = ("requirements-multimodal.txt", "requirements-web.txt")


class UpgradeTests(InstalledCase):
    profile = "low_memory_v1"

    def setUp(self):
        super().setUp()
        host = self.host
        self.config.pop("source_limit_mib", None)
        self.heads = {str(host.APP): OLD_PIN, str(host.ENGINE): OLD_PIN}
        self.dirty_source = False
        self.render("old")
        for name in admin.UNITS:
            (host.UNIT_DIR / name).parent.mkdir(parents=True, exist_ok=True)
            (host.UNIT_DIR / name).write_text("old unit " + name)
        # The installed server still has the single 64KB limit.
        installed = admin.fence_on(rendered_caddyfile()).replace(admin.BODY_NEW, admin.BODY_OLD)
        (host.ETC / "Caddyfile").write_bytes(installed)
        self.set_rows([{"state": "REVIEW_REQUIRED", "result": "{}"}], version=1)
        self.research = {}
        for folder in ("source", "local", "archives"):
            path = host.DATA / folder / "keep.bin"
            path.parent.mkdir()
            path.write_bytes(folder.encode())
            self.research[path] = folder.encode()
        (host.REPORT / "operation.json").write_text('{"old": true}')
        self.reports = self.report_files()
        host.hooks["git"] = self.git
        host.hooks["ytr"] = self.migrate
        self.migration_fails = False
        self.indexed = []
        for name, value in (("ci_acceptance", lambda a: None),
                            ("engine_index", lambda **k: self.indexed.append(k)),
                            ("verify_installed", lambda launcher=True: json.loads(admin.STATE.read_text()))):
            patcher = patch.object(admin, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    # ----- fakes -----
    def render(self, label):
        for name in admin.UNITS:
            (self.host.APP / "scripts").mkdir(exist_ok=True)
            (self.host.APP / "scripts" / name).write_text(label + " unit " + name)
        for name in REQUIREMENT_FILES:
            (self.host.APP / name).write_text(label + " " + name)

    def git(self, a):
        path = a[a.index("-C") + 1]
        command = a[a.index("-C") + 2:]
        head = self.heads.get(path, NEW_PIN)
        if command == ["rev-parse", "HEAD"]:
            return 0, head + "\n"
        if command == ["rev-parse", "HEAD^{tree}"]:
            return 0, (NEW_TREE if head == NEW_PIN else OLD_TREE) + "\n"
        if command[0] == "rev-parse":
            return 0, str(self.host.top / (Path(path).name + "-" + command[-1])) + "\n"
        if command[0] == "status":
            return 0, " M x\n" if self.dirty_source and path not in self.heads else ""
        if command[0] == "checkout":
            self.heads[path] = command[-1]
            if path == str(self.host.APP):
                self.render("new" if command[-1] == NEW_PIN else "old")
        return 0, ""

    def migrate(self, args):
        assert args[-4:-1] == ["-B", "-m", "ytresearch.web.db"], args
        with closing(sqlite3.connect(args[-1])) as db:
            for column in V2_COLUMNS:
                db.execute("ALTER TABLE jobs ADD COLUMN " + column)
            db.execute("UPDATE jobs SET hold=0, source_kind='YOUTUBE', external_stage='UNKNOWN'")
            db.execute("PRAGMA user_version = 2")
            db.commit()
        if self.migration_fails:
            return 1, ""
        return 0, json.dumps({"from": 1, "to": 2, "backup": None, "jobs": 1}) + "\n"

    # ----- observations -----
    def report_files(self):
        return {p.name: p.read_bytes() for p in self.host.REPORT.iterdir() if p.is_file()}

    def db_state(self):
        with closing(sqlite3.connect(self.host.DATA / "web.sqlite3")) as db:
            return (db.execute("PRAGMA user_version").fetchone()[0],
                    [c[1] for c in db.execute("PRAGMA table_info(jobs)")],
                    db.execute("SELECT id, state FROM jobs").fetchall())

    def upgrade(self, pin=NEW_PIN):
        admin.upgrade(SimpleNamespace(web_pin=pin, web_tree=NEW_TREE, ci_run="2"))

    def units(self):
        return {n: (self.host.UNIT_DIR / n).read_text() for n in admin.UNITS}

    def assert_research_untouched(self):
        for path, content in self.research.items():
            self.assertEqual(path.read_bytes(), content)

    # ----- tests -----
    def test_upgrade_moves_pin_profile_units_db_and_reports(self):
        before = self.db_state()
        self.upgrade()
        state = json.loads(admin.STATE.read_text())
        self.assertEqual((state["web_pin"], state["web_tree"], state["runtime_profile"], state["ci_run"]),
                         (NEW_PIN, NEW_TREE, "low_memory_v2", "2"))
        c = admin.cfg()
        self.assertEqual((c["runtime_profile"], c["engine_pin"], c["engine_tree"], c["source_limit_mib"]),
                         ("low_memory_v2", NEW_PIN, NEW_TREE, 1024))
        self.assertEqual(set(self.heads.values()), {NEW_PIN})
        self.assertTrue(self.indexed)
        self.assertEqual(self.units(), {n: "new unit " + n for n in admin.UNITS})
        self.assertEqual(self.db_state()[0], 2)
        self.assertIn(b"max_size 2200MB", self.caddyfile())
        self.assert_live_off()
        self.assert_research_untouched()
        history = self.host.REPORT / "history" / OLD_PIN
        self.assertEqual({p.name: p.read_bytes() for p in history.iterdir()}, self.reports)
        self.assertEqual(self.report_files(), {})
        self.assertEqual(len(self.host.ran("pip --isolated")), 2)
        (backup,) = (self.host.ROOT / "backups").glob("upgrade-*")
        with closing(sqlite3.connect(backup / "web.sqlite3")) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], before[0])
        self.assertTrue((backup / "web.toml").is_file())
        self.assertFalse(list((self.host.ROOT / "backups").rglob("*cookies*")))

    def test_unchanged_requirements_are_not_reinstalled(self):
        with patch.object(self, "render", lambda label: None):
            self.upgrade()
        self.assertEqual(self.host.ran("pip --isolated"), [])

    def test_every_failed_step_restores_the_previous_installation(self):
        for fault in ("fetch --no-tags", "checkout --detach " + NEW_PIN, "pip --isolated", "daemon-reload",
                      "MIGRATION", "caddy validate", "restart " + CADDY, "start ytr-web.socket"):
            with self.subTest(fault=fault):
                self.doCleanups()
                self.setUp()
                before = (json.loads(admin.STATE.read_text()), admin.cfg(), self.units(), self.db_state())
                if fault == "MIGRATION":
                    self.migration_fails = True
                else:
                    self.host.fail(fault)
                with self.assertRaisesRegex(ValueError, "^UPGRADE_ROLLED_BACK:"):
                    self.upgrade()
                self.assertEqual((json.loads(admin.STATE.read_text()), admin.cfg(), self.units(),
                                  self.db_state()), before)
                self.assertEqual(set(self.heads.values()), {OLD_PIN})
                self.assertEqual((self.host.APP / "requirements-web.txt").read_text(),
                                 "old requirements-web.txt")
                self.assertEqual(self.report_files(), self.reports)
                self.assertIn(b"max_size 64KB", self.caddyfile())
                self.assertNotIn(b"2200MB", self.caddyfile())
                self.assert_live_off()
                self.assert_research_untouched()

    def test_nothing_can_start_the_web_until_code_and_database_match_again(self):
        # Caddy pulls in the socket; one GET would let the new code convert the
        # restored database a second time.
        for fault in ("adapt-mismatch", "restart " + CADDY, "start ytr-web.socket"):
            with self.subTest(fault=fault):
                self.doCleanups()
                self.setUp()
                old, seen = self.db_state()[0], []

                def git(a):
                    if a[-2:] == ["--detach", OLD_PIN]:
                        seen.append(set(self.host.active))
                    return self.git(a)

                self.host.hooks["git"] = git
                if fault == "adapt-mismatch":
                    answers = [adapted_document(b"")]
                    self.host.hooks["adapt"] = lambda raw: answers.pop() if answers else adapted_document(raw)
                else:
                    self.host.fail(fault)
                with self.assertRaisesRegex(ValueError, "^UPGRADE_ROLLED_BACK:"):
                    self.upgrade()
                self.assertEqual(seen, [set(), set()])
                self.assertEqual(self.db_state()[0], old)
                self.assert_live_off()

    def test_a_checkout_cut_short_is_repaired(self):
        for cut in (self.host.APP.name, self.host.ENGINE.name):
            with self.subTest(cut=cut):
                self.doCleanups()
                self.setUp()
                left = {"files": False, "forced": False}
                lock = self.host.top / (cut + "-index.lock")

                def git(a):
                    command = a[a.index("-C") + 2:]
                    if Path(a[a.index("-C") + 1]).name == cut:
                        if command[0] == "checkout":
                            if command[-1] == NEW_PIN:
                                left["files"] = True
                                lock.touch()
                                signal.raise_signal(HANGUP)
                            if lock.exists():
                                return 128, ""
                            left["forced"] = "--force" in command
                        elif command[0] == "clean" and left["forced"]:
                            left["files"] = False
                        elif command[0] == "status" and left["files"]:
                            return 0, " M a\n?? b\n"
                    return self.git(a)

                self.hang_up_at("nothing")
                self.host.hooks["git"] = git
                with self.assertRaises(KeyboardInterrupt):
                    self.upgrade()
                self.assertEqual(set(self.heads.values()), {OLD_PIN})
                self.assertFalse(left["files"])
                self.assert_live_off()

    def test_a_failed_code_rollback_never_starts_the_web(self):
        # The new code would convert the restored database on the first GET.
        old = self.db_state()

        def git(a):
            return (1, "") if "checkout" in a and a[-1] == OLD_PIN else self.git(a)

        self.host.hooks["git"] = git
        self.host.fail("caddy validate")
        with self.assertRaisesRegex(ValueError, "^UPGRADE_ROLLBACK_FAILED:CHECKOUT-PROXY-LIVE_OFF:"):
            self.upgrade()
        self.assertEqual(self.host.ran("systemctl start") + self.host.ran("systemctl restart"), [])
        self.assertEqual(self.host.active, set())
        self.assertFalse(admin.cfg()["live_enabled"])
        self.assertEqual(self.db_state(), old)

    def test_a_connection_lost_during_the_rollback_does_not_stop_it(self):
        self.hang_up_at("--detach " + OLD_PIN, 99)
        self.host.fail("daemon-reload")
        with self.assertRaisesRegex(ValueError, "^UPGRADE_ROLLED_BACK:"):
            self.upgrade()
        self.assertEqual(set(self.heads.values()), {OLD_PIN})
        self.assert_live_off()

    def test_the_new_pin_is_recorded_only_after_everything_else(self):
        # A repeated --upgrade answers ALREADY_AT_PIN, so that must mean complete.
        seen = []
        real = admin.save

        def save(path, obj, replace=False):
            if path == admin.STATE:
                seen.append((self.report_files(), b"2200MB" in self.caddyfile(), self.db_state()[0],
                             admin.cfg()["engine_pin"]))
            real(path, obj, replace)

        with patch.object(admin, "save", save):
            self.upgrade()
        self.assertEqual(seen, [({}, True, 2, NEW_PIN)])

    def test_open_jobs_are_carried_over_for_the_owner_to_settle(self):
        # The old release has no command for them, and activation still refuses.
        for row in ({"state": "WAITING_APPROVAL"}, {"state": "RUNNING_AGY", "attempts": 1},
                    {"state": "REVIEW_REQUIRED", "error": "INTERRUPTED_NO_REPLAY"}):
            with self.subTest(row=row):
                self.doCleanups()
                self.setUp()
                self.set_rows([row], version=1)
                self.upgrade()
                self.assertEqual(self.db_state()[2], [("job0", row["state"])])
                self.assert_live_off()

    def test_a_lost_connection_restores_the_previous_installation(self):
        for text in ("systemctl stop", "fetch --no-tags", "checkout --detach " + NEW_PIN, "pip --isolated",
                     "daemon-reload", "ytresearch.web.db", "caddy validate", "restart " + CADDY):
            for times in (1, 99):
                with self.subTest(text=text, times=times):
                    self.doCleanups()
                    self.setUp()
                    before = (json.loads(admin.STATE.read_text()), admin.cfg(), self.units(), self.db_state())
                    self.hang_up_at(text, times)
                    with self.assertRaises(KeyboardInterrupt):
                        self.upgrade()
                    self.assertEqual((json.loads(admin.STATE.read_text()), admin.cfg(), self.units(),
                                      self.db_state()), before)
                    self.assertEqual(set(self.heads.values()), {OLD_PIN})
                    self.assertEqual(self.report_files(), self.reports)
                    self.assertNotIn(b"2200MB", self.caddyfile())
                    self.assert_live_off()
                    self.assert_research_untouched()

    def test_rollback_restores_old_packages(self):
        self.migration_fails = True
        with self.assertRaises(ValueError):
            self.upgrade()
        installs = [" ".join(x) for x in self.host.ran("pip --isolated")]
        self.assertEqual(len(installs), 4)
        for line in installs[2:]:
            self.assertIn("backups", line)

    def test_failed_rollback_closes_ingress_with_its_own_code(self):
        self.host.fail("restart " + CADDY, times=99)
        with self.assertRaisesRegex(ValueError, "^UPGRADE_ROLLBACK_FAILED:"):
            self.upgrade()
        self.assertEqual(self.host.active, set())
        self.assertFalse(admin.cfg()["live_enabled"])
        self.assertEqual(json.loads(admin.STATE.read_text())["web_pin"], OLD_PIN)
        self.assert_research_untouched()

    def test_preconditions_refuse_before_any_change(self):
        def live():
            self.write_config(dict(self.config, live_enabled=True))

        def worker():
            self.host.active.add(WORKER)

        def dirty():
            self.dirty_source = True

        def standard():
            self.state["runtime_profile"] = "standard"
            (self.host.ETC / "installation.json").write_text(json.dumps(self.state))

        def caddy_form():
            (self.host.ETC / "Caddyfile").write_bytes(b"something else\n")

        for change, code in ((live, "UPGRADE_REQUIRES_LIVE_OFF"), (worker, "UPGRADE_REQUIRES_LIVE_OFF"),
                             (dirty, "PIN_OR_TREE_CHANGED"),
                             (standard, "UPGRADE_REQUIRES_LOW_MEMORY"), (caddy_form, "CADDY_")):
            with self.subTest(change=change.__name__):
                self.doCleanups()
                self.setUp()
                change()
                with self.assertRaisesRegex(ValueError, code):
                    self.upgrade()
                self.assertEqual(self.host.ran("systemctl stop"), [])
                self.assertEqual(self.host.ran("checkout"), [])
                self.assertEqual(self.report_files(), self.reports)


class InterruptedCheckoutTests(unittest.TestCase):
    """Real git, stopped while it wrote files: HEAD is old, some files are new."""

    def git(self, path, *args):
        return subprocess.run(["git", "-C", str(path), *args], check=True, capture_output=True,
                              text=True).stdout.strip()

    def test_a_rollback_repairs_both_checkouts(self):
        for locked, code in ((True, "COMMAND_FAILED:git"), (False, "PIN_OR_TREE_CHANGED")):
            with self.subTest(locked=locked), tempfile.TemporaryDirectory() as tmp:
                app, engine = Path(tmp).resolve() / "app", Path(tmp).resolve() / "engine"
                app.mkdir()
                self.git(app, "init", "-q")
                for key, value in (("user.name", "t"), ("user.email", "t"), ("commit.gpgsign", "false"),
                                   ("core.autocrlf", "false")):
                    self.git(app, "config", key, value)
                (app / ".gitignore").write_bytes(b"*.log\n")
                for name in ("a.txt", "b.txt"):
                    (app / name).write_bytes(b"old\n")
                self.git(app, "add", ".")
                self.git(app, "commit", "-q", "-m", "old")
                old, tree = self.git(app, "rev-parse", "HEAD"), self.git(app, "rev-parse", "HEAD^{tree}")
                self.git(app, "worktree", "add", "-q", "--detach", str(engine), old)
                for path in (app, engine):
                    (path / "a.txt").write_bytes(b"new\n")
                    (path / "b.txt").unlink()
                    (path / "added").mkdir()
                    (path / "added/c.txt").write_bytes(b"new\n")
                    (path / "kept.log").write_bytes(b"ignored\n")
                    if locked:
                        Path(self.git(path, "rev-parse", "--path-format=absolute", "--git-path",
                                      "index.lock")).touch()
                with patch.multiple(admin, APP=app, ENGINE=engine, engine_index=lambda **k: None):
                    with self.assertRaisesRegex(ValueError, code):
                        admin.checkout(old, tree)
                    admin.checkout(old, tree, repair=True)
                for path in (app, engine):
                    self.assertEqual((path / "a.txt").read_bytes(), b"old\n")
                    self.assertEqual((path / "kept.log").read_bytes(), b"ignored\n")
                    self.assertFalse((path / "added").exists())


class HangupTests(InstalledCase):
    def test_a_lost_connection_returns_to_live_off(self):
        # times=99: the terminal keeps signalling while the rollback runs.
        for text in ("stop ytr-caddy", "start ytr-web.socket", "enable --now " + WORKER,
                     "show -p InvocationID", "caddy validate", "restart " + CADDY):
            for times in (1, 99):
                with self.subTest(text=text, times=times):
                    self.doCleanups()
                    self.setUp()
                    self.hang_up_at(text, times)
                    with self.assertRaises(KeyboardInterrupt):
                        admin.activate(self.args())
                    self.assert_live_off()
                    self.assertFalse((self.host.REPORT / "activation.json").exists())

    def test_turning_off_is_not_cut_short(self):
        admin.activate(self.args())
        self.hang_up_at("systemctl", 99)
        admin.live_off()
        self.assert_live_off()

    def test_the_command_line_installs_the_handlers(self):
        self.hang_up_at("nothing")
        for number in admin.SIGNALS:
            signal.signal(number, signal.SIG_DFL)
        opened = os.open
        lock = self.host.top / "lock"
        with patch.object(admin.os, "geteuid", return_value=0, create=True), patch.dict(os.environ), \
                patch.object(admin.os, "O_NOFOLLOW", 0, create=True), \
                patch.object(admin.os, "open", lambda path, *rest: opened(lock, *rest)), \
                patch.object(admin, "fcntl", MagicMock()), \
                patch.object(admin, "deactivate", lambda a: signal.raise_signal(HANGUP)):
            with self.assertRaises(KeyboardInterrupt):
                admin.main(["--deactivate"])

    def test_a_signal_ignored_by_nohup_stays_ignored(self):
        signal.signal(HANGUP, signal.SIG_IGN)
        admin.handle_signals()
        signal.raise_signal(HANGUP)

    def test_the_first_signal_shuts_out_the_next(self):
        # A second one before the rollback starts would leave Live on.
        self.hang_up_at("nothing")
        with self.assertRaises(KeyboardInterrupt):
            signal.raise_signal(HANGUP)
        for number in (*admin.SIGNALS, signal.SIGINT):
            self.assertEqual(signal.getsignal(number), signal.SIG_IGN)

    @unittest.skipIf(os.name == "nt", "POSIX signal inheritance")
    def test_commands_of_the_rollback_ignore_the_hangup_too(self):
        self.hang_up_at("nothing")
        script = "import os,signal;os.kill(os.getpid(),signal.SIGHUP);print('alive')"
        self.assertEqual(subprocess.run([sys.executable, "-c", script]).returncode, -signal.SIGHUP)
        admin.ignore_signals()
        done = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stdout.strip()), (0, "alive"))


class MeasureTests(InstalledCase):
    PEAKS = {"memory.peak": "900000000", "memory.swap.peak": "0", "memory.events": "oom 0\noom_kill 0"}

    def setUp(self):
        super().setUp()
        (self.host.UNIT_DIR / WORKER).write_text((REPO / "scripts" / WORKER).read_text())
        self.work = []
        self.module = {"status": "PASS", "duration_ms": 1800000, "source_bytes": 5, "chunks": [],
                       "disk_peak_bytes": 6, "elapsed_s": 7}
        self.wrapper = None
        self.host.hooks["systemd-run"] = self.systemd_run

    def systemd_run(self, a):
        work = Path(a[a.index("--work") + 1])
        assert work.is_dir() and work.parent == self.host.DATA
        (work / "synthetic.mp4").write_bytes(b"x")
        self.work.append(work)
        if self.wrapper is not None:
            return 0, self.wrapper
        return 0, json.dumps({"exit": 0, "output": json.dumps(self.module), "cgroup": self.PEAKS}) + "\n"

    def measure(self, duration_s=1800, size_mib=1024):
        admin.measure(SimpleNamespace(duration_s=duration_s, size_mib=size_mib))

    def report(self):
        return json.loads((self.host.REPORT / "resource.json").read_text())

    def test_runs_offline_with_the_worker_limits_and_binds_the_pin(self):
        self.measure()
        (command,) = [c for c in self.host.calls if c[0] == "systemd-run"]
        properties = [command[i + 1] for i, x in enumerate(command) if x == "-p"]
        for expected in ("PrivateNetwork=true", "User=ytr", "Group=ytr", "ProtectSystem=strict",
                         "NoNewPrivileges=true", "OOMPolicy=continue"):
            self.assertIn(expected, properties)
        self.assertIn(str(admin.PY), command)
        self.assertEqual(command[-4:], ["--duration-s", "1800", "--size-mib", "1024"])
        report = self.report()
        self.assertEqual((report["web_pin"], report["web_tree"], report["measurement"], report["cgroup"]),
                         (OLD_PIN, OLD_TREE, self.module, self.PEAKS))
        self.assertFalse(self.work[0].exists())
        self.assertFalse(self.host.ran("agy"))
        # The same report satisfies the verify gate.
        admin.require_measurement(self.state)

    def test_failed_or_oom_measurement_is_recorded_but_not_accepted(self):
        for module, peaks in (({"status": "FAILED"}, self.PEAKS),
                              (self.module, dict(self.PEAKS, **{"memory.events": "oom 1\noom_kill 1"}))):
            with self.subTest(status=module["status"]):
                self.wrapper = json.dumps({"exit": 0, "output": json.dumps(module), "cgroup": peaks})
                with self.assertRaisesRegex(ValueError, "^MEASUREMENT_NOT_PASSED$"):
                    self.measure()
                self.assertEqual(self.report()["measurement"], module)
                with self.assertRaisesRegex(ValueError, "RESOURCE_MEASUREMENT_REQUIRED"):
                    admin.require_measurement(self.state)

    def test_unreadable_output_saves_nothing(self):
        for wrapper in ("", "not json", json.dumps({"exit": -9, "output": "", "cgroup": self.PEAKS})):
            with self.subTest(wrapper=wrapper):
                self.wrapper = wrapper
                with self.assertRaisesRegex(ValueError, "^MEASUREMENT_FAILED$"):
                    self.measure()
                self.assertFalse((self.host.REPORT / "resource.json").exists())
                self.assertFalse(self.work[-1].exists())

    def test_failed_unit_is_stopped_and_cleaned_up(self):
        self.host.fail("systemd-run")
        with self.assertRaisesRegex(ValueError, "COMMAND_FAILED:systemd-run"):
            self.measure()
        self.assertTrue(self.host.ran("systemctl stop ytr-measure-"))
        self.assertEqual(list(self.host.DATA.glob("measure-*")), [])

    def test_a_lost_connection_stops_the_unit(self):
        self.hang_up_at("systemd-run", 1)
        with self.assertRaises(KeyboardInterrupt):
            self.measure()
        self.assertTrue(self.host.ran("systemctl stop ytr-measure-"))
        self.assertEqual(list(self.host.DATA.glob("measure-*")), [])

    def test_refuses_while_live_and_outside_bounds(self):
        for duration, size in ((0, 1), (1801, 1), (1, 0), (1, 2049)):
            with self.assertRaisesRegex(ValueError, "INVALID_MEASUREMENT_BOUNDS"):
                self.measure(duration, size)
        admin.activate(self.args())
        with self.assertRaisesRegex(ValueError, "MEASURE_REQUIRES_LIVE_OFF"):
            self.measure()
        self.assertEqual(self.work, [])

    def test_wrapper_reports_its_own_cgroup_peaks(self):
        files = {"cgroup": "0::/system.slice/ytr-measure-1.service\n", "memory.peak": "10\n",
                 "memory.events": "oom_kill 0\n"}
        read = []

        def read_text(path, *args, **kwargs):
            read.append(path.as_posix())
            return files[path.name]

        done = subprocess.CompletedProcess([], 0, 'progress\n{"status": "PASS"}\n', "")
        output = io.StringIO()
        with patch.object(subprocess, "run", return_value=done) as run, \
                patch.object(Path, "read_text", read_text), \
                patch.object(Path, "is_file", lambda p: p.name in files), \
                patch.object(sys, "argv", ["-c", "--work", "/w"]), redirect_stdout(output):
            exec(compile(admin.MEASURE_WRAPPER, "wrapper", "exec"), {})
        self.assertEqual(run.call_args.args[0][1:], ["-B", "-m", "ytresearch.web.resource_check", "--work", "/w"])
        self.assertEqual(json.loads(output.getvalue()), {
            "exit": 0, "output": '{"status": "PASS"}',
            "cgroup": {"memory.peak": "10", "memory.swap.peak": None, "memory.events": "oom_kill 0"}})
        self.assertTrue(read[-1].endswith("sys/fs/cgroup/system.slice/ytr-measure-1.service/memory.events"))


class CiAcceptanceTests(unittest.TestCase):
    PIN = "a" * 40

    def setUp(self):
        self.jobs = [{"name": "offline-tests (%s-latest, 3.12)" % os_name, "conclusion": "success"}
                     for os_name in ("ubuntu", "windows")]
        self.compare = {"main": "ahead", "agent/ytr-development": "diverged"}
        patcher = patch.object(admin.urllib.request, "urlopen", self.urlopen)
        patcher.start()
        self.addCleanup(patcher.stop)

    def urlopen(self, request, timeout):
        path = request.full_url.split("/repos/" + admin.REPO, 1)[1]
        if path.startswith("/compare/"):
            status = self.compare[path.split("...")[1]]
            if status == 404:
                raise admin.urllib.error.HTTPError(request.full_url, 404, "no", {}, None)
            body = {"status": status, "merge_base_commit": {"sha": self.PIN if status != "diverged" else "f" * 40}}
        elif "/jobs" in path:
            body = {"jobs": [{"name": "public-source-audit", "conclusion": "success"}, *self.jobs]}
        elif path.startswith("/actions/runs/"):
            body = {"conclusion": "success", "status": "completed", "head_sha": "e" * 40,
                    "name": "Public offline regression CI", "repository": {"full_name": admin.REPO}}
        else:
            body = {"tree": {"sha": "b" * 40}}
        return contextlib.closing(io.BytesIO(json.dumps(body).encode()))

    def accept(self):
        admin.ci_acceptance(SimpleNamespace(web_pin=self.PIN, web_tree="b" * 40, ci_run="1"))

    def test_full_run_on_an_accepted_branch(self):
        self.accept()
        for main in ("behind", "diverged", 404):
            with self.subTest(main=main):
                self.compare = {"main": main, "agent/ytr-development": "identical"}
                self.accept()

    def test_pin_outside_both_branches_is_refused(self):
        for development in ("diverged", 404):
            self.compare = {"main": "diverged", "agent/ytr-development": development}
            with self.assertRaisesRegex(ValueError, "WEB_PIN_NOT_ON_ACCEPTED_BRANCH"):
                self.accept()

    def test_successful_run_without_real_tests_is_refused(self):
        ran = self.jobs
        for jobs in ([{"name": "offline-tests", "conclusion": "skipped"}], ran[:1], ran[1:], [],
                     [ran[0], dict(ran[1], conclusion="skipped")]):
            with self.subTest(jobs=jobs):
                self.jobs = jobs
                with self.assertRaisesRegex(ValueError, "CI_OFFLINE_TESTS_NOT_RUN"):
                    self.accept()


if __name__ == "__main__":
    unittest.main()
