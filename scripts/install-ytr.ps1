# Optional installation only. Never starts Web services or model inference.
[CmdletBinding()]
param(
    [string]$Repo = (Split-Path -Parent $PSScriptRoot),
    [string]$BasePython = '',
    [string]$RuntimeRoot = (Join-Path $env:LOCALAPPDATA 'YTR-Runtimes'),
    [switch]$Web, [switch]$ASR, [switch]$OCR, [switch]$PlanOnly,
    [string]$AsrPrepareScript = (Join-Path $HOME 'Downloads\ytr-ci438-asr-prepare-v3.ps1'),
    [string]$OcrAssetsRoot = '',
    [string]$OcrWheelhouse = '',
    [string]$OcrRoot = (Join-Path $env:LOCALAPPDATA 'YTR-OCR'),
    [string]$ASRRoot = (Join-Path $env:LOCALAPPDATA 'YTR-ASR')
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Repo = [IO.Path]::GetFullPath($Repo)
$RuntimeRoot = [IO.Path]::GetFullPath($RuntimeRoot)
$Pin = 'aacff41b1383ab7e87249fefcc03006ac9e3d407'
function Checked([string]$Exe,[string[]]$Arguments) {
    & $Exe @Arguments | Out-Host
    if ($LASTEXITCODE -ne 0) { throw 'NATIVE_COMMAND_FAILED' }
}
function Plain([string]$Path) {
    $p = [IO.Path]::GetFullPath($Path)
    while ($p) {
        if (Test-Path -LiteralPath $p) {
            if ((Get-Item -LiteralPath $p -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'REPARSE_POINT' }
        }
        $next = Split-Path -Parent $p
        if (-not $next -or $next -eq $p) { break }
        $p = $next
    }
}
foreach ($p in @($Repo,$RuntimeRoot,$OcrRoot,$ASRRoot)) { Plain $p }
if ($RuntimeRoot.StartsWith($Repo.TrimEnd('\')+'\',[StringComparison]::OrdinalIgnoreCase) -or $RuntimeRoot -ieq $Repo) { throw 'PRIVATE_RUNTIME_REQUIRED' }
$profiles = @('Base')
if ($Web) { $profiles += 'Web' }
if ($ASR) { $profiles += 'ASR' }
if ($OCR) { $profiles += 'OCR' }
Write-Host ('SELECTED_PROFILES: ' + ($profiles -join ', '))
Write-Host 'No service start, video download, AGY prompt, OCR or ASR inference.'
if ($PlanOnly) { Write-Host 'PLAN_ONLY_NO_INSTALL'; return }
$git = (Get-Command git -ErrorAction Stop).Source
Get-Command ffmpeg,ffprobe,agy -ErrorAction Stop | Out-Null
Checked $git @('-C',$Repo,'diff','--exit-code',$Pin,'--','requirements.txt','requirements-multimodal.txt')
if (-not $BasePython) {
    $existing = Join-Path $Repo '.venv\Scripts\python.exe'
    if (Test-Path -LiteralPath $existing -PathType Leaf) { $BasePython = $existing }
    else {
        $py = (Get-Command py -ErrorAction Stop).Source
        $BasePython = (& $py -3.12 -c 'import sys;print(sys.executable)')
        if ($LASTEXITCODE -ne 0) { throw 'PYTHON_312_REQUIRED' }
    }
}
$BasePython = [IO.Path]::GetFullPath($BasePython)
Plain $BasePython
Checked $BasePython @('-I','-B','-c','import sys,struct;assert sys.version_info[:2]==(3,12) and struct.calcsize("P")==8')
if ((Read-Host 'Authorize selected package installation? Type INSTALL') -cne 'INSTALL') { Write-Host 'INSTALL_CANCELLED'; return }
function Install-Env([string]$Path,[string]$Requirements,[string]$Check) {
    Plain $Path
    $python = Join-Path $Path 'Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $Path)) {
        Checked $BasePython @('-I','-B','-m','venv',$Path)
        Checked $python @('-I','-B','-m','pip','--isolated','--disable-pip-version-check','install','--only-binary=:all:','-r',$Requirements)
    } elseif (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
        throw 'EXISTING_ENV_INCOMPLETE_PRESERVE'
    }
    Checked $python @('-I','-B','-m','pip','--disable-pip-version-check','check')
    Checked $python @('-I','-B','-c',$Check)
    return $python
}
New-Item -ItemType Directory -Force -Path $RuntimeRoot | Out-Null
$existingBase = Join-Path $Repo '.venv\Scripts\python.exe'
if (Test-Path -LiteralPath $existingBase -PathType Leaf) {
    Checked $existingBase @('-I','-B','-m','pip','--disable-pip-version-check','check')
    Checked $existingBase @('-I','-B','-c','import av,PIL,yt_dlp,youtube_transcript_api')
    $enginePython = $existingBase
} else {
    $enginePython = Install-Env (Join-Path $Repo '.venv') (Join-Path $Repo 'requirements-multimodal.txt') 'import av,PIL,yt_dlp,youtube_transcript_api'
}
Write-Host "BASE_VERIFIED: $enginePython"
if ($Web) {
    $webPython = Install-Env (Join-Path $RuntimeRoot 'web') (Join-Path $Repo 'requirements-web.txt') 'import fastapi,uvicorn,jinja2; from importlib.metadata import version; assert version("fastapi")=="0.128.2" and version("uvicorn")=="0.48.0" and version("jinja2")=="3.1.6"'
    Write-Host "WEB_PACKAGES_VERIFIED: $webPython"
}
$blocked = $false
if ($ASR) {
    try {
        & (Join-Path $PSScriptRoot 'setup-asr.ps1') -Repo $Repo -BasePython $enginePython -PrepareScript $AsrPrepareScript -ASRRoot $ASRRoot
    } catch { Write-Host 'ASR_BLOCKED: obtain exact preparation script / inspect existing assets'; $blocked = $true }
}
if ($OCR) {
    try {
        & (Join-Path $PSScriptRoot 'setup-ocr.ps1') -Repo $Repo -BasePython $enginePython -AssetsRoot $OcrAssetsRoot -Wheelhouse $OcrWheelhouse -Destination $OcrRoot
    } catch { Write-Host 'OCR_BLOCKED: verified R01 assets, wheels and exact Python required'; $blocked = $true }
}
if ($blocked) { throw 'OPTIONAL_PROFILE_BLOCKED_BASE_PRESERVED' }
Write-Host 'SELECTED_INSTALLATION_COMPLETE_NO_INFERENCE_NO_SERVICE_START'
