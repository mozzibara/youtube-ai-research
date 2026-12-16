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
