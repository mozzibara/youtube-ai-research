# VPS maintenance — Web password rotation V2

Applies to the bounded CI462 low_memory_v1 deployment.
Execution commit 07f849a22a0f657b5fb56cff38bc60c115220e1d,
tree 0c1cc855c5ec8df6c72851b636748faf5bb74e69.
This is an operator-only procedure, not a product update or a live
activation. Use a trusted interactive SSH terminal, an authorized sudo
account and an idle/inactive worker. Do not run during a live job.
Do not publish Caddyfile, proxy.env, backups or credentials.

## Password policy and procedure

The initial helper accepted 16–64 printable ASCII characters. An owner
attempt stopped at that check before hashing or modifying anything.
V2 accepts 8–64 printable ASCII characters, rejects leading/trailing
spaces and mismatched confirmation. Eight is a compatibility floor,
not a recommended password strength: use a unique random password of
at least 16 characters, preferably a password-manager-generated one.
The owner account remains unchanged. bcrypt is a one-way password hash.
Passwords are read interactively, never supplied as arguments or written
to a plaintext file. This procedure rotates only the existing owner hash,
keeps a root-only backup, validates as caddy, restarts only custom Caddy,
tests the new credential over certificate-verified HTTPS at local loopback
with the configured hostname, and restores the previous Caddyfile if
restart/HTTPS verification fails. Preserve proxy.env, web.toml and
official preflight.json byte-for-byte.

The following is the successfully executed V2 operator code, with the
private DOMAIN literal generalized to the installation.json domain.
That one portability substitution has not been separately live-tested.
It requires the already installed CI462 layout and inactive worker,
live config off. No automated retry. Run only when deliberately rotating.

```bash
sudo /usr/bin/python3 -I -B <<'PY'
import os
import re
import stat
import ssl
import socket
import json
import base64
import getpass
import shutil
import warnings
import tempfile
import subprocess
import http.client
from pathlib import Path

os.umask(0o077)
warnings.simplefilter("error", getpass.GetPassWarning)

DOMAIN = json.loads(Path("/etc/ytr/installation.json").read_text())["domain"]
OWNER = "owner"
MIN_LENGTH = 8
MAX_LENGTH = 64

CADDY = Path("/etc/ytr/Caddyfile")
UNIT = "ytr-caddy.service"

def need(condition, code):
    if not condition:
        raise RuntimeError(code)

def run(*args, input_text=None):
    cp = subprocess.run(
        args,
        input=input_text,
        capture_output=True,
        text=True,
        timeout=60
    )
    need(
        cp.returncode == 0,
        "COMMAND_FAILED:" + Path(args[0]).name
        + ":" + str(cp.returncode)
    )
    return cp.stdout.strip()

def active(unit):
    return subprocess.run(
        ["systemctl", "is-active", "--quiet", unit]
    ).returncode == 0

print("=== 01. PREFLIGHT ===")

need(
    CADDY.is_file() and not CADDY.is_symlink(),
    "CADDYFILE_NOT_FOUND"
)

need(active(UNIT), "CADDY_NOT_RUNNING")

need(
    not active("ytr-web-worker.service"),
    "WORKER_ACTIVE"
)

original = CADDY.read_bytes()
metadata = CADDY.stat()

need(
    metadata.st_uid == 0
    and stat.S_IMODE(metadata.st_mode) == 0o640,
    "UNEXPECTED_CADDY_PERMISSIONS"
)

protected = {
    p: p.read_bytes()
    for p in (
        Path("/etc/ytr/proxy.env"),
        Path("/etc/ytr/web.toml"),
        Path("/srv/ytr/acceptance/preflight.json")
    )
}

content = original.decode("utf-8")

pattern = re.compile(
    r"(?m)^([ \t]*owner[ \t]+)"
    r"(\$2[aby]\$\d{2}\$[./A-Za-z0-9]{53})"
    r"([ \t]*)$"
)

need(
    len(list(pattern.finditer(content))) == 1,
    "OWNER_HASH_NOT_UNIQUE"
)

print("PREFLIGHT_PASS")

print("=== 02. NEW WEB PASSWORD ===")
print(f"Allowed length: {MIN_LENGTH}-{MAX_LENGTH}")

password = getpass.getpass("New Web password: ")
confirmation = getpass.getpass("Confirm new password: ")

need(password == confirmation, "PASSWORD_MISMATCH")

need(
    MIN_LENGTH <= len(password) <= MAX_LENGTH,
    "INVALID_PASSWORD_LENGTH"
)

need(
    all(32 <= ord(c) <= 126 for c in password),
    "NON_ASCII_CHARACTER_NOT_ALLOWED"
)

need(
    password == password.strip(),
    "LEADING_OR_TRAILING_SPACE_NOT_ALLOWED"
)

del confirmation

print("PASSWORD_POLICY_PASS")

hashed = run(
    "caddy", "hash-password",
    input_text=password + "\n"
)

need(
    re.fullmatch(
        r"\$2[aby]\$\d{2}\$[./A-Za-z0-9]{53}",
        hashed
    ) is not None,
    "INVALID_PASSWORD_HASH"
)

updated = pattern.sub(
    lambda m: m.group(1) + hashed + m.group(3),
    content,
    count=1
).encode("utf-8")

print("=== 03. BACKUP ===")

backup = Path(tempfile.mkdtemp(
    prefix="ytr-password-backup-",
    dir="/root"
))

shutil.copy2(CADDY, backup / "Caddyfile")

print("BACKUP_DIRECTORY=" + str(backup))

def stage(data):
    fd, name = tempfile.mkstemp(
        prefix=".Caddyfile.password-",
        dir=CADDY.parent
    )

    temp = Path(name)

    with os.fdopen(fd, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())

    os.chown(temp, metadata.st_uid, metadata.st_gid)
    os.chmod(temp, stat.S_IMODE(metadata.st_mode))

    return temp

def verify_protected():
    for path, data in protected.items():
        need(
            path.read_bytes() == data,
            "PROTECTED_FILE_CHANGED:" + path.name
        )

print("=== 04. VALIDATE NEW CONFIGURATION ===")

temp = stage(updated)

try:
    run(
        "runuser", "-u", "caddy", "--",
        "caddy", "validate",
        "--config", str(temp),
        "--adapter", "caddyfile"
    )

    need(
        CADDY.read_bytes() == original,
        "CADDYFILE_CHANGED"
    )

    verify_protected()

    print("CADDY_VALIDATION_PASS")

    os.replace(temp, CADDY)

finally:
    temp.unlink(missing_ok=True)

try:
    print("=== 05. RESTART CADDY ONLY ===")

    run("systemctl", "restart", UNIT)

    need(active(UNIT), "CADDY_RESTART_FAILED")

    print("=== 06. VERIFY NEW HTTPS PASSWORD ===")

    class LocalHTTPS(http.client.HTTPSConnection):
        def connect(self):
            raw = socket.create_connection(
                ("127.0.0.1", 443),
                timeout=20
            )

            try:
                self.sock = ssl.create_default_context().wrap_socket(
                    raw,
                    server_hostname=DOMAIN
                )
            except BaseException:
                raw.close()
                raise

    token = base64.b64encode(
        (OWNER + ":" + password).encode("ascii")
    ).decode("ascii")

    conn = LocalHTTPS(DOMAIN, timeout=20)

    try:
        conn.request(
            "GET",
            "/api/v1/health",
            headers={
                "Authorization": "Basic " + token
            }
        )

        response = conn.getresponse()

        print("HTTPS_STATUS=" + str(response.status))

        need(
            response.status == 200,
            "NEW_PASSWORD_AUTH_FAILED"
        )

        health = json.loads(response.read(65536))

        need(
            health["live_config_enabled"] is False,
            "UNEXPECTED_LIVE_ENABLE"
        )

    finally:
        conn.close()

    verify_protected()

    print("NEW_PASSWORD_AUTH_PASS")

except BaseException:
    print("PASSWORD_CHANGE_FAILED_ROLLBACK")

    os.replace(stage(original), CADDY)

    run("systemctl", "restart", UNIT)

    need(
        active(UNIT),
        "ROLLBACK_FAILED_REVIEW_REQUIRED"
    )

    raise SystemExit(
        "ORIGINAL_PASSWORD_CONFIGURATION_RESTORED"
    )

finally:
    del password

print("PROXY_SECRET_PRESERVED")
print("WEB_CONFIG_PRESERVED")
print("PREFLIGHT_EVIDENCE_PRESERVED")
print("WEB_PASSWORD_CHANGE_V2_COMPLETE")
print("NEW_AGY_PROMPTS=0")
print("LIVE_EXECUTION_AUTHORIZED=false")
PY
```

## Actual acceptance (2026-12-28)

Owner terminal output confirmed PREFLIGHT_PASS, PASSWORD_POLICY_PASS,
root-only backup, CADDY_VALIDATION_PASS, Caddy restart, HTTPS_STATUS=200,
NEW_PASSWORD_AUTH_PASS, PROXY_SECRET_PRESERVED, WEB_CONFIG_PRESERVED,
PREFLIGHT_EVIDENCE_PRESERVED, WEB_PASSWORD_CHANGE_V2_COMPLETE,
NEW_AGY_PROMPTS=0 and LIVE_EXECUTION_AUTHORIZED=false. Owner separately
reported successful external browser login using the new password.
This is a bounded successful normal-path observation on the target.
Rollback failure paths were not live-tested. Do not repeat rotation
merely to reproduce the evidence. If interrupted, inspect config/service
state and private backup first. Never delete evidence or disable TLS
verification. Backups include sensitive configuration; keep them root-only.
No actual password, account address, private hostname, IP, backup suffix
or authentication hash is recorded here.

After rotation use a private browser window and verify the new login,
existing result and ZIP access. Old Basic Auth credentials can be cached
by the browser. Avoid repeated invalid logins (Fail2ban policy).
No full no-inference benchmark repetition or Google reauthentication is
required; the previous preflight is historical evidence, not a new test.

## Next bounded live acceptance (not yet executed)

Read the frozen installer and Scope Lock. Verify the intended subscription
under ytr, directly inspect the Carbon/High model choice, and explicitly
verify Use AI Credits OFF in CLI /config (and /credits where available),
no API-key billing or concurrent account use. Do not submit a test prompt
or enable overages. A catalog listing does not prove actual ACP selection;
the engine checks the real session before submission. Select an unseen,
authorized public YouTube video within 300 seconds/512MiB/1080p, one chunk.
Use --activate --quota-group "Gemini Models" --video-id VIDEO_ID only
after confirming the actual model-to-quota mapping and fresh positive
weekly/5h quota. Activation requires two explicit owner confirmations;
submit just the authorized URL and approve the exact prepared plan in
the Web UI. Maximum one program attempt, no automatic retry, no
production activation. Inspect captured response, ZIP and usage before/after,
worker invocation/memory/OOM/swap, real media-retention receipt,
and all 15 operational conditions before --accept. On a stopped or
uncertain attempt preserve all records; do not reset the slot.
The official --accept disables live execution and records operation.json
only after checks and owner confirmations. Normal operation is separate.
