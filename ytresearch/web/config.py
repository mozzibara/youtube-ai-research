"""Explicit private runtime configuration, no automatic deployment."""
from dataclasses import dataclass
from pathlib import Path
import os
import re
import ipaddress
import sys
import tomllib
from urllib.parse import urlsplit
from ytresearch import research_batch as b

PIN = "aacff41b1383ab7e87249fefcc03006ac9e3d407"
TREE = "d717de79df5bbc67c11fff640dbf3eb6c02f27d3"

@dataclass(frozen=True)
class Config:
    data: Path
    engine: Path
    python: Path
    agy: Path
    owner: str
    origin: str
    live_enabled: bool = False
    gate0_accepted: bool = False
    paid_credits_off_verified: bool = False
    exclusive_account_verified: bool = False
    quota_group: str = ""
    max_duration_s: int = 1800
    max_attempts: int = 6
    queue_limit: int = 10
    access_mode: str = "tailscale"
    acceptance_video_id: str = ""
    runtime_profile: str = "standard"
    media_retention: str = "retain"
    engine_pin: str = ""
    engine_tree: str = ""
    youtube_auth_mode: str = "anonymous"
    source_limit_mib: int = 1024

    @property
    def low_memory(self):
        return self.runtime_profile in ("low_memory_v1", "low_memory_v2")

    @property
    def source_max_bytes(self):
        """Largest accepted original for this profile."""
        mib = {"low_memory_v1": 512, "low_memory_v2": self.source_limit_mib}
        return mib.get(self.runtime_profile, 2048) * 1024**2

    @property
    def execution_pin(self):
        return self.engine_pin if self.low_memory else PIN

    @property
    def execution_tree(self):
        return self.engine_tree if self.low_memory else TREE

    @property
    def root(self):
        return self.data / "local"

    @property
    def source(self):
        return self.data / "source"

    @property
    def archives(self):
        return self.data / "archives"

    @property
    def db(self):
        return self.data / "web.sqlite3"

    def require_live(self):
        if not (self.live_enabled and self.gate0_accepted
                and self.paid_credits_off_verified
                and self.exclusive_account_verified and self.quota_group):
            raise ValueError("GATE0_OR_OPERATION_DISABLED")

def load(path=None):
    with open(path or os.environ["YTR_WEB_CONFIG"], "rb") as f:
        raw = tomllib.load(f)
    for key in ("live_enabled", "gate0_accepted", "paid_credits_off_verified",
                "exclusive_account_verified"):
        if key in raw and type(raw[key]) is not bool:
            raise ValueError("INVALID_BOOLEAN_CONFIG")
    for key in ("data", "engine", "python", "agy"):
        if not Path(raw[key]).is_absolute():
            raise ValueError("ABSOLUTE_PATH_REQUIRED")
        raw[key] = Path(raw[key])
    # Keep the validated canonical root, not the original Windows 8.3
    # spelling. safe_path returns canonical-root paths; existing-job lookup
    # and text preview must use the same root for relative_to.
    raw["data"] = b.safe_root(raw["data"])
    if "source_limit_mib" in raw and raw.get("runtime_profile") != "low_memory_v2":
        raise ValueError("INVALID_LIMITS")
    cfg = Config(**raw)
    v2 = cfg.runtime_profile == "low_memory_v2"
    u = urlsplit(cfg.origin)
    if (u.scheme != "https" or not u.hostname or u.netloc != u.hostname
            or u.username or u.password or u.path or u.query or u.fragment
            or not cfg.owner or not cfg.owner.isascii()):
        raise ValueError("PRIVATE_HTTPS_ORIGIN_REQUIRED")
    if cfg.access_mode == "tailscale":
        if not u.hostname.endswith(".ts.net"):
            raise ValueError("PRIVATE_ORIGIN_REQUIRED")
    elif cfg.access_mode == "public_domain":
        if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", cfg.owner):
            raise ValueError("INVALID_OWNER")
        labels = u.hostname.split(".")
        if (len(labels) < 2 or len(u.hostname) > 253
                or any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label) for label in labels)
                or not re.search(r"[a-z]", labels[-1])
                or u.hostname.endswith((".localhost", ".local", ".ts.net"))):
            raise ValueError("PUBLIC_DOMAIN_REQUIRED")
        try:
            ipaddress.ip_address(u.hostname)
        except ValueError:
            pass
        else:
            raise ValueError("PUBLIC_DOMAIN_REQUIRED")
    else:
        raise ValueError("UNKNOWN_ACCESS_MODE")
    if not (type(cfg.max_duration_s) is int and 1 <= cfg.max_duration_s <= 1800
            and type(cfg.max_attempts) is int and 1 <= cfg.max_attempts <= 6
            and type(cfg.queue_limit) is int and 1 <= cfg.queue_limit <= 10
            and type(cfg.source_limit_mib) is int and 1 <= cfg.source_limit_mib <= 2048):
        raise ValueError("INVALID_LIMITS")
    if cfg.acceptance_video_id and (not re.fullmatch(r"[A-Za-z0-9_-]{11}", cfg.acceptance_video_id)
                                    or cfg.max_duration_s > 300 * cfg.max_attempts
                                    or not v2 and cfg.max_attempts != 1):
        raise ValueError("INVALID_ACCEPTANCE_BOUND")
    if cfg.youtube_auth_mode not in ("anonymous", "owner_cookie") or (
            cfg.youtube_auth_mode == "owner_cookie" and (not cfg.low_memory or sys.platform != "linux")):
        raise ValueError("INVALID_YOUTUBE_AUTH_MODE")
    if cfg.low_memory:
        if (sys.platform!="linux" or cfg.access_mode!="public_domain"
                or cfg.media_retention!="export_only"
                or not v2 and (cfg.max_attempts!=1 or cfg.max_duration_s>300 or cfg.queue_limit!=1)
                or not all(re.fullmatch(r"[0-9a-f]{40}",v) for v in (cfg.engine_pin,cfg.engine_tree))
                or cfg.engine_pin==PIN):
            raise ValueError("INVALID_LOW_MEMORY_PROFILE")
    elif (cfg.runtime_profile!="standard" or cfg.media_retention!="retain"
          or cfg.engine_pin or cfg.engine_tree):
        raise ValueError("INVALID_STANDARD_PROFILE")
    for p in (cfg.data, cfg.root, cfg.source, cfg.archives):
        b.safe_root(p)
    if not cfg.engine.is_dir() or not cfg.python.is_file() or not cfg.agy.is_file():
        raise ValueError("ENGINE_EXECUTABLES_REQUIRED")
    if cfg.agy.name.lower() != ("agy.exe" if os.name == "nt" else "agy"):
        raise ValueError("NATIVE_AGY_REQUIRED")
    if cfg.db.exists():
        b.safe_path(cfg.data, cfg.db.name)
    return cfg
