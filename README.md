# YouTube AI Research

## Current personal operation — CI #429 acquisition recovery maintenance (2026-12-20 KST)

This section supersedes the earlier current-operation sections below.
Use `ytr-personal-final-ci429.ps1` for future separately approved operations.
Executable `aacff41b1383ab7e87249fefcc03006ac9e3d407`, tree
`d717de79df5bbc67c11fff640dbf3eb6c02f27d3`. CI #429 passed Windows 967/967,
Ubuntu 957 pass plus ten expected skips, public audit 202/0; independent
Acceptance hashes matched. PR #35 merged with identical Git tree.
The integrated Main CI is tracked separately; actual recovery remains
unverified. All earlier archives and v0.1.0 Release are preserved.

New acquisition remains capped at 1080p. Downloader stderr and actual
process exit status are now retained privately in download-stderr.txt
and download-result.json. Do not publish raw logs. Existing sealed UHD
receipts remain supported. New explicit recovery is separate from the
ordinary launcher: it is never a retry on YES. Only an eligible failed
acquisition with no media, no receipt and no prior recovery may be
recovered, after the operator establishes that the prior downloader has
stopped. A modern failure requires verified nonzero exit status; legacy
failure evidence lacks original stderr/exit status. Do not delete or move
original files. A recovery subdirectory consumes the single recovery
slot; no replay after failure or interruption. After separate owner
approval and final integration acceptance, use the exact pinned Python
module `ytresearch.av_product acquire --root <source-root> --key <failed-key> --confirm-recovery`.
This is acquisition-only, not chunk preparation or model dispatch.
Normal URL operation reuses a successfully sealed recovery receipt.
No changes to FPS, audio, chunk limits, AGY, OCR or RUN consent.

### Restore the current launcher (source-only, no execution)

```powershell
$Repo = 'C:\kmj-ai-agent\YouTube-AI-Research-Public'
$Out = Join-Path $HOME 'Downloads\ytr-personal-final-ci429.ps1'
$Expected = '58ddb0eea7ca47e0acd2612529bc65c591f453e3d4e0b24d3c72cbcd069de3c8'
git -C $Repo fetch origin main
if ($LASTEXITCODE -ne 0) { throw 'Git fetch failed' }
$lines = @(& git -C $Repo show origin/main:README.md)
if ($LASTEXITCODE -ne 0) { throw 'README read failed' }
$start = [Array]::IndexOf($lines, '<!-- BEGIN YTR_LEAN_FINAL_CI429_PS1 -->')
$end = [Array]::IndexOf($lines, '<!-- END YTR_LEAN_FINAL_CI429_PS1 -->')
if ($start -lt 0 -or $end -le ($start + 3) -or
    $lines[$start+1] -cne '```powershell' -or $lines[$end-1] -cne '```') {
    throw 'Launcher archive markers invalid'
}
$body = ($lines[($start+2)..($end-2)] -join "`n") + "`n"
$bytes = [Text.Encoding]::ASCII.GetBytes($body)
$sha = [Security.Cryptography.SHA256]::Create()
try {
    $actual = ([BitConverter]::ToString($sha.ComputeHash($bytes))).Replace('-','').ToLowerInvariant()
} finally { $sha.Dispose() }
if ($bytes.Length -ne 17920 -or $actual -cne $Expected) { throw 'Launcher integrity mismatch' }
if (-not (Test-Path -LiteralPath $Out)) {
    [IO.File]::WriteAllBytes($Out,$bytes)
}
$file = Get-Item -LiteralPath $Out
$actualFile = (Get-FileHash -LiteralPath $Out -Algorithm SHA256).Hash.ToLowerInvariant()
if ($file.Length -ne 17920 -or $actualFile -cne $Expected) {
    throw 'Launcher file integrity mismatch; preserve existing destination'
}
Write-Host 'LAUNCHER_RESTORE_VERIFIED'
Write-Host "RESTORED: $Out"
```

The archive differs from CI #424 only in Pin and Tree. Restoration also
checks the on-disk file (not just extracted bytes), and does not use a
standalone else block in interactive PowerShell. Use process-scoped
RemoteSigned where permitted and a clean checkout. PrepareOnly can
download or encode if approved, but does not invoke ACP/OCR/Export.
No actual download, recovery, or AGY execution is authorized here.

## Current personal operation — CI #424 1080p acquisition maintenance (2026-12-18 KST)

This section supersedes the prior current-operation sections below; all
historical launcher archives and v0.1.0 Release remain unchanged. Use
`ytr-personal-final-ci424.ps1` for future separately approved operations.
Executable `4f6d86fa7afbc246ad55e9fad53fa9023417167b`, tree
`bd3d8d0d7543a0f6c3da8a155d38728611efdb2a`. CI #424 passed Windows 961/961,
Ubuntu 951 pass plus 10 expected skips, public audit 202/0. Acceptance
hashes independently matched. PR #34 merged with identical Git tree.

New YouTube acquisition is capped at 1080p at download selection, not
UHD download followed by downscaling. Existing sealed UHD receipts remain
valid; default URL runs prefer the exact sealed 1080p default receipt,
otherwise the exact historical 2160p default receipt. Existing cached/local
MP4s retain historical resolution support. Do not delete or alter old
receipts, chunks, attempts or exports. Same original URL and roots retain
the existing acquisition identity when its historical receipt is selected.
A download prompt for an intended reuse is a stop condition, not approval.
No automatic retry, no OCR, no change to chunk duration, audio, FPS,
media/wire limits or RUN consent. Actual 1080p download and extraction
quality are not independently verified. Previous UHD extraction quality
failure remains open; this change is not a readability certification.
No new live execution authority.

### Restore the current launcher (source-only, no execution)

```powershell
$Repo = 'C:\kmj-ai-agent\YouTube-AI-Research-Public'
$Out = Join-Path $HOME 'Downloads\ytr-personal-final-ci424.ps1'
$Expected = '569e62a39a1bbf19d296d0a48124666ed9586546bff27a8ea4a47761898a274d'
git -C $Repo fetch origin main
if ($LASTEXITCODE -ne 0) { throw 'Git fetch failed' }
$lines = @(& git -C $Repo show origin/main:README.md)
if ($LASTEXITCODE -ne 0) { throw 'README read failed' }
$start = [Array]::IndexOf($lines, '<!-- BEGIN YTR_LEAN_FINAL_CI424_PS1 -->')
$end = [Array]::IndexOf($lines, '<!-- END YTR_LEAN_FINAL_CI424_PS1 -->')
if ($start -lt 0 -or $end -le ($start + 3) -or
    $lines[$start+1] -cne '```powershell' -or $lines[$end-1] -cne '```') {
    throw 'Launcher archive markers invalid'
}
$body = ($lines[($start+2)..($end-2)] -join "`n") + "`n"
$bytes = [Text.Encoding]::ASCII.GetBytes($body)
$sha = [Security.Cryptography.SHA256]::Create()
try {
    $actual = ([BitConverter]::ToString($sha.ComputeHash($bytes))).Replace('-','').ToLowerInvariant()
} finally { $sha.Dispose() }
if ($bytes.Length -ne 17920 -or $actual -cne $Expected) { throw 'Launcher integrity mismatch' }
if (Test-Path -LiteralPath $Out) {
    if ((Get-FileHash -LiteralPath $Out -Algorithm SHA256).Hash.ToLowerInvariant() -cne $Expected) {
        throw 'Existing destination differs; preserve it'
    }
} else {
    [IO.File]::WriteAllBytes($Out,$bytes)
}
Write-Host "RESTORED: $Out"
```

The archive is a static pin/tree-only revision of the CI #419 launcher.
Use the restored file with process-scoped RemoteSigned where host policy
permits (no machine-wide policy change). PrepareOnly does not authorize
ACP or Export; it can prepare a new job, so an unintended download
prompt must be declined. Existing attempts must never be replayed.
For future use, run the verified launcher with -CheckoutPin only if the
working tree is clean. Explicit RUN approval remains required.

## Current personal operation — CI #419 maintenance (2026-12-18 KST)

This section supersedes only the executable pin and launcher archive in
the previous YTR-LEAN-FINAL-PATH-V1 section. Owner accepted the actual
4K preparation result and approved PR #33 merge. Use
`ytr-personal-final-ci419.ps1` for future separately approved operations.
Executable `2d0730900def4db6096bd6de947b55597ee5ce16`, tree
`ddc2b6faa55b43bac30e3a1b83fabd1adac1477e`. CI #419 passed Windows 958/958,
Ubuntu 948 pass plus 10 expected skips, public audit 202/0. Both Acceptance
hashes and exact checkout match were independently checked.

The media preparation fallback was verified on the previously failed
actual UHD source: all three existing planned chunks fit 14800000-byte
media and 20000000-byte wire limits, original acquisition and job
records preserved. Only the first chunk needed the new two-pass fallback.
The old CRF path remains unchanged for successful chunks. Screen
readability, full source fidelity, provider usage and new launcher
end-to-end live execution are not certified. No new live authorization.
Original v0.1.0 Release and all earlier launcher archives remain intact.

### Restore the current launcher (source-only, no execution)

```powershell
$Repo = 'C:\kmj-ai-agent\YouTube-AI-Research-Public'
$Out = Join-Path $HOME 'Downloads\ytr-personal-final-ci419.ps1'
$Expected = '1626d98fcf98bad57cf638e0d92fcb413c0d01ae0ff0e288ebd3ed34f237d6a8'
git -C $Repo fetch origin main
if ($LASTEXITCODE -ne 0) { throw 'Git fetch failed' }
$lines = @(& git -C $Repo show origin/main:README.md)
if ($LASTEXITCODE -ne 0) { throw 'README read failed' }
$start = [Array]::IndexOf($lines, '<!-- BEGIN YTR_LEAN_FINAL_CI419_PS1 -->')
$end = [Array]::IndexOf($lines, '<!-- END YTR_LEAN_FINAL_CI419_PS1 -->')
if ($start -lt 0 -or $end -le ($start + 3) -or
    $lines[$start+1] -cne '```powershell' -or $lines[$end-1] -cne '```') {
    throw 'Launcher archive markers invalid'
}
$body = ($lines[($start+2)..($end-2)] -join "`n") + "`n"
$bytes = [Text.Encoding]::ASCII.GetBytes($body)
$sha = [Security.Cryptography.SHA256]::Create()
try {
    $actual = ([BitConverter]::ToString($sha.ComputeHash($bytes))).Replace('-','').ToLowerInvariant()
} finally { $sha.Dispose() }
if ($bytes.Length -ne 17920 -or $actual -cne $Expected) { throw 'Launcher integrity mismatch' }
if (Test-Path -LiteralPath $Out) {
    if ((Get-FileHash -LiteralPath $Out -Algorithm SHA256).Hash.ToLowerInvariant() -cne $Expected) {
        throw 'Existing destination differs; preserve it'
    }
} else {
    [IO.File]::WriteAllBytes($Out,$bytes)
}
Write-Host "RESTORED: $Out"
```

For future separately authorized use, with the same existing runtime roots,
enter the original YouTube URL (not the downloaded MP4 as a new local
input) to reuse the acquired-source identity. The launcher checks the
existing acquisition receipt before adding download consent, and
manual_prepare returns the existing job status when chunks.json exists.
This avoids reacquisition and re-encoding for the three accepted clips.
If a download prompt appears or the expected job/chunk list differs, stop
and inspect; do not approve another download. Do not remove the one-shot
preparation guard or rerun the acceptance script. The regular launcher
still requires explicit RUN approval for selected unattempted chunks.
Preparation/status alone is not submission approval. With RemoteSigned,
a verified downloaded script may require removing its Internet zone
marker per the host policy; do not change system execution policy.
No actual execution is requested by this maintenance record.

## Current personal operation — YTR-LEAN-FINAL-PATH-V1 (2026-12-18 KST)

Owner accepted F01-F03 and approved F04-F05. Use the final personal launcher
below for future separately authorized operations. It pins the executable
candidate `dc932bdad65244485604317d5becd1e59804fe33` (tree `3929490571dbadf58c557adbbe61606071b81e43`),
independently accepted by CI #415, unchanged through CI #416, and the
actual native v3 Export. The historical PHASE 01 instructions and the
original v0.1.0 Release remain preserved, not the current launcher pin.

- Existing PHASE 01 capture checks, sequential chunk bounds, explicit RUN
  approval, historical job holds, no replay/automatic retries and OCR OFF
  are unchanged. No new dependencies, Python features or policy changes.
- v3 marks visual gaps even in COMPLETE responses and clips projected times
  to planned chunk windows; raw responses and observed times are preserved.
- Native Export and offline v3 artifacts matched all 80 files including
  the manifest. Representative frame probes matched all four original PNGs;
  exact source-wide alignment, full source fidelity and provider usage are
  not certified. PARTIAL and unobserved intervals still require review.
- This launcher is a static pin/banner-only revision, not a new Windows
  end-to-end live-run certificate. F04-F05 do not authorize a new model
  request, OCR, acquisition, frame extraction or replay.

### Restore the final launcher from origin/main after PR #32 merges

Use the existing Windows setup below (Git, Python environment, FFmpeg,
native AGY for future approved submissions). No installation is needed in
an existing working environment. Run the following in PowerShell; it fetches
source code only, does not change the checkout, and restores the exact
ASCII/LF launcher bytes. It does not execute the launcher.

```powershell
$Repo = 'C:\kmj-ai-agent\YouTube-AI-Research-Public'
$Out = Join-Path $HOME 'Downloads\ytr-personal-final.ps1'
$Expected = '4e8f2926d5e6a6afc77d07952244ab76309db05e124777d43bce82d6606ec3b3'
git -C $Repo fetch origin main
if ($LASTEXITCODE -ne 0) { throw 'Git fetch failed' }
$lines = @(& git -C $Repo show origin/main:README.md)
if ($LASTEXITCODE -ne 0) { throw 'README read failed' }
$start = [Array]::IndexOf($lines, '<!-- BEGIN YTR_LEAN_FINAL_V1_PS1 -->')
$end = [Array]::IndexOf($lines, '<!-- END YTR_LEAN_FINAL_V1_PS1 -->')
if ($start -lt 0 -or $end -le ($start + 3) -or
    $lines[$start+1] -cne '```powershell' -or $lines[$end-1] -cne '```') {
    throw 'Launcher archive markers invalid'
}
$body = ($lines[($start+2)..($end-2)] -join "`n") + "`n"
$bytes = [Text.Encoding]::ASCII.GetBytes($body)
$sha = [Security.Cryptography.SHA256]::Create()
try {
    $actual = ([BitConverter]::ToString($sha.ComputeHash($bytes))).Replace('-','').ToLowerInvariant()
} finally { $sha.Dispose() }
if ($bytes.Length -ne 17920 -or $actual -cne $Expected) { throw 'Launcher integrity mismatch' }
if (Test-Path -LiteralPath $Out) {
    if ((Get-FileHash -LiteralPath $Out -Algorithm SHA256).Hash.ToLowerInvariant() -cne $Expected) {
        throw 'Existing destination differs; preserve it and choose another path'
    }
} else {
    [IO.File]::WriteAllBytes($Out,$bytes)
}
Write-Host "RESTORED: $Out"
```

For a future separately approved personal operation only, run
`powershell.exe -NoProfile -File "$HOME\Downloads\ytr-personal-final.ps1"`.
It prompts for a URL or existing MP4 and explicit confirmations; use
`-Repo` for a different existing checkout, `-MaxChunks` to bound new
attempts, `-PrepareOnly` to stop after preparation, and `-NoOpen` to
suppress opening the result folder. Preparation itself may acquire or
split video, and ordinary Export may generate representative PNGs. Neither
is authorized for the already accepted job by this documentation change.
The launcher preserves clean-checkout and pinned-tree checks; it never
resets or stashes user changes. Keep supplementary ZIPs outside a product
Export directory when exact file membership is required.

For ChatGPT study, provide the existing verified Export ZIP, or report.md,
transcript.txt, timeline.json, quality.json and selected PNGs. Read quality
and missing/unobserved intervals first. Treat AGY text and representative
frames as separate evidence; do not infer missing content or certify
accuracy from COMPLETE alone. No new research database is needed.

## Current operation policy — YTR-FULL-EXTRACTION-V1 PHASE 01

Owner approved PHASE 01 on 2026-12-17 KST: normally captured PARTIAL responses
may be followed by explicitly approved, previously unattempted chunks within
the same bounded personal operation. This supersedes only the PARTIAL stop
rule of YTR-MINIMAL-OPERATION-V1 below. Keep the old launcher and guide as
historical evidence; use the PHASE 01 archive for future approved operations.
No change to Python, executable pin/tree, v0.1.0 tag or Release assets.
No real extraction, acquisition, OCR, frame extraction or AGY invocation
was authorized or conducted during this revision.

- Initial and pre-send checks block paused, invalid, missing-with-attempt,
  format-recovered and unverified captured states. Existing PARTIAL requires
  a persisted capture record for the same chunk/state, CAPTURED, end_turn,
  prompt attempted/written, owned child stopped, and matching response and
  wire SHA-256. A COMPLETE with an ACP attempt must also pass this check.
- Each new call still selects exactly one approved unattempted MISSING chunk;
  a normally captured COMPLETE or PARTIAL may continue. The same approval
  bounds the exact list and count. No retry, no implicit new authority, no
  replay, no fallback, no OCR. Old research/trial exclusions remain.
- Previously captured partial prefixes require a new explicit RUN confirmation
  for remaining chunks. This revision does not authorize the prior actual
  test's remaining chunk; PHASE 02 is separate. A partial response without
  sufficient evidence stops rather than being promoted.
- FULL_VIDEO_PROCESSED means valid responses for every chunk, not complete
  information, verified accuracy or recovered gaps. PARTIAL still produces
  review-required exit 2. Existing partial export is preserved.
- Static source comparison only; no PowerShell parser/Windows runtime or
  actual execution test of this revision.

### Restore PHASE 01 launcher (after obtaining current origin/main)

Use the existing Windows installation instructions below. In the previous
README recovery command replace the archive marker name
YTR_PERSONAL_OPERATION_V1_PS1 with YTR_FULL_EXTRACTION_V1_PHASE01_PS1
(both BEGIN and END), set the destination to
`$HOME\Downloads\ytr-personal-v0.1.0-operation-full-v1.ps1`,
and replace the expected size and hash with 17944 and
`33f77aac376638bf6b0c0eef664a26734a23c0971ff045b83d62d3cd54402d3f`.
Keep the exact ASCII/LF archive bytes and final LF. Do not overwrite the
original launcher. The previous setup and parameter names are unchanged.
For future separately authorized use only, run the new file instead of
the former launcher. No test or actual operation is required now.


## Current personal operation — v0.1.0 (2026-12-17 KST)

**FINAL_SCOPE_V9 development and R06 acceptance are closed.** PR #31 merged,
CI #412 passed, and [v0.1.0 Personal AV Extraction Preview](https://github.com/mozzibara/youtube-ai-research/releases/tag/v0.1.0)
is published. The historical migration and HOLD statements below describe earlier
stages or legacy production gates, not the current personal Preview publication.
The frozen executable remains `b5697174dfbb3bfe2c8caf6616dc6eb20a11949d`.
The Release tag remains `f27b91b5dbb1245997ed4408bd5fcfb5f0b2750a`.
YTR-MINIMAL-OPERATION-V1 is owner-approved; the separate local operating launcher
below has an observed Windows personal-use partial-export run. Full extraction
and source accuracy are NOT certified. No change to the immutable Release
assets, old research budgets, legacy dispatch gates or Python source.

### 새 Windows PC 설치 및 설정 (최초 1회)

1. Git, CPython 3.12 (64-bit), FFmpeg/FFprobe (libx264 및 AAC 지원),
   [native Antigravity CLI](https://github.com/google-antigravity/antigravity-cli/releases)
   1.5.27 이상을 각 공식 배포 경로에서 설치하고 PATH에 추가한다.
   기존 실제 확인 버전은 1.5.31이다. 일반 AGY 계정 로그인 및 정상 권한,
   Carbon/High 선택 가능 여부, 구독 및 추가 유료 크레딧 OFF를 확인한다.
   설치·로그인은 사용자가 수행하며 이 Launcher는 설치하지 않는다.
2. 아래 예시는 새 경로에 clone하는 경우이다. 기존 저장소가 있으면
   덮어쓰거나 reset하지 말고 기존 clean checkout과 가상환경을 재사용한다.
   `$Repo`와 `-Repo`를 실제 경로에 맞춘다. 소스 ZIP만으로는 Launcher의
   Git commit/tree 검사를 충족하지 못하므로 전체 Git clone을 사용한다.

```powershell
$ErrorActionPreference = 'Stop'
$Repo = Join-Path $HOME 'YTR-Product'
$Pin = 'b5697174dfbb3bfe2c8caf6616dc6eb20a11949d'
git clone https://github.com/mozzibara/youtube-ai-research.git $Repo
if ($LASTEXITCODE -ne 0) { throw 'Clone failed' }
git -C $Repo checkout --detach $Pin
if ($LASTEXITCODE -ne 0) { throw 'Pin checkout failed' }
py -3.12 -m venv (Join-Path $Repo '.venv')
if ($LASTEXITCODE -ne 0) { throw 'venv failed' }
$Python = Join-Path $Repo '.venv\Scripts\python.exe'
& $Python -m pip install -r (Join-Path $Repo 'requirements-multimodal.txt')
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed' }
& $Python -c "import av, PIL, yt_dlp; print('Media dependencies OK')"
if ($LASTEXITCODE -ne 0) { throw 'Dependency import failed' }
Get-Command git, ffmpeg, ffprobe, agy
ffmpeg -version
ffprobe -version
agy --version
```

The dependency file uses version ranges; a new install is not a byte-identical
reproduction of the former PC. Do not install PaddleOCR, GPU packages,
requirements-dev.txt or legacy TUI dependencies for this ordinary workflow.
No full CI run is required for routine use. Network installation/download
and actual AGY use are separate user actions.

### 운영 Launcher 원본 복원 (GitHub README에서 자동 복원)

The exact tested local script is archived below because the locked 29-path
scope and public tracked-file allowlist do not allow a new tracked .ps1 path.
This is not a replacement for the frozen Release launcher. Recover the original
ASCII/LF bytes including the final LF, and verify SHA-256 before running.
For an existing clone, obtain origin/main explicitly only if the documentation
is absent; the launcher itself never fetches automatically.

```powershell
$ErrorActionPreference = 'Stop'
$Repo = Join-Path $HOME 'YTR-Product'  # existing repo: change this
$Launcher = Join-Path $HOME 'Downloads\ytr-personal-v0.1.0-operation.ps1'
$lines = @(git -C $Repo show 'origin/main:README.md')
if ($LASTEXITCODE -ne 0) { throw 'README unavailable; fetch main explicitly' }
$doc = $lines -join "`n"
$pattern = '(?ms)^<!-- BEGIN YTR_PERSONAL_OPERATION_V1_PS1 -->\n```powershell\n(.*?)\n```\n<!-- END YTR_PERSONAL_OPERATION_V1_PS1 -->$'
$match = [regex]::Matches($doc,$pattern)
if ($match.Count -ne 1) { throw 'Launcher archive missing or ambiguous' }
$bytes = [Text.Encoding]::ASCII.GetBytes($match[0].Groups[1].Value + "`n")
$sha = [Security.Cryptography.SHA256]::Create()
try { $actual = [BitConverter]::ToString($sha.ComputeHash($bytes)).Replace('-','').ToLowerInvariant() }
finally { $sha.Dispose() }
if ($bytes.Length -ne 15600 -or $actual -ne '1d60dbf4adbbee071cc61369e6f7b2d2ac856096697547f2848c640d6ab3c402') { throw 'Launcher hash mismatch' }
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $Launcher) | Out-Null
if (Test-Path -LiteralPath $Launcher) {
    if ((Get-FileHash -LiteralPath $Launcher -Algorithm SHA256).Hash -ne $actual) { throw 'Existing launcher differs; preserve it' }
} else { [IO.File]::WriteAllBytes($Launcher,$bytes) }
Get-FileHash -LiteralPath $Launcher -Algorithm SHA256
```

### 일상 사용

```powershell
powershell.exe -NoProfile -File "$HOME\Downloads\ytr-personal-v0.1.0-operation.ps1" -Repo $Repo
```

Enter a YouTube URL or local MP4. New URL acquisition asks YES, then the
launcher displays exact pending chunk IDs and maximum new CLI attempts; RUN
is the explicit per-video approval to transmit selected clips to AGY. Do not
bypass host execution policies. Optional `-Video`, `-MaxChunks 1`,
`-PrepareOnly`, `-NoOpen`, `-Root`, `-SourceRoot`, `-CheckoutPin`.
PrepareOnly can acquire/split video but sends no ACP prompt. CheckoutPin
detaches a clean local checkout at the executable pin. Default source and
results are outside Git in LOCALAPPDATA/YTR-Source and YTR-Local/av-manual.
Existing files are preserved. Native ACP sends sequentially, up to the
confirmed bound, with no automatic retry, no OCR, and no paid-credit fallback.
Provider internal usage is unknown. An observed Windows run successfully
prepared two chunks, stopped after a PARTIAL first response, and exported
available evidence. This validates the partial path, not full-video success.
A PARTIAL/INVALID/uncertain attempt or format recovery stops subsequent
submissions; re-running the same input is not a recovery mechanism.
Do not remove attempts, bypass the review stop or replay the original chunk.
A complete response is not an accuracy certification.

### ChatGPT 학습 및 연구용 결과 사용

Keep the original private export ZIP and manifest. For each video first check
quality.json and timeline.json (chunk states, missing intervals, limitations);
then read report.md and transcript.txt; use structure.json, visual-index.json
and selected original PNGs for verification of claims, numbers and diagrams.
For deeper review add responses/ files and modality JSONs. Use source.json to
identify the source and duration. Upload individual files (or a ZIP if the
current ChatGPT session can unpack it); Markdown image links alone do not
guarantee the image is visible. Ask for source timestamps and explicit
MISSING/UNCERTAIN labels, separate source statements from interpretation and
external knowledge, and never infer that an empty modality file proves the
original lacks that content. Preserve original text and corrections in
separate notes, and never treat partial exports as full video transcripts.
Do not publish private video, screenshots, actual URLs, responses or research
data to this public repository. The operation launcher itself is below.


**Current goal: source-faithful full audiovisual extraction from one authorized YouTube URL (or local media), including speech, slides, screen text, code, formulas, tables, charts and visual evidence in a chronological reviewable bundle.** The [locked final product scope](docs/FINAL_SCOPE.md) is the sole active remaining development plan (R01-R06); earlier roadmaps are historical where they conflict. No new goals or optional work without explicit owner scope-change approval. Speech-only WP4/WP5/WP6 contracts remain preserved; product foundation and quality evaluator v2 passed offline CI #319, but specialist recognition, real speech and full product acceptance remain incomplete. All new live dispatch remains quarantined until a verified model/input/transport and provider budget boundary plus separate approval exist. RELEASE HOLD.

An offline-testable Python toolkit for structured YouTube source processing, multimodal evidence, research verification, and controlled batch-worker orchestration.

> **Migration draft.** This public repository contains code and synthetic fixtures only. Real source registries, transcripts, screenshots, model responses, private analysis, credentials and prior private Git history are intentionally excluded.

## Local development

Use Python 3.12 or 3.13 in an isolated environment. Install development dependencies with `python -m pip install -r requirements-dev.txt`.

Run deterministic offline checks (including Phase 5F synthetic queue-to-worker integration):

```sh
python -m compileall -q ytresearch tests tools
python -m unittest discover -s tests -v
python -m unittest discover -s tests -p test_phase5f_offline.py -v
python -m ytresearch phase5e-validate
python -m ytresearch phase5d-stress --workers 12 --rounds 3
```

**These commands are designed for synthetic fixtures and are not permission to run production video ingestion or paid AI model calls.** CI runs entirely offline after installing dependencies.

## Local visual extraction policy

With the existing prepared R01 PaddleOCR environment, the default
`LOCAL_PINNED_MODELS_V1` uses only pinned local model paths and the
existing dependency/asset checks. The host may remain connected; no
network adapter change, firewall mutation or elevation is needed.
This mode does not attest absence of library traffic or grant permission
for downloads, external AI APIs, AGY/ACP, or production dispatch.

For optional strict physical isolation set the environment variable
`YTR_PADDLE_NETWORK_POLICY=PHYSICAL_ISOLATION_SAMPLED_V4` before
preparing/resuming a job. The original firewall mode remains opt-in
via the exact owned `YTR_PADDLE_FIREWALL_TOKEN` (or explicit
`HOST_FIREWALL_DENY_ALL_SAMPLED_V1` with a valid token); the strict
gate is unchanged and its actual Windows compatibility is unresolved.
Clear the optional variables for default local mode. Invalid/conflicting
settings fail closed; no automatic fallback. Historical sealed jobs
remain readable; uncompleted jobs require the same policy on resume.
The connected default is not a substitute for an offline isolation claim.

## Data separation

- `research/`, `data/`, `cache/` and `sources.csv` hold private runtime material and are not included in the public source tree.
- Tests create disposable synthetic source registries and sample artifacts; do not commit real URLs, video IDs, transcripts or model output.
- Real model/video operations require separate authorization and a private runtime environment.
- The code is being migrated under a Draft PR. No production correctness claim is made by passing synthetic tests.

## Development process

Contributions go through pull requests and offline CI on Windows and Ubuntu. Avoid printing credentials, raw source URLs, or private research artifacts in logs or CI artifacts. See `docs/PUBLIC_MIGRATION.md`, `docs/PUBLIC_RUNTIME_BOUNDARY.md`, and `docs/research/LEGACY_PRIVATE_HANDOFF.md` for migration gates, executable safety boundaries and decisions recovered from the private history.

## License status (personal-use project)

This repository is public for the maintainer's own development and GitHub Actions use. **No MIT, Apache-2.0 or other open-source license has been granted**, and there is no root `LICENSE` file. Third-party reuse rights are not conferred merely by public visibility (GitHub's platform terms still apply). The maintainer has no current plans for third-party collaboration, binary distribution or selling this code.

Dependency notices and potential future redistribution obligations are documented in `docs/LICENSING_AND_REDISTRIBUTION_AUDIT.md` for reference only. **License selection and binary redistribution approval are not prerequisites for personal development or PR #1 merge.** Private video/transcript output remains excluded.

## Offline transcription workspace

The `transcribe workspace-plan`, `workspace-status`, `workspace-export` and
`workspace-batch-status` commands reuse the existing WP4 plans and WP5 ledger.
They accept explicitly identified private cached assets or a local MP4, do not
fetch a URL or launch AGY, and never grant approval. See the development guide
for examples and the remaining live-acceptance gates.

Additional offline commands: `statusline-capture`, `acp-review`,
`workspace-progress`, `workspace-queue`, `workspace-queue-status` and
`workspace-verify-export`; cached input may use `workspace-plan --use-cache`.
These are candidate evidence and private artifact tools, not live dispatch.

The optional `workspace-acquisition-plan` / `workspace-acquire` interface
separates network download confirmation from model approval. `acp-fixture`
uses in-memory synthetic responses; `statusline-draft` creates only a disabled
private settings fragment. No automatic AGY configuration or execution.

The opt-in `transcribe acp-probe` connects a native AGY executable over stdio
for initialization and optional empty session creation only. It never sends a
prompt or authenticates, and may use cached credentials/network. The
`acp-correlate` command joins supplied Statusline candidates for the same
probe/session; it does not install settings or grant live execution.

`acp-turn-review` validates supplied turn bytes without dispatch or settlement.
`preinvoke-draft` creates a disabled termination-only hook fragment; never
install or enable it as proof of a safe live connection.

`acp-select-probe` explicitly changes only the new empty ACP session's declared
model/effort selectors, pins the native executable hash and checks the full
same-session setter response. It never sends a generation prompt.

`final-no-submit-preflight` validates historical local input hashes and an
explicit supplied selector report. It never creates an executable plan or
opens the production gate.

`release-preview` and `release-audit` bind at most two distinct staged 300s
Carbon High plans to the existing history. Each slot requires its own
one-call generation and a complete, human-reviewed predecessor. A separate
production run scope fence is implemented but never relaxes the model gate.

`release-stage-exact` prepares a new offline Carbon plan using a hash-pinned
existing full 300s window without re-encoding or approving a submission.

Release-specific approval/step commands are wired to the existing hard live
fence and one-slot policy; predecessor review and verified export are required.
They remain blocked until a trusted real TUI model/media contract exists.


## FINAL_SCOPE_V8: personal manual AGY product

Use an existing private source/output directory outside the repository.
Prepare a local MP4 (path relative to source root):

```powershell
python -m ytresearch extract-video --agy-manual --local-media lecture.mp4 --source-root C:\\private-source --root C:\\private-output
````

Read the returned job_id and chunks. Attach the indicated media in your ordinary AGY client and paste the indicated prompt. For the first practical trial use the existing authorized 300s fixture, one JOINT_AV submission only. Save the actual complete JSON response (no editing) as the indicated response_path (UTF-8). If unsupported, leave missing or save actual invalid response for inspection. Do not share Gold with AGY. Python does not run AGY or count provider calls. Check `extract-status JOB_ID --root C:\\private-output`, then `extract-export JOB_ID --root C:\\private-output` for report.md, transcript.txt, timeline.json, structure.json, typed JSON, tables/charts CSV, frame images, quality.json and raw responses. Partial export is allowed and explicitly marked. `extract-pause` / `extract-resume` retain files without auto submission. URL acquisition uses the existing acquisition-key and explicit download flow with --agy-manual. Actual accuracy and current AGY feature support require the real user trial. Existing historical paired/Writer paths are unchanged.

If an existing local OCR job for the exact same video is available, optionally add
reviewable text changes missed within AGY screen intervals to a new export:
`extract-export JOB_ID --root OUTPUT_ROOT --local-visual-root OCR_ROOT --local-visual-job OCR_JOB_ID`.
No new OCR or AGY request is performed. The additional observations are kept
separate in supplemental-text.json and supplemental-images, with observation
timestamps and review-required flags. No replacement of the original AGY text.

### General personal-use workflow (V8)

Use the single PowerShell helper documented below. No automatic AGY launch or
submission. For a fresh video use local MP4 or existing explicit YouTube
acquisition, then manually capture each prepared clip's response. A completed
or already captured chunk is not automatically submitted again. Existing
output remains available even if optional local OCR fails.

To create or resume the existing local OCR path for a new manual job, after
capturing AGY responses:

```powershell
python -m ytresearch extract-export JOB_ID --root OUTPUT_ROOT --source-root SOURCE_ROOT --paddle-root PREPARED_PADDLE_ROOT
```

This uses the existing TEXT_DET_MAX640_V1 local engine, requested 800ms
sampling and 3000 retained-frame limit, adapting sampling for long video.
An existing completed same-source local bundle can instead be reused with
--local-visual-root and --local-visual-job. These alternatives are explicit
and mutually exclusive. Keep original AGY output and local candidates separate;
no promise of perfect extraction. No new OCR engine, model download or AGY call.

### Single PowerShell launcher

Save the exact script below as `ytr-personal-v2.ps1` outside the repository.
The downloadable conversation artifact is identical (ASCII, LF, 11184 bytes,
SHA-256 `b3e156dd9bd10865ae90616342e1e3939624f55cdfadc73b8dc9257e08a132a6`). Existing repository and .venv, FFmpeg, and for URL
input yt-dlp are prerequisites; no dependency installation. The launcher pins
59040e2212249b9989ab0e4b9281d3f688a57c98 (the product-code commit); if needed it fetches the branch and
checks out that commit in a clean worktree. Default runtime paths are under
LOCALAPPDATA. Run with no arguments for the video/job-ID prompt, or:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$HOME\Downloads\ytr-personal-v2.ps1" -Video "D:\Videos\lecture.mp4"
```

For resume supply -JobId (and the same -Root/-SourceRoot if nondefault).
G copies the prompt, C captures the existing complete JSON from clipboard,
F imports a saved answer, S skips, P pauses, E exports current results.
Choose N (none), R (existing OCR root/job), or P (existing prepared local
Paddle environment). -NoOCR skips the OCR menu. -ExportOnly -JobId imports
nothing and makes no requests. Explicit -PaddleRoot or both
-LocalVisualRoot and -LocalVisualJob select a supplement with -ExportOnly.
Do not repeat an already submitted request. This helper has not been run
on Windows; the earlier 300s core product and existing-OCR reuse were tested,
not general-video download/split/new OCR. New actual testing remains a user
decision. Main/release unchanged.


Actual AGY attachment limit observed on Windows: 52428800 bytes (50 MiB).
New preparations have a distinct job ID and enforce the actual size limit.
Clips already within the limit are retained when possible; oversized clips
are encoded from the original at bounded bitrate with no resizing, deliberate
frame-rate reduction or truncation. Reencoding is lossy. If an older job has
oversized media, pause it and enter the original URL/MP4 again using the
same runtime roots. The completed download receipt is reused. Existing jobs
and responses remain untouched; no automatic response migration or AGY retry.
The launcher displays the measured file size before copying the prompt.

<!-- BEGIN YTR_PERSONAL_PS1 -->
```powershell
# V8 personal local video extraction. Windows PowerShell 5.1 / PowerShell 7.
[CmdletBinding()]
param(
    [string]$Video,
    [string]$JobId,
    [string]$Repo = 'C:\kmj-ai-agent\YouTube-AI-Research-Public',
    [string]$Root = (Join-Path $env:LOCALAPPDATA 'YTR-Local'),
    [string]$SourceRoot = (Join-Path $env:LOCALAPPDATA 'YTR-Source'),
    [string]$PaddleRoot,
    [string]$LocalVisualRoot,
    [string]$LocalVisualJob,
    [switch]$NoOCR,
    [switch]$ExportOnly
)
$ErrorActionPreference = 'Stop'
$Pin = '59040e2212249b9989ab0e4b9281d3f688a57c98'
$Utf8 = New-Object System.Text.UTF8Encoding($false)
$DefaultPaddle = Join-Path $env:LOCALAPPDATA 'YouTube-AI-Research-R01\run-3ebeef987c58'
function File-Sha([string]$Path) { (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() }
function Invoke-Ytr([string[]]$Arguments) {
    $lines = @(& $Python -B -m ytresearch @Arguments)
    $code = $LASTEXITCODE
    try { $r = ConvertFrom-Json -InputObject ($lines -join "`n") -ErrorAction Stop }
    catch { throw "YTR did not return JSON (exit $code): $($lines -join ' ')" }
    if ($code -ne 0) { throw "YTR failed (exit $code): $($r.status) $($r.failure_code)" }
    return $r
}
function Save-Response($Chunk, [string]$Choice) {
    if ($Choice -eq 'C') {
        $answer = [string](Get-Clipboard -Raw)
        $raw = $Utf8.GetBytes($answer)
    } else {
        $file = (Read-Host 'Existing answer JSON file').Trim().Trim('"')
        $raw = [IO.File]::ReadAllBytes($file)
        $answer = $Utf8.GetString($raw)
    }
    $prompt = [IO.File]::ReadAllText($Chunk.prompt_path,$Utf8)
    if ([string]::IsNullOrWhiteSpace($answer) -or $answer.Trim() -eq $prompt.Trim() -or
        $answer.TrimStart().StartsWith('# AGY V7') -or -not $answer.TrimStart([char[]]@([char]0xFEFF,' ',"`r","`n","`t")).StartsWith('{')) {
        Write-Host 'Not an answer JSON (possibly the prompt). Existing files unchanged. Copy the existing answer; do not submit again.'
        return $false
    }
    $dest = [string]$Chunk.response_path
    if (Test-Path -LiteralPath $dest -PathType Leaf) {
        $backup = "$dest.previous-$([Guid]::NewGuid().ToString('N'))"
        Copy-Item -LiteralPath $dest -Destination $backup
    }
    [IO.File]::WriteAllBytes($dest,$raw)
    return $true
}
if ($Video -and $JobId) { throw 'Use -Video or -JobId, not both.' }
if ([bool]$LocalVisualRoot -ne [bool]$LocalVisualJob) { throw 'Provide both local OCR root and job ID.' }
if (($PaddleRoot -and $LocalVisualRoot) -or ($NoOCR -and ($PaddleRoot -or $LocalVisualRoot))) { throw 'Choose only one OCR mode.' }
if ($ExportOnly -and -not $JobId) { throw '-ExportOnly requires -JobId.' }
$Repo = [IO.Path]::GetFullPath($Repo)
$Root = [IO.Path]::GetFullPath($Root)
$SourceRoot = [IO.Path]::GetFullPath($SourceRoot)
$Python = Join-Path $Repo '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) { throw 'Existing YTR Python environment not found. Set -Repo.' }
Push-Location -LiteralPath $Repo
try {
    $head = (& git rev-parse HEAD).Trim()
    if ($LASTEXITCODE -ne 0) { throw 'Not a Git checkout.' }
    if ($head -ne $Pin) {
        if (@(& git status --porcelain).Count -ne 0) { throw 'Repository has local changes; preserve them before updating.' }
        & git fetch origin feature/wp1-research-batch
        if ($LASTEXITCODE -ne 0) { throw 'Git fetch failed.' }
        & git checkout --detach $Pin
        if ($LASTEXITCODE -ne 0) { throw 'Git checkout failed.' }
    }
    New-Item -ItemType Directory -Force -Path $Root,$SourceRoot | Out-Null
    if (-not $JobId -and -not $Video) {
        $Video = (Read-Host 'YouTube URL, local MP4 path, or existing 64-character job ID').Trim().Trim('"')
        if ($Video -match '^[0-9a-f]{64}$') { $JobId=$Video; $Video=$null }
    }
    if (-not $JobId) {
        if ([string]::IsNullOrWhiteSpace($Video)) { throw 'No video selected.' }
        $Video = $Video.Trim().Trim('"')
        $common = @('extract-video','--agy-manual','--root',$Root,'--source-root',$SourceRoot)
        if ($Video -match '^https?://') {
            $state = Invoke-Ytr -Arguments ($common + @($Video))
            if ($state.status -eq 'ACQUISITION_PLANNED_NO_NETWORK') {
                $receipt = Join-Path $SourceRoot ("av-acq\{0}\receipt.json" -f $state.acquisition_key)
                $download = @('--acquisition-key',[string]$state.acquisition_key)
                if (-not (Test-Path -LiteralPath $receipt -PathType Leaf)) {
                    if ((Read-Host 'Download the selected YouTube video? Type YES') -cne 'YES') { return }
                    $download += '--confirm-download'
                }
                $state = Invoke-Ytr -Arguments ($common + @($Video) + $download)
            }
        } else {
            $file = Get-Item -LiteralPath $Video
            if ($file.PSIsContainer -or $file.Extension -ine '.mp4') { throw 'Select an existing MP4 file.' }
            $hash = File-Sha $file.FullName
            $name = "$hash.mp4"
            $staged = Join-Path $SourceRoot $name
            if (-not (Test-Path -LiteralPath $staged -PathType Leaf)) {
                $temp = "$staged.part-$([Guid]::NewGuid().ToString('N'))"
                try { [IO.File]::Copy($file.FullName,$temp); if ((File-Sha $temp) -ne $hash) { throw 'Source copy changed.' }; [IO.File]::Move($temp,$staged) }
                finally { if (Test-Path -LiteralPath $temp -PathType Leaf) { Remove-Item -LiteralPath $temp } }
            }
            if ((File-Sha $staged) -ne $hash) { throw 'Existing source copy changed.' }
            $state = Invoke-Ytr -Arguments ($common + @('--local-media',$name))
        }
        $JobId = [string]$state.job_id
    } else {
        if ($JobId -notmatch '^[0-9a-f]{64}$') { throw 'Invalid job ID.' }
        $state = Invoke-Ytr -Arguments @('extract-status',$JobId,'--root',$Root)
    }
    if ($state.status -eq 'MANUAL_PAUSED' -and -not $ExportOnly) {
        $state = Invoke-Ytr -Arguments @('extract-resume',$JobId,'--root',$Root,'--source-root',$SourceRoot)
    }
    if ($JobId -notmatch '^[0-9a-f]{64}$' -or -not $state.chunks) { throw 'Manual preparation incomplete. Re-run the same input to continue.' }
    Write-Host "Job: $JobId | $(@($state.chunks).Count) chunks | $($state.duration_ms) ms"
    Write-Host 'Keep this job ID to resume. No automatic AGY launch, submission or retry.'
    if (-not $ExportOnly) {
        foreach ($chunk in @($state.chunks)) {
            if ($chunk.state -in @('COMPLETE','PARTIAL','REFUSED')) { Write-Host "Chunk $($chunk.index): existing $($chunk.state) response retained."; continue }
            Write-Host "`nChunk $($chunk.index): $($chunk.state) | $($chunk.start_ms)-$($chunk.end_ms) ms"
            Write-Host "Media:  $($chunk.media_path)"
            Write-Host "Prompt: $($chunk.prompt_path)"
            if ($chunk.state -eq 'MISSING') {
                Write-Host 'For an authorized new manual request, choose G to copy the prompt, attach only this clip in AGY, then copy the full JSON answer.'
                Write-Host 'If already submitted, recover that answer; do not repeat a request. Use normal subscription and no extra paid credits.'
            } else { Write-Host 'Invalid existing response. Import a better copy of the SAME answer, not a new submission.' }
            while ($true) {
                $choice = (Read-Host 'G=copy prompt for a new request, C=capture existing answer (default), F=file, S=skip, P=pause, E=export now').Trim().ToUpperInvariant()
                if (-not $choice) { $choice='C' }
                if ($choice -eq 'G') {
                    if ($chunk.state -ne 'MISSING') { Write-Host 'Existing response retained; use C or F to recover the same answer.'; continue }
                    $bytes = (Get-Item -LiteralPath $chunk.media_path).Length
                    if ($bytes -gt 52428800) { Write-Host 'Legacy clip exceeds the observed AGY limit. Pause and enter the original URL or MP4 again to prepare capped clips. Do not resubmit this oversized clip.'; continue }
                    Write-Host ("Attachment size: {0:N2} MiB / 50 MiB" -f ($bytes / 1MB))
                    Set-Clipboard -Value ([IO.File]::ReadAllText($chunk.prompt_path,$Utf8))
                    Write-Host 'Prompt copied. Return here with the actual answer on the clipboard.'
                    continue
                }
                if ($choice -eq 'P') {
                    $null = Invoke-Ytr -Arguments @('extract-pause',$JobId,'--root',$Root)
                    Write-Host "Paused. Resume: -JobId $JobId -Root `"$Root`" -SourceRoot `"$SourceRoot`""
                    return
                }
                if ($choice -in @('S','E')) { break }
                if ($choice -notin @('C','F')) { continue }
                if (Save-Response -Chunk $chunk -Choice $choice) {
                    $now = Invoke-Ytr -Arguments @('extract-status',$JobId,'--root',$Root)
                    $saved = @($now.chunks | Where-Object { $_.index -eq $chunk.index })[0]
                    Write-Host "Saved: $($saved.state) $($saved.error)"
                    if ($saved.state -eq 'INVALID') { Write-Host 'Original saved. Import again from the same existing answer later; no automatic retry.' }
                    break
                }
            }
            if ($choice -eq 'E') { break }
        }
    }
    $exportArgs = @('extract-export',$JobId,'--root',$Root)
    $baseResult = Invoke-Ytr -Arguments $exportArgs
    Write-Host "Base export: $($baseResult.output_path)"
    $result = $baseResult
    if (-not $NoOCR -and -not $PaddleRoot -and -not $LocalVisualRoot -and -not $ExportOnly) {
        $ocr = (Read-Host 'Optional local supplement: N=none (default), R=reuse existing OCR, P=run/resume PaddleOCR').Trim().ToUpperInvariant()
        if ($ocr -eq 'P') {
            $PaddleRoot = (Read-Host "Prepared Paddle root [Enter: $DefaultPaddle]").Trim().Trim('"')
            if (-not $PaddleRoot) { $PaddleRoot=$DefaultPaddle }
        } elseif ($ocr -eq 'R') {
            $LocalVisualRoot=(Read-Host 'Existing local OCR output root').Trim().Trim('"')
            $LocalVisualJob=(Read-Host 'Existing local OCR job ID').Trim()
            if (-not $LocalVisualRoot -or -not $LocalVisualJob) { throw 'Existing OCR root and job ID required. Base export retained.' }
        }
    }
    try {
        if ($PaddleRoot) {
            $PaddleRoot=[IO.Path]::GetFullPath($PaddleRoot)
            Write-Host 'Running/reusing existing local PaddleOCR checkpoint; no AGY calls.'
            $result=Invoke-Ytr -Arguments ($exportArgs + @('--source-root',$SourceRoot,'--paddle-root',$PaddleRoot))
        } elseif ($LocalVisualRoot) {
            $result=Invoke-Ytr -Arguments ($exportArgs + @('--local-visual-root',$LocalVisualRoot,'--local-visual-job',$LocalVisualJob))
        }
    } catch { Write-Warning "Optional supplement failed. Base output is preserved. $($_.Exception.Message)" }
    $result | ConvertTo-Json -Depth 40
    Write-Host "Output: $($result.output_path)"
    Write-Host 'Review report.md and quality.json. Missing/invalid/recovered material remains review-required.'
} finally { Pop-Location }
```
<!-- END YTR_PERSONAL_PS1 -->

## FINAL_SCOPE_V9: automatic native ACP extraction

AGY >=1.5.27 officially supports video embedded resources in ACP session/prompt:
https://github.com/google-antigravity/antigravity-cli/releases/tag/1.5.27.
Existing capped media preparation and optional OCR/export remain unchanged.
The V9 product uses the installed agy executable, a fresh ACP stdio session,
existing advertised model/effort selectors, one native Base64 video/mp4
resource plus exact V7 prompt, and terminal response streaming. It does not
use a GUI, clipboard, file-reading workaround, permission bypass or API key.

For the first explicitly authorized single-clip actual test, prepare with
existing capped V8 workflow, then run:

```powershell
python -m ytresearch extract-resume JOB_ID --root OUTPUT_ROOT --source-root SOURCE_ROOT --agy-auto --chunk-index 1
```

A selected missing clip is attempted once. Existing responses are retained.
The actual request metadata, exact returned turn bytes, stderr and capture
summary are under av-manual/JOB_ID/acp/0001; the original joined assistant
message is stored at incoming/0001.json after end_turn. Thought text is not
included. A failed/ambiguous attempt is not replayed. No actual provider
usage, effective model, received media bytes or source accuracy claim.
Normal user subscription, ordinary permissions; no automatic approval of
server requests. Initial remaining research trial max one selected clip;
after explicit owner acceptance, normal personal use may request a bounded
number of missing clips using --max-chunks N. No automatic retries.
Use extract-export, with optional existing or new local OCR as before.
Actual Windows ACP video turn and general automatic launcher are not yet
verified. The old manual launcher is retained as historical recovery.

### V9 single PowerShell launcher

Save the following as `ytr-personal-v3.ps1` outside the repository.
The downloadable script is ASCII/LF, 9071 bytes, SHA-256
`07f22beadab112d616d2bee7e58ff3c05d70d377ddcae7cb33abc6862dfb840f`.
It pins product code 6d338988eb1e00425c468859e729d76d576bc44b. It keeps the same source/output roots and
reuses existing valid acquisition receipts. For a previous oversized job,
enter the original URL or MP4 again; the capped preparation uses a new job.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$HOME\Downloads\ytr-personal-v3.ps1" -PrepareOnly
```

-PrepareOnly runs no AGY operation. Without it, the launcher displays the
pending clip count and requests RUN once, then calls native ACP with no
clipboard actions, GUI or per-clip operator input. Initial actual test is
one clip only (-MaxChunks 1, default); any further use is an owner decision.
-JobId resumes existing work; -ExportOnly -JobId exports saved responses
without AGY. Existing -NoOCR / -PaddleRoot / -LocalVisualRoot and
-LocalVisualJob remain usable. Automatic retries are absent; inspect the
attempt directory on failure. Optional OCR failure retains base output.
The launcher and actual native ACP video turn have not been executed on
Windows in development. No provider usage or accuracy claim.

<!-- BEGIN YTR_PERSONAL_V3_PS1 -->
```powershell
# V9 personal native ACP video extraction. Windows PowerShell 5.1 / PowerShell 7.
[CmdletBinding()]
param(
    [string]$Video,
    [string]$JobId,
    [string]$Repo = 'C:\kmj-ai-agent\YouTube-AI-Research-Public',
    [string]$Root = (Join-Path $env:LOCALAPPDATA 'YTR-Local'),
    [string]$SourceRoot = (Join-Path $env:LOCALAPPDATA 'YTR-Source'),
    [string]$PaddleRoot,
    [string]$LocalVisualRoot,
    [string]$LocalVisualJob,
    [switch]$NoOCR,
    [switch]$ExportOnly,
    [switch]$PrepareOnly,
    [ValidateRange(1,10000)][int]$MaxChunks = 1
)
$ErrorActionPreference = 'Stop'
$Pin = '6d338988eb1e00425c468859e729d76d576bc44b'
$DefaultPaddle = Join-Path $env:LOCALAPPDATA 'YouTube-AI-Research-R01\run-3ebeef987c58'
function File-Sha([string]$Path) { (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() }
function Invoke-Ytr([string[]]$Arguments) {
    $lines = @(& $Python -B -m ytresearch @Arguments)
    $code = $LASTEXITCODE
    try { $r = ConvertFrom-Json -InputObject ($lines -join "`n") -ErrorAction Stop }
    catch { throw "YTR did not return JSON (exit $code): $($lines -join ' ')" }
    if ($code -ne 0) { throw "YTR failed (exit $code): $($r.status) $($r.failure_code)" }
    return $r
}
if ($Video -and $JobId) { throw 'Use -Video or -JobId, not both.' }
if ([bool]$LocalVisualRoot -ne [bool]$LocalVisualJob) { throw 'Provide both local OCR root and job ID.' }
if (($PaddleRoot -and $LocalVisualRoot) -or ($NoOCR -and ($PaddleRoot -or $LocalVisualRoot))) { throw 'Choose only one OCR mode.' }
if ($ExportOnly -and -not $JobId) { throw '-ExportOnly requires -JobId.' }
if ($ExportOnly -and $PrepareOnly) { throw 'Choose only one of -ExportOnly or -PrepareOnly.' }
$Repo = [IO.Path]::GetFullPath($Repo)
$Root = [IO.Path]::GetFullPath($Root)
$SourceRoot = [IO.Path]::GetFullPath($SourceRoot)
$Python = Join-Path $Repo '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) { throw 'Existing YTR Python environment not found. Set -Repo.' }
Push-Location -LiteralPath $Repo
try {
    $head = (& git rev-parse HEAD).Trim()
    if ($LASTEXITCODE -ne 0) { throw 'Not a Git checkout.' }
    if ($head -ne $Pin) {
        if (@(& git status --porcelain).Count -ne 0) { throw 'Repository has local changes; preserve them before updating.' }
        & git fetch origin feature/wp1-research-batch
        if ($LASTEXITCODE -ne 0) { throw 'Git fetch failed.' }
        & git checkout --detach $Pin
        if ($LASTEXITCODE -ne 0) { throw 'Git checkout failed.' }
    }
    New-Item -ItemType Directory -Force -Path $Root,$SourceRoot | Out-Null
    if (-not $JobId -and -not $Video) {
        $Video = (Read-Host 'YouTube URL, local MP4 path, or existing 64-character job ID').Trim().Trim('"')
        if ($Video -match '^[0-9a-f]{64}$') { $JobId=$Video; $Video=$null }
    }
    if (-not $JobId) {
        if ([string]::IsNullOrWhiteSpace($Video)) { throw 'No video selected.' }
        $Video = $Video.Trim().Trim('"')
        $common = @('extract-video','--agy-manual','--root',$Root,'--source-root',$SourceRoot)
        if ($Video -match '^https?://') {
            $state = Invoke-Ytr -Arguments ($common + @($Video))
            if ($state.status -eq 'ACQUISITION_PLANNED_NO_NETWORK') {
                $receipt = Join-Path $SourceRoot ("av-acq\{0}\receipt.json" -f $state.acquisition_key)
                $download = @('--acquisition-key',[string]$state.acquisition_key)
                if (-not (Test-Path -LiteralPath $receipt -PathType Leaf)) {
                    if ((Read-Host 'Download the selected YouTube video? Type YES') -cne 'YES') { return }
                    $download += '--confirm-download'
                }
                $state = Invoke-Ytr -Arguments ($common + @($Video) + $download)
            }
        } else {
            $file = Get-Item -LiteralPath $Video
            if ($file.PSIsContainer -or $file.Extension -ine '.mp4') { throw 'Select an existing MP4 file.' }
            $hash = File-Sha $file.FullName
            $name = "$hash.mp4"
            $staged = Join-Path $SourceRoot $name
            if (-not (Test-Path -LiteralPath $staged -PathType Leaf)) {
                $temp = "$staged.part-$([Guid]::NewGuid().ToString('N'))"
                try { [IO.File]::Copy($file.FullName,$temp); if ((File-Sha $temp) -ne $hash) { throw 'Source copy changed.' }; [IO.File]::Move($temp,$staged) }
                finally { if (Test-Path -LiteralPath $temp -PathType Leaf) { Remove-Item -LiteralPath $temp } }
            }
            if ((File-Sha $staged) -ne $hash) { throw 'Existing source copy changed.' }
            $state = Invoke-Ytr -Arguments ($common + @('--local-media',$name))
        }
        $JobId = [string]$state.job_id
    } else {
        if ($JobId -notmatch '^[0-9a-f]{64}$') { throw 'Invalid job ID.' }
        $state = Invoke-Ytr -Arguments @('extract-status',$JobId,'--root',$Root)
    }
    if ($state.status -eq 'MANUAL_PAUSED' -and -not $ExportOnly) {
        $state = Invoke-Ytr -Arguments @('extract-resume',$JobId,'--root',$Root,'--source-root',$SourceRoot)
    }
    if ($JobId -notmatch '^[0-9a-f]{64}$' -or -not $state.chunks) { throw 'Manual preparation incomplete. Re-run the same input to continue.' }
    Write-Host "Job: $JobId | $(@($state.chunks).Count) chunks | $($state.duration_ms) ms"
    Write-Host 'Keep this job ID to resume. ACP uses the installed AGY account; no clipboard or retry.'
    foreach ($chunk in @($state.chunks)) {
        $bytes = (Get-Item -LiteralPath $chunk.media_path).Length
        Write-Host ("Chunk {0}: {1}, {2:N2} MiB" -f $chunk.index,$chunk.state,($bytes / 1MB))
    }
    if ($PrepareOnly) { $state | ConvertTo-Json -Depth 40; return }
    $autoFailed = $false
    if (-not $ExportOnly) {
        $pending = @($state.chunks | Where-Object { $_.state -eq 'MISSING' })
        $count = [Math]::Min($MaxChunks,$pending.Count)
        if ($count -gt 0) {
            $selected = @($pending | Select-Object -First $count)
            foreach ($chunk in $selected) {
                if ($chunk.acp_attempt_exists) { throw 'Prior ACP attempt exists. Inspect existing evidence; do not resubmit.' }
                if ((Get-Item -LiteralPath $chunk.media_path).Length -gt 52428800) { throw 'Legacy clip exceeds AGY limit. Re-enter original video to prepare capped clips.' }
            }
            Write-Host "Planned: at most $count new ACP prompts. Initial research test: ONE only; larger batches only after owner acceptance. Normal subscription, extra credits OFF."
            if ((Read-Host 'Type RUN to execute the displayed count, or press Enter for preparation only') -cne 'RUN') { return }
            try {
                $auto = Invoke-Ytr -Arguments @('extract-resume',$JobId,'--root',$Root,'--source-root',$SourceRoot,'--agy-auto','--max-chunks',[string]$count)
                $auto | ConvertTo-Json -Depth 40
                if (@($auto.acp_attempts | Where-Object { $_.response_state -ne 'COMPLETE' }).Count -gt 0) { $autoFailed = $true }
            } catch { $autoFailed=$true; Write-Warning "ACP stopped; no retry. $($_.Exception.Message)" }
        }
    }
    $exportArgs = @('extract-export',$JobId,'--root',$Root)
    $baseResult = Invoke-Ytr -Arguments $exportArgs
    Write-Host "Base export: $($baseResult.output_path)"
    $result = $baseResult
    if ($autoFailed) { Write-Warning "ACP not complete. Base output retained: $($baseResult.output_path)"; return }
    if (-not $NoOCR -and -not $PaddleRoot -and -not $LocalVisualRoot -and -not $ExportOnly) {
        $ocr = (Read-Host 'Optional local supplement: N=none (default), R=reuse existing OCR, P=run/resume PaddleOCR').Trim().ToUpperInvariant()
        if ($ocr -eq 'P') {
            $PaddleRoot = (Read-Host "Prepared Paddle root [Enter: $DefaultPaddle]").Trim().Trim('"')
            if (-not $PaddleRoot) { $PaddleRoot=$DefaultPaddle }
        } elseif ($ocr -eq 'R') {
            $LocalVisualRoot=(Read-Host 'Existing local OCR output root').Trim().Trim('"')
            $LocalVisualJob=(Read-Host 'Existing local OCR job ID').Trim()
            if (-not $LocalVisualRoot -or -not $LocalVisualJob) { throw 'Existing OCR root and job ID required. Base export retained.' }
        }
    }
    try {
        if ($PaddleRoot) {
            $PaddleRoot=[IO.Path]::GetFullPath($PaddleRoot)
            Write-Host 'Running/reusing existing local PaddleOCR checkpoint; no AGY calls.'
            $result=Invoke-Ytr -Arguments ($exportArgs + @('--source-root',$SourceRoot,'--paddle-root',$PaddleRoot))
        } elseif ($LocalVisualRoot) {
            $result=Invoke-Ytr -Arguments ($exportArgs + @('--local-visual-root',$LocalVisualRoot,'--local-visual-job',$LocalVisualJob))
        }
    } catch { Write-Warning "Optional supplement failed. Base output is preserved. $($_.Exception.Message)" }
    $result | ConvertTo-Json -Depth 40
    Write-Host "Output: $($result.output_path)"
    Write-Host 'Review report.md and quality.json. Missing/invalid/recovered material remains review-required.'
} finally { Pop-Location }
```
<!-- END YTR_PERSONAL_V3_PS1 -->

### V9 ACP 20MB correction (current launcher v4)

Actual installed AGY 1.5.31 rejected the first 39 MiB resource with JSON-RPC
-32602, "media exceeds 20MB limit". This supersedes the earlier 50 MiB
preparation ceiling for new ACP jobs. The exact measurement convention is
not established. Conservative local limits: 14,800,000 raw media bytes and
20,000,000 complete serialized ACP request bytes, with a prelaunch upper
bound and final frame check. Retain 300-second windows, original resolution
and 192k audio; lower video bitrate can reduce visual fidelity. Previous
small clips are reused where compatible; old jobs, responses and attempted
turns are unchanged. Re-enter original URL to reuse the acquired source.
The previous two-attempt research allocation is conservatively exhausted;
no new test or replay is authorized by this correction. Provider usage unknown.

Save the following as `ytr-personal-v4.ps1` outside the repository. ASCII/LF,
9481 bytes, SHA-256 `8ad0c2bef2f3911228b9880bae1d2bfb70268cc7327d0bf1e4b87643a244c8d9`.
It pins e18ad89a84a3a928f803d99207198e46f9ce26d3. Use -PrepareOnly for the same URL, without any AGY operation.
New actual Windows preparation, ACP acceptance and visual quality are not yet
verified. Previous launchers are historical. No new actual submission.

<!-- BEGIN YTR_PERSONAL_V4_PS1 -->
```powershell
# V9 personal native ACP video extraction (20 MB resource limit). Windows PowerShell 5.1 / PowerShell 7.
[CmdletBinding()]
param(
    [string]$Video,
    [string]$JobId,
    [string]$Repo = 'C:\kmj-ai-agent\YouTube-AI-Research-Public',
    [string]$Root = (Join-Path $env:LOCALAPPDATA 'YTR-Local'),
    [string]$SourceRoot = (Join-Path $env:LOCALAPPDATA 'YTR-Source'),
    [string]$PaddleRoot,
    [string]$LocalVisualRoot,
    [string]$LocalVisualJob,
    [switch]$NoOCR,
    [switch]$ExportOnly,
    [switch]$PrepareOnly,
    [ValidateRange(1,10000)][int]$MaxChunks = 1
)
$ErrorActionPreference = 'Stop'
$Pin = 'e18ad89a84a3a928f803d99207198e46f9ce26d3'
$DefaultPaddle = Join-Path $env:LOCALAPPDATA 'YouTube-AI-Research-R01\run-3ebeef987c58'
function File-Sha([string]$Path) { (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() }
function Invoke-Ytr([string[]]$Arguments) {
    $lines = @(& $Python -B -m ytresearch @Arguments)
    $code = $LASTEXITCODE
    try { $r = ConvertFrom-Json -InputObject ($lines -join "`n") -ErrorAction Stop }
    catch { throw "YTR did not return JSON (exit $code): $($lines -join ' ')" }
    if ($code -ne 0) { throw "YTR failed (exit $code): $($r.status) $($r.failure_code)" }
    return $r
}
if ($Video -and $JobId) { throw 'Use -Video or -JobId, not both.' }
if ([bool]$LocalVisualRoot -ne [bool]$LocalVisualJob) { throw 'Provide both local OCR root and job ID.' }
if (($PaddleRoot -and $LocalVisualRoot) -or ($NoOCR -and ($PaddleRoot -or $LocalVisualRoot))) { throw 'Choose only one OCR mode.' }
if ($ExportOnly -and -not $JobId) { throw '-ExportOnly requires -JobId.' }
if ($ExportOnly -and $PrepareOnly) { throw 'Choose only one of -ExportOnly or -PrepareOnly.' }
$Repo = [IO.Path]::GetFullPath($Repo)
$Root = [IO.Path]::GetFullPath($Root)
$SourceRoot = [IO.Path]::GetFullPath($SourceRoot)
$Python = Join-Path $Repo '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) { throw 'Existing YTR Python environment not found. Set -Repo.' }
Push-Location -LiteralPath $Repo
try {
    $head = (& git rev-parse HEAD).Trim()
    if ($LASTEXITCODE -ne 0) { throw 'Not a Git checkout.' }
    if ($head -ne $Pin) {
        if (@(& git status --porcelain).Count -ne 0) { throw 'Repository has local changes; preserve them before updating.' }
        & git fetch origin feature/wp1-research-batch
        if ($LASTEXITCODE -ne 0) { throw 'Git fetch failed.' }
        & git checkout --detach $Pin
        if ($LASTEXITCODE -ne 0) { throw 'Git checkout failed.' }
    }
    New-Item -ItemType Directory -Force -Path $Root,$SourceRoot | Out-Null
    if (-not $JobId -and -not $Video) {
        $Video = (Read-Host 'YouTube URL, local MP4 path, or existing 64-character job ID').Trim().Trim('"')
        if ($Video -match '^[0-9a-f]{64}$') { $JobId=$Video; $Video=$null }
    }
    if (-not $JobId) {
        if ([string]::IsNullOrWhiteSpace($Video)) { throw 'No video selected.' }
        $Video = $Video.Trim().Trim('"')
        $common = @('extract-video','--agy-manual','--root',$Root,'--source-root',$SourceRoot)
        if ($Video -match '^https?://') {
            $state = Invoke-Ytr -Arguments ($common + @($Video))
            if ($state.status -eq 'ACQUISITION_PLANNED_NO_NETWORK') {
                $receipt = Join-Path $SourceRoot ("av-acq\{0}\receipt.json" -f $state.acquisition_key)
                $download = @('--acquisition-key',[string]$state.acquisition_key)
                if (-not (Test-Path -LiteralPath $receipt -PathType Leaf)) {
                    if ((Read-Host 'Download the selected YouTube video? Type YES') -cne 'YES') { return }
                    $download += '--confirm-download'
                }
                $state = Invoke-Ytr -Arguments ($common + @($Video) + $download)
            }
        } else {
            $file = Get-Item -LiteralPath $Video
            if ($file.PSIsContainer -or $file.Extension -ine '.mp4') { throw 'Select an existing MP4 file.' }
            $hash = File-Sha $file.FullName
            $name = "$hash.mp4"
            $staged = Join-Path $SourceRoot $name
            if (-not (Test-Path -LiteralPath $staged -PathType Leaf)) {
                $temp = "$staged.part-$([Guid]::NewGuid().ToString('N'))"
                try { [IO.File]::Copy($file.FullName,$temp); if ((File-Sha $temp) -ne $hash) { throw 'Source copy changed.' }; [IO.File]::Move($temp,$staged) }
                finally { if (Test-Path -LiteralPath $temp -PathType Leaf) { Remove-Item -LiteralPath $temp } }
            }
            if ((File-Sha $staged) -ne $hash) { throw 'Existing source copy changed.' }
            $state = Invoke-Ytr -Arguments ($common + @('--local-media',$name))
        }
        $JobId = [string]$state.job_id
    } else {
        if ($JobId -notmatch '^[0-9a-f]{64}$') { throw 'Invalid job ID.' }
        $state = Invoke-Ytr -Arguments @('extract-status',$JobId,'--root',$Root)
    }
    if ($state.status -eq 'MANUAL_PAUSED' -and -not $ExportOnly) {
        $state = Invoke-Ytr -Arguments @('extract-resume',$JobId,'--root',$Root,'--source-root',$SourceRoot)
    }
    if ($JobId -notmatch '^[0-9a-f]{64}$' -or -not $state.chunks) { throw 'Manual preparation incomplete. Re-run the same input to continue.' }
    Write-Host "Job: $JobId | $(@($state.chunks).Count) chunks | $($state.duration_ms) ms"
    Write-Host 'Keep this job ID to resume. ACP uses the installed AGY account; no clipboard or retry.'
    foreach ($chunk in @($state.chunks)) {
        $bytes = (Get-Item -LiteralPath $chunk.media_path).Length
        Write-Host ("Chunk {0}: {1}, {2:N2} MB ({3} bytes)" -f $chunk.index,$chunk.state,($bytes / 1000000),$bytes)
        if ($null -ne $chunk.acp_request_upper_bytes) { Write-Host ("  ACP request upper bound: {0} bytes / 20000000" -f $chunk.acp_request_upper_bytes) }
    }
    if ($PrepareOnly) { $state | ConvertTo-Json -Depth 40; return }
    $autoFailed = $false
    if (-not $ExportOnly) {
        $pending = @($state.chunks | Where-Object { $_.state -eq 'MISSING' })
        $count = [Math]::Min($MaxChunks,$pending.Count)
        if ($count -gt 0) {
            $selected = @($pending | Select-Object -First $count)
            foreach ($chunk in $selected) {
                if ($chunk.acp_attempt_exists) { throw 'Prior ACP attempt exists. Inspect existing evidence; do not resubmit.' }
                if ((Get-Item -LiteralPath $chunk.media_path).Length -gt 14800000) { throw 'Legacy clip exceeds new ACP cap. Re-enter original video to prepare capped clips.' }
                if ($null -ne $chunk.acp_request_upper_bytes -and $chunk.acp_request_upper_bytes -gt 20000000) { throw 'ACP request exceeds local wire cap.' }
            }
            Write-Host "Planned: at most $count new ACP prompts. Previous research allocation exhausted; no new test authorized by this correction. Only explicitly approved new personal use. Normal subscription, extra credits OFF."
            if ((Read-Host 'Type RUN to execute the displayed count, or press Enter for preparation only') -cne 'RUN') { return }
            try {
                $auto = Invoke-Ytr -Arguments @('extract-resume',$JobId,'--root',$Root,'--source-root',$SourceRoot,'--agy-auto','--max-chunks',[string]$count)
                $auto | ConvertTo-Json -Depth 40
                if (@($auto.acp_attempts | Where-Object { $_.response_state -ne 'COMPLETE' }).Count -gt 0) { $autoFailed = $true }
            } catch { $autoFailed=$true; Write-Warning "ACP stopped; no retry. $($_.Exception.Message)" }
        }
    }
    $exportArgs = @('extract-export',$JobId,'--root',$Root)
    $baseResult = Invoke-Ytr -Arguments $exportArgs
    Write-Host "Base export: $($baseResult.output_path)"
    $result = $baseResult
    if ($autoFailed) { Write-Warning "ACP not complete. Base output retained: $($baseResult.output_path)"; return }
    if (-not $NoOCR -and -not $PaddleRoot -and -not $LocalVisualRoot -and -not $ExportOnly) {
        $ocr = (Read-Host 'Optional local supplement: N=none (default), R=reuse existing OCR, P=run/resume PaddleOCR').Trim().ToUpperInvariant()
        if ($ocr -eq 'P') {
            $PaddleRoot = (Read-Host "Prepared Paddle root [Enter: $DefaultPaddle]").Trim().Trim('"')
            if (-not $PaddleRoot) { $PaddleRoot=$DefaultPaddle }
        } elseif ($ocr -eq 'R') {
            $LocalVisualRoot=(Read-Host 'Existing local OCR output root').Trim().Trim('"')
            $LocalVisualJob=(Read-Host 'Existing local OCR job ID').Trim()
            if (-not $LocalVisualRoot -or -not $LocalVisualJob) { throw 'Existing OCR root and job ID required. Base export retained.' }
        }
    }
    try {
        if ($PaddleRoot) {
            $PaddleRoot=[IO.Path]::GetFullPath($PaddleRoot)
            Write-Host 'Running/reusing existing local PaddleOCR checkpoint; no AGY calls.'
            $result=Invoke-Ytr -Arguments ($exportArgs + @('--source-root',$SourceRoot,'--paddle-root',$PaddleRoot))
        } elseif ($LocalVisualRoot) {
            $result=Invoke-Ytr -Arguments ($exportArgs + @('--local-visual-root',$LocalVisualRoot,'--local-visual-job',$LocalVisualJob))
        }
    } catch { Write-Warning "Optional supplement failed. Base output is preserved. $($_.Exception.Message)" }
    $result | ConvertTo-Json -Depth 40
    Write-Host "Output: $($result.output_path)"
    Write-Host 'Review report.md and quality.json. Missing/invalid/recovered material remains review-required.'
} finally { Pop-Location }
```
<!-- END YTR_PERSONAL_V4_PS1 -->

### V9 partial-response export projection

The measured ACP transfer/capture works on the reported Windows 1.5.31
trial; the returned response was PARTIAL, not complete. Preserve raw responses
and existing attempts. With the updated product code checked out, run
`python -m ytresearch extract-export JOB_ID --root OUTPUT_ROOT` to rebuild
from existing responses without AGY. The revised export identity creates
a new directory rather than replacing a previous export. Partial response
visual gaps are explicit VISUAL_MISSING intervals; dates and adjacent
currency labels are separate review-only candidates in structure.json and
charts/date-labels.csv (when present), not numeric calibrated chart_series.
The existing optional same-source local OCR flags can add reviewable
samples inside gaps; they do not certify the whole interval or modify the
raw AGY result. No new model prompt is authorized by this correction.
The older v4 launcher remains pinned to the historical executable baseline.

### Current V9 launcher pin (v5)

Use `ytr-personal-v5.ps1` for the updated partial-response projection. Its
only changes from the canonical v4 script are the first comment and
executable pin; all submission/consent/stop behavior is unchanged.
ASCII/LF 9484 bytes, SHA-256 `5648ff65af84d0b56fa0d12c8bc0b2b8bbd8949f01ae60ff453085fba7689bfa`.
For the already captured job use **-ExportOnly -JobId JOB_ID -NoOCR**.
This checks out the exact executable commit 7238b8589eecd95935f3e6b92790e78a75960910 and rebuilds from the
saved response; it performs no AGY operation. Optional local OCR can be
requested explicitly with the existing -PaddleRoot or -LocalVisualRoot /
-LocalVisualJob parameters instead of -NoOCR. The previous research and
personal prompt allocations are exhausted; no further prompt is approved.

<!-- BEGIN YTR_PERSONAL_V5_PS1 -->
```powershell
# V9 personal native ACP video extraction (partial-response export). Windows PowerShell 5.1 / PowerShell 7.
[CmdletBinding()]
param(
    [string]$Video,
    [string]$JobId,
    [string]$Repo = 'C:\kmj-ai-agent\YouTube-AI-Research-Public',
    [string]$Root = (Join-Path $env:LOCALAPPDATA 'YTR-Local'),
    [string]$SourceRoot = (Join-Path $env:LOCALAPPDATA 'YTR-Source'),
    [string]$PaddleRoot,
    [string]$LocalVisualRoot,
    [string]$LocalVisualJob,
    [switch]$NoOCR,
    [switch]$ExportOnly,
    [switch]$PrepareOnly,
    [ValidateRange(1,10000)][int]$MaxChunks = 1
)
$ErrorActionPreference = 'Stop'
$Pin = '7238b8589eecd95935f3e6b92790e78a75960910'
$DefaultPaddle = Join-Path $env:LOCALAPPDATA 'YouTube-AI-Research-R01\run-3ebeef987c58'
function File-Sha([string]$Path) { (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() }
function Invoke-Ytr([string[]]$Arguments) {
    $lines = @(& $Python -B -m ytresearch @Arguments)
    $code = $LASTEXITCODE
    try { $r = ConvertFrom-Json -InputObject ($lines -join "`n") -ErrorAction Stop }
    catch { throw "YTR did not return JSON (exit $code): $($lines -join ' ')" }
    if ($code -ne 0) { throw "YTR failed (exit $code): $($r.status) $($r.failure_code)" }
    return $r
}
if ($Video -and $JobId) { throw 'Use -Video or -JobId, not both.' }
if ([bool]$LocalVisualRoot -ne [bool]$LocalVisualJob) { throw 'Provide both local OCR root and job ID.' }
if (($PaddleRoot -and $LocalVisualRoot) -or ($NoOCR -and ($PaddleRoot -or $LocalVisualRoot))) { throw 'Choose only one OCR mode.' }
if ($ExportOnly -and -not $JobId) { throw '-ExportOnly requires -JobId.' }
if ($ExportOnly -and $PrepareOnly) { throw 'Choose only one of -ExportOnly or -PrepareOnly.' }
$Repo = [IO.Path]::GetFullPath($Repo)
$Root = [IO.Path]::GetFullPath($Root)
$SourceRoot = [IO.Path]::GetFullPath($SourceRoot)
$Python = Join-Path $Repo '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) { throw 'Existing YTR Python environment not found. Set -Repo.' }
Push-Location -LiteralPath $Repo
try {
    $head = (& git rev-parse HEAD).Trim()
    if ($LASTEXITCODE -ne 0) { throw 'Not a Git checkout.' }
    if ($head -ne $Pin) {
        if (@(& git status --porcelain).Count -ne 0) { throw 'Repository has local changes; preserve them before updating.' }
        & git fetch origin feature/wp1-research-batch
        if ($LASTEXITCODE -ne 0) { throw 'Git fetch failed.' }
        & git checkout --detach $Pin
        if ($LASTEXITCODE -ne 0) { throw 'Git checkout failed.' }
    }
    New-Item -ItemType Directory -Force -Path $Root,$SourceRoot | Out-Null
    if (-not $JobId -and -not $Video) {
        $Video = (Read-Host 'YouTube URL, local MP4 path, or existing 64-character job ID').Trim().Trim('"')
        if ($Video -match '^[0-9a-f]{64}$') { $JobId=$Video; $Video=$null }
    }
    if (-not $JobId) {
        if ([string]::IsNullOrWhiteSpace($Video)) { throw 'No video selected.' }
        $Video = $Video.Trim().Trim('"')
        $common = @('extract-video','--agy-manual','--root',$Root,'--source-root',$SourceRoot)
        if ($Video -match '^https?://') {
            $state = Invoke-Ytr -Arguments ($common + @($Video))
            if ($state.status -eq 'ACQUISITION_PLANNED_NO_NETWORK') {
                $receipt = Join-Path $SourceRoot ("av-acq\{0}\receipt.json" -f $state.acquisition_key)
                $download = @('--acquisition-key',[string]$state.acquisition_key)
                if (-not (Test-Path -LiteralPath $receipt -PathType Leaf)) {
                    if ((Read-Host 'Download the selected YouTube video? Type YES') -cne 'YES') { return }
                    $download += '--confirm-download'
                }
                $state = Invoke-Ytr -Arguments ($common + @($Video) + $download)
            }
        } else {
            $file = Get-Item -LiteralPath $Video
            if ($file.PSIsContainer -or $file.Extension -ine '.mp4') { throw 'Select an existing MP4 file.' }
            $hash = File-Sha $file.FullName
            $name = "$hash.mp4"
            $staged = Join-Path $SourceRoot $name
            if (-not (Test-Path -LiteralPath $staged -PathType Leaf)) {
                $temp = "$staged.part-$([Guid]::NewGuid().ToString('N'))"
                try { [IO.File]::Copy($file.FullName,$temp); if ((File-Sha $temp) -ne $hash) { throw 'Source copy changed.' }; [IO.File]::Move($temp,$staged) }
                finally { if (Test-Path -LiteralPath $temp -PathType Leaf) { Remove-Item -LiteralPath $temp } }
            }
            if ((File-Sha $staged) -ne $hash) { throw 'Existing source copy changed.' }
            $state = Invoke-Ytr -Arguments ($common + @('--local-media',$name))
        }
        $JobId = [string]$state.job_id
    } else {
        if ($JobId -notmatch '^[0-9a-f]{64}$') { throw 'Invalid job ID.' }
        $state = Invoke-Ytr -Arguments @('extract-status',$JobId,'--root',$Root)
    }
    if ($state.status -eq 'MANUAL_PAUSED' -and -not $ExportOnly) {
        $state = Invoke-Ytr -Arguments @('extract-resume',$JobId,'--root',$Root,'--source-root',$SourceRoot)
    }
    if ($JobId -notmatch '^[0-9a-f]{64}$' -or -not $state.chunks) { throw 'Manual preparation incomplete. Re-run the same input to continue.' }
    Write-Host "Job: $JobId | $(@($state.chunks).Count) chunks | $($state.duration_ms) ms"
    Write-Host 'Keep this job ID to resume. ACP uses the installed AGY account; no clipboard or retry.'
    foreach ($chunk in @($state.chunks)) {
        $bytes = (Get-Item -LiteralPath $chunk.media_path).Length
        Write-Host ("Chunk {0}: {1}, {2:N2} MB ({3} bytes)" -f $chunk.index,$chunk.state,($bytes / 1000000),$bytes)
        if ($null -ne $chunk.acp_request_upper_bytes) { Write-Host ("  ACP request upper bound: {0} bytes / 20000000" -f $chunk.acp_request_upper_bytes) }
    }
    if ($PrepareOnly) { $state | ConvertTo-Json -Depth 40; return }
    $autoFailed = $false
    if (-not $ExportOnly) {
        $pending = @($state.chunks | Where-Object { $_.state -eq 'MISSING' })
        $count = [Math]::Min($MaxChunks,$pending.Count)
        if ($count -gt 0) {
            $selected = @($pending | Select-Object -First $count)
            foreach ($chunk in $selected) {
                if ($chunk.acp_attempt_exists) { throw 'Prior ACP attempt exists. Inspect existing evidence; do not resubmit.' }
                if ((Get-Item -LiteralPath $chunk.media_path).Length -gt 14800000) { throw 'Legacy clip exceeds new ACP cap. Re-enter original video to prepare capped clips.' }
                if ($null -ne $chunk.acp_request_upper_bytes -and $chunk.acp_request_upper_bytes -gt 20000000) { throw 'ACP request exceeds local wire cap.' }
            }
            Write-Host "Planned: at most $count new ACP prompts. Previous research allocation exhausted; no new test authorized by this correction. Only explicitly approved new personal use. Normal subscription, extra credits OFF."
            if ((Read-Host 'Type RUN to execute the displayed count, or press Enter for preparation only') -cne 'RUN') { return }
            try {
                $auto = Invoke-Ytr -Arguments @('extract-resume',$JobId,'--root',$Root,'--source-root',$SourceRoot,'--agy-auto','--max-chunks',[string]$count)
                $auto | ConvertTo-Json -Depth 40
                if (@($auto.acp_attempts | Where-Object { $_.response_state -ne 'COMPLETE' }).Count -gt 0) { $autoFailed = $true }
            } catch { $autoFailed=$true; Write-Warning "ACP stopped; no retry. $($_.Exception.Message)" }
        }
    }
    $exportArgs = @('extract-export',$JobId,'--root',$Root)
    $baseResult = Invoke-Ytr -Arguments $exportArgs
    Write-Host "Base export: $($baseResult.output_path)"
    $result = $baseResult
    if ($autoFailed) { Write-Warning "ACP not complete. Base output retained: $($baseResult.output_path)"; return }
    if (-not $NoOCR -and -not $PaddleRoot -and -not $LocalVisualRoot -and -not $ExportOnly) {
        $ocr = (Read-Host 'Optional local supplement: N=none (default), R=reuse existing OCR, P=run/resume PaddleOCR').Trim().ToUpperInvariant()
        if ($ocr -eq 'P') {
            $PaddleRoot = (Read-Host "Prepared Paddle root [Enter: $DefaultPaddle]").Trim().Trim('"')
            if (-not $PaddleRoot) { $PaddleRoot=$DefaultPaddle }
        } elseif ($ocr -eq 'R') {
            $LocalVisualRoot=(Read-Host 'Existing local OCR output root').Trim().Trim('"')
            $LocalVisualJob=(Read-Host 'Existing local OCR job ID').Trim()
            if (-not $LocalVisualRoot -or -not $LocalVisualJob) { throw 'Existing OCR root and job ID required. Base export retained.' }
        }
    }
    try {
        if ($PaddleRoot) {
            $PaddleRoot=[IO.Path]::GetFullPath($PaddleRoot)
            Write-Host 'Running/reusing existing local PaddleOCR checkpoint; no AGY calls.'
            $result=Invoke-Ytr -Arguments ($exportArgs + @('--source-root',$SourceRoot,'--paddle-root',$PaddleRoot))
        } elseif ($LocalVisualRoot) {
            $result=Invoke-Ytr -Arguments ($exportArgs + @('--local-visual-root',$LocalVisualRoot,'--local-visual-job',$LocalVisualJob))
        }
    } catch { Write-Warning "Optional supplement failed. Base output is preserved. $($_.Exception.Message)" }
    $result | ConvertTo-Json -Depth 40
    Write-Host "Output: $($result.output_path)"
    Write-Host 'Review report.md and quality.json. Missing/invalid/recovered material remains review-required.'
} finally { Pop-Location }
```
<!-- END YTR_PERSONAL_V5_PS1 -->

### Optional gap-only OCR (preferred after the V9 actual timing blocker)

Full-video local OCR is **not required for personal-product acceptance**.
Use the normal base Export with no OCR by default. If an existing local
Paddle scan is available for the exact same source, explicitly request
only the visual gaps in captured PARTIAL responses, not missing chunks:

```powershell
python -B -m ytresearch extract-export JOB_ID --root OUTPUT_ROOT `
  --source-root SOURCE_ROOT --local-visual-root LOCAL_OCR_ROOT `
  --local-visual-job EXISTING_SCAN_JOB_ID --paddle-root PADDLE_ROOT --gap-ocr
```

Use the current executable commit that contains gap-only support, not the
historical v5 pin. This does not start AGY, download, scan or resume full
OCR. It uses the existing verified scan, reuses valid selected checkpoint
records and predicts only absent selected frames (up to 60 targets; if
exceeded, stop rather than silently select or fall back). Keep all previous
checkpoints unchanged. New per-frame raw cache is separate under the manual
job. The new Export preserves gaps and review-only observations; the
gap-ocr-evidence.json digest identifies selected evidence, not a complete
local OCR manifest. Inspect the actual selected and reused counts and
local_ocr_new_predictions in the result. A failed optional supplement does
not invalidate the existing base Export. No new AGY prompt authorized.

### Cached-only partial OCR Export (no new inference)

After a stopped optional gap OCR run, use the saved records only:

```powershell
python -B -m ytresearch extract-export JOB_ID --root OUTPUT_ROOT `
  --source-root SOURCE_ROOT --local-visual-root LOCAL_OCR_ROOT `
  --local-visual-job EXISTING_SCAN_JOB_ID --gap-ocr --gap-ocr-cached-only
```

Use the executable commit containing cached-only support. Do not supply
`--paddle-root`. An existing exact base export is required; its manifest
and artifacts are checked, and its images reused without FFmpeg frame
extraction. Existing selected OCR records and separate gap cache are
validated and read, absent observations remain explicit in
`gap-ocr-evidence.json`, and the separate export reports observed/reused/
missing frame counts. No Worker, scan, new OCR, AGY or automatic fallback.
The current real job has 28 historical + 5 saved cache records and 19
missing targets in the returned evidence; actual PC files govern results.
No restored interval or full OCR completion is claimed. The base export
remains usable even if optional cached-only export fails.


## Archived personal operation launcher (exact bytes)

<!-- BEGIN YTR_PERSONAL_OPERATION_V1_PS1 -->
```powershell
# YTR-MINIMAL-OPERATION-V1 | v0.1.0 local operations launcher
# Windows PowerShell 5.1 / PowerShell 7. Static candidate; not executed during authoring.
# Separate from the immutable v0.1.0 Release launcher. No installation, OCR, or retries.
[CmdletBinding()]
param(
    [Parameter(Position=0)][string]$Video,
    [string]$Repo = 'C:\kmj-ai-agent\YouTube-AI-Research-Public',
    [string]$Root = (Join-Path $env:LOCALAPPDATA 'YTR-Local'),
    [string]$SourceRoot = (Join-Path $env:LOCALAPPDATA 'YTR-Source'),
    [ValidateRange(0,10000)][int]$MaxChunks = 0,
    [switch]$CheckoutPin,
    [switch]$PrepareOnly,
    [switch]$NoOpen
)
$ErrorActionPreference = 'Stop'
$Pin = 'b5697174dfbb3bfe2c8caf6616dc6eb20a11949d'
$Tree = 'f8b1dc7cc48a47ad698185daa7e6026e3b82c60d'
$HistoricalJobs = @(
    '513a9abcca1a04eadc94c679550fe5eed93c36c38859915ffd7f6951c311a201',
    '4573093b5bb1949ea98b54d87093a9a26b7f84b37d40bfc5ecbc96c37d990e4b'
)
$MediaCap = 14800000
$WireCap = 20000000
$script:SendCalls = 0
$script:Job = $null
$script:SendLimit = 0
$script:ApprovedIndices = @()

function File-Sha([string]$Path) {
    (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}
function Invoke-Ytr([string[]]$Arguments) {
    $lines = @(& $script:Python -B -m ytresearch @Arguments)
    $code = $LASTEXITCODE
    try { $r = ConvertFrom-Json -InputObject ($lines -join "`n") -ErrorAction Stop }
    catch { throw "YTR returned no valid JSON (exit $code). Inspect existing job; do not retry automatically." }
    if ($null -eq $r -or -not $r.status) { throw 'YTR response has no status.' }
    if ($code -ne 0 -or $r.status -in @('BLOCKED','LOCAL_STOPPED_OR_BLOCKED')) {
        throw "YTR stopped (exit $code): $($r.status) $($r.failure_code)"
    }
    return $r
}
function Assert-State($State) {
    if ($null -eq $State -or [string]$State.job_id -cnotmatch '^[0-9a-f]{64}$' -or
        $State.status -notin @('MANUAL_PAUSED','MANUAL_RESULTS_READY','MANUAL_INPUT_OR_REVIEW_REQUIRED')) {
        throw 'Unexpected manual job status.'
    }
    if ($script:Job -and $State.job_id -cne $script:Job) { throw 'Job identity changed.' }
    $rows = @($State.chunks)
    if ($rows.Count -lt 1 -or $rows.Count -gt 10000) { throw 'Invalid chunk count.' }
    $prev = 0
    foreach ($c in $rows) {
        if ($null -eq $c -or [int]$c.index -ne ($prev+1) -or
            $c.state -notin @('MISSING','COMPLETE','PARTIAL','INVALID') -or
            $c.acp_attempt_exists -isnot [bool]) { throw 'Unexpected chunk record.' }
        $prev = [int]$c.index
    }
}
function Get-State {
    $state = Invoke-Ytr -Arguments @('extract-status',$script:Job,'--root',$script:RootPath)
    Assert-State $state
    return $state
}
function Show-State($State) {
    Write-Host "Job: $($State.job_id) | duration: $($State.duration_ms) ms | $($State.status)"
    foreach ($c in @($State.chunks)) {
        Write-Host ("  Chunk {0}: {1} | {2}-{3} ms | prior attempt={4}" -f $c.index,$c.state,$c.start_ms,$c.end_ms,$c.acp_attempt_exists)
    }
}
function Assert-Chunk($Chunk) {
    if ($Chunk.state -ne 'MISSING' -or $Chunk.acp_attempt_exists) { throw 'Chunk no longer eligible; no replay.' }
    $media = Get-Item -LiteralPath $Chunk.media_path
    if ($media.PSIsContainer -or $media.Length -lt 1 -or $media.Length -gt $MediaCap -or
        $null -eq $Chunk.acp_request_upper_bytes -or [long]$Chunk.acp_request_upper_bytes -lt 1 -or
        [long]$Chunk.acp_request_upper_bytes -gt $WireCap) { throw 'ACP media or request limit exceeded.' }
}
function Prepare-Video([string]$InputVideo) {
    New-Item -ItemType Directory -Force -Path $script:RootPath,$script:SourcePath | Out-Null
    $common = @('extract-video','--agy-manual','--root',$script:RootPath,'--source-root',$script:SourcePath)
    if ($InputVideo -match '^https?://') {
        $state = Invoke-Ytr -Arguments ($common + @($InputVideo))
        if ($state.status -eq 'ACQUISITION_PLANNED_NO_NETWORK') {
            if ([string]$state.acquisition_key -cnotmatch '^[0-9a-f]{64}$') { throw 'Invalid acquisition key.' }
            $receipt = Join-Path $script:SourcePath ("av-acq\{0}\receipt.json" -f $state.acquisition_key)
            $download = @('--acquisition-key',[string]$state.acquisition_key)
            if (-not (Test-Path -LiteralPath $receipt -PathType Leaf)) {
                if ((Read-Host 'Download the selected video? Type YES') -cne 'YES') { return $null }
                $download += '--confirm-download'
            }
            $state = Invoke-Ytr -Arguments ($common + @($InputVideo) + $download)
        }
    } else {
        $file = Get-Item -LiteralPath $InputVideo
        if ($file.PSIsContainer -or $file.Extension -ine '.mp4') { throw 'Select an existing MP4 file.' }
        $hash = File-Sha $file.FullName
        $name = "$hash.mp4"
        $staged = Join-Path $script:SourcePath $name
        if (-not (Test-Path -LiteralPath $staged -PathType Leaf)) {
            $temp = "$staged.part-$([Guid]::NewGuid().ToString('N'))"
            try {
                [IO.File]::Copy($file.FullName,$temp)
                if ((File-Sha $temp) -cne $hash) { throw 'Source copy changed.' }
                [IO.File]::Move($temp,$staged)
            } finally {
                if (Test-Path -LiteralPath $temp -PathType Leaf) { Remove-Item -LiteralPath $temp }
            }
        }
        if ((File-Sha $staged) -cne $hash) { throw 'Existing source copy changed.' }
        $state = Invoke-Ytr -Arguments ($common + @('--local-media',$name))
    }
    Assert-State $state
    return $state
}
function Export-Available($State) {
    Assert-State $State
    # Export is local-only but can extract new evidence PNGs with FFmpeg.
    # Do not create an empty export if no valid response was captured.
    $valid = @($State.chunks | Where-Object { $_.state -in @('COMPLETE','PARTIAL') })
    if ($valid.Count -eq 0) {
        Write-Host 'NO_VALID_RESPONSE: no new export created. Existing raw evidence preserved.'
        return $false
    }
    $result = Invoke-Ytr -Arguments @('extract-export',$script:Job,'--root',$script:RootPath)
    if ($result.job_id -cne $script:Job -or $result.status -notin @('MANUAL_EXPORT_REVIEW_REQUIRED','MANUAL_EXPORT_PARTIAL_OR_REVIEW_REQUIRED')) {
        throw 'Unexpected export result.'
    }
    if ([string]::IsNullOrWhiteSpace([string]$result.output_path)) { throw 'Export path missing.' }
    $path = [IO.Path]::GetFullPath([string]$result.output_path)
    $exports = [IO.Path]::GetFullPath((Join-Path (Join-Path (Join-Path $script:RootPath 'av-manual') $script:Job) 'exports'))
    $parent = [IO.Path]::GetDirectoryName($path)
    if (-not [string]::Equals($parent,$exports,[StringComparison]::OrdinalIgnoreCase) -or
        [IO.Path]::GetFileName($path) -cnotmatch '^[0-9a-f]{20}$' -or
        -not (Test-Path -LiteralPath (Join-Path $path 'manifest.json') -PathType Leaf) -or
        -not (Test-Path -LiteralPath (Join-Path $path 'report.md') -PathType Leaf) -or
        -not (Test-Path -LiteralPath (Join-Path $path 'quality.json') -PathType Leaf)) { throw 'Export path or required files invalid.' }
    Write-Host "EXPORT_STATUS: $($result.status)"
    Write-Host "OUTPUT: $path"
    Write-Host "REPORT: $(Join-Path $path 'report.md')"
    Write-Host "QUALITY: $(Join-Path $path 'quality.json')"
    if (-not $NoOpen) {
        try { Invoke-Item -LiteralPath $path | Out-Null }
        catch { Write-Warning 'Folder could not be opened automatically; use OUTPUT path.' }
    }
    return $true
}
function Main {
    $script:RootPath = [IO.Path]::GetFullPath($Root)
    $script:SourcePath = [IO.Path]::GetFullPath($SourceRoot)
    $repoPath = [IO.Path]::GetFullPath($Repo)
    $script:Python = Join-Path $repoPath '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $script:Python -PathType Leaf)) { throw 'Existing Python environment not found. Set -Repo.' }
    if (-not (Get-Command git -CommandType Application -ErrorAction SilentlyContinue)) { throw 'Existing Git is required.' }
    $inputVideo = $Video
    if (-not $inputVideo) { $inputVideo = Read-Host 'YouTube URL or local MP4 path (Enter to cancel)' }
    if ([string]::IsNullOrWhiteSpace($inputVideo)) { Write-Host 'CANCELLED'; return 0 }
    $inputVideo = $inputVideo.Trim().Trim('"')
    # Resolve relative local inputs against caller directory, before changing location.
    if ($inputVideo -notmatch '^https?://') { $inputVideo = (Get-Item -LiteralPath $inputVideo).FullName }
    Push-Location -LiteralPath $repoPath
    try {
        $head = (& git rev-parse HEAD)
        if ($LASTEXITCODE -ne 0) { throw 'Not a Git checkout.' }
        $dirty = @(& git status --porcelain)
        if ($LASTEXITCODE -ne 0 -or $dirty.Count -ne 0) { throw 'Repository must be clean; no reset or stash is performed.' }
        if ([string]$head -cne $Pin) {
            if (-not $CheckoutPin) {
                Write-Host "Expected executable: $Pin"
                if ((Read-Host 'Detach clean local checkout at frozen pin? Type CHECKOUT') -cne 'CHECKOUT') { Write-Host 'CANCELLED'; return 0 }
            }
            & git checkout --detach $Pin | Out-Host
            if ($LASTEXITCODE -ne 0) { throw 'Local pin checkout failed; no automatic fetch.' }
        }
        $head = (& git rev-parse HEAD)
        if ($LASTEXITCODE -ne 0 -or [string]$head -cne $Pin) { throw 'Executable pin mismatch.' }
        $treeNow = (& git rev-parse 'HEAD^{tree}')
        if ($LASTEXITCODE -ne 0 -or [string]$treeNow -cne $Tree) { throw 'Executable tree mismatch.' }
        $dirty = @(& git status --porcelain)
        if ($LASTEXITCODE -ne 0 -or $dirty.Count -ne 0) { throw 'Checkout is not clean.' }
        Write-Host 'YTR v0.1.0 | YTR-MINIMAL-OPERATION-V1 | OCR OFF | AUTO RETRY OFF'
        $state = Prepare-Video $inputVideo
        if ($null -eq $state) { Write-Host 'CANCELLED'; return 0 }
        $script:Job = [string]$state.job_id
        Show-State $state
        if ($PrepareOnly) { Write-Host 'PREPARE_ONLY: no ACP, OCR or export.'; return 0 }
        # Never implicitly consume old research/trial pending chunks.
        if ($script:Job -cin $HistoricalJobs) {
            Write-Host 'HISTORICAL_JOB_HOLD: use original View for existing result; no live execution or export.'
            return 2
        }
        $rows = @($state.chunks)
        $review = @($rows | Where-Object { $_.state -in @('PARTIAL','INVALID') -or
            ($_.state -eq 'MISSING' -and $_.acp_attempt_exists) -or $null -ne $_.format_recovery })
        $pending = @($rows | Where-Object { $_.state -eq 'MISSING' -and -not $_.acp_attempt_exists })
        $runStopped = $false
        if ($state.status -eq 'MANUAL_PAUSED' -or $review.Count -gt 0) {
            Write-Host 'REVIEW_REQUIRED: paused, partial, invalid, uncertain attempt or format recovery. No new submissions.'
            $runStopped = $true
        } elseif ($pending.Count -gt 0) {
            # An existing successful prefix can be continued only with a new explicit confirmation.
            $firstPending = [int]$pending[0].index
            if (@($rows | Where-Object { [int]$_.index -gt $firstPending -and $_.state -ne 'MISSING' }).Count -gt 0) {
                throw 'Non-contiguous completed prefix; review required, no submission.'
            }
            $count = $pending.Count
            if ($MaxChunks -gt 0) { $count = [Math]::Min($count,$MaxChunks) }
            $chosen = @($pending | Select-Object -First $count)
            foreach ($c in $chosen) { Assert-Chunk $c }
            $script:ApprovedIndices = @($chosen | ForEach-Object { [int]$_.index })
            $script:SendLimit = $chosen.Count
            if (-not (Get-Command agy -CommandType Application -ErrorAction SilentlyContinue)) { throw 'Existing native AGY is required on PATH.' }
            Write-Host "Pending chunks: $($pending.Count) | selected: $($script:ApprovedIndices -join ', ')"
            Write-Host "Maximum new program prompt attempts: $($script:SendLimit)"
            Write-Host 'Native ACP: Carbon / High requested; existing AGY subscription, extra paid credits OFF.'
            Write-Host 'The selected video clips and prompts will be transmitted to AGY. Provider internal usage is UNKNOWN.'
            Write-Host 'Confirm video access/transmission rights, subscription setting and selected submission limit.'
            if ((Read-Host 'Authorize this personal run? Type RUN') -cne 'RUN') { Write-Host 'CANCELLED: prepared only; no ACP or export.'; return 0 }
            foreach ($index in $script:ApprovedIndices) {
                try {
                    # Re-read on every selected chunk. Never skip a changed or blocked state.
                    $state = Get-State
                    if ($state.status -eq 'MANUAL_PAUSED' -or @($state.chunks | Where-Object {
                        $_.state -in @('PARTIAL','INVALID') -or ($_.state -eq 'MISSING' -and $_.acp_attempt_exists) -or $null -ne $_.format_recovery
                    }).Count -gt 0) { throw 'Job requires review; no further submission.' }
                    $match = @($state.chunks | Where-Object { [int]$_.index -eq $index })
                    if ($match.Count -ne 1 -or $script:SendCalls -ge $script:SendLimit) { throw 'Approved chunk or limit mismatch.' }
                    Assert-Chunk $match[0]
                    Write-Host "RUN_CHUNK: $index ($($script:SendCalls + 1)/$($script:SendLimit))"
                    $script:SendCalls++  # counts CLI attempts, not provider usage or proven prompts
                    $state = Invoke-Ytr -Arguments @('extract-resume',$script:Job,'--root',$script:RootPath,'--source-root',$script:SourcePath,'--agy-auto','--chunk-index',[string]$index,'--max-chunks','1')
                    Assert-State $state
                    $done = @($state.chunks | Where-Object { [int]$_.index -eq $index })
                    if ($done.Count -ne 1 -or $done[0].state -ne 'COMPLETE' -or $null -ne $done[0].format_recovery) {
                        Write-Host 'STOP_AFTER_REVIEW: no subsequent submissions.'
                        $runStopped = $true
                        break
                    }
                    Write-Host "CHUNK_COMPLETE: $index (response contract; not accuracy certification)"
                } catch {
                    Write-Warning "Submission sequence stopped: $($_.Exception.Message)"
                    $runStopped = $true
                    break
                }
            }
        }
        # Status is read-only; if unavailable, stop without an export or retry.
        $state = Get-State
        Show-State $state
        $exported = Export-Available $state
        $incomplete = @($state.chunks | Where-Object { $_.state -ne 'COMPLETE' -or $null -ne $_.format_recovery }).Count -gt 0
        Write-Host "NEW_CLI_ATTEMPTS_THIS_RUN: $script:SendCalls / $script:SendLimit"
        Write-Host 'PROVIDER_USAGE: UNKNOWN | OCR: NOT INVOKED'
        if ($runStopped -or $incomplete -or -not $exported) {
            Write-Host 'PERSONAL_OPERATION_REVIEW_REQUIRED: no automatic retry.'
            return 2
        }
        Write-Host 'PERSONAL_OPERATION_EXPORTED: all chunks report COMPLETE; accuracy not certified.'
        return 0
    } finally { Pop-Location }
}
try {
    $exitCode = Main
    exit $exitCode
} catch {
    Write-Host "OPERATION_STOPPED: $($_.Exception.Message)"
    if ($script:Job) { Write-Host "Job: $script:Job" }
    Write-Host "NEW_CLI_ATTEMPTS_THIS_RUN: $script:SendCalls / $script:SendLimit"
    Write-Host 'No automatic retry. Inspect existing results before any new execution.'
    exit 1
}
```
<!-- END YTR_PERSONAL_OPERATION_V1_PS1 -->


## Archived PHASE 01 personal operation launcher (exact bytes)

<!-- BEGIN YTR_FULL_EXTRACTION_V1_PHASE01_PS1 -->
```powershell
# YTR-FULL-EXTRACTION-V1 PHASE 01 | v0.1.0 local operations launcher
# Windows PowerShell 5.1 / PowerShell 7. Static candidate; not executed during authoring.
# Separate from the immutable v0.1.0 Release launcher. No installation, OCR, or retries.
[CmdletBinding()]
param(
    [Parameter(Position=0)][string]$Video,
    [string]$Repo = 'C:\kmj-ai-agent\YouTube-AI-Research-Public',
    [string]$Root = (Join-Path $env:LOCALAPPDATA 'YTR-Local'),
    [string]$SourceRoot = (Join-Path $env:LOCALAPPDATA 'YTR-Source'),
    [ValidateRange(0,10000)][int]$MaxChunks = 0,
    [switch]$CheckoutPin,
    [switch]$PrepareOnly,
    [switch]$NoOpen
)
$ErrorActionPreference = 'Stop'
$Pin = 'b5697174dfbb3bfe2c8caf6616dc6eb20a11949d'
$Tree = 'f8b1dc7cc48a47ad698185daa7e6026e3b82c60d'
$HistoricalJobs = @(
    '513a9abcca1a04eadc94c679550fe5eed93c36c38859915ffd7f6951c311a201',
    '4573093b5bb1949ea98b54d87093a9a26b7f84b37d40bfc5ecbc96c37d990e4b'
)
$MediaCap = 14800000
$WireCap = 20000000
$script:SendCalls = 0
$script:Job = $null
$script:SendLimit = 0
$script:ApprovedIndices = @()

function File-Sha([string]$Path) {
    (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}
function Invoke-Ytr([string[]]$Arguments) {
    $lines = @(& $script:Python -B -m ytresearch @Arguments)
    $code = $LASTEXITCODE
    try { $r = ConvertFrom-Json -InputObject ($lines -join "`n") -ErrorAction Stop }
    catch { throw "YTR returned no valid JSON (exit $code). Inspect existing job; do not retry automatically." }
    if ($null -eq $r -or -not $r.status) { throw 'YTR response has no status.' }
    if ($code -ne 0 -or $r.status -in @('BLOCKED','LOCAL_STOPPED_OR_BLOCKED')) {
        throw "YTR stopped (exit $code): $($r.status) $($r.failure_code)"
    }
    return $r
}
function Assert-State($State) {
    if ($null -eq $State -or [string]$State.job_id -cnotmatch '^[0-9a-f]{64}$' -or
        $State.status -notin @('MANUAL_PAUSED','MANUAL_RESULTS_READY','MANUAL_INPUT_OR_REVIEW_REQUIRED')) {
        throw 'Unexpected manual job status.'
    }
    if ($script:Job -and $State.job_id -cne $script:Job) { throw 'Job identity changed.' }
    $rows = @($State.chunks)
    if ($rows.Count -lt 1 -or $rows.Count -gt 10000) { throw 'Invalid chunk count.' }
    $prev = 0
    foreach ($c in $rows) {
        if ($null -eq $c -or [int]$c.index -ne ($prev+1) -or
            $c.state -notin @('MISSING','COMPLETE','PARTIAL','INVALID') -or
            $c.acp_attempt_exists -isnot [bool]) { throw 'Unexpected chunk record.' }
        $prev = [int]$c.index
    }
}
function Get-State {
    $state = Invoke-Ytr -Arguments @('extract-status',$script:Job,'--root',$script:RootPath)
    Assert-State $state
    return $state
}
function Show-State($State) {
    Write-Host "Job: $($State.job_id) | duration: $($State.duration_ms) ms | $($State.status)"
    foreach ($c in @($State.chunks)) {
        Write-Host ("  Chunk {0}: {1} | {2}-{3} ms | prior attempt={4}" -f $c.index,$c.state,$c.start_ms,$c.end_ms,$c.acp_attempt_exists)
    }
}
function Assert-Chunk($Chunk) {
    if ($Chunk.state -ne 'MISSING' -or $Chunk.acp_attempt_exists) { throw 'Chunk no longer eligible; no replay.' }
    $media = Get-Item -LiteralPath $Chunk.media_path
    if ($media.PSIsContainer -or $media.Length -lt 1 -or $media.Length -gt $MediaCap -or
        $null -eq $Chunk.acp_request_upper_bytes -or [long]$Chunk.acp_request_upper_bytes -lt 1 -or
        [long]$Chunk.acp_request_upper_bytes -gt $WireCap) { throw 'ACP media or request limit exceeded.' }
}
# Only persisted, normally captured ACP responses may relax PARTIAL's stop rule.
function Test-CapturedResponse($Chunk) {
    try {
        if ($Chunk.state -notin @('COMPLETE','PARTIAL') -or
            $Chunk.acp_attempt_exists -ne $true -or $null -ne $Chunk.format_recovery -or
            [string]$Chunk.response_sha256 -cnotmatch '^[0-9a-f]{64}$') { return $false }
        $jobPath = Join-Path (Join-Path $script:RootPath 'av-manual') $script:Job
        $name = '{0:D4}' -f [int]$Chunk.index
        $attempt = Join-Path (Join-Path $jobPath 'acp') $name
        $response = Join-Path (Join-Path $jobPath 'incoming') "$name.json"
        $capture = Get-Content -LiteralPath (Join-Path $attempt 'capture.json') -Raw -Encoding UTF8 | ConvertFrom-Json -ErrorAction Stop
        if ($capture.chunk -ne $Chunk.index -or $capture.status -cne 'CAPTURED' -or
            $capture.response_state -cne $Chunk.state -or $null -ne $capture.format_recovery -or
            $capture.owned_child_stopped -isnot [bool] -or -not $capture.owned_child_stopped -or
            $capture.prompt_send_attempted -isnot [bool] -or -not $capture.prompt_send_attempted -or
            $capture.prompt_frame_written -isnot [bool] -or -not $capture.prompt_frame_written -or
            $capture.turn.terminal_reason -cne 'end_turn' -or
            $capture.response_sha256 -cne $Chunk.response_sha256 -or
            [string]$capture.wire_sha256 -cnotmatch '^[0-9a-f]{64}$') { return $false }
        if ((File-Sha $response) -cne $Chunk.response_sha256 -or
            (File-Sha (Join-Path $attempt 'turn.jsonl')) -cne $capture.wire_sha256) { return $false }
        return $true
    } catch { return $false }
}
function Get-ReviewRows($State) {
    foreach ($c in @($State.chunks)) {
        if ($c.state -eq 'INVALID' -or ($c.state -eq 'MISSING' -and $c.acp_attempt_exists) -or
            $null -ne $c.format_recovery -or
            (($c.state -eq 'PARTIAL' -or ($c.state -eq 'COMPLETE' -and $c.acp_attempt_exists)) -and
                -not (Test-CapturedResponse $c))) {
            $c
        }
    }
}
function Prepare-Video([string]$InputVideo) {
    New-Item -ItemType Directory -Force -Path $script:RootPath,$script:SourcePath | Out-Null
    $common = @('extract-video','--agy-manual','--root',$script:RootPath,'--source-root',$script:SourcePath)
    if ($InputVideo -match '^https?://') {
        $state = Invoke-Ytr -Arguments ($common + @($InputVideo))
        if ($state.status -eq 'ACQUISITION_PLANNED_NO_NETWORK') {
            if ([string]$state.acquisition_key -cnotmatch '^[0-9a-f]{64}$') { throw 'Invalid acquisition key.' }
            $receipt = Join-Path $script:SourcePath ("av-acq\{0}\receipt.json" -f $state.acquisition_key)
            $download = @('--acquisition-key',[string]$state.acquisition_key)
            if (-not (Test-Path -LiteralPath $receipt -PathType Leaf)) {
                if ((Read-Host 'Download the selected video? Type YES') -cne 'YES') { return $null }
                $download += '--confirm-download'
            }
            $state = Invoke-Ytr -Arguments ($common + @($InputVideo) + $download)
        }
    } else {
        $file = Get-Item -LiteralPath $InputVideo
        if ($file.PSIsContainer -or $file.Extension -ine '.mp4') { throw 'Select an existing MP4 file.' }
        $hash = File-Sha $file.FullName
        $name = "$hash.mp4"
        $staged = Join-Path $script:SourcePath $name
        if (-not (Test-Path -LiteralPath $staged -PathType Leaf)) {
            $temp = "$staged.part-$([Guid]::NewGuid().ToString('N'))"
            try {
                [IO.File]::Copy($file.FullName,$temp)
                if ((File-Sha $temp) -cne $hash) { throw 'Source copy changed.' }
                [IO.File]::Move($temp,$staged)
            } finally {
                if (Test-Path -LiteralPath $temp -PathType Leaf) { Remove-Item -LiteralPath $temp }
            }
        }
        if ((File-Sha $staged) -cne $hash) { throw 'Existing source copy changed.' }
        $state = Invoke-Ytr -Arguments ($common + @('--local-media',$name))
    }
    Assert-State $state
    return $state
}
function Export-Available($State) {
    Assert-State $State
    # Export is local-only but can extract new evidence PNGs with FFmpeg.
    # Do not create an empty export if no valid response was captured.
    $valid = @($State.chunks | Where-Object { $_.state -in @('COMPLETE','PARTIAL') })
    if ($valid.Count -eq 0) {
        Write-Host 'NO_VALID_RESPONSE: no new export created. Existing raw evidence preserved.'
        return $false
    }
    $result = Invoke-Ytr -Arguments @('extract-export',$script:Job,'--root',$script:RootPath)
    if ($result.job_id -cne $script:Job -or $result.status -notin @('MANUAL_EXPORT_REVIEW_REQUIRED','MANUAL_EXPORT_PARTIAL_OR_REVIEW_REQUIRED')) {
        throw 'Unexpected export result.'
    }
    if ([string]::IsNullOrWhiteSpace([string]$result.output_path)) { throw 'Export path missing.' }
    $path = [IO.Path]::GetFullPath([string]$result.output_path)
    $exports = [IO.Path]::GetFullPath((Join-Path (Join-Path (Join-Path $script:RootPath 'av-manual') $script:Job) 'exports'))
    $parent = [IO.Path]::GetDirectoryName($path)
    if (-not [string]::Equals($parent,$exports,[StringComparison]::OrdinalIgnoreCase) -or
        [IO.Path]::GetFileName($path) -cnotmatch '^[0-9a-f]{20}$' -or
        -not (Test-Path -LiteralPath (Join-Path $path 'manifest.json') -PathType Leaf) -or
        -not (Test-Path -LiteralPath (Join-Path $path 'report.md') -PathType Leaf) -or
        -not (Test-Path -LiteralPath (Join-Path $path 'quality.json') -PathType Leaf)) { throw 'Export path or required files invalid.' }
    Write-Host "EXPORT_STATUS: $($result.status)"
    Write-Host "OUTPUT: $path"
    Write-Host "REPORT: $(Join-Path $path 'report.md')"
    Write-Host "QUALITY: $(Join-Path $path 'quality.json')"
    if (-not $NoOpen) {
        try { Invoke-Item -LiteralPath $path | Out-Null }
        catch { Write-Warning 'Folder could not be opened automatically; use OUTPUT path.' }
    }
    return $true
}
function Main {
    $script:RootPath = [IO.Path]::GetFullPath($Root)
    $script:SourcePath = [IO.Path]::GetFullPath($SourceRoot)
    $repoPath = [IO.Path]::GetFullPath($Repo)
    $script:Python = Join-Path $repoPath '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $script:Python -PathType Leaf)) { throw 'Existing Python environment not found. Set -Repo.' }
    if (-not (Get-Command git -CommandType Application -ErrorAction SilentlyContinue)) { throw 'Existing Git is required.' }
    $inputVideo = $Video
    if (-not $inputVideo) { $inputVideo = Read-Host 'YouTube URL or local MP4 path (Enter to cancel)' }
    if ([string]::IsNullOrWhiteSpace($inputVideo)) { Write-Host 'CANCELLED'; return 0 }
    $inputVideo = $inputVideo.Trim().Trim('"')
    # Resolve relative local inputs against caller directory, before changing location.
    if ($inputVideo -notmatch '^https?://') { $inputVideo = (Get-Item -LiteralPath $inputVideo).FullName }
    Push-Location -LiteralPath $repoPath
    try {
        $head = (& git rev-parse HEAD)
        if ($LASTEXITCODE -ne 0) { throw 'Not a Git checkout.' }
        $dirty = @(& git status --porcelain)
        if ($LASTEXITCODE -ne 0 -or $dirty.Count -ne 0) { throw 'Repository must be clean; no reset or stash is performed.' }
        if ([string]$head -cne $Pin) {
            if (-not $CheckoutPin) {
                Write-Host "Expected executable: $Pin"
                if ((Read-Host 'Detach clean local checkout at frozen pin? Type CHECKOUT') -cne 'CHECKOUT') { Write-Host 'CANCELLED'; return 0 }
            }
            & git checkout --detach $Pin | Out-Host
            if ($LASTEXITCODE -ne 0) { throw 'Local pin checkout failed; no automatic fetch.' }
        }
        $head = (& git rev-parse HEAD)
        if ($LASTEXITCODE -ne 0 -or [string]$head -cne $Pin) { throw 'Executable pin mismatch.' }
        $treeNow = (& git rev-parse 'HEAD^{tree}')
        if ($LASTEXITCODE -ne 0 -or [string]$treeNow -cne $Tree) { throw 'Executable tree mismatch.' }
        $dirty = @(& git status --porcelain)
        if ($LASTEXITCODE -ne 0 -or $dirty.Count -ne 0) { throw 'Checkout is not clean.' }
        Write-Host 'YTR v0.1.0 | YTR-FULL-EXTRACTION-V1 PHASE 01 | OCR OFF | AUTO RETRY OFF'
        $state = Prepare-Video $inputVideo
        if ($null -eq $state) { Write-Host 'CANCELLED'; return 0 }
        $script:Job = [string]$state.job_id
        Show-State $state
        if ($PrepareOnly) { Write-Host 'PREPARE_ONLY: no ACP, OCR or export.'; return 0 }
        # Never implicitly consume old research/trial pending chunks.
        if ($script:Job -cin $HistoricalJobs) {
            Write-Host 'HISTORICAL_JOB_HOLD: use original View for existing result; no live execution or export.'
            return 2
        }
        $rows = @($state.chunks)
        $review = @(Get-ReviewRows $state)
        $pending = @($rows | Where-Object { $_.state -eq 'MISSING' -and -not $_.acp_attempt_exists })
        $runStopped = $false
        if ($state.status -eq 'MANUAL_PAUSED' -or $review.Count -gt 0) {
            Write-Host 'REVIEW_REQUIRED: paused, unverified capture, invalid, uncertain attempt or format recovery. No new submissions.'
            $runStopped = $true
        } elseif ($pending.Count -gt 0) {
            # A verified partial or successful prefix requires a new explicit confirmation.
            $firstPending = [int]$pending[0].index
            if (@($rows | Where-Object { [int]$_.index -gt $firstPending -and $_.state -ne 'MISSING' }).Count -gt 0) {
                throw 'Non-contiguous completed prefix; review required, no submission.'
            }
            $count = $pending.Count
            if ($MaxChunks -gt 0) { $count = [Math]::Min($count,$MaxChunks) }
            $chosen = @($pending | Select-Object -First $count)
            foreach ($c in $chosen) { Assert-Chunk $c }
            $script:ApprovedIndices = @($chosen | ForEach-Object { [int]$_.index })
            $script:SendLimit = $chosen.Count
            if (-not (Get-Command agy -CommandType Application -ErrorAction SilentlyContinue)) { throw 'Existing native AGY is required on PATH.' }
            Write-Host "Pending chunks: $($pending.Count) | selected: $($script:ApprovedIndices -join ', ')"
            Write-Host "Maximum new program prompt attempts: $($script:SendLimit)"
            Write-Host 'Normally captured PARTIAL responses are preserved; only approved unattempted chunks may follow.'
            Write-Host 'Native ACP: Carbon / High requested; existing AGY subscription, extra paid credits OFF.'
            Write-Host 'The selected video clips and prompts will be transmitted to AGY. Provider internal usage is UNKNOWN.'
            Write-Host 'Confirm video access/transmission rights, subscription setting and selected submission limit.'
            if ((Read-Host 'Authorize this personal run? Type RUN') -cne 'RUN') { Write-Host 'CANCELLED: prepared only; no ACP or export.'; return 0 }
            foreach ($index in $script:ApprovedIndices) {
                try {
                    # Re-read on every selected chunk. Never skip a changed or blocked state.
                    $state = Get-State
                    if ($state.status -eq 'MANUAL_PAUSED' -or @(Get-ReviewRows $state).Count -gt 0) { throw 'Job requires review; no further submission.' }
                    $match = @($state.chunks | Where-Object { [int]$_.index -eq $index })
                    if ($match.Count -ne 1 -or $script:SendCalls -ge $script:SendLimit) { throw 'Approved chunk or limit mismatch.' }
                    Assert-Chunk $match[0]
                    Write-Host "RUN_CHUNK: $index ($($script:SendCalls + 1)/$($script:SendLimit))"
                    $script:SendCalls++  # counts CLI attempts, not provider usage or proven prompts
                    $state = Invoke-Ytr -Arguments @('extract-resume',$script:Job,'--root',$script:RootPath,'--source-root',$script:SourcePath,'--agy-auto','--chunk-index',[string]$index,'--max-chunks','1')
                    Assert-State $state
                    $done = @($state.chunks | Where-Object { [int]$_.index -eq $index })
                    if ($done.Count -ne 1 -or -not (Test-CapturedResponse $done[0])) {
                        Write-Host 'STOP_AFTER_REVIEW: no subsequent submissions.'
                        $runStopped = $true
                        break
                    }
                    if ($done[0].state -eq 'PARTIAL') {
                        Write-Host "CHUNK_PARTIAL_CAPTURED: $index (continue within approved limit; review required)"
                    } else {
                        Write-Host "CHUNK_COMPLETE: $index (response contract; not accuracy certification)"
                    }
                } catch {
                    Write-Warning "Submission sequence stopped: $($_.Exception.Message)"
                    $runStopped = $true
                    break
                }
            }
        }
        # Status is read-only; if unavailable, stop without an export or retry.
        $state = Get-State
        Show-State $state
        $exported = Export-Available $state
        $incomplete = @($state.chunks | Where-Object { $_.state -ne 'COMPLETE' -or $null -ne $_.format_recovery }).Count -gt 0
        Write-Host "NEW_CLI_ATTEMPTS_THIS_RUN: $script:SendCalls / $script:SendLimit"
        Write-Host 'PROVIDER_USAGE: UNKNOWN | OCR: NOT INVOKED'
        if ($exported -and @($state.chunks | Where-Object { $_.state -notin @('COMPLETE','PARTIAL') }).Count -eq 0) {
            Write-Host 'FULL_VIDEO_PROCESSED: all chunks have valid responses; content accuracy not certified.'
        }
        if ($runStopped -or $incomplete -or -not $exported) {
            Write-Host 'PERSONAL_OPERATION_REVIEW_REQUIRED: no automatic retry.'
            return 2
        }
        Write-Host 'PERSONAL_OPERATION_EXPORTED: all chunks report COMPLETE; accuracy not certified.'
        return 0
    } finally { Pop-Location }
}
try {
    $exitCode = Main
    exit $exitCode
} catch {
    Write-Host "OPERATION_STOPPED: $($_.Exception.Message)"
    if ($script:Job) { Write-Host "Job: $script:Job" }
    Write-Host "NEW_CLI_ATTEMPTS_THIS_RUN: $script:SendCalls / $script:SendLimit"
    Write-Host 'No automatic retry. Inspect existing results before any new execution.'
    exit 1
}
```
<!-- END YTR_FULL_EXTRACTION_V1_PHASE01_PS1 -->

<!-- BEGIN YTR_LEAN_FINAL_V1_PS1 -->
```powershell
# YTR-LEAN-FINAL-PATH-V1 | final personal operation launcher
# Windows PowerShell 5.1 / PowerShell 7. Static pin-only revision; not runtime-tested.
# Separate from the immutable v0.1.0 Release launcher. No installation, OCR, or retries.
[CmdletBinding()]
param(
    [Parameter(Position=0)][string]$Video,
    [string]$Repo = 'C:\kmj-ai-agent\YouTube-AI-Research-Public',
    [string]$Root = (Join-Path $env:LOCALAPPDATA 'YTR-Local'),
    [string]$SourceRoot = (Join-Path $env:LOCALAPPDATA 'YTR-Source'),
    [ValidateRange(0,10000)][int]$MaxChunks = 0,
    [switch]$CheckoutPin,
    [switch]$PrepareOnly,
    [switch]$NoOpen
)
$ErrorActionPreference = 'Stop'
$Pin = 'dc932bdad65244485604317d5becd1e59804fe33'
$Tree = '3929490571dbadf58c557adbbe61606071b81e43'
$HistoricalJobs = @(
    '513a9abcca1a04eadc94c679550fe5eed93c36c38859915ffd7f6951c311a201',
    '4573093b5bb1949ea98b54d87093a9a26b7f84b37d40bfc5ecbc96c37d990e4b'
)
$MediaCap = 14800000
$WireCap = 20000000
$script:SendCalls = 0
$script:Job = $null
$script:SendLimit = 0
$script:ApprovedIndices = @()

function File-Sha([string]$Path) {
    (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}
function Invoke-Ytr([string[]]$Arguments) {
    $lines = @(& $script:Python -B -m ytresearch @Arguments)
    $code = $LASTEXITCODE
    try { $r = ConvertFrom-Json -InputObject ($lines -join "`n") -ErrorAction Stop }
    catch { throw "YTR returned no valid JSON (exit $code). Inspect existing job; do not retry automatically." }
    if ($null -eq $r -or -not $r.status) { throw 'YTR response has no status.' }
    if ($code -ne 0 -or $r.status -in @('BLOCKED','LOCAL_STOPPED_OR_BLOCKED')) {
        throw "YTR stopped (exit $code): $($r.status) $($r.failure_code)"
    }
    return $r
}
function Assert-State($State) {
    if ($null -eq $State -or [string]$State.job_id -cnotmatch '^[0-9a-f]{64}$' -or
        $State.status -notin @('MANUAL_PAUSED','MANUAL_RESULTS_READY','MANUAL_INPUT_OR_REVIEW_REQUIRED')) {
        throw 'Unexpected manual job status.'
    }
    if ($script:Job -and $State.job_id -cne $script:Job) { throw 'Job identity changed.' }
    $rows = @($State.chunks)
    if ($rows.Count -lt 1 -or $rows.Count -gt 10000) { throw 'Invalid chunk count.' }
    $prev = 0
    foreach ($c in $rows) {
        if ($null -eq $c -or [int]$c.index -ne ($prev+1) -or
            $c.state -notin @('MISSING','COMPLETE','PARTIAL','INVALID') -or
            $c.acp_attempt_exists -isnot [bool]) { throw 'Unexpected chunk record.' }
        $prev = [int]$c.index
    }
}
function Get-State {
    $state = Invoke-Ytr -Arguments @('extract-status',$script:Job,'--root',$script:RootPath)
    Assert-State $state
    return $state
}
function Show-State($State) {
    Write-Host "Job: $($State.job_id) | duration: $($State.duration_ms) ms | $($State.status)"
    foreach ($c in @($State.chunks)) {
        Write-Host ("  Chunk {0}: {1} | {2}-{3} ms | prior attempt={4}" -f $c.index,$c.state,$c.start_ms,$c.end_ms,$c.acp_attempt_exists)
    }
}
function Assert-Chunk($Chunk) {
    if ($Chunk.state -ne 'MISSING' -or $Chunk.acp_attempt_exists) { throw 'Chunk no longer eligible; no replay.' }
    $media = Get-Item -LiteralPath $Chunk.media_path
    if ($media.PSIsContainer -or $media.Length -lt 1 -or $media.Length -gt $MediaCap -or
        $null -eq $Chunk.acp_request_upper_bytes -or [long]$Chunk.acp_request_upper_bytes -lt 1 -or
        [long]$Chunk.acp_request_upper_bytes -gt $WireCap) { throw 'ACP media or request limit exceeded.' }
}
# Only persisted, normally captured ACP responses may relax PARTIAL's stop rule.
function Test-CapturedResponse($Chunk) {
    try {
        if ($Chunk.state -notin @('COMPLETE','PARTIAL') -or
            $Chunk.acp_attempt_exists -ne $true -or $null -ne $Chunk.format_recovery -or
            [string]$Chunk.response_sha256 -cnotmatch '^[0-9a-f]{64}$') { return $false }
        $jobPath = Join-Path (Join-Path $script:RootPath 'av-manual') $script:Job
        $name = '{0:D4}' -f [int]$Chunk.index
        $attempt = Join-Path (Join-Path $jobPath 'acp') $name
        $response = Join-Path (Join-Path $jobPath 'incoming') "$name.json"
        $capture = Get-Content -LiteralPath (Join-Path $attempt 'capture.json') -Raw -Encoding UTF8 | ConvertFrom-Json -ErrorAction Stop
        if ($capture.chunk -ne $Chunk.index -or $capture.status -cne 'CAPTURED' -or
            $capture.response_state -cne $Chunk.state -or $null -ne $capture.format_recovery -or
            $capture.owned_child_stopped -isnot [bool] -or -not $capture.owned_child_stopped -or
            $capture.prompt_send_attempted -isnot [bool] -or -not $capture.prompt_send_attempted -or
            $capture.prompt_frame_written -isnot [bool] -or -not $capture.prompt_frame_written -or
            $capture.turn.terminal_reason -cne 'end_turn' -or
            $capture.response_sha256 -cne $Chunk.response_sha256 -or
            [string]$capture.wire_sha256 -cnotmatch '^[0-9a-f]{64}$') { return $false }
        if ((File-Sha $response) -cne $Chunk.response_sha256 -or
            (File-Sha (Join-Path $attempt 'turn.jsonl')) -cne $capture.wire_sha256) { return $false }
        return $true
    } catch { return $false }
}
function Get-ReviewRows($State) {
    foreach ($c in @($State.chunks)) {
        if ($c.state -eq 'INVALID' -or ($c.state -eq 'MISSING' -and $c.acp_attempt_exists) -or
            $null -ne $c.format_recovery -or
            (($c.state -eq 'PARTIAL' -or ($c.state -eq 'COMPLETE' -and $c.acp_attempt_exists)) -and
                -not (Test-CapturedResponse $c))) {
            $c
        }
    }
}
function Prepare-Video([string]$InputVideo) {
    New-Item -ItemType Directory -Force -Path $script:RootPath,$script:SourcePath | Out-Null
    $common = @('extract-video','--agy-manual','--root',$script:RootPath,'--source-root',$script:SourcePath)
    if ($InputVideo -match '^https?://') {
        $state = Invoke-Ytr -Arguments ($common + @($InputVideo))
        if ($state.status -eq 'ACQUISITION_PLANNED_NO_NETWORK') {
            if ([string]$state.acquisition_key -cnotmatch '^[0-9a-f]{64}$') { throw 'Invalid acquisition key.' }
            $receipt = Join-Path $script:SourcePath ("av-acq\{0}\receipt.json" -f $state.acquisition_key)
            $download = @('--acquisition-key',[string]$state.acquisition_key)
            if (-not (Test-Path -LiteralPath $receipt -PathType Leaf)) {
                if ((Read-Host 'Download the selected video? Type YES') -cne 'YES') { return $null }
                $download += '--confirm-download'
            }
            $state = Invoke-Ytr -Arguments ($common + @($InputVideo) + $download)
        }
    } else {
        $file = Get-Item -LiteralPath $InputVideo
        if ($file.PSIsContainer -or $file.Extension -ine '.mp4') { throw 'Select an existing MP4 file.' }
        $hash = File-Sha $file.FullName
        $name = "$hash.mp4"
        $staged = Join-Path $script:SourcePath $name
        if (-not (Test-Path -LiteralPath $staged -PathType Leaf)) {
            $temp = "$staged.part-$([Guid]::NewGuid().ToString('N'))"
            try {
                [IO.File]::Copy($file.FullName,$temp)
                if ((File-Sha $temp) -cne $hash) { throw 'Source copy changed.' }
                [IO.File]::Move($temp,$staged)
            } finally {
                if (Test-Path -LiteralPath $temp -PathType Leaf) { Remove-Item -LiteralPath $temp }
            }
        }
        if ((File-Sha $staged) -cne $hash) { throw 'Existing source copy changed.' }
        $state = Invoke-Ytr -Arguments ($common + @('--local-media',$name))
    }
    Assert-State $state
    return $state
}
function Export-Available($State) {
    Assert-State $State
    # Export is local-only but can extract new evidence PNGs with FFmpeg.
    # Do not create an empty export if no valid response was captured.
    $valid = @($State.chunks | Where-Object { $_.state -in @('COMPLETE','PARTIAL') })
    if ($valid.Count -eq 0) {
        Write-Host 'NO_VALID_RESPONSE: no new export created. Existing raw evidence preserved.'
        return $false
    }
    $result = Invoke-Ytr -Arguments @('extract-export',$script:Job,'--root',$script:RootPath)
    if ($result.job_id -cne $script:Job -or $result.status -notin @('MANUAL_EXPORT_REVIEW_REQUIRED','MANUAL_EXPORT_PARTIAL_OR_REVIEW_REQUIRED')) {
        throw 'Unexpected export result.'
    }
    if ([string]::IsNullOrWhiteSpace([string]$result.output_path)) { throw 'Export path missing.' }
    $path = [IO.Path]::GetFullPath([string]$result.output_path)
    $exports = [IO.Path]::GetFullPath((Join-Path (Join-Path (Join-Path $script:RootPath 'av-manual') $script:Job) 'exports'))
    $parent = [IO.Path]::GetDirectoryName($path)
    if (-not [string]::Equals($parent,$exports,[StringComparison]::OrdinalIgnoreCase) -or
        [IO.Path]::GetFileName($path) -cnotmatch '^[0-9a-f]{20}$' -or
        -not (Test-Path -LiteralPath (Join-Path $path 'manifest.json') -PathType Leaf) -or
        -not (Test-Path -LiteralPath (Join-Path $path 'report.md') -PathType Leaf) -or
        -not (Test-Path -LiteralPath (Join-Path $path 'quality.json') -PathType Leaf)) { throw 'Export path or required files invalid.' }
    Write-Host "EXPORT_STATUS: $($result.status)"
    Write-Host "OUTPUT: $path"
    Write-Host "REPORT: $(Join-Path $path 'report.md')"
    Write-Host "QUALITY: $(Join-Path $path 'quality.json')"
    if (-not $NoOpen) {
        try { Invoke-Item -LiteralPath $path | Out-Null }
        catch { Write-Warning 'Folder could not be opened automatically; use OUTPUT path.' }
    }
    return $true
}
function Main {
    $script:RootPath = [IO.Path]::GetFullPath($Root)
    $script:SourcePath = [IO.Path]::GetFullPath($SourceRoot)
    $repoPath = [IO.Path]::GetFullPath($Repo)
    $script:Python = Join-Path $repoPath '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $script:Python -PathType Leaf)) { throw 'Existing Python environment not found. Set -Repo.' }
    if (-not (Get-Command git -CommandType Application -ErrorAction SilentlyContinue)) { throw 'Existing Git is required.' }
    $inputVideo = $Video
    if (-not $inputVideo) { $inputVideo = Read-Host 'YouTube URL or local MP4 path (Enter to cancel)' }
    if ([string]::IsNullOrWhiteSpace($inputVideo)) { Write-Host 'CANCELLED'; return 0 }
    $inputVideo = $inputVideo.Trim().Trim('"')
    # Resolve relative local inputs against caller directory, before changing location.
    if ($inputVideo -notmatch '^https?://') { $inputVideo = (Get-Item -LiteralPath $inputVideo).FullName }
    Push-Location -LiteralPath $repoPath
    try {
        $head = (& git rev-parse HEAD)
        if ($LASTEXITCODE -ne 0) { throw 'Not a Git checkout.' }
        $dirty = @(& git status --porcelain)
        if ($LASTEXITCODE -ne 0 -or $dirty.Count -ne 0) { throw 'Repository must be clean; no reset or stash is performed.' }
        if ([string]$head -cne $Pin) {
            if (-not $CheckoutPin) {
                Write-Host "Expected executable: $Pin"
                if ((Read-Host 'Detach clean local checkout at frozen pin? Type CHECKOUT') -cne 'CHECKOUT') { Write-Host 'CANCELLED'; return 0 }
            }
            & git checkout --detach $Pin | Out-Host
            if ($LASTEXITCODE -ne 0) { throw 'Local pin checkout failed; no automatic fetch.' }
        }
        $head = (& git rev-parse HEAD)
        if ($LASTEXITCODE -ne 0 -or [string]$head -cne $Pin) { throw 'Executable pin mismatch.' }
        $treeNow = (& git rev-parse 'HEAD^{tree}')
        if ($LASTEXITCODE -ne 0 -or [string]$treeNow -cne $Tree) { throw 'Executable tree mismatch.' }
        $dirty = @(& git status --porcelain)
        if ($LASTEXITCODE -ne 0 -or $dirty.Count -ne 0) { throw 'Checkout is not clean.' }
        Write-Host 'YTR v3 | YTR-LEAN-FINAL-PATH-V1 | OCR OFF | AUTO RETRY OFF'
        $state = Prepare-Video $inputVideo
        if ($null -eq $state) { Write-Host 'CANCELLED'; return 0 }
        $script:Job = [string]$state.job_id
        Show-State $state
        if ($PrepareOnly) { Write-Host 'PREPARE_ONLY: no ACP, OCR or export.'; return 0 }
        # Never implicitly consume old research/trial pending chunks.
        if ($script:Job -cin $HistoricalJobs) {
            Write-Host 'HISTORICAL_JOB_HOLD: use original View for existing result; no live execution or export.'
            return 2
        }
        $rows = @($state.chunks)
        $review = @(Get-ReviewRows $state)
        $pending = @($rows | Where-Object { $_.state -eq 'MISSING' -and -not $_.acp_attempt_exists })
        $runStopped = $false
        if ($state.status -eq 'MANUAL_PAUSED' -or $review.Count -gt 0) {
            Write-Host 'REVIEW_REQUIRED: paused, unverified capture, invalid, uncertain attempt or format recovery. No new submissions.'
            $runStopped = $true
        } elseif ($pending.Count -gt 0) {
            # A verified partial or successful prefix requires a new explicit confirmation.
            $firstPending = [int]$pending[0].index
            if (@($rows | Where-Object { [int]$_.index -gt $firstPending -and $_.state -ne 'MISSING' }).Count -gt 0) {
                throw 'Non-contiguous completed prefix; review required, no submission.'
            }
            $count = $pending.Count
            if ($MaxChunks -gt 0) { $count = [Math]::Min($count,$MaxChunks) }
            $chosen = @($pending | Select-Object -First $count)
            foreach ($c in $chosen) { Assert-Chunk $c }
            $script:ApprovedIndices = @($chosen | ForEach-Object { [int]$_.index })
            $script:SendLimit = $chosen.Count
            if (-not (Get-Command agy -CommandType Application -ErrorAction SilentlyContinue)) { throw 'Existing native AGY is required on PATH.' }
            Write-Host "Pending chunks: $($pending.Count) | selected: $($script:ApprovedIndices -join ', ')"
            Write-Host "Maximum new program prompt attempts: $($script:SendLimit)"
            Write-Host 'Normally captured PARTIAL responses are preserved; only approved unattempted chunks may follow.'
            Write-Host 'Native ACP: Carbon / High requested; existing AGY subscription, extra paid credits OFF.'
            Write-Host 'The selected video clips and prompts will be transmitted to AGY. Provider internal usage is UNKNOWN.'
            Write-Host 'Confirm video access/transmission rights, subscription setting and selected submission limit.'
            if ((Read-Host 'Authorize this personal run? Type RUN') -cne 'RUN') { Write-Host 'CANCELLED: prepared only; no ACP or export.'; return 0 }
            foreach ($index in $script:ApprovedIndices) {
                try {
                    # Re-read on every selected chunk. Never skip a changed or blocked state.
                    $state = Get-State
                    if ($state.status -eq 'MANUAL_PAUSED' -or @(Get-ReviewRows $state).Count -gt 0) { throw 'Job requires review; no further submission.' }
                    $match = @($state.chunks | Where-Object { [int]$_.index -eq $index })
                    if ($match.Count -ne 1 -or $script:SendCalls -ge $script:SendLimit) { throw 'Approved chunk or limit mismatch.' }
                    Assert-Chunk $match[0]
                    Write-Host "RUN_CHUNK: $index ($($script:SendCalls + 1)/$($script:SendLimit))"
                    $script:SendCalls++  # counts CLI attempts, not provider usage or proven prompts
                    $state = Invoke-Ytr -Arguments @('extract-resume',$script:Job,'--root',$script:RootPath,'--source-root',$script:SourcePath,'--agy-auto','--chunk-index',[string]$index,'--max-chunks','1')
                    Assert-State $state
                    $done = @($state.chunks | Where-Object { [int]$_.index -eq $index })
                    if ($done.Count -ne 1 -or -not (Test-CapturedResponse $done[0])) {
                        Write-Host 'STOP_AFTER_REVIEW: no subsequent submissions.'
                        $runStopped = $true
                        break
                    }
                    if ($done[0].state -eq 'PARTIAL') {
                        Write-Host "CHUNK_PARTIAL_CAPTURED: $index (continue within approved limit; review required)"
                    } else {
                        Write-Host "CHUNK_COMPLETE: $index (response contract; not accuracy certification)"
                    }
                } catch {
                    Write-Warning "Submission sequence stopped: $($_.Exception.Message)"
                    $runStopped = $true
                    break
                }
            }
        }
        # Status is read-only; if unavailable, stop without an export or retry.
        $state = Get-State
        Show-State $state
        $exported = Export-Available $state
        $incomplete = @($state.chunks | Where-Object { $_.state -ne 'COMPLETE' -or $null -ne $_.format_recovery }).Count -gt 0
        Write-Host "NEW_CLI_ATTEMPTS_THIS_RUN: $script:SendCalls / $script:SendLimit"
        Write-Host 'PROVIDER_USAGE: UNKNOWN | OCR: NOT INVOKED'
        if ($exported -and @($state.chunks | Where-Object { $_.state -notin @('COMPLETE','PARTIAL') }).Count -eq 0) {
            Write-Host 'FULL_VIDEO_PROCESSED: all chunks have valid responses; content accuracy not certified.'
        }
        if ($runStopped -or $incomplete -or -not $exported) {
            Write-Host 'PERSONAL_OPERATION_REVIEW_REQUIRED: no automatic retry.'
            return 2
        }
        Write-Host 'PERSONAL_OPERATION_EXPORTED: all chunks report COMPLETE; accuracy not certified.'
        return 0
    } finally { Pop-Location }
}
try {
    $exitCode = Main
    exit $exitCode
} catch {
    Write-Host "OPERATION_STOPPED: $($_.Exception.Message)"
    if ($script:Job) { Write-Host "Job: $script:Job" }
    Write-Host "NEW_CLI_ATTEMPTS_THIS_RUN: $script:SendCalls / $script:SendLimit"
    Write-Host 'No automatic retry. Inspect existing results before any new execution.'
    exit 1
}
```
<!-- END YTR_LEAN_FINAL_V1_PS1 -->

<!-- BEGIN YTR_LEAN_FINAL_CI419_PS1 -->
```powershell
# YTR-LEAN-FINAL-PATH-V1 | final personal operation launcher
# Windows PowerShell 5.1 / PowerShell 7. Static pin-only revision; not runtime-tested.
# Separate from the immutable v0.1.0 Release launcher. No installation, OCR, or retries.
[CmdletBinding()]
param(
    [Parameter(Position=0)][string]$Video,
    [string]$Repo = 'C:\kmj-ai-agent\YouTube-AI-Research-Public',
    [string]$Root = (Join-Path $env:LOCALAPPDATA 'YTR-Local'),
    [string]$SourceRoot = (Join-Path $env:LOCALAPPDATA 'YTR-Source'),
    [ValidateRange(0,10000)][int]$MaxChunks = 0,
    [switch]$CheckoutPin,
    [switch]$PrepareOnly,
    [switch]$NoOpen
)
$ErrorActionPreference = 'Stop'
$Pin = '2d0730900def4db6096bd6de947b55597ee5ce16'
$Tree = 'ddc2b6faa55b43bac30e3a1b83fabd1adac1477e'
$HistoricalJobs = @(
    '513a9abcca1a04eadc94c679550fe5eed93c36c38859915ffd7f6951c311a201',
    '4573093b5bb1949ea98b54d87093a9a26b7f84b37d40bfc5ecbc96c37d990e4b'
)
$MediaCap = 14800000
$WireCap = 20000000
$script:SendCalls = 0
$script:Job = $null
$script:SendLimit = 0
$script:ApprovedIndices = @()

function File-Sha([string]$Path) {
    (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}
function Invoke-Ytr([string[]]$Arguments) {
    $lines = @(& $script:Python -B -m ytresearch @Arguments)
    $code = $LASTEXITCODE
    try { $r = ConvertFrom-Json -InputObject ($lines -join "`n") -ErrorAction Stop }
    catch { throw "YTR returned no valid JSON (exit $code). Inspect existing job; do not retry automatically." }
    if ($null -eq $r -or -not $r.status) { throw 'YTR response has no status.' }
    if ($code -ne 0 -or $r.status -in @('BLOCKED','LOCAL_STOPPED_OR_BLOCKED')) {
        throw "YTR stopped (exit $code): $($r.status) $($r.failure_code)"
    }
    return $r
}
function Assert-State($State) {
    if ($null -eq $State -or [string]$State.job_id -cnotmatch '^[0-9a-f]{64}$' -or
        $State.status -notin @('MANUAL_PAUSED','MANUAL_RESULTS_READY','MANUAL_INPUT_OR_REVIEW_REQUIRED')) {
        throw 'Unexpected manual job status.'
    }
    if ($script:Job -and $State.job_id -cne $script:Job) { throw 'Job identity changed.' }
    $rows = @($State.chunks)
    if ($rows.Count -lt 1 -or $rows.Count -gt 10000) { throw 'Invalid chunk count.' }
    $prev = 0
    foreach ($c in $rows) {
        if ($null -eq $c -or [int]$c.index -ne ($prev+1) -or
            $c.state -notin @('MISSING','COMPLETE','PARTIAL','INVALID') -or
            $c.acp_attempt_exists -isnot [bool]) { throw 'Unexpected chunk record.' }
        $prev = [int]$c.index
    }
}
function Get-State {
    $state = Invoke-Ytr -Arguments @('extract-status',$script:Job,'--root',$script:RootPath)
    Assert-State $state
    return $state
}
function Show-State($State) {
    Write-Host "Job: $($State.job_id) | duration: $($State.duration_ms) ms | $($State.status)"
    foreach ($c in @($State.chunks)) {
        Write-Host ("  Chunk {0}: {1} | {2}-{3} ms | prior attempt={4}" -f $c.index,$c.state,$c.start_ms,$c.end_ms,$c.acp_attempt_exists)
    }
}
function Assert-Chunk($Chunk) {
    if ($Chunk.state -ne 'MISSING' -or $Chunk.acp_attempt_exists) { throw 'Chunk no longer eligible; no replay.' }
    $media = Get-Item -LiteralPath $Chunk.media_path
    if ($media.PSIsContainer -or $media.Length -lt 1 -or $media.Length -gt $MediaCap -or
        $null -eq $Chunk.acp_request_upper_bytes -or [long]$Chunk.acp_request_upper_bytes -lt 1 -or
        [long]$Chunk.acp_request_upper_bytes -gt $WireCap) { throw 'ACP media or request limit exceeded.' }
}
# Only persisted, normally captured ACP responses may relax PARTIAL's stop rule.
function Test-CapturedResponse($Chunk) {
    try {
        if ($Chunk.state -notin @('COMPLETE','PARTIAL') -or
            $Chunk.acp_attempt_exists -ne $true -or $null -ne $Chunk.format_recovery -or
            [string]$Chunk.response_sha256 -cnotmatch '^[0-9a-f]{64}$') { return $false }
        $jobPath = Join-Path (Join-Path $script:RootPath 'av-manual') $script:Job
        $name = '{0:D4}' -f [int]$Chunk.index
        $attempt = Join-Path (Join-Path $jobPath 'acp') $name
        $response = Join-Path (Join-Path $jobPath 'incoming') "$name.json"
        $capture = Get-Content -LiteralPath (Join-Path $attempt 'capture.json') -Raw -Encoding UTF8 | ConvertFrom-Json -ErrorAction Stop
        if ($capture.chunk -ne $Chunk.index -or $capture.status -cne 'CAPTURED' -or
            $capture.response_state -cne $Chunk.state -or $null -ne $capture.format_recovery -or
            $capture.owned_child_stopped -isnot [bool] -or -not $capture.owned_child_stopped -or
            $capture.prompt_send_attempted -isnot [bool] -or -not $capture.prompt_send_attempted -or
            $capture.prompt_frame_written -isnot [bool] -or -not $capture.prompt_frame_written -or
            $capture.turn.terminal_reason -cne 'end_turn' -or
            $capture.response_sha256 -cne $Chunk.response_sha256 -or
            [string]$capture.wire_sha256 -cnotmatch '^[0-9a-f]{64}$') { return $false }
        if ((File-Sha $response) -cne $Chunk.response_sha256 -or
            (File-Sha (Join-Path $attempt 'turn.jsonl')) -cne $capture.wire_sha256) { return $false }
        return $true
    } catch { return $false }
}
function Get-ReviewRows($State) {
    foreach ($c in @($State.chunks)) {
        if ($c.state -eq 'INVALID' -or ($c.state -eq 'MISSING' -and $c.acp_attempt_exists) -or
            $null -ne $c.format_recovery -or
            (($c.state -eq 'PARTIAL' -or ($c.state -eq 'COMPLETE' -and $c.acp_attempt_exists)) -and
                -not (Test-CapturedResponse $c))) {
            $c
        }
    }
}
function Prepare-Video([string]$InputVideo) {
    New-Item -ItemType Directory -Force -Path $script:RootPath,$script:SourcePath | Out-Null
    $common = @('extract-video','--agy-manual','--root',$script:RootPath,'--source-root',$script:SourcePath)
    if ($InputVideo -match '^https?://') {
        $state = Invoke-Ytr -Arguments ($common + @($InputVideo))
        if ($state.status -eq 'ACQUISITION_PLANNED_NO_NETWORK') {
            if ([string]$state.acquisition_key -cnotmatch '^[0-9a-f]{64}$') { throw 'Invalid acquisition key.' }
            $receipt = Join-Path $script:SourcePath ("av-acq\{0}\receipt.json" -f $state.acquisition_key)
            $download = @('--acquisition-key',[string]$state.acquisition_key)
            if (-not (Test-Path -LiteralPath $receipt -PathType Leaf)) {
                if ((Read-Host 'Download the selected video? Type YES') -cne 'YES') { return $null }
                $download += '--confirm-download'
            }
            $state = Invoke-Ytr -Arguments ($common + @($InputVideo) + $download)
        }
    } else {
        $file = Get-Item -LiteralPath $InputVideo
        if ($file.PSIsContainer -or $file.Extension -ine '.mp4') { throw 'Select an existing MP4 file.' }
        $hash = File-Sha $file.FullName
        $name = "$hash.mp4"
        $staged = Join-Path $script:SourcePath $name
        if (-not (Test-Path -LiteralPath $staged -PathType Leaf)) {
            $temp = "$staged.part-$([Guid]::NewGuid().ToString('N'))"
            try {
                [IO.File]::Copy($file.FullName,$temp)
                if ((File-Sha $temp) -cne $hash) { throw 'Source copy changed.' }
                [IO.File]::Move($temp,$staged)
            } finally {
                if (Test-Path -LiteralPath $temp -PathType Leaf) { Remove-Item -LiteralPath $temp }
            }
        }
        if ((File-Sha $staged) -cne $hash) { throw 'Existing source copy changed.' }
        $state = Invoke-Ytr -Arguments ($common + @('--local-media',$name))
    }
    Assert-State $state
    return $state
}
function Export-Available($State) {
    Assert-State $State
    # Export is local-only but can extract new evidence PNGs with FFmpeg.
    # Do not create an empty export if no valid response was captured.
    $valid = @($State.chunks | Where-Object { $_.state -in @('COMPLETE','PARTIAL') })
    if ($valid.Count -eq 0) {
        Write-Host 'NO_VALID_RESPONSE: no new export created. Existing raw evidence preserved.'
        return $false
    }
    $result = Invoke-Ytr -Arguments @('extract-export',$script:Job,'--root',$script:RootPath)
    if ($result.job_id -cne $script:Job -or $result.status -notin @('MANUAL_EXPORT_REVIEW_REQUIRED','MANUAL_EXPORT_PARTIAL_OR_REVIEW_REQUIRED')) {
        throw 'Unexpected export result.'
    }
    if ([string]::IsNullOrWhiteSpace([string]$result.output_path)) { throw 'Export path missing.' }
    $path = [IO.Path]::GetFullPath([string]$result.output_path)
    $exports = [IO.Path]::GetFullPath((Join-Path (Join-Path (Join-Path $script:RootPath 'av-manual') $script:Job) 'exports'))
    $parent = [IO.Path]::GetDirectoryName($path)
    if (-not [string]::Equals($parent,$exports,[StringComparison]::OrdinalIgnoreCase) -or
        [IO.Path]::GetFileName($path) -cnotmatch '^[0-9a-f]{20}$' -or
        -not (Test-Path -LiteralPath (Join-Path $path 'manifest.json') -PathType Leaf) -or
        -not (Test-Path -LiteralPath (Join-Path $path 'report.md') -PathType Leaf) -or
        -not (Test-Path -LiteralPath (Join-Path $path 'quality.json') -PathType Leaf)) { throw 'Export path or required files invalid.' }
    Write-Host "EXPORT_STATUS: $($result.status)"
    Write-Host "OUTPUT: $path"
    Write-Host "REPORT: $(Join-Path $path 'report.md')"
    Write-Host "QUALITY: $(Join-Path $path 'quality.json')"
    if (-not $NoOpen) {
        try { Invoke-Item -LiteralPath $path | Out-Null }
        catch { Write-Warning 'Folder could not be opened automatically; use OUTPUT path.' }
    }
    return $true
}
function Main {
    $script:RootPath = [IO.Path]::GetFullPath($Root)
    $script:SourcePath = [IO.Path]::GetFullPath($SourceRoot)
    $repoPath = [IO.Path]::GetFullPath($Repo)
    $script:Python = Join-Path $repoPath '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $script:Python -PathType Leaf)) { throw 'Existing Python environment not found. Set -Repo.' }
    if (-not (Get-Command git -CommandType Application -ErrorAction SilentlyContinue)) { throw 'Existing Git is required.' }
    $inputVideo = $Video
    if (-not $inputVideo) { $inputVideo = Read-Host 'YouTube URL or local MP4 path (Enter to cancel)' }
    if ([string]::IsNullOrWhiteSpace($inputVideo)) { Write-Host 'CANCELLED'; return 0 }
    $inputVideo = $inputVideo.Trim().Trim('"')
    # Resolve relative local inputs against caller directory, before changing location.
    if ($inputVideo -notmatch '^https?://') { $inputVideo = (Get-Item -LiteralPath $inputVideo).FullName }
    Push-Location -LiteralPath $repoPath
    try {
        $head = (& git rev-parse HEAD)
        if ($LASTEXITCODE -ne 0) { throw 'Not a Git checkout.' }
        $dirty = @(& git status --porcelain)
        if ($LASTEXITCODE -ne 0 -or $dirty.Count -ne 0) { throw 'Repository must be clean; no reset or stash is performed.' }
        if ([string]$head -cne $Pin) {
            if (-not $CheckoutPin) {
                Write-Host "Expected executable: $Pin"
                if ((Read-Host 'Detach clean local checkout at frozen pin? Type CHECKOUT') -cne 'CHECKOUT') { Write-Host 'CANCELLED'; return 0 }
            }
            & git checkout --detach $Pin | Out-Host
            if ($LASTEXITCODE -ne 0) { throw 'Local pin checkout failed; no automatic fetch.' }
        }
        $head = (& git rev-parse HEAD)
        if ($LASTEXITCODE -ne 0 -or [string]$head -cne $Pin) { throw 'Executable pin mismatch.' }
        $treeNow = (& git rev-parse 'HEAD^{tree}')
        if ($LASTEXITCODE -ne 0 -or [string]$treeNow -cne $Tree) { throw 'Executable tree mismatch.' }
        $dirty = @(& git status --porcelain)
        if ($LASTEXITCODE -ne 0 -or $dirty.Count -ne 0) { throw 'Checkout is not clean.' }
        Write-Host 'YTR v3 | YTR-LEAN-FINAL-PATH-V1 | OCR OFF | AUTO RETRY OFF'
        $state = Prepare-Video $inputVideo
        if ($null -eq $state) { Write-Host 'CANCELLED'; return 0 }
        $script:Job = [string]$state.job_id
        Show-State $state
        if ($PrepareOnly) { Write-Host 'PREPARE_ONLY: no ACP, OCR or export.'; return 0 }
        # Never implicitly consume old research/trial pending chunks.
        if ($script:Job -cin $HistoricalJobs) {
            Write-Host 'HISTORICAL_JOB_HOLD: use original View for existing result; no live execution or export.'
            return 2
        }
        $rows = @($state.chunks)
        $review = @(Get-ReviewRows $state)
        $pending = @($rows | Where-Object { $_.state -eq 'MISSING' -and -not $_.acp_attempt_exists })
        $runStopped = $false
        if ($state.status -eq 'MANUAL_PAUSED' -or $review.Count -gt 0) {
            Write-Host 'REVIEW_REQUIRED: paused, unverified capture, invalid, uncertain attempt or format recovery. No new submissions.'
            $runStopped = $true
        } elseif ($pending.Count -gt 0) {
            # A verified partial or successful prefix requires a new explicit confirmation.
            $firstPending = [int]$pending[0].index
            if (@($rows | Where-Object { [int]$_.index -gt $firstPending -and $_.state -ne 'MISSING' }).Count -gt 0) {
                throw 'Non-contiguous completed prefix; review required, no submission.'
            }
            $count = $pending.Count
            if ($MaxChunks -gt 0) { $count = [Math]::Min($count,$MaxChunks) }
            $chosen = @($pending | Select-Object -First $count)
            foreach ($c in $chosen) { Assert-Chunk $c }
            $script:ApprovedIndices = @($chosen | ForEach-Object { [int]$_.index })
            $script:SendLimit = $chosen.Count
            if (-not (Get-Command agy -CommandType Application -ErrorAction SilentlyContinue)) { throw 'Existing native AGY is required on PATH.' }
            Write-Host "Pending chunks: $($pending.Count) | selected: $($script:ApprovedIndices -join ', ')"
            Write-Host "Maximum new program prompt attempts: $($script:SendLimit)"
            Write-Host 'Normally captured PARTIAL responses are preserved; only approved unattempted chunks may follow.'
            Write-Host 'Native ACP: Carbon / High requested; existing AGY subscription, extra paid credits OFF.'
            Write-Host 'The selected video clips and prompts will be transmitted to AGY. Provider internal usage is UNKNOWN.'
            Write-Host 'Confirm video access/transmission rights, subscription setting and selected submission limit.'
            if ((Read-Host 'Authorize this personal run? Type RUN') -cne 'RUN') { Write-Host 'CANCELLED: prepared only; no ACP or export.'; return 0 }
            foreach ($index in $script:ApprovedIndices) {
                try {
                    # Re-read on every selected chunk. Never skip a changed or blocked state.
                    $state = Get-State
                    if ($state.status -eq 'MANUAL_PAUSED' -or @(Get-ReviewRows $state).Count -gt 0) { throw 'Job requires review; no further submission.' }
                    $match = @($state.chunks | Where-Object { [int]$_.index -eq $index })
                    if ($match.Count -ne 1 -or $script:SendCalls -ge $script:SendLimit) { throw 'Approved chunk or limit mismatch.' }
                    Assert-Chunk $match[0]
                    Write-Host "RUN_CHUNK: $index ($($script:SendCalls + 1)/$($script:SendLimit))"
                    $script:SendCalls++  # counts CLI attempts, not provider usage or proven prompts
                    $state = Invoke-Ytr -Arguments @('extract-resume',$script:Job,'--root',$script:RootPath,'--source-root',$script:SourcePath,'--agy-auto','--chunk-index',[string]$index,'--max-chunks','1')
                    Assert-State $state
                    $done = @($state.chunks | Where-Object { [int]$_.index -eq $index })
                    if ($done.Count -ne 1 -or -not (Test-CapturedResponse $done[0])) {
                        Write-Host 'STOP_AFTER_REVIEW: no subsequent submissions.'
                        $runStopped = $true
                        break
                    }
                    if ($done[0].state -eq 'PARTIAL') {
                        Write-Host "CHUNK_PARTIAL_CAPTURED: $index (continue within approved limit; review required)"
                    } else {
                        Write-Host "CHUNK_COMPLETE: $index (response contract; not accuracy certification)"
                    }
                } catch {
                    Write-Warning "Submission sequence stopped: $($_.Exception.Message)"
                    $runStopped = $true
                    break
                }
            }
        }
        # Status is read-only; if unavailable, stop without an export or retry.
        $state = Get-State
        Show-State $state
        $exported = Export-Available $state
        $incomplete = @($state.chunks | Where-Object { $_.state -ne 'COMPLETE' -or $null -ne $_.format_recovery }).Count -gt 0
        Write-Host "NEW_CLI_ATTEMPTS_THIS_RUN: $script:SendCalls / $script:SendLimit"
        Write-Host 'PROVIDER_USAGE: UNKNOWN | OCR: NOT INVOKED'
        if ($exported -and @($state.chunks | Where-Object { $_.state -notin @('COMPLETE','PARTIAL') }).Count -eq 0) {
            Write-Host 'FULL_VIDEO_PROCESSED: all chunks have valid responses; content accuracy not certified.'
        }
        if ($runStopped -or $incomplete -or -not $exported) {
            Write-Host 'PERSONAL_OPERATION_REVIEW_REQUIRED: no automatic retry.'
            return 2
        }
        Write-Host 'PERSONAL_OPERATION_EXPORTED: all chunks report COMPLETE; accuracy not certified.'
        return 0
    } finally { Pop-Location }
}
try {
    $exitCode = Main
    exit $exitCode
} catch {
    Write-Host "OPERATION_STOPPED: $($_.Exception.Message)"
    if ($script:Job) { Write-Host "Job: $script:Job" }
    Write-Host "NEW_CLI_ATTEMPTS_THIS_RUN: $script:SendCalls / $script:SendLimit"
    Write-Host 'No automatic retry. Inspect existing results before any new execution.'
    exit 1
}
```
<!-- END YTR_LEAN_FINAL_CI419_PS1 -->

## CI #424 launcher archive — exact ASCII/LF bytes

<!-- BEGIN YTR_LEAN_FINAL_CI424_PS1 -->
```powershell
# YTR-LEAN-FINAL-PATH-V1 | final personal operation launcher
# Windows PowerShell 5.1 / PowerShell 7. Static pin-only revision; not runtime-tested.
# Separate from the immutable v0.1.0 Release launcher. No installation, OCR, or retries.
[CmdletBinding()]
param(
    [Parameter(Position=0)][string]$Video,
    [string]$Repo = 'C:\kmj-ai-agent\YouTube-AI-Research-Public',
    [string]$Root = (Join-Path $env:LOCALAPPDATA 'YTR-Local'),
    [string]$SourceRoot = (Join-Path $env:LOCALAPPDATA 'YTR-Source'),
    [ValidateRange(0,10000)][int]$MaxChunks = 0,
    [switch]$CheckoutPin,
    [switch]$PrepareOnly,
    [switch]$NoOpen
)
$ErrorActionPreference = 'Stop'
$Pin = '4f6d86fa7afbc246ad55e9fad53fa9023417167b'
$Tree = 'bd3d8d0d7543a0f6c3da8a155d38728611efdb2a'
$HistoricalJobs = @(
    '513a9abcca1a04eadc94c679550fe5eed93c36c38859915ffd7f6951c311a201',
    '4573093b5bb1949ea98b54d87093a9a26b7f84b37d40bfc5ecbc96c37d990e4b'
)
$MediaCap = 14800000
$WireCap = 20000000
$script:SendCalls = 0
$script:Job = $null
$script:SendLimit = 0
$script:ApprovedIndices = @()

function File-Sha([string]$Path) {
    (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}
function Invoke-Ytr([string[]]$Arguments) {
    $lines = @(& $script:Python -B -m ytresearch @Arguments)
    $code = $LASTEXITCODE
    try { $r = ConvertFrom-Json -InputObject ($lines -join "`n") -ErrorAction Stop }
    catch { throw "YTR returned no valid JSON (exit $code). Inspect existing job; do not retry automatically." }
    if ($null -eq $r -or -not $r.status) { throw 'YTR response has no status.' }
    if ($code -ne 0 -or $r.status -in @('BLOCKED','LOCAL_STOPPED_OR_BLOCKED')) {
        throw "YTR stopped (exit $code): $($r.status) $($r.failure_code)"
    }
    return $r
}
function Assert-State($State) {
    if ($null -eq $State -or [string]$State.job_id -cnotmatch '^[0-9a-f]{64}$' -or
        $State.status -notin @('MANUAL_PAUSED','MANUAL_RESULTS_READY','MANUAL_INPUT_OR_REVIEW_REQUIRED')) {
        throw 'Unexpected manual job status.'
    }
    if ($script:Job -and $State.job_id -cne $script:Job) { throw 'Job identity changed.' }
    $rows = @($State.chunks)
    if ($rows.Count -lt 1 -or $rows.Count -gt 10000) { throw 'Invalid chunk count.' }
    $prev = 0
    foreach ($c in $rows) {
        if ($null -eq $c -or [int]$c.index -ne ($prev+1) -or
            $c.state -notin @('MISSING','COMPLETE','PARTIAL','INVALID') -or
            $c.acp_attempt_exists -isnot [bool]) { throw 'Unexpected chunk record.' }
        $prev = [int]$c.index
    }
}
function Get-State {
    $state = Invoke-Ytr -Arguments @('extract-status',$script:Job,'--root',$script:RootPath)
    Assert-State $state
    return $state
}
function Show-State($State) {
    Write-Host "Job: $($State.job_id) | duration: $($State.duration_ms) ms | $($State.status)"
    foreach ($c in @($State.chunks)) {
        Write-Host ("  Chunk {0}: {1} | {2}-{3} ms | prior attempt={4}" -f $c.index,$c.state,$c.start_ms,$c.end_ms,$c.acp_attempt_exists)
    }
}
function Assert-Chunk($Chunk) {
    if ($Chunk.state -ne 'MISSING' -or $Chunk.acp_attempt_exists) { throw 'Chunk no longer eligible; no replay.' }
    $media = Get-Item -LiteralPath $Chunk.media_path
    if ($media.PSIsContainer -or $media.Length -lt 1 -or $media.Length -gt $MediaCap -or
        $null -eq $Chunk.acp_request_upper_bytes -or [long]$Chunk.acp_request_upper_bytes -lt 1 -or
        [long]$Chunk.acp_request_upper_bytes -gt $WireCap) { throw 'ACP media or request limit exceeded.' }
}
# Only persisted, normally captured ACP responses may relax PARTIAL's stop rule.
function Test-CapturedResponse($Chunk) {
    try {
        if ($Chunk.state -notin @('COMPLETE','PARTIAL') -or
            $Chunk.acp_attempt_exists -ne $true -or $null -ne $Chunk.format_recovery -or
            [string]$Chunk.response_sha256 -cnotmatch '^[0-9a-f]{64}$') { return $false }
        $jobPath = Join-Path (Join-Path $script:RootPath 'av-manual') $script:Job
        $name = '{0:D4}' -f [int]$Chunk.index
        $attempt = Join-Path (Join-Path $jobPath 'acp') $name
        $response = Join-Path (Join-Path $jobPath 'incoming') "$name.json"
        $capture = Get-Content -LiteralPath (Join-Path $attempt 'capture.json') -Raw -Encoding UTF8 | ConvertFrom-Json -ErrorAction Stop
        if ($capture.chunk -ne $Chunk.index -or $capture.status -cne 'CAPTURED' -or
            $capture.response_state -cne $Chunk.state -or $null -ne $capture.format_recovery -or
            $capture.owned_child_stopped -isnot [bool] -or -not $capture.owned_child_stopped -or
            $capture.prompt_send_attempted -isnot [bool] -or -not $capture.prompt_send_attempted -or
            $capture.prompt_frame_written -isnot [bool] -or -not $capture.prompt_frame_written -or
            $capture.turn.terminal_reason -cne 'end_turn' -or
            $capture.response_sha256 -cne $Chunk.response_sha256 -or
            [string]$capture.wire_sha256 -cnotmatch '^[0-9a-f]{64}$') { return $false }
        if ((File-Sha $response) -cne $Chunk.response_sha256 -or
            (File-Sha (Join-Path $attempt 'turn.jsonl')) -cne $capture.wire_sha256) { return $false }
        return $true
    } catch { return $false }
}
function Get-ReviewRows($State) {
    foreach ($c in @($State.chunks)) {
        if ($c.state -eq 'INVALID' -or ($c.state -eq 'MISSING' -and $c.acp_attempt_exists) -or
            $null -ne $c.format_recovery -or
            (($c.state -eq 'PARTIAL' -or ($c.state -eq 'COMPLETE' -and $c.acp_attempt_exists)) -and
                -not (Test-CapturedResponse $c))) {
            $c
        }
    }
}
function Prepare-Video([string]$InputVideo) {
    New-Item -ItemType Directory -Force -Path $script:RootPath,$script:SourcePath | Out-Null
    $common = @('extract-video','--agy-manual','--root',$script:RootPath,'--source-root',$script:SourcePath)
    if ($InputVideo -match '^https?://') {
        $state = Invoke-Ytr -Arguments ($common + @($InputVideo))
        if ($state.status -eq 'ACQUISITION_PLANNED_NO_NETWORK') {
            if ([string]$state.acquisition_key -cnotmatch '^[0-9a-f]{64}$') { throw 'Invalid acquisition key.' }
            $receipt = Join-Path $script:SourcePath ("av-acq\{0}\receipt.json" -f $state.acquisition_key)
            $download = @('--acquisition-key',[string]$state.acquisition_key)
            if (-not (Test-Path -LiteralPath $receipt -PathType Leaf)) {
                if ((Read-Host 'Download the selected video? Type YES') -cne 'YES') { return $null }
                $download += '--confirm-download'
            }
            $state = Invoke-Ytr -Arguments ($common + @($InputVideo) + $download)
        }
    } else {
        $file = Get-Item -LiteralPath $InputVideo
        if ($file.PSIsContainer -or $file.Extension -ine '.mp4') { throw 'Select an existing MP4 file.' }
        $hash = File-Sha $file.FullName
        $name = "$hash.mp4"
        $staged = Join-Path $script:SourcePath $name
        if (-not (Test-Path -LiteralPath $staged -PathType Leaf)) {
            $temp = "$staged.part-$([Guid]::NewGuid().ToString('N'))"
            try {
                [IO.File]::Copy($file.FullName,$temp)
                if ((File-Sha $temp) -cne $hash) { throw 'Source copy changed.' }
                [IO.File]::Move($temp,$staged)
            } finally {
                if (Test-Path -LiteralPath $temp -PathType Leaf) { Remove-Item -LiteralPath $temp }
            }
        }
        if ((File-Sha $staged) -cne $hash) { throw 'Existing source copy changed.' }
        $state = Invoke-Ytr -Arguments ($common + @('--local-media',$name))
    }
    Assert-State $state
    return $state
}
function Export-Available($State) {
    Assert-State $State
    # Export is local-only but can extract new evidence PNGs with FFmpeg.
    # Do not create an empty export if no valid response was captured.
    $valid = @($State.chunks | Where-Object { $_.state -in @('COMPLETE','PARTIAL') })
    if ($valid.Count -eq 0) {
        Write-Host 'NO_VALID_RESPONSE: no new export created. Existing raw evidence preserved.'
        return $false
    }
    $result = Invoke-Ytr -Arguments @('extract-export',$script:Job,'--root',$script:RootPath)
    if ($result.job_id -cne $script:Job -or $result.status -notin @('MANUAL_EXPORT_REVIEW_REQUIRED','MANUAL_EXPORT_PARTIAL_OR_REVIEW_REQUIRED')) {
        throw 'Unexpected export result.'
    }
    if ([string]::IsNullOrWhiteSpace([string]$result.output_path)) { throw 'Export path missing.' }
    $path = [IO.Path]::GetFullPath([string]$result.output_path)
    $exports = [IO.Path]::GetFullPath((Join-Path (Join-Path (Join-Path $script:RootPath 'av-manual') $script:Job) 'exports'))
    $parent = [IO.Path]::GetDirectoryName($path)
    if (-not [string]::Equals($parent,$exports,[StringComparison]::OrdinalIgnoreCase) -or
        [IO.Path]::GetFileName($path) -cnotmatch '^[0-9a-f]{20}$' -or
        -not (Test-Path -LiteralPath (Join-Path $path 'manifest.json') -PathType Leaf) -or
        -not (Test-Path -LiteralPath (Join-Path $path 'report.md') -PathType Leaf) -or
        -not (Test-Path -LiteralPath (Join-Path $path 'quality.json') -PathType Leaf)) { throw 'Export path or required files invalid.' }
    Write-Host "EXPORT_STATUS: $($result.status)"
    Write-Host "OUTPUT: $path"
    Write-Host "REPORT: $(Join-Path $path 'report.md')"
    Write-Host "QUALITY: $(Join-Path $path 'quality.json')"
    if (-not $NoOpen) {
        try { Invoke-Item -LiteralPath $path | Out-Null }
        catch { Write-Warning 'Folder could not be opened automatically; use OUTPUT path.' }
    }
    return $true
}
function Main {
    $script:RootPath = [IO.Path]::GetFullPath($Root)
    $script:SourcePath = [IO.Path]::GetFullPath($SourceRoot)
    $repoPath = [IO.Path]::GetFullPath($Repo)
    $script:Python = Join-Path $repoPath '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $script:Python -PathType Leaf)) { throw 'Existing Python environment not found. Set -Repo.' }
    if (-not (Get-Command git -CommandType Application -ErrorAction SilentlyContinue)) { throw 'Existing Git is required.' }
    $inputVideo = $Video
    if (-not $inputVideo) { $inputVideo = Read-Host 'YouTube URL or local MP4 path (Enter to cancel)' }
    if ([string]::IsNullOrWhiteSpace($inputVideo)) { Write-Host 'CANCELLED'; return 0 }
    $inputVideo = $inputVideo.Trim().Trim('"')
    # Resolve relative local inputs against caller directory, before changing location.
    if ($inputVideo -notmatch '^https?://') { $inputVideo = (Get-Item -LiteralPath $inputVideo).FullName }
    Push-Location -LiteralPath $repoPath
    try {
        $head = (& git rev-parse HEAD)
        if ($LASTEXITCODE -ne 0) { throw 'Not a Git checkout.' }
        $dirty = @(& git status --porcelain)
        if ($LASTEXITCODE -ne 0 -or $dirty.Count -ne 0) { throw 'Repository must be clean; no reset or stash is performed.' }
        if ([string]$head -cne $Pin) {
            if (-not $CheckoutPin) {
                Write-Host "Expected executable: $Pin"
                if ((Read-Host 'Detach clean local checkout at frozen pin? Type CHECKOUT') -cne 'CHECKOUT') { Write-Host 'CANCELLED'; return 0 }
            }
            & git checkout --detach $Pin | Out-Host
            if ($LASTEXITCODE -ne 0) { throw 'Local pin checkout failed; no automatic fetch.' }
        }
        $head = (& git rev-parse HEAD)
        if ($LASTEXITCODE -ne 0 -or [string]$head -cne $Pin) { throw 'Executable pin mismatch.' }
        $treeNow = (& git rev-parse 'HEAD^{tree}')
        if ($LASTEXITCODE -ne 0 -or [string]$treeNow -cne $Tree) { throw 'Executable tree mismatch.' }
        $dirty = @(& git status --porcelain)
        if ($LASTEXITCODE -ne 0 -or $dirty.Count -ne 0) { throw 'Checkout is not clean.' }
        Write-Host 'YTR v3 | YTR-LEAN-FINAL-PATH-V1 | OCR OFF | AUTO RETRY OFF'
        $state = Prepare-Video $inputVideo
        if ($null -eq $state) { Write-Host 'CANCELLED'; return 0 }
        $script:Job = [string]$state.job_id
        Show-State $state
        if ($PrepareOnly) { Write-Host 'PREPARE_ONLY: no ACP, OCR or export.'; return 0 }
        # Never implicitly consume old research/trial pending chunks.
        if ($script:Job -cin $HistoricalJobs) {
            Write-Host 'HISTORICAL_JOB_HOLD: use original View for existing result; no live execution or export.'
            return 2
        }
        $rows = @($state.chunks)
        $review = @(Get-ReviewRows $state)
        $pending = @($rows | Where-Object { $_.state -eq 'MISSING' -and -not $_.acp_attempt_exists })
        $runStopped = $false
        if ($state.status -eq 'MANUAL_PAUSED' -or $review.Count -gt 0) {
            Write-Host 'REVIEW_REQUIRED: paused, unverified capture, invalid, uncertain attempt or format recovery. No new submissions.'
            $runStopped = $true
        } elseif ($pending.Count -gt 0) {
            # A verified partial or successful prefix requires a new explicit confirmation.
            $firstPending = [int]$pending[0].index
            if (@($rows | Where-Object { [int]$_.index -gt $firstPending -and $_.state -ne 'MISSING' }).Count -gt 0) {
                throw 'Non-contiguous completed prefix; review required, no submission.'
            }
            $count = $pending.Count
            if ($MaxChunks -gt 0) { $count = [Math]::Min($count,$MaxChunks) }
            $chosen = @($pending | Select-Object -First $count)
            foreach ($c in $chosen) { Assert-Chunk $c }
            $script:ApprovedIndices = @($chosen | ForEach-Object { [int]$_.index })
            $script:SendLimit = $chosen.Count
            if (-not (Get-Command agy -CommandType Application -ErrorAction SilentlyContinue)) { throw 'Existing native AGY is required on PATH.' }
            Write-Host "Pending chunks: $($pending.Count) | selected: $($script:ApprovedIndices -join ', ')"
            Write-Host "Maximum new program prompt attempts: $($script:SendLimit)"
            Write-Host 'Normally captured PARTIAL responses are preserved; only approved unattempted chunks may follow.'
            Write-Host 'Native ACP: Carbon / High requested; existing AGY subscription, extra paid credits OFF.'
            Write-Host 'The selected video clips and prompts will be transmitted to AGY. Provider internal usage is UNKNOWN.'
            Write-Host 'Confirm video access/transmission rights, subscription setting and selected submission limit.'
            if ((Read-Host 'Authorize this personal run? Type RUN') -cne 'RUN') { Write-Host 'CANCELLED: prepared only; no ACP or export.'; return 0 }
            foreach ($index in $script:ApprovedIndices) {
                try {
                    # Re-read on every selected chunk. Never skip a changed or blocked state.
                    $state = Get-State
                    if ($state.status -eq 'MANUAL_PAUSED' -or @(Get-ReviewRows $state).Count -gt 0) { throw 'Job requires review; no further submission.' }
                    $match = @($state.chunks | Where-Object { [int]$_.index -eq $index })
                    if ($match.Count -ne 1 -or $script:SendCalls -ge $script:SendLimit) { throw 'Approved chunk or limit mismatch.' }
                    Assert-Chunk $match[0]
                    Write-Host "RUN_CHUNK: $index ($($script:SendCalls + 1)/$($script:SendLimit))"
                    $script:SendCalls++  # counts CLI attempts, not provider usage or proven prompts
                    $state = Invoke-Ytr -Arguments @('extract-resume',$script:Job,'--root',$script:RootPath,'--source-root',$script:SourcePath,'--agy-auto','--chunk-index',[string]$index,'--max-chunks','1')
                    Assert-State $state
                    $done = @($state.chunks | Where-Object { [int]$_.index -eq $index })
                    if ($done.Count -ne 1 -or -not (Test-CapturedResponse $done[0])) {
                        Write-Host 'STOP_AFTER_REVIEW: no subsequent submissions.'
                        $runStopped = $true
                        break
                    }
                    if ($done[0].state -eq 'PARTIAL') {
                        Write-Host "CHUNK_PARTIAL_CAPTURED: $index (continue within approved limit; review required)"
                    } else {
                        Write-Host "CHUNK_COMPLETE: $index (response contract; not accuracy certification)"
                    }
                } catch {
                    Write-Warning "Submission sequence stopped: $($_.Exception.Message)"
                    $runStopped = $true
                    break
                }
            }
        }
        # Status is read-only; if unavailable, stop without an export or retry.
        $state = Get-State
        Show-State $state
        $exported = Export-Available $state
        $incomplete = @($state.chunks | Where-Object { $_.state -ne 'COMPLETE' -or $null -ne $_.format_recovery }).Count -gt 0
        Write-Host "NEW_CLI_ATTEMPTS_THIS_RUN: $script:SendCalls / $script:SendLimit"
        Write-Host 'PROVIDER_USAGE: UNKNOWN | OCR: NOT INVOKED'
        if ($exported -and @($state.chunks | Where-Object { $_.state -notin @('COMPLETE','PARTIAL') }).Count -eq 0) {
            Write-Host 'FULL_VIDEO_PROCESSED: all chunks have valid responses; content accuracy not certified.'
        }
        if ($runStopped -or $incomplete -or -not $exported) {
            Write-Host 'PERSONAL_OPERATION_REVIEW_REQUIRED: no automatic retry.'
            return 2
        }
        Write-Host 'PERSONAL_OPERATION_EXPORTED: all chunks report COMPLETE; accuracy not certified.'
        return 0
    } finally { Pop-Location }
}
try {
    $exitCode = Main
    exit $exitCode
} catch {
    Write-Host "OPERATION_STOPPED: $($_.Exception.Message)"
    if ($script:Job) { Write-Host "Job: $script:Job" }
    Write-Host "NEW_CLI_ATTEMPTS_THIS_RUN: $script:SendCalls / $script:SendLimit"
    Write-Host 'No automatic retry. Inspect existing results before any new execution.'
    exit 1
}
```
<!-- END YTR_LEAN_FINAL_CI424_PS1 -->

## CI #429 launcher archive — exact ASCII/LF bytes

<!-- BEGIN YTR_LEAN_FINAL_CI429_PS1 -->
```powershell
# YTR-LEAN-FINAL-PATH-V1 | final personal operation launcher
# Windows PowerShell 5.1 / PowerShell 7. Static pin-only revision; not runtime-tested.
# Separate from the immutable v0.1.0 Release launcher. No installation, OCR, or retries.
[CmdletBinding()]
param(
    [Parameter(Position=0)][string]$Video,
    [string]$Repo = 'C:\kmj-ai-agent\YouTube-AI-Research-Public',
    [string]$Root = (Join-Path $env:LOCALAPPDATA 'YTR-Local'),
    [string]$SourceRoot = (Join-Path $env:LOCALAPPDATA 'YTR-Source'),
    [ValidateRange(0,10000)][int]$MaxChunks = 0,
    [switch]$CheckoutPin,
    [switch]$PrepareOnly,
    [switch]$NoOpen
)
$ErrorActionPreference = 'Stop'
$Pin = 'aacff41b1383ab7e87249fefcc03006ac9e3d407'
$Tree = 'd717de79df5bbc67c11fff640dbf3eb6c02f27d3'
$HistoricalJobs = @(
    '513a9abcca1a04eadc94c679550fe5eed93c36c38859915ffd7f6951c311a201',
    '4573093b5bb1949ea98b54d87093a9a26b7f84b37d40bfc5ecbc96c37d990e4b'
)
$MediaCap = 14800000
$WireCap = 20000000
$script:SendCalls = 0
$script:Job = $null
$script:SendLimit = 0
$script:ApprovedIndices = @()

function File-Sha([string]$Path) {
    (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}
function Invoke-Ytr([string[]]$Arguments) {
    $lines = @(& $script:Python -B -m ytresearch @Arguments)
    $code = $LASTEXITCODE
    try { $r = ConvertFrom-Json -InputObject ($lines -join "`n") -ErrorAction Stop }
    catch { throw "YTR returned no valid JSON (exit $code). Inspect existing job; do not retry automatically." }
    if ($null -eq $r -or -not $r.status) { throw 'YTR response has no status.' }
    if ($code -ne 0 -or $r.status -in @('BLOCKED','LOCAL_STOPPED_OR_BLOCKED')) {
        throw "YTR stopped (exit $code): $($r.status) $($r.failure_code)"
    }
    return $r
}
function Assert-State($State) {
    if ($null -eq $State -or [string]$State.job_id -cnotmatch '^[0-9a-f]{64}$' -or
        $State.status -notin @('MANUAL_PAUSED','MANUAL_RESULTS_READY','MANUAL_INPUT_OR_REVIEW_REQUIRED')) {
        throw 'Unexpected manual job status.'
    }
    if ($script:Job -and $State.job_id -cne $script:Job) { throw 'Job identity changed.' }
    $rows = @($State.chunks)
    if ($rows.Count -lt 1 -or $rows.Count -gt 10000) { throw 'Invalid chunk count.' }
    $prev = 0
    foreach ($c in $rows) {
        if ($null -eq $c -or [int]$c.index -ne ($prev+1) -or
            $c.state -notin @('MISSING','COMPLETE','PARTIAL','INVALID') -or
            $c.acp_attempt_exists -isnot [bool]) { throw 'Unexpected chunk record.' }
        $prev = [int]$c.index
    }
}
function Get-State {
    $state = Invoke-Ytr -Arguments @('extract-status',$script:Job,'--root',$script:RootPath)
    Assert-State $state
    return $state
}
function Show-State($State) {
    Write-Host "Job: $($State.job_id) | duration: $($State.duration_ms) ms | $($State.status)"
    foreach ($c in @($State.chunks)) {
        Write-Host ("  Chunk {0}: {1} | {2}-{3} ms | prior attempt={4}" -f $c.index,$c.state,$c.start_ms,$c.end_ms,$c.acp_attempt_exists)
    }
}
function Assert-Chunk($Chunk) {
    if ($Chunk.state -ne 'MISSING' -or $Chunk.acp_attempt_exists) { throw 'Chunk no longer eligible; no replay.' }
    $media = Get-Item -LiteralPath $Chunk.media_path
    if ($media.PSIsContainer -or $media.Length -lt 1 -or $media.Length -gt $MediaCap -or
        $null -eq $Chunk.acp_request_upper_bytes -or [long]$Chunk.acp_request_upper_bytes -lt 1 -or
        [long]$Chunk.acp_request_upper_bytes -gt $WireCap) { throw 'ACP media or request limit exceeded.' }
}
# Only persisted, normally captured ACP responses may relax PARTIAL's stop rule.
function Test-CapturedResponse($Chunk) {
    try {
        if ($Chunk.state -notin @('COMPLETE','PARTIAL') -or
            $Chunk.acp_attempt_exists -ne $true -or $null -ne $Chunk.format_recovery -or
            [string]$Chunk.response_sha256 -cnotmatch '^[0-9a-f]{64}$') { return $false }
        $jobPath = Join-Path (Join-Path $script:RootPath 'av-manual') $script:Job
        $name = '{0:D4}' -f [int]$Chunk.index
        $attempt = Join-Path (Join-Path $jobPath 'acp') $name
        $response = Join-Path (Join-Path $jobPath 'incoming') "$name.json"
        $capture = Get-Content -LiteralPath (Join-Path $attempt 'capture.json') -Raw -Encoding UTF8 | ConvertFrom-Json -ErrorAction Stop
        if ($capture.chunk -ne $Chunk.index -or $capture.status -cne 'CAPTURED' -or
            $capture.response_state -cne $Chunk.state -or $null -ne $capture.format_recovery -or
            $capture.owned_child_stopped -isnot [bool] -or -not $capture.owned_child_stopped -or
            $capture.prompt_send_attempted -isnot [bool] -or -not $capture.prompt_send_attempted -or
            $capture.prompt_frame_written -isnot [bool] -or -not $capture.prompt_frame_written -or
            $capture.turn.terminal_reason -cne 'end_turn' -or
            $capture.response_sha256 -cne $Chunk.response_sha256 -or
            [string]$capture.wire_sha256 -cnotmatch '^[0-9a-f]{64}$') { return $false }
        if ((File-Sha $response) -cne $Chunk.response_sha256 -or
            (File-Sha (Join-Path $attempt 'turn.jsonl')) -cne $capture.wire_sha256) { return $false }
        return $true
    } catch { return $false }
}
function Get-ReviewRows($State) {
    foreach ($c in @($State.chunks)) {
        if ($c.state -eq 'INVALID' -or ($c.state -eq 'MISSING' -and $c.acp_attempt_exists) -or
            $null -ne $c.format_recovery -or
            (($c.state -eq 'PARTIAL' -or ($c.state -eq 'COMPLETE' -and $c.acp_attempt_exists)) -and
                -not (Test-CapturedResponse $c))) {
            $c
        }
    }
}
function Prepare-Video([string]$InputVideo) {
    New-Item -ItemType Directory -Force -Path $script:RootPath,$script:SourcePath | Out-Null
    $common = @('extract-video','--agy-manual','--root',$script:RootPath,'--source-root',$script:SourcePath)
    if ($InputVideo -match '^https?://') {
        $state = Invoke-Ytr -Arguments ($common + @($InputVideo))
        if ($state.status -eq 'ACQUISITION_PLANNED_NO_NETWORK') {
            if ([string]$state.acquisition_key -cnotmatch '^[0-9a-f]{64}$') { throw 'Invalid acquisition key.' }
            $receipt = Join-Path $script:SourcePath ("av-acq\{0}\receipt.json" -f $state.acquisition_key)
            $download = @('--acquisition-key',[string]$state.acquisition_key)
            if (-not (Test-Path -LiteralPath $receipt -PathType Leaf)) {
                if ((Read-Host 'Download the selected video? Type YES') -cne 'YES') { return $null }
                $download += '--confirm-download'
            }
            $state = Invoke-Ytr -Arguments ($common + @($InputVideo) + $download)
        }
    } else {
        $file = Get-Item -LiteralPath $InputVideo
        if ($file.PSIsContainer -or $file.Extension -ine '.mp4') { throw 'Select an existing MP4 file.' }
        $hash = File-Sha $file.FullName
        $name = "$hash.mp4"
        $staged = Join-Path $script:SourcePath $name
        if (-not (Test-Path -LiteralPath $staged -PathType Leaf)) {
            $temp = "$staged.part-$([Guid]::NewGuid().ToString('N'))"
            try {
                [IO.File]::Copy($file.FullName,$temp)
                if ((File-Sha $temp) -cne $hash) { throw 'Source copy changed.' }
                [IO.File]::Move($temp,$staged)
            } finally {
                if (Test-Path -LiteralPath $temp -PathType Leaf) { Remove-Item -LiteralPath $temp }
            }
        }
        if ((File-Sha $staged) -cne $hash) { throw 'Existing source copy changed.' }
        $state = Invoke-Ytr -Arguments ($common + @('--local-media',$name))
    }
    Assert-State $state
    return $state
}
function Export-Available($State) {
    Assert-State $State
    # Export is local-only but can extract new evidence PNGs with FFmpeg.
    # Do not create an empty export if no valid response was captured.
    $valid = @($State.chunks | Where-Object { $_.state -in @('COMPLETE','PARTIAL') })
    if ($valid.Count -eq 0) {
        Write-Host 'NO_VALID_RESPONSE: no new export created. Existing raw evidence preserved.'
        return $false
    }
    $result = Invoke-Ytr -Arguments @('extract-export',$script:Job,'--root',$script:RootPath)
    if ($result.job_id -cne $script:Job -or $result.status -notin @('MANUAL_EXPORT_REVIEW_REQUIRED','MANUAL_EXPORT_PARTIAL_OR_REVIEW_REQUIRED')) {
        throw 'Unexpected export result.'
    }
    if ([string]::IsNullOrWhiteSpace([string]$result.output_path)) { throw 'Export path missing.' }
    $path = [IO.Path]::GetFullPath([string]$result.output_path)
    $exports = [IO.Path]::GetFullPath((Join-Path (Join-Path (Join-Path $script:RootPath 'av-manual') $script:Job) 'exports'))
    $parent = [IO.Path]::GetDirectoryName($path)
    if (-not [string]::Equals($parent,$exports,[StringComparison]::OrdinalIgnoreCase) -or
        [IO.Path]::GetFileName($path) -cnotmatch '^[0-9a-f]{20}$' -or
        -not (Test-Path -LiteralPath (Join-Path $path 'manifest.json') -PathType Leaf) -or
        -not (Test-Path -LiteralPath (Join-Path $path 'report.md') -PathType Leaf) -or
        -not (Test-Path -LiteralPath (Join-Path $path 'quality.json') -PathType Leaf)) { throw 'Export path or required files invalid.' }
    Write-Host "EXPORT_STATUS: $($result.status)"
    Write-Host "OUTPUT: $path"
    Write-Host "REPORT: $(Join-Path $path 'report.md')"
    Write-Host "QUALITY: $(Join-Path $path 'quality.json')"
    if (-not $NoOpen) {
        try { Invoke-Item -LiteralPath $path | Out-Null }
        catch { Write-Warning 'Folder could not be opened automatically; use OUTPUT path.' }
    }
    return $true
}
function Main {
    $script:RootPath = [IO.Path]::GetFullPath($Root)
    $script:SourcePath = [IO.Path]::GetFullPath($SourceRoot)
    $repoPath = [IO.Path]::GetFullPath($Repo)
    $script:Python = Join-Path $repoPath '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $script:Python -PathType Leaf)) { throw 'Existing Python environment not found. Set -Repo.' }
    if (-not (Get-Command git -CommandType Application -ErrorAction SilentlyContinue)) { throw 'Existing Git is required.' }
    $inputVideo = $Video
    if (-not $inputVideo) { $inputVideo = Read-Host 'YouTube URL or local MP4 path (Enter to cancel)' }
    if ([string]::IsNullOrWhiteSpace($inputVideo)) { Write-Host 'CANCELLED'; return 0 }
    $inputVideo = $inputVideo.Trim().Trim('"')
    # Resolve relative local inputs against caller directory, before changing location.
    if ($inputVideo -notmatch '^https?://') { $inputVideo = (Get-Item -LiteralPath $inputVideo).FullName }
    Push-Location -LiteralPath $repoPath
    try {
        $head = (& git rev-parse HEAD)
        if ($LASTEXITCODE -ne 0) { throw 'Not a Git checkout.' }
        $dirty = @(& git status --porcelain)
        if ($LASTEXITCODE -ne 0 -or $dirty.Count -ne 0) { throw 'Repository must be clean; no reset or stash is performed.' }
        if ([string]$head -cne $Pin) {
            if (-not $CheckoutPin) {
                Write-Host "Expected executable: $Pin"
                if ((Read-Host 'Detach clean local checkout at frozen pin? Type CHECKOUT') -cne 'CHECKOUT') { Write-Host 'CANCELLED'; return 0 }
            }
            & git checkout --detach $Pin | Out-Host
            if ($LASTEXITCODE -ne 0) { throw 'Local pin checkout failed; no automatic fetch.' }
        }
        $head = (& git rev-parse HEAD)
        if ($LASTEXITCODE -ne 0 -or [string]$head -cne $Pin) { throw 'Executable pin mismatch.' }
        $treeNow = (& git rev-parse 'HEAD^{tree}')
        if ($LASTEXITCODE -ne 0 -or [string]$treeNow -cne $Tree) { throw 'Executable tree mismatch.' }
        $dirty = @(& git status --porcelain)
        if ($LASTEXITCODE -ne 0 -or $dirty.Count -ne 0) { throw 'Checkout is not clean.' }
        Write-Host 'YTR v3 | YTR-LEAN-FINAL-PATH-V1 | OCR OFF | AUTO RETRY OFF'
        $state = Prepare-Video $inputVideo
        if ($null -eq $state) { Write-Host 'CANCELLED'; return 0 }
        $script:Job = [string]$state.job_id
        Show-State $state
        if ($PrepareOnly) { Write-Host 'PREPARE_ONLY: no ACP, OCR or export.'; return 0 }
        # Never implicitly consume old research/trial pending chunks.
        if ($script:Job -cin $HistoricalJobs) {
            Write-Host 'HISTORICAL_JOB_HOLD: use original View for existing result; no live execution or export.'
            return 2
        }
        $rows = @($state.chunks)
        $review = @(Get-ReviewRows $state)
        $pending = @($rows | Where-Object { $_.state -eq 'MISSING' -and -not $_.acp_attempt_exists })
        $runStopped = $false
        if ($state.status -eq 'MANUAL_PAUSED' -or $review.Count -gt 0) {
            Write-Host 'REVIEW_REQUIRED: paused, unverified capture, invalid, uncertain attempt or format recovery. No new submissions.'
            $runStopped = $true
        } elseif ($pending.Count -gt 0) {
            # A verified partial or successful prefix requires a new explicit confirmation.
            $firstPending = [int]$pending[0].index
            if (@($rows | Where-Object { [int]$_.index -gt $firstPending -and $_.state -ne 'MISSING' }).Count -gt 0) {
                throw 'Non-contiguous completed prefix; review required, no submission.'
            }
            $count = $pending.Count
            if ($MaxChunks -gt 0) { $count = [Math]::Min($count,$MaxChunks) }
            $chosen = @($pending | Select-Object -First $count)
            foreach ($c in $chosen) { Assert-Chunk $c }
            $script:ApprovedIndices = @($chosen | ForEach-Object { [int]$_.index })
            $script:SendLimit = $chosen.Count
            if (-not (Get-Command agy -CommandType Application -ErrorAction SilentlyContinue)) { throw 'Existing native AGY is required on PATH.' }
            Write-Host "Pending chunks: $($pending.Count) | selected: $($script:ApprovedIndices -join ', ')"
            Write-Host "Maximum new program prompt attempts: $($script:SendLimit)"
            Write-Host 'Normally captured PARTIAL responses are preserved; only approved unattempted chunks may follow.'
            Write-Host 'Native ACP: Carbon / High requested; existing AGY subscription, extra paid credits OFF.'
            Write-Host 'The selected video clips and prompts will be transmitted to AGY. Provider internal usage is UNKNOWN.'
            Write-Host 'Confirm video access/transmission rights, subscription setting and selected submission limit.'
            if ((Read-Host 'Authorize this personal run? Type RUN') -cne 'RUN') { Write-Host 'CANCELLED: prepared only; no ACP or export.'; return 0 }
            foreach ($index in $script:ApprovedIndices) {
                try {
                    # Re-read on every selected chunk. Never skip a changed or blocked state.
                    $state = Get-State
                    if ($state.status -eq 'MANUAL_PAUSED' -or @(Get-ReviewRows $state).Count -gt 0) { throw 'Job requires review; no further submission.' }
                    $match = @($state.chunks | Where-Object { [int]$_.index -eq $index })
                    if ($match.Count -ne 1 -or $script:SendCalls -ge $script:SendLimit) { throw 'Approved chunk or limit mismatch.' }
                    Assert-Chunk $match[0]
                    Write-Host "RUN_CHUNK: $index ($($script:SendCalls + 1)/$($script:SendLimit))"
                    $script:SendCalls++  # counts CLI attempts, not provider usage or proven prompts
                    $state = Invoke-Ytr -Arguments @('extract-resume',$script:Job,'--root',$script:RootPath,'--source-root',$script:SourcePath,'--agy-auto','--chunk-index',[string]$index,'--max-chunks','1')
                    Assert-State $state
                    $done = @($state.chunks | Where-Object { [int]$_.index -eq $index })
                    if ($done.Count -ne 1 -or -not (Test-CapturedResponse $done[0])) {
                        Write-Host 'STOP_AFTER_REVIEW: no subsequent submissions.'
                        $runStopped = $true
                        break
                    }
                    if ($done[0].state -eq 'PARTIAL') {
                        Write-Host "CHUNK_PARTIAL_CAPTURED: $index (continue within approved limit; review required)"
                    } else {
                        Write-Host "CHUNK_COMPLETE: $index (response contract; not accuracy certification)"
                    }
                } catch {
                    Write-Warning "Submission sequence stopped: $($_.Exception.Message)"
                    $runStopped = $true
                    break
                }
            }
        }
        # Status is read-only; if unavailable, stop without an export or retry.
        $state = Get-State
        Show-State $state
        $exported = Export-Available $state
        $incomplete = @($state.chunks | Where-Object { $_.state -ne 'COMPLETE' -or $null -ne $_.format_recovery }).Count -gt 0
        Write-Host "NEW_CLI_ATTEMPTS_THIS_RUN: $script:SendCalls / $script:SendLimit"
        Write-Host 'PROVIDER_USAGE: UNKNOWN | OCR: NOT INVOKED'
        if ($exported -and @($state.chunks | Where-Object { $_.state -notin @('COMPLETE','PARTIAL') }).Count -eq 0) {
            Write-Host 'FULL_VIDEO_PROCESSED: all chunks have valid responses; content accuracy not certified.'
        }
        if ($runStopped -or $incomplete -or -not $exported) {
            Write-Host 'PERSONAL_OPERATION_REVIEW_REQUIRED: no automatic retry.'
            return 2
        }
        Write-Host 'PERSONAL_OPERATION_EXPORTED: all chunks report COMPLETE; accuracy not certified.'
        return 0
    } finally { Pop-Location }
}
try {
    $exitCode = Main
    exit $exitCode
} catch {
    Write-Host "OPERATION_STOPPED: $($_.Exception.Message)"
    if ($script:Job) { Write-Host "Job: $script:Job" }
    Write-Host "NEW_CLI_ATTEMPTS_THIS_RUN: $script:SendCalls / $script:SendLimit"
    Write-Host 'No automatic retry. Inspect existing results before any new execution.'
    exit 1
}
```
<!-- END YTR_LEAN_FINAL_CI429_PS1 -->
