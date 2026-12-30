"""Owner-operated fresh Ubuntu VPS installation. No live provider prompt here."""
import argparse
import base64
import contextlib
import fcntl
import getpass
import hashlib
import http.client
import ipaddress
import json
import os
from pathlib import Path
import platform
import re
import secrets
import shutil
import signal
import socket
import sqlite3
import ssl
import stat
import subprocess
import sys
import tempfile
import time
import tomllib
import urllib.error
import urllib.request

ROOT=Path("/srv/ytr")
ETC=Path("/etc/ytr")
APP=ROOT/"app"
ENGINE=ROOT/"engine"
DATA=ROOT/"data"
HOME=Path("/var/lib/ytr")
WEB=ROOT/"environments/web/bin/python"
PY=ROOT/"environments/engine/bin/python"
STATE=ETC/"installation.json"
REQUIREMENTS=(("engine","requirements-multimodal.txt"),("web","requirements-web.txt"))
CONF=ETC/"web.toml"
REPORT=ROOT/"acceptance"
UNIT_DIR=Path("/etc/systemd/system")
LOG_DIR=Path("/var/log/ytr-caddy")
FAIL2BAN=Path("/etc/fail2ban")
SOCKET_PATH=Path("/run/ytr-web.sock")
# GET/HEAD-only ingress. Byte-identical to the form already on the server
# (ops commit 7d3fe2fe, scripts/ytr-v2-w03-def-v1.py).
ANCHOR=b"    reverse_proxy unix//run/ytr-web.sock {"
FENCED=(b"    @w03_read method GET HEAD\n    @w03_write {\n        not method GET HEAD\n    }\n"
        b"    respond @w03_write 405\n    reverse_proxy @w03_read unix//run/ytr-web.sock {")
BODY_OLD=b"    request_body {\n        max_size 64KB\n    }\n"
BODY_NEW=(b"    @ytr_upload path /api/v1/uploads\n    request_body @ytr_upload {\n        max_size 2200MB\n    }\n"
          b"    @ytr_other not path /api/v1/uploads\n    request_body @ytr_other {\n        max_size 64KB\n    }\n")
REPO="mozzibara/youtube-ai-research"
PIN="aacff41b1383ab7e87249fefcc03006ac9e3d407"
TREE="d717de79df5bbc67c11fff640dbf3eb6c02f27d3"
PATH=str(HOME/".local/bin")+":"+str(HOME/".deno/bin")+":/usr/local/bin:/usr/bin:/bin"
UNITS=("ytr-web.socket","ytr-web.service","ytr-web-worker.service","ytr-caddy.service")
HEX=re.compile(r"[0-9a-f]{40}\Z")
VID=re.compile(r"[A-Za-z0-9_-]{11}\Z")
PENDING=("QUEUED_PREPARE","PREPARING","WAITING_APPROVAL","QUEUED_RUN","RUNNING_AGY","EXPORTING","PACKAGING")
ACTIVE=("PREPARING","RUNNING_AGY","EXPORTING","PACKAGING")
LOW_PROFILES=("low_memory_v1","low_memory_v2")
WORKER="ytr-web-worker.service"
# Same floor as Engine.low_resource_guard.
MEMORY_FLOOR=256*1024**2
SWAP_FLOOR=1024**3
# A closed terminal or a service stop. SIGHUP does not exist on Windows (tests).
SIGNALS=tuple(getattr(signal,n) for n in ("SIGHUP","SIGTERM") if hasattr(signal,n))

def require(condition, code):
    if not condition:
        raise ValueError(code)

def interrupted(number,frame):
    ignore_signals()  # A second one must not slip in before the rollback starts.
    raise KeyboardInterrupt

def handle_signals():
    """By default these end Python without running any rollback."""
    for number in SIGNALS:
        if signal.getsignal(number)!=signal.SIG_IGN:  # Keep nohup working.
            signal.signal(number,interrupted)

def ignore_signals():
    """From here on finish turning off or rolling back; commands inherit this."""
    for number in (*SIGNALS,signal.SIGINT):
        signal.signal(number,signal.SIG_IGN)

def run(*args, capture=False, input_text=None, timeout=None, cwd=None, check=True):
    # Do not include arguments, stdout or stderr in a raised exception.
    cp=subprocess.run([str(a) for a in args],cwd=cwd,text=True,input=input_text,
                      capture_output=capture,timeout=timeout,check=False)
    if check and cp.returncode:
        raise ValueError("COMMAND_FAILED:"+Path(str(args[0])).name)
    return cp

def user(*args, capture=False, input_text=None, timeout=None):
    return run("runuser","-u","ytr","--","env","-i","HOME="+str(HOME),
               "PATH="+PATH,"PYTHONDONTWRITEBYTECODE=1","AGY_CLI_DISABLE_AUTO_UPDATE=true",
               "YTR_WEB_CONFIG="+str(CONF),"LANG=C.UTF-8",
               "GIT_CONFIG_COUNT=2","GIT_CONFIG_KEY_0=safe.directory","GIT_CONFIG_VALUE_0="+str(APP),
               "GIT_CONFIG_KEY_1=safe.directory","GIT_CONFIG_VALUE_1="+str(ENGINE),*args,
               capture=capture,input_text=input_text,timeout=timeout,cwd=APP)

def confirm(phrase):
    require(sys.stdin.isatty(),"INTERACTIVE_OWNER_REQUIRED")
    require(input("Type "+phrase+" to continue: ")==phrase,"OWNER_CANCELLED")

def private_path(path):
    require(path.is_absolute(),"ABSOLUTE_PATH_REQUIRED")
    for p in (path,*path.parents):
        require(not p.is_symlink(),"SYMLINK_PATH_REFUSED")
    return path

def write(path, data, *, mode=0o600, owner="root", group="root", replace=False):
    private_path(path)
    require(replace or not path.exists(),"EXISTING_FILE_PRESERVED:"+path.name)
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix=".ytr-")
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(data if isinstance(data,bytes) else data.encode("utf-8"))
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp,mode)
        shutil.chown(tmp,user=owner,group=group)
        if replace:
            os.replace(tmp,path)
        else:
            os.link(tmp,path)
    finally:
        Path(tmp).unlink(missing_ok=True)

def save(path,obj,replace=False):
    write(path,json.dumps(obj,sort_keys=True,indent=2)+"\n",replace=replace)

def cfg():
    return tomllib.loads(CONF.read_text())

def set_cfg(values):
    data=cfg()
    data.update(values)
    lines=[]
    for k,v in data.items():
        require(type(v) in (str,bool,int),"INVALID_CONFIG_TYPE")
        lines.append(k+" = "+json.dumps(v,ensure_ascii=True))
    write(CONF,"\n".join(lines)+"\n",mode=0o640,group="ytr",replace=True)

def git(path,*args):
    return run("git","--no-optional-locks","-C",path,*args,capture=True,timeout=60).stdout.strip()

def pin(path,commit,tree):
    require(git(path,"rev-parse","HEAD")==commit and
            git(path,"rev-parse","HEAD^{tree}")==tree and
            not git(path,"status","--porcelain","--untracked-files=all"),"PIN_OR_TREE_CHANGED")

def fence_state(raw):
    """True when fenced, False when open. Any other shape aborts."""
    if raw.count(FENCED)==1:
        rest=raw.replace(FENCED,b"")
        if b"reverse_proxy" not in rest and b"@w03_" not in rest:
            return True
    elif raw.count(ANCHOR)==1 and b"@w03_" not in raw:
        return False
    raise ValueError("CADDY_FENCE_FORM_UNKNOWN")

def fence_on(raw):
    return raw if fence_state(raw) else raw.replace(ANCHOR,FENCED)

def fence_off(raw):
    return raw.replace(FENCED,ANCHOR) if fence_state(raw) else raw

def adapted_fence(doc):
    """Fence state as Caddy itself understands the adapted configuration."""
    found=[]
    def walk(x,match=None):
        if isinstance(x,dict):
            match=x.get("match",match)
            if x.get("handler")=="reverse_proxy": found.append(match)
            for k,v in x.items():
                if k!="match": walk(v,match)
        elif isinstance(x,list):
            for v in x: walk(v,match)
    walk(doc)
    require(len(found)==1,"CADDY_ADAPT_UNEXPECTED")
    if not any("method" in m for m in found[0] or []):
        return False
    require(found[0] in ([{"method":["GET","HEAD"]}],[{"method":["HEAD","GET"]}]),"CADDY_ADAPT_UNEXPECTED")
    return True

def body_limits(raw):
    """Give an existing Caddyfile the large limit for the upload route only."""
    if raw.count(BODY_NEW)==1 and raw.count(b"max_size")==2:
        return raw
    require(raw.count(BODY_OLD)==1 and raw.count(b"max_size")==1,"CADDY_BODY_LIMIT_FORM_UNKNOWN")
    return raw.replace(BODY_OLD,BODY_NEW)

def caddy(verb,config):
    return run("runuser","-u","caddy","--","caddy",verb,"--config",config,
               "--adapter","caddyfile",capture=True,timeout=30).stdout

def check_caddyfile(config,fenced):
    caddy("validate",config)
    require(adapted_fence(json.loads(caddy("adapt",config)))==fenced,"CADDY_ADAPT_FENCE_MISMATCH")

def install_caddyfile(new,fenced):
    """Check a candidate, keep the old file, swap atomically, restart."""
    path=private_path(ETC/"Caddyfile")
    old=path.read_bytes()
    candidate=ETC/"Caddyfile.candidate"
    candidate.unlink(missing_ok=True)
    try:
        write(candidate,new,mode=0o640,group="caddy")
        check_caddyfile(candidate,fenced)
        if new!=old:
            keep=ROOT/"backups"
            keep.mkdir(mode=0o700,exist_ok=True)
            copy=keep/("Caddyfile-"+hashlib.sha256(old).hexdigest()[:16])
            if not copy.exists():
                write(copy,old)
            os.replace(candidate,path)
    finally:
        candidate.unlink(missing_ok=True)
    # "admin off" in the Caddyfile rules out reload.
    run("systemctl","restart","ytr-caddy.service")

def apply_fence(on):
    raw=(ETC/"Caddyfile").read_bytes()
    install_caddyfile(fence_on(raw) if on else fence_off(raw),on)

def engine_index(*, fresh=False):
    # Only the exact linked worktree Index. Never recursively chmod.
    path=Path(git(ENGINE,"rev-parse","--path-format=absolute","--git-path","index"))
    private_path(path)
    require(path.name=="index" and path.parent.parent==APP/".git/worktrees",
            "ENGINE_INDEX_PATH_CHANGED")
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        st=os.fstat(fd)
        require(stat.S_ISREG(st.st_mode) and st.st_uid==0 and st.st_nlink==1
                and not st.st_mode&0o022,"ENGINE_INDEX_PERMISSION")
        if fresh:
            import grp
            os.fchown(fd,0,grp.getgrnam("ytr").gr_gid)
            os.fchmod(fd,0o640)
        end=os.fstat(fd)
        check=path.lstat()
        require((st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns)==
                (end.st_dev,end.st_ino,end.st_size,end.st_mtime_ns)
                and (end.st_dev,end.st_ino)==(check.st_dev,check.st_ino),
                "ENGINE_INDEX_CHANGED")
    finally:
        os.close(fd)
    user("/usr/bin/python3","-I","-B","-c",
         "import os,sys;sys.exit(0 if os.access(sys.argv[1],os.R_OK) and not os.access(sys.argv[1],os.W_OK) else 1)",
         path,capture=True,timeout=30)
    require(not user("git","--no-optional-locks","-C",ENGINE,"status","--porcelain",
                     "--untracked-files=all",capture=True,timeout=60).stdout.strip(),
            "ENGINE_WORKER_TREE_DIRTY")


def domain(value):
    require(isinstance(value,str) and len(value)<=253 and "." in value and
            not value.endswith((".local",".localhost",".ts.net")) and
            re.search("[a-z]",value.split(".")[-1]) and all(
                re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?",x)
                for x in value.split(".")),"INVALID_PUBLIC_DOMAIN")
    return value

def resources():
    osr=platform.freedesktop_os_release() if sys.platform=="linux" else {}
    mem={}
    if Path("/proc/meminfo").is_file():
        mem={l.split(":")[0]:int(l.split()[1])*1024
             for l in Path("/proc/meminfo").read_text().splitlines()
             if l.startswith(("MemTotal:","MemAvailable:","SwapTotal:","SwapFree:"))}
    return {"os":osr.get("ID"),"version":osr.get("VERSION_ID"),
            "machine":platform.machine(),"cpu":os.cpu_count(),
            "ram_bytes":mem.get("MemTotal",0),"available_bytes":mem.get("MemAvailable",0),
            "swap_bytes":mem.get("SwapTotal",0),"swap_free_bytes":mem.get("SwapFree",0),
            "disk_free_bytes":shutil.disk_usage(ROOT if ROOT.exists() else "/").free,
            "systemd":Path("/run/systemd/system").is_dir()}

def target(low=False):
    r=resources()
    require(r["os"]=="ubuntu" and r["version"]=="24.04" and
            r["machine"]=="x86_64" and r["systemd"] and sys.version_info[:2]==(3,12),
            "UBUNTU_2404_AMD64_SYSTEMD_REQUIRED")
    require(r["cpu"]>=2 and r["ram_bytes"]>=int((1.5 if low else 3.5)*1024**3) and
            r["disk_free_bytes"]>=20*1024**3,"RESOURCE_FLOOR_NOT_MET")
    if low:
        # One MiB tolerance for kernel swap header on nominal 4 GiB swap.
        require(r["swap_bytes"]>=4*1024**3-1024**2 and
                Path("/sys/fs/cgroup/cgroup.controllers").is_file(),
                "LOW_MEMORY_SWAP_OR_CGROUP_REQUIRED")
    return r

def ci_acceptance(a):
    require(HEX.fullmatch(a.web_pin or "") and HEX.fullmatch(a.web_tree or "") and
            a.ci_run and a.ci_run.isdecimal(),"ACCEPTED_PIN_TREE_CI_REQUIRED")
    def get(path):
        url="https://api.github.com/repos/"+REPO+path
        with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"YTR-VPS"}),timeout=30) as f:
            return json.loads(f.read(4*1024*1024))
    result=get("/actions/runs/"+a.ci_run)
    require(result["conclusion"]=="success" and result["status"]=="completed"
            and result["repository"]["full_name"].lower()==REPO
            and result["name"]=="Public offline regression CI","CI_NOT_ACCEPTED")
    # A documentation-only run also succeeds; require that both test jobs really ran.
    tests=[j for j in get("/actions/runs/"+a.ci_run+"/jobs?per_page=100")["jobs"]
           if j["name"].startswith("offline-tests (")]
    require(all(j["conclusion"]=="success" for j in tests) and
            all(any(system in j["name"] for j in tests) for system in ("ubuntu","windows")),
            "CI_OFFLINE_TESTS_NOT_RUN")
    head=get("/git/commits/"+result["head_sha"])
    web=get("/git/commits/"+a.web_pin)
    require(head["tree"]["sha"]==a.web_tree==web["tree"]["sha"],"CI_TREE_MISMATCH")
    def reachable(branch):
        try:
            found=get("/compare/"+a.web_pin+"..."+branch)
        except urllib.error.HTTPError as error:
            if error.code==404: return False
            raise
        return found["status"] in ("ahead","identical") and found["merge_base_commit"]["sha"]==a.web_pin
    require(any(map(reachable,("main","agent/ytr-development"))),"WEB_PIN_NOT_ON_ACCEPTED_BRANCH")
    # Operator must additionally have independently accepted this CI.
    require(a.web_pin!="f9f60d9559f47c8627982c2c346d37c34ccd5747","OLD_TAILSCALE_PIN_BLOCKED")

def service(name):
    return run("systemctl","is-active","--quiet",name,capture=True,check=False).returncode==0

def verify_installed(launcher=True):
    """launcher=False: --upgrade runs this from the new checkout."""
    st=json.loads(STATE.read_text())
    pin(APP,st["web_pin"],st["web_tree"])
    low=st.get("runtime_profile","standard") in LOW_PROFILES
    pin(ENGINE,st["web_pin"] if low else PIN,st["web_tree"] if low else TREE)
    if low:
        engine_index()
    if CONF.exists():
        c=cfg()
        require(c.get("runtime_profile","standard")==st.get("runtime_profile","standard")
                and (not low or (c.get("engine_pin")==st["web_pin"]
                and c.get("engine_tree")==st["web_tree"]
                and c.get("media_retention")=="export_only")),"PROFILE_BINDING_CHANGED")
    require(not launcher or Path(__file__).read_bytes()==(APP/"scripts/ytr-vps-admin.py").read_bytes(),
            "LAUNCHER_SOURCE_CHANGED")
    require(st["schema"]=="ytr_vps_install_v1","INSTALLATION_STATE_INVALID")
    if st.get("agy_path"):
        exe=Path(st["agy_path"])
        require(exe.is_file() and hashlib.sha256(exe.read_bytes()).hexdigest()==st["agy_sha256"],"AGY_BINARY_CHANGED")
    return st

def install_packages(name,requirements,capture=False):
    py=ROOT/"environments"/name/"bin/python"
    run(py,"-m","pip","--isolated","--disable-pip-version-check","install",
        "--only-binary=:all:","-r",requirements,capture=capture,timeout=900)
    run(py,"-m","pip","check",capture=capture)

def install_profile(low):
    return "low_memory_v2" if low else "standard"

def install(a):
    target(a.low_memory)
    if STATE.exists():
        st=verify_installed()
        require(st["web_pin"]==a.web_pin and st["web_tree"]==a.web_tree
                and st["domain"]==a.domain and st["owner"]==a.owner
                and (st.get("runtime_profile") in LOW_PROFILES)==a.low_memory,"EXISTING_INSTALLATION_MISMATCH")
        print("BASE_ALREADY_INSTALLED; continue --login or --configure-domain")
        return
    # Deliberately fail closed on an interrupted fresh installation. No reset.
    require(not any(p.exists() or p.is_symlink() for p in (ROOT,ETC,HOME))
            and run("id","ytr",capture=True,check=False).returncode!=0
            and not any((UNIT_DIR/n).exists() for n in UNITS)
            and not shutil.which("caddy") and not shutil.which("fail2ban-client"),"FRESH_VPS_REQUIRED_OR_PARTIAL_INSTALL_PRESERVED")
    require(not any(service(n) for n in ("nginx","apache2","caddy")),"EXISTING_PROXY")
    for port in (80,443):
        with socket.socket() as s:
            try: s.bind(("0.0.0.0",port))
            except OSError: raise ValueError("PORT_IN_USE")
    ci_acceptance(a)
    source=Path(__file__).resolve().parents[1]
    pin(source,a.web_pin,a.web_tree)
    confirm("INSTALL-ACCEPTED-VPS")
    run("apt-get","update",timeout=600)
    # Mask the distro's default proxy before package installation. The YTR
    # proxy will only be exposed by the separately approved domain phase.
    run("systemctl","mask","caddy.service","fail2ban.service")
    run("apt-get","install","-y","--no-install-recommends","git","python3.12",
        "python3.12-venv","ffmpeg","curl","ca-certificates","dnsutils","unzip",
        "caddy","fail2ban","nftables",timeout=1800)
    run("useradd","--system","--create-home","--home-dir",HOME,"--shell","/usr/sbin/nologin","--user-group","ytr")
    os.chmod(HOME,0o700)
    # Public-to-local-users code/runtime directories must be traversable;
    # private data and configuration still receive explicit restrictive modes.
    os.umask(0o022)
    ROOT.mkdir(mode=0o755)
    ETC.mkdir(mode=0o750)
    # ytr needs config; Caddy uses a separate root:caddy child directory.
    # A traversable directory has no readable listing or sensitive contents.
    os.chmod(ETC,0o711)
    for p in (DATA,DATA/"source",DATA/"local",DATA/"archives"):
        p.mkdir(mode=0o700);shutil.chown(p,user="ytr",group="ytr")
    REPORT.mkdir(mode=0o700)
    (ROOT/"backups").mkdir(mode=0o700)
    run("git","clone","--no-checkout","--no-local",source,APP,timeout=300)
    run("git","-C",APP,"checkout","--detach",a.web_pin)
    engine_pin,engine_tree=(a.web_pin,a.web_tree) if a.low_memory else (PIN,TREE)
    run("git","-C",APP,"worktree","add","--detach",ENGINE,engine_pin)
    pin(APP,a.web_pin,a.web_tree);pin(ENGINE,engine_pin,engine_tree)
    if a.low_memory:
        engine_index(fresh=True)
    # Root-owned immutable code and venvs; package wheel install is explicit.
    for name,req in REQUIREMENTS:
        env=ROOT/"environments"/name
        run("python3.12","-m","venv",env,timeout=180)
        install_packages(name,APP/req)
        write(REPORT/(name+"-packages.txt"),
              run(env/"bin/python","-m","pip","freeze",capture=True).stdout)
    for name in UNITS:
        write(UNIT_DIR/name,(APP/"scripts"/name).read_text(),mode=0o644)
    run("systemctl","daemon-reload")
    save(STATE,{"schema":"ytr_vps_install_v1","web_pin":a.web_pin,"web_tree":a.web_tree,
                "ci_run":a.ci_run,"domain":a.domain,"owner":a.owner,"base_web_installed":True,
                "runtime_profile":install_profile(a.low_memory),
                "resources":resources(),"live_execution_authorized":False})
    print("BASE_WEB_INSTALLED; NO PROXY OR WORKER STARTED")

def tool_install(name,url,sha):
    # No shell lookup from untrusted inputs: only fixed command names.
    cp=run("runuser","-u","ytr","--","env","-i","HOME="+str(HOME),"PATH="+PATH,
           "which",name,capture=True,check=False)
    if cp.returncode==0:
        return Path(cp.stdout.strip())
    require(re.fullmatch(r"[0-9a-f]{64}",sha or ""),"REVIEWED_INSTALLER_SHA_REQUIRED:"+name)
    with tempfile.TemporaryDirectory(prefix="ytr-installer-") as tmp:
        os.chmod(tmp,0o755)
        file=Path(tmp)/"installer.sh"
        run("curl","--fail","--silent","--show-error","--location","--proto","=https",
            "--proto-redir","=https","--max-time","60","--output",file,url,timeout=75)
        require(hashlib.sha256(file.read_bytes()).hexdigest()==sha,"INSTALLER_HASH_CHANGED")
        os.chmod(file,0o644)
        confirm("INSTALL-"+name.upper())
        user("bash",file,timeout=600)
    return Path(user("which",name,capture=True).stdout.strip())

def login(a):
    verify_installed()
    require(not service("ytr-web-worker.service") and (not CONF.exists() or not cfg()["live_enabled"]),"STOP_WORKER_AND_DISABLE_LIVE_FIRST")
    agy=tool_install("agy","https://antigravity.google/cli/install.sh",a.agy_installer_sha)
    deno=tool_install("deno","https://deno.land/install.sh",a.deno_installer_sha)
    require(agy.name=="agy" and agy.is_file() and deno.is_file(),"NATIVE_RUNTIME_REQUIRED")
    version=user(agy,"--version",capture=True,timeout=30).stdout.strip()
    m=re.search(r"(\d+)\.(\d+)\.(\d+)",version)
    require(m and tuple(map(int,m.groups()))>=(1,5,27),"AGY_VERSION_UNSUPPORTED")
    confirm("LOGIN-EXISTING-SUBSCRIPTION")
    user(agy,"login","--no-browser")
    # Do not retain raw login status or quota stdout.
    user(agy,"login","--status",capture=True,timeout=30)
    st=json.loads(STATE.read_text())
    st.update(agy_path=str(agy),agy_version=m.group(0),
              agy_sha256=hashlib.sha256(agy.read_bytes()).hexdigest(),
              deno_version=user(deno,"--version",capture=True,timeout=30).stdout.splitlines()[0])
    save(STATE,st,replace=True)
    if not CONF.exists():
        settings=dict(data=str(DATA),engine=str(ENGINE),python=str(PY),agy=str(agy),
                      owner=st["owner"],origin="https://"+st["domain"],
                      access_mode="public_domain",live_enabled=False,gate0_accepted=False,
                      paid_credits_off_verified=False,exclusive_account_verified=False,
                      quota_group="",max_attempts=1,max_duration_s=300,queue_limit=1,
                      acceptance_video_id="")
        if st.get("runtime_profile") in LOW_PROFILES:
            settings.update(runtime_profile=st["runtime_profile"],media_retention="export_only",
                            engine_pin=st["web_pin"],engine_tree=st["web_tree"])
        write(CONF,"\n".join(k+" = "+json.dumps(v) for k,v in settings.items())+"\n",
              mode=0o640,group="ytr")
    require(cfg()["agy"]==str(agy),"AGY_PATH_CHANGED")
    quota()
    print("LOGIN_AND_QUOTA_OBSERVED; actual account/model/credit attestations still required")

def quota():
    code=("from ytresearch.web.config import load; from ytresearch.web import usage;"
          "from ytresearch.web.db import Store;c=load();q=usage.query(c);"
          "Store(c.db).snapshot(None,'VPS_GATE0',q);"
          "import json;print(json.dumps(q))")
    return json.loads(user(WEB,"-B","-c",code,capture=True,timeout=60).stdout)

def configure(a):
    st=verify_installed()
    require(CONF.exists() and not cfg()["live_enabled"] and not service("ytr-web-worker.service"),
            "LOGIN_FIRST_AND_LIVE_OFF")
    require(a.public_ip is not None,"PUBLIC_IPV4_REQUIRED")
    ip=ipaddress.ip_address(a.public_ip)
    require(ip.version==4 and ip.is_global,"PUBLIC_IPV4_REQUIRED")
    records={x[4][0] for x in socket.getaddrinfo(st["domain"],443,socket.AF_INET,socket.SOCK_STREAM)}
    require(records=={str(ip)},"DNS_A_MISMATCH")
    require(not run("dig","+short","AAAA",st["domain"],capture=True,timeout=20).stdout.strip(),
            "REMOVE_UNVERIFIED_AAAA")
    require(not any(p.exists() for p in (ETC/"Caddyfile",ETC/"proxy.env",
              FAIL2BAN/"filter.d/ytr-http-auth.conf",FAIL2BAN/"jail.d/ytr-http-auth.conf")),
            "EXISTING_PROXY_CONFIG_PRESERVED")
    confirm("EXPOSE-AUTHENTICATED-HTTPS")
    password=secrets.token_urlsafe(32)
    secret=secrets.token_hex(32)
    hashed=run("caddy","hash-password",input_text=password+"\n",capture=True,timeout=30).stdout.strip()
    require(re.fullmatch(r"\$2[aby]\$\d{2}\$[./A-Za-z0-9]{53}",hashed),"CADDY_HASH_INVALID")
    version=run("caddy","version",capture=True).stdout
    m=re.search(r"v?(\d+)\.(\d+)\.(\d+)",version)
    require(m and tuple(map(int,m.groups()))>=(2,6,0),"CADDY_VERSION_UNSUPPORTED")
    directive="basic_auth" if tuple(map(int,m.groups()))>=(2,8,0) else "basicauth"
    content=(APP/"config/ytr.Caddyfile.example").read_bytes()
    for k,v in {"DOMAIN":st["domain"],"OWNER":st["owner"],"PASSWORD_HASH":hashed,
                "PROXY_SECRET":secret,"AUTH_DIRECTIVE":directive}.items():
        content=content.replace(("@"+k+"@").encode(),v.encode())
    # A new exposure starts read-only; only activation opens it.
    content=fence_on(content)
    write(ETC/"proxy.env","YTR_PROXY_SECRET="+secret+"\n")
    write(ETC/"Caddyfile",content,mode=0o640,group="caddy")
    # Logs are created before validation/start; no credential headers/URI.
    log=private_path(LOG_DIR)
    log.mkdir(mode=0o750,exist_ok=True);shutil.chown(log,user="caddy",group="caddy")
    write(log/"access.log","",mode=0o640,owner="caddy",group="caddy")
    check_caddyfile(ETC/"Caddyfile",True)
    for source,dest in (("filter","filter.d"),("jail","jail.d")):
        write(FAIL2BAN/dest/"ytr-http-auth.conf",
              (APP/("config/ytr-fail2ban-"+source+".conf")).read_text(),mode=0o644)
    run("fail2ban-client","-t",capture=True,timeout=30)
    run("systemctl","unmask","fail2ban.service")
    run("systemctl","enable","--now","fail2ban.service")
    run("fail2ban-client","reload",capture=True,timeout=30)
    run("fail2ban-client","status","ytr-http-auth",capture=True,timeout=30)
    # Display once on the local interactive terminal only; no report/log.
    print("Save the generated Web password in a password manager NOW:",flush=True)
    print(password,flush=True)
    confirm("PASSWORD-SAVED")
    run("systemctl","enable","--now","ytr-web.socket")
    run("systemctl","enable","--now","ytr-caddy.service")
    print("HTTPS configuration started; external certificate/auth verification still required.")

def https(path,method="GET",headers=None,body=None):
    host=json.loads(STATE.read_text())["domain"]
    c=http.client.HTTPSConnection(host,443,timeout=120,context=ssl.create_default_context())
    c.request(method,path,body=body,headers=headers or {})
    return c,c.getresponse()

def request(path,expected,headers=None,method="GET",body=None):
    c,r=https(path,method,headers,body)
    try:
        require(r.status==expected,"HTTPS_STATUS_MISMATCH")
        return r.read(16*1024*1024)
    finally:
        c.close()

def auth():
    st=json.loads(STATE.read_text())
    password=getpass.getpass("Web password (not stored): ")
    return {"Authorization":"Basic "+base64.b64encode((st["owner"]+":"+password).encode()).decode()}

def memory_sample():
    out={}
    for name in ("ytr-web.service","ytr-web-worker.service","ytr-caddy.service"):
        group=run("systemctl","show","-p","ControlGroup","--value",name,capture=True).stdout.strip()
        if not group.startswith("/") or ".." in Path(group).parts:
            out[name]=None
            continue
        root=Path("/sys/fs/cgroup")/group.lstrip("/")
        out[name]={p:(root/p).read_text().strip() if (root/p).is_file() else None
                   for p in ("memory.current","memory.peak","memory.swap.current","memory.events")}
    return out

def socket_request(method,path,headers,body=b""):
    """(status, body) straight from the Web's Unix socket, behind the proxy."""
    head=[method+" "+path+" HTTP/1.1",*(k+": "+v for k,v in headers.items()),
          "Content-Length: "+str(len(body)),"Connection: close","",""]
    s=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);s.settimeout(15)
    try:
        s.connect(str(SOCKET_PATH))
        s.sendall("\r\n".join(head).encode()+body)
        reply=b""
        while chunk:=s.recv(4096):
            reply+=chunk
            require(len(reply)<=65536,"SOCKET_RESPONSE_INVALID")
    finally: s.close()
    line,_,rest=reply.partition(b"\r\n")
    parts=line.split()
    require(len(parts)>1 and parts[1].isdigit(),"SOCKET_RESPONSE_INVALID")
    return int(parts[1]),rest.partition(b"\r\n\r\n")[2]

def proxy_secret():
    """Private; callers must never print, log or store it."""
    found=re.search(r"^YTR_PROXY_SECRET=([0-9a-f]{64})$",(ETC/"proxy.env").read_text(),re.M)
    require(found,"PROXY_SECRET_UNAVAILABLE")
    return found.group(1)

def stored_export():
    """The DB job with the largest finished export; no submission is needed."""
    best=None
    for row in dbrows():
        try:
            export=json.loads(row["result"])["export"]
            size=int(export["size_bytes"])
        except (TypeError,KeyError,ValueError):
            continue
        if best is None or size>best["export"]["size_bytes"]:
            best={"id":row["id"],"export":export}
    require(best,"EXISTING_JOB_REQUIRED")
    return best

# Runs inside the transient unit, so the peaks cover the whole measurement.
MEASURE_WRAPPER="""
import json,subprocess,sys
from pathlib import Path
cp=subprocess.run([sys.executable,'-B','-m','ytresearch.web.resource_check',*sys.argv[1:]],
                  capture_output=True,text=True)
own=Path('/proc/self/cgroup').read_text().split('::',1)[1].strip().lstrip('/')
group=Path('/sys/fs/cgroup')/own
def read(name):
    return (group/name).read_text().strip() if (group/name).is_file() else None
lines=cp.stdout.strip().splitlines()
print(json.dumps({'exit':cp.returncode,'output':lines[-1] if lines else '',
    'cgroup':{n:read(n) for n in ('memory.peak','memory.swap.peak','memory.events')}}))
"""
WORKER_LIMITS=("User","Group","Environment","NoNewPrivileges","MemoryAccounting","MemoryHigh",
               "MemoryMax","MemorySwapMax","CPUQuota","PrivateTmp","ProtectSystem","ProtectHome",
               "ReadWritePaths","UMask","KillMode")

def measure(a):
    """Synthetic offline encode/export on this host with the Worker's limits."""
    st=verify_installed()
    require_live_off("MEASURE_REQUIRES_LIVE_OFF")
    require(1<=a.duration_s<=1800 and 1<=a.size_mib<=2048,"INVALID_MEASUREMENT_BOUNDS")
    limits=[l.strip() for l in (UNIT_DIR/WORKER).read_text().splitlines()
            if l.split("=",1)[0].strip() in WORKER_LIMITS]
    require("User=ytr" in limits,"WORKER_UNIT_UNEXPECTED")
    token=secrets.token_hex(8)
    unit="ytr-measure-"+token+".service"
    work=DATA/("measure-"+token)
    properties=[*limits,"PrivateNetwork=true","OOMPolicy=continue","RuntimeMaxSec=21600",
                "WorkingDirectory="+str(APP)]
    work.mkdir(mode=0o700)
    try:
        shutil.chown(work,user="ytr",group="ytr")
        try:
            out=run("systemd-run","--wait","--pipe","--collect","--quiet","--unit="+unit,
                    *(x for p in properties for x in ("-p",p)),
                    PY,"-B","-c",MEASURE_WRAPPER,"--work",work,
                    "--duration-s",a.duration_s,"--size-mib",a.size_mib,
                    capture=True,timeout=21900).stdout
        except BaseException:
            ignore_signals()
            run("systemctl","stop",unit,check=False)
            raise
    finally:
        # Only the synthetic files this command created.
        shutil.rmtree(work)
    try:
        wrapped=json.loads(out.strip().splitlines()[-1])
        measurement=json.loads(wrapped["output"])
        passed=wrapped["exit"]==0 and measurement["status"]=="PASS"
        cgroup=wrapped["cgroup"]
    except (IndexError,ValueError,KeyError,TypeError):
        raise ValueError("MEASUREMENT_FAILED") from None
    report={"schema":"ytr_resource_v1","web_pin":st["web_pin"],"web_tree":st["web_tree"],
            "measured_at":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),
            "duration_s":a.duration_s,"size_mib":a.size_mib,
            "measurement":measurement,"cgroup":cgroup,"resources":resources()}
    save(REPORT/"resource.json",report,replace=True)
    print(json.dumps(report,indent=2))
    require(passed and re.search(r"^oom_kill 0$",cgroup.get("memory.events") or "",re.M),
            "MEASUREMENT_NOT_PASSED")

def require_measurement(st):
    """A --measure run on this host, for this pin, without OOM kills."""
    try:
        report=json.loads((REPORT/"resource.json").read_text())
        matches=(report["web_pin"]==st["web_pin"] and report["web_tree"]==st["web_tree"]
                 and report["measurement"]["status"]=="PASS"
                 and re.search(r"^oom_kill 0$",report["cgroup"]["memory.events"],re.M))
    except (OSError,ValueError,KeyError,TypeError):
        matches=False
    require(matches,"RESOURCE_MEASUREMENT_REQUIRED")

def verify(a):
    st=verify_installed()
    require(not cfg()["live_enabled"] and not service("ytr-web-worker.service"),"VERIFY_REQUIRES_LIVE_OFF")
    require(service("ytr-caddy.service") and service("ytr-web.socket"),"PROXY_NOT_RUNNING")
    low=st.get("runtime_profile") in LOW_PROFILES
    if low:
        require_measurement(st)
    require(a.reuse_job is None or re.fullmatch(r"[0-9a-f]{64}",a.reuse_job),"EXISTING_JOB_REQUIRED")
    stored=None if a.reuse_job else stored_export()
    fenced=fence_state((ETC/"Caddyfile").read_bytes())
    headers=auth()
    # Fail closed on bad TLS, redirect, missing owner authorization or spoof.
    request("/api/v1/health",401)
    request("/api/v1/health",401,{"X-YTR-Owner":st["owner"],"X-YTR-Proxy-Secret":"0"*64})
    health=json.loads(request("/api/v1/health",200,headers))
    require(not health["live_config_enabled"],"LIVE_MUST_BE_OFF")
    cross_site={"Origin":"https://invalid.example.com","X-YTR-Action":"1","Content-Type":"application/json"}
    # A fenced ingress answers every write with 405 before the application.
    request("/api/v1/jobs",405 if fenced else 403,{**headers,**cross_site},"POST",b"{}")
    # Direct socket access still requires private proxy secret.
    private={"Host":st["domain"],"X-YTR-Owner":st["owner"]}
    require(socket_request("GET","/api/v1/health",private)[0]==403,"DIRECT_SOCKET_AUTH_FAILED")
    if fenced:
        status,body=socket_request("POST","/api/v1/jobs",
            {**private,"X-YTR-Proxy-Secret":proxy_secret(),**cross_site},b"{}")
        require(status==403 and b"CSRF_REJECTED" in body,"CSRF_CHECK_FAILED")
    require(not run("ss","-ltnH","sport = :8000",capture=True).stdout.strip(),"BACKEND_TCP_EXPOSED")
    run("fail2ban-client","status","ytr-http-auth",capture=True,timeout=30)
    # Validate actual access-log format against the installed filter.
    matches=run("fail2ban-regex","/var/log/ytr-caddy/access.log",
                "/etc/fail2ban/filter.d/ytr-http-auth.conf",capture=True,timeout=30).stdout
    require(re.search(r"\b[1-9]\d* matched\b",matches),"LOGIN_ABUSE_FILTER_NOT_PROVEN")
    q=quota()
    # Existing private job.json and full ordinary export must be copied intact
    # by owner; no source MP4 is needed for this read-only reuse path.
    reuse_code="""
import sys,json
from ytresearch.web.config import load
from ytresearch.web.db import Store
from ytresearch.web.engine import Engine,normalize
from ytresearch.web.worker import Worker,worker_lock
from ytresearch import research_batch as b
from pathlib import Path
c=load();s=Store(c.db);key=sys.argv[1]
with worker_lock(c.data):
    raw=b.read_bytes(b.safe_path(c.root,Path('av-manual')/key/'job.json'))
    if b.digest(raw)!=key: raise ValueError('JOB_CHANGED')
    vid=b.parse_json(raw)['source']['video_id']
    vid,url=normalize('https://www.youtube.com/watch?v='+vid)
    e=Engine(c);prior=e.existing(vid)
    if not prior or prior[0]!=key: raise ValueError('NO_EXACT_EXISTING_EXPORT')
    if any(j['state'] in ('QUEUED_PREPARE','PREPARING','WAITING_APPROVAL','QUEUED_RUN','RUNNING_AGY','EXPORTING','PACKAGING') for j in s.list(100)): raise ValueError('QUEUE_NOT_EMPTY')
    j,_=s.submit(vid,url,c.queue_limit)
    if j['result'] is None: Worker(c,s,e).once()
    j=s.get(j['id'])
    if not j['result'] or j['attempts'] or j['frames']: raise ValueError('REUSE_FAILED')
    print(json.dumps({'id':j['id'],'export':j['result']['export']}))
"""
    reuse=stored or json.loads(user(WEB,"-B","-c",reuse_code,a.reuse_job,capture=True,timeout=300).stdout)
    prefix="/api/v1/jobs/"+reuse["id"]
    result=json.loads(request(prefix+"/result",200,headers))
    require(result["export"]==reuse["export"],"RESULT_CHANGED")
    require(reuse["export"]["size_bytes"]>=100_000_000,"LARGE_EXPORT_REQUIRED")
    c,r=https(prefix+"/download",headers=headers)
    try:
        require(r.status==200,"DOWNLOAD_FAILED")
        h=hashlib.sha256();size=0
        while chunk:=r.read(1024*1024):
            h.update(chunk);size+=len(chunk)
        require(h.hexdigest()==reuse["export"]["zip_sha256"] and size==reuse["export"]["size_bytes"],"DOWNLOAD_HASH_CHANGED")
    finally: c.close()
    run("systemctl","restart","ytr-web.service")
    request(prefix+"/result",200,headers)
    quota()
    confirm("PC-MOBILE-HTTPS-AND-FIREWALL-VERIFIED")
    if low:
        # The measurement report matched above; quality is still the owner's
        # judgement, so this attestation is not an automatic certificate.
        target(True)
        confirm("LOW-MEMORY-OFFLINE-QUALITY-AND-RESOURCES-VERIFIED")
    save(REPORT/"preflight.json",{"schema":"ytr_vps_preflight_v1","web_pin":st["web_pin"],
         "web_tree":st["web_tree"],"domain":st["domain"],"quota_observed":True,
         "existing_zip_sha256":h.hexdigest(),"existing_zip_bytes":size,
         "owner_external_access_attested":True,"login_abuse_filter_matched":True,
         "low_memory_offline_attested":low,"resources":resources(),
         "memory_observation":memory_sample() if low else None,
         "live_execution_authorized":False},replace=(REPORT/"preflight.json").exists())
    print("NO_INFERENCE_PREFLIGHT_VERIFIED; separate activation required")

def database():
    """Read-only connection that is closed on exit."""
    return contextlib.closing(sqlite3.connect((DATA/"web.sqlite3").resolve().as_uri()+"?mode=ro",uri=True))

def dbrows():
    with database() as c:
        c.row_factory=sqlite3.Row
        return [dict(r) for r in c.execute("SELECT * FROM jobs")]

def held(row):
    """Queue-wide hold: the v2 flag, or the version 1 error conditions."""
    if "hold" in row:
        return bool(row["hold"])
    return row["state"]=="REVIEW_REQUIRED" and (row["error"]=="INTERRUPTED_NO_REPLAY" or
           (row["error"]=="OPERATION_STOPPED_NO_RETRY" and row["attempts"]>0))

def unfinished():
    return [r for r in dbrows() if r["state"] in PENDING or held(r)]

def live_off():
    """Converge on Live OFF: Worker stopped, live_enabled=false, fence on,
    Web and Caddy running. Every step is tried; any failure closes ingress."""
    ignore_signals()
    failed=[]
    def step(name,action):
        try:
            action()
        except Exception:
            failed.append(name)
    def stop_worker():
        run("systemctl","disable","--now",WORKER)
        require(not service(WORKER),"WORKER_STILL_RUNNING")
    step("WORKER",stop_worker)
    step("CONFIG",lambda: set_cfg({"live_enabled":False}))
    # Web restarts so it reads the new configuration; Caddy requires the socket.
    step("SERVICES",lambda: run("systemctl","stop","ytr-web.service","ytr-web.socket"))
    step("WEB",lambda: run("systemctl","start","ytr-web.socket"))
    step("FENCE",lambda: apply_fence(True))
    if failed:
        run("systemctl","stop","ytr-caddy.service","ytr-web.service","ytr-web.socket",check=False)
        raise ValueError("LIVE_OFF_RECOVERY_FAILED:"+"-".join(failed))

def deactivate(a):
    require(STATE.exists() and CONF.exists(),"NOT_INSTALLED")
    try:
        busy=(DATA/"web.sqlite3").exists() and any(r["state"] in ACTIVE for r in dbrows())
    except sqlite3.Error:
        busy=True
    if busy:
        require(a.interrupt_active,"ACTIVE_JOB_PRESENT")
        confirm("INTERRUPT-ACTIVE-JOB")
    live_off()
    print("LIVE_OFF; Worker disabled, ingress is GET/HEAD only")

def require_live_off(code):
    require(CONF.exists() and not cfg()["live_enabled"] and not service(WORKER),code)

def services_stop():
    """Stop every YTR unit, for example before credential registration."""
    require_live_off("SERVICES_STOP_REQUIRES_LIVE_OFF")
    run("systemctl","stop",*UNITS)
    print("YTR_UNITS_STOPPED")

def services_start():
    verify_installed()
    require_live_off("SERVICES_START_REQUIRES_LIVE_OFF")
    run("systemctl","start","ytr-web.socket")
    apply_fence(True)
    print("WEB_AND_PROXY_STARTED_LIVE_OFF; ingress is GET/HEAD only")

# Runs as ytr from the verified APP. The Worker's own lock and recovery come
# first: an interrupted submission stays recorded and is never sent again.
SETTLE_JOBS="""
from ytresearch.web.worker import load,worker_lock
from ytresearch.web.db import PENDING,Store
c=load()
with worker_lock(c.data):
    s=Store(c.db);s.reconcile()
    with s.reading() as db:
        rows=[tuple(r) for r in db.execute('SELECT id,hold FROM jobs WHERE hold=1 OR state IN (?,?,?)',PENDING)]
    for key,hold in rows:
        if hold: s.release_hold(key)
        else: s.cancel(key)
"""

def settle_jobs():
    """Close what Live OFF left open; the fence also blocks the Web's own buttons."""
    verify_installed()
    require_live_off("SETTLE_REQUIRES_LIVE_OFF")
    rows=unfinished()
    if not rows:
        print("NO_OPEN_JOBS")
        return
    print(json.dumps([{"id":r["id"],"state":r["state"],"hold":held(r)} for r in rows],indent=2))
    confirm("CANCEL-OPEN-JOBS-AND-RELEASE-HOLDS")
    user(WEB,"-B","-c",SETTLE_JOBS,capture=True,timeout=300)
    require(not unfinished(),"OPEN_JOBS_REMAIN")
    print("OPEN_JOBS_CLOSED; results and submission records are unchanged")

def require_preflight(st):
    """The last preflight belongs to the installed pin."""
    pre=json.loads((REPORT/"preflight.json").read_text())
    require(all(pre[k]==st[k] for k in ("web_pin","web_tree","domain")),"PREFLIGHT_CHANGED")
    if st.get("runtime_profile") in LOW_PROFILES:
        require(pre.get("low_memory_offline_attested") is True,"LOW_MEMORY_PREFLIGHT_REQUIRED")

def credentials_consistent(c):
    """Credential file and drop-in match the configured mode; contents are never shown."""
    pending=AUTH_DIR/"operation.pending"
    if pending.exists() or pending.is_symlink():
        return False
    if c.get("youtube_auth_mode","anonymous")!="owner_cookie":
        return not AUTH_DROP.exists()
    sys.path.insert(0,str(APP))
    from ytresearch.web import credential_files as cf
    cf.validate_file(AUTH_DIR/"youtube.cookies",uid=0)
    return AUTH_DROP.read_text()==AUTH_TEXT

def readiness():
    """Read-only report of every item. No provider or usage request."""
    checks={};observed={}
    def check(name,action):
        try:
            checks[name]="PASS" if action() else "FAIL"
        except Exception:
            # Only the result is printed; exception text may carry paths.
            checks[name]="FAIL"
    def state():
        return json.loads(STATE.read_text())
    def db_integrity():
        with database() as db:
            return [r[0] for r in db.execute("PRAGMA integrity_check")]==["ok"]
    def db_version():
        with database() as db:
            observed["db_user_version"]=version=db.execute("PRAGMA user_version").fetchone()[0]
        return version==2 if state().get("runtime_profile")=="low_memory_v2" else version in (0,1,2)
    def disk():
        c=cfg()
        limit=c.get("source_limit_mib",1024 if c.get("runtime_profile")=="low_memory_v2" else 512)
        return resources()["disk_free_bytes"]>=21*1024**3+2*limit*1024**2
    def memory():
        r=resources()
        return r["available_bytes"]>=MEMORY_FLOOR and r["swap_free_bytes"]>=SWAP_FLOOR
    check("pin_tree",lambda: verify_installed())
    check("live_off",lambda: cfg()["live_enabled"] is False)
    check("worker_stopped",lambda: not service(WORKER))
    check("services",lambda: service("ytr-web.socket") and service("ytr-caddy.service"))
    check("fence",lambda: fence_state((ETC/"Caddyfile").read_bytes()))
    check("db_integrity",db_integrity)
    check("db_version",db_version)
    check("queue",lambda: not unfinished())
    check("disk",disk)
    check("memory",memory)
    check("credentials",lambda: credentials_consistent(cfg()))
    check("preflight",lambda: require_preflight(state()) is None)
    # Only the owner or a provider request can establish these.
    for name in ("usage_current","paid_credits_off","exclusive_account","agy_login","youtube_access"):
        checks[name]="UNVERIFIED"
    try:
        observed["web_pin"]=state()["web_pin"]
        with database() as db:
            row=db.execute("SELECT captured_at FROM usage_snapshots ORDER BY id DESC LIMIT 1").fetchone()
        observed["last_usage_observation"]=row[0] if row else None
    except Exception:
        observed.setdefault("last_usage_observation",None)
    print(json.dumps({"schema":"ytr_readiness_v1","checks":checks,"observed":observed},indent=2))

def slot_used(path):
    """Whether the slot's video may have reached AGY; unclear records count as used."""
    video=json.loads(path.read_text())["video_id"]
    return any(r["video_id"]==video and (r["attempts"] or r.get("external_stage") not in
               ("NONE","METADATA_REQUESTED","DOWNLOAD_REQUESTED")) for r in dbrows())

def set_aside(path):
    path.replace(path.with_name("failed-"+secrets.token_hex(8)+"-"+path.name))

def activate(a):
    st=verify_installed()
    require(not cfg()["live_enabled"] and not service(WORKER),"LIVE_ALREADY_ENABLED")
    require(not (AUTH_DIR/"operation.pending").exists() and not (AUTH_DIR/"operation.pending").is_symlink(),
            "AUTH_OPERATION_REVIEW_REQUIRED")
    if cfg().get("youtube_auth_mode")=="owner_cookie":
        sys.path.insert(0,str(APP))
        from ytresearch.web import credential_files as cf
        cf.validate_file(AUTH_DIR/"youtube.cookies",uid=0)
        require(AUTH_DROP.is_file() and not AUTH_DROP.is_symlink() and AUTH_DROP.read_text()==AUTH_TEXT,
                "AUTH_DROPIN_REQUIRED")
    require_preflight(st)
    profile=st.get("runtime_profile","standard")
    low=profile in LOW_PROFILES
    if low:
        r=target(True)
        # Check before the one-time slot is issued, not after the Worker has
        # consumed the video identity.
        require(r["available_bytes"]>=MEMORY_FLOOR and r["swap_free_bytes"]>=SWAP_FLOOR,
                "LOW_MEMORY_HEADROOM_BLOCKED")
    require(service("ytr-caddy.service") and service("ytr-web.socket"),"PROXY_NOT_RUNNING")
    require(not unfinished(),"QUEUE_OR_HOLD_PRESENT")
    slot=REPORT/"activation.json"
    chunks=1 if a.production else a.max_chunks
    require(1<=chunks<=6,"INVALID_MAX_CHUNKS")
    require(chunks==1 or profile=="low_memory_v2","MAX_CHUNKS_REQUIRES_LOW_MEMORY_V2")
    q=quota()
    require(a.quota_group and {r["window"] for r in q["buckets"] if r["group"]==a.quota_group
            and r["remaining_fraction"]>0 and r["reset_time"]}=={"weekly","5h"},"QUOTA_GROUP_NOT_READY")
    confirm("ACCOUNT-CARBON-HIGH-CREDITS-OFF-EXCLUSIVE-VERIFIED")
    if a.production:
        accepted=json.loads((REPORT/"operation.json").read_text())
        require(accepted["web_pin"]==st["web_pin"] and accepted["operational_acceptance"],"OPERATION_ACCEPTANCE_REQUIRED")
        confirm("ENABLE-NORMAL-OWNER-OPERATION")
        values=dict(acceptance_video_id="",max_attempts=6,max_duration_s=1800,queue_limit=10)
        if profile=="low_memory_v1":
            values.update(max_attempts=1,max_duration_s=300,queue_limit=1)
        elif profile=="low_memory_v2":
            values["source_limit_mib"]=1024
    else:
        require(a.video_id and VID.fullmatch(a.video_id) and not any(r["video_id"]==a.video_id for r in dbrows()),"NEW_ACCEPTANCE_VIDEO_REQUIRED")
        require(not slot.exists() or not slot_used(slot),"ACCEPTANCE_SLOT_ALREADY_ISSUED")
        confirm("ENABLE-ONE-ACCEPTANCE-VIDEO")
        values=dict(acceptance_video_id=a.video_id,max_attempts=chunks,max_duration_s=300*chunks,queue_limit=1)
    issued=[]
    try:
        if not a.production:
            if slot.exists():
                set_aside(slot)
            save(slot,{"web_pin":st["web_pin"],"video_id":a.video_id,
                 "max_program_attempts":chunks,"separate_web_approval_required":True})
            issued.append(slot)
        # Stop the ingress and socket before final queue check; no
        # pre-activation requests can race the single-video acceptance limit.
        run("systemctl","stop","ytr-caddy.service","ytr-web.service","ytr-web.socket")
        require(not any(r["state"] in PENDING for r in dbrows()),"QUEUE_CHANGED_BEFORE_ACTIVATION")
        set_cfg(dict(values,live_enabled=True,gate0_accepted=True,paid_credits_off_verified=True,
                     exclusive_account_verified=True,quota_group=a.quota_group))
        run("systemctl","start","ytr-web.socket")
        run("systemctl","enable","--now",WORKER)
        if low and not a.production:
            invocation=run("systemctl","show","-p","InvocationID","--value",
                           WORKER,capture=True).stdout.strip()
            require(re.fullmatch(r"[0-9a-f]{32}",invocation) and invocation!="0"*32,
                    "WORKER_INVOCATION_UNAVAILABLE")
            save(REPORT/"activation-runtime.json",{"invocation_id":invocation,
                 "memory_observation":memory_sample(),"resources":resources()},replace=True)
            issued.append(REPORT/"activation-runtime.json")
        # Last step: only now does the ingress accept mutations.
        apply_fence(False)
    except BaseException:
        live_off()
        # No submission happened, so keep the records but free the single slot.
        if issued and not any(r["video_id"]==a.video_id for r in dbrows()):
            for path in issued:
                set_aside(path)
        raise
    print("WORKER_ENABLED; submit only authorized URL and approve exact prepared plan in Web")

def accept():
    st=verify_installed()
    slot=json.loads((REPORT/"activation.json").read_text())
    require(cfg()["acceptance_video_id"]==slot["video_id"],"ACCEPTANCE_SLOT_CHANGED")
    rows=[r for r in dbrows() if r["video_id"]==slot["video_id"]]
    require(len(rows)==1 and rows[0]["state"]=="REVIEW_REQUIRED" and rows[0]["result"]
            and not held(rows[0]),"BOUNDED_RESULT_NOT_READY")
    j=rows[0];result=json.loads(j["result"])
    planned=len(json.loads(j["plan"] or "{}").get("indices",[]))
    require(1<=planned<=slot["max_program_attempts"] and j["attempts"]==planned
            and j["frames"]==planned,"BOUNDED_RESULT_NOT_READY")
    require(result["export"]["integrity_verified"] and result["usage"]["before"] and
            result["usage"]["after"],"ACCEPTANCE_EVIDENCE_INCOMPLETE")
    headers=auth()
    prefix="/api/v1/jobs/"+j["id"]
    require(json.loads(request(prefix+"/result",200,headers))==result,"RESULT_CHANGED")
    conn,response=https(prefix+"/download",headers=headers)
    try:
        require(response.status==200,"DOWNLOAD_FAILED")
        h=hashlib.sha256();n=0
        while block:=response.read(1024*1024): h.update(block);n+=len(block)
        require(h.hexdigest()==result["export"]["zip_sha256"] and n==result["export"]["size_bytes"],"DOWNLOAD_HASH_CHANGED")
    finally: conn.close()
    low=st.get("runtime_profile") in LOW_PROFILES
    memory=None
    if low:
        # Wait for the worker's retirement receipt, not just DB completion.
        root=DATA/"local"/"av-manual"/j["ytr_job_id"]
        receipt=json.loads((root/"retention-result.json").read_text())
        require(receipt["status"]=="MEDIA_RETIRED_EXPORT_PRESERVED","RETIREMENT_NOT_VERIFIED")
        memory=memory_sample()
        worker=memory.get("ytr-web-worker.service") or {}
        events=dict(x.split() for x in (worker.get("memory.events") or "").splitlines())
        require("oom" in events and "oom_kill" in events and
                all(int(events.get(k,"0"))==0 for k in ("oom","oom_kill","oom_group_kill")) and
                str(worker.get("memory.peak")).isdecimal() and
                str(worker.get("memory.swap.current")).isdecimal(),"WORKER_OOM_OR_MEMORY_UNVERIFIED")
        activation=json.loads((REPORT/"activation-runtime.json").read_text())
        invocation=run("systemctl","show","-p","InvocationID","--value",
                       "ytr-web-worker.service",capture=True).stdout.strip()
        require(activation["invocation_id"]==invocation,"WORKER_RESTARTED_DURING_ACCEPTANCE")
        confirm("LOW-MEMORY-PEAK-SWAP-QUALITY-AND-RETIREMENT-REVIEWED")
    confirm("OWNER-REVIEWED-ALL-15-AC-AND-EXTERNAL-DOWNLOAD")
    try:
        # First: with the Worker stopped, its memory evidence cannot be read again.
        save(REPORT/"operation.json",{"schema":"ytr_vps_operation_v1","web_pin":st["web_pin"],
             "video_id":slot["video_id"],"program_attempts":planned,"operational_acceptance":True,
             "zip_sha256":result["export"]["zip_sha256"],"actual_accuracy_verified":False,
             "owner_attestation":True,"low_memory_owner_attestation":low,
             "memory_observation":memory,"live_execution_authorized":False})
    finally:
        live_off()
    print("BOUNDED_ACCEPTANCE_RECORDED; normal operation requires --activate --production")

def backup():
    verify_installed()
    require(not service("ytr-web-worker.service"),"STOP_WORKER_FIRST")
    confirm("BACKUP-PRIVATE-DATA")
    # Disable all Web mutations before making a consistent DB/data copy.
    run("systemctl","stop","ytr-caddy.service","ytr-web.service","ytr-web.socket")
    dest=ROOT/"backups"/("ytr-"+time.strftime("%Y%m%dT%H%M%SZ",time.gmtime())+".tar.gz")
    require(not dest.exists(),"BACKUP_EXISTS")
    fd=os.open(dest,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    os.close(fd)
    run("tar","--exclude=etc/ytr/credentials","-czf",dest,"-C","/","srv/ytr/data","srv/ytr/acceptance","etc/ytr",timeout=7200)
    # Credentials in /var/lib/ytr and TLS keys deliberately excluded.
    print("PRIVATE_BACKUP_CREATED; services stopped, inspect then restart explicitly")

def checkout(commit,tree,repair=False):
    """Both checkouts of a low-memory host move together.

    A checkout cut short leaves HEAD old and some files new, and git would keep
    those. The installation had no untracked files, so repair removes only what
    that checkout added; ignored files stay."""
    for path in (APP,ENGINE):
        if repair:
            for name in ("index.lock","HEAD.lock"):
                Path(git(path,"rev-parse","--path-format=absolute","--git-path",name)).unlink(missing_ok=True)
            run("git","-C",path,"checkout","--force","--detach",commit)
            run("git","-C",path,"clean","-fdq")
        else:
            run("git","-C",path,"checkout","--detach",commit)
        pin(path,commit,tree)
    engine_index(fresh=True)

def upgrade(a):
    """Move an installed low-memory host to a new accepted pin, or back out.
    Research data (data/source, data/local, data/archives) is never touched."""
    st=verify_installed(launcher=False)
    require(st.get("runtime_profile") in LOW_PROFILES,"UPGRADE_REQUIRES_LOW_MEMORY")
    database_path=DATA/"web.sqlite3"
    require(CONF.exists() and database_path.is_file(),"UPGRADE_REQUIRES_CONFIGURED_HOST")
    require_live_off("UPGRADE_REQUIRES_LIVE_OFF")
    # Open jobs are carried over: older releases have no --settle-jobs, and
    # --activate still refuses until the owner closes them.
    if a.web_pin==st["web_pin"]:
        print("ALREADY_AT_PIN")
        return
    ci_acceptance(a)
    source=Path(__file__).resolve().parents[1]
    require(source!=APP.resolve(),"UPGRADE_SOURCE_MUST_BE_SEPARATE")
    pin(source,a.web_pin,a.web_tree)
    proxy=(ETC/"Caddyfile").read_bytes()
    new_proxy=fence_on(body_limits(proxy))
    originals={p:p.read_bytes() for p in (STATE,CONF,*(UNIT_DIR/n for n in UNITS))}
    requirements={req:(APP/req).read_bytes() for _,req in REQUIREMENTS}
    confirm("UPGRADE-INSTALLATION")

    keep=ROOT/"backups"/("upgrade-"+time.strftime("%Y%m%dT%H%M%SZ",time.gmtime())+"-"+secrets.token_hex(4))
    history=REPORT/"history"/st["web_pin"]
    moved=[];undo=[]

    def stop_units():
        run("systemctl","stop",*UNITS)
    def restore(path,mode,group="root"):
        write(path,originals[path],mode=mode,group=group,replace=True)
    def restore_units():
        for name in UNITS:
            restore(UNIT_DIR/name,0o644)
        run("systemctl","daemon-reload")
    def restore_database():
        # The half-migrated files are kept beside the backup, not deleted.
        for suffix in ("","-wal","-shm","-journal"):
            path=DATA/("web.sqlite3"+suffix)
            if path.exists():
                shutil.move(path,keep/("failed-web.sqlite3"+suffix))
        write(database_path,(keep/"web.sqlite3").read_bytes(),mode=0o600,owner="ytr",group="ytr")
    def restore_reports():
        for path,dest in moved:
            if dest.exists():
                dest.replace(path)

    mask=os.umask(0o022)  # ytr must be able to read the new code.
    try:
        stop_units()
        keep.parent.mkdir(mode=0o700,exist_ok=True)
        keep.mkdir(mode=0o700)
        # Same rule as --backup: /etc/ytr/credentials is never copied.
        for path,data in originals.items():
            write(keep/path.name,data)
        write(keep/"Caddyfile",proxy)
        for name,data in requirements.items():
            write(keep/name,data)
        with database() as current, contextlib.closing(sqlite3.connect(keep/"web.sqlite3")) as copy:
            current.backup(copy)
        os.chmod(keep/"web.sqlite3",0o600)

        undo.append(("CHECKOUT",lambda: checkout(st["web_pin"],st["web_tree"],repair=True)))
        run("git","-C",APP,"fetch","--no-tags",source,"HEAD",timeout=300)
        checkout(a.web_pin,a.web_tree)
        changed=[(n,r) for n,r in REQUIREMENTS if (APP/r).read_bytes()!=requirements[r]]
        if changed:
            undo.append(("PACKAGES",lambda: [install_packages(n,keep/r,True) for n,r in changed]))
            for name,req in changed:
                install_packages(name,APP/req)
        undo.append(("UNITS",restore_units))
        for name in UNITS:
            write(UNIT_DIR/name,(APP/"scripts"/name).read_bytes(),mode=0o644,replace=True)
        run("systemctl","daemon-reload")
        undo.append(("DATABASE",restore_database))
        migrated=user(WEB,"-B","-m","ytresearch.web.db",database_path,capture=True,timeout=1800).stdout
        require(json.loads(migrated.strip().splitlines()[-1])["to"]==2,"DB_MIGRATION_UNVERIFIED")
        undo.append(("CONFIG",lambda: restore(CONF,0o640,"ytr")))
        set_cfg({"runtime_profile":"low_memory_v2","engine_pin":a.web_pin,"engine_tree":a.web_tree,
                 "source_limit_mib":cfg().get("source_limit_mib",1024),"live_enabled":False})
        undo.append(("REPORTS",restore_reports))
        history.mkdir(mode=0o700,parents=True,exist_ok=True)
        for path in sorted(p for p in REPORT.iterdir() if p.is_file()):
            dest=history/path.name
            if dest.exists():
                dest=history/(secrets.token_hex(4)+"-"+path.name)
            moved.append((path,dest))
            path.replace(dest)
        # Undone last: starting Caddy also lets a request start the Web, which
        # must find the old code and the old database together.
        undo.insert(0,("PROXY",lambda: install_caddyfile(fence_on(proxy),True)))
        install_caddyfile(new_proxy,True)
        live_off()
        # The pin changes last, so ALREADY_AT_PIN always means complete.
        undo.append(("STATE",lambda: restore(STATE,0o600)))
        save(STATE,dict(st,web_pin=a.web_pin,web_tree=a.web_tree,ci_run=a.ci_run,
                        runtime_profile="low_memory_v2",upgraded_from=st["web_pin"]),replace=True)
    except BaseException as error:
        ignore_signals()
        failed=[]
        for name,action in (("STOP",stop_units),*reversed(undo),("LIVE_OFF",live_off)):
            # These two start units, which needs everything before them restored.
            if failed and name in ("PROXY","LIVE_OFF"):
                failed.append(name)
                continue
            try:
                action()
            except Exception:
                failed.append(name)
        if failed:
            run("systemctl","stop",*UNITS,check=False)
            raise ValueError("UPGRADE_ROLLBACK_FAILED:"+"-".join(failed)+":"+keep.name.upper())
        if not isinstance(error,Exception):
            raise
        cause=str(error) if isinstance(error,ValueError) else ""
        if not re.fullmatch(r"[A-Z0-9_:-]+",cause):
            cause=type(error).__name__.upper()
        raise ValueError("UPGRADE_ROLLED_BACK:"+cause) from error
    finally:
        os.umask(mask)
    print("UPGRADED_LIVE_OFF; run --measure and --verify before activation")

AUTH_DIR=ETC/"credentials"
AUTH_DROP=Path("/etc/systemd/system/ytr-web-worker.service.d/80-ytr-youtube-auth.conf")
AUTH_TEXT="[Service]\nLoadCredential=ytr-youtube-cookies:/etc/ytr/credentials/youtube.cookies\n"

def credential_admin(action):
    st=verify_installed()
    require(st.get("runtime_profile") in LOW_PROFILES and CONF.exists()
            and not cfg()["live_enabled"],"AUTH_REQUIRES_LOW_MEMORY_LIVE_OFF")
    # No activation, stop, restart, requeue or provider call is performed
    # here. The owner must separately close admission and stop units.
    require(not any(service(name) for name in UNITS),"AUTH_REQUIRES_ALL_YTR_UNITS_STOPPED")
    for name in UNITS:
        state=run("systemctl","show","-p","ActiveState","--value",name,capture=True).stdout.strip()
        require(state=="inactive","AUTH_REQUIRES_ALL_YTR_UNITS_STOPPED")
    for row in dbrows():
        require(row["state"] in ("BLOCKED","CANCELLED","REVIEW_REQUIRED") and not held(row),
                "AUTH_QUEUE_OR_UNCERTAIN_HOLD")
    # Load stdlib-only file lifecycle from the verified APP.
    sys.path.insert(0,str(APP))
    from ytresearch.web import credential_files as cf
    confirm("YOUTUBE-AUTH-"+action.upper()+"-LIVE-OFF")
    if action=="init":
        cf.ensure_dir(AUTH_DIR,uid=0)
        print("AUTH_STAGING_DIRECTORY_READY_LIVE_OFF")
        return
    cf.check_dir(AUTH_DIR,uid=0)
    private_path(AUTH_DROP)
    if AUTH_DROP.exists():
        require(AUTH_DROP.is_file() and AUTH_DROP.read_text()==AUTH_TEXT
                and AUTH_DROP.stat().st_uid==0 and not AUTH_DROP.stat().st_mode&0o022,
                "AUTH_DROPIN_CHANGED")
    # A failed change must not silently switch to anonymous or enable live.
    pending=AUTH_DIR/"operation.pending"
    require(not pending.exists() and not pending.is_symlink(),"AUTH_OPERATION_REVIEW_REQUIRED")
    if action in ("register","rotate"):
        cf.validate_file(AUTH_DIR/"incoming.cookies",uid=0)
    save(pending,{"action":action,"live_enabled":False})
    if action in ("register","rotate"):
        cf.apply(AUTH_DIR,action,uid=0)
        AUTH_DROP.parent.mkdir(mode=0o755,exist_ok=True)
        require(AUTH_DROP.parent.stat().st_uid==0 and not AUTH_DROP.parent.stat().st_mode&0o022,
                "AUTH_DROPIN_DIRECTORY_INVALID")
        if not AUTH_DROP.exists():
            write(AUTH_DROP,AUTH_TEXT,mode=0o644)
        set_cfg({"youtube_auth_mode":"owner_cookie"})
    else:
        cf.apply(AUTH_DIR,"revoke",uid=0)
        AUTH_DROP.unlink(missing_ok=True)
        set_cfg({"youtube_auth_mode":"anonymous"})
    run("systemctl","daemon-reload")
    save(REPORT/("youtube-auth-"+secrets.token_hex(16)+".json"),
         {"action":action,"timestamp_utc":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),
          "mode":cfg()["youtube_auth_mode"],"live_enabled":False,
          "worker_started":False,"provider_requests":0,"credential_validity":"UNVERIFIED"})
    pending.unlink()
    fd=os.open(AUTH_DIR,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try: os.fsync(fd)
    finally: os.close(fd)
    print("YOUTUBE_AUTH_CONFIGURATION_UPDATED_LIVE_OFF; separate target verification required")


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group()
    for name in ("plan","install","login","configure-domain","verify","activate","accept","status","resume","backup",
                 "deactivate","settle-jobs","services-stop","services-start","readiness","upgrade","measure",
                 "youtube-auth-init","youtube-auth-register","youtube-auth-rotate","youtube-auth-revoke"):
        mode.add_argument("--"+name,dest="mode",action="store_const",const=name)
    p.set_defaults(mode="plan")
    p.add_argument("--domain");p.add_argument("--owner",default="owner")
    p.add_argument("--low-memory",action="store_true",help="explicit 2GB-class fresh VPS profile")
    p.add_argument("--web-pin");p.add_argument("--web-tree");p.add_argument("--ci-run")
    p.add_argument("--agy-installer-sha");p.add_argument("--deno-installer-sha")
    p.add_argument("--public-ip");p.add_argument("--reuse-job")
    p.add_argument("--quota-group");p.add_argument("--video-id");p.add_argument("--production",action="store_true")
    p.add_argument("--max-chunks",type=int,default=1,help="acceptance video chunks, 1..6 (low_memory_v2)")
    p.add_argument("--interrupt-active",action="store_true",help="with --deactivate: stop an active job")
    p.add_argument("--duration-s",type=int,default=1800,help="with --measure: synthetic video seconds, 1..1800")
    p.add_argument("--size-mib",type=int,default=1024,help="with --measure: synthetic source MiB, 1..2048")
    a=p.parse_args(argv)
    if a.domain: domain(a.domain)
    require(re.fullmatch(r"[A-Za-z0-9_-]{1,64}",a.owner),"INVALID_OWNER")
    if a.mode=="plan":
        print(json.dumps({"mode":"PLAN_ONLY","domain":a.domain,"resources":resources(),
              "runtime_profile":install_profile(a.low_memory),
              "base_web_only":True,"actual_operations":0,"live_execution_authorized":False},indent=2))
        return
    require(os.geteuid()==0,"ROOT_INSTALL_ADMIN_REQUIRED")
    os.environ["PATH"]="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
    if a.mode=="readiness":
        # Reports resource shortfalls instead of stopping on them; takes no lock.
        readiness();return
    profile=json.loads(STATE.read_text()).get("runtime_profile","standard") if STATE.exists() else "standard"
    low=a.low_memory if a.mode=="install" else profile in LOW_PROFILES
    # A resource floor must never block turning things off.
    if a.mode not in ("deactivate","settle-jobs","services-stop"):
        target(low)
    if a.mode=="status":
        print(json.dumps({"installed":STATE.exists(),"services":{n:service(n) for n in UNITS},
            "preflight_exists":(REPORT/"preflight.json").exists(),"operation_exists":(REPORT/"operation.json").exists(),
            "runtime_profile":profile,
            "resources":resources(),"worker_memory":memory_sample() if low else None,
            "live_enabled":cfg()["live_enabled"] if CONF.exists() else False},indent=2))
        return
    handle_signals()
    # Lock admin phases. Never reset or replay an uncertain provider attempt.
    fd=os.open("/run/ytr-vps-admin.lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"w") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if a.mode=="install":
            require(a.domain,"DOMAIN_REQUIRED");install(a)
        elif a.mode=="resume":
            require(STATE.exists(),"PARTIAL_INSTALL_REVIEW_REQUIRED")
            verify_installed()
            print("Verified base; use --login, --configure-domain, --verify or --activate for next phase. No automatic replay.")
        elif a.mode=="login": login(a)
        elif a.mode=="configure-domain": configure(a)
        elif a.mode=="verify": verify(a)
        elif a.mode=="activate": activate(a)
        elif a.mode=="accept": accept()
        elif a.mode=="backup": backup()
        elif a.mode=="deactivate": deactivate(a)
        elif a.mode=="settle-jobs": settle_jobs()
        elif a.mode=="services-stop": services_stop()
        elif a.mode=="services-start": services_start()
        elif a.mode=="upgrade": upgrade(a)
        elif a.mode=="measure": measure(a)
        elif a.mode.startswith("youtube-auth-"): credential_admin(a.mode.removeprefix("youtube-auth-"))

if __name__=="__main__":
    try:
        main()
    except (ValueError,OSError,KeyError,RuntimeError,subprocess.SubprocessError) as exc:
        # Avoid raw output, auth material or exception paths.
        print("STOPPED_REVIEW_REQUIRED:",str(exc) if isinstance(exc,ValueError) and
              re.fullmatch(r"[A-Z0-9_:-]+",str(exc)) else type(exc).__name__,file=sys.stderr)
        raise SystemExit(1)
