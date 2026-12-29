"""Private root-owned credential lifecycle. No network or service operations."""
import os
from pathlib import Path
import stat

MAX_BYTES = 1024**2

def need(ok):
    if not ok:
        raise ValueError("YOUTUBE_AUTH_CREDENTIAL_INVALID")

def check_dir(path, *, uid):
    path=Path(path)
    st=path.lstat()
    need(path.is_absolute() and path.resolve()==path and stat.S_ISDIR(st.st_mode)
         and st.st_uid==uid and stat.S_IMODE(st.st_mode)==0o700)

def ensure_dir(path, *, uid):
    path=Path(path)
    need(path.is_absolute() and path.parent.resolve()==path.parent)
    path.mkdir(mode=0o700,exist_ok=True)
    check_dir(path,uid=uid)

def validate_bytes(raw):
    need(0 < len(raw) <= MAX_BYTES and b"\x00" not in raw)
    try:
        lines=raw.decode("utf-8","strict").splitlines()
    except UnicodeError:
        raise ValueError("YOUTUBE_AUTH_CREDENTIAL_INVALID") from None
    need(bool(lines) and lines[0] in ("# Netscape HTTP Cookie File","# HTTP Cookie File"))
    count=0
    for line in lines[1:]:
        if line.startswith("#HttpOnly_"):
            line=line[len("#HttpOnly_"):]
        elif not line or line.startswith("#"):
            continue
        fields=line.split("\t")
        need(len(fields)==7)
        domain=fields[0].lstrip(".").lower()
        need((domain=="youtube.com" or domain.endswith(".youtube.com"))
             and fields[1] in ("TRUE","FALSE") and fields[2].startswith("/")
             and fields[3] in ("TRUE","FALSE") and fields[4].isdigit() and bool(fields[5]))
        count+=1
    need(count>0)

def validate_file(path, *, uid):
    path=Path(path)
    check_dir(path.parent,uid=uid)
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        s=os.fstat(f.fileno())
        need(stat.S_ISREG(s.st_mode) and s.st_uid==uid and s.st_nlink==1
             and stat.S_IMODE(s.st_mode)==0o600 and 0<s.st_size<=MAX_BYTES)
        raw=f.read(MAX_BYTES+1)
        t=os.fstat(f.fileno())
        need(len(raw)==s.st_size and (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==
             (t.st_dev,t.st_ino,t.st_size,t.st_mtime_ns,t.st_ctime_ns))
        validate_bytes(raw)
        os.fsync(f.fileno())
    return s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns

def apply(root,action,*,uid):
    root=Path(root)
    check_dir(root,uid=uid)
    live=root/"youtube.cookies"
    incoming=root/"incoming.cookies"
    need(action in ("register","rotate","revoke"))
    exists=live.exists() or live.is_symlink()
    if action=="revoke":
        # Revoke only the two exact owned paths, including staged replacement.
        # Validate both before deleting either; invalid content is immaterial.
        owned=[p for p in (live,incoming) if p.exists() or p.is_symlink()]
        for p in owned:
            s=p.lstat()
            need(stat.S_ISREG(s.st_mode) and s.st_uid==uid and s.st_nlink==1
                 and stat.S_IMODE(s.st_mode)==0o600)
        for p in owned:
            p.unlink()
    else:
        need(exists==(action=="rotate"))
        if exists:
            s=live.lstat()
            need(stat.S_ISREG(s.st_mode) and s.st_uid==uid and s.st_nlink==1
                 and stat.S_IMODE(s.st_mode)==0o600)
        ident=validate_file(incoming,uid=uid)
        s=incoming.lstat()
        need(ident==(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns))
        if action=="register":
            os.link(incoming,live,follow_symlinks=False)
            incoming.unlink()
        else:
            os.replace(incoming,live)
        validate_file(live,uid=uid)
    fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
