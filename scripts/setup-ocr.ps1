# Restore exact verified R01 assets; no arbitrary model download or inference.
param([Parameter(Mandatory=$true)][string]$Repo,
      [Parameter(Mandatory=$true)][string]$BasePython,
      [string]$AssetsRoot='', [string]$Wheelhouse='',
      [string]$Destination=(Join-Path $env:LOCALAPPDATA 'YTR-OCR'))
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
if (-not $AssetsRoot -or -not $Wheelhouse) { throw 'VERIFIED_R01_ASSETS_AND_WHEELS_REQUIRED' }
# Python validates source/target paths and immutable contract bytes before copying.
$Prepare=@'
import sys, pathlib, json, shutil, struct, platform, re, subprocess
repo,src,wheels,dest=map(pathlib.Path,sys.argv[1:5])
sys.path.insert(0,str(repo))
from ytresearch import av_specialist as s, research_batch as b
if sys.version_info[:3]!=(3,12,10) or struct.calcsize("P")!=8 or platform.machine().lower() not in ("amd64","x86_64") or sys.platform!="win32":
    raise ValueError("EXACT_WINDOWS_PYTHON_REQUIRED")
src=b.safe_root(src); wheels=b.safe_root(wheels)
dest=dest.absolute()
b.safe_root(dest.parent)
if dest.is_relative_to(src) or src.is_relative_to(dest):
    raise ValueError("SEPARATE_OCR_DESTINATION_REQUIRED")
def inspect(root):
    for n,h in s.PADDLE_FILES.items():
        p=s.checked_path(root,n)
        if p.stat().st_size>1024**2 or s.file_digest(p)!=h: raise ValueError("CONTRACT_CHANGED")
    doc=json.loads((root/"assets-manifest.json").read_bytes())
    if {m["name"] for m in doc["models"]}!=s.PADDLE_MODELS: raise ValueError("MODEL_SET")
    files=list(s.PADDLE_FILES)
    for m in doc["models"]:
        folder=s.checked_path(root,"models/"+m["name"])
        if {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()}!={f["file"] for f in m["files"]}: raise ValueError("MODEL_FILES")
        for f in m["files"]:
            p=s.checked_path(folder,f["file"])
            if p.stat().st_size!=f["bytes"] or s.file_digest(p)!=f["sha256"]: raise ValueError("MODEL_HASH")
            files.append("models/"+m["name"]+"/"+f["file"])
    lock=(root/"requirements.lock").read_text(encoding="utf-8").splitlines()
    if not lock or any(not re.fullmatch(r"[A-Za-z0-9_.-]+==[^ ]+ --hash=sha256:[0-9a-f]{64}",line) for line in lock):
        raise ValueError("INVALID_LOCK")
    return files
files=inspect(src)
if dest.exists():
    b.safe_root(dest); inspect(dest); s.check_prepared(dest,full=True)
else:
    dest.mkdir()
    for n in files:
        target=dest/n;target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(s.checked_path(src,n),target)
    inspect(dest)
    subprocess.run([sys.executable,"-I","-B","-m","venv",str(dest/".venv")],check=True)
    py=dest/".venv/Scripts/python.exe"
    subprocess.run([str(py),"-I","-B","-m","pip","--isolated","--disable-pip-version-check","install","--no-index","--no-deps","--only-binary=:all:","--require-hashes","--find-links",str(wheels),"-r",str(dest/"requirements.lock")],check=True)
py=s.check_prepared(dest,full=True)
subprocess.run([str(py),"-I","-B","-m","pip","--disable-pip-version-check","check"],check=True)
verify="import sys,re,importlib.metadata as md; from pathlib import Path; assert sys.version_info[:3]==(3,12,10); assert all(md.version(m[1])==m[2] for m in (re.fullmatch(r'([A-Za-z0-9_.-]+)==([^ ]+) --hash=sha256:[0-9a-f]{64}',x) for x in Path(sys.argv[1]).read_text(encoding='utf-8').splitlines()))"
subprocess.run([str(py),"-I","-B","-c",verify,str(dest/"requirements.lock")],check=True)
print("OCR_ASSETS_AND_RUNTIME_VERIFIED_NO_MODEL_LOAD")
'@
$Prepare | & $BasePython -I -B -X utf8 - $Repo $AssetsRoot $Wheelhouse $Destination
if ($LASTEXITCODE -ne 0) { throw 'OCR_PREPARATION_BLOCKED_PRESERVE_DESTINATION' }
