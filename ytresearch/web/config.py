"""Explicit private runtime configuration, no automatic deployment."""
from dataclasses import dataclass
from pathlib import Path
import os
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
    cfg = Config(**raw)
    u = urlsplit(cfg.origin)
    if (u.scheme != "https" or not u.hostname or not u.hostname.endswith(".ts.net")
            or u.username or u.password or u.path or u.query or u.fragment
            or not cfg.owner or not cfg.owner.isascii()):
        raise ValueError("PRIVATE_ORIGIN_REQUIRED")
    if not (type(cfg.max_duration_s) is int and 1 <= cfg.max_duration_s <= 1800
            and type(cfg.max_attempts) is int and 1 <= cfg.max_attempts <= 6
            and type(cfg.queue_limit) is int and 1 <= cfg.queue_limit <= 10):
        raise ValueError("INVALID_LIMITS")
    for p in (cfg.data, cfg.root, cfg.source, cfg.archives):
        b.safe_root(p)
    if not cfg.engine.is_dir() or not cfg.python.is_file() or not cfg.agy.is_file():
        raise ValueError("ENGINE_EXECUTABLES_REQUIRED")
    if cfg.agy.name.lower() != ("agy.exe" if os.name == "nt" else "agy"):
        raise ValueError("NATIVE_AGY_REQUIRED")
    if cfg.db.exists():
        b.safe_path(cfg.data, cfg.db.name)
    return cfg
