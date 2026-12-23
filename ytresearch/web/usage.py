"""Observed AGY 1.6.0 usage envelope. No prompt or invented quota values."""
import json
import hashlib
import math
import os
import subprocess
from datetime import datetime, timezone

def now():
    return datetime.now(timezone.utc).isoformat()

def timestamp(value):
    if not isinstance(value, str):
        raise ValueError("INVALID_RESET_TIME")
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("INVALID_RESET_TIME")
    return dt.astimezone(timezone.utc)

def parse(raw, captured_at):
    timestamp(captured_at)
    if len(raw) > 256 * 1024:
        raise ValueError("USAGE_TOO_LARGE")
    def unique(pairs):
        result = {}
        for key, val in pairs:
            if key in result:
                raise ValueError("DUPLICATE_USAGE_FIELD")
            result[key] = val
        return result
    doc = json.loads(raw, object_pairs_hook=unique)
    if doc["status"] != "SUCCESS" or type(doc["num_turns"]) is not int or doc["num_turns"] != 0:
        raise ValueError("USAGE_ENVELOPE_NOT_READONLY")
    if any(type(doc["usage"][k]) is not int or doc["usage"][k] != 0
           for k in ("input_tokens", "output_tokens", "total_tokens")):
        raise ValueError("USAGE_NONZERO_TOKENS")
    groups = doc["command"]["data"]["groups"]
    if not isinstance(groups, list) or not 1 <= len(groups) <= 32:
        raise ValueError("INVALID_GROUPS")
    rows = []
    seen = set()
    for group in groups:
        name = group["name"]
        if not isinstance(name, str) or not name or len(name) > 120:
            raise ValueError("INVALID_GROUP")
        buckets = group["buckets"]
        if not isinstance(buckets, list) or not 1 <= len(buckets) <= 32:
            raise ValueError("INVALID_BUCKETS")
        for bucket in buckets:
            window = bucket["window"]
            fraction = bucket["remaining_fraction"]
            reset = bucket.get("reset_time")
            if (window not in ("5h", "weekly") or (name, window) in seen
                    or type(fraction) not in (float, int)
                    or not math.isfinite(fraction) or not 0 <= fraction <= 1):
                raise ValueError("INVALID_OR_UNKNOWN_BUCKET")
            if reset is not None:
                reset = timestamp(reset).isoformat()
            seen.add((name, window))
            rows.append(dict(group=name, window=window, remaining_fraction=fraction,
                             reset_time=reset))
    # Never retain conversation ID, credentials, account data or arbitrary strings.
    return dict(status="OBSERVED", captured_at=captured_at, buckets=rows,
                raw_sha256=hashlib.sha256(raw).hexdigest(), raw_bytes=len(raw))

def query(cfg):
    # Read-only network query, separate from inference authorization.
    env = dict(os.environ, AGY_CLI_DISABLE_AUTO_UPDATE="true")
    cp = subprocess.run([str(cfg.agy), "usage", "--json"], env=env,
                        capture_output=True, timeout=30, check=True)
    return parse(cp.stdout, now())

def permit(snapshot, group, at=None):
    at = at or datetime.now(timezone.utc)
    age = (at - timestamp(snapshot["captured_at"])).total_seconds()
    if not 0 <= age <= 60:
        raise ValueError("USAGE_STALE")
    rows = {r["window"]: r for r in snapshot["buckets"] if r["group"] == group}
    if set(rows) != {"5h", "weekly"} or any(
            r["remaining_fraction"] <= 0 or r["reset_time"] is None
            or timestamp(r["reset_time"]) <= at for r in rows.values()):
        raise ValueError("QUOTA_UNAVAILABLE_OR_EMPTY")
    # Positive remaining fraction is not a guarantee of sufficient quota.
    return True

def compare(before, after, *, same_account_verified=False):
    if not before or not after or not same_account_verified:
        return []
    a = {(r["group"], r["window"]): r for r in after["buckets"]}
    result = []
    t0, t1 = timestamp(before["captured_at"]), timestamp(after["captured_at"])
    for r in before["buckets"]:
        other = a.get((r["group"], r["window"]))
        delta = None
        if (other and r["reset_time"] and r["reset_time"] == other["reset_time"]
                and t0 <= t1 < timestamp(r["reset_time"])
                and r["remaining_fraction"] >= other["remaining_fraction"]):
            delta = 100 * (r["remaining_fraction"] - other["remaining_fraction"])
        result.append(dict(group=r["group"], window=r["window"],
                           observed_delta_pp=delta, exact_job_consumption=False))
    return result
