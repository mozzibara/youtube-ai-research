# YouTube AI Research


## Optional low-memory VPS profile (candidate; actual target not yet accepted)

YTR-LOW-MEMORY-PROFILE-V1 / MEDIA_RETENTION_EXPORT_ONLY_V1.
For a fresh Ubuntu 24.04 amd64 VPS with >=2 vCPU, >=1.5 GiB OS-visible
RAM, nominal 4 GiB swap, cgroup v2 and >=20 GiB free disk. These are
admission candidates, not load-tested minima. Existing services must
be separately reviewed; do not wipe or overwrite the existing VPS.
Use the new exact accepted Main commit/tree/CI only after independent
acceptance. Add `--low-memory` to `--plan` and `--install`; later
phases use the recorded profile. The standard path remains CI429.
Low-memory engine is an independent worktree of the same accepted
Web commit, recorded in root-owned config and approved plans.

Two low-memory profiles exist. New installs and `--upgrade` use
`low_memory_v2`: 1080p max, 1024 MiB source limit (2048 MiB at most, only
after `--measure` on the target), up to 1800 s in up to 6 sequential chunks,
one attempt per chunk. Installed `low_memory_v1` hosts keep 512 MiB, one
chunk and 300 s until upgraded. Both: one worker, no OCR/ASR.
Except on `low_memory_v1`, the Web UI also accepts an MP4 file as a
supplementary input; it is never used automatically when a URL fails.
FFmpeg decoder/encoder/filter threads 1/2/1 for preparation only.
Existing frame extraction options, AGY prompts, media/wire caps and
quality settings preserved. Ordinary export writes immutable artifacts
one at a time and seals manifest last. No re-encoding quality downgrade.
Current headroom admission: >=256 MiB MemAvailable and >=1 GiB free
swap, provisional conservative guards, not proof of sufficient RAM.
Keep 20 GiB disk floor; 40 GB disk may still be insufficient after
install or accumulated outputs. Do not weaken guards automatically.

After DB result commitment and exact ZIP/manifest/capture validation,
remove only direct newly acquired source.mp4 (or the uploaded MP4 copy) and
newly generated chunk MP4 files for this profile, with immutable
ownership/intent/outcome. Every planned chunk must have been captured.
Do not retire historical/shared/linked/external files or on incomplete
export, uncertain capture, frame extraction failure or tamper.
No retry of interrupted retirement. Export, ZIP, PNG, raw response,
job/receipt/ledger and quota records remain. Existing verified output
can be served with no MP4; ASR, new frame extraction or source byte
revalidation after retirement is unavailable. Preserve original video
on the owner PC separately if later needed. No automatic result deletion.

Before first live activation: use private copies of existing source,
chunk and response evidence; compare standard vs streamed ordinary
export on identical chunk/response (all registered bytes), compare
bounded low-thread encode vs ordinary encode for dimensions/audio/
duration/playback/visual quality, measure each full subprocess group
with cgroup v2 memory.current/peak/swap.current/events, MemAvailable,
vmstat and elapsed time. Do not run AGY/OCR/ASR. Record actual target
evidence separately; the launcher requires explicit operator attestation
of this test, not a fabricated measurement. Its --status observes
live service cgroups; --accept requires the same Worker invocation,
zero OOM events, measured memory peak and successful retirement.
No arbitrary MemoryMax or automatic resource/quality downgrade.
A separate owner approval limits first live acceptance to one video
and one AGY program attempt. Actual VPS compatibility remains unverified.

---

## Ubuntu VPS public-domain deployment candidate

Owner-only HTTPS access, no Tailscale required. This extension preserves
the CI429 engine and CI456 Web baseline. Do not deploy until the new
public-domain PR has independently passed both platforms and been merged.
The following commands are an operating contract, not live authorization.

Use a **fresh Ubuntu 24.04 amd64 systemd VPS** with at least 4 GB class
RAM, 2 vCPU (4 recommended), 100 GB class persistent disk and sufficient
working space. Provider firewall: SSH limited to administrator, TCP
80/443 for Caddy, no public backend port. DNS A must point at its real
public IPv4; remove unverified AAAA. No SSH/firewall reset is performed.
Use an administrator-owned clean checkout of the exact accepted Web
commit and tree, not arbitrary Main or an unaccepted PR. Example:

```bash
bash scripts/install-ytr-vps.sh --plan --domain ytr.example.com
sudo bash scripts/install-ytr-vps.sh --install --domain ytr.example.com \
  --web-pin "$ACCEPTED_WEB_COMMIT" --web-tree "$ACCEPTED_WEB_TREE" \
  --ci-run "$ACCEPTED_CI_RUN_ID"
```

The launcher validates the successful CI tree through the public GitHub
API and asks for explicit owner confirmation. Root owns deployed code;
engine and Web venvs are separate. No OCR/ASR installation.
Fresh-install partial failures are preserved and require manual review;
no overwrite or forced reinstall. Use root-owned checkout or explicitly
prepare a trusted Git checkout that root can read without global unsafe
safe.directory changes. Service users have exact repo-scoped Git trust.

Obtain the official AGY and Deno installers, review their content and
calculate SHA-256. The launcher independently downloads and verifies
the exact reviewed bytes before executing as non-root ytr, not root.
Hashes are operator inputs, not invented upstream signatures.

```bash
curl -fsSL https://antigravity.google/cli/install.sh -o agy-install.sh
curl -fsSL https://deno.land/install.sh -o deno-install.sh
sha256sum agy-install.sh deno-install.sh
sudo bash scripts/install-ytr-vps.sh --login \
  --agy-installer-sha "$REVIEWED_AGY_SHA256" \
  --deno-installer-sha "$REVIEWED_DENO_SHA256"
sudo bash scripts/install-ytr-vps.sh --configure-domain --public-ip "$VPS_IPV4"
```

Google headless OAuth is interactive; select existing subscription and
never paste credentials into logs. Save generated Web password in a
password manager. Caddy handles TLS and owner Basic Auth, disables
admin API, overwrites identity and proxy secret, and strips Authorization
and legacy Tailscale headers. Uvicorn accepts only a restricted systemd
Unix socket and a private proxy secret. Fail2ban controls repeated 401
responses; existing SSH settings are untouched, and no new SSH jail
is enabled. No public proxy/worker starts during base installation.
Domain configuration validates Caddy and jail before starting proxy.
Failed configuration or login is not automatically replayed.

Copy a previously authorized existing ordinary job directory (at least
job.json and complete registered exports) through private SSH transfer
to /srv/ytr/data/local/av-manual/<job-id>, ensuring the ytr service user
owns/readably accesses its private files. Do not upload it to Git.
Use an existing export whose ZIP is at least 100,000,000 bytes.

```bash
sudo bash scripts/install-ytr-vps.sh --verify --reuse-job "$EXISTING_JOB_ID"
sudo bash scripts/install-ytr-vps.sh --activate \
  --quota-group "$VERIFIED_CARBON_QUOTA_GROUP" --video-id "$NEW_VIDEO_ID"
```

Verification checks HTTPS/auth/spoof/CSRF/socket, actual quota envelope,
login abuse filter, existing ZIP SHA-256 and service restart. PC/mobile
external reachability, cloud firewall, account mapping, paid credits OFF,
ordinary permissions and Linux AGY compatibility require owner checks.
The first activation admits only one specified video, one chunk and up
to 300 seconds (`--max-chunks` allows up to 6 with `low_memory_v2`); use Web UI to explicitly authorize download then approve
exact prepared AGY plan. No automatic inference from the launcher.
After verifying the result and all 15 operational conditions:

```bash
sudo bash scripts/install-ytr-vps.sh --accept
sudo bash scripts/install-ytr-vps.sh --activate --production \
  --quota-group "$VERIFIED_CARBON_QUOTA_GROUP"
sudo bash scripts/install-ytr-vps.sh --status
```

Normal operation requires separate explicit consent. No automatic
model retry. Reports under /srv/ytr/acceptance are private; --resume
only verifies the base state and identifies next phase, not a provider
attempt. --backup requires stopped worker, stops ingress and creates
a private archive of data/config/reports; credential HOME and TLS keys
are excluded. Restart explicitly after reviewing backup. Backups contain
sensitive private config; never export publicly. No automatic deletion.
Actual VPS deployment and Linux native AGY are unverified until target
Gate 0 and bounded operational acceptance.

---


## Optional Web V1 development candidate (not deployed)

The integrated Web service lives in `ytresearch/web/` in this same repository.
The existing extraction engine and CI429/CI445 historical execution pins remain
unchanged. Gate 0 Windows reference usage JSON was observed; target HomeLab
host/worker, account-to-model mapping, credits-off setting and Tailscale
reachability remain unaccepted. Do not start the real worker or submit any
new job until separate operating acceptance. Example config keeps every
execution gate OFF. No public hosting.

Windows selection plan (no installation):

```powershell
.\scripts\install-ytr.ps1 -PlanOnly
.\scripts\install-ytr.ps1 -Web -PlanOnly
.\scripts\install-ytr.ps1 -Web -ASR -OCR -PlanOnly
```

After separate installation approval, remove PlanOnly and confirm INSTALL.
Base is always selected; Web/ASR/OCR are independent opt-ins. Base .venv
is reused or created; Web is isolated under LOCALAPPDATA/YTR-Runtimes/web.
ASR requires the exact previously distributed preparation script in Downloads
(or -AsrPrepareScript), SHA-256
3c1e4d471b94d2caed6e1a4ac847fd9649e348646106e9530f8aae730c3eae8b.
Its explicit model preparation can perform a local model-load compatibility
check but no transcription. OCR requires -OcrAssetsRoot and -OcrWheelhouse
with the verified original R01 files and locked wheels; it reconstructs
an isolated Windows Python 3.12.10 runtime, never downloads substitute
models. Missing optional material is a blocked profile, not a claim of
success. No optional dependency or service is started by base installation.
Actual fresh-PC installation has not yet been tested.

After Gate 0 and separate owner acceptance: use one Git clone and an
independent detached worktree of the CI429 pin as the engine. Set private
absolute paths and verified owner/origin in a copy of config/web.example.toml
outside all Git worktrees; create the private data/local/source/archives
directories and keep them out of Git. Use the existing base interpreter for
the engine, the optional Web interpreter for the server. Future process
entrypoints (not deployment authorization):
`python -m uvicorn ytresearch.web.app:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers`
and `python -m ytresearch.web.worker` with YTR_WEB_CONFIG set. The worker
refuses to start while Gate 0 and operation attestations are false.
Require Tailscale Serve owner identity and actual PC/mobile reachability;
do not expose port 8000 publicly. No concurrent CLI/Web operation against
the same runtime roots or provider account. Never switch a running Web
checkout to a historical launcher pin.

The dashboard, history and job-detail views support bounded explicit
approval, quota snapshots, verified ZIP download and text previews.
An uncertain interrupted/dispatch attempt creates a review-required global
hold; no automatic reset/replay. Quota display is observed account-level
remaining fraction; missing reset or unverified comparison is UNKNOWN.
Actual per-job provider consumption, internal model calls and content
accuracy are not inferred. Web V1 OCR/ASR execution is OFF.

---
## 최종 사용자 운영 매뉴얼 V1.1 — 2026-12-23 KST

이 절은 아래의 과거 운영 안내보다 우선한다. 기존 안내, Launcher 원문 및
개발 이력은 삭제하지 않는다. 현재 제품은 **개인용 부분 추출 운영 인수 완료 /
기능 개발 동결 / 실제 원문 정확도 미검증 / Release HOLD** 상태다.
기존 v0.1.0 Preview Release와 자산은 유지한다.

### 1. 운영 구조 및 기준선

YouTube URL 또는 로컬 MP4 → 원본 확보·Chunk 준비 → AGY ACP 시청각 추출
→ 기본 Export → quality.json / timeline.json 검토 → 필요한 경우에만 적격
신규 Job의 로컬 ASR 보완 → 기존 자료와 별도 Export 보존·연구 활용.

| 용도 | 고정 운영 도구 |
|---|---|
| 일반 다운로드·준비·AGY·Export | `ytr-personal-final-ci429.ps1` |
| 선택적 ASR 최초 환경 준비 | `ytr-ci438-asr-prepare-v3.ps1` (별도 보관 파일) |
| 적격 신규 Job ASR / 일반 Evidence 재사용 | CI445 소스의 `extract-export` CLI |
| 역사적 실패 복구 | CI441 복구 스크립트: 소비된 슬롯, 재실행 금지 |
| 역사적 V2→V3 캐시 재평가 | CI445 캐시 스크립트: 기존 특정 Job 전용, 완료 |

- 일반 Pin: `aacff41b1383ab7e87249fefcc03006ac9e3d407`, Tree: `d717de79df5bbc67c11fff640dbf3eb6c02f27d3`.
- ASR Pin: `a97cf96212dcb8e9f4a142a479193ee5ecdbe6e7`, Tree: `06e3ab50a65f81d2f1936777f03b4941584f7ed7`.
- ASR 공식 인수 Commit: `a964d11881e18cfa8ad1e0961573205c4e0a843c`.
- 개발 종료 기록: `b4513b5ee4eb864f246325961da4b7ea1c366d9c`.
- CI445: Windows 980/980, Ubuntu 970 PASS + Windows 전용 10 Skip, 공개 소스 검사 202개/위반 0.

일반 Launcher를 CI445로 교체한 것은 아니다. 두 실행 기준선을 각각 유지한다.
ASR은 일반 Launcher에 자동 연결되지 않으며 OCR은 기본 OFF다. 이 문서는
신규 AGY/ASR 실행 승인, 재시도 승인 또는 새 Release 승인이 아니다.

### 2. 새 Windows PC에 설치 (최초 1회)

먼저 Git, CPython 3.12 x64, FFmpeg/FFprobe(libx264/AAC 지원), native
[Antigravity CLI](https://github.com/google-antigravity/antigravity-cli/releases)
(기존 계약 1.5.27 이상, 관측 버전 1.6.0)를 공식 배포 경로로 설치하고 PATH에
추가한다. AGY 정상 로그인, Carbon/High 선택 가능 여부, 기존 구독 및 추가
유료 크레딧 OFF를 확인한다. 공급자 내부 사용량은 UNKNOWN이다.
[Git](https://git-scm.com/downloads/win), [Python](https://www.python.org/downloads/windows/),
[FFmpeg](https://ffmpeg.org/download.html)의 공식 설치 안내를 참고한다.

아래는 프로젝트 설치 명령 전체이다. 기존 저장소가 없는 PC에서만 실행한다.
관리자 권한이나 시스템 실행 정책 변경은 필요하지 않다. `-Repo` 경로를
바꾸면 이후 모든 명령에도 같은 경로를 사용한다.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $Repo = 'C:\kmj-ai-agent\YouTube-AI-Research-Public'
    $Pin = 'aacff41b1383ab7e87249fefcc03006ac9e3d407'
    $Tree = 'd717de79df5bbc67c11fff640dbf3eb6c02f27d3'
    Get-Command git, py, ffmpeg, ffprobe, agy -ErrorAction Stop | Out-Null
    & py -3.12 -c "import struct; assert struct.calcsize('P') == 8"
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.12 x64 required' }
    if (Test-Path -LiteralPath $Repo) { throw 'Existing repo: reuse, do not overwrite' }
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $Repo) | Out-Null
    git clone https://github.com/mozzibara/youtube-ai-research.git $Repo
    if ($LASTEXITCODE -ne 0) { throw 'Clone failed' }
    git -C $Repo checkout --detach $Pin
    if ($LASTEXITCODE -ne 0) { throw 'Checkout failed' }
    $head = & git -C $Repo rev-parse HEAD
    if ($LASTEXITCODE -ne 0 -or $head -cne $Pin) { throw 'Pin mismatch' }
    $actualTree = & git -C $Repo rev-parse 'HEAD^{tree}'
    if ($LASTEXITCODE -ne 0 -or $actualTree -cne $Tree) { throw 'Tree mismatch' }
    py -3.12 -m venv (Join-Path $Repo '.venv')
    if ($LASTEXITCODE -ne 0) { throw 'venv failed' }
    $Python = Join-Path $Repo '.venv\Scripts\python.exe'
    & $Python -m pip install -r (Join-Path $Repo 'requirements-multimodal.txt')
    if ($LASTEXITCODE -ne 0) { throw 'Install failed' }
    & $Python -m pip check
    if ($LASTEXITCODE -ne 0) { throw 'Dependency check failed' }
    & $Python -c "import av, PIL, yt_dlp; print('Media dependencies OK')"
    if ($LASTEXITCODE -ne 0) { throw 'Import failed' }
    ffmpeg -version
    ffprobe -version
    agy --version
    ffmpeg -hide_banner -encoders
    Write-Host 'PROJECT_INSTALL_COMPLETE: verify libx264 and AAC encoders above'
}
```

의존성 파일의 버전 범위 때문에 새 환경은 과거 PC와 바이트 단위로 동일하지
않을 수 있다. 전체 CI, PaddleOCR, CUDA, cuDNN, 개발용 requirements는 일상
운영에 필요하지 않다. 기존 PC는 설치를 반복하지 말고 기존 .venv를 재사용한다.
ASR이 필요하지 않다면 별도 모델 설치도 불필요하다.

### 3. 일반 Launcher 원본 복원 및 무결성 확인

아래 명령은 보존된 README 원문의 ASCII/LF 스크립트만 복원한다.
네트워크는 Git 소스 확보용이며 영상 다운로드나 AGY 실행은 하지 않는다.
이미 동일한 Launcher가 있으면 그대로 유지한다.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $Repo = 'C:\kmj-ai-agent\YouTube-AI-Research-Public'
    $Doc = 'b4513b5ee4eb864f246325961da4b7ea1c366d9c'
    $Out = Join-Path $HOME 'Downloads\ytr-personal-final-ci429.ps1'
    $Expected = '58ddb0eea7ca47e0acd2612529bc65c591f453e3d4e0b24d3c72cbcd069de3c8'
    git -C $Repo fetch origin main
    if ($LASTEXITCODE -ne 0) { throw 'Git fetch failed' }
    $lines = @(& git -C $Repo show ($Doc + ':README.md'))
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
    if ($bytes.Length -ne 17920 -or $actual -cne $Expected) {
        throw 'Launcher integrity mismatch'
    }
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $Out) | Out-Null
    if (-not (Test-Path -LiteralPath $Out)) { [IO.File]::WriteAllBytes($Out,$bytes) }
    if ((Get-FileHash -LiteralPath $Out -Algorithm SHA256).Hash.ToLowerInvariant() -cne $Expected) {
        throw 'Existing launcher differs; preserve it'
    }
    Write-Host "LAUNCHER_RESTORE_VERIFIED: $Out"
}
```

검증된 파일에만 호스트 정책이 허용하는 경우 Unblock-File을 사용한다.
실행 정책은 RemoteSigned를 프로세스 범위에서 적용하며 시스템 정책을 변경하지 않는다.

### 4. 일상 영상 처리

**준비만:**

```powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File "$HOME\Downloads\ytr-personal-final-ci429.ps1" -PrepareOnly
```

YouTube URL 또는 로컬 MP4 경로를 입력한다. 새 다운로드만 확인 후 YES.
동일 원본 재사용은 같은 URL과 저장 Root를 유지한다. 예상하지 않은 다운로드
요청은 거절한다. PrepareOnly는 다운로드/분할/인코딩이 가능하지만 AGY,
OCR 및 Export는 실행하지 않는다. 기본 청크 길이는 최대 약 300초, 신규
다운로드 선택 상한 1080p, 미디어 14,800,000 bytes, 요청 20,000,000 bytes.
기존 원본 고해상도 영수증은 유지하며 1080p가 항상 확보되는 것은 아니다.

**AGY 추출 및 Export:**

```powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File "$HOME\Downloads\ytr-personal-final-ci429.ps1" -MaxChunks 1
```

처음 처리하는 영상은 신규 시도 상한 1개를 권장한다. 동일 URL 또는 MP4를
입력하고 Job ID, 청크 번호, 전송 권한, 구독 설정 및 최대 실행 수를 확인한
경우에만 RUN을 입력한다. 별도 승인한 범위 내에서 정상 Capture된 PARTIAL
다음의 미시도 청크를 처리할 수 있다. 이미 시도한 청크는 재전송하지 않는다.
기본 Export는 대표 PNG를 추출할 수 있다.

| 옵션 | 동작 |
|---|---|
| -Video | URL 또는 MP4 경로 직접 지정 |
| -MaxChunks N | 신규 청크 시도 상한 (0은 전체 적격 청크) |
| -PrepareOnly | 준비까지만 수행 |
| -NoOpen | 결과 폴더 자동 열기 생략 |
| -Repo | 기존 Git 경로 |
| -Root / -SourceRoot | 결과 / 원본 저장 위치 |
| -CheckoutPin | 깨끗한 Checkout을 고정 Pin으로 전환할 것을 명시 |

Checkout이 Pin과 다르면 깨끗한 경우만 CHECKOUT을 입력한다. reset/stash,
자동 fetch, 자동 재시도, 대체 모델 호출은 하지 않는다.
FULL_VIDEO_PROCESSED는 모든 청크에서 유효 응답이 있다는 의미이며 정확도
보장이 아니다. PERSONAL_OPERATION_REVIEW_REQUIRED(종료 2)도 유효한
PARTIAL Export를 포함할 수 있다. OPERATION_STOPPED(종료 1)는 중단으로
기존 증거를 보존한다. HISTORICAL_JOB_HOLD는 이전 실험 Job의 실행 금지다.

**읽기 전용 상태 확인:**

```powershell
$Repo = 'C:\kmj-ai-agent\YouTube-AI-Research-Public'
$Python = Join-Path $Repo '.venv\Scripts\python.exe'
$Root = Join-Path $env:LOCALAPPDATA 'YTR-Local'
$Job = Read-Host 'Job ID (64 hex characters)'
if ($Job -cnotmatch '^[0-9a-f]{64}$') { throw 'Invalid Job ID' }
Push-Location -LiteralPath $Repo
try {
    & $Python -B -m ytresearch extract-status $Job --root $Root
    if ($LASTEXITCODE -ne 0) { throw 'Status check failed' }
} finally { Pop-Location }
```

### 5. 선택적 로컬 ASR

AGY 음성 MISSING이 없거나 충분하면 ASR을 실행하지 않는다. ASR은 화면 누락,
표/차트 오류 또는 기존 AGY 텍스트의 오인식 정정 기능이 아니다.

적용 조건: 별도 승인된 신규 Job, 정상 ACP Capture된 단일 PARTIAL Chunk,
원본 MP4와 Chunk 크기·SHA-256 동일, 영상·음성 시작 오프셋 0, 길이 300초
이하, 내장 음성, 음성 길이 차이 1000ms 이하, 봉인된 기본 Export, 실제
MISSING 음성 구간. 재인코딩된 Chunk, 여러 Chunk, 이미 소비된 ASR 슬롯,
부적격 원본에는 실행하지 않는다. 제품 검증 함수가 최종 적격성을 판단한다.

**최초 ASR 환경 준비 (선택 사항):** 기존에 별도 배포된
`ytr-ci438-asr-prepare-v3.ps1`을 새 PC의 Downloads에 복사한다.
이 파일은 일반 설치에 포함된 Git 추적 파일이나 Release 자산이 아니다.
ASR 환경이 없는 경우에만 실행하며 파일이 없으면 기존 배포본을 확보하기
전까지 일반 AGY 운영만 사용한다. 기존 설치는 덮어쓰지 않는다.

```powershell
$Repo = 'C:\kmj-ai-agent\YouTube-AI-Research-Public'
$Script = Join-Path $HOME 'Downloads\ytr-ci438-asr-prepare-v3.ps1'
$Expected = '3c1e4d471b94d2caed6e1a4ac847fd9649e348646106e9530f8aae730c3eae8b'
if ((Get-FileHash -LiteralPath $Script -Algorithm SHA256).Hash.ToLowerInvariant() -cne $Expected) {
    throw 'ASR preparation script integrity mismatch'
}
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File $Script -Repo $Repo
```

PREPARE와 INSTALL 승인 필요. 설치 RAM 16GiB, 가용 RAM 4GiB, 여유 디스크
10GiB의 준비 기준은 절대 최소 추론 사양이 아니다. 독립 venv 및 고정
`Systran/faster-whisper-large-v3` Revision
`edaa852ec7e145841d8ffdb056a99866b5f0a478`(약 3.09GB)를 준비한다.
CPU INT8, 128 Mel, 16kHz mono, beam 5, temperature 0, 번역·VAD·word timestamp
없음. 모델 파일 5개 및 ytr-asr-model.json, prepared.json, 런타임 Lock을
보존한다. -InspectOnly는 환경 검사, -VerifyOnly는 모델 로딩 검증 포함.
환경 준비에는 실제 음성 인식이 없다.

**신규 적격 Job 전용 ASR 사전검사 및 실행 예시:**

기존 준비 환경을 재사용한다. 아래 명령은 역사적 실험 Job의 재실행이나
자동 복구에 사용하지 않는다. 최초 한 번만 CI445 별도 Worktree를 확보한다.

```powershell
$ErrorActionPreference = 'Stop'
$Repo = 'C:\kmj-ai-agent\YouTube-AI-Research-Public'
$Asr = Join-Path $env:LOCALAPPDATA 'YTR-ASR'
$Code = Join-Path $Asr 'cache-code'
$Python = Join-Path $Asr 'venv\Scripts\python.exe'
$Model = Join-Path $Asr 'models\large-v3'
$Root = Join-Path $env:LOCALAPPDATA 'YTR-Local'
$Source = Join-Path $env:LOCALAPPDATA 'YTR-Source'
$Pin = 'a97cf96212dcb8e9f4a142a479193ee5ecdbe6e7'
$Tree = '06e3ab50a65f81d2f1936777f03b4941584f7ed7'
foreach ($Path in @($Python,$Model,(Join-Path $Asr 'prepared.json'))) {
    if (-not (Test-Path -LiteralPath $Path)) { throw 'Prepared ASR environment required' }
}
git -C $Repo fetch origin main
if ($LASTEXITCODE -ne 0) { throw 'Fetch failed' }
if (-not (Test-Path -LiteralPath $Code)) {
    git -C $Repo worktree add --detach $Code $Pin
    if ($LASTEXITCODE -ne 0) { throw 'Worktree creation failed' }
}
$head = & git -C $Code rev-parse HEAD
if ($LASTEXITCODE -ne 0 -or $head -cne $Pin) { throw 'ASR pin mismatch' }
$treeNow = & git -C $Code rev-parse 'HEAD^{tree}'
if ($LASTEXITCODE -ne 0 -or $treeNow -cne $Tree) { throw 'ASR tree mismatch' }
$dirty = @(& git -C $Code status --porcelain --untracked-files=all)
if ($LASTEXITCODE -ne 0 -or $dirty.Count) { throw 'ASR checkout dirty' }
& $Python -m pip check
if ($LASTEXITCODE -ne 0) { throw 'Dependency check failed' }
$Job = Read-Host 'New separately approved Job ID (64 hex characters)'
if ($Job -cnotmatch '^[0-9a-f]{64}$') { throw 'Invalid Job ID' }
$Base = Join-Path $Root "av-manual\$Job"
foreach ($slot in @('local-asr','local-asr-recovery-v1')) {
    if (Test-Path -LiteralPath (Join-Path $Base $slot)) { throw 'Existing ASR slot: no replay' }
}
$Preflight = @'
import json, sys
from pathlib import Path
code, root, source, model = map(Path, sys.argv[1:5])
key = sys.argv[5]
sys.path.insert(0, str(code))
from ytresearch import av_product as p, av_source as s, av_bundle as f, av_speech as m
root, base, job, chunks = p.manual_load(root, key)
s.recheck(source, job["source"])
ctx = f.local_asr_base(root, base, key, job, p.manual_results(root, chunks))
manifest = m.local_asr_model(model)
print(json.dumps({"status":"ASR_INPUT_PREFLIGHT_PASS",
 "binding":ctx["binding"], "model_manifest_sha256":manifest["manifest_sha256"],
 "original_missing_ms":sum(r["end_ms"]-r["start_ms"] for r in ctx["speech"] if r["state"]=="MISSING")}, indent=2))
'@
$Preflight | & $Python -I -B -X utf8 - $Code $Root $Source $Model $Job
if ($LASTEXITCODE -ne 0) { throw 'ASR preflight failed; do not infer' }
```

사전검사는 모델 파일 무결성과 원본/기본 Export를 확인하며 추론하지 않는다.
원본 메타데이터 확인용 로컬 probe는 수행할 수 있다. 위 변수를 유지한 같은
PowerShell 세션에서 사전검사가 성공했고, 별도 실행 승인까지 받은 경우만
다음 명령을 실행한다. 실제 추론 1회가 포함된다.

```powershell
if ((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB -lt 4) {
    throw 'Available RAM below 4 GiB'
}
foreach ($slot in @('local-asr','local-asr-recovery-v1')) {
    if (Test-Path -LiteralPath (Join-Path $Base $slot)) { throw 'Existing ASR slot: no replay' }
}
if ((Read-Host 'Separately approved new job only. Type RUN-ASR-ONCE') -cne 'RUN-ASR-ONCE') {
    throw 'Cancelled: no inference'
}
$old = @{}
foreach ($n in @('HF_HUB_OFFLINE','TRANSFORMERS_OFFLINE','HF_HUB_DISABLE_TELEMETRY')) {
    $old[$n] = [Environment]::GetEnvironmentVariable($n,'Process')
    [Environment]::SetEnvironmentVariable($n,'1','Process')
}
Push-Location -LiteralPath $Code
try {
    & $Python -B -m ytresearch extract-export $Job --root $Root --source-root $Source --local-asr-model-dir $Model
    if ($LASTEXITCODE -ne 0) { throw 'ASR stopped; preserve attempt, no retry' }
} finally {
    Pop-Location
    foreach ($n in $old.Keys) { [Environment]::SetEnvironmentVariable($n,$old[$n],'Process') }
}
```

일반 신규 ASR은 V2 Evidence를 생성하며 다른 영상에서의 실제 end-to-end
성공은 인증되지 않았다. 기존 발화와 화면을 보존하고 MISSING에만 후보를
투영한다. 정확도 및 시간축 실제 충실도는 별도 검토 대상이다.
기존 일반 봉인 Evidence(실패 원장 없음)는 위 경로/Pin/Tree 확인 후
`--local-asr-evidence <exact SHA-256>`를 모델 디렉터리 옵션 대신 지정하여
`extract-export`를 사용한다. 신규 슬롯 부재 검사는 캐시 재사용에는 적용하지
않는다. 모델 로드·추론 없이 기존 증거를 사용한다. V2→V3 역사적 복구
재평가는 정확한 최초 실패 링크를 요구하는 별도 API 계약이며 일반 CLI
옵션이 아니다. 이미 완료된 역사적 Job을 위해 다시 추론하지 않는다.

### 6. 결과 파일 및 저장 위치

원본은 `%LOCALAPPDATA%\YTR-Source`, Job과 결과는
`%LOCALAPPDATA%\YTR-Local\av-manual\<64자리 Job ID>\exports\<20자리 Export ID>`.
ASR 환경은 `%LOCALAPPDATA%\YTR-ASR`의 venv, 모델 및 별도 Worktree이다.
job.json, chunks.json, media, incoming, acp, local-asr 및 복구 원장을 삭제하지
않는다. 기존 Job ID를 바꾸어 재시도 제한을 우회하지 않는다.

| 결과 파일 | 활용 |
|---|---|
| quality.json | 먼저 확인: 상태, 누락, 품질 제한 |
| timeline.json | 음성·시각 이벤트와 시간 근거 |
| report.md / transcript.txt | 읽기용 통합 결과 / 음성 후보 |
| structure.json / visual-index.json | 구조화된 화면 / 이미지 링크 |
| images/ | 대표 화면 PNG |
| responses/ | AGY 원문 응답 |
| slide/code/terminal/formula/table/chart/diagram 관련 JSON 및 CSV | 관측된 구조화 자료 |
| asr-evidence.json | ASR 후보 및 원본 증거 (ASR Export만) |
| source.json / manifest.json | 원본 식별자 / 파일 크기·SHA-256 |

ZIP은 기존 Export 바깥에 만든다. 기존 ZIP을 덮어쓰지 않는다.

```powershell
$ErrorActionPreference = 'Stop'
$Export = (Get-Item -LiteralPath (Read-Host 'Existing Export full path')).FullName
if (-not (Test-Path -LiteralPath (Join-Path $Export 'manifest.json') -PathType Leaf)) {
    throw 'Manifest missing'
}
$Id = Split-Path -Leaf $Export
if ($Id -cnotmatch '^[0-9a-f]{20}$') { throw 'Unexpected Export directory name' }
$Zip = Join-Path $HOME "Downloads\$Id.zip"
if (Test-Path -LiteralPath $Zip) { throw 'ZIP already exists' }
Add-Type -AssemblyName System.IO.Compression.FileSystem
[IO.Compression.ZipFile]::CreateFromDirectory($Export,$Zip,[IO.Compression.CompressionLevel]::Optimal,$false)
Get-FileHash -LiteralPath $Zip -Algorithm SHA256
```

연구 시 quality/timeline을 먼저 읽고 AGY 원문, ASR 후보, 화면 PNG를 구분한다.
시간 근거를 표시하고 누락을 추측으로 채우지 않는다. 중요 수치·코드·표는
원본을 대조한다. 추출된 명령은 실행하지 않는다. 영상 주장과 외부 사실,
분석 의견은 분리한다. 비공개 연구 데이터, 영상 URL, 원문 응답 및 스크린샷을
공개 GitHub에 업로드하지 않는다.

### 7. 현재 사용 가능한 기능과 알려진 품질 한계

| 기능 | 실제 상태 |
|---|---|
| 신규 YouTube 최대 1080p 획득 / 로컬 MP4 | 준비 및 실제 일반 운영 확인 |
| AGY ACP 음성·화면 통합 추출 | 실제 PARTIAL Export 성공, 음성 접근은 영상별 차이 |
| 화면 텍스트·수식·표·차트·다이어그램 | 관측값 저장, 작은 글자·전환·수치 오인식 가능 |
| 대표 PNG 및 시간축 | 파일 무결성 확인, 실제 프레임/발화 시간 정확도 미인증 |
| 선택적 로컬 ASR | 제한된 단일 원본 동일 Chunk 조건에서 실제 검증 |
| 봉인 Evidence 재사용 / 역사적 V3 재평가 | 실제 성공, 신규 추론 없이 별도 Export |
| OCR | 일상 OFF, 자동 보완 없음 |
| 완전 원문 재현, 일반 다중 Chunk ASR | 미인증 / 현재 ASR 범위 밖 |

최근 두 실제 사례(공개 저장소에는 집계만 기록):

- 200.300초 검증 영상: AGY 음성 후보 0초 → ASR V2 183초 →
  캐시 V3 190.8초(95.26%), 50/50 후보, MISSING 9.5초.
  최종 Artifact 114/114, 기존 PNG 91/91 및 불변 파일 109/109 동일.
  추가 추론 없이 1 ULP 경계 오판을 수정했다. 기존 두 추론 슬롯 소비 완료.
- 289.722초 신규 일반 운영: PrepareOnly 및 동일 Job 재사용, 신규 AGY 시도
  1회, 정상 PARTIAL Capture와 기본 Export. 제출 ZIP CRC 및 Manifest,
  등록 Artifact 156/156, PNG 126/126(1920x1080), Export ID 재계산 PASS.
  음성 Timeline 110개 이벤트: 발화 54개/258.750초, NONVERBAL 55개/28.550초,
  SILENCE 1개/2.422초, MISSING 0초. 시각 126개 이벤트/270.822초(93.48%),
  미관측 47개/18.900초. 수식 3개, 표 10개, 차트 2개, 다이어그램 14개 이벤트.
  원본 MP4/ACP 로컬 원장은 제출 ZIP에 없어 독립 바이트 검증하지 않았다.
  현재 ASR 대상이 아니다. 추가 다운로드·추론·OCR 없이 결과를 활용한다.

모든 비율은 관측 시간 또는 후보 확보 시간이며 CER/WER 또는 실제 정확도가
아니다. 화면 미관측은 원본 내용 누락의 직접 증명이 아니다. NONVERBAL/SILENCE
분류, 숫자·고유명사·표·차트, 빠른 전환, 작은 글씨를 원본과 대조해야 한다.
빈 유형 배열도 원본에 해당 내용이 없다는 증거가 아니다. 실제 정확도,
일반화, 주관적 품질 승인은 미완료이며 Release HOLD를 유지한다.

### 8. 장애 대응 및 운영 종료

| 상황 | 조치 |
|---|---|
| Pin/Tree 불일치 또는 dirty Checkout | 중단, 기존 변경 보존 |
| 재사용 예정인데 신규 다운로드 요청 | 거절, URL/SourceRoot/receipt 확인 |
| 다운로드 실패 | stderr/result/intent 보존, 승인된 별도 획득 복구만 |
| 미디어/요청 상한 초과 | 전송 중단, 원장 변경 금지 |
| 정상 PARTIAL | 유효 Export 사용, 승인된 미시도 청크만 진행 |
| INVALID / 불확실한 Capture / 형식 복구 / PAUSED | 중단, 원장 보존, 동일 청크 재전송 금지 |
| ASR 부적격 / 슬롯 존재 | 기본 Export 보존, 추론 금지 |
| 일부 ASR 후보 제외 | 원본 및 제외 사유 확인, MISSING 유지 |
| Manifest/Evidence 불일치 | 중단, 덮어쓰기 금지 |
| 화면 정보 부족 | 원본/PNG 수동 확인, 자동 OCR 없음 |

기능 개발은 종료했다. 실제 결함이 발견된 경우에만 유지보수한다.
[최종 개발 종료 기록](https://github.com/mozzibara/youtube-ai-research/blob/b4513b5ee4eb864f246325961da4b7ea1c366d9c/docs/DEVELOPMENT.md),
[최종 Scope](https://github.com/mozzibara/youtube-ai-research/blob/b4513b5ee4eb864f246325961da4b7ea1c366d9c/docs/FINAL_SCOPE.md),
[CI445](https://github.com/mozzibara/youtube-ai-research/actions/runs/51007683839)
및 아래 보존된 일반 Launcher 원문을 참조한다.

---

## 이하 기존 운영 안내 및 역사적 기록 (원문 보존)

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

## YTR Studio — Frontend UX V2 (candidate)

The optional Web interface uses the same engine and two explicit approvals:
prepare a video, review its exact plan, then approve AGY. The dashboard
shows observed quota and configured limits; history supports server-side
search and filters; result tabs expose verified Export metadata, original
text, PNG, structured data and individual files. Pretendard is self-hosted.
Theme, density and time zone are browser preferences only. No automatic
provider refresh or inference. See [Frontend UX V2](docs/FRONTEND-UX-V2.md)
and [VPS maintenance](docs/VPS-MAINTENANCE.md). This candidate is not a
server upgrade instruction: retain the CI462 engine and issued acceptance
slot until separately accepted deployment. Browser testing dependencies are
CI/development only, not VPS installation requirements.
