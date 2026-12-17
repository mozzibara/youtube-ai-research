# YouTube AI Research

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
