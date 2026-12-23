# Reuse exact previously distributed preparation, no inference.
param([Parameter(Mandatory=$true)][string]$Repo,
      [Parameter(Mandatory=$true)][string]$BasePython,
      [string]$PrepareScript='',
      [string]$ASRRoot=(Join-Path $env:LOCALAPPDATA 'YTR-ASR'))
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
$expected='3c1e4d471b94d2caed6e1a4ac847fd9649e348646106e9530f8aae730c3eae8b'
if (-not $PrepareScript -or -not (Test-Path -LiteralPath $PrepareScript -PathType Leaf)) {
    throw 'VERIFIED_ASR_PREPARATION_SCRIPT_REQUIRED'
}
if ((Get-FileHash -LiteralPath $PrepareScript -Algorithm SHA256).Hash.ToLowerInvariant() -cne $expected) {
    throw 'ASR_PREPARATION_HASH_MISMATCH'
}
# Only explicit optional selection invokes this script. Existing verified
# preparation may load model for its offline compatibility check, never transcribe.
$argsList=@('-NoProfile','-ExecutionPolicy','RemoteSigned','-File',$PrepareScript,'-Repo',$Repo,'-BasePython',$BasePython,'-ASRRoot',$ASRRoot)
if (Test-Path -LiteralPath $ASRRoot) { $argsList += '-VerifyOnly' }
& powershell.exe @argsList
if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath (Join-Path $ASRRoot 'prepared.json') -PathType Leaf)) {
    throw 'ASR_PREPARATION_NOT_VERIFIED'
}
Write-Host 'ASR_PREPARATION_RETURNED_NO_TRANSCRIPTION'
