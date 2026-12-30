"""Offline operation tests for scripts/ytr-vps-admin.py.

Every external command goes through admin.run, which is replaced by a small
fake systemd/caddy/git boundary. Files live in a temporary directory. Nothing
here contacts a server or a provider.
"""
import hashlib
import importlib.util
import json
import os
from contextlib import closing, redirect_stdout
import io
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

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
        self.assertIn(b"@ytr_upload path /api/v1/uploads\n    request_body @ytr_upload {\n        max_size 2100MB\n", text)
        self.assertIn(b"@ytr_other not path /api/v1/uploads\n    request_body @ytr_other {\n        max_size 64KB\n", text)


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
        self.assertIn('"max_size": 2100000000', document)
        self.assertIn('"max_size": 64000', document)


if __name__ == "__main__":
    unittest.main()
