# Public development contract

## Canonical repository

The sole target for **new code development and GitHub offline CI** is the public repository. The historical Private repository is read-only reference and private research archive. Do not add a private-repository checkout, access token, full-history mirror or external submodule to Public CI.

Migration remains staged in PR #1 pending the actual offline security/CI gates. License selection, binary redistribution analysis and organization-style branch protection are **not blockers** for this single-maintainer, no-third-party-distribution project. Public `main` becomes the canonical development code once this PR is merged.

## Python workflow (offline)

Use an isolated Python 3.12 environment (3.13 optional), then:

```sh
python -m pip install -r requirements-dev.txt
python -m tools.check_public_snapshot
python -m compileall -q ytresearch tests tools
python -m unittest discover -s tests -v
python -m ytresearch phase5e-validate
python -m ytresearch phase5d-stress --workers 12 --rounds 3
```

Windows and Ubuntu CI both must pass. Use `pull_request` checks with `contents: read`, isolated fixtures, no credentials and no actual model or YouTube calls.

## Data and branch discipline

- The historical source ledger contained **77 source entries**. Do not recreate actual identifiers or URLs from examples. Duplicated source entries can refer to one video: source-count and unique-video-count are distinct.
- Tests generate synthetic source entries in temporary directories. Never place real source data in `research/` or make it a tracked public directory.
- Publish only reviewed implementation code and documented invariants. Keep original model output, media and research decisions in their separate private archive.
- GitHub Actions do not deploy a private worker or authorize model usage. A passing synthetic check does not mean production approval.
- No automated merge to public `main` without successful security/CI checks and an explicit maintainer decision. GitHub branch protection remains recommended defense-in-depth, not a mandatory licensing or CI precondition for this personal project.

## Operational caveats

- The public `publish-batch` command is always disabled: see `docs/PUBLIC_RUNTIME_BOUNDARY.md`.
- Running some other live processing command manually can still call external tools; request separate authorization before any real use.
- Phase 5F needs a separate Draft PR, offline adapter injection, immutable staged artifacts and safe budget settlement tests before a real pilot.


## WP1 — context-enhanced transcription research (proposed scope, 2026-11-25)

The target is faithful, useful speech transcription, not perfect orthographic
verbatim, silence classification or non-speech acoustic analysis. A01 is a
historical positive-control replay (semantic nonce match; numeric spelling
differs; reconstructed TUI response; no timing coverage). A02 and A03 are
historical diagnostics outside the revised product scoring scope. Preserve all
existing private evidence, including the unsaved A03 evaluation inputs. A04/A05
and further silence/tone calls are deferred. Never reinterpret those historical
tests as broad accuracy or provider-ingress proof.

Audit baseline: main after PR #30; the existing manual_verbatim single-input
contract, immutable persistence and path guards, media probe, clipboard helper,
headless text JSON parser and batch budget/checkpoint code remain reusable. The
existing GUI probe stages native input but its submitted route does not establish
attachment-chip validity before Enter, and its file-writing response contract
differs from this tool-free transcription task. The Phase 5F worker is synthetic
only. PR #29's separate read_file byte and transport audit remains open and
unmodified; it is not a dependency of speech-quality research.

### Research batch entrypoint (not a production worker)

Run from the public checkout using the current Python environment:

    python -m ytresearch.research_batch probe

Only version/help are queried from AGY. Flags are capability hints, not proof
of native headless media input or response logging. There is no automatic
brain-directory scan, arbitrary CLI invocation, or model submission. A native
headless MP4 attachment path and reliable machine-readable response capture
are still unverified. No Windows GUI validation has been performed by CI.

Prepare a batch with an existing, explicitly approved private runtime directory
and a local MP4 relative to that directory (no URL acquisition or private archive
discovery). Optional reference is a UTF-8 text file relative to the same private
root. Reference kinds distinguish unverified text, caption proxy and an
operator-declared human-reviewed reference; the declaration is not independent
proof. Example placeholders only:

    python -m ytresearch.research_batch prepare --root D:\private-runtime --media clips\sample.mp4 --reference references\sample.txt --reference-kind CAPTION_PROXY

Preparation validates video/audio streams and decodes the clip, builds separate
media-only directories, hashes media and common prompt, snapshots the optional
reference outside every model working directory, and generates a content-addressed
batch plan. All six candidate models are included by default. To select a subset
use --models and the exact allowed IDs; --trial distinguishes deliberate repeats.
The root must exist outside Git. All real files, captures, plans and reports
remain private. No additional source assets are searched. This is a trusted local
operator boundary, not protection against a hostile concurrent filesystem actor.

No-submit Windows smoke, before live experiments:

    python -m ytresearch.research_batch prepare --root D:\private-runtime --media clips\sample.mp4 --models gemini-3.8-flash-medium --stage-only

The same mode can be run against an existing unsubmitted plan using the stage
subcommand with --root and --batch. Type READY only after the correct AGY
session is visibly ready. The script stages media and prompt, but the operator
must not submit; verify the chip/prompt, close AGY, and type STAGED. This
records an operator declaration, not a provider receipt. It consumes no
submission reservation. The script itself never presses Enter.

Optional guided Windows mode, only for media authorized for provider submission:

    python -m ytresearch.research_batch run --root D:\private-runtime --batch BATCH_ID --authorize-guided --max-calls 1

Or use prepare with --guided --max-calls 1 to combine the steps. Increase the
total attempt ceiling only with owner authorization (maximum six per batch).
Install optional GUI requirements using the existing setup script if needed.
The controller checks flags and dependencies, reserves a possible submission
before launching a uniquely identified terminal, asks the operator to verify
readiness, then stages MP4 and prompt using the existing clipboard/focus
helpers. The operator must visually verify the correct media chip and prompt,
submit exactly once, copy the response JSON, close AGY and type CAPTURE in the
controller. The controller never types Enter, approves trust dialogs, or retries.
The clipboard source is not provider-original bytes. A missing/invalid capture,
unsettled claim or unexpected open window stops the batch. A stale controller
lock is deliberately not automatically reclaimed. Review local evidence before
starting any new trial. Do not retry uncertain submissions merely because a
response was not captured.

    python -m ytresearch.research_batch report --root D:\private-runtime --batch BATCH_ID

Reports contain aggregate metrics/status, not transcript content. Raw captures
are immutable and hashed; invalid captures are retained. CER/WER measure
reference agreement, normalized CER removes whitespace/punctuation only.
Empty valid responses are scored as complete reference deletions when a
nonempty reference exists, not silently excluded from quality scoring.
No automatic numeric equivalence, semantic judgment, human verification or
quota estimate is fabricated. A nonempty model response is not a quality pass.
Attempt reservations are not verified billable requests. Wall-clock timing is
operator-inclusive and not provider latency. Provider ingress, OS isolation,
and quota accounting are unverified. No source or transcript is published.

Next: validate this guided path on Windows without submitting until attachment
readiness is verified; after owner-approved real sample and call budget, compare
six models on identical speech, reuse captures for context correction, select
clip lengths, and only then develop the production pipeline. A fully unattended
MP4 adapter remains a blocker; do not enable automatic submission based solely
on help flags or keyboard timing.

### WP1 paired response capture pilot

After the no-submit Windows smoke succeeds, use the same unsubmitted
single-model synthetic batch for one explicitly authorized call:

    python -m ytresearch.research_batch run --root D:\private-runtime --batch BATCH_ID --authorize-guided --max-calls 1 --probe-log

This opt-in mode adds a unique, private --log-file destination to the same TUI
launcher. It also snapshots only immediate directory names under the documented
AGY brain directory before launch, and after closure reads at most the direct
transcript_full.jsonl in a unique newly created directory. No existing session
file is opened, no recursive search is performed, and multiple new directories
are ambiguous. A session candidate requires exactly one matching prompt turn
and a completed, schema-valid MODEL planner response without recorded tool calls.
A dedicated CLI log candidate requires a unique terminal SUCCESS result event,
not debug text or partial deltas. Preserve the actual clipboard capture first.
Compare the candidates with the clipboard JSON; keep log snapshots and results
only inside the private batch. A matching pair is evidence for this session,
not proof of automated completion detection, provider ingress or future stability.
If neither candidate is available, the pilot still preserves the manual capture;
do not resubmit just to obtain logs. The operator must copy the response before
closing AGY and type CAPTURE manually. No automatic Enter or retry.

### Interrupted paired capture recovery

If CAPTURED was printed but the terminal closure check blocked the log probe,
close only that experiment window. Do not send another prompt. Run:

    python -m ytresearch.research_batch recover-log --root D:\private-runtime --batch BATCH_ID --confirm-closed

Recovery checks the existing single-job claim and receipt, response hash, and
schema. It inspects only a unique dedicated agy-<32 hex>.log in that job folder,
or reuses an existing completed probe. No AGY, GUI, clipboard or new claims.
Missing/ambiguous logs are reported without guessing. The historical before
session directory snapshot was held in memory, so it cannot be recovered from
this stopped process; no old brain session is scanned. A new guided call now
allows a short window-teardown grace period and a close confirmation before
stopping with its already preserved capture. A captured UNAVAILABLE response
is a speech-quality failure, not proof of successful transcription.

### Session-first capture follow-up

The first local dedicated CLI log was text diagnostics and contained no
recognizable matching response. Prefer the session trace; do not expand the
CLI debug parser on this evidence. The prelaunch directory inventory is now
persisted privately. If interrupted, recover using recover-session with
--confirm-closed. Historical recovery without an inventory follows only a
unique explicit UUID-valued session/conversation/cascade ID in the verified
dedicated log snapshot; it never searches old transcript contents or guesses
from timestamps. If no exact identifier exists, it reads zero session logs.

    python -m ytresearch.research_batch recover-session --root D:\private-runtime --batch BATCH_ID --confirm-closed

For an explicitly approved new single-call paired pilot without --log-file:

    python -m ytresearch.research_batch prepare --root D:\private-runtime --media clips\sample.mp4 --models gemini-3.8-flash-medium --trial session-pilot-1 --guided --max-calls 1 --probe-session

The usual READY, manual single submit, clipboard copy, close and CAPTURE
remain for this pilot only. Session comparison runs after closure and can be
recovered without resubmission. Only allowlisted schema counts are reported;
raw trace is retained privately only after prompt/response correlation.
A paired match does not establish autonomous completion or speech accuracy.

### Nested session traces and UTF-8 evaluation

Local AGY 1.5.16 inventory revealed transcript.jsonl and transcript_full.jsonl
two levels below the uniquely identified session directory. Recovery now
searches only that correlated directory, at most depth two and 500 entries,
for the two exact known filenames. It reads at most two bounded traces,
rejects reparse points and conflicting candidate contents, and requires
strict prompt/final-response correlation with the preserved clipboard JSON.
Identical file length is not identity; hashes and parsed response agreement
are reported. Structural counts are private-safe and do not expose trace
text. Existing direct-file recovery remains supported. No new model call is
required. Use recover-session with the existing batch and --confirm-closed.

Reference evaluation must read approved UTF-8 files directly, not non-ASCII
Python literals piped through Windows PowerShell's default native encoding.
A reference with no normalized characters is rejected instead of producing
a misleading score. Earlier diagnostic scores with an empty normalized
reference are invalid, not an ASR failure. Preserve the old diagnostic
artifact. The historical synthetic reference remains a proxy, not human
listening evidence.

### Session content wrapper and one-call live capture pilot

Observed local traces store the user prompt inside additional text and the
MODEL response in one Markdown JSON fence. The parser accepts a unique
whitespace-normalized prompt inclusion only for a two-row USER_EXPLICIT/DONE
turn with one media record and one MODEL/DONE planner response, with no
recorded tool calls. It unwraps only a complete single code fence; it never
extracts arbitrary embedded JSON or accepts trailing commentary. Recovery
still requires equality to the preserved clipboard JSON.

A separate opt-in single-call pilot (same media hash as a paired recovery)
requires the existing recovered trace to match its clipboard capture before
launch. It reserves one possible submission and persists a private session
baseline. The operator verifies the model, types READY, verifies the actual
attachment/prompt, and presses Enter once. The script never submits a prompt.
It polls only the unique new session for both identical known traces and a
schema-valid two-row completed turn stable for five seconds; saves the
trace and parsed response with a distinct capture-source receipt; then asks
only the uniquely titled newly created window to close. It never kills
processes or approves dialogs. A timeout, ambiguity, or unsettled claim
blocks retry. DONE plus stability is a pilot heuristic, not proof of a
provider terminal event, media ingress, or production unattended operation.

    python -m ytresearch.research_batch prepare --root D:\private-runtime --media clips\sample.mp4 --models gemini-4-hydrogen-high --trial live-pilot-1 --guided --max-calls 1 --live-session --paired-batch PAIRED_BATCH_ID

Do not start other AGY sessions during this pilot. If a close confirmation
dialog remains, close only the experiment window manually. Existing capture
is preserved. No raw trace, identifier or transcript is printed in reports.

### WP2 entry: sequential live lecture batch (owner-guided)

After a successful paired recovery and a separate live session pilot, reuse
those two private capability proofs to gate a new clip (not proof of media
ingress for that clip). AGY 1.5.16 is pinned for this experimental route.
Use the explicitly approved prior private Runtime manifest, not a search of
other files. The existing manual-verbatim validator verifies the manifest and
asset hashes; the new helper extracts a 30--120s H.264 640x360 1fps/AAC
16kHz mono clip from the manifest's primary video and audio stream. Source
files are unchanged. Caption JSON3, if already specified by the manifest,
is used only as an unreviewed overlapping-event evaluation proxy; it is
never supplied to the transcription model. Boundary events can overcount
speech, automatic captions can omit/misrecognize words, and no human
accuracy claim is made. Private paths and actual text are not printed.

    python -m ytresearch.research_batch lecture-batch --root D:\private-experiments --source-root D:\approved-Runtime --manifest data\pilot_candidate_1_manifest.json --start-seconds 60 --duration-seconds 60 --paired-batch PAIRED_ID --pilot-batch LIVE_PILOT_ID --max-calls 6 --authorize-guided

Check account quota before execution and on each model readiness screen.
The default candidates are the six allowlisted models, sequentially. Each
requires READY after confirming model identity and a single manual Enter
after inspecting the actual media chip and prompt. The existing automatic
log capture and targeted close are reused; no copy, CAPTURE, or manual
evaluation is needed. A valid UNAVAILABLE response is retained as a quality
failure and does not trigger retries. Timeout, ambiguous session, unresolved
claim, or unexpected closure stops the batch. Never launch other AGY sessions
during it. No automated submission or quota-meter inference.

Resume the same content-addressed batch with live-batch --root ... --batch ...
--paired-batch ... --pilot-batch ... --max-calls 6 --authorize-guided. The cap
includes already reserved jobs. Completed captures and trace integrity are
checked before reuse; no unsettled claim is retried. Only if the prior window
has actually been closed, use --confirm-previous-closed. A global lock
serializes this new live-batch mode; do not concurrently run legacy tools.
All source/response artifacts remain private.

### Lecture source validation diagnostics

The first actual lecture attempt stopped with a generic VerbatimError before
any model submission. Preserve the source validator's specific allowlisted
codes (e.g. ASSET_HASH_MISMATCH, MANIFEST_NOT_FOUND), without exporting paths
or arbitrary exception messages. No validation policy is relaxed. The new
read-only command uses exactly the same source context validator as the
lecture preparation path:

    python -m ytresearch.research_batch lecture-source-check --source-root D:\approved-Runtime --manifest data\pilot_candidate_1_manifest.json

It reports only status, a safe failure code or verified asset roles/count,
and zero model requests. Do not repair hashes, change asset paths or bypass
the original manifest to make it pass. If the check succeeds, the existing
lecture-batch command remains the normal continuation. A failed check must
stop before opening AGY.

### Numeric legacy pilot manifest compatibility (WP2 only)

The historical pilot generator used integer schema_version 1 and
OFFLINE_INPUT_VERIFIED status. The newer manual-verbatim validator rejects
explicit numeric versions by default. WP2 source validation now explicitly
opts into this one historical format, without changing the manifest on disk.
It remains a legacy four-role contract, not verbatim_single_v1, and requires
the verified 77-entry source ledger, registered video, all four assets,
byte lengths, SHA-256 and existing path boundaries. Boolean, floating-point,
string or other numeric versions, conflicting contract fields and wrong
status are rejected. All other callers retain the old default behavior.
Missing/invalid legacy ledgers receive distinct safe error codes; never
manufacture a registry or replace recorded hashes to pass validation.
No source media, manifests or private ledger are committed.

### Explicit legacy media import

The historical pilot manifest may point to media in the old private project's
data/videos tree rather than the standalone Runtime. Its ordinary source
check correctly rejects ASSET_OUTSIDE_RUNTIME. The new offline lecture-import
command accepts an explicitly named media root and reads only the four exact
manifest asset paths under that video's media directory. It validates the
legacy ledger, paths, extensions, sizes and recorded hashes before writing.
It copies bytes into data/wp2-imports/<manifest digest>/assets in the
approved non-Git Runtime, verifies the copies, and writes a distinct minimal
legacy manifest and receipt. No overwrite, original hardlinks, arbitrary
file discovery, or source edits. The unchanged lecture source validator
must accept the resulting manifest. Repeated import reuses verified copies.
Use the returned relative manifest for lecture-batch. No AGY calls occur
during import. This is not a permission expansion of the normal validator.

    python -m ytresearch.research_batch lecture-import --source-root D:\approved-Runtime --manifest data\pilot_candidate_1_manifest.json --approved-media-root D:\old-private\data\videos

### Clipboard staging failure and one-time guided recovery

A local CF_HDROP set/read failure before Alt+V and prompt insertion does not
settle the existing possible-submission claim. Retry only the local helper
up to three times (never paste or submit again). Safe failure markers avoid
printing local paths. The ordinary live-batch resume still refuses every
unsettled claim. For a specifically observed CLIPBOARD_FILE_DROP_FAILED,
the owner may close the failed experiment window, verify they never pressed
Enter/submitted, and explicitly identify the first unfinished claimed job
with --recover-clipboard-job JOB_ID. Do not use for timeouts or any
uncertain submission. The controller requires the original claim and
baseline, a single prior launcher, no visible old titled window, at most
one new session and no nonempty known trace. Missing traces are not proof
of no provider request. The owner's attestation is recorded in an immutable
one-time receipt, the old claim/baseline remain, and a separate baseline
is used for the recovered attempt. A recovery interruption is not retried.
The reserved job counts once toward the original total cap; no automated
submission is performed. Completed jobs are validated and reused.

### Interrupted live capture recovery and diagnostic polling

A completed TUI response can precede the controller's strict two-alias
capture gate. No automatic retry or claim removal. Both known aliases may
now differ in byte layout but must independently have a single correlated
user turn, one media record, a final MODEL/DONE valid JSON response and
equal parsed responses. Additional rows are allowed only if completed
MODEL planner rows, no recorded tools and no earlier schema-valid response.
Unknown row types and conflicting finals still block. Both trace aliases
are preserved and hash-verified; live polling checks stability of both
and prints a safe progress status every 15s. This is experimental, not an
official provider completion signal.

After stopping the controller and closing only the experiment AGY window:

    python -m ytresearch.research_batch recover-live-job --root D:\private-experiments --batch BATCH_ID --job JOB_ID --confirm-closed

It uses the recovery baseline when a prior clipboard recovery receipt
exists, otherwise the original baseline. No process launch or submission.
On agreeing final traces, save response/aliases and a distinct recovery
receipt with elapsed=null (actual timing unavailable). Otherwise emit only
allowlisted trace structure and stop. Resume the original live-batch only
after recovery succeeds. The capture remains review-required; no provider
ingress or independent accuracy claim is made.

If the post-close two-trace recovery cannot extract a final response,
the owner may explicitly supply a private UTF-8 JSON reconstruction of
the already observed TUI response via --operator-response RELATIVE_PATH.
This is a last resort, never represented as a session capture or exact
provider bytes. A valid correlated trace contradicting it blocks recovery.
Its separate immutable snapshot/receipt is verified before resuming
later jobs. Keep elapsed time null and compare accuracy as provisional
operator-supplied evidence. Do not include private response text in Git.

### WP3 first equal-span clip length experiment

Research-only commands length-plan, length-report and length-run compare
30, 60 and 120 second nonoverlapping tilings of the same 120-second
lecture span using Flash Medium. An existing captured first 60-second
window is required and re-derived from the exact approved source,
original trial and model order; no retranscription. Six other
single-model jobs are prepared with the existing clip validator.
The plan is content-addressed and private. The common 120-second
caption reference is evaluated once per tiling against chronological
concatenation of its raw transcripts, including empty captures.
Per-clip caption metrics remain diagnostic; overlapping subtitle
events at interior boundaries are not summed. No human accuracy
or provider ingress claims. Preparation and reporting submit zero
model requests. A run requires explicit authorization and a total
pending-call ceiling of at most six, validates all existing claims
and captures, then uses the existing guided controller sequentially.
Never retry an unsettled job. 300-second coverage is deferred until
after this first equal-span pilot; existing 120-second preparation
limit is unchanged. No changes to production workers.

### Prompt insertion failure during guided length runs

The session-capture staging path now keeps the verified prompt in the
clipboard instead of replacing it after one second. Clipboard agreement
does not establish TUI paste success. Dismiss visible announcement
banners before READY, verify exactly one media attachment and the entire
prompt, and if the input is empty paste the retained prompt once before
submitting. No automated Enter. If the operator interrupted a claim
because the prompt was absent and no request was submitted, close the
old experiment window and use live-batch --recover-prompt-job JOB_ID
only with that explicit attestation. The same one-time recovery fence,
original claim, baseline and nonempty-trace checks apply; the immutable
receipt distinguishes the prompt failure from a file-drop failure.
No claim deletion or automatic retries. Resume length-run only after
the recovered job is captured and its evidence validates.

### WP3 equal-span 300-second extension

After a completed v1 length plan, long-length-plan --prior-length-plan
LENGTH_ID reuses the original 120-second capture. The supplied source
manifest must reconstruct its exact original batch identity. Prepare
two new baseline windows (120 seconds and a 60-second tail) and one
300-second window, then compare the same complete 300-second span.
Existing v1 plans remain valid; the extension has a separate immutable
plan schema and predecessor link. The full-span reference is evaluated
once per group and all captured empty transcripts count as missing
content. Existing metric edit-cell limits remain in effect; null
rates mean the metric was not computed, not zero errors.
Only the research lecture preparation limit increases to 300 seconds;
production workers are unchanged. The existing length-run command
requires authorization and at most three new calls for the new schema.
No automatic resubmission or replacement of the previous capture.

### Bounded text clipboard recovery

If the Windows clipboard cannot be opened for prompt copy or read,
retry only local copy/read operations up to five attempts (backoff
0.5, 1, 2, 3 seconds). Recheck the target window on each attempt.
Do not retry focus failures, clipboard content mismatches, media paste,
prompt paste, or model submission. After exhaustion raise the stable
PROMPT_CLIPBOARD_ACCESS_FAILED code, without the native exception
details. An interrupted pre-submit prompt-copy failure is eligible for
the existing explicitly attested one-time recover-prompt-job route,
only after closing the old window and passing its trace/claim checks.

### Long-response alias diagnostics

For an explicitly named existing job, trace-audit requires both
observed SHA-256 digests and operator closure confirmation. It checks
the original/recovery session baseline and exactly the two known
aliases in the unique correlated session. It preserves those bytes
privately, reports final-content lengths, validation status, JSON
error offset and exact common-prefix length without response text.
The claim and any existing capture are not replaced. A single strict
candidate is made available for operator review only when no
schema-valid response in either trace contradicts it. For future live
batch jobs, a stable one-valid/two-DONE pair for 30 seconds yields a
private review candidate and stops rather than waiting to the full
timeout. The existing two-valid-agreeing automatic capture rule is
unchanged; an explicit operator-response recovery is still needed.
No provider terminal-event or ingress assertion, automatic retry,
or new model call is introduced.

### Explicit research full-primary fallback

The existing long response audit found a complete valid full alias and
a shorter malformed short alias, not simple end truncation. The research
CLI lecture-batch/live-batch has an explicit --allow-full-primary opt-in.
Default capture remains two agreeing valid aliases. After the existing
30-second stable review condition, full-primary requires exactly two
rows in each record, the same user content and media envelope, no tools,
DONE model rows, a valid full final response, and a shorter malformed
JSON short final body with object delimiters and at least 128 common
prefix characters but not a pure prefix. These are conservative pilot
criteria, not proof of equivalent responses or the vendor's shortening
algorithm. Both unmodified traces are retained and checked on reuse.
The capture is distinctly SESSION_FULL_PRIMARY, with independent alias
agreement false. Valid conflicts, unknown layouts and other failed
conditions remain review-only. No new submission or retry is introduced.
Prior reconstructed captures are not reclassified. The offline trace
audit now reports policy eligibility without changing capture state.

### WP3 fixed-boundary overlap pilot

overlap-plan takes a completed 300-second length plan and re-derives
its three baseline batches against the explicit source manifest. Keep
the core boundaries at 120+120+60 seconds and extend the first two
windows to the right by 5 or 10 seconds, reusing the baseline and final
60-second capture. Four new guided calls at most. The overall coverage
is unchanged; total media input is 300, 310 or 320 seconds. The
overlap-report compares naive concatenation and a conservative exact
suffix/prefix word-match heuristic against the same whole-span caption
proxy. Only a unique match of 3–40 whitespace words with at least 12
normalized characters may be removed from the following segment.
Ambiguous matches are left intact. This is NOT verified speech
duplication; preserve all original transcripts and measure downstream
error changes without claiming actual deletion accuracy. overlap-run
requires explicit authorization, verifies captures/claims before
continuation, and supports the existing explicit full-primary opt-in.

### WP3 text context pilot

context-plan uses the completed 300-second length plan's three
nonoverlapping captures. Target is the middle 120-second transcript;
CURRENT_ONLY and ADJACENT use the same target and instruction, differing
only in whether the previous and following captured texts are supplied.
Caption references are evaluation-only; no media, captions or source
files are placed in the temporary CLI working directory. context-run
requires explicit headless authorization, a maximum of two calls,
AGY 1.5.16 and the requisite help flags; uses the existing no-tools
agent and sandbox, one CLI invocation per reserved variant, no retry.
The prompt is a process argument; OS isolation and no-tools enforcement
are not independently verified. Terminal SUCCESS and a single
schema-valid result are required, with agreement if both structured
and string response fields are present. Raw stdout/stderr and derived
responses are private and immutable; a failed or interrupted reservation
blocks further runs. No model response is accepted as observed speech:
compare baseline, target and whole-span caption metrics and change
from raw, without altering the original transcription.

### Headless identical-document recovery

The context-specific terminal parser accepts a bounded sequence of up
to 32 complete schema-valid JSON objects only when every object is
identical as a parsed value. Original slices are strictly validated
for duplicate keys and nonfinite constants. Conflicting objects,
trailing prose, incomplete documents, and disagreement with structured
output fail closed. Terminal SUCCESS and the unique final result event
remain required. No partial DONE text is treated as a final object.
context-recover requires an existing context reservation and exact
stdout, stderr and canonical response hashes. It revalidates the
original plan and prompt, preserves original archives and claim,
writes a separate response and receipt, and never calls AGY.
Historical elapsed time, agent digest and exit code remain null;
recovery provenance is HEADLESS_ARCHIVE_RECOVERY. New live receipts
record HEADLESS_LIVE and the terminal document count. Subsequent
context-run resumes only pending modes. No automatic resubmission.


### WP3-C completed operator pilot and WP3-D offline selective retry

Operator reported both context variants complete after archive recovery of
CURRENT_ONLY (no repeat call) and one ADJACENT invocation. Target caption
proxy normalized edits changed from 44/642 to 41/642 and 44/642 respectively;
whole span from 73/1567 to 70/1567 and 73/1567. ADJACENT elapsed time was
97.406 seconds; recovered elapsed time is unknown. No independent speech
verification. These aggregate operator results do not establish semantic
improvement or a general benefit from context. Default to no mandatory
text correction; selective text inference remains a research candidate.

WP3-D adds two offline subcommands to the existing research batch module:

    python -m ytresearch.research_batch context-change-report --root PRIVATE_ROOT --context-plan EXISTING_CONTEXT_ID
    python -m ytresearch.research_batch retry-report --root PRIVATE_ROOT --length-plan EXISTING_LONG_LENGTH_ID

No new media, model, GUI, session scan or retry reservation. Reuse validated
length-state captures and the existing predecessor plan. Compare 120+120+60
with the 30- and 60-second tilings of the first 120 seconds plus the original
tail. All-clip concatenation metrics are separate from replacement candidates.
The oracle enumerates contiguous replacements with no explicit defects in
the replacement and required adjacent anchors; it ranks by common whole-span
normalized CER, raw CER, raw WER, then counterfactual invocation count. It is
a restricted, exploratory oracle, not a general upper bound. No score is
used by the blind selector, which only chooses a clean whole-span tiling
for an empty original and otherwise keeps the original. Nonempty partial
replacement proposals are review-only; four exact unique neighboring words
can locate a textual splice but cannot prove temporal alignment or preserve
every spoken word. Missing, repeated, inverted or uncertain anchors block
the partial candidate. Clip endpoints are assumed for edge candidates.
Model-reported status, uncertainty and unclear markers are signals only;
normalized characters per second is descriptive and never a failure cutoff.
Unlocalized issues remain whole-clip review. No independent source identity
proof beyond the existing length-plan and lecture-capture validation.

Reports contain hashes, offsets, counts, caption proxy scores and candidate
provenance, not transcript strings; immutable private report paths are
length-plans/retry-reports and context-plans/<id>/change-reports.
Context changes count SequenceMatcher operation blocks, not Levenshtein edits;
semantic correctness is unverified. The existing source texts and claims
remain unchanged. Counterfactual request counts and elapsed time are reused
observations, not provider inference count or quota measurements. Actual
WP3-D quality and detection effectiveness remain pending operator offline
evaluation. No additional model invocation is authorized by this change.


### WP3-D operator offline result and evaluation ablation

Operator reported 73 research tests passing (82.203 seconds), public
snapshot 120 files with zero violations, no new model requests, and no
source mutations. CI run 45968358074 passed public audit and both OS
regressions. Local gh CLI returned HTTP 401 after successful reports;
it was not a research failure. Context change audit showed three
normalized replacement blocks for CURRENT_ONLY and no raw or normalized
changes for ADJACENT. Semantic correctness is still unverified.

On the existing 300-second comparison, normalized caption proxy edits
were 88/1567 for the baseline, 73/1567 for 120+120+60, 133/1567
for the mixed 60-second tiling and 134/1567 for the mixed 30-second tiling.
The baseline emitted no explicit quality signals. Every clip in the
120-second tiling emitted at least one signal. The strict oracle had
three candidates and retained the baseline, as did BLIND. This is not
evidence that partial retranscription cannot improve quality: the strict
filter excludes the known better whole-span tiling.

The v2 retry report preserves the strict oracle and blind policy, and
adds an evaluation-only relaxed oracle admitting nonempty flagged
captures, partial-only oracle, candidate rejection counts and a
budget frontier including uncached adjacent anchor requests.
Exact unique anchors are still required for partial splices; the
relaxed pass excludes unclear markers in anchor words. The union of
strict and relaxed candidates is evaluated; neither is an unrestricted
oracle or proof of temporal alignment. Anchor costs are conditional
on needing those captures; discovery costs, provider quota and
acoustic correctness remain unknown. The frontier uses additional CLI
request budgets, not total lifetime requests. No reference-derived
decision can flow into BLIND. Report candidates remain non-publishing
simulations.

    python -m ytresearch.research_batch retry-screen --root PRIVATE_ROOT --batch EXISTING_BATCH_ID

Explicit capture screening checks the existing lecture window, media
hash, capture evidence and receipt, and returns only metadata, hashes,
signals, uncertainty count, density and evaluation metrics. Matching
time windows alone do not establish common source identity; no cross-batch
splice is attempted. Neither zero signals nor self-reported COMPLETE
proves correctness. The second low-quality 300-second capture is still
pending offline screening; no additional provider call is authorized.


### WP3-D v2 operator result and next research gate

Operator reported 76/76 research tests passing (50.135 s), snapshot
audit 120 files and zero violations, zero model requests, zero new
media and zero source mutations. CI 46326454428 passed source audit
and both OS regressions. The strict and blind policies retained
the 88/1567 baseline. The relaxed oracle selected the full
120+120+60 tiling: normalized edits 73/1567, raw edits 242/2189,
word edits 92/576. The partial oracle selected a 210-second suffix
(three replacement clips, plus one 30-second anchor if uncached):
73/1567, 242/2189, 94/576. Its assumed textual boundary was not
acoustically verified. The 37 contiguous candidates yielded 3 strict
and 12 relaxed accepted candidates. Relaxed rejected 25 on unusable
anchors. No improvement under one or two additional CLI requests
including uncached anchors; three requests selected the full tiling.
The observed sample provides no efficiency advantage for this
partial-splice design. This is not a universal impossibility result.

Both archived 300-second captures self-reported COMPLETE with no
explicit quality signals or uncertainties. Normalized caption
agreement errors were 88/1567 and 223/1714; raw word errors were
117/576 and 232/630. Their media and caption hashes differ;
common window times alone do not identify the source. Density
was 5.207 and 6.037 normalized characters/s respectively, which
does not independently establish quality. Do not infer a false
negative rate against human ground truth from these two samples.

Freeze additional exact-anchor tuning and mandatory text correction.
The next proposed experiment is a bounded fixed-time-bin transcription
pilot on the already captured 300-second media (five 60-second
intervals per clip, clip-relative coordinates). First identify local
source provenance and keep evaluation references out of the model
workspace. A pilot response must preserve separate bin texts, status
and uncertainty, including explicit empty/unavailable bins. Bin
boundaries are model claims rather than acoustic alignment proof.
Compare joined text against the identical existing full-span
reference, and each bin against the evaluation-only caption window
with boundary limitations explicitly recorded. Human audio spot
checks are required for acoustic validation. This pilot is about
localization/quality observability, not a promise that silent errors
become detectable. Proposed initial cap: two new Flash Medium CLI
invocations, one per archived 300-second sample, no automatic retry;
owner approval required before either invocation. The timed-response
schema and capture adapter must be implemented and tested separately
before live use; do not change the historical PROMPT or its plan hashes.

    python -m ytresearch.research_batch retry-source-check --root PRIVATE_ROOT --batch EXISTING_BATCH_ID --source-root PRIVATE_SOURCE_ROOT --manifest RELATIVE_MANIFEST --manifest SECOND_RELATIVE_MANIFEST

Source check validates only explicitly provided manifests (maximum
four), derives the deterministic historical lecture cache profile,
checks cached media against the archived batch hash, and reconstructs
the caption-window hash. It returns redacted manifest indices,
hashes, and MATCH/NO_MATCH/AMBIGUOUS/BLOCKED; no media generation,
session scan or model call. MATCH establishes local cache provenance
only, not independent source authenticity or acoustic accuracy.
No production pipeline or main merge is authorized by this result.


### WP3-E fixed-time-bin pilot: approved two-sample execution

The operator approved a maximum of two new Flash Medium invocations,
one per two explicitly named, previously captured 300-second samples.
No automatic resubmission, new media generation, reference exposure,
or production publication is authorized. Use the separate
`ytresearch.timed_pilot` module. Historical WP1 prompt/schema/hash and
capture receipts are unchanged; the existing TUI stage helpers now
accept an explicit optional prompt, with the historical default preserved.

    python -m ytresearch.timed_pilot run --root PRIVATE_ROOT --source-root PRIVATE_SOURCE_ROOT --manifest RELATIVE_MANIFEST_A --manifest RELATIVE_MANIFEST_B --batch EXISTING_BATCH_A --batch EXISTING_BATCH_B --max-new-calls 2 --authorize-two-calls
    python -m ytresearch.timed_pilot report --root PRIVATE_ROOT --batch EXISTING_BATCH_A

Both local source profiles and caption hashes must match uniquely before
either possible-submission reservation. Each sample has a separate
immutable plan, prompt, private evaluation-only references and a media-only
workspace. Media is copied byte-for-byte, never transcoded. Both archive
inputs are revalidated; the AGY version and flags are checked. The shared
controller lock and per-sample exclusive claims prevent controller
resubmissions, not arbitrary external/manual AGY usage. Never delete a
claim or resubmit on timeout. The operator verifies exactly one MP4 and
the fixed-bin prompt, then presses Enter once per TUI session. The second
session is staged only after the first capture and verified closure.
A blocked or timed-out first attempt stops the run. Both claims must be
absent to start; an incomplete run is not automatically resumable.

Five exact clip-relative intervals are required, with separate transcript,
uncertainties and status. NO_SPEECH is an unverified self-report, not
proof of acoustic silence. Full trace/short trace must correlate to a
fresh single-turn, one-media envelope, with no recorded tool calls.
Two agreeing validated responses are preferred. A valid full alias and
a shorter genuinely malformed JSON alias may be accepted as degraded
evidence only with the same single-turn envelope and at least 128 bytes
of common prefix, stable for 30 seconds; valid conflicting JSON is never
accepted. No malformed alias is repaired. Successful capture and timeout
evidence remain private. Report verifies the saved raw trace hashes and
response again. CLI/TUI submission evidence is not provider ingress,
quota accounting, model audio access, or OS-level sandbox proof.
The workspace excludes the reference files, but this is not proof of
OS-enforced isolation. Any media or tool evidence anomaly blocks capture.

Whole-span comparison reuses the exact baseline caption hash.
Per-bin reference uses overlapping caption events; events may cross
or repeat across bin boundaries and must not be used as human truth.
Joined metrics, bin metrics, status, signals, counts, hashes and
boundary event counts are returned, without source transcript text.
The pilot evaluates temporal localization claims, not automatic
partial replacement or an operational accuracy guarantee. Acoustic
spot checks remain a separate gate.


### WP3-E operator result and offline boundary diagnosis

The operator reported 77/77 historical research tests and 7/7 timed
pilot tests passing, public audit 122 files and zero violations, and
CI 46351057252 succeeded on public audit and both OS regressions.
Both approved TUI reservations were consumed and captured; both
windows closed. No additional requests are authorized. Both results
used TIMED_FULL_PRIMARY_MALFORMED_ALIAS, not dual-response agreement;
provider ingress and acoustic timestamps remain unverified.
Observed controller elapsed times were 70.360 and 144.578 seconds,
including stabilization and operator interaction, not inference latency.

On sample A the joined normalized edit count remained 88/1567
(raw character edits 262 to 259, word edits 117 to 111).
On sample B it increased from 223/1714 to 229/1714
(raw character edits 525 to 513, word edits 232 to 224).
All ten bins reported COMPLETE with zero uncertainties or markers.
Overlapping-caption per-bin normalized edits summed to 1128/1677
on A and 341/1831 on B; the different denominator includes
duplicated crossing events. A in particular exhibited severe
caption-relative temporal misassignment despite good joined text.
No reliable localization or self-report-based quality gate has
been established. Do not enable timed partial replacement in WP4.

    python -m ytresearch.timed_pilot alignment-report --root PRIVATE_ROOT --batch EXISTING_BATCH --source-root PRIVATE_SOURCE_ROOT --manifest RELATIVE_MANIFEST_A --manifest RELATIVE_MANIFEST_B

The offline alignment report revalidates the archived capture and
source hashes. It assigns each intersecting caption event once by
onset (clamping events crossing the clip start), requires exact
reconstruction of the original full-span reference, and compares
fixed cuts against global normalized Levenshtein distance. For each
hypothesis cut it reports all individually optimal reference
offsets via prefix and suffix dynamic programming (min/max/count,
expected-offset membership, nearest distance and forced-cut penalty).
These character offsets are not timestamps; individually optimal
cuts do not necessarily define a jointly optimal path. Caption
event onset is not word-level acoustic timing. The report is
evaluation-only, immutable and redacted. No text is changed and no
new media or model request occurs. Stop further model experimentation
until the owner decides whether to proceed to WP4. Do not repeat
the two approved pilot calls.


### WP3-E final offline result and WP3 research disposition

Operator reported 10/10 timed pilot tests passing (10.374 seconds),
public snapshot 122 files and zero violations, and both alignment
reports completed with zero new model requests or media generation.
CI 46371314958 passed source audit and both OS regression jobs.
The onset-partition references reconstructed both full references
exactly. Sample A: joined edits 88/1567, fixed cuts 1094/1567,
extra 1006. Sample B: joined edits 229/1714, fixed cuts 264/1714,
extra 35. The severe discrepancy on A persists after eliminating
duplicated caption events. All eight individually optimal boundary
offset sets were singletons. Signed optimal-minus-expected
character offsets at 60/120/180/240 seconds were +15/-193/-268/-246
on A and 0/-11/-4/-5 on B. Individual forced-cut penalties were
28/380/505/488 and 0/22/8/5 respectively. Do not sum individual
penalties: the joint fixed-cut penalty is a different statistic.
These are caption-relative normalized character offsets, not seconds
or human-verified word timings. No human acoustic verification or
provider ingress proof has been added.

Research disposition: WP3-A through E evaluated within the observed
samples; freeze further exact-anchor and model-timestamp experiments.
The fixed-bin approach is not approved for automatic partial splicing.
The two approved WP3-E calls are consumed; no new live calls are
authorized. Preserve the prior experiments and evaluation-only tools.
This closes the planned WP3 pilot evaluation, not universal accuracy
validation or the remaining human acoustic verification question.

WP4 proposed transition (implementation pending owner direction):
- Efficiency profile candidate: 300-second physical chunks, zero
  overlap, Flash Medium; quality profile candidate: 120-second
  physical chunks, zero overlap, same model. Quality superiority is
  sample-limited, not a guarantee. Remainders must cover the complete
  requested duration; no dropping short tails. Physical source
  windows, not model-generated timestamps, define chunk provenance.
- Keep Argon High and Carbon High as separately budgeted optional
  alternatives, not automatic semantic correction or silent fallback.
- No compulsory text-context correction, anchor-based splicing,
  model-timestamp-based splicing, or reference-derived production
  selection. Self-reported status/uncertainties are warnings only.
- Before implementation, inventory existing production CLI, planning,
  capture, persistence and recovery contracts; reuse existing safety
  gates rather than introduce a competing worker system. Specify
  explicit request budgets, immutable input/attempt identities,
  uncertain-submission handling, bounded structural failure recovery,
  and partial-result output with missing coverage explicitly marked.
- Validate with synthetic fixtures and existing archived evidence
  before any separately authorized live integration. Keep all private
  source media, captions and transcripts outside the public repository.
  No main merge or release is authorized by this research disposition.


### WP3 closed; WP4-A inventory and offline vertical slice

Owner approved closing WP3 and starting WP4 with minimal operator
work and no new model calls through offline development/CI. The
WP3 closing commit passed CI 46372495303 on both operating systems
and public audit. No main merge is authorized.

The pinned tree contained 122 tracked files. Inventory and contract
review focused on the operational entrypoints and their underlying
contracts: manual_verbatim (private manifest, asset hashes, playback,
screenshots and immutable output); research_batch (physical media,
per-batch claims, TUI capture, trace validation and explicit recovery);
timed_pilot (research-only); agent (legacy structured text parser);
multimodal and pipeline (legacy analysis, captions and checkpoints);
batch_plan/queue/budget/checkpoint/worker_contract and phase5f modules
(77-source analysis and synthetic-only worker safety); storage and
research_state. This is not a line-by-line audit of every source file.
The existing worker contract only accepts OFFLINE_CONTRACT_VALIDATION_ONLY
and SYNTHETIC_DRYRUN_ONLY, and has up to four distinct analysis-role
call slots; it is not the whole-video transcription scheduler.
Do not remove those restrictions or route production transcription
through the old nine-stage analysis engine. Do not change the manual
verbatim workflow or screenshot semantics. The prior model timestamps,
caption-based oracle and text-splice experiments stay evaluation-only.

New module `ytresearch.transcript_workflow` is an offline orchestration
layer over existing research_batch artifacts, not another live worker.
Provisional default efficiency (300 seconds); explicit quality (120
seconds), zero overlap, default Flash Medium, explicitly selected
Argon/Carbon alternatives. The immutable plan uses millisecond
physical windows, including any short final window. It binds source
asset hashes, probed stream durations, profile, model/effort, prompt
hash and a primary call-count ceiling. A larger ceiling does not
authorize additional attempts: retry slots are zero, and live execution
is false. Budget is plan-local accounting, not a global provider
reservation, token-cost meter or proof of exactly-once delivery.

    python -m ytresearch.transcript_workflow plan --root PRIVATE_OUTPUT --source-root PRIVATE_RUNTIME --manifest RELATIVE_MANIFEST --profile efficiency --max-calls N
    python -m ytresearch.transcript_workflow stage --root PRIVATE_OUTPUT --plan WP4_PLAN_ID --source-root PRIVATE_RUNTIME --manifest RELATIVE_MANIFEST
    python -m ytresearch.transcript_workflow status --root PRIVATE_OUTPUT --plan WP4_PLAN_ID
    python -m ytresearch.transcript_workflow export --root PRIVATE_OUTPUT --plan WP4_PLAN_ID

All commands are local/offline, require an existing private root,
and have no AGY entrypoint. Do not run them on real sources as part of
CI. Source manifests and assets are checked through the existing
manual validator, media stream durations through local ffprobe; an
unknown duration, unexpected origin, or incompatible audio/video
duration fails closed. FFmpeg staging uses the established encoding
profile with millisecond boundaries and local file/pipe protocols;
the clip is decoded, both stream lengths checked with a stated
1.1-second tolerance, and source assets rehashed before committing
clip receipts. Requested span coverage is a planning property, not
proof of actual acoustic coverage. A very short tail that cannot
produce a decodable audiovisual clip blocks staging rather than
being silently dropped. No arbitrary media downloads or external
model calls. Source files remain unchanged. Existing bound clips are
verified and reused; an incomplete clip without a receipt is blocked
and never overwritten. The existing research_batch prepare function
creates a single-model, reference-free media workspace for each
physical chunk. No claims are created by staging. Bound batch IDs
and media hashes are checked again when assembling.

Status/export validate existing claim and receipt semantics and
recheck completed capture evidence. Unknown submissions require
existing-claim recovery only; malformed captures need review, not
automatic retry. Captured PARTIAL/UNAVAILABLE are not promoted to
complete. Exports preserve original per-chunk text and physical
window order, mark missing/unknown spans, and are content-addressed
private REVIEW_REQUIRED artifacts. CLI prints only safe metadata,
not raw transcripts. No human semantic review, provider ingress or
word-level timestamp verification is inferred. Existing safety
contracts for capture/recovery are unchanged. No new public data
publication path.

Offline tests cover both profiles, fractional tails, budgets, plan
identity, reuse, source/media/binding tamper, uncertain claim and
partial export, invalid/unverified capture, and synthetic real
FFmpeg MP4 staging. Actual private media preparation, cross-plan
global reservation authority, an integrated bounded live controller,
provider 429/unknown-usage reconciliation, explicit structural retry
authorization, acoustic review and live screenshot/long-video
integration remain gated. Do not claim that the offline vertical
slice completes WP4. No owner-run script is required for this change;
use the existing Windows/Ubuntu CI workflow.


WP4 tail and scheduling refinement: local synthetic FFmpeg testing
showed that a one-millisecond tail could produce audio without a
video stream. The planner now shifts only the final internal boundary
when a final tail is shorter than 1000 ms (if there are at least two
chunks); exact requested coverage, maximum chunk size, zero overlap
and primary call count are preserved. Audio-stream duration tolerance
is 150 ms, separate from the 1100 ms video/container tolerance.
A source that still cannot be encoded and validated fails closed.

    python -m ytresearch.transcript_workflow schedule --root PRIVATE_OUTPUT --plan WP4_PLAN_ID --max-new-calls N

The proposal is reservation-free (existing immutable diagnostic
reports may be written). All chunks must be staged; unresolved claims
or invalid captures block any further proposal until recovery/review.
Only unclaimed primary slots can be proposed, in physical window
order, within the remaining plan-local ceiling. Extra budget never
creates retry slots. The proposal is not authorization or a provider
reservation; actual live integration and cross-plan budget authority
remain future gated work.


### WP4-D/E/F offline shared controller and call-count ledger

CI 46374935100 passed public audit and full regressions on both OSes
for the initial WP4 workflow. The next increment adds
`ytresearch.transcript_controller`, a synthetic-only rehearsal of
sequential WP4 orchestration and common request-count accounting.

One SQLite ledger per private rehearsal root, with a frozen policy
marker and exact-model caps, covers all fixture plans. Its mode is
OFFLINE_REHEARSAL_ONLY; it is not a provider account quota or token
budget, nor a replacement for the Phase 5 analysis ledger.
BEGIN IMMEDIATE, exclusive per-chunk identities and a globally
blocking unresolved attempt serialize reservations. All attempted
or reserved slots count forever against the policy, including
reviewed failures. Changing the plan-local ceiling cannot duplicate
the same source window/model/prompt or exact media/model/prompt.
Alternative models require explicit caps; no automatic model switch.
Deleting only the database or only the policy marker blocks
initialization rather than restoring a fresh allowance.
This is not tamper-proof against deletion/restoration of the entire
runtime by an external actor. Caps are root-local, not provider-wide.

The controller validates exact recognized fixture plan and media
bytes, then commits a shared reservation before calling existing
research_batch.claim and capture. It never launches the actual
research_batch.live_job, GUI, AGY CLI or a network request. All
synthetic captures use DIRECT_TUI_CLIPBOARD, which the actual WP4
export rejects as unverified live evidence. The standalone validate CLI creates
a disposable temporary fixture; validate accepts no private root or live
parameters. No arbitrary executable adapter is accepted.

    python -m ytresearch.transcript_controller validate

Success, invalid response, timeout, 429 and injected interruption
after reservation or capture exercise the actual file-level claim
and receipt contracts with synthetic bytes. A committed capture can
be settled from its existing receipt, without a second claim.
An unconfirmed submission or invalid response stops all further
fixture plans; explicit inactive confirmation and actor/reason
review can mark a simulated failure reviewed, but never refund or
repeat its slot. A simulated 429 also sets a durable global pause;
both review and elapsed cooldown plus explicit resume are required.
Review and receipt recovery use the same cooperative runtime lock as
the controller. Each reservation audits all fixture plans and their
archive bindings, rejecting untracked claims, missing recorded
attempts or changed settled evidence. A stale lock from an actual
process kill requires manual investigation; no automatic removal.
SQLite and filesystem commits are separate: the deliberately
conservative reservation-first ordering retains uncertain slots.
The existing Python external-call guard is reused for rehearsal,
not represented as an OS sandbox. Concurrency tests exercise
reservation contention, not arbitrary concurrent external AGY use.

New unit tests and a standalone preflight run in the existing
Windows/Ubuntu CI. No local user task is required. Actual real-media
controller integration, actual account-wide quota/usage accounting,
legacy direct command bypass prevention, and recovery of the real
live capture/evidence commit gap remain gated. The synthetic policy
does not authorize live execution and must not be migrated as a
real provider usage ledger. Future work must bind an explicit
live authorization scope and the real single-clip executor to a
separately verified production ledger; no live invocation is
authorized by passing these tests.


The actual-archive preflight now also projects a common request-count
ceiling over all WP4 plan directories in one approved private root.
It reuses transcript_workflow.status and read_binding (including
completed-live evidence verification), counts observed claims
across plans and exact models, rejects over-cap or unauthorized
models, and refuses to propose new calls when another plan has an
unresolved claim, an invalid capture, or conflicting duplicate input.
The same source-window and media identity derivation is used by the
synthetic ledger and the archive projection.

    python -m ytresearch.transcript_controller preview --root PRIVATE_OUTPUT --plan WP4_PLAN_ID --max-total-calls N --model-cap EXACT_MODEL=N --max-new-calls N

This is an offline projection, not a frozen production budget
reservation or authorization. It uses the existing cooperative
runtime lock; reports are revalidated, but the filesystem is not a
transactional snapshot against noncooperating writers. Only WP4
bound claims in that root are counted; arbitrary legacy AGY calls,
other roots, actual provider usage and historical WP1-WP3 calls
are outside scope. The synthetic ledger is explicitly rejected as
production authority. No new claim, quota reset, retry or live
execution is performed. The only CLI commands are validate and
preview. Real dispatch and production reservation settlement remain
separate gated work.


### WP4 production contract and integrated offline acceptance

Previous CI 46377138477: audit and Ubuntu passed; Windows 611-test
suite failed one temporary-directory cleanup because a test used
SQLite's transaction context manager without closing the connection.
The fixture now uses contextlib.closing plus an explicit transaction.

The production path is distinct from the synthetic SQLite rehearsal.
It reuses its request identity and caps validation, cooperative
runtime lock, the existing research_batch live_job implementation,
private immutable artifact writer and existing capture validation.
The production ledger is a set of no-clobber policy, seal,
reservation, settlement, review and rate-pause/resume records.
A single cooperative controller lock serializes all production plans.
This avoids treating any simulated SQLite usage as actual usage.
There is no automatic policy renewal or reset. All authorized plan
IDs and exact staged batch/media/source-window identities are hashed
into the frozen policy. All bound WP4 claims across the root are
audited; untracked claims, changed bindings, missing or orphan
records, conflicting duplicate inputs and exhausted caps fail closed.
A fresh production policy requires no preexisting WP4 claims;
historical WP1–WP3 capture proofs are separate evidence, not counted
as fresh WP4 usage. Reservations consume one request slot before
any possible submission and are never refunded, including a crash
before a per-clip claim. No automatic retry slots or model fallback.

Offline owner preparation (examples, not an instruction to run now):

    python -m ytresearch.production_controller prepare --root PRIVATE_OUTPUT --source-root PRIVATE_RUNTIME --manifest RELATIVE_MANIFEST --profile efficiency --max-total-calls N --model-cap EXACT_MODEL=N --paired-batch HISTORICAL_PAIRED_BATCH --pilot-batch HISTORICAL_PILOT_BATCH
    python -m ytresearch.production_controller status --root PRIVATE_OUTPUT

Prepare validates prior capability evidence, then plans, stages,
and freezes the policy. Configure is available for multiple explicitly
named already-staged plans. Prepare itself does not invoke AGY.
The eventual live command requires a matching policy SHA, exact plan,
bounded new-call count, explicit --authorize-live, Windows, the
historical capture proofs, AGY version/flags and GUI capability.
Do not execute it before a separate owner approval.

    python -m ytresearch.production_controller run --root PRIVATE_OUTPUT --plan WP4_PLAN_ID --policy-sha256 EXACT_SHA --max-new-calls N --authorize-live

Each proposed batch receives a durable reservation under the shared
lock; research_batch.live_job and stage_window check the exact
reservation and deny managed batches via legacy routes. Existing
legacy stage/guided/live/pilot paths, context and timed pilot execution
are fenced in a configured production root. Direct external AGY,
other roots and unrelated legacy code are not governed by this
cooperative application fence. The actual TUI still requires the
operator to confirm READY, verify the attachment/prompt and press
Enter once per chunk. It never presses Enter automatically.
Historical model flags remain --dangerously-skip-permissions and
--sandbox. Unknown provider usage is never represented as zero;
script-submitted requests are zero, possible operator submissions
are counted conservatively by reservation.

For WP4, the existing live_job saves raw trace snapshots, validates
the response and confirms window closure before writing evidence and
capture receipt. A missing or malformed response, timeout, pre-submit
failure or closure uncertainty leaves the reservation blocking the
whole root. Recovery operates only on existing saved trace/receipt
bytes, with explicit operator closure confirmation and a hashed
actor/reason attestation. Two valid matching aliases with matching
user envelope can recover without a new call; a degraded full alias
requires originally recorded evidence of the authorized stabilization
policy. Do not reconstruct that evidence from snapshots alone.
Review can permanently consume an unrecoverable slot, never retry it;
a recoverable pair must be recovered first. For a provider rate limit
observed by the operator, review with --rate-after records a global
cooldown; resume-rate requires elapsed cooldown and explicit
attestation. TUI provider error/usage signals are not reliably
machine-verifiable: all execution exceptions fail closed; 429
classification is explicitly operator-attested, not invented.

    python -m ytresearch.production_controller recover --root PRIVATE_OUTPUT --plan WP4_PLAN_ID --chunk INDEX --operator-closed --actor ACTOR --reason REASON
    python -m ytresearch.production_controller review --root PRIVATE_OUTPUT --plan WP4_PLAN_ID --chunk INDEX --confirmed-inactive --actor ACTOR --reason REASON
    python -m ytresearch.production_controller resume-rate --root PRIVATE_OUTPUT --actor ACTOR --reason REASON

Workflow status/export overlays the production ledger, so unresolved
and permanently reviewed slots remain missing and cannot reappear as
pending just because no per-clip claim exists. Production roots use
production_controller status, not the old schedule/preview proposal.
Private exports are review-required and never Git-published.

Tests exercise the actual controller and actual research_batch.live_job
with mocked TUI transport under the existing offline guard, plus
real synthetic FFmpeg multi-chunk preparation through the single-input
manifest validator and export. One-hour/24-hour plans are checked
arithmetically; they are not hour-long live video runs. The existing
offline Windows/Ubuntu CI is the acceptance gate, not proof of
provider delivery, actual account quota or transcription quality.
No private media or credentials are used by CI. A hard-kill stale
lock, whole-runtime deletion/rollback, unsupported filesystem
durability and arbitrary noncooperating processes remain outside
automatic recovery/security guarantees. Before actual use obtain
separate owner approval, confirm exact historical proof IDs and
private source, actual AGY environment and quota. No main merge.


## WP5 roadmap — operator interaction and sequential reliability

Owner approved the WP5-A–J offline development tranche. WP4-J was
reported structurally successful at the pinned WP4 head: one possible
submission settled, zero remaining budget, zero repeat candidates,
zero retries, identical 300-second media, private export, closed
window. SESSION_FULL_PRIMARY was used under the authorized degraded
capture policy; the short alias was malformed. Caption-proxy agreement
improved from 88/1567 to 76/1567 normalized edits. No provider ingress,
human acoustic verification or long-video guarantee. Preserve this
exhausted authorization and all historical records. No additional
provider submissions or main merge authorized for WP5-A–J.

WP5 is not the historical Phase 5 analysis worker project. Reuse the
WP4 physical planner, production inventory/settlement and research_batch
single-clip executor; leave the synthetic Phase 5 contracts intact.
Windows local CLI, Flash Medium, efficiency 300s default, quality
120s option, zero overlap, one fresh AGY session per chunk and one
active session per root. No automatic fallback, retry, text correction
or partial splice. Do not weaken --sandbox or the required
--dangerously-skip-permissions invocation contract. Keep all private
artifacts local. AUTO remains disabled until actual input observation
and separately approved live integration pass. A timer, clipboard
agreement, attachment keystroke or window title alone is not input
proof; use supported structured state or verified accessibility
observations. Headless text execution is not proof of MP4 ingress.
If no trustworthy observation exists, MANUAL remains supported;
ASSISTED and AUTO must not claim readiness from unknown evidence.

| Work | Priority | Deliverable and acceptance |
| --- | --- | --- |
| WP5-A | P0 | PR-wide audit; fix critical findings with regression tests |
| WP5-B | P0 | append-only approval generations, prior seal and attempt history, cross-generation duplicate and cap checks; no renewal by reset |
| WP5-C | P0 | bounded local capability/observation contract; exact model, target, readiness, prompt and one media attachment, unknown fails closed |
| WP5-D | P0 | assisted staging with operator submission; no implicit second submission |
| WP5-E | P0 | immutable pre-submit intent and single-dispatch fence, target recheck, no live AUTO until separately validated |
| WP5-F | P0 | sequential orchestration using existing reservations and verified settlement, bounded next action |
| WP5-G | P0 | graceful pause, emergency stop, restart recovery, stale-lock review; no deletion of claims or unverified process termination |
| WP5-H | P1 | integrated transcribe CLI (prepare/run/status/pause/resume/recover/review/export/doctor/history), metadata only |
| WP5-I | P0 | synthetic 2/6/12/30/180/720 chunk cases, real synthetic FFmpeg multi-clip tests, interruption/focus/timeout/429 injection |
| WP5-J | P0 | Windows and Ubuntu full CI, public audit, offline acceptance with zero provider calls |

Implementation order A, B/C, D/E, F/G, H, I/J. Approval to develop
is not approval to submit requests. Target architecture: private
input -> physical planner -> immutable approval -> sequential
controller -> verified staging -> submission intent -> at most one
application dispatch -> original traces -> receipt/settlement ->
private review-required export. Each prior generation and reservation
remains auditable. The generation mechanism must preserve cumulative
counts, block unresolved/pause states, check exact binding identities
and reject duplicate source-window/model/prompt and media/model/prompt
identities. No reset by creating a new directory or automatic quota
renewal within the governed root. Other roots and direct AGY invocations
remain outside application control.

For normal execution the goal is one initial approval, zero per-chunk
operator actions. For uncertain UI or response evidence fail closed,
preserve the attempt and require review rather than guessing. Do not
claim exactly-once provider delivery. Graceful pause stops before the
next reservation after current settlement; emergency stop preserves
uncertain attempts and does not imply provider cancellation. Actual
AUTO capability is unknown. Separate future gate WP5-K: no-submit
local capability check first; at most two separately approved calls
proposed for sequential automatic integration, second only if first
settles. No such calls are currently approved.


### WP5 initial offline implementation and audit findings

The initial comparison of the pinned WP4 head with main enumerated
77 commits and 14 changed files. This increment audits the highest
risk production dispatch/settlement path first, not a completed
line-by-line PR audit. Production row_report now rejects orphan
response/receipt/trace evidence when no per-clip claim exists.
Production settlement requires an allowed session-trace capture
source, both original trace aliases with the matching input envelope,
and explicit policy permission for FULL_PRIMARY. This is local
evidence correlation, not a media-byte ingress proof. Historical
research capture readers are unchanged. WP4-J FULL_PRIMARY satisfies
the previously required content/media envelope rule; its private
archive has not been independently reopened here.

WP5-B: wp5_authorization.preview is a read-only next-generation
proposal over the sealed legacy WP4 policy. It refuses an unresolved,
paused or still-pending prior generation, verifies the existing
reservation/settlement inventory, fingerprints the previous policy
and terminal records, checks all staged new inputs for duplicate
source/media identities and caps, and returns a proposed SHA.
No policy or reservation is created. It does not yet support an
actual append-only approval commit, closing unstarted old slots,
multiple committed generations, cross-generation result reuse or
live dispatch. Existing policy/seal bytes are preserved.

WP5-C/E/F/G/I: wp5_automation defines a pure fail-closed observation
predicate and a synthetic-only durable sequential event journal.
Exact process/window identity, model/effort, foreground, readiness,
no dialog or prior submission, and actual observed prompt/media
hash and attachment count are required by the synthetic contract.
No real observation adapter is supplied. A fresh observation is
required at the simulated submit-intent boundary. Missing fields
are UNKNOWN; mismatches stop before simulated submission.
The journal exclusively creates canonical, hash-linked events with
synthetic evidence from RESERVED through SETTLED; it replays and
validates deterministic observations from disk, blocks any partial
attempt on restart, and resumes only at a settled boundary. Graceful
pause is simulated at a settlement boundary. It never launches a
window, invokes a model, presses a key, creates a production claim
or authorizes live execution. Whole-directory rollback or removal
of a journal suffix is not detected by a standalone hash chain;
production append-only authority must address durable head/rollback
and cooperative lock ownership separately. Fixture roots must be
isolated from existing production/research roots.

    python -m ytresearch.wp5_automation validate --chunks 12

The CLI uses a disposable temporary fixture. Tests exercise all
seven interruption boundaries, missing/mismatched UI observations,
mode-specific simulated operator actions, graceful pause/resume,
changed or missing intermediate events, generation preview against
the real WP4 inventory via mocked TUI, and 2/6/12/30/180/720
synthetic chunk scenarios. These are not actual AGY or long-video
runs. No live AUTO integration, production generation migration,
real lock recovery, actual assisted staging, or final user CLI
has been implemented by this increment. WP5-A–J are not accepted
until the remaining contracts and full CI pass.


WP5-H initial CLI is available as an offline subset:

    python -m ytresearch transcribe doctor
    python -m ytresearch transcribe validate --chunks 12
    python -m ytresearch transcribe history --root PRIVATE_OUTPUT
    python -m ytresearch transcribe status --root PRIVATE_OUTPUT --plan PLAN_ID
    python -m ytresearch transcribe preview --root PRIVATE_OUTPUT --plan NEXT_PLAN_ID --max-total-calls N --model-cap EXACT_MODEL=N --mode AUTO

Doctor performs local executable/dependency discovery only; actual
AGY version, UI capability and automatic submission remain unknown.
History and status reuse the WP4 readers; preview never grants approval.
No run, approve, resume or live input command is registered in this
new interface. The existing WP4 manual CLI remains separately gated.
The CI now includes an independent 12-chunk synthetic rehearsal in
addition to the full unit suite. No user command is required during
this development increment.


### WP5 development tranche: no intermediate operator verification

Owner confirmed that intermediate local operator verification is
omitted. Consolidate required local capability checks and final
acceptance instructions into one procedure after WP5-A–J offline
implementation and CI pass. No new model calls, no user-side
execution during development, no main merge. Actual WP5-K
submission requires a separate bounded authorization.

WP5-B increment: the original WP4 policy and seal are immutable
generation zero. New MANUAL-only approval generations are appended
under the existing production root, with separate record seals,
the predecessor policy SHA and a digest of all earlier terminal
reservation/settlement/review/rate records. Each approved scope
binds the exact planned media identities and model caps. Preview
remains non-authorizing; commit requires explicit confirmation,
actor/reason and the freshly recomputed proposal SHA. The commit
does not submit a request. Legacy production run still requires
an explicit live flag and the active policy SHA. The inventory
checks all generations, historical bindings, terminal status,
caps and global duplicate source/media keys; the active generation
has its own remaining budget and cumulative usage is reported.
Historical pending attempts cannot be abandoned by appending a
generation. No ASSISTED or AUTO approval until the real observation
adapter is validated. Removing only a generation or seal blocks
inspection, and removing both after an attempt leaves an untracked
claim/reservation that also blocks. Coordinated full rollback or
deletion of unused generation plus seal is outside the cooperative
filesystem guarantee. Missing or partially written seals fail
closed, not automatic reset. Existing 100-plan root limit remains.
Cross-generation reuse of identical completed output is not yet
automated; duplicate submissions are blocked.

WP5-G increment: cooperative run-specific graceful pause requests
are bound to a random run identifier, the immutable run start record
and the current controller lock token. A request is only a request
until acknowledged at a reservation boundary. A request arriving
during an attempt permits that attempt to settle, then prevents
the next reservation. Each run records start/end and actual reserved
and settled counts. Resume of pending work uses a fresh run under
the same active policy and explicit existing live gate. Controller
cleanup refuses to unlink a changed ownership token. This is not
an OS security boundary or provider cancellation; hard-kill/stale
lock recovery, emergency stop orchestration and live submission
intent integration remain open.

New offline CLI additions: prepare (existing local source manifest
only), export, approve (explicit confirmed MANUAL generation
scope; no call), and pause (run ID, cooperative request). No user
execution is required now. New run/resume CLI remains intentionally
unregistered until integration. Local preparation does not obtain
new YouTube content. Regression tests exercise three consecutive
generations with synthetic captures, approval SHA and mode fences,
historic record tamper, generation deletion, cooperative pause
during a mocked production attempt, subsequent pending-only resume,
and changed lock ownership. CI #205 passed public audit and Ubuntu;
Windows was canceled by newer commits, not a test failure. Do not
claim acceptance until the latest full matrix is green.


### WP5 offline continuation: manual intent, observer and unified CLI

WP5-A/E: the managed live_job path now persists an exclusive
manual-submit intent after staging, before asking the operator to
press Enter. It binds the active reservation permit, claim hash,
batch/media identity and hashed stage window identity. It is NOT
proof of readiness, focus, actual attachment bytes, automatic
submission or provider ingress. New settlements with this intent
pin the intent and live-pilot evidence hashes; historical WP4
settlements retain their original format. New approval generations
require the intent. Recovery may bind an already saved intent
to verified traces; it never creates a replacement intent or
submits a request. No existing private WP4-J data was modified.
Timeout tests verify that a pending intent is not replayed.

WP5-C: wp5_observer implements a Windows read-only terminal-host
identity and foreground observation plus bounded UI Automation
ControlView traversal. The PowerShell command is static, accepts
only a validated HWND through its child environment, reads only
control/pattern availability counts (128-node cap, 12-second
subprocess timeout), and does not print or persist accessibility
text. It does not launch AGY, change focus, use the clipboard,
click or type. Terminal process identity is not AGY child identity.
Before/after identity must agree. Readiness/model/effort/prompt/
attachment/media/prior submission stay UNKNOWN even if text or
value patterns exist. Real Windows accessibility capability has
not been observed yet. No ASSISTED or AUTO live mode was enabled.
Tests use mocked window metadata and subprocess outputs on both
OSes; they are not actual Windows UIA execution tests.

WP5-H: the unified transcribe interface now also exposes observe,
recover, review, resume-rate, explicit MANUAL run/resume, and
acceptance. run/resume wrap the existing production_controller
with required active policy SHA, bounded new-call count, explicit
MANUAL mode and --authorize-live. This code is not authorization
to run it. No real approval was committed or live request issued.
Optional doctor --check-agy-cli performs the existing bounded
version/help preflight only. Acceptance verifies a settled local
archive and an isolated synthetic rehearsal; it creates no
approval or reservation and does not establish live UI capability.

    python -m ytresearch transcribe acceptance --root PRIVATE_OUTPUT --plan HISTORICAL_PLAN_ID --chunks 12
    python -m ytresearch transcribe observe --hwnd HANDLE --window-token AGY_WP1_0123456789AB

These commands are examples for later consolidated local
verification, not current required user actions. WP5-D real assisted
staging, WP5-E actual automatic submit/transport, trusted pre-submit
observations, hard-kill stale-lock recovery, long real multi-clip
operation and final WP5 acceptance remain open. No fixed sleep,
clipboard hash or terminal title is sufficient to enable AUTO.
The existing MANUAL route remains supported. The PR-wide audit is
not yet complete. Intermediate CI #218 audit/Ubuntu passed;
Windows canceled by newer commits. Full acceptance requires
latest complete matrix. No additional AGY call or main merge.


### WP5 offline continuation — recovery and sequential safeguards

The prior pinned CI #229 is green on both OSes and public audit.
No new AGY submission, private archive mutation, user-side test,
or main merge was performed in this increment.

WP5-G: a managed live_job now records the already observed stable
trace-pair proof after saving both original trace aliases, before
attempting window closure. New settlements pin this proof and
manual-intent/evidence hashes; older WP4 receipts are not rewritten.
An authorized FULL_PRIMARY response can be recovered after closure
failure only if its original stability proof is preserved, or the
previously supported original live-pilot evidence exists. No
stability evidence is manufactured from a malformed alias. If
snapshots were never saved, recover with an explicit same-session
attestation and operator closure confirmation can examine the
unique new local session since the original baseline, with two
independently agreeing valid responses and repeat byte checks.
No degraded alias is accepted in that recovery path. Existing
snapshots must match; recovered provenance is pinned in settlement.

Emergency stop uses a run-bound immutable request and checks
before reservation, staging, manual submit invitation and during
response polling. It stops at the next cooperative checkpoint;
blocking operator input or external subprocess work may delay
acknowledgment. It never kills AGY, asserts provider cancellation,
or refunds a reservation. A request received during an operator
Enter action cannot undo it. Review or recover the attempt before
resuming. The older graceful pause continues to settle the current
attempt before stopping. A Windows stale-lock review may release
a versioned local controller lock only with exact hash, locally
confirmed ownership, operator confirmation of inactive sessions,
and OS confirmation that the owner PID is not running. Archive
the original lock and review before release, keep claims and
reservations, and refuse a changed lock or unknown/running PID.
The cooperating controller also checks the separate review guard.
Opaque legacy locks and interrupted review guards still require
manual investigation. These are not cross-machine or provider
security guarantees; all Win32 liveness tests here are mocked.

WP5-E/I: the isolated synthetic journal now invokes a separate
one-shot synthetic transport after verifying its persisted intent
and taking a fresh observation. The simulated dispatch counter is
distinct from observed submission count. Focus/process/observation
changes between intent and dispatch block input; a simulated
ambiguous submission leaves intent unresolved and forbids replay.
The transport cannot operate on actual AGY or production records.
Added a twelve-chunk mocked production-controller pause/resume,
settlement, export and duplicate-fence test (one-hour equivalent),
plus recovery, lock and observation regression tests.

WP5-C/H: optional observe --inspect-prompt probes only bounded
focused non-password UIA Edit TextPattern content in memory and
compares its SHA-256 to the fixed public prompt. It returns counts
only, not content, and cannot establish AGY's actual prompt or
media identity. Default observation remains metadata-only.
The acceptance command optionally includes CLI version/help and
one selected window observation (both HWND and exact window token
required). It does not launch a window or authorize live execution.
The following are CLI examples, not current instructions to run:

    python -m ytresearch transcribe stop --root PRIVATE_OUTPUT --run-id RUN_ID
    python -m ytresearch transcribe lock-status --root PRIVATE_OUTPUT
    python -m ytresearch transcribe recover --root PRIVATE_OUTPUT --plan PLAN_ID --chunk INDEX --operator-closed --same-session-confirmed --actor ACTOR --reason REASON
    python -m ytresearch transcribe acceptance --root PRIVATE_OUTPUT --plan HISTORICAL_PLAN_ID --chunks 12 --check-agy-cli

Actual Windows UIA behavior, trustworthy AGY child/model/readiness/
attachment observations, real ASSISTED and AUTO transports, and
their actual integration into managed production dispatch are not
yet validated or enabled. WP5-A PR-wide audit is not complete;
the changed-file inventory at c04d4da was 21 files, 133 commits
ahead of main. Existing MANUAL execution still requires explicit
authorization. Previous generation closure with unstarted slots
and automated cross-generation reuse remain open. Final WP5-A–J
acceptance requires completing these gaps and a green final CI,
not only the previous green matrix. Continue to defer all local
operator verification to a single final procedure.


### WP5 offline continuation — approval retirement, exact reuse and final probe

CI #250 failed both OSes at Python compilation: the observer edit
accidentally duplicated source following the PowerShell regex. Fixed
the literal regex and removed the duplicate source in 7998762.
Do not count the failed run as acceptance. Subsequent changes require
a complete green matrix.

WP5-B: explicit close-approval permanently retires all unstarted
slots of the current policy. It requires the active policy SHA and
operator confirmation, refuses unresolved or paused attempts, and
writes an immutable closure plus a separate seal. Closed unstarted
windows are marked missing, never claimed or counted as consumed.
Unused budget is revoked, not credited to the next generation.
Prior closure records are included in successor history digests.
The closure and seal must match; coordinated whole-root rollback
is outside this cooperative filesystem guarantee.

Exact reuse links a not-yet-approved plan's staged window to a
settled COMPLETE source capture only when source/window/model/prompt
and exact media/model/prompt identities match. A link pins original
settlement and response hashes. No response bytes are copied into
a fabricated new receipt; no new claim/reservation. The production
inventory checks the source and link on every validation. New
generation approval binds the reuse list digest and counts only
unreused windows; all-reused plans require no new approval.
Status/export distinguish reused captures and preserve provenance.
Partial responses, failed attempts, mismatched source/media and
unresolved histories do not authorize reuse or a retry. Old
generation records without reuse digests retain their original
format. New reports may have a new export hash; old exports remain.

WP5-C/H: the explicitly opt-in transcribe probe command prepares
an independent two-second synthetic local clip in a fresh diagnostic
root, checks the pinned AGY CLI version/flags, stages via the
existing operator READY path, performs read-only observer inspection
and attempts verified window closure. It does not send Enter and
its diagnostic trial is barred from legacy/live dispatch. Never
submit in the diagnostic window. New-session trace shapes are checked
after closure; no user/model rows observed is not independent
provider-usage verification. No real probe was run during this
development. The operator must not run it until the final consolidated
procedure. Actual AGY child identity, readiness, model, exact
attachment bytes, and trusted prompt binding remain UNKNOWN;
ASSISTED and AUTO are disabled, not silently downgraded. This
is a capability investigation, not a model-free proof of live
automation. The probe may require manual window closure on errors.

New CLI examples (not current required operator commands):

    python -m ytresearch transcribe close-approval --root PRIVATE_OUTPUT --policy-sha256 SHA --actor ACTOR --reason REASON --confirm-close
    python -m ytresearch transcribe reuse --root PRIVATE_OUTPUT --plan NEW_PLAN_ID
    python -m ytresearch transcribe probe --diagnostic-parent SEPARATE_PRIVATE_DIAGNOSTIC_ROOT --confirm-no-submit --inspect-prompt

Regression tests cover closing a partially consumed generation,
blocking unresolved closure, exact reuse with mixed new/reused
windows, all-reused plans, missing closure seal, tampered reuse
scope, generated diagnostic media and no-live-dispatch fences.
No additional AGY requests, real approval closure, private archive
mutation, or main merge occurred. Real ASSISTED/AUTO transport
and full PR-wide audit remain open; the offline foundation must
not be labeled complete merely because the synthetic scenarios pass.


### WP5-C P0 incident and live model quarantine (2026-12-01)

Owner-provided Windows AGY 1.5.16 no-submit diagnostics supersede the
previous unverified diagnostic status. Two attempts: the first stopped
before staging; the second closed normally. No new session, user row,
model row or script submission was observed; provider usage remains
unverified. The existing production history and response hashes were
reported unchanged (one consumed/reserved, zero remaining).

The second screen showed the requested historical Flash Medium no longer
available and AGY selecting Gemini 4 Neon (High); effort was reported
unsupported. This is evidence from one environment, not a verified global
model catalog. Do not automatically adopt Neon or infer CLI IDs from UI
labels. Original operator reports Y Y Y Y Y are preserved; screenshot
reassessment N Y Y U Y is separate. One MP4 attachment indicator and the
prompt were visible, but byte identity and blocking-dialog state were not
established. Win32 identity and foreground checks passed; UIA saw 31 nodes,
9 TextPatterns, 0 ValuePatterns and 0 Edit nodes. Current prompt identity,
AGY child identity, actual effort and attachment identity remain machine-
UNKNOWN. No actual ASSISTED or AUTO capability was demonstrated.

P0 mitigation: new live execution in the WP4/WP5 production controller
is quarantined before reservation, including MANUAL run/resume; legacy
research staging/live jobs and headless context submissions are fenced at
their actual dispatch boundaries. Historical model IDs and archive/reuse/
recovery formats remain unchanged. The isolated explicitly no-submit
probe remains diagnostic only. No new model is allowed on the basis of a
CLI flag, help/version, operator READY or a historical allowlist. This is a
hard block, not a completed actual-model detector. Next: bounded general
TextPattern evidence, trusted current input/child identity, a no-call model
catalog investigation and per-submit revalidation before enabling any live
mode. ConPTY is a candidate only; media ingress compatibility is unproven.
No new owner approval, provider call, private artifact or main merge.

P0 observer expansion: opt-in prompt inspection also collects bounded
GetVisibleRanges and selection-presence metadata from non-password,
on-offscreen TextPattern providers regardless of Edit control type.
Limits: 128 nodes, eight visible ranges per node, 4096 characters per
range, 32768 characters aggregate; incomplete reads are counted.
Only per-node candidate counts for fallback/unavailable/effort warnings,
model labels and media indicators leave PowerShell. Visible provider
ranges can contain earlier output or omit the current input; no candidate
is proof of effective model, effort, attachment bytes, prompt or readiness.
Actual model and effort remain UNKNOWN; the isolated diagnostic reports
requested identity separately. Synthetic submission faults cover model,
effort, unavailable, fallback, and changes after durable intent without
changing persisted v1 fixture records. Real Windows UIA execution,
ConPTY, verified model catalog and trusted transport remain unverified.

Additional P0 audit: historical direct native-media and blind-audio
experiment scripts have independent submit paths using the old Flash ID.
New submissions through those paths are fenced; dry runs, archive review
and no-submit diagnostics are preserved. The generic legacy Agy agent
adapter is separate from WP5 and has not been granted live authorization;
its dispatch/retry path still requires a broader PR-wide audit. Do not run
it as a workaround. The WP5 doctor opt-in reuses only the already-known
version/help checks, exposes bounded lexical Gemini ID mentions, and
leaves model availability and per-model effort support UNKNOWN. A mention
or example is not a verified catalog. No guessed model-list command is run.

ConPTY feasibility review (Microsoft Learn): CreatePseudoConsole exposes
separate input and output pipes carrying UTF-8 and VT control sequences.
A custom host must reconstruct screen state, handle split sequences,
track process/session ownership and implement input/display handling.
It is not an attachment API; existing Windows Terminal clipboard/file-drop
MP4 ingress cannot be assumed to work with a custom host. Next test would
use a synthetic terminal child without AGY, then separately verify native
media compatibility before considering a real adapter. References:
https://learn.microsoft.com/en-us/windows/console/createpseudoconsole
https://learn.microsoft.com/en-us/windows/console/creating-a-pseudoconsole-session
https://learn.microsoft.com/en-us/windows/console/console-virtual-terminal-sequences

WP5 P0 legacy adapter fence: Agy.run and direct Agy._invoke now reject
unverified live models; both multimodal direct entrypoints have the
same preflight fence. Archive-only replay remains separate. Automatic
retry slots are removed from the generic adapter. The known CLI flags
and update-disable environment are preserved for a future reviewed
transport. No existing research receipts or approval are changed.

WP5 consolidated differential no-submit verification:
A single explicit transcribe verify-local command checks the existing
settled archive, runs one isolated synthetic diagnostic window with
READY-before-staging and STAGED observations, then checks the production
history and archive status again. Existing immutable reports may be
materialized by those status checks; approvals/claims/settlements are
not modified. Diagnostic phase observations are retained separately;
raw screen text and process command lines are not returned. The observer
counts compact public-prompt candidates, footer-shaped model labels,
warning candidates and attachment indicators; it compares before/after
only when bounded UIA coverage and window checks permit. A separate
bounded Windows CIM census looks for the unique managed launcher token,
its descendant candidates and named agy.exe processes, recording only
counts and process-creation identity hashes. Wrapper processes, races,
scrollback, duplicate providers and incomplete readings remain UNKNOWN;
no candidate proves effective model, current prompt, or attachment bytes.
Multiple managed windows or named AGY process candidates stop the probe.
Actual GUI submission stays quarantined in every mode. This single
local procedure is still a no-submit capability investigation, not an
acceptance of real automatic transcription or verified provider usage.
Do not run it until the offline regression CI is green and the owner is
ready for the consolidated diagnostic. No repeated historical rehearsal
or real model submission is needed by this command.

WP5 final local diagnostic extension:
The combined verify-local command supports an explicitly selected alternative
candidate model (Argon/Carbon/Neon high), bound in a v2 synthetic scope
marker. No model is declared available, and old v1 Flash probe markers
remain interpretable. The diagnostic operator can optionally record five
bounded Y/N/U declarations after staging, separate from automatic evidence.
The native ConPTY smoke is opt-in and starts only a fixed isolated Python
child, with no AGY, input, network operation or media attachment. It checks
bounded output transport and teardown; the small VT fixture renderer is
not a general terminal emulator or proof of AGY input. Unsupported native
transport, missing marker or truncated output is UNKNOWN. These diagnostic
results do not unlock any live mode or alter the production ledger.

WP5 diagnostic failure classification follow-up:
UIA and process census use static UTF-16LE encoded PowerShell source and
no new console on Windows; UIA runs in STA. The observer records bounded
failure reasons without raw stdout, stderr, window text or process arguments.
Same named-child candidate hash is reported separately from actual AGY
identity. ConPTY synthetic worker failures distinguish startup, timeout,
nonzero exit, temporary-directory cleanup, output limit and invalid JSON.
Windows CI prints only the synthetic status and bounded reason; UNKNOWN is
not transport success. These changes do not recover missing historical
observations or permit any live submission. Model IDs and effort flags remain
historical plan identities pending verified CLI model-selection semantics.

WP5 integrated offline evidence review:
Official references: https://antigravity.google/docs/cli/headless/ and
https://antigravity.google/docs/cli/commands/effort and
https://antigravity.google/docs/cli/statusline/ describe variant slugs,
base-plus-effort syntax and structured statusline data. Documentation is not
account availability or proof of the installed CLI's behavior. The observed
legacy Flash and Argon combinations remain quarantined. Historical model
identities and approved plan hashes do not change. The new offline-review
command accepts optional --report, --catalog, --statusline and --model;
it only reads supplied bounded artifacts, outputs sanitized candidate evidence,
and never launches a process, configures a statusline, requests a catalog or
unlocks live modes. No real diagnostic evidence belongs in the public repo.
Synthetic submission tests also reject changed window, prompt, media, dialog
and prior-submission evidence after intent, and detect per-chunk mode changes
even when the event is rehashed. The native AGY adapter remains unverified.


## Integrated WP5–WP6 roadmap

Decision recorded 2026-12-01. Verified baseline: commit
1b86fccebadedea38cf708a7f349443f5bdfef9a, CI #272, public audit PASS,
Ubuntu 686 pass/1 platform skip, Windows 687 pass. Native ConPTY synthetic
status UNKNOWN (WORKER_INVALID_JSON), not transport acceptance. The owner
completed the consolidated no-submit Windows diagnostic; no new session or
user/model rows observed, window closed, one previous reservation consumed,
zero remaining. Operator model label mismatch (Argon requested, Neon
shown); UIA incomplete; process candidates continuous; effective model,
prompt/media identity and provider usage remain unknown. Do not repeat that
diagnostic or rewrite its artifacts. No model submissions, approval changes,
private runtime mutations or main merge are authorized by this roadmap.

WP1–WP3 research is closed within the sampled evidence; WP4-J is a single
300-second structural integration result, not long-video accuracy proof.
300s efficiency / 120s quality, zero overlap and complete physical coverage
remain planning profiles. No automatic fallback, retry, correction, partial
splice or new default model. Retain original model IDs and response hashes.
The old Phase 5 synthetic analysis worker is not WP5 transcription.

| Work | Required deliverable | Gate / status |
| --- | --- | --- |
| WP5-A | PR-wide safety and compatibility audit | Open; review all changed files and reachable submit paths, not merely CI |
| WP5-B | Immutable approvals, exact reuse, closure and budget history | Implemented offline; preserve exhausted legacy approval |
| WP5-C | Model/effort, session/process, readiness and prompt/media identity | Open; structured state preferred, fail closed on unknown |
| WP5-D/E | Assisted and auto submission transport, durable intent and fresh check | Synthetic contract implemented; real adapter blocked |
| WP5-F/G | Sequential scheduling, pause, stop, recovery | Offline implemented; real sequential acceptance pending |
| WP5-H/I/J | CLI, synthetic scale and fault tests, offline audit and CI | Implemented subsets; baseline green, final audit open |
| WP5-K | Actual Windows no-submit capability and sequential acceptance | Prior diagnostic completed but capability not accepted; future separately authorized checks only |
| WP6-A/B | Unified input and explicit source validation | Offline URL/ID-to-cached-manifest and local MP4 implemented; acquisition integration pending |
| WP6-C/D | Immutable planning and user-facing control | Offline workspace planning/staging implemented; reuse existing approvals and run CLI, no new live route |
| WP6-E/F | Progress and recovery | Workspace status and existing WP5 controls; real operation pending |
| WP6-G/H | Original/derived separation, coverage and export | Review-required TXT/Markdown/JSON bundle, quality and provenance implemented; restoration remains opt-in future work |
| WP6-I | Multi-video operation | Bounded multi-plan status implemented; live queue not enabled |
| WP6-J | End-to-end validation, documentation, release review | Offline tests first; actual integration and explicit merge approval pending |

Order: WP5-A audit, WP5-C evidence/transport investigation and WP6-A–I
offline implementation in parallel; complete regression/public audit; then
only the remaining necessary Windows capability check. Actual integration
requires a new explicit budget and verified model/input contract. At most
two calls are proposed for WP5-K, second only after first settles; neither
is authorized. WP6-J final acceptance depends on WP5-K or an explicitly
approved narrower manual-only product scope. ConPTY/UIA/ACP/Statusline are
candidate means, not all required deliverables. Do not replace native MP4
ingress with text-only Headless or assume ACP media support. No GUI or web
dashboard, cloud service, multi-account scheduling or automatic fallback.

### WP6 offline workspace commands

Examples only, no current operator action required. Existing private source
and output roots are required, never a Git checkout. For a cached YouTube
source supply exactly one verified manifest; its video ID must match the URL
or ID. No network fetch or arbitrary search. For local MP4 supply a relative
path inside the source root; generate a separate content-addressed single-input
manifest with a local synthetic identifier (not a claimed YouTube ID).

    python -m ytresearch transcribe workspace-plan --root PRIVATE_OUTPUT --source-root PRIVATE_SOURCE --video VIDEO_ID --manifest data/manifest.json
    python -m ytresearch transcribe workspace-plan --root PRIVATE_OUTPUT --source-root PRIVATE_SOURCE --local-media media/sample.mp4 --profile efficiency --stage-media
    python -m ytresearch transcribe workspace-status --root PRIVATE_OUTPUT --plan PLAN_ID
    python -m ytresearch transcribe workspace-batch-status --root PRIVATE_OUTPUT --plan PLAN_ID --plan OTHER_PLAN_ID
    python -m ytresearch transcribe workspace-export --root PRIVATE_OUTPUT --plan PLAN_ID

Planning may write private immutable plans, optional staging uses the existing
FFmpeg physical planner and lock. A plan's calculated required primary slots
are not approval; optional max-calls is only a plan ceiling. No claim,
reservation, approval or provider action is created. Workspace status uses
validated WP4 inventory and distinguishes capture coverage from self-reported
COMPLETE coverage and source-faithfulness. Multiple plans are bounded, unique
and do not imply a pooled budget. Exports are content-addressed private bundles
with original response text, physical spans, missing/noncomplete flags,
provenance and a final hash manifest. No automatic restoration or fabricated
word timing; Markdown displays transcript text as literal indented blocks.
Partial exports remain review-required. Existing WP4 exports are unchanged.

CI #273 detected a synthetic URL-userinfo string in the WP6 test via the
unchanged public email-pattern audit. The test now constructs that invalid
URL from separate literals; the audit is not weakened. No real address was
present. ConPTY synthetic worker result IPC now uses a bounded exclusive
result file in the parent-created temporary directory instead of stdout.
Missing, malformed, oversized and failed-worker results remain UNKNOWN;
this change does not establish actual AGY transport or model capability.

WP5-A direct-provider audit increment: historical video_evidence Gemini
Interactions URI calls bypassed the AGY model fence because they use a
separate provider client. New calls now hard-stop before constructing or
invoking that client, including injected clients. Exact historical checkpoint
reuse remains before the new-call path. Synthetic tests patch only the
fixture gate; a negative test proves zero client interactions. This is
not completion of the entire PR-wide audit.

### WP5 structured observation and WP6 offline workspace increment

CI #275 passed Ubuntu 693/694 (one platform skip) and Windows 694/694;
ConPTY result IPC now parses, but native synthetic evidence remains incomplete.
Official sources: https://antigravity.google/docs/cli/statusline/ and
https://antigravity.google/docs/cli/acp/ plus
https://agentclientprotocol.com/protocol/v1/initialization and
https://agentclientprotocol.com/protocol/v1/content. Statusline callbacks
receive JSON on stdin; ACP v1 negotiates text/resource, image, audio and
embedded context, not verified native MP4 ingress. No AGY process, settings
change, authentication or session/prompt dispatch is implemented here.
The bounded statusline-capture sink writes a redacted immutable slot (1–64)
only under an explicitly isolated private root; cwd/session/model are
candidate evidence. It is not automatically installed or wired to AGY.
The acp-review parser accepts a supplied initialize response and optional
session/new response only, rejects unexpected RPC messages, and never
sends a request. Matching labels and advertised capabilities never grant
live authorization. Actual transport and media identity remain UNKNOWN.
WP6 workspace-plan --video VIDEO_ID --use-cache reads the exact existing
private data/videos/VIDEO_ID/media_cache.json and validates video/audio bytes
before creating a single-input manifest. No network fetch, directory scan,
caption injection or external path import. workspace-progress reads an
explicit run's immutable control records without acquiring the controller
lock; active counts stay unknown. workspace-queue / workspace-queue-status
persist ordered content-addressed plan lists, not an executable queue or
pooled approval. workspace-verify-export validates a sealed bundle's five
artifact hashes and rejects missing or modified sealed output without repair.
No new model calls, private evidence changes or merge authorized.

### WP5/WP6 remaining offline integration

CI #276 Ubuntu 699 pass/1 platform skip; Windows still running at the
start of this increment. ACP v1 initialization and session setup references:
https://agentclientprotocol.com/protocol/v1/initialization and
https://agentclientprotocol.com/protocol/v1/session-setup. The new acp-fixture
exercises newline-framed in-memory RPC exchanges, with no prompt, external
server or transport. Error, timeout, version, response ID and permission
request cases stop without an automatic retry. This is not real ACP acceptance.
The statusline-draft command creates a DISABLED private settings fragment and
callback script; no global configuration changes. Bounded automatic callback
slots deduplicate unchanged candidate state and never overwrite/rotate. The
installed CLI's session-scoped configuration and shell invocation are still
unverified. See https://antigravity.google/docs/cli/statusline/.
WP6 workspace-acquisition-plan generates a private immutable single-video
plan; workspace-acquire requires an explicit --confirm-download before any
new network download. It uses optional installed yt-dlp, fixed combined MP4
format, no playlist, no config/plugins/cookies, no application retry, bounded
wall time and post-download size/stream validation. See https://github.com/yt-dlp/yt-dlp.
The size option is not a hard disk quota. Network acquisition was not executed;
fixture tests replace the downloader and validate receipt/reuse/no-replay.
The production controller now records informational reservation/settlement
boundaries pinned to the run start and exact ledger record hashes. Failure to
write a boundary stops the run with the reservation preserved; observations
are lower bounds, not provider counts or authorization. Existing records
without checkpoints remain valid. Integration fixtures cover plan, queue,
export and verify without live requests. All actual-model gates remain closed.

Review hardening: lock-free progress readers ignore only the exact unpublished
atomic temporary filename pattern, never remove temporary files, and reject
unexpected committed names. Export size limits apply before sealing and
Markdown normalizes CR/LF for literal rendering only. Acquisition receipts
bind the exclusive intent and bounded downloader ID evidence; stdout is
written to an isolated file rather than captured into unbounded RAM. Existing
unsealed acquisitions remain blocked, with no automatic replay.

### WP5-A / WP6 cross-cutting audit (2026-12-01)

Baseline febb06eeeebfdd99ba8ea0418d0defec5d719c58, CI #278: Ubuntu 705 pass,
1 platform skip; Windows 706 pass; ConPTY UNKNOWN (incomplete synthetic
 evidence). All 44 changed-file paths were inventoried and retrieved for a
risk-focused review of dispatch, persistence, validation, fixture tests,
public CI and documentation. This is not independent exhaustive formal
verification. Findings and fixes:

- Timed pilot historically created a claim before the model fence in
  stage_window. Check the same hard fence before environment/preflight and
  again immediately before creating the claim; exact boolean authorization.
- Reject nested Git worktree targets in research paths and manifest asset/
  output validation. Reject duplicate JSON keys and nonfinite constants in
  manual manifest/receipt readers; no historical artifact rewriting.
- Statusline and synthetic journals reject production ancestry, not only
  the selected directory. Automatic callbacks skip unmatched workspace
  state, and use a unique durable ownership token before removing a lock.
- Differential candidate hashes must be canonical SHA-256 and counts exact
  integers. Reject contradictory nested model/approval/input claims in
  historical diagnostic review, including bool masquerading as integer.
- Progress readers validate canonical reservation and settlement contents,
  run-policy/plan/chunk association and settlement-to-reservation linkage,
  not just a matching raw hash. A non-failure end record must have no
  unresolved reserved count. Progress remains nonauthoritative metadata.

New regression tests exercise these failures without model calls or network
media. Existing approvals, claims, diagnostics and transcripts are not
modified. All live gates remain hard-closed. Windows, actual AGY model/input
identity and real Statusline/ACP/MP4 transport remain unverified. New CI and
an updated pinned acceptance script are required before operator execution.

Legacy GUI audit follow-up: tools/agy_media_probe.py previously allowed
attachment-only runs to write fixed screenshot/status/manifest names and
launch a known fallback-prone model outside the managed diagnostic scope.
The old GUI route is now retired before any preparation or GUI action;
dry-run and historical analysis helpers remain available. The managed
wp5_capability_probe is the only retained new no-submit GUI diagnostic;
this audit does not authorize repeating it. Central research MP4 validation
and legacy lecture FFmpeg inputs now explicitly limit protocols to file,pipe,
matching the existing WP4 physical planner. This is a local-protocol fence,
not OS process isolation or a malicious-media sandbox.

### WP5 real ACP connection boundary / final acceptance plan

Baseline c2a84313791637d9dfc1ac27c4ac36532956d9f5, CI #280 passed Windows
712 and Ubuntu 711 (one platform skip). Local no-submit acceptance completed
on that baseline. Catalog evidence: Carbon, Hydrogen, Neon high exact rows;
account availability and actual selection still UNKNOWN. No completed
diagnostic or approval may be replayed. Actual native ConPTY marker absent.

Official contracts: https://antigravity.google/docs/cli/acp/ and
https://antigravity.google/docs/ide/extensions/acp/;
https://agentclientprotocol.com/protocol/v1/content and
https://agentclientprotocol.com/protocol/v1/session-config-options.
ACP stdio real connection adapter implements only initialize and optional
session/new with empty MCP list. Explicit confirmation, native executable,
new isolated empty workspace, exclusive attempt, bounded frames/notifications,
timeout, exact child shutdown and redacted immutable report. Real startup
can use cached credentials/network and create AGY-owned logs or sessions.
No auth, tool response, model selection mutation, prompt, retry, or fallback.
The fixed Python stdio peer exercises the same transport in offline CI.
No actual AGY connection performed during development.

Statusline is TUI-scoped in public documentation, not confirmed ACP-scoped.
The existing disabled draft remains disabled; correlate a supplied candidate
slot only if workspace, requested model, session digest and version match.
Even matching labels never certify effective provider model or media ingress.
The native ACP v1 content union has no standard video block. Neither audio
nor generic embedded resources are proof of native MP4. Do not send an
audio/text-only substitution or invent an extension. Model selection and
generation remain hard-blocked.

WP6 conservative Windows new-export path budget counts UTF-16 units including
the actual immutable temporary filename structure. Fail before bundle
publication, suggest shorter private root; existing sealed reads unchanged.
This mitigates, but does not prove the cause of, the prior local path failure.
Reject URL control characters and duplicate blank watch IDs.

Final acceptance design (not executable live approval):
1. Pin successful CI and commit; reuse sealed baseline local report, check
   production history/approval unchanged, isolate a short private work root.
2. With explicit no-prompt connection authorization, run one ACP handshake
   and optional empty session, record declared capabilities and session model
   / effort candidates. No automatic login, settings edit or retry.
3. Stop unless a documented and locally verified MP4 input contract and
   effective model/effort pre-submit evidence exist. If unsupported, select a
   separately reviewed alternative; do not auto-switch transport or model.
4. After implementation and separate explicit approval, pin one new 300s
   source window, model, effort, prompt, media SHA, transport, prior budget
   and approval generation. Require both --sandbox and
   --dangerously-skip-permissions for actual generation; reserve before
   dispatch, capture raw response and settle. A second distinct chunk may
   be separately authorized only after first settlement, to prove sequential
   behavior. Stop on uncertainty, timeout, partial/invalid capture or mismatch.
5. Export original response with missing spans, verify sealed artifacts and
   history, report actual evidence separately from self-report. No automatic
   restoration, budget refund, retry, default model change or main merge.
   Until step 3 succeeds no executable final live script can be approved.

ACP follow-up: supplied-turn review uses bounded newline frames, same session
digest, one message identity, text chunks only, and exact end_turn response
ID. Thought chunks are not appended; tool requests, foreign sessions,
multiple message IDs, extra terminal frames and noncomplete stop reasons
block. Raw input is not rewritten, no settlement or prompt sender exists.
Configuration-change notifications invalidate initial label candidates.
Correlation checks model and effort labels separately; evidence is still
candidate-only and observed through the matched response, not ongoing state.
Windows export path budget uses the actual current PID and measures before
filesystem lookup; existing sealed bundles are read and verified, not rewritten.

Additional documented alternative: https://antigravity.google/docs/hooks/
describes a workspace .agents/hooks.json PreInvocation event with modelName,
lastUserInput, cwd and conversationId, and a terminationBehavior=terminate
response. No authenticated native MP4 digest or independent effort proof is
documented in that payload. A disabled termination-only private hook draft
now records at most one scoped redacted candidate and emits the constant
terminate response even on callback parsing or import failure. The synthetic
test invokes the generated Python callback directly, never AGY. Hook loading,
Windows shell execution, actual pre-provider timing and termination behavior
are not verified. Do not install, enable or submit a prompt on the assumption
that this guard works. Any future intentional hook-triggering submission
requires explicit authorization for possible provider ingress if the hook
is absent or fails. ACP model selectors now read flat or grouped choices,
retain only known variant/base and effort candidates, and treat base+effort
as a candidate combination, never account availability or selection proof.

CI #283 Windows regression follow-up: 722 of 724 unit tests completed
without errors; two export fixtures were rejected by the new conservative
Windows temp-path budget. Ubuntu passed 723 with one platform skip. Keep
the product guard and all export assertions unchanged. Workspace test
fixtures use the isolated Windows RUNNER_TEMP parent when available and
short directory names. The long-path integration regression invokes the
real Windows budget calculation on both platforms and verifies that no
export directory is published, instead of injecting a synthetic error.
No live calls, settings changes, history rewrites or approval changes.

### ACP selector delta after CI #284
The real no-prompt report established v1 initialize/session-new on AGY 1.5.16,
with image/embeddedContext true, audio false, known Carbon/Neon/Hydrogen base
choices and low/medium/high effort. Carbon was a comparison target, not set;
the initial model label differed. Reuse that evidence; no repeat of its probe.
ACP v1 https://agentclientprotocol.com/protocol/v1/session-config-options
specifies session/set_config_option and a complete configuration readback.
New explicitly confirmed selector probe pins the native executable SHA,
opens one fresh isolated empty session, changes at most model then effort
using exact advertised IDs/values, and reads back both settings. No-op
selectors are not sent. Duplicate selectors, target ambiguity, unrelated
settings changes, foreign notifications, conflicting config updates, errors
and timeout stop without retry. Known current base/variant and effort are
reported, not arbitrary private labels. Model/effort candidates are not
provider proof. No generation method exists; agent-owned setting persistence
and descendant cleanup are not verified. No model default changes or native
MP4 support are inferred. Actual selector mutation requires separate consent.

Final no-submit preflight verifies the existing physical-window binding,
both local MP4 copies, historical prompt hash and absence of a reference.
It does not relabel or reuse the old plan as a new executable Carbon plan.
It checks selector report structure, request count, session and readback
consistency, and confirms that the actual production model fence remains
closed. A separate supplied TUI-candidate comparison checks only one
explicit TUI session, never borrows ACP observations. Native MP4 delivery,
actual hook timing, effective provider model and real settlement remain
unverified. Configuration update conflicts and mode changes are rejected.
The final no-submit script reuses CI #284's sealed actual ACP report and
its historical baseline; runs only new selector and preflight tests;
pins the installed executable to the prior hash; and asks once for explicit
selection consent. No new generation, downloads, approval, hook installation
or prior connection replay. Actual selection is a new empty-session
configuration experiment, not a repeat of the earlier read-only connection.

### Final acceptance bounded release contract (after CI #286)
Actual user report FINAL_NO_SUBMIT_CHECKS_COMPLETE_LIVE_BLOCKED confirmed
Neon/high -> Carbon/high same ACP session, one set_config_option, no prompt,
17 local tests passed, executable unchanged, prior 300s input and history
preserved. Do not replay this connection. ACP audio false, native MP4 unknown.
Final acceptance is explicitly MANUAL, at most two separate staged 300s
Carbon High single-slot plans with distinct source assets and media bytes.
Plan two only if a second lawful existing local source is available; no
implicit download. Never relabel the old Flash plan; prepare a new offline
plan from the exact verified local clip and retain its source lineage.
release-preview binds plan/media/prompt hashes, original generation count,
policy and history digest, and cumulative reservations. No approval is created.
After an independently verified TUI live model/media contract exists, approve
slot one only via existing preview/commit, reserve once through existing
production controller, capture paired traces and settle. The release_scope
check inside production.run's controller lock enforces exactly one request,
correct approval generation and order; the existing hard model quarantine
remains intact. No accessible live CLI shortcut is added. Do not patch or
bypass the fence. After slot one, validate response COMPLETE self-report,
full-window human listening and critical terms/numbers/no material invention
with response/media-hash bound review; export the sealed bundle. Any partial,
unknown, mismatch, timeout, unsettled reservation or failed review stops.
Slot two requires a separate one-call generation after successful slot one;
no second slot if only one requested. Afterward release-audit rechecks the
original history and all new generations, exact settled responses, reviews
and export/capture identity. Structural acceptance cannot assert provider
model, MP4 delivery, AUTO capability or release readiness. No main merge
without explicit review. Existing closed/archive records are not rewritten.
A provider-confirmed model/effort and native media contract are still blockers;
operator declarations, ACP config readback or self-report cannot substitute.
If pre-provider proof is impossible, a separate owner decision on a tightly
bounded experimental exception is required; no such exception is implemented
or authorized. A blocked attempt never releases the reservation or retries.

Exact input clone: release-stage-exact uses the existing full 300s historical
physical window and source identity, verifies the explicit old media SHA,
creates a new Carbon plan and byte-identical MP4 copies without re-encoding.
Canonical lineage is retained and bound into release preview/audit. Existing
complete unstarted clones can be read; incomplete clones are not overwritten.
A second distinct, already available 300s source is optional; no download.
Release export audit checks the actual persisted response text in addition to
bundle/hash links. No new production approval is produced by staging.
Pinned TUI launch candidate is separate from live dispatch. It uses native
executable hash and exact Carbon base ID plus high effort, with both required
flags. It can be used only in isolated diagnostic staging; the normal live
model fence and old launch contract are untouched. This does not prove the
installed TUI accepts those flags. No model/effort or MP4 claims are promoted.

Final guarded CLI commands: release-approval-preview, release-approve and
release-run-step use the same hashed contract and reviews/bundle mapping.
The actual production gate is checked even before a release-specific approval
can be created. Exactly one slot is allowed at a time; the predecessor must
be settled, COMPLETE self-report, hash-bound human-reviewed and have a sealed
verified export matching the original response text. Pin native executable
SHA in the contract. After (and only after) the existing live gate passes,
production release staging uses the pinned native Carbon base+high candidate
and a fresh same-window UIA/launcher candidate veto before the existing
manual-submit intent. Missing or ambiguous UI evidence stops and preserves
any reservation; no automatic replay. UI candidates cannot authorize live
execution or prove native media bytes. No automatic Enter. The former hard
quarantine is unchanged, so these CLI commands cannot currently dispatch or
grant release approval. No diagnostic window is launched in offline tests.

Release generation seals now include the acceptance contract SHA and slot
number; generic run cannot bypass that bound scope. Prior generations retain
their original schema. Release audit also requires the stored TUI observation
hash and executable pin, without claiming model/attachment proof. WP6 status,
batch status, stage and export reuse the already-held controller lock for
production snapshots; this fixes nested exclusive lock acquisition on a
production root. End-to-end synthetic tests exercise real generation,
reservation, claim, response trace, settlement, human-review gate, WP6 export,
second slot and third-slot rejection. The actual hard model gate is never
patched outside a synthetic test. No live submissions are made by these tests.

Release pre-invitation failures close only the owned staged TUI window when
possible, retaining the reservation and any intent. Unknown close requires
operator recovery; no replay or provider non-use inference. Synthetic trace
fixtures serialize each JSONL row on exactly one physical line.


### Owner-authorized development: single release experiment (provider evidence pending)

The ordinary model fence is unchanged. A distinct experimental contract schema
is available only via release-preview --experimental-one-shot for exactly one
byte-identical historical 300s Carbon High clone with verified lineage. The
preview is not an approval. Its approval proposal digest binds the release
contract digest. Separate release-approve and release-run-step require the
explicit --acknowledge-unverified-provider-media flag in addition to their
existing approval/authorization confirmations. The sealed generation records
the experimental scope; at most one experimental generation per runtime
history is allowed, even if closed without use. No automatic retry/refund.
Under the controller lock the run rechecks the contract, approval, executable,
budget and exact reservation; the stage path also checks the reservation and
creates an exclusive launch marker before launching. The model/effort/prompt/
attachment candidate veto still applies; mismatch closes the owned window when
possible and retains the reservation. The operator alone submits once, after
the manual intent, never via script Enter. This limits local reservations and
submission invitations, not provider-internal calls; invisible provider fallback
and media ingress are not proven. A captured response must carry the experiment
contract digest; audit still requires fidelity review and sealed export and
never grants release readiness, AUTO/ASSISTED or main merge. No current local
approval, reservation, model call, or provider evidence is implied by implementing
this contract.


### WP5-R: stopped experiment and observation boundary

A stopped pre-invitation attempt remains consumed; no reservation refund, second
experiment, or replay is granted. The original observation hash cannot recover
the missing predicate values. New TUI reductions retain bounded typed
MATCH/MISMATCH/UNKNOWN predicates and reasons without raw window text or process
command lines. Missing or incomplete scope stays UNKNOWN; a visible conflicting
label or warning vetoes. The legacy positive gate remains strict.

The three observation channels have different trust boundaries:

* ACP same-session config readback: historical selection candidate, not a
  current TUI session, effective provider identity, or native MP4 capability.
* ConPTY: only the existing fixed synthetic child feasibility result is
  supported. No actual AGY terminal transport or generation lock is verified.
* UIA: current-window visible labels, prompt candidates, and process census;
  not provider ingress, complete input bytes, or safe submission control.

The offline release-observation-preflight command validates the existing
historical local input binding and reduces supplied evidence from these
channels separately. It cannot join unrelated session identifiers or turn
candidate consensus into provider proof. The state sequence is local input
verified, candidates reviewed, isolated transport unverified, blocked. There
is no verified pre-submit transport capable of preventing generation during
preparation. Until there is one, experimental approval commit and every
experimental production reservation and lower-level dispatch are blocked by
WP5_ISOLATED_PREPARATION_TRANSPORT_UNVERIFIED. The former experiment can be
audited without opening the gate. Ordinary historical/recovery routes and
generic model quarantine are unchanged. No UIA relaxation, new hook
installation, real ACP session, or AGY launch is part of this revision.

A future isolated adapter must prove controlled input and absence of
submission authority during preparation, stable executable/session identity,
and exact input binding before a separate approval and single reservation.
A prepared session must not survive an ambiguous close, mismatch, timeout,
or lock loss. Any such event stops without replay; provider identity and
media ingress require independent evidence. This is a design constraint,
not an implemented live adapter.

release-stopped-audit reads the exact experimental contract, run start/end,
reservation checkpoint, claim and launch evidence under the controller lock.
It compares the private baseline with current session directory names and
checks the absence of manual intent and captured artifacts. The redacted
audit digest binds release-stopped-review to that exact stopped attempt.
Explicit inactive confirmation and a fresh identical audit are mandatory;
review appends the existing REVIEWED_FAILURE ledger record, never refunds
or creates a generation. If new/missing session directories or capture
artifacts appear, this specialized review is blocked. No absence of provider
calls is inferred. Already reviewed attempts remain auditable. Existing
private production records are not changed by code development.


### WP5-T: ACP-first transport feasibility (offline only)

Protocol references reviewed for this design:
- https://agentclientprotocol.com/protocol/v1/initialization
- https://agentclientprotocol.com/protocol/v1/content
- https://agentclientprotocol.com/protocol/v1/prompt-turn
- https://antigravity.google/docs/cli/acp/
- https://antigravity.google/docs/cli/prompting
- https://antigravity.google/docs/ide/extensions/acp/
- https://learn.microsoft.com/en-us/windows/console/creating-a-pseudoconsole-session

ACP v1 has no dedicated video content block. Embedded resource blobs can
encode binary bytes, but the advertised embeddedContext capability and the
TUI video attachment documentation do not establish native video/audio
model ingress via ACP. Resource links or file-reading tools are not
equivalent; do not disguise video as image/audio. A single prompt turn may
involve multiple internal model exchanges. Provider-internal count cannot
be established by counting client RPCs.

transport-preflight binds the exact previously staged 300s Carbon clone,
lineage, both local byte identities, native executable hash and current
ledger summary under the controller lock. Optionally reuse the pinned
final no-submit wrapper: verify its SHA, executable pin, selector readback,
historical input and the original local source again. The old ACP session
hash is historical only; it cannot identify any new session. The media
descriptor calculates Base64 overhead without constructing a real prompt.
There is no automatic fallback, reservation, approval, or AGY connection.

The actual existing metadata connection code now uses one metadata-only
writer: initialize, session/new, at most two same-session advertised
selector changes. A short write stops without replay. No prompt writer,
auth request, permission response, or arbitrary RPC is added. Previously
approved metadata diagnostics are still opt-in; this revision runs none.

transport-rehearsal exercises a fixed in-memory synthetic peer with the
existing ACP metadata exchange, same-session configuration readback, a
sealed synthetic input binding, explicit synthetic approval, one synthetic
reservation, and one in-memory prompt/capture. The resource blob contains
only a fixed non-video fixture; no real media or caller-defined endpoint
can be sent. Concurrent submit attempts, mutation, cancellation and
response faults preserve consumption and prevent retry. The in-memory
reservation is not a persistent production ledger. Existing production
tests independently cover durable reservation and failure review.

ConPTY remains an alternative research path: future implementation needs
a uniquely owned process, bounded output, exclusive input writer (no
interactive keyboard/clipboard injection), verified media handoff and
cleanup. The current fixed synthetic-child smoke is not sufficient. UIA
is observation/veto only, not submission authority. Do not select a
fallback on ACP error. Production approval/reservation/dispatch fences
from WP5-R remain unchanged until a verified current-session adapter and
native MP4 contract exist and a separate owner authorization is recorded.
No real prompt, new approval, reservation or release is enabled by this work.


### WP5-U: owned terminal fixture and transport acceptance (offline only)

CI #295 recorded incomplete native synthetic evidence but only printed the
aggregate status. The failed predicate is not recoverable from that log.
The original child wrote a marker and exited after 0.2 seconds; terminal
render timing is a hypothesis, not a confirmed cause. The revised fixed
Python child announces readiness, receives one fixed input line, emits a
hash of the received line and its process ID, and waits for a fixed control
ACK before exiting. The worker makes at most two bounded fixed pipe writes;
short or failed writes are not replayed. No AGY, real input or ledger is used.
The native result records independent missing predicates, wait/exit status,
read error, Windows build and bounded output hash, without raw terminal data.
Native success requires all old predicates plus readiness, exact input hash,
ACK and PID evidence. This is a synthetic fixture, not an AGY adapter.

Microsoft documents independent input/output servicing and output drain
through pseudoconsole closure. Since Windows 11 24H2, ClosePseudoConsole
can return before disconnection; earlier versions can block indefinitely.
Keep the bounded parent watchdog and independent reader. References:
- https://learn.microsoft.com/en-us/windows/console/creating-a-pseudoconsole-session
- https://learn.microsoft.com/en-us/windows/console/closepseudoconsole

ACP v1 ContentBlock has no dedicated video type. EmbeddedResource blob
supports binary Base64 and optional MIME type; embeddedContext is not a
video capability. Resource links are references, not verified native model
media ingress. A native extension needs explicit negotiation and vendor
support. File access, attachment UI and ConPTY terminal bytes are likewise
not proof of provider video/audio ingestion. ACP remains a research-first
candidate, ConPTY an owned transport research alternative, UIA observation
only. No automatic fallback. Provider model/effort are unverified even
with ACP selector readback, UI footer or a client-side trace alone.

Acceptance remains HOLD: require current executable/session/input identity,
no-submit isolation, exact model/effort without fallback, verified native
MP4 ingress, correlated response capture, durable one-slot reservation and
consumption, and separately authorized single dispatch. A prompt turn can
include multiple provider exchanges; client count is not provider count.
No synthetic report opens the existing production fence. Prior stopped
reservation remains consumed and no new approval is created.

The separate wp5_terminal_rehearsal.rehearse module has a fixed in-memory
terminal peer and 21 scenarios. It binds synthetic input, process and
session identities, refuses early submission, records synthetic approval
and reservation hashes, consumes before a single write, and permanently
stops on partial write, response mismatch or teardown fault. This is not
the native handshake: faults are injected in memory and no OS child,
real ledger or provider is touched. Concurrent submission is serialized.
The new module can be exercised by the ordinary offline unit suite.

References for ACP extension negotiation and vendor TUI behavior:
- https://agentclientprotocol.com/protocol/v1/extensibility
- https://antigravity.google/docs/cli/acp/
- https://antigravity.google/docs/cli/prompting

Architecture criteria are deliberately non-compensatory: absent current
native media proof or no-submit isolation is a release veto regardless of
other strengths. ACP offers structured session updates and configuration
readback; ConPTY offers owned character streams but no structured media
transport; UIA can corroborate or veto visible candidates but cannot
authorize submission. All three lack verified provider routing. No actual
transport implementation or native attachment mechanism is enabled.


#### WP5-U follow-up: CI #296 native child stdio isolation

CI #296 completed successfully: Windows 770 pass, Ubuntu 769 pass and one
Windows-only skip; public snapshot 166 files and zero violations. Native
ConPTY remained UNKNOWN on build 26100: process exit 7, wait 0, drain true,
read error 109, 115 output bytes, no truncation, but READY, input write,
input hash, PID, response marker and ACK were all absent. The old child
returned 7 on input/ACK mismatch. This is consistent with an unexpected
standard-stream binding, not definitive proof of redirected handles.

The fixed native child now explicitly opens CONIN$ and CONOUT$ with
CreateFileW, verifies console modes, and uses ReadConsoleW/WriteConsoleW
with exact lengths and stage-specific exit codes. It reports a bounded
three-bit mask of the original standard handles that are consoles, via
its actual terminal output. All prior handshake predicates remain required;
missing/invalid mask also prevents PASS. The current interpreter's base
executable is used for the child to avoid a venv launcher PID mismatch.
No real AGY, prompt, external endpoint or production ledger is introduced.
The fixture protocol is independently unit tested, including early failure
and no retry. Actual Windows success remains pending the next CI.

References:
- https://learn.microsoft.com/en-us/windows/console/console-handles
- https://learn.microsoft.com/en-us/windows/console/getstdhandle
- https://learn.microsoft.com/en-us/windows/console/readconsole


### WP5-V: remaining offline transport integration (after CI #297)

CI #297: Windows 772 pass; Ubuntu 771 pass and one Windows-only skip;
public snapshot 166 files, zero violations. The native fixed child passed
all handshake predicates on build 26100. std_console_mask=0 supports the
stdio-binding hypothesis, but the executable and console modes changed
too, so this is not an isolated causal experiment.

Remaining offline work is split into native lifecycle evidence, disposable
durable journal integration, production-ledger contract regression, and
the operational acceptance boundary. Do not duplicate existing WP4/WP5
ledger, 12-chunk pause/resume, and synthetic MP4 export tests.

Native fixed-child fault cases: explicit nonzero exit after ACK, timeout
with ACK withheld, cancellation after response, deliberately incomplete
input prefix, and wrong input. The parent records write counts, process
exit verification, termination outcome, handle close failures, reader
join and pseudoconsole-close return. A fault's observed expected behavior
is not a successful transport. A prefix write is a controlled partial
delivery, not evidence of an OS-generated short WriteFile result. Native
tests require all expected fault predicates; unsupported/incomplete
native evidence cannot be called PASS. A hard watchdog timeout still
cannot prove complete cleanup of every descendant/console server.

native-rehearsal is a fixed, temporary-root-only command:
  python -m ytresearch transcribe native-rehearsal --chunks 3
  python -m ytresearch transcribe native-rehearsal --chunks 3 --fault nonzero_exit --fault-chunk 3

It uses the existing append-only FixtureJournal, rereads durable
SUBMIT_INTENT before each fixed native smoke, and stores a canonical
receipt bound to the intent, fixed input hash and report hash before
settlement. Missing/tampered settled receipts block continuation.
Interrupted or failed reservations cannot replay; pause/resume can
continue only untouched chunks. The native worker is not a prepared
same-session AGY adapter. The public CLI accepts no caller root or
payload. Separately, a production-controller test exercises the existing
real ledger in a disposable test root with the in-memory terminal peer
under the external-call guard; no actual native media or production
dispatch path is added. The historic ConPTY summary remains a candidate
only; a new strict schema flag distinguishes current fixture evidence.

Release remains HOLD. The offline acceptance contract has non-compensatory
requirements: validated current executable and session, verified
pre-submission isolation, exact current prompt and native MP4 identity,
effective model/effort without fallback, durable approval and reservation
before any possible submit byte, one dispatch and correlated response,
verified settlement, explicit human fidelity/export review. Current
evidence does not satisfy these requirements. No new AGY connection,
provider call, approval, real reservation, or fallback is enabled.

Remaining after these fixtures: Windows full regression and actual native
fault evidence; hard-watchdog child/descendant cleanup verification;
true OS-level short-write or failure observations; actual AGY isolated
staging and native MP4 ingress, current provider model/effort, production
adapter integration and explicit owner-authorized live acceptance.


### WP5-V7: owned native lifecycle and settlement integrity

Baseline CI #298: Windows 781 passed; Ubuntu 778 passed and three
Windows-only skips; public audit 168 files, zero violations. New evidence
must be collected at the new commit, not inferred from this baseline.

The fixed ConPTY worker now starts with an unnamed, non-inheritable Job
Object, KILL_ON_JOB_CLOSE readback, creation-time JOB_LIST and suspended
startup. Membership is verified before resume. No breakaway or unowned
fallback is allowed. The Windows-only lifecycle tests hold independent
worker and fixed ConPTY child handles and exercise forced worker exit and
watchdog expiration, then close the Job and wait on both process handles.
These checks do not prove console-server or every kernel resource cleanup.
The separate broken anonymous-pipe test closes the read endpoint and
records a single real WriteFile failure, not a ConPTY endpoint short write.
The existing intentional prefix-write fixture remains distinct.

The native disposable journal uses an OS-held nonblocking run lock and
a separate canonical settlement seal binding the receipt to the settlement
event. Interruptions after worker return, receipt write and pre-settlement
seal are blocked on replay. Local hashes and file locks are not an external
trust anchor; wholesale coherent rewriting/deletion of the journal, lock
and seals is outside this integrity guarantee. No production ledger is
modified and no external-call guard is disabled.

References:
- https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects
- https://learn.microsoft.com/en-us/windows/win32/procthread/nested-jobs
- https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-updateprocthreadattribute
- https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-writefile

All new Windows results are pending CI. Actual AGY staging, provider
identity/effort, native MP4 delivery, live authorization and release
remain unverified or blocked. No actual connection or model call.


V7 extends the existing native sequential regression to six planned
chunks, pause after two, fixed failure on the fifth, and zero attempts on
reopen (one untouched slot remains). This is a bounded stability check,
not proof for 720 native chunks or long-term resource leak absence.

Read-only local PE inspection (optional, explicit fixed-drive agy.exe):
  python -m ytresearch.wp5_static_media --exe <absolute-local-agy.exe>

No execution, network, config/credential discovery, raw strings or path
emission. Only PE metadata, SHA-256 and fixed literal presence; these do
not attest AGY identity, attachment handling or actual provider delivery.
The documented interactive CLI supports MP4 attachments, whereas ACP v1
has no dedicated video block; embedded resource support is not proof of
video/audio delivery. The executable was not available in the development
environment. The historical ACP report is not current authorization.

Optional combined fixed-fixture collector:
  python -m ytresearch.wp5_v7_acceptance
  python -m ytresearch.wp5_v7_acceptance --static-exe <absolute-local-agy.exe>

The aggregate distinguishes structural synthetic checks from authenticated
CI and operational proof. It cannot establish current CI success or grant
live authority. OFFLINE_IMPLEMENTATION_COMPLETE and
OFFLINE_REGRESSION_VERIFIED remain UNKNOWN in this local collector.
Actual transport/model/media/effort remain UNKNOWN, release HOLD, and
live execution false. This is not a substitute for reviewing the exact
new commit's Windows/Ubuntu and public audit logs.

References:
- https://agentclientprotocol.com/protocol/v1/content
- https://antigravity.google/docs/cli/acp/
- https://antigravity.google/docs/cli/prompting


### WP5-V8: CI #299 adjudication and final offline evidence

CI #299 (46815047719, head 720d3fe3585247e1ad249b197281217084f74812):
Windows 789 pass, one failure; Ubuntu 785 pass, five Windows-only skips;
public snapshot 173 files, zero violations. Normal ConPTY passed, all
five original native fault predicates passed, nested Job membership and
both forced-worker and watchdog lifecycle probes passed. Six planned
chunks produced four settled, five consumed and one untouched slot.
The only failed assertion was actual anonymous Pipe WriteFile error
232 (ERROR_NO_DATA) versus expected 109 (ERROR_BROKEN_PIPE).
The raw error is retained; these two closure codes alone are accepted
with FALSE, zero bytes, one attempt and verified handle cleanup.
This observed alternative is not a claim that Microsoft guarantees 232
for every anonymous pipe; see the official system error codes.
New closed-input ConPTY fixture writes once to the original input writer
after owned child exit, pseudoconsole closure and output drain. It is
distinct from the independent pipe fixture and intentional prefix write.
Actual OS-generated short write remains unverified.

Added an injected Job attribute failure fence (no create or resume),
eight sequential parent-handle count samples after warmup (bounded
current-process evidence only), real subprocess kill/reopen at durable
journal boundaries, and a fixed native smoke integrated into the
existing disposable production ledger test transport without changing
the external-call guard or any real production adapter. All new native
evidence is pending new CI. No actual AGY, provider, approval or reservation.
No external tamper-proof journal seal or long-term global handle audit
is asserted. No static executable inspection was performed here.

References:
- https://learn.microsoft.com/en-us/windows/win32/debug/system-error-codes--0-499-
- https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-writefile


The CI unit-suite command now runs through a fixed evidence collector.
It streams the original test output, requires exactly the expected
Windows scenario markers and verifies their structural predicates.
Ubuntu requires the portable crash/lock/no-replay evidence only.
WP5_OFFLINE_ACCEPTANCE and its SHA-256 bind the report to the PR head,
actual checked-out SHA, run ID and attempt. The report cannot authenticate
itself; review the exact GitHub job result and original logs separately.
The subsequent preflights and separate public audit remain mandatory.
No claimed full workflow result is manufactured from an in-progress job.
OFFLINE_IMPLEMENTATION_COMPLETE remains PARTIAL for the explicitly
unverified OS short-write, global cleanup and external integrity boundaries;
actual transport, native MP4, model and effort remain UNKNOWN.


### WP5-V9: required offline scope exit and static identity regression

CI #300, run 46817542487 at head 9c222d1aafde344f9f3db1b51337709a4ee5f4d7:
Windows 797 pass, one error; Ubuntu 789 pass, nine skips; public audit
176 files, zero violations. Both aggregate reports were produced. Windows
all nine required native evidence predicates true, six native faults true,
closed-input and anonymous pipe errors 232 with zero bytes and one write,
four crash checkpoints with zero replay, disposable production ledger
two consumed and one remaining, eight repeated parent handle samples
227 with zero delta. Only failure: STATIC_PATH_CHANGED on synthetic PE.
Python Windows stat/fstat identity fields may differ. This is a supported
explanation, not a measured per-field diagnosis of the failed runner.
Do not weaken identity checking: use identical opened-handle observations
and native 128-bit FileIdInfo with volume ID and size/write metadata;
deny write/delete sharing during inspection and reopen before closing the
first handle. The explicit local-file mode rejects reparse points, nonfixed
drives and mismatched final handle paths. No arbitrary filesystem sandbox
or vendor signature verification is asserted.

The required bounded offline scope is implemented, but exit requires
exact-head final Windows and Ubuntu full workflow success, public audit,
and complete aggregate evidence. No retrospective PASS from old CI.
OS-generated short-write reproduction, all system/kernel cleanup,
unbounded duration stress, and externally anchored tamper resistance
are documented assurance limits, not independent blockers for a bounded
offline exit. Actual short/error writes must still fail closed; actual
owned lifecycle cleanup and durable integrity remain live requirements.
If stronger threat model or long-duration operation is requested, these
limitations require new acceptance criteria before that operation.
External trust anchor is not fabricated or claimed.

Standalone read-only preparation, no repo imports or subprocess:
  python -I -B wp5_static_media.py --prepare --exe <absolute-local-agy.exe>

The same source can be downloaded from the exact reviewed commit after
CI. Only stdout JSON is emitted. It checks PE identity/hash and fixed
literals, compares the historical hash without granting trust, and
enumerates still-required evidence. It does not read configuration,
credentials, prompts, media, production ledger, prior diagnostic files,
or AGY sessions. Ledger validation remains a separate later prerequisite
rather than silently claimed from inherited state. No login, network,
execution, new approvals, reservations or replay. Static preparation is
not operational acceptance; release HOLD, actual transport BLOCKED.
References:
- https://docs.python.org/3.12/library/os.html
- https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-getfileinformationbyhandle
- https://learn.microsoft.com/en-us/windows/win32/api/fileapi/ns-fileapi-file_id_info


### WP5-V10: CI #301 exit review and Windows path normalization

CI #301 (46821737673, head ae23f2290a65c0a60377f5ec576b3e12a68c1f7c):
Windows 800 pass, one error; Ubuntu 791 pass, ten skips, all subsequent
preflights passed; public audit 176 files, zero violations. Both aggregate
JSON hashes independently matched. Windows all nine native predicates
and six fault scenarios passed again; eight parent handle samples 227.
The prior STATIC_PATH_CHANGED test now passed. The new Windows native
strict-path test reached STATIC_RESOLVED_PATH_MISMATCH after successful
direct handle identity and write-sharing checks. Windows later preflights
were skipped, so offline exit is NOT_MET; no release promotion.

The normalized final handle name can differ from the original spelling
(e.g. a temp directory with a DOS 8.3 alias). This is a plausible cause,
not an assertion of the actual undisclosed failing path. Expand the
requested name independently with GetLongPathNameW, validate both
original and expanded fixed-drive non-reparse paths, then compare to
the normalized handle result. Reject unexpected prefix, UNC/device path,
different drive or target, alternate stream, and reparse points. Keep the
existing native file ID, write/delete sharing restriction and re-open
identity checks. The new portable negative test rejects unrelated targets;
the Windows fixture additionally exercises an existing short alias if
available. New CI must prove the correction; no safety bypass or AGY call.
Supersedes the V9 operator script hash: do not execute the older script
as final preparation. Exact-head full CI and aggregate evidence are still
required before bounded offline exit. Actual transport BLOCKED; release HOLD.

References:
- https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-getfinalpathnamebyhandlew
- https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-getlongpathnamew

CI #302 (46823754358) stopped at the public source audit because the
portable negative test included an example profile absolute path. Replace
it with an invented fixture-only directory. The audit rule and native
identity/path checks are unchanged; platform suites did not run in #302.


### WP5-V10 final bounded offline acceptance and baseline freeze

Decision: **PASS / CLOSED for the defined bounded offline scope only**.
Effective evidence: CI #303, attempt 1, completed 2026-12-02 15:36:16 KST
(06:36:16 UTC). Frozen tested source commit:
`9e289cf08fe0f3dda0beb01c60961d5ff18e5b86`.
PR merge checkout: `5e7bfa44850f031ad015da6d4fde08c6f2680292`.
PR #31 remains open/draft; main remains
`0b56dbec10c55c310e4e29cd357645af899c05ea`.
No merge, release, tag-triggered deployment, or live authorization.
This is a documentation-only decision record; its descendant commit is
not the commit tested in CI #303. Use the immutable tested SHA, not
the moving branch tip, for the operator script and evidence.

#### Final evidence

- Workflow: https://github.com/mozzibara/youtube-ai-research/actions/runs/46823858924
- Windows: https://github.com/mozzibara/youtube-ai-research/actions/runs/46823858924/job/143264021024
  802 tests, 802 pass, 0 failure/error/skip, 849.200 s.
- Ubuntu: https://github.com/mozzibara/youtube-ai-research/actions/runs/46823858924/job/143264021060
  802 tests, 792 pass, 10 expected Windows-only skips, 0 failure/error, 175.088 s.
- Public audit: https://github.com/mozzibara/youtube-ai-research/actions/runs/46823858924/job/143263966183
  176 files, zero violations.
- Both jobs completed all five subsequent offline preflights: WP4 shared
  ledger, WP5 sequential submission contract, 5E worker, 5F recovery/receipt/
  no-clobber, and 5D 12x3 contention/budget stress.
- Windows static PE, native handle identity and denied sharing, normalized
  path negative tests all passed. CI #299 through #302 regressions are closed.
- Schema wp5_v9_ci_acceptance_v1; original compact JSON hashes independently
  recomputed and matched the emitted hashes:
  Windows `2bd946d6a541eb747e46e66549bd4afd8230f285743d381663fc8e4c9bf215a8`;
  Ubuntu `40fc2518dea9d9b0a12f935b754c7024bc63b355c4bc1c6d8cb7e7141164bcb4`.
  Both report bindings match the frozen HEAD, checkout, run ID and attempt.
- Windows required_platform_evidence_complete=true; nine checks true:
  native_success, native_faults, job_lifecycle, anonymous_pipe,
  native_journal, journal_process_kill, disposable_production_ledger,
  job_attribute_failure, bounded_parent_handles. Ubuntu portable
  process-kill evidence also complete.
- Native normal 18/18 bytes, one input and ACK attempt, exit 0, read
  error 109, all owned cleanup predicates true; six fault scenarios pass.
  Closed-input and independent anonymous pipe error 232, zero bytes,
  one write attempt. Intentional partial prefix 3/18 is not an OS-generated
  short write. Worker force-kill and watchdog verify owned child exit;
  injected attribute failure creates/resumes zero workers.
- Native journal six chunks: pause after two settlements, fifth fails,
  four settled, five reserved, one remaining; reopen zero attempts.
  Four real process-kill boundaries block contention and replay.
  Disposable production ledger two consumed/reserved, one remaining,
  reopen zero attempts. These are synthetic fixture budgets, not the
  user's production ledger. Parent handles 227 before and all eight
  samples 227, delta zero; current parent only.

The emitted report deliberately says UNIT_SUITE_PASS_ONLY,
PENDING_EXACT_FULL_CI, and VERIFY_EXTERNALLY. The external review above
establishes full workflow success; do not rewrite or forge the original
JSON. The independent exit decision is OFFLINE_SCOPE_EXIT=PASS,
OFFLINE_IMPLEMENTATION_COMPLETE=TRUE (bounded scope), and
OFFLINE_REGRESSION_VERIFIED=TRUE for the exact frozen SHA.

#### Scope freeze and remaining live gates

No further synthetic expansion is required absent a discovered defect
or changed acceptance scope. OS-generated short write, global kernel/
console-server cleanup, long-duration/720-native-chunk stress, and
externally anchored tamper resistance remain unverified limitations,
not independent bounded offline blockers. Reassess if the threat model
or duration changes. Fail closed on actual uncertain writes and cleanup.

Actual AGY transport remains BLOCKED, release HOLD. Current executable
trust and ledger state, same-session isolation, native MP4 provider
delivery, trusted effective model/effort and no substitution, actual
durable dispatch/settlement, owned cleanup, fidelity/export, and separate
explicit approvals remain live prerequisites. No production transport
fence is relaxed. Approved new real model calls, AGY launches/connections,
and ACP connections are each zero. No actual prompt, media, login,
approval, reservation, retry, fallback, refund, replay, or production
ledger access/mutation. Prior provider usage remains UNKNOWN.
Previous stopped/consumed reservation is not re-authorized.

#### Frozen read-only operator preparation

Use only the exact tested file:
https://raw.githubusercontent.com/mozzibara/youtube-ai-research/9e289cf08fe0f3dda0beb01c60961d5ff18e5b86/ytresearch/wp5_static_media.py

Git blob `8834593b774163d78687678a56c2dbcd27a3cd09`, 13434 bytes,
SHA-256 `1ef4b6fc75da2df68ca173bc645f26fcc1ec5d765777f9056115599962dd22a3`.
Verify raw bytes before execution; do not normalize line endings,
copy from rendered source, use the earlier V9 hash, or auto-update.
Run the trusted existing Python 3.12 interpreter in isolated mode:

```text
python -I -B wp5_static_media.py --prepare --exe <absolute-local-agy.exe>
```

Supply only the explicit native executable on a fixed local drive.
Do not execute AGY even for version/help, discover credentials, follow
reparse paths, read production records, or retry automatically.
The script uses standard library only, emits stdout JSON, and has no
subprocess, network, credential, prompt, media, or ledger access.
Download of the public source is a separate user action, not an AGY
connection. Redirect the single JSON to a fresh operator-chosen file
outside repository and runtime if needed; return only that report.
On failure preserve the BLOCKED report, do not bypass checks.

Schema wp5_v9_readonly_operator_preparation_v1 is retained unchanged
from the tested script despite the WP5-V10 baseline. Exit 0 means
STATIC_PREPARATION_COMPLETE_LIVE_BLOCKED; exit 1 means STATIC_CHECK_BLOCKED.
Hash matching the historical binary does not attest current vendor trust
or provider behavior; literal presence/absence does not prove MP4 support.
No current ledger or historical diagnostic evidence is revalidated by
this script. The checklist still includes exact-head full CI (satisfied
by this external decision for the frozen SHA); the script does not query
CI or self-certify it. Actual transport BLOCKED, release HOLD, live
execution false for either outcome. Local results still need operator
review and separate live authorization.


### WP5-V10 operator static preparation closure

Decision: STATIC_PREPARATION=PASS/CLOSED, for the bounded read-only
inspection scope only. Frozen executable source baseline remains
9e289cf08fe0f3dda0beb01c60961d5ff18e5b86 (CI #303). Documentation-only
commit 62c2a835231e3a2ddf74528caf77349b4bc5a153 also passed all jobs in
CI #304 (https://github.com/mozzibara/youtube-ai-research/actions/runs/46827295081).

Operator-supplied report: wp5_v9_readonly_operator_preparation_v1,
2158 bytes, SHA-256
2b58b5bb75a64c93fb58aad5294feefadc459dec010741e9c02527424c42c73e.
Independently read and hashed the uploaded bytes; record aggregate
evidence only, not the original private report or local paths.
Reported status STATIC_PREPARATION_COMPLETE_LIVE_BLOCKED, Python
3.12.10, static status STATIC_PE_INSPECTED, machine 0x8664, optional
header 0x20b, 240597392 bytes, WINDOWS_NATIVE_FILE_ID_128 and
write_delete_sharing_denied=true. Binary SHA-256:
eaec8e3fc809df032dd8c496a86f6d53351942ec6c5cb7215d04f2c72a85bff8
matches the historical digest. All eight fixed literals present:
video/mp4, audio/mp4, audio/wav, embeddedContext, resource_link,
session/prompt, videoMetadata, inlineData.
This is operator-supplied evidence, not signed attestation of execution
or vendor trust; literal presence is not proof of a reachable code
path, actual attachment, provider delivery, model or effort.
The report records zero AGY processes, ACP connections, requests,
new approvals/reservations; provider usage UNKNOWN; actual provider
requests null. Current ledger and historical evidence not revalidated.
Vendor trust, actual transport, MP4 delivery and provider identity remain
unverified. No repeat static inspection needed unless the binary or
trust boundary changes. Actual transport BLOCKED; release HOLD.
Raw report stays private.

### WP5 final live acceptance design — two-slot ceiling, NOT APPROVAL

Status: DESIGN_ONLY / BLOCKED. No new real model calls, AGY execution,
AGY/ACP connections, production ledger access or modifications, prompt,
media, approval or reservation authorized by this record. Frozen offline
implementation remains closed for its bounded scope. A later verified
production adapter may require a narrowly scoped implementation and new
exact-head regression; this is not a claim the frozen code can run live.

Existing source contract: wp5_release_acceptance.py uses
wp5_release_acceptance_contract_v1 with one or two distinct single-300s
Carbon High plans, efficiency profile, one call per plan, MANUAL, zero
retry slots, separate approval generations and mandatory prior COMPLETE
capture, human review and export integrity before the next approval.
preview and audit take the controller lock; they are not assumed
strictly read-only filesystem operations. Do not invoke them now.
The old wp5_release_one_shot_experiment_v1 is single-clone only and
refuses any subsequent experimental generation after one was used.
Never reuse, reset, refund or replace the prior stopped consumed slot.
Historical ledger summary (not refreshed): consumed/reserved two,
remaining zero, no unresolved reservation, old approval not closed.
Revalidate before any new generation; any mismatch stops preparation.

Two distinct hard fences remain in the frozen source:
research_batch.require_live_model_verification rejects every model
(WP5_LIVE_MODEL_EVIDENCE_REQUIRED, or known Flash fallback risk).
wp5_observation_contract.require_isolated_preparation unconditionally
raises WP5_ISOLATED_PREPARATION_TRANSPORT_UNVERIFIED.
Even wp5_release_acceptance.audit returns provider_model_verified=false,
native_mp4_delivery_verified=false, release_ready=false and
main_merge_authorized=false. Do not disable, monkeypatch or bypass.
A verified bounded adapter and explicit separately reviewed release
verdict contract are prerequisites, not achievements of this design.

#### Gate 0: offline / read-only prerequisites (0 submissions)

Separate consent for exact local paths and read-only ledger/diagnostic
inspection is required; no locks or mutating controller operations in
this read-only phase. Verify current executable identity and vendor
provenance/signature against a trusted distribution anchor, frozen
source SHA and CI, existing sealed diagnostic hashes, generation chain,
policy/history digests, all reservations/settlements/terminal records,
locks/active sessions, prior consumed failure and zero remaining.
Avoid credential scans and private uploads. If a current trusted anchor,
consistent history, inactive session or adequate observability is
missing, stop. Do not create a closure marker or refund a consumed slot.
Prepare candidate manifest only; staging of new plans or media is a
separate approval, no downloading or mutation in this gate.

#### Gate 1: separately authorized no-submit capability check

Proposed ceiling: one owned AGY session for the no-submit check,
no prompt dispatch, no model calls, no automatic retry or fallback.
No ACP connection unless independently authorized and required by the
chosen verified transport; do not run both transports speculatively.
Prove owned process/session identity, binary digest, isolation,
reliable exact prompt/media staging readback (no submit), model and
effort selection, fallback prevention, bounded stop and cleanup.
If capability discovery itself can cause generation or cannot establish
the budget boundary, do not start. Same-session readback is a candidate,
not provider proof. Prior ACP audio=false and UIA limitations are not
overridden by binary literals or ConPTY fixture PASS. A new session
requires renewed same-session pre-dispatch verification.

The two-call ceiling refers to possible new dispatches AND a required
hard bound on actual upstream generation requests. A local one-submit
counter alone cannot bound agent-internal retries, tool loops, fallback
or multiple provider calls. Require trustworthy enforcement of at most
one actual generation request per slot, with no hidden retry/fallback
and correlated provider evidence. If unavailable, HOLD before submit;
post-hoc counters cannot prevent excess usage. No speculative probe
prompt, quota test or separate calibration generation is permitted.

#### Gate 2: freeze proposal and approve slots separately

Candidate model gemini-4-carbon-high / high only, not an availability
claim. MANUAL only; ASSISTED/AUTO disabled. Two new eligible distinct
source assets, batches and media digests, each exact 300000 ms window
0..300000 in the staged clip, one chunk, efficiency profile, max_calls=1.
No inputs already reserved or reused, no prior plan IDs. Prefer already
available eligible private assets if separately authorized. Select
ordinary representative speech for A and harder speech/terminology
for B, with reference retained outside model scope. No adjacent
context, overlap, restoration, translation or second pass. CAPTION_PROXY
is not ground truth. Freeze selection and human quality criteria before
submission; never swap after a failure. If fewer than two eligible inputs,
do not improvise a two-slot release claim.

Freeze contract digest from existing canonical serialization after
authorized staging: schema, exact plans/batch/source/media/prompt hashes,
window, model/effort, native executable hash, baseline generation count,
policy and history hashes, baseline cumulative consumption, max_new_submissions
2, mode MANUAL, retry_slots_authorized 0, live_execution_authorized false.
Bind additionally the verified adapter SHA, CI evidence, static report
digest, per-session evidence and provider budget enforcement in a
separate reviewed acceptance evidence envelope; do not silently add keys
to the existing strict schema. No approval is created by a preview.
Each actual slot needs a fresh one-call generation, model cap 1, no retry
and separate explicit operator dispatch consent; never approve both
at once. Proposed owned session ceiling: one no-submit session plus
at most one per slot (three total launches), no relaunch on failure.
These are proposed limits, not active authorization.

#### Gate 3: slot A, end-to-end pilot (maximum one call)

Verify live prerequisites before reservation. Under controller lock,
revalidate exact plan, executable, session, prompt/media binding, budget,
approval and history. Stage only the fixed prompt and MP4 in the owned
isolated session; read back exact identity and selection before dispatch.
If verification is incomplete, stop without reserving where possible.
Durably reserve and record submit intent before a single dispatch.
Uncertain write, partial write, missing ACK, timeout, cancellation,
model change, fallback, missing trusted provider trace, or interrupted
settlement => stop, preserve consumed/unresolved state, no retry, no refund.
Never issue a second dispatch to recover a response. Collect only
correlated owned-session response, authoritative effective model/effort
and native media evidence, actual provider request count, raw response
hash, receipt and settlement binding; verify owned cleanup.
The response's self-reported COMPLETE is necessary, not sufficient.
Human listens to the entire 300s clip and checks critical content,
names/numbers/negation, no material invention or omissions, correct
language and order; preserve exact media/response hash in review.
Verify WP6 export manifest and unmodified original transcript against
capture and settlement. Reference metrics (raw/normalized CER/WER)
are diagnostic only if a caption proxy is available; no invented
numeric acceptance threshold. All predicates must be met.

#### Gate 4: slot B, independent confirmation (maximum one more call)

Only after A is CAPTURED, COMPLETE, trusted delivery/model/effort and
count verified, settled, cleanup verified, human fidelity and export
PASS, and fresh approval is granted. Use the precommitted distinct B
input; recheck exact current binary/session/ledger and budget. Same
procedure; no switching models, transport, input or prompt. Any stop
closes the experiment for this contract without consuming B if not
reserved, or preserves B consumption if reserved. Unused ceiling is
not authorization and may not be reassigned automatically. Prior
consumed failures are never refunded or replayed. Report local
dispatch count, conservative reservations and trusted provider count
separately. Provider count UNKNOWN is not zero and blocks release.

#### Gate 5: final verdict (no further model calls)

Require both independent slots PASS with at most two trusted upstream
generation requests in total, full actual transport evidence, native
MP4 delivery, effective Carbon High without fallback, durable accounting,
owned resource cleanup, fidelity and export integrity. Validate final
ledger terminal states, no unresolved/active session, unchanged prior
history, no live approval leakage, and exact tested implementation.
If any mandatory evidence is absent or either slot fails: RELEASE HOLD,
no third call, no automatic recovery submission. If all pass: propose
bounded MANUAL-only release candidate with 300s one-at-a-time operation;
release/merge still require explicit operator decision and a verified
release verdict implementation. No AUTO/ASSISTED, long-run or
unattended guarantee from two samples. Accepted offline limits remain.
The frozen source cannot promote release_ready; do not claim the
candidate is deployable until the verified live adapter and verdict
contract exist and pass fresh CI. Actual transport BLOCKED now.

Current approved new model calls=0, AGY launches/connections=0,
ACP connections=0. This proposal neither consumes nor creates a slot.


### Gate 0 local audit tool and Gate 1 no-submit contract (implementation candidate)

New standalone read-only adapter uses the immutable CI #303 Python blob
manifest (69 modules) and verifies all bytes before isolated in-memory
imports. It does NOT run production inspect/preview/audit, which acquire
a write lock; research_batch.report also writes a derived report. The
isolated loader removes exactly that one persistence statement from
the verified source, leaving all validation and live fences intact.
Python audit guard denies write opens, mutating filesystem calls,
subprocess, sockets and SQLite connections. This is defense in depth
for the reviewed Python code, not a hostile native-code sandbox.
No private report, raw path, prompt, video, transcript or plan ID is
uploaded. The local inventory hashes existing approved bindings and
validates saved response evidence in memory only. Explicit operator
consent and inactive-session declaration are required.

Provide either the exact frozen source ZIP or a directory containing
the matching blobs (no extraction, checkout, install or network by
the script); explicit runtime, native executable, static report, ACP
report, R9 report, and earlier stopped-audit report paths. No credential
or global session directory discovery. Static report raw SHA is pinned.
Three historical JSON canonical-content fingerprints are pinned from
previously supplied full parsed report text; original raw bytes were not
available in the review environment. The local reader reports raw
digests separately and does not claim signed attestation.
Compare the full current ledger summary against R9 ledger_after,
including per-generation policies, terminal states, and remaining 0.
Validate the earlier stopped artifact inventory, R9 audit seal, exact
reservation, run-control hashes, permanent review and absence of
submission/capture artifacts. Revalidate the ledger and history twice,
check absence of controller/review locks and named AGY processes before
and after. This is a cooperative quiet-window check, not atomic snapshot
or proof no renamed/remote process exists. No lock created or removed.
Enumerate already-staged eligible unused candidates, report counts only.
No new plan, approval, reservation, download, media copy or retry.

Vendor provenance is not established by a historical binary hash.
The tool intentionally reports UNKNOWN and keeps Gate 0 not fully
cleared until a separately reviewed independent trusted distribution
anchor or offline verified vendor signature is obtained. No online
revocation, certificate-store mutation or trust-on-first-use. Current
binary trust and current service behavior are distinct. Local tool
exit 0 means local checks complete, NOT Gate 1 authorization.
New regression tests are synthetic; actual Windows PC audit remains
operator work. Frozen CI #303 is unchanged.

Gate 1 remains DESIGN_ONLY, current approvals zero. Reuse the historical
ACP candidate evidence before considering a single separately approved
owned no-submit session. TUI/ConPTY requires trustworthy exact input
buffer and attachment bytes readback, not terminal echo or filename.
ACP requires documented native video content representation and a
matching session capability; audio=false / embeddedContext=true is
not video delivery. No session/prompt, generation probe, retry,
credential discovery, global hook or config change. Use isolated temp
workspace and synthetic non-private input only if separately approved.
If launch or staging can initiate generation, do not launch/stage.
Model selector labels are candidates, not provider model attestations.

A reliable upstream count cap must be preventive: a documented
provider-enforced one-generation reservation, or a verified supported
exclusive dispatch path with atomic one-use permit at the actual
generation boundary, rejection of retries/fallback/tool loops and
no alternate generation path. A client-side submit counter, ACP
request ID, terminal ACK, Job Object, timeout, quota percentage or
post-hoc logs alone cannot bound upstream calls. Validate the enforcement
contract using synthetic requests without any actual model connection;
verify duplicate, timeout, concurrent and fallback denial. If AGY
cannot expose a trustworthy supported cap and effective model/media
evidence, stop before any real submit. Do not intercept credentials,
bypass TLS or alter vendor security settings. Provider-side delivery
and effective model/effort are only confirmable by correlated actual
evidence during separately authorized pilots. A no-submit check can
establish preparation capability and a documented cap mechanism, not
prove actual generation behavior. All existing production hard fences
remain intact. No new real connection or model call authorized.


Gate 1 source review (current public documentation, not execution of the
pinned binary): Antigravity CLI documents interactive MP4 attachment
and automatic model API retries (including silent ACP retries).
The CLI reference reviewed did not document a strict one-provider-call
limit. ACP v1 content blocks/capabilities do not establish native MP4
delivery merely by resource embedding. Therefore the strict upstream
budget remains a P0 blocker, not a no-submit success predicate.
Sources:
- https://antigravity.google/docs/cli/prompting
- https://antigravity.google/docs/cli/reference
- https://antigravity.google/docs/changelog
- https://github.com/agentclientprotocol/agent-client-protocol/blob/main/docs/protocol/v1/prompt-turn.mdx
- https://docs.rs/agent-client-protocol-schema/latest/agent_client_protocol_schema/v1/enum.ContentBlock.html

The new Gate 0 test also verifies the frozen Python blobs against the
checkout and imports them in isolated Python with the read-only guard.
It tests the derived-report projection and both existing hard fences
using only a synthetic pending row. It does not exercise the user's
runtime, provider, or native vendor-signature infrastructure.


### Gate 0 CI #306 failure review and corrective changes (2026-12-02)

Exact head 9caad32cbdef81ce93f2a96b4e1e322c80f73727,
run 46832471297: public source audit passed; Windows and Ubuntu failed
the same isolated frozen import test. Windows 805/806 passed;
Ubuntu 795/806 passed, 10 skipped. Both had one failure, no errors.
Post-suite preflights were skipped; no uploaded artifacts. The job logs
contain structural acceptance JSON with unit_suite=null and
OFFLINE_REGRESSION_VERIFIED=FAILED_OR_UNKNOWN. Windows nine native
structural predicates remain true, not a successful full CI verdict.
The frozen research_batch.py contains the exact persistence statement
at lines 418 and 3004. The original global uniqueness check failed
closed. Scope the projection to the exact report/claim boundaries,
require one matching statement within report, preserve the other
function, and test both duplication and boundary drift. The frozen
CI #303 code and live fences remain unchanged. Candidate selection
must explicitly require PENDING (exclude reused capture), and recheck
candidate counts after the second ledger read. The reads remain
cooperative checks, not an atomic snapshot; no new local execution yet.

Gate 0 vendor trust: Microsoft documents WTD_CACHE_ONLY_URL_RETRIEVAL
for WinVerifyTrust code-signature retrieval and WINTRUST_FILE_INFO
handle binding. A cache-only policy result is not fresh revocation,
publisher pinning or proof of an independently trusted AGY release.
Native trust providers may have side effects outside Python audit
hooks. Do not invoke them in the strictly read-only operator audit
without validated side-effect boundaries and independent trust anchor.
No exact official signed manifest/hash for this pinned executable has
been established. Vendor trust remains UNKNOWN; do not infer it from
the historical hash.
Sources:
- https://learn.microsoft.com/en-us/windows/win32/api/wintrust/ns-wintrust-wintrust_data
- https://learn.microsoft.com/windows/win32/api/wintrust/ns-wintrust-wintrust_file_info

Gate 1 public source review: CLI changelog v1.1.13 (2026-08-14)
introduces Gemini API key mode and custom Gemini-compatible endpoint;
this predates 1.5.16. Official authentication docs require separate
Gemini API credentials and modelProvider=gemini for this route.
This is not evidence that the existing signed-in account's Carbon
entitlement, effective model/effort or cost conditions carry over.
Enterprise gateway changelog evidence is in the IDE/ACP extension
release stream (v1.3.0, 2026-09-29); do not equate that version with
the standalone CLI. No demonstrated exclusive generation routing,
no documented preventive provider request count cap for the existing
account-based CLI mode. Public changelog describes automatic in-process
retries and silent ACP retries, so local submit counts are insufficient.
A custom endpoint is a conditional architecture candidate, not a verified
live adapter. Defer implementing a real gateway or installing any
configuration until exclusive routing, model mapping, cost/auth changes,
and native video forwarding are verified and explicitly authorized.
No retry, fallback, connection or actual provider generation authorized.
Sources:
- https://antigravity.google/docs/install
- https://antigravity.google/docs/changelog
- https://antigravity.google/docs/cli/reference
- https://antigravity.google/docs/enterprise

Corrective changes are awaiting exact-head Windows/Ubuntu CI; do not
run the operator script until CI success and its new exact hash have
been independently verified. RELEASE HOLD, all live approvals zero.

### Gate 1 bounded synthetic permit feasibility (2026-12-02)

Further version-specific CLI changelog review, distinct from the
extension release streams: v1.5.5 documents Carbon via ADC and HTTPS
requirements for remote enterprise gateways. v1.5.7 fixes Carbon
thinking-level mapping through an enterprise gateway; v1.5.8 adds
Carbon Low/Medium/High via Gemini API key mode. Thus standalone CLI
1.5.16 has documented candidate support for these modes, not merely
current feature documentation. v1.2.1 describes in-process API retries;
later 1.5-series release notes describe silent ACP retries, background
title generation and saved-login fallback on absent credentials.
These facts make exclusive provider ingress, auth isolation, and
pre-generation enforcement mandatory, including non-user/background
generation. The existing consumer account mode has no verified strict
cap; do not assume enterprise or direct API access shares its quota.

The official Carbon API model page documents stable gemini-4-carbon,
video/audio inputs and high thinking. Standard paid-tier published
pricing: input USD 4 per million tokens, output USD 20 per million
tokens including thinking; no free tier. Cost and authentication
changes require operator approval. A common model code is not proof
of identical model revision, agent prompt, or effective effort across
the CLI, gateway and direct API. Native MP4 forwarding by this CLI,
exclusive routing, current provider identity and cost remain unverified.
Sources:
- https://antigravity.google/docs/changelog
- https://antigravity.google/docs/install
- https://antigravity.google/docs/enterprise
- https://aistudio.google.com/docs/models/gemini-4-carbon
- https://ai.google.dev/gemini-api/docs/video-understanding

A bounded, test-only one-use permit rehearsal is added at
tests/test_wp5_gate1_permit.py, without any callable production adapter,
network listener, HTTP client, credential access, user data, or operating
ledger integration. It uses disposable SQLite, two fixed synthetic slots,
exact synthetic contract/generation/model/effort/prompt/media/session/
permit/route identity and expiry, BEGIN IMMEDIATE plus conditional UPDATE,
FULL synchronous commit before a fake forward, and a separate fake
forward counter with no uniqueness constraint masking duplicates.
No refund or reset, no real provider requests. The proof is conditional
on an exclusive enforcement boundary and intact local database; it does
not test provider-side internal processing, filesystem durability under
power loss, authenticated live permits, real request serialization,
out-of-band bypass or gateway exclusivity.

Local isolated Linux Python 3.13.5 run: 7/7 tests passed in 0.203 s.
Test file SHA-256 d6bae98863d1d5adfc0830bf9dc895e1340e97b7bedadc2578d661bbb31d32c2.
Tests cover two slots, duplicate and reinitialization refusal, invalid
identity/expiry/route, ten concurrent requests, timeout/disconnect,
consume before fake forward, actual child process exit before/after
fake forwarding and reopen, missing DB fail-closed. This is not exact
Windows/Python 3.12 CI evidence. CI #307 is for the previous Gate 0
corrective commit; new exact-head CI must be independently checked.
No actual AGY/ACP connection authorized; actual provider request cap
NOT_VERIFIED, all operating fences preserved, RELEASE HOLD.


### Gate 0 offline adapter baseline freeze and CI #308 final review (2026-12-02)

External exact-head review completed. CI run 46835397999, attempt 1,
workflow #308, head bf2334630f7b391f827878d8c477d4e9e3ff782c,
checkout 9e2d95a0ad0545e6479640dc1422af6193f64d64: SUCCESS.
PR #31 remains open/draft. Main and the CI #303 production-code
baseline 9e289cf08fe0f3dda0beb01c60961d5ff18e5b86 are unchanged.
CI #306 failed the frozen import test; #307 was cancelled; #308
supersedes both for the new adapter and test-only permit scope.

Windows job 143302599542: 814 tests, 814 passed, 0 failures/errors/skips,
872.032 seconds. Ubuntu job 143302599699: 814 tests, 804 passed,
0 failures/errors, 10 platform skips, 139.192 seconds.
All five Gate 0 tests and seven Gate 1 synthetic permit tests passed
on each OS. The frozen projection defect is closed within this scope.
Public source audit job 143302532359: 179 tracked files, 0 violations.
All five subsequent WP4/WP5/Phase 5E/5F/5D preflight steps and final
summary passed on both OSes. No new regression defect found.

The Windows nine native structural predicates are all true:
native_success, native_faults, job_lifecycle, anonymous_pipe,
native_journal, journal_process_kill, disposable_production_ledger,
job_attribute_failure, bounded_parent_handles. Native success:
18/18 input bytes, one input/ACK attempt each, child exit 0, read
error 109, zero handle close failures. All six fault scenarios
verified; closed pipe error 232, zero bytes written. Process kill
recovery Windows 4/4, Linux applicable case 1/1, no replay.
Six-chunk native journal: 5 reserved, 4 settled, 1 remaining,
0 native attempts after reopen. Parent handles 227 before and after
eight samples. All native evidence is synthetic, not AGY transport.

Both exact compact JSON strings in the job logs, schema
wp5_v9_ci_acceptance_v1, were independently SHA-256 recalculated:
Windows 21118 bytes,
617b630e6dbdb1a1b49129515af14732e52634a652fb6116f788cac09d4d9180;
Ubuntu 2470 bytes,
670acb922f6e46d841359bc4ff4689c0afd094b909f5db69342b34f28e0c4e84.
Both match emitted digest and CI context. No uploaded artifact was
available. UNIT_SUITE_PASS_ONLY and PENDING_EXACT_FULL_CI are expected
internal report fields, not failed external workflow review.

Freeze the Gate 0 adapter offline baseline at exact CI #308 head
bf2334630f7b391f827878d8c477d4e9e3ff782c. This is a separate
immutable reference from the CI #303 frozen runtime reader modules.
Adapter ytresearch/wp5_gate0_readonly.py, last code change
0c24a17dee7b449d808996e3ddfafab61cd1f318, 24259 bytes, Git blob
9c285145d571ecac32a1134975aea87ed9768421, SHA-256
95c20539da76cc3bfd69a7ad48b54daaa9aabe832e7a09cb0c2eea3c6647ed78.
Do not replace that baseline with a later documentation-only head.
No repeat of the offline suite is a new operator requirement.

Final bounded Gate 0 local read-only contract:
- trusted Windows Python 3.12, isolated/no-site/no-bytecode;
  check exact adapter bytes before execution, use explicit local paths.
- use existing frozen source directory or archive; the adapter
  checks all 69 CI #303 Python blob identities, including raw line
  endings. A checkout with converted line endings can fail closed;
  use the exact frozen source archive instead, without checkout changes.
- use the previous static report (raw SHA-256) and three previous
  ACP, R9 and stopped-attempt reports (canonical content fingerprints,
  not signatures); no regenerated or fabricated reports.
- operator must confirm original AGY session and other writers are
  inactive; check absence of named processes/controller locks.
- current executable identity and fixed-literal recheck only as
  needed to bind this audit to the earlier static evidence; no
  executable launch, config or credential discovery.
- revalidate the complete reviewed ledger summary, generation and
  history records, bound media and claims, preserved failed attempt
  and run-control, and count eligible already staged unused candidates.
  Repeat ledger/history and candidate aggregate checks. No candidate
  selection freeze, new plan or media staging.
- stdout-only aggregate JSON wp5_gate0_readonly_v1. Operator may save
  stdout to a new report outside runtime; never overwrite evidence.
  A failure report is valid evidence to return, not a reason to replay.
- exact success status LOCAL_CHECKS_COMPLETE_VENDOR_TRUST_UNVERIFIED,
  exit 0, means bounded local checks completed only. If no distinct
  candidate pair exists, Gate 2 is still not ready. If any mismatch or
  nonzero exit, stop for review; no automatic retry or repair.
- independent vendor trust remains UNKNOWN; no unreviewed native
  trust API or online revocation lookup inside this audit. No OS-level
  sandbox or atomic snapshot claim; read-only defense applies to
  reviewed frozen code in a cooperative quiet window.

Operator invocation (explicit previously known local paths, no AGY
execution or network activity during the audit):
```powershell
& $Python -I -S -B $Script --source $Source --runtime $Runtime --exe $AgyExe --static-report $StaticReport --acp-report $AcpReport --r9-report $R9Report --stopped-report $StoppedReport --confirmed-inactive
```
The final flag is permitted only after explicit operator confirmation.
Check the script length and SHA-256 before invoking it. The static
report and binary must match their historical evidence. The frozen
archive is https://github.com/mozzibara/youtube-ai-research/archive/9e289cf08fe0f3dda0beb01c60961d5ff18e5b86.zip
and the exact adapter is https://raw.githubusercontent.com/mozzibara/youtube-ai-research/bf2334630f7b391f827878d8c477d4e9e3ff782c/ytresearch/wp5_gate0_readonly.py .
Any transfer of those public files is a separate preparation step,
not part of the read-only offline audit.

Gate 0 local execution remains NOT_PERFORMED until the actual operator
report is reviewed. Vendor trust, provider request cap, actual
transport, native MP4 delivery, provider model, effective effort and
provider usage remain UNKNOWN or NOT_VERIFIED. Gate 1 is not
authorized. No actual model calls, AGY/ACP execution/connections,
approval, reservation, replay, refund, fallback or production ledger
mutation authorized. RELEASE HOLD. This documentation-only record
does not authorize main merge, release or another live experiment.


### Gate 0 operator read-only acceptance closure (2026-12-02)

Decision: GATE0_LOCAL_ACCEPTANCE=PASS/CLOSED for the bounded local
read-only scope. No repeat local inspection required absent changed
inputs, new generation, or a specific defect. Gate 0 vendor trust
remains unresolved; Gate 1 is not authorized. Both frozen baselines
remain unchanged: CI #303 runtime reader and CI #308 adapter.
Documentation-only head 7e3c45920db67fd13c2dfc7ac5f75f0c10ea8cbb
also passed workflow #309 (run 46839132778).

Operator first report: 763 bytes, SHA-256
6c6ac5de2063a66f476ecdd9b62ace184509cfcbf68e0de39d6b0709be1c59e8.
FROZEN_SOURCE_BLOB_MISMATCH, no completed checks. Exact mismatch
cause/file not identified. Corrected input to exact CI #303 commit
archive (no working-tree fallback); no code, prior reservation,
runtime or ledger repair. Subsequent successful report:
schema wp5_gate0_readonly_v1, 2496 bytes, SHA-256
d182282a55fb3ea7bd62a1d64752a4fd3e9cb198b3e44bd509bdab21d5c34f8a,
independently recomputed from uploaded bytes and matched operator
console. Exit 0; LOCAL_CHECKS_COMPLETE_VENDOR_TRUST_UNVERIFIED.
Preserve both original reports privately; do not commit raw reports,
local paths, source/media identifiers or private history digests.

Reported 69/69 frozen blobs verified; four historical input reports
validated (static exact raw hash, three canonical content matches).
Executable historical identity matches previously recorded binary
digest; not independent vendor provenance. Historical ACP readback
candidate only: image=true, embeddedContext=true, audio=false,
current session unverified, actual effective model and MP4 delivery
UNKNOWN. Named processes and controller/review locks observed zero,
operator confirmed inactive, provider inactivity unverified.

Reported ledger state TWO_MATCHING_READONLY_VALIDATIONS, two
generations, active consumed/reserved 1, cumulative 2, remaining 0,
unresolved 0, approval_closed=false. History matched across the two
observations; atomic snapshot not verified. Prior stopped attempt
REVIEWED_FAILURE_PRESERVED, no replay. Do not close the exhausted
generation, reset, refund, or authorize a new generation here.
Report is aggregate operator-supplied evidence, not a signed
attestation or independent inspection of the entire private ledger.

Eligible already-staged candidates: 0, distinct pair=false, new plans
created=0, selection_frozen=false. Gate 2 needs separately approved
offline preparation of two distinct eligible single-300s inputs.
Do not infer absence of all cached source assets from this count.
Gate 0 local closure does not certify Gate 2 readiness.

Reported model requests, AGY process starts, ACP connections, new
approvals and reservations all zero; production ledger modified=false.
Actual provider requests null, provider usage UNKNOWN. Independent
vendor trust UNKNOWN_NO_INDEPENDENT_TRUST_ANCHOR. Gate 1 actual provider
request ceiling NOT_VERIFIED; synthetic permit PASS is not actual
gateway evidence. Live execution false, transport BLOCKED, RELEASE
HOLD. New actual call/AGY/ACP approval ceilings remain zero.

Product completion boundary: the original goal remains a URL-to-full-
video source-faithful transcript with original responses, physical
window coverage, explicit missing spans and minimal operator interaction.
WP6 cached URL/ID and local media input, explicit acquisition plan and
download interface, physical planning/staging, progress/queue status,
recovery and review-required export are implemented offline; new URL
network acquisition has fixture evidence, not actual end-to-end acceptance
of this interface. WP1-WP3 sampled research and WP4-J single 300s
integration are historical evidence only. Real provider model, native
MP4 ingress, safe dispatch and multi-chunk live completion are not
accepted. No claim of unattended full-video transcription, complete
visual/OCR extraction, long-video accuracy, or production readiness.
Prioritize verified usable end-to-end product behavior over further
generic offline diagnostic expansion. Two-slot pilot proposal is bounded
single-window acceptance, not full-length multi-chunk product acceptance.
No new live call, connection, acquisition, staging, main merge or release
authorized by this record.


## Product-first full audiovisual extraction roadmap (2026-12-02)

ACTIVE PRODUCT ROADMAP. Supersedes earlier work sequencing and the
transcript-only product scope, not historical research, frozen baselines,
immutable artifacts, safety constraints or the separately approved pilot
contract. Goal: one valid authorized YouTube URL (or an authorized local
source) to a source-faithful, chronological, reviewable full-video
knowledge bundle: all audible speech plus visible slides, screen text,
code and commands, formulas, tables, charts/diagrams and meaningful
on-screen actions. Preserve original evidence and every physical interval.
"Full" denotes full-duration processing with explicit unreadable/missing
coverage, not a guarantee of recognizing every pixel, concealed text or
every spoken word. No invented content or unlabelled estimates.

### Existing components and product gaps

Reuse WP4 physical windows, WP5 ledger/reservations/recovery and WP6
workspace/acquisition/export. Existing transcript prompt is deliberately
speech-only; do not weaken or silently replace its frozen semantics.
Current transcription encoding H264_640x360_1FPS_AAC_16000_MONO_64K_V1
is unsuitable as the only evidence for small code, formulas and transient
screen content. Acquisition currently fixes combined MP4 <=720p, 250 MiB,
600 seconds; these are conservative initial constraints, not adequate
general high-resolution long-video coverage. Existing planner duration
ceiling 24 hours and 720 chunks are structural limits, not live proof.
Existing default Flash Medium remains historically named and live blocked.

Reuse multimodal.py local media cache, JSON3 parser, media probing, scene
transitions, high-res frames, ROI crops, boards, alignment and deterministic
Markdown assembly; multimodal_quality.py classification, frame dedup and
provenance. The older scene detector samples at 2 seconds with 4-second
minimum scene; this can miss brief or localized changes. Old resumable
pipeline requires JSON3 and includes adaptive Flash/Argon escalation.
Do not call its live orchestration or legacy video URI routes; port only
reviewed local utilities behind current fences. Captions optional proxy,
not required input or ground truth; never feed reference captions or
human gold to blinded primary extraction. WP6 export is speech-focused,
review-required and source-faithfulness=false. Extend via versioned new
schemas without altering old hashes, source or captures.

### Active priorities, dependencies and exit criteria

P0-A (parallel offline): unified versioned product job and source manifest;
URL normalization/cache lookup; authorized acquisition plan, explicit
download consent, no arbitrary URL/flags/credential scans; local media
alternative; validate source ID, actual A/V streams, PTS, duration,
resolution, hash, rights and size/disk/time estimates. Preserve original
highest available permitted resolution and native frame timing; split
download/merge if supported, explicit quality loss/unsupported format;
bounded resources and fail closed, no automatic network retries. Never
bypass restrictions. Silent/no-audio video and VFR handled explicitly,
not falsely failed or marked speech COMPLETE; existing WP4 contracts
remain unchanged and new path versioned. Actual download still requires
separate consent.

P0-B (parallel offline): local visual evidence index before any new model
dispatch. Stream-decode original once with monotonic normalized source PTS
and frame identifiers; low-res change detection plus tile/ROI changes,
text-region change and bounded periodic samples (initial candidate:
1s baseline, adaptive densification around cuts, edits, scrolls and
animations; decode all frames for cheap change analysis where feasible).
Retain first/last, before/after and representative sharp original frames;
compare local region changes before near-duplicate removal, retain
state versions and first/last seen times; record sampling/decode gaps,
resource caps, occlusion and unreadable regions. Full-frame reference
plus original-resolution crops, hash, transform/bbox, source timing,
no super-resolution claims. Do not promise exhaustive event recall.

P0-C (parallel offline): typed visual extractors with local OCR first,
optional preinstalled/pinned offline layout/table/formula recognition.
Benchmark candidate Tesseract and PaddleOCR PP-StructureV3 on project
fixtures before dependency selection. No implicit model/weight downloads
or cloud OCR. Local inference is separately distinguished from remote
provider calls. Preserve raw OCR text, boxes, reading order, uncertainty.
Slides: slide/state revisions, hierarchy, text, diagrams and crops.
Code/terminal: exact visible characters, whitespace/indentation, file
labels, line numbers, scroll overlap, edit revisions, commands/results;
never execute extracted code or reconstruct hidden lines. Formulas:
visible source plus proposed LaTeX, symbol ambiguity, parse checks only,
no inferred terms. Tables: cells, spans, row/column headers, units,
missing cells, CSV/JSON plus image. Charts: type, axes/scale, labels,
legend, visible numeric labels, separate approximate digitization only
with explicit calibration/uncertainty; never fabricate raw data. Diagrams
and actions: visible objects/relations, UI changes, time-linked screenshots;
unobserved/uncertain separate. Human review of ambiguous evidence.
No automatic model escalation, retry or rewriting original evidence.

P0-D (critical live dependency, design/offline only now): select smallest
verifiable actual transport/provider preserving subscription preference
if feasible. Existing AGY route first candidate, not assumption. Direct
API or local speech engine are alternatives requiring separate decision
on costs, credentials, quality and scope. Same exact input/session/model/
effort and native media ingress, independent vendor trust or explicitly
approved revised trust boundary, exclusive upstream generation cap for
all foreground/background requests, durable one-use permit before
forward, no hidden retry/fallback, no bypass of hard fences. Keep two
independent 300s pilot slots as existing design, zero approved now.
Gate 0 local CLOSED; vendor trust UNKNOWN; 0 eligible staged candidates,
ledger remaining 0. Need separately authorized offline candidate staging
and then separate no-submit/live approvals. Synthetic permit not a
provider-cap proof. If AGY cannot meet required boundary, stop and
present alternatives; do not expand terminal diagnostics indefinitely.

P1-E: integrate unchanged speech response contract with separate visual
evidence sidecar, local speech optional candidate (benchmark first),
physical 300s efficiency / 120s quality profiles preserved for speech.
If later a verified multimodal provider can jointly produce speech and
visual data under one request, treat it as a new versioned experiment,
not current capability or automatic extra calls; pin complete input
and schema. No extra visual requests by default. Per job estimate
ceil(duration/profile) base speech slots minus valid reuse, optional
visual provider slots separately approved. Missing budget => stop before
dispatch; prior consumed slots never refunded. Provider payload limits
and model token/output truncation explicit. Original response immutable.
No model-generated timestamps treated as measured PTS.

P1-F: canonical chronological evidence graph and deterministic bundle.
Versioned records source/job/physical window, speech span, frame/state,
visual item, content revision, evidence refs, quality/coverage and
export manifest. Stable IDs from content and scope; source hash, observed
PTS/span, bbox, frame/crop hash, extractor/version, raw/canonical text,
origin (observed/OCR/model/human/derived), uncertainty, relationships.
Separate speech from screen content and inference; same evidence can
link multiple spans without duplicate data. Match via time interval
intersection and explicit evidence links; preserve disagreements;
dedup only with provenance and revision separation. Report physical
coverage, speech capture coverage and visual inspection/sampling
coverage separately, plus unknown/unreadable spans. No missing intervals
silently dropped. Output chronological report.md, full transcript TXT,
structured timeline JSON, slide/code/formula/table/chart inventories,
CSV for tables and calibrated series where present, relative evidence
image links, review queue, quality summary, hash manifest. Atomic
immutable no-clobber export, path safety, escaped untrusted content.
Raw assets and output stay private.

P1-G: unified product CLI proposal (not yet implemented):
  ytresearch extract-video <YOUTUBE_URL> [profile/authorized source]
  ytresearch extract-status <JOB_ID>
  ytresearch extract-resume <JOB_ID>
  ytresearch extract-export <JOB_ID>
One visible source/quality/storage/call-budget preview, explicit network
consent when needed and separate model approval, no repeated manual
file paths, per-chunk progress with reason, stop/pause and verified
resume/reuse. Default plan/offline until live gates accepted. Existing
low-level commands kept for maintenance. Separate acquisition, speech
and visual checkpoints; no success on missing output. Offline/local
test with approved or synthetic media before live use.

P2-H: evidence-based product acceptance. Fixtures with known speech and
screen states (static slide, slide reveal, scrolling/editing code,
terminal, formulas, merged tables, linear/log charts, brief overlays,
no audio, VFR, corrupted/truncated inputs, boundary crossing, prompt
injection as data). Three authorized representative videos (lecture,
coding, math/data) across Korean/English and mixed text, independent
human-reviewed sample gold; hold out reference from primary input.
Proposed targets to confirm after baseline (not achieved):
100% exact physical partition coverage; zero unmarked decode/missing
intervals, zero fabricated critical content in reviewed sample, 100%
evidence links/hash validity, zero unauthorized dispatch/replay.
Speech normalized CER <=10% on reviewed sample with per-video scores
and raw CER/WER; visual text CER <=5% on legible gold regions; visual
state recall >=95% for predefined salient events visible >=1s with
shorter events separately evaluated; visible code exact line >=95%;
formula symbol/token exact >=95%, table cell exact >=95% on legible
gold; chart axis/legend/visible labels exact >=95%, numeric digitization
separate tolerance when calibrated. Report precision, recall, denominators,
per-class results, unknowns and abstentions, not pooled score masking
failure. Targets are provisional and never certify universal completeness.
Test one actual 300s slot then independent second only if first fully
settles, under existing proposed two-slot contract. These are not
multi-chunk acceptance. A real contiguous >=2-chunk full-video run
and subsequent representative longer URL-to-export run require a
separate approved budget/contract; no extra calls implied. If only two
calls ever allowed, restrict release to validated scope, not claim
long-video automation. Final manual/automatic release scope only
after actual evidence and explicit owner approval.

### Work excluded from active product path

CLOSED/maintenance only: repeat Gate 0, static executable audit,
additional native synthetic stress, generic ledger/lock/CI expansion
without reproducible product defect. Retain all existing regression
tests, frozen #303/#308 and original evidence; run affected tests and
standard CI for code changes. Do not reopen WP1-WP3 model/chunk/overlap/
context sweeps, automatic correction or fixed-bin splice. Defer alternate
TUI/ACP/UIA/ConPTY/Statusline transport experiments once one verified
route is selected; no simultaneous speculative routes. Defer GUI/web
dashboard, cloud/multi-account/distributed scheduling, autonomous retry,
automatic fallback, multi-video live queue, translation, summaries,
advanced search and document beautification until core single-video
source extraction accepted. No demand for full semantic understanding
of arbitrary animations or reconstructing unseen data. No deletion of
legacy code/evidence. Prioritize actual user-visible deliverables,
not counts of tests or diagnostic tools.

Dependency order: P0-A/B/C and schema/export foundations can proceed
offline in parallel with P0-D design; P1-E/F/G integrate on fixtures
without live routes; actual acquisition, candidate staging, approval
generation, no-submit session and real pilots are separate authorized
operations. Gate 1 remains BLOCKED; approved new model requests,
AGY executions/connections and ACP connections zero. No new downloads,
private runtime mutation, approval/reservation, provider fallback,
main merge or release authorized by this planning record. RELEASE HOLD.

Candidate external technical references (selection not yet validated):
https://www.paddleocr.ai/latest/en/version3.x/pipeline_usage/PP-StructureV3.html
https://tesseract-ocr.github.io/tessdoc/ImproveQuality.html
https://ffmpeg.org/ffmpeg-filters.html
https://www.youtube.com/t/terms


### Product offline vertical slice P0-A/B/C and P1-F (2026-12-03)

New versioned modules av_source, av_visual, av_extract, av_bundle and
av_product are additive; frozen WP4/WP5 files and existing gates unchanged.
P0-A: existing strict video ID parser, read-only local/cache MP4 resolver,
prefer manifest-pinned highres rendition, source SHA-256/size and PyAV
stream timing/resolution verification, no embedded audio and separate
rendition status, offline high-resolution acquisition proposal with explicit
resource bounds. Actual new downloader/merge and separate sidecar audio
alignment not implemented. No source acquisition or private runtime use.
P0-B: decode local MP4 frames with actual PTS, tile change and periodic
sampling, before-change and final frames, native-resolution PNG with hash,
bounded count/bytes/time checks and explicit coarse timing gaps. No claim
of exhaustive salient-event recall; soft per-frame deadline, not hard
process/disk quota. Unknown visual completeness remains explicit.
P0-C: explicit installed Tesseract command only (no installation/weights
download), strict TSV word/box/confidence validation, raw OCR evidence,
conservative screen/slide/code/terminal/formula/table/chart candidates.
No exact whitespace reconstruction, formula-to-LaTeX, table span recovery,
chart digitization, semantic diagram/action recognition or PP-StructureV3
adapter yet. OCR accuracy and actual installed engine acceptance pending;
typed heuristic candidates are not verified content. No OCR by default.
P1-F: chronological frame observations and speech windows, optional exact
single-video archived WP6 export source/hash binding (no inference across
renditions), missing/unrecognized spans, typed JSON, safe table CSV,
literal Markdown and TXT, original frame/TSV references, no-clobber sealed
manifest and verification. Local unsealed job blocks instead of replay;
short output path required; review-required only. No provider route.
Offline entrypoint (examples only):
    python -m ytresearch.av_product acquisition-plan Tst00000001
    python -m ytresearch.av_product run --root PRIVATE_OUTPUT --source-root PRIVATE_SOURCE --local-media fixture.mp4
    python -m ytresearch.av_product run --root PRIVATE_OUTPUT --source-root PRIVATE_SOURCE --video Tst00000001 --ocr --language eng
Optional archive input requires all of --speech-plan, --speech-bundle,
--speech-manifest; exact existing WP6 verified export and matching
single primary MP4 manifest, never create a new model request.
Tests use synthetic FFmpeg media, actual decoder, deterministic TSV
fixture and no actual OCR invocation; targeted real OCR benchmarking
and high-res acquisition implementation remain. CI must establish exact
head success; no claim of full product acceptance. All actual AGY/ACP
connections, new model calls and approvals remain zero; RELEASE HOLD.


### CI #312 final review and high-resolution / long-video increment (2026-12-03)

Exact head 9b9bb28a497d7f6bcab1efa9823d8d7aba54ca38, run 47001548836,
attempt 1, checkout f336f9b1dee7cf9192c4a449d312f5559b04ab17: SUCCESS.
Windows 827/827 PASS (997.045s), Ubuntu 817 PASS + 10 expected platform
skips (176.947s), zero failure/error. All 13 audiovisual tests passed
on each OS; audit 185 files, zero violations; all five subsequent
preflights and final summary passed. Pillow getdata deprecation observed
on both OSes; replace with tobytes. No failing regression discovered.
No actual model call, acquisition or AGY/ACP connection authorized.

Add av_acquire: immutable explicit plan, separate consent, exact one
download attempt via installed yt-dlp with fixed video ID, MP4/M4A
native format choice, FFmpeg merge, no re-encoding flag, zero configured
retries, abort missing fragments, no config/plugins/exec, size/resolution/
duration/stream checks, headroom estimate, immutable intent and receipt,
no replay of unsealed attempt, verified reuse without network.
Native progressive MP4 alternative is format selection, not retry.
Actual codec preservation and site stream completeness are not attested;
yt-dlp max-filesize and free-space checks are not hard disk quotas,
subprocess timeout is not full descendant cleanup. No cookies or
restricted-access bypass. Download remains unexecuted and requires
separate explicit consent. See https://github.com/yt-dlp/yt-dlp .
Acquired source resolves by receipt and exact video ID, no overwrite of
legacy cache. Product run accepts --video and --acquisition-key.
Example only:
    python -m ytresearch.av_product acquisition-plan Tst00000002 --root PRIVATE_SOURCE --max-height 2160 --min-height 1080
    python -m ytresearch.av_product acquire --root PRIVATE_SOURCE --key EXACT_KEY --confirm-download
    python -m ytresearch.av_product run --root PRIVATE_OUTPUT --source-root PRIVATE_SOURCE --video Tst00000002 --acquisition-key EXACT_KEY
Second command is NOT authorized by this record.

Version av_visual_index_v2 and av_job_v2: adaptive per-duration bucket
interval and retention allocation with final-frame reservation; retain
first/periodic and before/after changes within allocation; explicit
suppressed change candidate counts and observed retained gaps. Low-res
PyAV scaling before Pillow conversion; full-res PNG only on retention;
identical PNG hashes reuse exact original evidence path, repeated OCR
hash reuses exact local TSV bytes with per-frame record. Bound total OCR
raw/record size; bundle no longer retains all raw TSV bytes in memory.
Expose scan frame/decode/byte/time budgets in product CLI; no universal
24-hour speed, disk, memory or semantic completeness guarantee. High
motion can coalesce observations, reported explicitly; byte/time limits
still fail closed; no automatic rerun. Existing v1 bundle files untouched.
Synthetic tests include actual local FFmpeg stream-copy merge with mocked
network downloader, wrong ID, no replay, verified acquired product,
long-duration arithmetic and short static/motion fixtures. No real
YouTube download or installed OCR run. Specialized recognition, real
long-duration benchmark and actual speech provider remain open.
Frozen WP4/WP5/CI #303/#308 unchanged; zero new model/AGY/ACP approval.
RELEASE HOLD pending exact new CI and actual acceptance.


### CI #313 final review and Pillow compatibility correction (2026-12-03)

Exact head c6b7532274aefbd07e9945dfd4e3b35fd88b58a8, run 47016007154,
attempt 1, checkout 678b513830781c9aee5426a7fad6b96ee064e576: SUCCESS.
Windows 834/834 PASS (945.767s), Ubuntu 824 PASS + 10 expected native
Windows-only skips (164.547s), zero failure/error. All seven acquisition/
long-video tests and all thirteen prior AV tests passed on both platforms.
Public audit 187 files, zero violations; compile, all subsequent five
preflights and final summary passed. Native required platform evidence
complete. Both exact JSON payload SHA-256 digests independently
recomputed and matched log values:
Windows (21118 bytes):
16ad124896e5b9d5cc85765419749e7ce1e37b048da12b2100831f2a5ced4414
Ubuntu (2470 bytes):
85b2c694d6c6aab48a7f1e7df6fb135b801af2176b1533f373e7d7b4e77d73b3
No failing regression. Previous av_visual getdata warning absent; remaining
Pillow getdata deprecation in multimodal_quality.deduplicate_visual_frames
observed on both OSes. Change L-mode grayscale signature from list of
getdata values to tobytes with identical row-major unsigned pixel
comparison, preserving thresholds and temporal dedup policy. Add
regression for identical, distinct and distant frames with DeprecationWarning
as error. This is a targeted compatibility correction, not new diagnostics.
CI #303 immutable source archive and #308 Gate 0 manifest unchanged:
the old archive still contains the original multimodal_quality blob.
Do not use updated working-tree files as the frozen archive.
New regression CI pending at time of commit.

Acquisition/long-video slice verified on local synthetic MP4 streams,
mocked download and OCR, short frame fixtures, and long-duration budget
arithmetic only. No actual YouTube access, 4K long-video throughput,
real OCR quality or provider transport attestation. All live safety
limits unchanged: zero approved model calls, AGY/ACP connections,
no new approvals or reservations; provider usage UNKNOWN, actual
transport BLOCKED, release HOLD. Gate 0 local acceptance remains CLOSED.


### CI #314 regression repair and product checkpoint/CLI increment (2026-12-03)

CI #314 exact head a05c1fe682cc5cf1fd0c2ea5b49ab65652c9e691 run
47018787229: audit PASS; Ubuntu 835 tests, one failure, 10 platform
skips, new Pillow test PASS. Failure in frozen import fixture:
AssertionError multimodal_quality.py. The fixture incorrectly read
current checkout bytes against CI #303 manifest. Fix fixture to read
all 69 exact pinned Git objects from FROZEN via git show, verify each
blob, stage disposable directory and use the unchanged g.source_bytes
in isolated child; fetch history in CI checkout. No runtime changes,
no weakened digest check, no network in the test itself. Windows was
still in progress at initial inspection; new CI supersedes it.

Add av_job_v3 private job contract, OS cooperative process lock,
immutable bucket/scan/visual/OCR checkpoints, pause at checkpoint,
explicit local-only resume, verified sealed bundle and status. During
interrupted scan, re-decode from source start and compare immutable
bucket records/PNG; no unverified keyframe seek. A completed scan is
reused; per-frame sealed OCR raw hash and derived items verified and
reused. Unsealed local OCR may be recomputed on explicit resume;
never applies to acquisition, model calls or production reservations.
No automatic resume. Soft limits remain; large scan prefix may be
redecoded, no guaranteed hard real-time pause or full crash atomicity.
Status checkpoint counts are observed, not independently certified.
V2 legacy command behavior unchanged. Add conservative code view
geometry/unique exact scroll overlap candidates and screen-state
sidecar, no hidden lines, semantic actions or exact indentation claim.

Product CLI (offline plan default):
  python -m ytresearch extract-video Tst00000002 --root PRIVATE_OUTPUT --source-root PRIVATE_SOURCE
  python -m ytresearch extract-video --local-media fixture.mp4 --root PRIVATE_OUTPUT --source-root PRIVATE_SOURCE --run-local
  python -m ytresearch extract-status JOB_ID --root PRIVATE_OUTPUT
  python -m ytresearch extract-pause JOB_ID --root PRIVATE_OUTPUT
  python -m ytresearch extract-resume JOB_ID --root PRIVATE_OUTPUT --source-root PRIVATE_SOURCE
  python -m ytresearch extract-export JOB_ID --root PRIVATE_OUTPUT
Missing cache yields a persisted acquisition proposal only. Exact key
and explicit --confirm-download required for separate actual acquisition,
not authorized now; URL identity checked before acquisition. --ocr
explicit installed local engine; archived speech requires all exact
references; missing speech remains visible. No live provider path.
Add 9 synthetic regressions for interruption, OCR reuse, pause,
contention, source change, corrupt checkpoint, CLI, acquisition proposal
and scroll overlap. Exact CI must pass before offline acceptance.

Remaining product audit: P0-A offline acquisition implemented, actual
site download/4K/native codec preservation and alignment unverified.
P0-B bounded adaptive scan and cooperative resume implemented, long
video throughput and brief event recall unverified. P0-C OCR and
typed candidates only; real installed OCR/weights, specialist formula
LaTeX, table spans, calibrated chart series, diagram relations, exact
code indentation/revision quality need additional development/evidence.
P0-D vendor trust and provider request boundary BLOCKED. P1-E archived
speech integration only, actual new speech remains BLOCKED. P1-F
review-required bundle and conservative screen/code sidecar implemented,
quality evaluation and comprehensive provenance remain incomplete.
P1-G basic offline CLI implemented, user PC path/UX acceptance pending.
P2-H real full-length multimodal acceptance not authorized. Do not
declare offline full product complete while specialized extractors
remain missing. Defer generic diagnostics, GUI, distributed queue,
translation/summary. Zero new model/AGY/ACP approvals, no actual media
download or private runtime mutation in this development. RELEASE HOLD.


### Product offline scope review and conservative typed structure increment (2026-12-03)

Static follow-up: Gate 0 directory-input path validator is Windows-only.
Use a disposable ZIP with the exact frozen archive prefix and 69 verified
git-show bytes, rather than directory input, for portable isolated CI.
Frozen adapter and its operator path guards remain unchanged.
CI #315 still running when this follow-up was prepared; not accepted.
av_job_v4 binds the new structure sidecar version before any real local
job acceptance. Add conservative slide change candidates (same title),
visible code geometry and unique exact overlap, literal linear LaTeX
candidates (abstain on ambiguous scope/layout), aligned OCR cell boxes,
numeric chart label candidates without axis assignment, and explicitly
observed inline diagram arrows without inferred graph edges. No claim of
specialist recognition, verified merged cells, exact code whitespace,
calibrated chart series or full UI semantics. Add four tests for formula
abstention, table alignment/chart labels, arrow observations and
download preflight identity/ref rejection. No actual acquisition or
local OCR invocation in development. New CI supersedes pending #315.

Exit audit: offline product foundation and single CLI implemented;
remaining specialist OCR/layout recognition engines and actual accuracy
benchmarks, long-video resource/seek performance, source timing and
native mux proof, whole-video source fidelity, plus actual provider
transport/budget remain open. Some offline engineering remains;
do not claim full offline product or release acceptance. Keep manual
only live policy, zero new approved model/AGY/ACP calls, no download
or private-runtime actions now, RELEASE HOLD.


### CI #316 product foundation baseline and quality evaluation (2026-12-03)

Freeze verified product foundation by immutable Git commit
b21ab6c5acf6078039d56b388aa1837fb724d575 (CI #316, run 47020496541,
attempt 1, checkout c1d5f53a683621d718f824ea08f7dd9a80393837).
All jobs SUCCESS. Windows 848/848 PASS (894.162s), Ubuntu 838 PASS
+ 10 expected Windows-only skips (149.250s). All 13 new checkpoint/
CLI/structure tests and all 34 AV tests passed on both. Public audit
191 files, zero violations; all five preflights and final summary PASS.
No warnings in examined logs. CI #314 frozen fixture regression and
Pillow compatibility test resolved on both platforms. Exact 69 frozen
Git blob ZIP fixture passed. Required native evidence complete.
Prior independent SHA-256 recomputation of exact CI log payloads:
Windows 21118 bytes:
00205a2479434b71e4b330517df1c0a11e699d850a14b5bd18d349ec7d62044a
Ubuntu 2469 bytes:
28071b32a51c2a191ee67a994933a926f18629894574f4109a3a2bdfa5403704
This baseline is a documented immutable reference, not a new tag,
branch protection, release or merge. CI #303/#308 and Gate 0 local
CLOSED unchanged. Product foundation only: acquisition mock, synthetic
scan, checkpoint/resume, CLI internal dispatch, structure candidates
and sealed bundle. Real site/installed OCR/long video/provider not
accepted. Do not confuse passing all existing tests with full product.

Add av_fixture and av_quality: locally generate eight 2-second
synthetic visual states (slide/reveal, code, linear equation, fraction,
table, chart, diagram), 640x360 2fps silent MP4 and separately authored
source-hash-bound gold JSON. No real media or credentials in Git.
Synthetic RGB marker validates retained visual state only, not semantic
recognition. Evaluator verifies sealed job/bundle, chooses first retained
frame within each gold window (no best-of), raw and normalized CER/WER,
position-sensitive exact per-class precision/recall, missing and extra
counts, speech exact window partition with missing/unmatched penalties,
explicit silent applicability, evidence integrity and threshold failures.
No reference enters actual extraction. Quality gold is not a signed
human attestation. No automatic quality approval. Proposed CER thresholds
5% screen/10% speech; candidate class exact precision and recall 95%;
marker recall 95%; physical partition and evidence required. No denominator
means NOT PASS, including silent fixture speech. Table unit is exact row
(not yet cell metric); chart series/diagram are exact observed candidates
(not calibrated tolerance/semantic graph evaluation). First-frame scoring
does not establish event-wide completeness. No specialist or representative
human gold acceptance. Offline exit stays BLOCKED, even if fixture metrics
pass; required actual human-reviewed corpus, specialist recognition,
long-video performance and actual speech/provider boundary remain open.

Example in disposable existing empty roots only:
    python -m ytresearch.av_fixture --root PRIVATE_FIXTURE
    python -m ytresearch extract-video --local-media fixture.mp4 --source-root PRIVATE_FIXTURE --root PRIVATE_OUTPUT --run-local
    python -m ytresearch.av_quality --root PRIVATE_OUTPUT --job-id JOB_ID --gold-root PRIVATE_FIXTURE
Evaluation is read-only; exit 2 when thresholds unmet, 1 on invalid evidence,
0 only when fixture thresholds met (not release). Eight regressions for
edit metrics, missing/duplicate units, speech windows, rendered visual
marker, missing OCR, source/window binding and abstention. Actual OCR
not invoked in these tests. Full CI pending; no user PC action, actual
download, model call, AGY/ACP connection, production ledger write, approval
or reservation. RELEASE HOLD.

Quality fixture follow-up (same date): draw calibrated linear chart axes
and labels consistent with authored points, score table cells with explicit
row/column positions as well as whole rows, and distinguish a silent
fixture's inapplicable speech CER from failure of the full product speech
requirement. Add two tests for table cell accounting and nonempty unrelated
mock OCR output scored against independent gold (never passed to the
extractor). Synthetic silent consistency is checked; all actual offline
exit blockers remain. Ten new quality tests total, CI #317 superseded
if cancelled by this follow-up. No actual provider, OCR installation,
private runtime or media acquisition.


### CI #318 final review and targeted quality-metric corrections (2026-12-03)

Exact head 3e72fcdf5154d5596ba562ce292d0cb5d0fa689d, run 47033382562,
attempt 1, checkout a7b60570ccb2e37603e9e0894562a2fd8e40d4a0: SUCCESS.
Windows 858/858 PASS (473.536s), Ubuntu 848 PASS + 10 expected
Windows-specific skips (140.831s), zero failures/errors. All 10 new
quality tests and all 44 AV tests passed on both platforms; public audit
194 files, zero violations; compile, five preflights and final summary
PASS; required native evidence complete. No warnings observed in the
examined logs. Independent SHA-256 recomputation of exact report bytes
matched both logged values:
Windows 21118 bytes:
7b69e156188186e5d92697ef2f6914b8b14ffc174cc76c96c5725f0417739074
Ubuntu 2470 bytes:
ff3b503b3b6af60a7e77fadc2ff19dc69e789722ff994ad0629f0c2ffb0e3e82

Existing tests pass, but targeted source review found two uncovered
quality scoring defects. Flattened table cell lists compared by zip
shifted otherwise correct later coordinates after a short/extra row;
compare exact row/column keys instead. Exact speech text could meet
CER threshold even for a CAPTURED_REQUESTED_SCOPE (noncomplete) row;
require existing WP6 COMPLETE states in addition to CER and no missing
or unmatched windows. Blank prediction for nonempty gold counts
as missing. Keep measured text CER separate from completion gate.
Add two targeted regressions covering both cases; report schema v2.
No change to extraction, archived speech, production ledger, live
guards or prior immutable reports. New CI pending. CI #316 product
foundation baseline and CI #303/#308 frozen references unchanged.
Quality test success is not specialist recognition acceptance:
rendered fixture retained all 8 markers, OCR-disabled CER 1, chart
series recall 0, silence consistency true; mocked unrelated OCR
penalized. Actual OCR, specialist engines, real long video, representative
human gold and actual speech/provider boundary remain unaccepted.
Offline product exit BLOCKED, RELEASE HOLD. Zero newly approved or
actual model calls, AGY/ACP connections or actual media downloads.


## CI #319 final evidence and locked remaining product scope (2026-12-03)

CI #319, exact head c67cde7105b057371a443cd70202feba10f3a10a,
run 47035884605, attempt 1, checkout f3194681d7a0b6f3100b1fdb7634b5f78053f75b:
all jobs SUCCESS. Windows 860/860 (694.423s), Ubuntu 850 PASS +
10 expected platform skips (113.368s). 46 AV and 12 quality tests,
including both table-coordinate and incomplete-speech fixes, PASS on
each OS. Public audit 194 files, zero violations; all preflights PASS.
No logged warnings; Native required evidence complete. Independent
SHA-256 recomputation matched Windows 21118-byte report
6ced25455b3c198c9faf63f52af86de945ed8a5595c937cdad081f94f890a1dd
and Ubuntu 2470-byte report
e5520a249e60730dadca3614d2677174367946c85a1cee89d9cc83700adcf982.
No additional regression fix needed. CI #319 is the verified reference
for quality evaluator v2; earlier frozen #303/#308/#316 preserved.

Owner direction: prevent over-development. The canonical
[locked final product scope](FINAL_SCOPE.md) supersedes prior remaining
work sequencing; only R01-R06 allowed. Existing foundation maintenance
only; no extra goals, repeated experiments or generic diagnostics.
AGENTS.md instructs contributors; a minimal exact-path fence runs in
existing PR #31 public-source-audit using the immutable scope policy
commit. No semantic automation or branch protection is claimed.
This record is not permission for actual download/model/AGY/ACP
connections, private runtime or ledger change, release or main merge.
Product exit BLOCKED, RELEASE HOLD. Further progress must append facts,
specific R-ID, remaining criterion and evidence without changing scope.


## R01 initial native region recognition and CI #320 verification (2026-12-03)

Primary work ID R01 only. Unmet criterion: actual local recognition
and native evidence for visible formula and table regions, not
generic diagnostic work. Exact FINAL_SCOPE.md and AGENTS.md read;
only av_specialist.py, av_extract.py, test_av_specialist.py and
append-only DEVELOPMENT.md changed. No policy or workflow change.

CI #320 exact head bfa2a7e16ea078ba6c94d02d01dd80e703ae6c2f,
run 47039486323, attempt 1, checkout
59e7d29e15117a2cfe3f6a6e6dc6442113fbda93: all jobs SUCCESS.
Windows 860/860 (851.577s), Ubuntu 850 PASS + 10 expected platform
skips (183.962s), 46 AV and 12 quality tests pass on both, no logged
warning, native evidence and five preflights pass. Public audit 197
files, 0 violations; FINAL_SCOPE_PASS changed=1, pin
ccb2c2b5871706d53470b8998d077bc4bbe75ac5. Report hashes as logged:
Windows f98915137a72989f3b836e82a47f13b41123bb2379b61e45c68215a88a1e9b8f
Ubuntu e4776688b5daa2fe70116d7044a843736cb63939fa0fd62b2272fc97f5e29b9e

Bounded actual local Tesseract baseline: disposable development
container Python 3.13.5, Pillow 12.3.0, Tesseract 5.5.0, eng and kor
data already installed; no package or weights downloaded. Recreated
the exact eight existing av_fixture.draw_case visual compositions as
individual native 640x360 PNGs (not MP4 decoded frames; no PyAV
installed). Same default PSM TSV engine invocation and geometric
reading-order grouping as av_extract; compare separately authored
fixture text with whitespace normalization. No new corpus.
Per-screen normalized edits/reference chars: slide 1/32, reveal 1/43,
code 1/19, linear formula 4/5, fraction 3/3, table 0/25,
chart 17/22, diagram 0/13; aggregate 27/162 = 16.67% CER.
This is an eight-screen English synthetic baseline, not actual video
or Korean performance. Tesseract executable SHA256
74b76a5b994adcc18be362bf64ed5118082b2401d5d9a35242e92fc4c62e2b4b
eng.traineddata SHA256
7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2
kor.traineddata SHA256
6b85e11d9bbf07863b97b3523b1b112844c43e713df8b66418a081fd1060b3b2
PaddleOCR and Paddle absent; no local weight assets verified.
Do not claim comparative selection or final pinned engine stack.
One candidate benchmark still BLOCKED on a separately approved
environment with installed pinned layout weights. No alternative
engine search or automatic installation.

Implement engine-independent native pixel line detection for a simple
complete ruled table and an isolated horizontal fraction bar. Use
explicit existing local Tesseract single-line PSM 7 for region crops
via inspect_frame; no change to default PSM behavior or historical
job/bundle schemas. Preserve row/column position, missing-cell text,
native crop coordinates/RGB hash, raw TSV and its hash; record OCR-only
12px padding for source transform. All outputs review-required, no
inferred merged spans, arbitrary LaTeX or unsupported geometry. The
local geometry implementation was tested on all eight reproduced
screens; only fraction and table yielded region candidates. With
actual installed Tesseract and the same crop/padding/PSM 7 invocation,
fraction returned 1 and 2 (candidate LaTeX fraction 1 over 2), and
six ruled-table cells returned Name, Count, Alpha, 2, Beta, 3 exactly.
The code-level local test used analyze with a real TSV reader, not
a complete product job or installed-repo adapter test. The final
stroke-limit guard fails closed. Five standard CI tests use actual
rendered fixture geometry and mocked OCR for deterministic adapter
and evidence assertions. New full CI pending. No product CLI or
old immutable bundle changes; R03 integration remains required.

R01 remains OPEN with engine comparison BLOCKED. Remaining within
R01 only: approved pinned PaddleOCR PP-StructureV3 comparison, actual
Korean/English OCR/layout, code/terminal reconstruction, complex
formula/script/matrix, merged cells, chart calibration/labels,
diagram links and source-bound product integration under R03.
These are existing FINAL_SCOPE criteria, not new goals. Do not repeat
the eight-screen baseline or add unrelated diagnostics. No real video
download, user PC modification, AGY/ACP connection, provider request,
production approval or ledger action. RELEASE HOLD.


## R01 bounded CPU engine comparison installation contract (2026-12-03)

Primary ID R01; unmet criterion is the one required Tesseract versus
PP-StructureV3 comparison. This is a planning decision only, not package,
weight, user-PC or network authorization. FINAL_SCOPE.md, AGENTS.md,
scope checker, CI wiring and production code/dependencies unchanged.

CI #321 exact head fabf8e3fd1465881c10b6541771a26648aed3eac,
run 47045894665 attempt 1, checkout a762148dabe86f4cdb738a640c6cf69f48e0fd7e:
all jobs SUCCESS, Windows 865/865 (835.358s), Ubuntu 855 PASS plus
10 expected platform skips (145.136s), 51 AV and 12 quality tests,
all five new specialist tests PASS both OSes; public audit 199 files,
zero violations; FINAL_SCOPE_PASS changed=5, policy pin
ccb2c2b5871706d53470b8998d077bc4bbe75ac5. Existing preflights and
required native evidence complete. No logged warning. CI logged hashes
Windows 313fa72118e2348f7483a8e9c542449f1fb025b51062e3b61fb62c8423062de0
Ubuntu 7ba99956d1ac0e700ddeac6e10dbb9f858aebdac0c8feeab636742090ba021e7
(not independently recomputed in this review).

Candidate environment lock for the single comparison:
Windows x86-64, existing CPython 3.12.10 x64 if available, CPU only,
separate disposable venv and local asset/output root outside checkout
and production runtime. No global PATH, system package, production
venv, AGY, ACP, CUDA, GPU runtime, server, cloud OCR, OCR-VL,
training, HPI, translation or all-extras install. Planning resource
headroom: 4 CPU threads, 16 GiB available RAM recommended, 10 GiB free
disk recommended, not vendor minimums or measured resource guarantees.
Run serially, record actual peak resources when available; if insufficient,
stop and report, not install another backend.

Direct dependency pins for this comparison only (not latest-version
claims): paddlepaddle==3.2.0 (CPU), paddleocr[doc-parser]==3.3.2,
paddlex==3.3.12. Use official PyPI wheels, CPython 3.12 Windows AMD64;
official Paddle CPU index only if an exact required CPU wheel is absent
from PyPI, separately recorded. Official 3.3.x compatibility range
PaddleX >=3.3.0,<3.4.0 and PaddlePaddle >=3.0.0. Validate exact wheel
metadata/dependency resolution and pip check before acceptance; pins
are a documented candidate, not an installed or tested environment.
Only after explicit install/download approval, resolve wheels once
(no source builds, no upgrades in existing environment), preserve
filenames, origin, SHA-256 and full transitive versions, then install
from private wheelhouse with --no-index --find-links and hash-locked
requirements. Never use an unpinned package in subsequent runs.
A failed resolution is BLOCKED; no silent version substitution.

Model preparation: derive PP-StructureV3 required model inventory
from the exact installed PaddleX 3.3.12 pipeline configuration and
version-matched PP-StructureV3 documentation before initialization.
Use its default layout, text detection, table and formula models,
explicitly set general text recognition to korean_PP-OCRv5_mobile_rec
(Korean/English/digits), including shared OCR subpipeline bindings;
verify actual configuration uses that model, not default Chinese
recognizer. Keep region detection enabled as default, table/formula
enabled, doc orientation/unwarping/textline orientation/seal disabled,
chart parsing disabled for the minimum comparison (chart text/labels
and missing numeric series scored; do not download PP-Chart2Table
unless selected-stack evidence shows the required chart feature cannot
be met by local geometry, and separately authorize its assets).
CPU, FP32 standard mode, cpu_threads=4, enable_hpi=False,
enable_mkldnn=False; no threshold tuning per frame. Validate exact
constructor/config fields for installed version. No arbitrary model
sweep. Table auxiliary models and every enabled nested model must be
included, not just top-level OCR. Obtain only explicit vendor inference
archives in separate approved asset preparation, not training weights;
record source/revision, archive and extracted-file hashes/sizes,
model names, licenses and local directories. Verify safe extraction,
actual model files and all enabled model_dir paths before inference;
missing/unverified directories fail closed, never default to download.
No remote model identifiers/URL inputs in offline inference. Config and
weights are pinned by actual file manifest only after acquisition;
no fabricated digest or exact total download size. Tesseract engine
and eng/kor data also hash/version pinned in same environment; use
eng+kor for both-language samples and the existing explicit region
PSM7 helper where applicable. Preserve old 16.67% English synthetic
result as historical, not a paired benchmark score.

Offline run gate: disconnect/deny outbound network at environment
level, not merely a cache or a disable-source-check flag. Local
weights, local PNGs and output only. One pipeline instance per
candidate, serial 4 threads, one recorded warmup outside scoring,
identical fixed input order. No background downloads, no API keys,
no provider model calls. Observe exit and actual output; if network
cannot be excluded, model load fails or weights missing, stop
without substitute. User-PC setup not performed in this turn.

Compare Tesseract plus current deterministic geometry vs PP-StructureV3
on the same bounded held-out subset of the three existing planned R02
fixture groups; at most 12 frames (up to 4 per group), chosen/frozen
before either output, covering Korean/English slide, code/terminal,
fraction/script/matrix, merged table, linear/log chart and diagram.
Reuse the already approved R02 corpus work, no new corpus project.
Existing 8-screen results are regression/reference only, not held-out.
Gold never supplied to either engine. Use matching native PNG hashes
and same declared readable regions, separate raw engine JSON/TSV,
source coordinates, precision/recall, normalized CER/WER, exact code,
formula and table-cell/spans, chart labels and numeric abstentions,
diagram link abstentions, wall time/memory/disk. Use current evaluator
v2 plus only R02-required metric gaps; no fake score for unsupported
output and no empty denominator pass. Existing thresholds unchanged.
Select the one candidate with fewer material required-type failures
on held-out inputs, no critical invented content; prefer simpler stack
if both meet applicable targets, or if tied on material quality.
If neither meets applicable targets, select only a defensible base
for remaining required fixes or report BLOCKED; no claim of R01 exit.
Record why, then stop engine search. A selected base is not full
specialist acceptance; R02 representative evidence and R03 integration
still required. No further candidate, repeat benchmark or new target
without concrete criterion failure and scope approval where needed.

Sources consulted: PaddleOCR official v3.3.0 installation and PaddleX
compatibility pages, v3.3.2 PP-StructureV3 usage tutorial, v3.3.0 OCR
model table, official PyPI pages for paddlepaddle 3.2.0, paddleocr 3.3.2
and paddlex 3.3.12. No actual package/weight/media acquisition,
inference, AGY/ACP connection or production-runtime mutation. R01
comparison BLOCKED_PENDING_APPROVED_ENVIRONMENT, RELEASE HOLD.


## R01 one-invocation operator comparison handoff (2026-12-03)

Primary ID R01 only; exact previously locked CPU installation contract
unchanged. CI #322 (run 47049505000, head
5a0c353b1e0d26e6ebebdd0aecf3261f1ebbddc4) workflow SUCCESS verified;
no additional repeated job-log review for this documentation-only point.

Prepared a private user-downloadable single PowerShell operator artifact
r01-install-compare.ps1 (not a new tracked repo file; scope fence does
not permit a new script path). Artifact SHA256:
f683a4bb9f0d880c986fc43402e9dde16539b2d3a83343a16b913d4200bd35a5
embedded Python SHA256:
fec2a5fc8b4fb9f1ac40b931ef7aaa89a598d60fa00d41fd783cf3abaf45c843
No actual user-PC execution, package or model asset acquisition.
Operator runs once, explicitly types INSTALL R01, then disconnects
all network adapters after asset preparation and types OFFLINE; no
administrator rights, automatic adapter setting changes or global
package changes. Existing Python 3.12.10 x64, Git and installed
Tesseract eng+kor are prerequisites; missing prerequisite blocks
before model/wheel downloads, not silent global installation.
One new private run directory. Resolve exact CPU pins from PyPI,
lock wheel metadata and SHA256; install from local wheelhouse.
Fetch exact product source commit into independent directory, not
existing checkout. Read exact installed PP-StructureV3 config and
assert enabled model inventory (11, including table orientation and
both table auxiliary paths); explicit official BOS inference archive
downloads only, safe file extraction, local file manifest and paths,
no chart model. Model-specific licensing not independently verified;
no redistribution. Vendor origin is not a signed immutable release
attestation; record actual acquired hashes. No model initialization
during online stage. Offline operator isolation plus sampled adapter/IP
status checks (not a continuous OS security guarantee); terminate
owned process tree on observed reconnect. No automatic reconnection.
Existing production guard and ledger never entered.

Bounded comparison: 12 new native stills (4 lecture Korean/English,
4 code/terminal, 4 math/data including fraction/script/matrix, merged
table, linear/log charts and diagram), independent generated reference,
same input hashes, separate candidate processes and warmup, reuse
existing av_extract/av_structure/av_specialist/av_quality metrics.
Actual Tesseract and PPStructureV3 raw outputs, per-group CER/WER,
primary and all-frame typed candidate metrics, formula tokens, merged
cell coordinates/spans, unsupported chart series/diagram links counted
as missing, timing and sampled working set. Preliminary deterministic
candidate ordering; final selection requires raw-output review including
critical fabricated content, not an automatic PASS. Static Python
syntax, twelve-frame generation/hash binding, HTML colspan parsing
and formula tokenizer smoke tests passed on Linux with substitute
installed local fonts. Windows launcher and actual pinned PaddleOCR
installation/inference not tested here; may block on compatibility,
resources, archive availability, network isolation or missing Tesseract.
Only return R01-return.zip (status, evidence, bounded logs, manifests,
gold and synthetic images/outputs); no model files or wheelhouse.
If preflight/installation fails, report blocker, no fallback/retry.
One operator invocation and one evidence upload if prerequisites present,
not unattended execution across physical disconnect. This is R01
selection evidence only, not R02 actual representative-video acceptance.
Scope pin, existing source, production runtime, AGY/ACP/provider budget,
Gate 0 and release unchanged. R01 OPEN, RELEASE HOLD.


### R01 operator launcher preflight correction (2026-12-03)

Operator console reported PREFLIGHT SyntaxError in the native py.exe
-c argument: embedded Python double quotes were stripped under Windows
PowerShell, followed by the misleading PYTHON_3_12_10_X64_REQUIRED
failure. The supplied console log indicates failure before VENV/SETUP;
no actual package/model acquisition or inference observed. Original
return ZIP not inspected. Preserve the failed run; no deletion or reuse.
Provide replacement private artifact r01-install-compare-v2.ps1,
SHA256 737c08eeb43468fb007a6ee050c27880b10429d58413a8da7639e207250b4137
(43554 bytes). Replace inline -c with a local UTF-8 python-preflight.py
file, separate execution/output errors from version failure, check
pointer width and print detected Python version/architecture. Preserve
the exact existing 3.12.10 x64 requirement and all original install,
isolation, comparison and result contracts. Embedded worker bytes
unchanged, SHA256 fec2a5fc8b4fb9f1ac40b931ef7aaa89a598d60fa00d41fd783cf3abaf45c843.
Local actual file-based probe execution (Linux Python 3.13.5 x86_64
64-bit), five positive/negative version string cases, embedded Python
syntax and byte identity verified. Windows PowerShell execution and
actual PaddleOCR install/inference still unverified. One corrected
operator invocation may start a fresh isolated run with existing
explicit consent prompts; this is not a repeat of completed inference.
No new tracked script, no policy/CI/product code changes, no live
provider requests, AGY/ACP, production runtime or ledger activity.
R01 OPEN; RELEASE HOLD.


### R01 Wheel metadata preflight correction and exact asset reuse (2026-12-03)

Primary R01, only reproduced installation blocker. Operator return ZIP
SHA256 c0b7282f51452d552e5ab71d0c4ed9e3d2de68f46ba521e2f89b041b977e67a3
(5432 bytes). V2 script digest matched. Python 3.12.10 AMD64 64 and
installed Tesseract 5.5.3.20260724 eng/kor passed per operator console.
SETUP failed in wheels() at WHEEL_METADATA after pip successfully
downloaded 92 distinct Wheel filenames. No lock manifest, installation,
source fetch, model downloads, offline inference or evaluation reached.
Original predicate counted any nested .dist-info/METADATA; vendored
metadata could cause false rejection. Actual offending wheel and its
metadata are not in the report; do not identify it without evidence.

Private replacement r01-install-compare-v3.ps1, SHA256
0e13019918b6cb36721025f0ccabe9cabf7f9d012043829b0a3a71faf7fced3f
(51698 bytes), embedded worker SHA256
b6342b92f5ec5b134366e9a6607f2ace45b8a748196373d799c592397787436d.
Only correct the reproduced wheel validation and preserve downloaded
assets: require prior blocked status, exact 92 wheel filenames from
returned log, no reparse points, one root metadata record, matching
filename, root dist-info and metadata name/version. Nested metadata
does not identify outer distribution. Record offending filename on
failure. Hash current files, copy into new isolated run, verify source
and copy equality, generate lock and offline install with no-index
and require-hashes. No new wheel downloads or version resolution;
missing/changed set blocks. Previous download manifest was never
written, so current hashes establish reuse integrity, not independent
historical or vendor digest attestation. All original source commit,
11 model assets, fixtures, inference and evaluator code unchanged.
Seven synthetic archive acceptance/rejection cases and one synthetic
three-wheel reuse/copy/hash-lock test passed (pip invocation mocked);
embedded Python compiled. Actual Windows execution and original
92 archives not independently inspected; actual PaddleOCR still
unverified. Preserve prior failed run, no deletion. One fresh operator
invocation with existing explicit install and physical offline prompts.
No new goals, no production source/dependency or scope changes, no
AGY/ACP, provider requests, or video downloads. R01 OPEN, RELEASE HOLD.


### R01 prepared environment and first offline comparison continuation (2026-12-03)

Primary ID R01 only. Returned V3 report SHA256
07087982d13136ba940e0402708b0271677e6d0fa83c1aa779b4658fcca2fa84
(131958 bytes), script digest matched, status BLOCKED/OFFLINE_GATE/
NETWORK_NOT_ISOLATED, no stage_stats or inference output. Setup log
records reuse of 92 wheels (275794723 bytes), exact pinned packages
installed, pip check no broken requirements, exact source fetch and
11 inference archives (1741209600 bytes). Asset manifest recorded,
pipeline hash and all 12 PNG hashes independently matched returned
bytes, gold/input binding matched. Actual archives and installed
files not returned; no inference or quality/selection claim.
No specific connected adapter identity recorded; virtual/VPN
interface possible but not proven.

Private continuation artifact r01-resume-offline.ps1 SHA256
ef5b88a9d302bfc8cd5520027e5a528a2350fd7cfc3c57033f805fc1211e5671
(16654 bytes), embedded verification/report helper SHA256
ce038021ceb890a4bc7a631a3bd17e631abbe0f6b15990f3b24b0644de1d5e9b.
Use only the exact prepared run; original worker byte hash unchanged.
No setup, pip installation, source fetch, package/model downloads,
AGY/ACP or provider activity. Reuse local venv, model directories,
fixed inputs, original worker and comparison contract. Pin old report,
manifest, pipeline, gold, input and worker hashes; check wheel hashes,
installed versions and pip check, extracted model file hashes, input
hashes and exact clean source checkout before inference. No claim of
independent installed binary/weight vendor attestation. Display
connected adapter/interface names locally; operator manually isolates,
types OFFLINE; original zero-connected gate and sampled monitoring
unchanged. No automatic network setting changes or bypass. A
pre-dispatch gate rejection can be checked again before any inference.
Exclusive continuation marker prevents repeat after start; preserve
original report and status. Return R01-resume-return.zip with prior
status and new evidence. Embedded Python compiled, report/hash binding
and worker identity statically verified; Windows launcher and actual
Paddle inference still untested. No new tracked code or dependencies,
Scope Lock unchanged, R01 OPEN, RELEASE HOLD.


### R01 offline launcher: idle WAN Miniport false-positive correction (2026-12-03)

Primary R01 only. Operator console shows physical Wi-Fi/Ethernet and
Tailscale links disconnected, no connected non-loopback IP interface
in the final displayed snapshot, but three hidden UP adapters remain.
Read-only Get-NetAdapter description identified WAN Miniport (Network
Monitor), WAN Miniport (IP), WAN Miniport (IPv6), not Wi-Fi Direct.
Original gate checks all UP adapters regardless of active IP/route;
operator remains at pre-dispatch prompt. Do not disable/uninstall
these Windows built-in drivers or alter the network stack.

Private r01-resume-offline-v2.ps1 SHA256
b40de58fe47c5d7e6eac9a8c1da6ea8cf022a8da7827cb88c14cf8a3bc8f0505
(18274 bytes). Correct only the sampled local network predicate:
exact case-sensitive three descriptions, non-hardware property,
no connected IP interface and no active route on that index; otherwise
block. All other non-loopback UP adapters and connected IP interfaces
remain blockers. Also block active IPv4/IPv6 default routes; IP/route
queries cover all compartments. Query failure remains fail-closed.
Physical isolation, operator prompt, two-second monitoring and
process-tree termination on observed reconnect remain. Same predicate
in display, before dispatch, monitoring and exit. Not a continuous
OS-level network guarantee. No automatic adapter changes. Cancel
original pre-dispatch prompt before starting correction, no inference
replay; original exclusive marker/outputs must be absent. Exact prepared
assets, worker and embedded helper unchanged (helper SHA256
ce038021ceb890a4bc7a631a3bd17e631abbe0f6b15990f3b24b0644de1d5e9b).
Static replacement and embedded helper identity verified; Windows
PowerShell execution and route predicate on actual PC not tested.
May still block if miniport has active route, connected IP or missing
non-hardware classification. No new downloads/install, provider
requests, AGY/ACP, product changes or scope expansion. R01 OPEN,
RELEASE HOLD.


### R01 verification-only stop: process exit-code capture correction (2026-12-03)

Primary R01 only. Returned offline V2 ZIP SHA256
369bf50e89cdf95c6835196cd4603c79ee7d29255a176a0a30325bf17b333c6a
(133388 bytes). Script digest matches. OFFLINE_GATE passed, verify
stdout contains pip check success and final VERIFIED message for
92 wheels, installed versions, 11 extracted models, 12 frames,
exact source and prior report. Verify stderr empty. Stage stats
verify only, 11.5354949 seconds, 5 polls, exit_code null;
STAGE_FAILED_verify. No inference directories or comparison evidence
in returned ZIP. The launcher failed to obtain a numeric exit code;
do not infer zero from printed text. Exact internal cause of null
not independently reproduced on Windows.

Private r01-resume-offline-v3.ps1 SHA256
a58ba1d5416601a3a65d3a314ae54a4171c1205ecad203861cc686ef1576d056
(23305 bytes); embedded helper SHA256
d819535c8e7ca4132053da08307030096b4df5f87a8e4945ca023db8390f1db7.
Correct only observed launcher defect: directly own .NET Process
and handle, use asynchronous stdout/stderr streams and signaled
WaitForExit, require integer exit code zero, fail closed on missing
code/output drain failure. Same isolation predicate and monitoring.
Bind exact failed verification-only report, status, network evidence,
logs and previous helper hashes; require previous marker and absence
of all inference outputs. New exclusive marker and distinct report/
logs, preserve old evidence. Rerun exact asset verification before
first inference; no inference replay or setup/download. Original
inference worker unchanged. Embedded helper compiled; local package
test verified both old/new status, logs, retained previous ZIP and
no-clobber output. Static process contract and unchanged isolation
predicate checked; actual Windows process exit capture and Paddle
inference remain unverified. No new tracked scripts, code changes,
dependency changes or Scope Lock changes. No AGY/ACP/provider
requests, private production changes or new model downloads.
R01 OPEN, RELEASE HOLD.


### R01 local PaddleX initialization correction; reuse completed Tesseract (2026-12-03)

Primary R01 only. Returned V3 ZIP SHA256
a067273e88d9c6917bcfed959acecf94754bfff8f244a2b38b651046a5f4bad3
(161773 bytes). Exact prior launcher digest; verify exit 0 (5.129s),
Tesseract exit 0 (5.856s), Paddle exit 1 (52.584s). Tesseract 25
returned files (engine identity, 12 TSV and 12 JSON); all 12 original
input PNG hashes and frame/source bindings independently matched.
Normalized screen CER independently computed from returned SCREEN_TEXT
and independent synthetic gold: 135/430 = 31.3953%, lecture 51/137,
coding 1/170, math/data 83/123. Not comparable as same corpus with
historical 8-screen 16.67%; not actual representative video accuracy.
Preserve Tesseract result, no repeat. No Paddle frame or warmup output,
no comparison result. Sampled physical isolation checks passed, not
continuous OS enforcement. Paddle log records attempted external
model-host lookups/downloads (DNS resolution failed; no successful
download observed), not successful provider inference requests.

Exact vendor source PaddleX tag v3.3.12, layout_parsing/pipeline_v2.py:
inintial_predictor ORs use_doc_preprocessor, use_doc_orientation_classify,
use_doc_unwarping, all default True if absent. Existing pinned YAML
sets use_doc_preprocessor=False but omits latter two root keys; caused
PP-LCNet_x1_0_doc_ori with null model_dir in inactive DocPreprocessor
despite separately pinned table orientation model. No missing asset
in the eleven-model manifest established. Same source unconditionally
creates ChartRecognition even with use_chart_recognition=False;
predict calls it only under true chart setting, close checks truthiness.
This is an additional directly relevant initialization defect, not a new
model or task. Sources: vendor exact tag layout_parsing/pipeline_v2.py,
pipelines/base.py, models/__init__.py and official_models.py.

Private r01-resume-offline-v4.ps1 SHA256
b551038449cd9db02043c60f033a99e2bde171793a345c3f3e63449fa51f2df6
(36299 bytes), helper SHA256
17eac8c1454c71e990f98da8a0a02cf32ad32daf00b58cc7a1e297bd39616d14.
Bind previous V3 report, status, network evidence, helper, all 25
Tesseract files. Preserve original worker/YAML/manifest/weights and
previous locks/reports; new exclusive V4 lock, distinct report. Reverify
existing assets and reuse Tesseract; no install or new downloads.
One corrected local Paddle initialization: explicit two root false
flags and explicit disabled predict flags; process-local guarded
BasePipeline.create_model skips only exact disabled PP-Chart2Table
constructor on _LayoutParsingPipelineV2 (returns None, not synthetic
prediction); all enabled constructors require exact manifest model name
and local directory, remote genai config forbidden, official-model
fallback lookup raises immediately. Restore guards at process end.
No modifications to installed vendor files or repo. Effective config
and actual loaded/skipped model record returned. Existing evaluation
unchanged; chart series unsupported/missing as before. Same physical
isolation gate and monitor. No remote provider call approval.

Embedded helper compiled. Exact two-flag diff, old/new helper hashes,
unchanged isolation predicate, absence of Tesseract rerun, and 25-file
reuse/tamper rejection tested. Mock pipeline with all eleven approved
paths, disabled chart constructor, unbound and fallback rejection,
12 result pairs and guard restoration passed. No actual Windows or
Paddle initialization after correction tested in this environment.
If actual new failure, preserve evidence; no automatic retry or model
download, no added diagnostic scope. R01 remains OPEN and engine
selection pending both results/review. RELEASE HOLD.


### R01 actual bounded comparison closed; selected single local base (2026-12-04 KST)

Primary ID R01, only unmet engine selection criterion; append factual
evidence and decision to DEVELOPMENT.md only. Exact FINAL_SCOPE.md
and AGENTS.md read. No new code, dependencies, scope or goals.

Returned V4 ZIP 194097 bytes, SHA256
43bd9c27bb4f15ec9570587d4e2009f55dca1fee6e8aeda5fa5f9670476543d5.
Archive CRC valid; status COMPARISON_READY_FOR_REVIEW / COMPLETE;
script digest matches documented V4. Verify/Paddle/evaluate exit 0,
respectively 5.3444838/586.9207301/1.3998199 seconds. Prior completed
Tesseract 5.8561997 seconds reused, no repeat. All 12 PNG hashes and
gold/input/Tesseract/Paddle frame bindings verified; all 49 raw
result files (25 Tesseract, 24 Paddle) sizes and SHA256 match their
comparison manifests, 12 Paddle raw JSONs independently bound to
their meta hashes. Comparison SHA256
bf66618bd8d71f14356546ee2c2be5b1451c8b450d3113a1a42f8158bbbbebe9.
Effective pipeline hash
4f5c0244e20897a393488e69c4b74a43f280182fd1b26ccd5bb761c1c11c82cf
matches engine contract; diff only two explicit false root flags.
Actual local model creation log and contract show 11 distinct pinned
models (13 constructor entries including duplicated OCR subpipeline),
disabled PP-Chart2Table skipped, fallback lookup blocked. All 12
actual Paddle frame completion messages observed. No additional
downloads, provider requests, AGY/ACP or production modifications
recorded. Operator physical isolation plus sampled checks (263 Paddle
polls), not continuous OS network attestation. V4 stderr contains
ccache and OMP thread warnings; no fatal error. No action on warnings
because execution completed. Weights and installed binaries not
included in report; do not claim independent vendor attestation.

Independent recomputation from returned predictions and gold:
Tesseract raw CER 189/478=39.54%, normalized 135/430=31.40%,
WER 61/106=57.55%; Paddle raw 156/478=32.64%, normalized
89/430=20.70%, WER 14/106=13.21%. Lecture normalized errors
51/137 vs 0/137; coding 1/170 vs 2/170; math/data 83/123 vs
87/123. Formula serialization compared to visible plain text inflates
Paddle math CER (f09 86/19); keep original scores and target,
do not delete denominator or claim product pass. Raw candidate
review: f01-f04 correct Korean/English text, exact slide score
10/14 due to four trailing spaces (supplementary rstrip check
14/14; original scores unchanged). f05 value=0 misrecognized
as theta; f08 demo.py becomes demo. py for both. Code indentation
and typed classification incomplete. f09 Paddle recognizes
fraction 3/7 and x squared=9 in one region, but matrix has extra
empty column/incorrect alignment; no exact formula match,
token recall 1/41, precision 1/62. f10 table cell/span records
9/10 exact (Item -> ltem), merged header span 3 preserved.
f11 chart labels 16/16 multiset match, not spatial axis/legend
association or digitization proof. f12 Client/Server recognized;
link absent. All 12 rendered source images and both raw OCR/
structure outputs reviewed. Independent count comparison for eight
primary/all-frame typed classes matches report when chart labels
use multiset (ordered positional match only 2/16); not semantic
link recognition. Primary type correct/expected for Tesseract vs
Paddle: slide 6/14 vs 10/14, code 1/10 vs 0/10, terminal 0/3
both, formula 0/3 both, table 0/10 vs 9/10, chart labels 0/16
vs 16/16, chart series 0/6 both, diagram 0/1 both. Failed
candidate targets 10 vs 9. All-frame false positive slide candidates
remain (Tesseract 43 wrong/extra, Paddle 17); critical code/formula
errors prevent fidelity acceptance. No zero-fabrication claim.
Paddle 12 per-frame durations sum 502.748s, mean 41.896s;
stage 586.921s includes initialization/warmup. Tesseract stage
5.856s, not a matched per-frame throughput metric. Sampled reported
process working set ~4 MB is not a trustworthy inference tree
peak; memory acceptance not established.

Decision: select PP-StructureV3 (PaddlePaddle 3.2.0 CPU,
PaddleOCR 3.3.2, PaddleX 3.3.12, Korean PP-OCRv5, same eleven
local model inventory and V4 explicit-local initialization contract)
as the single R01 DEVELOPMENT BASE, not production default or
accepted specialist stack. Stronger actual bilingual text, table
structure and chart label evidence; fewer failed target classes
and lower total CER/WER outweigh the much slower observed CPU
stage for source fidelity. Neither candidate meets all targets.
Do not deploy dual engines or automatically fall back; Tesseract
remains historical benchmark and existing code unchanged.
Model/engine exploration CLOSED; do not rerun these completed
12-frame inferences for selection. The selected base can use
deterministic source geometry under existing R01 as needed.

Only remaining R01 gaps from FINAL_SCOPE: typed slide classification/
reading order and revision; exact code/terminal text/indentation
and command-output separation; fraction/script region separation
and matrix structure without invention; table cell text, header/
units/spans and evidence; spatial chart axis/scale association
and calibrated visible series; diagram links/UI changes; source
crop/uncertainty links. R02 required scoring gaps include formula
representation-aware evaluation without lowering thresholds and
actual representative/human-gold and long-video checks. Use sealed
returned raw output for offline integration/tests where possible,
then test only affected criteria as necessary, not a new engine sweep.
R03 existing integration remains open. Current user installation/
comparison operator work complete; no new PC command requested.
R01 OPEN, comparison COMPLETE, BASE_SELECTED_NOT_ACCEPTED.
R02/R03 OPEN; R04 live route remains BLOCKED; offline exit BLOCKED.
No change to prior frozen baselines or production permissions.
RELEASE HOLD.


### R01 specialist projection using the returned actual engine output (2026-12-04)

Primary R01; exact scope and AGENTS read. Unmet required types after
completed engine selection. Change only av_specialist.py and its tests
plus append-only log. No new engine search, inference, installation,
downloads, or changes to frozen foundations. Add PP-StructureV3 raw
projection retaining actual OCR words/boxes/confidence and raw block
text, region/cell RGB crop hashes, candidate-only typing, trailing
space normalization and same-title revision observation; code geometry
four-space candidate indentation with two unique matching lines for
scroll-origin transfer, no guessed absolute indentation when unanchored;
terminal prompt/output roles, explicit formula separation (matrix
unchanged), inert HTML cell coordinates/spans/boxes, visible pixel
geometry for simple linear/log charts with numeric estimates/uncertainty
and single blue series, and simple two-rectangle visible shaft/arrowhead
candidate. No arbitrary OCR correction, execution, hidden content,
invented cell or semantic action. Missing/unsupported remains review.
Chart estimate tolerance based on label position/line pixels, not
certification against the stricter gold pixel tolerance. Multiple plots
or complex shapes may abstain; no general chart/diagram claim.

Local replay using original V4 ZIP (43bd9c27...6543d5) and its 12 raw
Paddle JSON/PNG pairs: prototype output 14 slide text lines, revision
f02/f04, 9/10 exact visible code lines (theta error retained), 3
terminal roles (2/3 exact text; demo. py retained), 3 separate formula
candidates (2/3 exact, incorrect matrix retained), table 9/10 exact
with merged header, two visible chart plots (linear/log, 6 approximate
points), one observed Client-to-Server arrow candidate. These are
development-set replay results, not held-out generalization or fresh
inference. Exact gold targets remain unmet; chart uncertainty is not
a substitute for strict tolerance. Final code includes extra finite/
bounds guards; seven targeted regressions based on sanitized actual
geometry and generated pixels; no private archive or machine paths
tracked. CI pending; no R01 exit acceptance. R02 representative
evidence and R03 actual product run still required. Release HOLD.


### R03 selected local engine connection to the existing product CLI (2026-12-04)

Primary R03; required integration of the single selected R01 engine.
Only existing specialist/checkpoint/CLI/bundle modules, allowed
test_av_acceptance.py and append-only log. New selected job schema
av_job_v5/visual v2/structure paddle v1 binds exact reviewed four
asset hashes, eleven model names, package/Python versions and
projection version. Old v4/legacy Tesseract behavior and sealed bundle
construction unchanged; explicit --paddle-root selects Paddle, no
fallback to legacy and no simultaneous --ocr. Separate acquisition
and offline execution. Existing five commands, no new public CLI.

Reuse exact R01 Windows CPU venv via one owned persistent Python
worker, no install or new weights. Validate immutable local manifest,
pipeline and full dependency versions, actual eleven extracted model
files before/after worker; exact disabled-model constructor guard and
no official model fallback. Preserve original V4 physical isolation
predicate before/during/after local work; sampled Windows queries not
continuous OS network attestation. No inference on non-Windows
environment or missing prepared assets. Parent bounds waits, raw
output and log; worker errors block; no automatic substitution.
Frame raw JSON sealed with source SHA, projection and job checkpoint;
same PNG hash reuse, chronological projection with prior context,
explicit resume; unsealed output fails closed. Verify rederives
projection from raw and PNG without model/environment, binds selected
engine to job and bundle. Existing exports and time axis, merged
cells preserved in typed JSON and CSV anchor cell positions; chart
CSV contains only approximate observed values, intervals, pixel
tolerance and review flag. No actual source download or provider
calls; missing speech remains explicit. Model/binary origin and
continuous network isolation not attested. Worker uses fixed exact
previously acquired manifest, not a generic install framework.

Standard CI tests: real module-entry help, real local synthetic MP4
with mock selected worker, duplicate inference avoided, export and
tamper rejection, mutual exclusion. Actual Windows product worker,
pause/resume with selected engine, representative evidence and
quality acceptance not yet verified. No new PC operation requested.
CI pending. R01-R03 OPEN, RELEASE HOLD.


### R02 minimum reuse corpus and selected-output quality metrics (2026-12-04)

Primary R02; existing evaluator and fixture modules only, plus directly
required selected chart calibration fields and atomic worker marker
correction. Preserve v2 report for old jobs. Read selected structure
sidecar; score terminal text, formula tokens with structural controls
and braces retained, explicit cell coordinates/spans, chart axis label
association, calibrated pixel residual against independent gold
tolerance (not broad uncertainty interval), observed diagram links,
text-state proxy including short states. No empty applicable denominator
passes, no semantic/human attestation or threshold relaxation. V3
selected report preserves existing CER/WER and exact candidate scores;
type-inapplicable classes are still conservatively not accepted in
current per-fixture pass gate. Formula lexical metric is not mathematical
equivalence. Critical source fidelity review still required.

Reuse exact returned V4 ZIP and independently authored twelve stills
for the three already required synthetic groups; generate silent 1280x720
MP4s with alternating 400/600ms frame intervals, one explicit 400ms
Note overlay in lecture group; source-hash-bound gold and original still
hashes. No new representative corpus or speech recording. Local FFmpeg
prototype on the exact returned inputs produced 8.440s lecture, 8.040s
coding, 8.040s math/data; ffprobe confirmed variable PTS and 400ms
overlay. The production fixture helper additionally checks source via
PyAV (not installed in this development container); actual helper and
full video product execution await CI/operator verification. No
operator setup or rerun requested; no new downloads/model calls.
Three targeted evaluation regressions plus existing full CI. Returned
still results are now development regression inputs, not held-out
representative videos. R02 not closed: actual selected-engine video
evaluation, independent representative human gold, >=600s run and
speech reference remain open. R01/R03 acceptance still incomplete.
Scope unchanged; RELEASE HOLD.


### R01-R03 targeted acceptance-path corrections (2026-12-04)

Primary R03, with R01/R02 directly affected projection and scoring.
Retain the actual V4 worker offline/cache/device/thread flags inside
the owned child only. Correct formula separator handling inside braces,
require unique scroll overlap in current as well as prior text, retain
visible unit-header candidates and frame-to-frame source-linked observed
change candidates without inferred actions. Selected per-fixture scoring
now distinguishes genuinely inapplicable types from missing expected
types and false positives, and uses explicit cell-span or calibrated
pixel error as authoritative when those independent references exist.
Prior exact metrics retained; no threshold reduction and no corpus or
product acceptance from per-fixture N/A. Added targeted applicability
and nested-expression regression. No new goals or user operations.
Current changes remain unaccepted until exact CI and actual selected
product run. RELEASE HOLD.


### CI #333 verification and bounded R02/R03 offline corrections (2026-12-04)

CI #333 (run 47239060664, attempt 1, head
640c6c475ffd62269b3455afb9f0733439d12d08, checkout
23523a3b6fcc386b1ec86834a0003222b1d5ab76): all three jobs SUCCESS.
Direct job logs: Windows 879/879 (622.706s), Ubuntu 869 PASS + 10
platform skips (114.607s). Each OS: 65 AV tests (product 13,
acquisition/long 8, checkpoint 13, quality 16, specialist 12,
acceptance 3). PUBLIC_SNAPSHOT_PASS files=200 violations=0;
FINAL_SCOPE_PASS changed=12 locked_policy=ccb2c2b5871706d53470b8998d077bc4bbe75ac5.
Both acceptance reports required_platform_evidence_complete=true;
Windows nine required checks true, including Native success/faults,
process ownership and journal; Ubuntu journal crash true. Logged report
SHA256 (not independently recomputed in this review): Windows
c529c8053fda53ae8a49c3bf22b7fa792f856d31d1aff04cb9aa8837f014aca8;
Ubuntu 9bc627977c768b6a0011398510e0469fa4ec6374242196ce9023d6f3175274d7.
No CI regression failure to repair. Historical baselines preserved.

Primary R02: per-window specialist reference coverage. Pooled explicit
span/point metrics could supersede exact metrics for an entire type even
when another gold window lacked some or all detailed references. Check
visible grid anchors against span anchors and series references against
calibrated point references in each window; report explicit gaps and fail
fixture coverage without changing thresholds or legacy evaluator v2.
Regression covers mixed complete/missing and partially supplied gold.
Affected: av_quality.py/test_av_quality.py only.

Primary R03: existing preview omitted the bound visual sampling/resource
policy; expose the exact immutable job policy and mark coverage planned,
not measured. Existing selected-worker integration test now runs actual
module-entry preview and exercises pause after prediction, sealed frame
reuse on resume, no fallback and tamper rejection (mock inference, real
synthetic video). Affected: av_cli.py/test_av_acceptance.py only.
No new CLI, engine, scope, dependency, production runtime or ledger change.
No new inference, downloads, AGY/ACP, user PC operation, main merge or
release. New changes await exact CI; development container could not clone
repository, so no local full test result claimed. R01 OCR errors require
actual evidence; no speculative text/matrix correction. R01-R03 actual
selected-engine video, representative human gold and >=600s evidence
remain OPEN. R04 remains BLOCKED. RELEASE HOLD.


### CI #334 final evidence and frozen R01-R03 offline code baseline (2026-12-04 KST)

Primary R03, evidence record only; includes R01/R02 regression results.
Exact FINAL_SCOPE.md and AGENTS.md preserved. The remaining unmet R03
criterion is the actual selected-engine product run, not another generic
code or test expansion. Only this append to DEVELOPMENT.md is changed.

Frozen tested code head 7a0c4a7cf468f653dc0bb55e1be8a6405446b475,
base 0b56dbec10c55c310e4e29cd357645af899c05ea, checkout
5ab00ff43080c137df3992946addf0c75efe37dd, CI #334 run 47244603594.
Final attempt 2 completed SUCCESS at 2026-12-04 11:10:50 KST;
all three effective jobs SUCCESS. Attempt 1 Windows job 144744598728
and public audit job 144744499055 retained; attempt 2 Ubuntu job
144759738839 reran only the canceled platform on the same head/checkout.
Attempt 1 Ubuntu job 144744598801 canceled after approximately 23m25s
FFmpeg setup and partial unit execution near the 25-minute job limit;
timeout is the best-supported explanation, not a proven cancellation
actor. Attempt 2 completed in 3m50s, no workflow change or further rerun.

Windows 880/880 (681.021s); Ubuntu 870 PASS + 10 platform skips
(164.683s), zero failures/errors. All 66 AV tests on each platform:
product 13, acquire/long 8, checkpoint 13, quality 17, specialist 12,
acceptance 3. Per-window specialist reference coverage, module-entry
preview, selected checkpoint pause/resume, deduplication and tamper
regression PASS. Mock inference/actual synthetic video is not actual
PaddleOCR engine acceptance. FFmpeg libx264/aac verified, all existing
WP4/WP5 and Phase 5D/5E/5F preflights PASS; no logged CI error/warning
annotations in successful jobs. PUBLIC_SNAPSHOT_PASS files=200
violations=0; FINAL_SCOPE_PASS changed=12, immutable policy
ccb2c2b5871706d53470b8998d077bc4bbe75ac5.

Both raw CI acceptance JSON SHA256 values independently recomputed
from the exact logged ASCII JSON and matched the logged digests:
Windows attempt 1 (21118 bytes)
d8ef1fc7e355d2c61146f97672122be51ff09fb38c9d0466a6280c06cf661bc0
Ubuntu attempt 2 (2470 bytes)
6345ca89a2225034e017992ad242f366491bad168e67d3d996c2043438989f3c
Both required_platform_evidence_complete=true. Windows nine required
checks true: anonymous pipe, bounded parent handles, disposable ledger,
job attribute failure, job lifecycle, journal process kill, Native
faults/journal/success. Native success: 18/18 input bytes, hash/PID/
marker/ACK observed, drained, child exit 0, zero handle close failures;
six fault scenarios verified. Synthetic journal reserved 5, settled 4,
remaining 1, STOPPED_CONSUMED_NO_REPLAY. Ubuntu journal process kill
true; Windows-only Native claims are not extended to Ubuntu.

R01-R03 CODE_BASELINE_FROZEN / OFFLINE_REGRESSION_VERIFIED for the
exact tested code above. No additional regression defect found; no
source, dependency, tests, workflow, scope or historical evidence
changes in this recording commit. Any resulting documentation-only CI
is a distinct commit/run, not the source of the #334 evidence. Earlier
frozen #303/#308/#316/#319 baselines remain intact. Freeze is maintenance
only until a specific required acceptance failure is demonstrated.
R01 OPEN: real selected-engine fixture recognition and fidelity.
R02 OPEN: actual three fixture groups, three authorized representative
videos with independent human gold, >=600s local run and speech
reference as applicable; no quality threshold deemed passed by CI.
R03 OPEN: actual prepared local Paddle worker, source-bound complete
reviewable bundle, pause/resume/export and quality evaluation.
R04 BLOCKED: single route decision and upstream boundary outstanding.
R05 offline_product_exit=BLOCKED; R06 actual acceptance not authorized.
No new model calls, AGY/ACP, downloads, private runtime or ledger changes,
owner PC operations, main merge or release. Provider usage UNKNOWN;
all prior approval/replay restrictions preserved. RELEASE HOLD.


### R04 final AGY feasibility decision and remaining scope (2026-12-04 KST)

Primary R04: unmet exclusive upstream request ceiling and independently
verified effective model/effort/native media boundary. Decision record
only, not a code or test change. Retain frozen CI #334 R01-R03 code and
all WP4/WP5 evidence, permits, historical reservations and hard fences.
AGY subscription route: NOT_FEASIBLE_UNDER_CURRENT_CONTRACT /
RESEARCH_STOPPED. This is a product acceptance decision on available
evidence, not a claim that AGY cannot transcribe media or could never
gain a suitable interface.

Existing evidence: Gate 0 local acceptance CLOSED; historical binary
identity matched, independent vendor trust UNKNOWN. Previously observed
Flash Medium unavailable and automatic Neon High substitution; Carbon
High selector readback candidate only. Actual no-prompt ACP report:
image=true, embeddedContext=true, audio=false, native MP4 UNKNOWN.
ACP ContentBlock has no standard video type; resource embedding does
not attest native provider ingress. UIA cannot verify exact editable
input; synthetic ConPTY proves local transport only. Prior stopped slot
consumed, not replayable; provider usage UNKNOWN, remaining approval 0.
Synthetic one-use permit does not prove exclusive actual upstream routing.

Public documentation reviewed 2026-12-04: Antigravity supports interactive
video attachments and model/effort selection, but changelog explicitly
describes automatic transient API retries and silent ACP retries; no
preventive one-generation limit or exclusive account-based generation
path established in reviewed CLI reference. Tool permissions, process
ownership, one prompt, quota or logs cannot prove a provider request
ceiling. Separate API-key/custom endpoint mode does not inherit the
subscription entitlement or constitute proof of exclusive routing.
Sources:
- https://antigravity.google/docs/cli/reference
- https://antigravity.google/docs/cli/prompting
- https://antigravity.google/docs/changelog
- https://agentclientprotocol.com/protocol/v1/content
- https://agentclientprotocol.com/protocol/v1/prompt-turn

Stop new UIA/ACP/ConPTY/statusline/hooks/gateway/AGY investigations,
model sweeps, retries and pilots of this route. Preserve code and reports
as historical/maintenance-only; no removal or scope-fence edits.

Alternatives, NOT selected/approved: (A) local multilingual ASR using
faster-whisper/CTranslate2, recommended single candidate large-v3
CPU int8 subject to capacity and quality validation; no provider API
charge, separate explicit package/weight acquisition, disk/RAM/CPU time
and actual Korean/English/code-term fidelity unknown. GPU is not assumed;
no alternative model sweep or automatic CPU/GPU/model fallback.
(B) direct Gemini API with explicit native audio or MP4 request, a pinned
available model and effort, separate credential/billing; no agent or
tool loops, retries, streaming reconnects or background dispatch.
A single client request is not proof of all provider-internal executions;
the owner-approved boundary and supported preventive cap must be
established before live dispatch, otherwise BLOCKED. Example pricing
only: Gemini 3.1 Flash-Lite standard paid audio input USD 0.50/1M,
text/image/video input 0.25/1M, output including thinking 1.50/1M.
No model chosen and no account availability, quality or cap verified.
Sources:
- https://github.com/SYSTRAN/faster-whisper
- https://ai.google.dev/gemini-api/docs/pricing
- https://ai.google.dev/gemini-api/docs/audio
- https://aistudio.google.com/docs/get-started

Owner must select exactly one route before implementation or installation.
Recommend A given fixed local visual stack, no remote request budget and
source fidelity goal. Minimal authorized-after-selection implementation:
av_speech.py and test_av_speech.py with only required integration deltas
in existing allowed AV paths and dependency pin file. Reuse same-source
hash/PTS and 300s default / 120s quality windows, zero overlap; preserve
original speech evidence, timestamps, explicit missing/uncertain spans,
verified archived speech compatibility and no-clobber bundle. Local route:
exact installed package/model file identities, explicit local paths,
network disabled, bounded owned worker/CPU/RAM/time, one deterministic
window attempt, checkpoint/pause/resume without duplicate completed
work; no implicit download, translation, invented timestamps or remote
fallback. Remote route only if separately approved: supported exclusive
dispatch boundary, durable one-use permit before forwarding, raw response
and request/model/effort identity, no retry/refund/replay or substitute;
two independent 300s pilots separately authorized and sequentially
reviewed, not whole-video acceptance. Do not implement both routes.

R02/R03 actual local selected visual engine and representative human gold
remain OPEN. Reuse independent speech gold for chosen route; actual
speech norm CER <=10%, exact complete windows, raw CER/WER, no unmarked
missing interval or critical fabrication, representative >=600s run
and verified export. Local route does not require provider pilots.
R04 remains BLOCKED_OWNER_ROUTE_DECISION; feasibility decision complete,
implementation/actual acceptance not started. R05 offline_product_exit
BLOCKED and R06 not authorized. No new model calls, AGY/ACP connections,
credential/config changes, model downloads, private runtime/ledger writes,
reservation/approval, main merge or release. RELEASE HOLD.


### R04/R06 operational policy v2 and paired audiovisual experiment design (2026-12-04 KST)

Primary R04; decision/design record only. Owner requested the finalized
amendment proposal and experiment contract, not actual live authorization.
Current canonical FINAL_SCOPE v1 and pinned checker remain active; this
append does not supersede them. Proposed AGY_OPERATIONAL_POLICY_V2 and
AGY_AV_PAIRED_PILOT_V2, DESIGN_FINALIZED_PENDING_ACTIVATION.
Prior AGY infeasibility under v1 remains a historical valid decision.
No model, endpoint, executable, input or budget is actually authorized.

Proposed Scope v2 deltas only:
R01 retain selected local PaddleOCR PP-StructureV3 and native evidence;
allow one controlled AGY joint audio/visual challenger under R06, not
a generic model/engine sweep. Do not remove local OCR or deterministic
source/PTS/frame/crop/hash processing before evidence-based selection.
R02 identical applicable gold and thresholds for local and AGY projections,
with actual matched-input Paddle results (reuse sealed identical source,
engine/config/PTS/crop identities only; otherwise one local run). Existing
12 stills/development replay and Gemini Apps supplied summary are not
same-input held-out gold or AGY acceptance. Three representative videos,
independent gold and >=600s acceptance remain required for full release.
R03 reuse five existing CLI, source/checkpoint/export and old speech data;
optional versioned raw AGY joint response sidecar, separate speech/visual
claims from observed local evidence, no automatic dispatch via resume/export.
R04 one subscription AGY route candidate; replace unprovable upstream
request ceiling with durable project submission/attempt ceiling. Vendor
internal execution/retry/fallback count UNKNOWN, not zero or one; no
promise of absolute provider usage/cost. Requested/observed model+effort,
official distribution provenance and pinned executable, verified local
attachment/hash and isolated media session, actual blind fidelity. No
independent provider byte/model proof required as a precondition under
the proposed boundary, but unknowns never promoted to verified. Known
mismatch, missing observable candidate/attachment, unsafe isolation,
unapproved billable credits, rate limit or policy refusal stop. No
project retry/substitution, extra paid usage, unrelated tools or agents.
Permission-bypass flag conditional on genuinely enforced containment,
not mere sandbox flag; otherwise blocked. Manual first, one active job,
no automatic launch/staging/background submission. Future per-video
approval and sequential automation require separate validated contract.
R05 retain actual visual/evidence and exact standard CI exit; distinguish
offline readiness from remote quality, keep BLOCKED where required.
R06 replace independent distinct-media pilots ONLY for this paired
experiment by two purpose-bound slots on the SAME fresh 300s input:
A speech-only, B joint speech+visual. Different prompt/slot/plan/session,
same exact media/source/window/model/effort/config; no prior reserved
source/media; one intentional second exposure solely under sealed pair
contract. All other duplicate/no-replay/history constraints unchanged.
No third slot, extra calibration or retry; A fully settled, reviewed and
passes gates before separate approval for B. Inconclusive/failure is a
valid endpoint; never spend B to retry A. Full-video, contiguous >=600s
and representative URL-to-bundle acceptance not proven by this pair.
No follow-on actual submission under this contract; separate new approval
if later needed. Release HOLD until required actual evidence and owner
decision. No auto merge, release, alternative ASR/API development or
extra transport/diagnostic series.

Experiment: select one new authorized existing local exact 300s clip
with mixed Korean/English speech, code/terminal, slide/reveal, fraction/
script/matrix, merged table, calibrated linear/log chart, diagram/UI,
silence and brief state. Prefer representative real content satisfying
coverage, otherwise explicitly authored composite (not representative
acceptance). Seal exact source/media hashes, physical stream/PTS offsets,
frame/crop index, engine/weights/config, policy+commit+CI, rights/consent,
both prompts, output schemas, model/effort and executable identities,
expected transport, timeout/output limits, approved cost setting and
historical inventory before any submission. No data/threshold changes
after A. Freeze independent human-reviewed speech and visual gold;
include every required class, nonempty denominators, short-state separate
scores, chart pixel/tick tolerance, visible-only ground truth. Gold and
local OCR/other slot output inaccessible to AGY. Same exact MP4, no
caption/URL/context tools or hidden data, fresh isolated session each.
Same common speech prompt, B adds only bounded visual instructions; keep
speech event timestamps/uncertainties and full physical 0..300000ms
partition. For exact-window speech evaluator use a predeclared common
physical evaluation partition and sealed onset mapping, not forced
sentence cuts or invented event times; also retain full-clip CER/WER.
No source-label leakage. Native input transport is single documented TUI
attachment candidate; do not equate text-only headless/ACP or synthetic
ConPTY with actual media. If staging can submit or run a generation
without controlled intent, stop. No new diagnostics beyond minimal
contract-bound readiness. Exact candidate model Carbon High only if
currently observable and separately approved; no historical availability
assumed. Missing input/model/transport/billing/rights/containment means
BLOCKED; do not spend a slot.

Each slot: exact separate one-slot consent after preparation, atomic
reservation under existing lock before submission-capable operation,
durable submit intent before one manual submit; one consumption on
uncertainty, no refund/replay, no automatic click or retry. Capture raw
response/session-correlated observed warnings/model/effort/attachment,
exit/terminal status, local wall time and optional before/after quota
snapshot (not per-request attribution). Validate immutable receipt and
export; review A against independent gold before B approval. Any policy
refusal, summary replacement, partial/truncated output, unexpected tools,
model substitution, mismatch, unknown submission/capture or quality
failure stops pair; B remains unspent. Even successful A cannot authorize B.

Scores: speech raw CER, normalized CER <=10%, raw/normalized WER,
exact full coverage/missing/unmatched, critical fabrication zero.
B speech must independently pass and normalized CER increase versus A
<=2 percentage points (proposed engineering non-degradation gate, not
statistical non-inferiority). Visual B and Paddle independently score
screen normalized CER <=5%, salient state recall >=95% for >=1s states,
brief separately, visible code lines/formula tokens/table cells/chart
labels >=95% and each applicable typed precision/recall >=95%, calibrated
chart coordinate residual and observed diagram links. Terminal and spans
included, all reference gaps explicit. Source integrity/physical partition
100%, unmarked gaps and critical fabricated content zero. Unknowns/missing
are not correct. Verify links to actual local frames/crops; model-reported
times or coordinates alone not proof. Use identical gold and denominators,
report per-class actual counts, false positives, abstentions, raw metrics,
time, peak memory if available, disk, quota observations. No manufactured
millisecond timestamps or unobservable values. Human evidence review
required; current evaluator has no accepted AGY projection adapter yet.

Decision: both speech gates + all B visual/evidence gates pass => AGY joint
candidate for bounded tested scope, local evidence extraction retained;
if B speech passes but visual fails and Paddle passes => A architecture
(AGY speech+Paddle visual), or limited hybrid only where predeclared
evidence-linked conflict rules and merged outputs actually pass, not
oracle gold selection. If B speech degrades/fails and A/Paddle pass =>
speech-only + Paddle candidate; if A fails, B not run, no route acceptance.
If neither visual route meets required criteria, BLOCKED and fix only
demonstrated required gap; if both pass select simpler lower observed
cost/time with fidelity intact. One sample is feasibility not general
superiority, no new remote route chosen on failure. Preserve existing
Paddle and historical AGY code regardless of candidate result.

Activation blocker: old checker pin ccb2c2b5871706d53470b8998d077bc4bbe75ac5
requires exact old workflow and immutable scope. Existing
wp5_release_acceptance._scope rejects identical media/source/batch and
preview rejects previously reserved media; require_reserved_experiment
calls the hard observation fence. Do not clone or relabel to bypass.
Actual activation requires explicit owner approval for versioned scope,
checker/pin/workflow transition with exact grandfathered history and
minimal path fence; preserve v1 runtime/test semantics and past ledgers.
Exact implementation paths to be narrowed from actual necessary call
graph: wp5_release_acceptance, wp5_authorization, production_controller,
research_batch, wp5_observation_contract, AV speech/quality integration,
affected existing tests; no blanket allowlist. Synthetic regressions for
v1 rejection, v2 pair-only duplicate exception, distinct slot identity,
approval sequencing, cap/concurrency/crash/timeout/no replay, mismatches,
output/quality failure and no dispatch from resume/export. Only design
record appended now; no code or canonical scope modification. CI #334
code baseline preserved. Remaining approved submissions 0; no AGY/ACP,
acquisition, downloads, installation, runtime/ledger or approval change.
RELEASE HOLD.


### AGY v2 scope activation and first offline implementation (2026-12-04)

Explicit owner authorization: activate AGY_OPERATIONAL_POLICY_V2 and
AGY_AV_PAIRED_PILOT_V2, change the scope pin, perform offline development
only; actual AGY launches/connections/submissions remain zero.
Primary R04: bounded paired contract and source-linked supplied evidence
scoring. Policy pin 27e32494bc94ef1d64ef0634e3d24ce588de076e; exact predecessor 72baea4c2e3d133cef3224e2e8fbabb2b47708e2; previous pin
ccb2c2b5871706d53470b8998d077bc4bbe75ac5. New checker verifies exact policy transition
parent/paths, old ancestry, unchanged workflow except two pin literals,
exact mutable AV paths and append-only development history. No new
workflow or public allowlist changes. Frozen WP4/WP5 implementation and
v1 execution/ledger semantics remain byte-identical; v2 policy does not
itself open the historical dispatch fence.

av_speech.py: offline proposal from existing verified same-source 300s
local Paddle bundle and separately supplied gold; exact prompt pair,
policy/model/effort/hash identities, input and response bounds.
Strict JSON response parsing, A/B supplied-review identity and A-pass
gating, onset partition speech CER/WER, first retained frame visual
metrics with explicit missing evidence and calibration not attested.
No AGY launcher, approval/reservation, actual settlement, live dispatch,
or auto selection. Supplied receipt/review hashes are not verified
production ledger receipts. Numeric chart equality is not native
calibrated point acceptance. Existing AV product CLI unchanged.
Tests cover paired identity, cap/contract drift, A failure, malformed/
partial input, review mismatch, missing visual claims and exact pin delta.
Full CI pending; no local suite claim. Remaining necessary offline work:
actual source-bound frame/crop review and calibrated chart projection,
complete comparator/report and existing AV integration, then minimal
v2-specific production reservation/dispatch contract (requires reviewed
exact path amendment; never remove v1 guards). R04/R05/R06 remain open/
blocked; no model execution, connections, private runtime changes or
actual approvals. Provider usage UNKNOWN. RELEASE HOLD.


### R04 paired evaluator native evidence and matched local comparison (2026-12-04)

Primary R04, mandatory source evidence and A/B/P comparison gap in first
v2 implementation. Tighten exact contract field schema, bind supplied
CI head/run ID and independent Paddle review digest (not online CI proof).
Freeze independent chart tick calibration in Gold before the pair;
require matching retained frame/plot/scale/geometry. Score reported
numeric chart values by pixel residual using that mapping, not invented
provider pixels or broad uncertainty. Native link review binds actual
verified local PNG SHA, crop geometry/RGB digest, source window and
response event; unmatched model events and missing review block the
joint candidate. Compare with the existing verified Paddle bundle and
unchanged v3 evaluator, ignoring only speech criterion for visual-only
Paddle comparison. Return owner-review candidates, not automatic engine
selection or release. New regression tests for actual synthetic PNG
crop tamper and calibrated residual/binding. Local no-network verification
only; no actual AGY provider evidence, no dispatch, no real approvals.
Actual production v2 adapter/ledger integration and real media/gold
remain blocked; no legacy WP5 changes. CI #338 first pin public audit
PASS (202 files, 0 violations, scope changed=4); full suite was running
when this required comparator delta was prepared. New exact CI needed.


### R04 CI #339 paired strict JSON regression correction (2026-12-04 KST)

CI #339 attempt 1, run 47274407745, exact head 5fa5536de73f0b297c95dad755eb522d78e9eb09,
checkout fbd73bd546850a900ea085667b63f8e075e06156; completed failure
05:50:18 UTC. Public audit job 144844594480 PASS (202 files, 0 violations,
FINAL_SCOPE_PASS changed=4, v2 pin 27e32494bc94ef1d64ef0634e3d24ce588de076e).
Windows job 144844680681: 891 tests, 890 pass, 1 failure, 0 skip,
1076.064s. Ubuntu job 144844680670: 891 tests, 880 pass, 1 failure,
10 expected platform skips, 187.079s. Both compile PASS; identical
test_duplicate_keys_and_incomplete_partition failure; other 10 paired
tests PASS on each OS. Subsequent standalone preflights skipped because
the unit suite failed. Logged acceptance SHA256 Windows
36192b5fcb2e5a3fd4ebfa79a26f6650fe2eb4879c37295b9267cc9568fabac4,
Ubuntu b89ef08f5b5f39cbab7fc8a46861d05fddb243702b3296a89fc99cac8cf4d855
(logged, not independently recomputed here). Acceptance unit_suite null
on failure, native/platform checks reported true; model_requests 0,
provider_usage UNKNOWN, release HOLD. No overall acceptance PASS.

Primary R04 reproduced strict parser rejection classification defect:
research_batch.BatchError subclasses ValueError. strict_json catches the
deliberate AGY_V2_DUPLICATE_KEY raised by object_pairs_hook and rewraps it
as AGY_V2_INVALID_JSON; same issue for parse_constant NONFINITE.
Re-raise BatchError before broad parse exception handler, preserving
fail-closed policy. Extend the existing failing test with exact error
codes for nested duplicates, NaN and both infinities, malformed syntax,
invalid UTF-8 and valid input; retain incomplete partition and A visual
rejection assertions. Minimal two source/test files plus this append,
no scope/pin/workflow, legacy WP4/WP5 or approval changes. New exact full
Windows/Ubuntu CI required; not a claim of successful regression yet.
Actual launches/connections/submissions and new approval remain 0;
production adapter, actual local/remote acceptance and release blocked.


### R04 CI #340 exact paired regression acceptance (2026-12-04 KST)

Primary R04, closure of the reproduced strict JSON rejection-code regression
from CI #339 only. Exact tested head 4569e90f26430780043775249efa5acd1fccbc5d;
run 47277549079 attempt 1, checkout f7e09bffaa453ae20de5210dee4814fcb136ca78.
All three jobs completed SUCCESS 06:05:51 UTC (15:05:51 KST).
Public audit job 144854879169: PUBLIC_SNAPSHOT_PASS files=202 violations=0;
FINAL_SCOPE_PASS changed=4 locked_policy=27e32494bc94ef1d64ef0634e3d24ce588de076e.
Windows job 144854933257: 891/891 PASS, 0 failures/errors/skips, 472.597s.
Ubuntu job 144854933247: 881 PASS + 10 expected platform skips, 0 failures/
errors, 891 total, 166.956s. Both: all 77 AV tests including 11 paired v2
tests PASS, specifically test_duplicate_keys_and_incomplete_partition PASS.
FFmpeg libx264/aac, compile, full unit suite, WP4/WP5 standalone preflight,
Phase 5D/E/F preflights PASS; Phase 5E/F failed_scenarios=0 and Phase 5D
violations=0 on both. No logged error/warning annotation found.

Raw ASCII acceptance JSON digests independently recomputed against logged
SHA256 (standard SHA256 abc self-test passed):
Windows 21118 bytes
e915303686e6740c1fa7284a7d42905cef6cd977c192fdc65f6dcbddeb422c3a
Ubuntu 2470 bytes
894166f984653a114237aebc47dcf52290f2c6546232fdb311eedb3d0258780a
Both required_platform_evidence_complete=true; all required platform
checks true. Windows synthetic ConPTY success (18/18 input bytes, hash/
marker/PID/ACK/drain/reader join/exit verified, exit0, handle close
failures0, console mask7, no truncation, output281 bytes), all six
fault cases verified. Synthetic journal final reserved5 settled4 remaining1,
STOPPED_CONSUMED_NO_REPLAY, replay false, production_ledger_modified=false.
Settled is not necessarily successful. Crash recovery blocks prior attempts
and contention; Ubuntu supported before_worker case also PASS.
These are synthetic transport/ledger results, not AGY transport proof.

Strict parser regression CLOSED / OFFLINE_REGRESSION_VERIFIED; stop code
changes for this defect. CI #340 is the exact tested v2 paired comparator
code baseline, not product acceptance. No new defects evidenced by this
run. Preserve earlier frozen local AV baseline and v1 history. R04 actual
production reservation/dispatch and AV integration remain incomplete,
Scope v2 exact path fence still excludes historical WP4/WP5 changes.
R01-R03 actual selected-engine and human-gold representative/long-run
acceptance remains open. R05 offline_product_exit BLOCKED, R06 not
authorized. Model_requests=0, provider_usage UNKNOWN; no AGY launch/
connection/submission, runtime/ledger modification, new approval,
download, acquisition, main merge or release. RELEASE HOLD.
Document-only append; subsequent document CI is distinct from #340 evidence.


### R03/R04 AV product paired export integration and minimum scope amendment proposal (2026-12-04 KST)

CI #341 documentation-only run 47278924946 completed SUCCESS on
bcb96a3f05f75cf278478e9eb77d1866e3c3648f; exact code baseline CI #340 remains unchanged
before this delta. Owner asked for proposed scope amendment, permitted
AV integration and a minimal acceptance plan, not activation of another
policy pin or live dispatch. Primary R03: missing actual product
entrypoint for already implemented offline R04 comparator. Minimal
av_speech.py, av_cli.py and test_av_speech.py (plus append); preserve
five CLI commands and original immutable bundle. Explicit extract-export
--paired-phase prepare|review-a|compare, --paired-evidence-root and
--source-root, exact --paired-contract-sha256 for reviews. Separate
private evidence root; no OCR, acquisition, AGY launch/connection,
approval, reservation, dispatch or historical runtime writes.
Prepare freezes supplied config/history/rights/human review and same-input
Paddle evaluation, prompt pair, source/frame/CI identity. All input
assertions remain supplied, not provider proof. Sidecar under
av-paired/<job>/<contract>/<phase>, immutable exact file set and hashes,
separate phase manifests, no repair of partial directory; use existing
local job lock. Review A recomputes frozen preparation, stores raw capture
and review; compare requires same sealed A evidence and supplied A pass,
evaluates B against same original Paddle bundle, stores candidate timeline,
transcript and comparison report without altering original job or
automatically selecting speech/visual engine. Explicit actual settlement
false, authorized submissions zero, release HOLD. Tests for sidecar
conflict/tamper/partial state, separate claims and invalid CLI option
scope. Full exact CI required; no actual Paddle/AGY run.

R04 minimum further policy amendment PROPOSED, not active. Investigated:
wp5_release_acceptance._scope/preview/_validate/verify_approval_locked/
verify_step_locked/require_reserved_experiment require distinct source/
media, fixed historical 300s Carbon plan, existing hard observation fence.
wp5_authorization._preview_locked/commit reject historical duplicate inputs
and use fixed v1 generation records; production_controller.generation_chain,
inventory, select, verify_dispatch, record_manual_intent, run and settle
validate v1 records/duplicate source and media across history and fixed
batch response. transcript_workflow plan/load/binding/stage and
transcript_controller materialization/request_keys fixed PROMPT; research_batch
load_plan/validate_response/stage_window/live_job/trace extraction fixed
legacy speech prompt/response. wp5_observer uses fixed legacy prompt
and wp5_tui_launch.candidate unconditionally emits permission bypass
and sandbox flags. Reusing the complete v1 batch stack for joint JSON
would require wider modifications and risk weakening historical fences.
Prefer isolated versioned v2 adapter in existing release module, with
explicit typed v2 approval/reservation journal in existing controller
boundary and same controller_lock, exact history/source exclusion against
all prior reservations and raw media identities, no separate lock or
independent counter bypass. Keep v1 prompt/parser/old observations and
all historical artifacts untouched. Proposed exact additional paths:
ytresearch/wp5_release_acceptance.py (pair contract and validated manual
transport/capture using existing low-level utilities, not old live_job);
ytresearch/wp5_authorization.py (explicit one-slot proposal/consent bound
to v2, not old preview duplicate bypass);
ytresearch/production_controller.py (v2 journal validation, shared lock,
cross-version history/accounting and mutual exclusion on every relevant
legacy production operation); ytresearch/wp5_tui_launch.py (v2 separate
candidate with genuine containment and no unconditional bypass).
Existing allowed av_speech.py/av_cli.py and tests/test_av_speech.py can
provide v2 integration and synthetic regressions. No legacy transcript
workflow/controller, research_batch, observer, transport contract, ACP,
ConPTY, CLI or dependency change unless an exact call-graph blocker is
demonstrated and separately approved. Existing controller_lock is
cooperative per private root, not global provider enforcement; pin one
runtime root and require old/new code mutually exclusive. Legacy live
paths remain blocked. Before extending to actual dispatch, prove all
reservation/recovery/history readers see v2 attempts; if cannot safely
share ledger boundary with these four paths, stop and narrow additional
paths with evidence. No unconditional observation bypass. v2 must persist
separate contract/slot/prompt/session/attempt/approval IDs and global
history hash before any submission-capable action; A and B same input
only if unique fresh pair, A verified terminal captured + independent
quality review and B separate consent, no third/retry/legacy route;
ambiguous crash consumed, never refund, raw exact receipt and review
binding. New pin transition only exact policy files plus old pin literal
replacement, preserve v1/v2 chain and cumulative history. Owner approval
required for four extra paths and versioned checker/pin transition;
this append does not activate them or any live authority.

Minimal acceptance sequence: (1) finish permitted offline integration and
CI, then explicit policy amendment and synthetic v2 ledger/transport
implementation; verify exact Windows/Ubuntu full CI once. (2) one local
preparation session: reuse installed V4 Paddle stack, authorized existing
three representative videos + one >=600s, exact 300s pair source, human
Gold and measured chart calibration; no re-download or rerun identical
sealed results. Offline/disconnected local fixture and representative
extraction with pause/resume/export, paired preparation and actual
Paddle review. Actual local acceptance remains required. (3) one
separately approved bounded manual A then review, B only with separate
approval and settled A pass. Same exact source/prompt pair config,
no third submit, all preparation risk bounded before slot, collect
responses and review through existing extract-export. (4) offline compare
and candidate verdict; no extra AGY requests under pair. Two submissions
cannot prove contiguous >=600s remote/full URL-to-export acceptance;
retain HOLD unless later separate approval and missing evidence, no
automatic release. Actual user PC media/rights/gold/containment and
manual consent remain required. No actual launch/connection/submission
or new approval in this work.


R03 integration regression: add actual 300s small synthetic MP4 with
embedded synthetic tone, mock selected-engine inference, real sealed
local AV job and real python -m ytresearch extract-export subprocess
prepare/review-a/compare, original manifest unchanged, repeat export
idempotent, B-before-A and changed A sidecar blocked. Deliberately
incomplete visual claims produce BLOCKED_VISUAL_QUALITY. Synthetic
review flags and text are test fixtures, not actual human gold/speech.
No real model or connection. New exact CI pending; do not claim PASS
before test logs.


### R04 minimal integration amendment and offline paired operating contract (2026-12-04 KST)

CI #343 exact tested head c10c25b276e272ff6cb0252cb078e568d2a39018, run 47282045680 attempt 1, checkout
d5cdd1e69bd6ee5b4e8ad2a6bac29c0fecafa990, all jobs SUCCESS at
06:46:21 UTC. Audit 144869839878: 202 files, 0 violations, scope changed=6.
Windows 144869913382: 896/896 PASS, 724.666s, zero fail/error/skip;
Ubuntu 144869913444: 886 PASS + 10 expected skips, 158.930s, no fail/error.
All 15 paired tests and real synthetic 300s AV export integration pass
on both; all existing preflights pass. Logged acceptance SHA256:
Windows 989f8d88eadc8960cbc4bf05a4224d4a630e369806ad1e7b9d95889f46d112df;
Ubuntu e0ae9e9bae8291f8d281ddf60e254190ac159bef3e81972f0c62753a100df330
(logged; not independently recomputed here). Required platform evidence
complete, model_requests=0, provider_usage UNKNOWN, release HOLD.
No defect to fix in #343; freeze AV integration baseline.

Explicit owner approval for four-path amendment only, policy pin 9aaa942c9814c50aa95c85e9dfd8474530ab762e,
prior pin 27e32494bc94ef1d64ef0634e3d24ce588de076e. Primary R04: exact prior terminal history,
versioned paired proposal/consent, durable synthetic reservation/intent/
capture/settlement/review reduction, offline TUI candidate and read-only
product history/readiness path. Changed only four approved WP5 paths,
av_cli.py and existing test_av_speech.py plus append and two pin literals.
Existing v1 inventory body retained; legacy authority fails closed if
any paired-v2 journal exists (including incomplete), no legacy approval
or dispatch bypass. History preview verifies existing production ledger
and claimed batch raw hashes under common controller lock; actual
original-source lineage requires separate human/source evidence, cannot
infer from old source_assets digest or differing media encodings. Exact
frozen history must match. No alternate provider or extra diagnostics.
New candidate config binds supplied distribution/containment/billing
evidence hashes, sandbox required, permission bypass disabled until
genuine containment verified; all actual transport facts UNKNOWN.
No actual launch or reservation API enabled; hard live transport fence
stays closed. Synthetic journal uses internally created disposable root,
canonical immutable event chain, strict purpose order, one slot consent,
attempt/session/receipt uniqueness, no replay, A review pass before B,
interruption consumes synthetic slot and stops. Supplied capture checks
cannot verify actual receipt or actual settlement. Existing AV evaluator
used in rehearsal; history/readiness exposed only via explicit
extract-export flags (no dispatch). Synthetic domain cannot be promoted
to production. No real approvals/launches/connections/submissions or
user runtime writes performed. New CI pending. Actual historical source
lineage, trusted containment, attachment/session capture, billing
boundary, production journal execution wiring and actual acceptance
remain blocked; do not confuse synthetic state-machine completion
with production readiness. RELEASE HOLD.


R04 required raw capture persistence delta: synthetic CAPTURE stores the
exact supplied raw response bytes, review, transport and capture binding;
REVIEW stores the same review bytes and quality result. Event reader
rechecks exact evidence set, raw hashes, stage/session/receipt linkage,
quality digest, review flag and orphan evidence. Partial writes stop;
no repair or replay. Retain actual AV evaluation in rehearsal. Correct
new fixture review reasons to meet existing review_digest minimum length,
not a relaxation of legacy consent rules. Add actual disposable legacy
policy/closure history-read regression. No real production writes or
actual transmission. Current actual history/source lineage and containment
blockers remain; no claim that supplied capture is genuine receipt.


### R04 CI #345 verification and production preflight (2026-12-04 KST)

Exact head 2cac2a1f596f46a06145e98ab9a2104a56647943, run 47286281242
(#345), all jobs SUCCESS. Audit 144883738688: 202 files, zero violations,
scope changed=8, pin 9aaa942c9814c50aa95c85e9dfd8474530ab762e.
Windows 144883798283: 901/901 PASS, 612.376s, no fail/error/skip.
Ubuntu 144883798391: 891 PASS + 10 expected skips, 199.929s, no fail/error.
All five new paired tests, AV integration and existing preflights pass.
Logged acceptance SHA256:
Windows 75f147479b87036e172920e45fa9e99157687078dc0055e5583014a7f2270c56;
Ubuntu 7338715c96fc093f14c010b58081892dfd6b80a96d0ed518c110481d1d9d9ee7
(not independently recomputed). No failing CI regression.

R04 unmet criterion: trusted operating identity and evidence boundary.
Reject nonempty production chains until genuine provenance is implemented;
relabeling synthetic events is not production authority. Disable production
consent payload generation; read-only A proposal remains available.
Recovery classification preserves consumed slots and never grants refund
or replay. Readiness now checks local MP4, native executable SHA, both
prompt bytes and sealed source/config, binds runtime path digest, and
returns a read-only A proposal. Local identity is not distribution
provenance, containment, billing, attachment, session or provider proof.
Three focused regressions added. No actual production write, settlement,
receipt importer or launch enabled. New exact CI pending.

Consolidated PC sequence (not current execution approval): verify exact
final commit and successful CI, reuse V4 fixed local Paddle environment,
confirm authorized source lineage and independent Gold, run only required
fixture/three representative local videos and >=600s pause/resume/export
with network disconnected, reuse same-source Paddle evidence, use existing
paired history/prepare/readiness. No AGY execution in local preparation.
Actual distribution, containment, billing, attachment/session and trusted
production write/receipt boundaries remain unresolved. After separate
authorization and those blockers are resolved, reserve one A before any
submission-capable action; manual intent and one submit; capture/settle
then independently review. Any ambiguity stops. Only settled A PASS plus
separate B approval permits one B; compare with frozen Paddle and Gold.
No third attempt or automatic engine change. Single pair cannot prove
long remote or URL-to-export acceptance. R01/R02 actual representative
evidence missing; R04 actual production write/transport/receipt-to-AV
integration remains blocked; R05 BLOCKED, R06 NOT AUTHORIZED, RELEASE HOLD.


### R04 CI #346 and dormant production-format transaction (2026-12-04 KST)

CI #346 exact head 053bc70f1cfcc33a6914019ee409aa0f451539b3, run
47292798608 SUCCESS. Windows 144905069056: 904/904 PASS, 679.906s.
Ubuntu 144905069075: 894 PASS, 10 expected native skips, 141.285s.
Zero failures/errors; all three new tests and prior preflights pass.
Audit 144905005869: files=202 violations=0 changed=8, policy pin
9aaa942c9814c50aa95c85e9dfd8474530ab762e. Logged acceptance SHA256:
Windows 771d5568e09e4138a77033ce678027b3d71a7254fe6446948ca90bc28249258d;
Ubuntu 5d2a4ee26bf5e9da43c1f81d53dd803ca96de433a89103db778d4a9212348ca8.
No artifact published; no independent JSON digest recomputation.

Primary R04: distinct production-format immutable event/evidence records
under existing shared controller lock and existing paired-v2 legacy
fence. Do not promote synthetic journals. Bind exact contract, prior
legacy history, runtime/readiness and journal tip, explicit slot proposal
and consent, reservation, observed stage identities, manual intent,
raw capture even if malformed, project-derived receipt and closed-session
settlement, independent review recomputed from frozen gold. Failure
consumes existing reservation without replay/refund; B requires A review
pass. Canonical record reader rejects partial/foreign sets. Actual writer
and receipt-to-AV comparison entrypoint are dormant, blocked before any
lock/write by the existing unconditional transport fence. Evidence
format checks do not verify actual client observations or consent identity.
No real launch/connection/approval/reservation/submission, no actual
settlement verified. Existing synthetic tests retained, one focused
production-format regression added. New exact CI pending. Actual trusted
manual transport, provenance/containment/billing/session evidence and
user-PC representative Gold/local processing remain blockers.
R05 BLOCKED; R06 NOT AUTHORIZED; RELEASE HOLD.


R04 required capture-evidence completion: reuse existing bounded
session_from_baseline and scoped_session_candidates helpers. Add
v2-specific strict local two-row JSONL envelope with exact prompt,
single attachment-envelope digest, DONE user/model rows, no tool calls,
stable identical two trace aliases and uniquely fresh session identity.
Store raw trace bytes (one copy for equal aliases), both hashes and exact
raw response bytes in production-format capture; reducer independently
re-extracts response from trace. Malformed model output is retained and
can be accounted/settled but cannot pass evaluation. No fallback to
unverified aliases, no repair or repeated submission. Local trace format
and media envelope are NOT provider receipt or verified actual client
containment. Collector remains gated before filesystem/session access;
actual client trace support and stage observation remain unverified.
CI #347 Ubuntu job 144925014294 passed 895 tests with 10 Windows-only
skips, 129.273s; production-format transaction test PASS. Windows still
running when preparing this required capture delta; no full #347 claim.
New exact CI pending. No actual AGY execution, connection, submission,
approval or reservation; RELEASE HOLD.


### R04 CI #348 verification and production config/recovery binding (2026-12-05 KST)

Exact head 8a9df7a7009bb36bf4093643f14fef8ffa501465, run 47299524869,
checkout 9f0fb27262690d47daea2ce08091999fc6b8917b. All three jobs SUCCESS.
Windows 144927411957: 905/905 PASS, 677.522s; Ubuntu 144927411989:
895 PASS + 10 expected native skips, 151.884s; no failures/errors.
Audit 144927349995: files=202 violations=0 changed=8, policy pin
9aaa942c9814c50aa95c85e9dfd8474530ab762e. Logged acceptance SHA256:
Windows 7553a742022bac3abbdb636e1732955007222f201e7cc1853ce5f14df18f91c4;
Ubuntu 74f5389ac181270b48067317fb4fd13314af5c1b9a51a36bcb14c59b14940303.
Rechecked job logs; no independent artifact digest recomputation.

Primary R04 unmet criterion: production STAGE accepted any hash-shaped
containment/billing evidence even when it disagreed with the sealed config;
production-format reopening lacked explicit stop/no-refund disposition.
Bind readiness to the frozen config preimage and check both STAGE hashes
against it on reduction, then expose read-only recovery classification
with consumed slots unchanged. Extend the existing production-format
regression for missing/changed config, mismatched stage hashes and
interrupted/terminal states. This is consistency, not provenance or
actual consent, and does not enable the production writer or transport.
The unchanged legacy stage_window enforces the legacy prompt and permit;
it is not a compatible v2 dispatch entrypoint. Existing historical
FULL_PRIMARY uses a different response contract; do not relax v2 alias
agreement without actual evidence. Real TUI prompt/media identity,
containment, process ownership, distribution/billing and independent
operator provenance remain blockers. No actual launch, connection,
submission, approval/reservation, ledger write or release. New exact CI
pending. R05 BLOCKED, R06 NOT AUTHORIZED, RELEASE HOLD.


### 2026-12-05 — R04 bounded v2 provenance preimages and manual transaction

- CI #349 (run 47469681503, attempt 1, head 3b8a4fe3def12b2afd438bd69b6668ffae10bbfe,
  checkout e136a76c6c97141d5d6db8ba7f48cba1567d8a03): all three jobs SUCCESS;
  Windows 905 PASS / 0 skip (920.131s), Ubuntu 895 PASS / 10 expected
  Windows-only skips (120.080s), public audit 202 files / 0 violations,
  FINAL_SCOPE_PASS changed=8, active pin 9aaa942c9814c50aa95c85e9dfd8474530ab762e.
  Acceptance log SHA-256 Windows 444d64255a64e6aed972cd62362f3e1cd3c555ca9acff5339c750da4224192a6,
  Ubuntu 273618ed33554d0d50afc5a95cbd222f09bac23892c4bb3436690aecfcf2a230.
  Log-derived evidence; no standalone artifact was available for independent digest recomputation.
- Primary R04 unmet criterion: prior production-format approval, stage, closure,
  and failure accepted hash-shaped evidence without preimages; manual intent did
  not explicitly bind attempt/session/stage evidence. Implement exact bounded
  evidence preimages, frozen config/history validation, supplied source-lineage
  coverage and duplicate-origin veto, activation-bound consent, reservation-bound
  stage, one-use manual intent, closure/failure and review evidence binding.
  Reuse pure next-record validation in the dormant locked writer; no new journal
  or transport. Test synthetic positives and altered/missing/cross-scope inputs
  in the existing production-format regression. No v1 changes.
- These new versioned supplied-evidence shapes are consistency checks, NOT an
  authenticated distribution record, OS containment observation, provider billing
  record, independent source identity, client current-buffer/attachment proof,
  or owned exit observation. A supplied source label or review cannot establish
  actual provenance. No live gate removed, no launch, connection, submission,
  actual reservation or runtime mutation. No operational use of the rehearsal
  chain. Existing strict trace-pair capture policy unchanged. R04 remains open
  for trusted source collection and real manual transport enforcement; R06 not
  authorized; provider internal requests UNKNOWN; RELEASE HOLD.


### 2026-12-05 — R04 v2 bounded full-primary capture (offline)

- CI #350 (run 47477714241, attempt 1, head 7bd893044e759a35b71e3a41205de02c06f5bd57,
  checkout c9501277f835a9b8b8a26e6f0cbb2f5def450468) all three jobs SUCCESS.
  Windows 905 PASS / 0 skip (761.239s), Ubuntu 895 PASS / 10 expected skips
  (198.446s); paired 24 PASS each; all existing preflights PASS; public files
  202 / 0 violations, FINAL_SCOPE_PASS changed=8, pin 9aaa942c9814c50aa95c85e9dfd8474530ab762e.
  Independently recomputed log JSON SHA-256 (Windows 21118 bytes)
  e62157cff2cab2b865939171bb12e3dbe89fcd4d1690c84609e87a908b971df5;
  Ubuntu (2470 bytes) e05793181a7e583bb5e25c4438c3669bee26336d5b214874760e7d2a53f85b35.
- Primary R04 defect: equal-only trace pair blocks historical valid full /
  malformed short pattern; prior v2 record retains only full bytes and alias
  digest. WP4-J supplied 20261130-084400 diagnostic: full trace 9020 bytes
  (106a056bd7c16e816d1fa26595f06828c0d8253ef3370873083cdca4c9a5142b),
  short 7809 (ebedfc3bae982ac5abb99c4ab3c9b58e65473616eef54d903a84c204b9d09089),
  full body 5362 bytes valid, short 4118 invalid JSON at character 860,
  common prefix 860, not strict prefix, 2 DONE rows, no tool rows. Earlier
  20261127-074926 case full 6101 / short 4118 body bytes, error/prefix 895.
  Historical diagnostic logs only; original traces unavailable, no vendor
  truncation limit or Carbon behavior inferred. WP4-J previously selected
  SESSION_FULL_PRIMARY; historical v1 implementation remains frozen.
- V2 exact two-row envelope and current prompt/media binding for both traces;
  only named same-directory stable pair in one fresh session. Equal bytes:
  SESSION_TRACE_AGREEING (shape only). Different bytes: require identical
  user row and model metadata, complete schema-valid full body, shorter
  object-shaped malformed JSON alias, interior error at common-prefix boundary
  of at least 128 characters (not exact strict prefix). No assumed 4118 cap,
  no repair, no valid conflicting alias preference. Combined trace bytes <=
  existing MAX_LOG (25 MiB) to fit both hex snapshots and response in 64 MiB
  journal record; existing per-row and response limits remain. Preserve both
  original byte snapshots, hashes and explicit capture source; recompute on
  replay of journal, bind both hashes and source into project receipt and
  independent review. Degraded capture is not agreement or quality/settlement
  attestation. Equal invalid output remains retained for failed review.
- Synthetic regression in existing paired production test: long Korean JSON
  body, malformed short, valid conflicting/schema-invalid alias, short prefix,
  mismatched media/metadata, tools, partial/swapped full, hash/source tampering,
  A equal and B full-primary, no replay and canonical round trip. No runtime
  writes outside disposable test fixture, no AGY, no actual approval/reservation.
  Actual capture hard fence unchanged, actual verification R06 BLOCKED,
  provider internal requests UNKNOWN, RELEASE HOLD.


### 2026-12-05 — R04 CI #351 verification and production receipt AV export

- CI #351 (run 47488834506, attempt 1, head 4b893a9483a4b72d1496f23e8cf218586167be80,
  checkout 7442621db2931515453164e12a16327e5eae873b) completed SUCCESS,
  updated 2026-12-05 06:37:48 UTC. Windows job 145576690527: 905/905 PASS
  (663.837s); Ubuntu 145576690694: 895 PASS, 10 expected Windows-native
  skips (123.200s). Zero failures/errors; paired 24 PASS each.
  Audit 145576652862: PUBLIC_SNAPSHOT_PASS files=202 violations=0,
  FINAL_SCOPE_PASS changed=8, pin 9aaa942c9814c50aa95c85e9dfd8474530ab762e.
  Independently recomputed SHA-256 from exact logged ASCII JSON preimages
  (not reserialized; strip only log prefix and newline), checked SHA-256
  implementation against known-answer abc; Windows 21118 bytes
  eea8e450508e44aaaa74bf4b2aa73f9e4e7ecbf225c698573976576b74fd355b;
  Ubuntu 2468 bytes d1b0e9e954dedf3d63f3fffa2a7a97062689b2339e6a371bd7ccb3443cd4d02f.
  Both match logged digests and required platform evidence complete.
  Run artifact listing empty; log preimages, not standalone artifacts.
  PR #31 open/draft; main unchanged 0b56dbec10c55c310e4e29cd357645af899c05ea.
- Primary R04 unmet integration criterion: dormant paired_production_compare
  revalidated the production-format chain and evaluated existing local AV
  evidence but returned only a transient comparison. Add a structural
  receipt projection from the exact reducer, requiring reviewed A pass,
  terminal reviewed B and two consumed slots; bind each slot's immutable
  event digests, session/attempt/response/dual trace and capture source,
  receipt, review, frozen source/gold/frame/Paddle manifest and journal tip.
  Reuse existing comparison artifacts and sealed sidecar mechanism in a
  distinct internal production-compare phase, not the supplied-evidence
  CLI phase. Preserve raw A/B responses and review evidence; original
  trace bytes, closure and independent review evidence remain in journal.
  Existing local typed JSON, CSV and native frames/crops stay in the
  verified referenced local bundle. No new recognition or export framework.
  Shared controller lock precedes local AV owner lock; re-read canonical
  journal before no-clobber seal. Invalid response/native evidence blocks
  export, never repairs or dispatches. All results remain review-only,
  actual settlement/provenance false, release HOLD. No v1 changes.
- Focused extension of existing production-format regression: terminal
  state and chain validation, receipt/dual-trace bindings, serialization
  with synthetic records only, distinct sidecar, no-clobber and tamper
  rejection. Existing real-pixel fixture and comparator reused; no claim
  of actual full product E2E or provenance. Hard fence unchanged before
  lock/filesystem access. New exact CI pending. No AGY/ACP, live submission,
  approval/reservation or actual runtime write. Actual local R01-R03
  representative evidence and R04 authenticated transport/containment/
  billing/stage/session evidence still missing. R05 BLOCKED; R06 NOT
  AUTHORIZED; provider internal requests UNKNOWN; RELEASE HOLD.


### 2026-12-06 — CI #352 verified; R04 final required scoring/stop corrections

- Exact CI #352 run 47496342612 attempt 1, head
  0287fa29b482ed9edb943bc390d24f3d229c354c, checkout
  1c911767716756c4c0255c828c658f2b6bdf1a46; all three jobs SUCCESS,
  updated 2026-12-05 08:11:15 UTC. Windows 145600278303: 905/905
  (922.135s); Ubuntu 145600278344: 895 PASS, 10 expected Windows-only
  skips (110.049s); paired 24 PASS each, no failures/errors.
  Audit 145600209453: files=202 violations=0, FINAL_SCOPE_PASS
  changed=9, pin 9aaa942c9814c50aa95c85e9dfd8474530ab762e.
  Independently recomputed exact logged ASCII JSON SHA-256, known-answer
  empty string and abc verified; Windows 21118 bytes
  9b5dc218e0a9be5c9872366f87bc74977b1d78c0818b01068316d63f5afebdd1;
  Ubuntu 2470 bytes ddec6330a3b9539346228a61dde4cfd65e8dcfe44e87eaf79145f0af967a94ba.
  Both matched; no standalone run artifacts. Required platform evidence
  complete; Windows nine required Native checks true; Ubuntu journal
  process kill true. Production receipt/AV sidecar integration verified
  in disposable fixture, not actual settlement or client execution.
- Consolidated R01-R04 review against FINAL_SCOPE and current code:
  selected specialist projection, existing evaluator/fixtures, local
  job/preview/checkpoint/export and paired contracts retain their tested
  baseline. R01 actual selected-engine fixture quality, R02 three
  representative independent human-gold evaluations and >=600s local
  run (known speech reference as applicable), R03 actual local selected
  product E2E/pause/resume/export still need private local evidence.
  Do not repeat engine selection or invent gold, improve recognition
  speculatively, or claim these exits passed. R04 actual distribution,
  containment, billing, prompt/media/session, closure, and trustworthy
  transport remain blocked; no new diagnostics, alternate route, or
  fence bypass. No local evidence or actual client accessed in this review.
- Primary R04 unmet criteria, found by direct code inspection:
  compare_verified_local selected the separated candidate when B had
  failed operational review flags or PARTIAL/REFUSED status. Distinguish
  operational stop from complete quality-only failure; block any route
  candidate for failed required operational observations. Preserve
  owner review and no automatic fallback/selection. score_visual omitted
  unmatched model events from precision/CER counts (native review already
  vetoed them); calibrated_scores likewise omitted unmatched chart claims.
  Count these as extra predictions. Explicit table spans could pass while
  the model's grid asserted contradictory visible cell values; compare
  non-null grid anchors against span anchors and veto conflicting claims.
  Report full-clip raw/normalized CER/WER separately from existing sealed
  onset-partition score, as required by the paired comparison design.
  If aggregate distance exceeds the existing work bound, report the
  full-clip score as unavailable rather than truncating or invalidating
  the separately scored onset result; do not claim an aggregate pass.
  Do not replace onset gate or alter prompts, thresholds, v1 or local
  Paddle evaluator. Scope: av_speech.py/test_av_speech.py only plus this
  append. Focused synthetic regressions for operational stop, unmatched
  visual/chart claims, grid/span conflicts and full-clip metrics.
  Immutable old sidecars are not rewritten; any recomputation conflict
  remains fail-closed. New exact CI pending. No model execution,
  AGY/ACP, private runtime writes, approval/reservation, main merge or
  release. R05 BLOCKED, R06 NOT AUTHORIZED; RELEASE HOLD.


### 2026-12-06 KST — CI #353 — final offline code baseline and evidence-only stop

Primary R05: record the consolidated R01-R04 offline engineering review
and exact final standard CI; do not close the product exit. Owner has
explicitly requested the code baseline freeze and cessation of development
without actual evidence. Only this append to DEVELOPMENT.md is changed.
No new source, test, dependency, policy, workflow or historical evidence
changes, no new work IDs, no tag/release or main merge.

Exact frozen executable/source/test baseline:
- Repository mozzibara/youtube-ai-research, PR #31 OPEN / Draft,
  feature/wp1-research-batch; head 1c6733c9db92d48ebe6ac9cb725143c49f1c8d13.
  Tree 5de4d5fb49742a46d7a6ac6a21f43574be840f85; parent
  0287fa29b482ed9edb943bc390d24f3d229c354c (CI #352).
  Main unchanged 0b56dbec10c55c310e4e29cd357645af899c05ea.
- CI #353, run 47537148088, attempt 1, checkout
  c856e84f82815f7d34cfcd1c96218d03e0a1c023. All three jobs SUCCESS;
  final updated 2026-12-05 15:52:24 UTC (2026-12-06 00:52:24 KST).
  Windows 145727040493: 907/907 PASS, 0 skip, 877.462s.
  Ubuntu 145727040473: 897 PASS, 10 expected Windows-native skips,
  109.688s. Both zero failures/errors and 26/26 PairedOfflineTests.
  New operational-stop and unmatched-visual/table-conflict regressions,
  extended full-clip/authorization regression and existing production
  transaction/hard-fence regression PASS on both. No error/warning
  annotations found in the inspected logs.
- Audit 145727001125: PUBLIC_SNAPSHOT_PASS files=202 violations=0;
  FINAL_SCOPE_PASS changed=9 locked_policy=9aaa942c9814c50aa95c85e9dfd8474530ab762e.
  No policy change. Raw acceptance JSON SHA-256 independently recomputed
  from the exact logged ASCII preimages without reserialization; known
  answer checks for empty string and abc passed. Windows (21118 bytes):
  6ea8a7611c931b605940c53b738828c463b8d3eda30734e71c0afc7c3441dfa7
  Ubuntu (2470 bytes):
  e1fcd19ad8305ff904135b5ac4bce7658eae482b355899e66c824cde74e2765a
  Both matched logged digests, run/head/checkout/attempt, and
  required_platform_evidence_complete=true. Run artifact list empty;
  log-derived integrity evidence, not standalone artifact verification
  or external attestation. Windows required Native checks 9/9 true:
  anonymous_pipe, bounded_parent_handles, disposable_production_ledger,
  job_attribute_failure, job_lifecycle, journal_process_kill, native_faults,
  native_journal, native_success. Ubuntu journal_process_kill=true.
  Both model_requests=0, actual_transport=BLOCKED,
  LIVE_EXECUTION_AUTHORIZED=false, provider_usage=UNKNOWN, release=HOLD.

Disposition against FINAL_SCOPE.md:
- R01 CODE_BASELINE_FROZEN / ACTUAL_LOCAL_EVIDENCE_REQUIRED. Preserve
  selected Paddle stack and pins, native evidence and specialist
  projection. Actual selected-engine fixture outputs and required
  visual quality targets remain unaccepted. Prior still-corpus replay
  is development evidence, not independent representative acceptance.
- R02 CODE_BASELINE_FROZEN / ACTUAL_LOCAL_EVIDENCE_REQUIRED. Reuse
  existing fixture groups and evaluator. Actual three fixture groups,
  three authorized representative lecture/coding/math-data videos with
  independent human gold, >=600s local pause/resume/export and actual
  resource measurements, independent speech reference as applicable,
  and required per-type targets remain to be evidenced. No fabricated
  quality, missing denominator pass, or unsupported throughput claim.
- R03 CODE_BASELINE_FROZEN / ACTUAL_LOCAL_EVIDENCE_REQUIRED. Existing
  five-command local CLI, source/checkpoint/bundle/quality/exports and
  selected-engine binding retained. Actual local selected-engine E2E,
  honest missing speech or verified reuse, pause/resume and validated
  export remain to be accepted. Synthetic tests are not that evidence.
- R04 CODE_BASELINE_FROZEN / OFFLINE_CONTRACT_CI_VERIFIED /
  ACTUAL_BOUNDARY_UNVERIFIED. Existing bounded manual v2 contract,
  dormant production writer, activation/intent/receipt/dual-trace
  preservation and AV comparison retained. CI #353 verifies the four
  latest required scoring/stop corrections. No newly confirmed
  offline code defect in the consolidated review; not a proof of
  absence of all defects. Carbon High is the sole conditional candidate,
  not verified actual model; no automatic substitution. Independent
  distribution identity, cost/billing, effective containment and
  isolated session/media/prompt/transport/closure/settlement evidence
  remain blocked. Actual R06 paired comparison and owner route
  decision remain pending; no green fixture establishes provider trust.
- R05 OFFLINE_ENGINEERING_BASELINE_FROZEN / OFFLINE_PRODUCT_EXIT_BLOCKED.
  Exact code CI verified; actual R01-R03 evidence and R04 acceptance
  still required. Do not override offline_product_exit=BLOCKED.
  R06 NOT AUTHORIZED. Hard fence
  WP5_PAIRED_V2_ACTUAL_TRANSPORT_UNVERIFIED remains in effect.
  No final acceptance script is created or executed by this record.
  Subsequent local evidence collection requires exact authorized inputs
  and prepared environment; use existing CLI/evaluator, reuse sealed
  evidence, and never implicitly download/install/connect or dispatch.

Stop condition: no speculative recognition tuning, extra diagnostic
sweeps, infrastructure, alternate engine/route, duplicated tests or
additional product changes absent a concrete unmet existing exit
criterion supported by evidence. If actual acceptance reveals a
reproducible required failure, limit the correction to that criterion
and allowed paths, preserve historical bytes and obtain exact new CI
before re-freezing. Outside-fence changes require explicit owner approval.
This is a documented commit pin (not Git branch protection or a tag).
A documentation-only descendant and its CI are distinct from CI #353;
do not attribute #353 to that descendant or require a new code baseline
merely for this append. Previous historical freeze records remain intact.

No AGY/ACP launch or connection, actual submission, acquisition,
reservation, production runtime/ledger write, automatic retry/fallback,
model substitution, replay, main merge or release performed or approved.
Historical consumption retained; remaining authorized new slots 0,
provider internal requests UNKNOWN. RELEASE HOLD.


### 2026-12-07 — R01 owner-requested adapter-preserving local firewall candidate

- CI #354 (documentation-only freeze) completed success, run 47539761298
  attempt 1, head 700916f42388fbd93b370b812e8db6c759f8be2b, checkout
  d5380bad28f332a581aa186b70ae22e446cb444c. Windows 907/907, Ubuntu
  897 + 10 expected skips, independently matched exact ASCII log JSON
  hashes 01f1fb7e8df3b49e5e362ec61373a7b9d3aab98ffd8aaef730356ef91310049c
  (21118 bytes) and 70da4ef9e07521358864425043e0249749e098593db16b4a6626027aa5fa0920
  (2470 bytes). Public audit 202 files / 0 violations, scope changed=9.
- Actual operator preflight: exact CI #353 commit acquired, local HEAD
  unchanged; 83 code blobs verified, R01 V4 archive match, pinned Paddle
  asset hashes verified, PyAV 17.1.0/Pillow 12.3.0. Interrupted at explicit
  RUN LOCAL confirmation before isolation/fixture inference. No product
  defect or actual OCR result observed. Representative inputs absent.
- Owner specifically requests adapter-preserving firewall isolation and
  integrated runner. Primary R01 local execution prerequisite. Retain
  physical isolation as default. New versioned HOST_FIREWALL_DENY_ALL_SAMPLED_V1
  candidate requires explicitly selected token and whole-host inbound and
  outbound blocks on all profiles, independently observed in ActiveStore;
  verify enabled profiles, running BFE/MpsSvc, enforcement and all scope
  filters, reject authenticated bypass. No app-path-only rule or flag
  bypass, no automatic fallback, no change to existing physical identity.
  Browser/other host network connectivity is NOT preserved by this mode.
  No claim of continuous WFP/packet attestation or malicious-code sandbox.
  Actual Windows policy enforcement and operator review required; stop if
  policy inspection fails. New job identity distinct; existing sealed
  physical bundles remain readable, incomplete jobs cannot switch modes.
  The selected-worker, parent, pre-inference and resume checks share the
  same gate. Only explicit operator wrapper may create/remove exact
  temporary rules; product code is read-only for firewall. No host
  adapter/profile changes. No AGY/ACP, download/install, model submission,
  reservation, production write or release. New exact standard CI pending;
  no final authorized user execution script until verified. R05 BLOCKED.


### 2026-12-07 — CI #355 — verified firewall candidate and final local operator runner

- Primary R01 (local execution prerequisite), R05 exact regression evidence.
  New executable/test baseline 0457ba4fa7a801e1ce72ba70b25bdc30ec23f887,
  tree 6af905314921ac9439fc536383281cdc0244e59a, preserves historical
  CI #353 physical-isolation evidence. CI #355 run 47726279963 attempt 1,
  checkout 1abbcfa7dced7db780f3fe007309f439a3644a22, all three jobs
  SUCCESS; final updated 2026-12-07 01:14:20 UTC / 10:14:20 KST.
  Windows job 146325225960: 909/909 PASS, 0 skipped, 668.429s.
  Ubuntu job 146325225938: 899 PASS, 10 expected Windows-native skips,
  200.751s. Both zero failures/errors, 26/26 PairedOfflineTests and
  both PaddleFirewallContractTests PASS (token not a bypass; legacy and
  versioned firewall identity). No CI error/warning annotations observed.
  Audit job 146325182857: PUBLIC_SNAPSHOT_PASS files=202 violations=0;
  FINAL_SCOPE_PASS changed=13 locked_policy=9aaa942c9814c50aa95c85e9dfd8474530ab762e.
  PR #31 open/draft; main unchanged 0b56dbec10c55c310e4e29cd357645af899c05ea.
- Independently recomputed SHA-256 from the unique exact logged ASCII
  acceptance JSON (no reserialization, empty/abc known-answer tests).
  Windows 21118 bytes:
  4778c0850e01150f8b2c0fa391ac977a97146c1c4fe739fcfb73cd200dfc577a
  Ubuntu 2470 bytes:
  33fc4f8bc8fbff914354aabbca8d9dffb31dbfadb4facf6d465bbc0a602158b9
  Both match the recorded digests and run/head/checkout/attempt.
  required_platform_evidence_complete=true on both. Windows nine
  required Native checks true; Ubuntu journal_process_kill=true.
  model_requests=0, LIVE_EXECUTION_AUTHORIZED=false,
  actual_transport=BLOCKED, provider_usage=UNKNOWN, release=HOLD.
  No standalone run artifacts. Log integrity, not external attestation.
  No reproduced CI regression or additional product modification.
- Final operator artifact ytr-local-acceptance-ci355.py (delivered outside
  the repository, not a new product path), 37902 bytes, SHA-256
  9af2abb5fa4c03703e0a72a56aa9a1a984bc4e61a4d8ea758c5326d59a3470ee.
  Binds exact CI #355 code/tree and verified CI metadata; prior document
  pin remains historical. Candidate digest independently matched before
  finalization. Existing CLI, fixture generation, evaluator, sealed
  local jobs and optional archived speech remain reused. No implicit
  fetch, download, install, AGY/ACP or production dispatch. If exact
  code is absent, stop; only separately permitted source synchronization
  outside the runner may supply the missing Git objects.
- Runner supports --run --isolation physical (default; RUN LOCAL)
  and --run --isolation firewall (RUN FIREWALL, local console and
  non-elevated OCR; explicit UAC for rule management). Firewall mode
  uses two uniquely named whole-host persistent-store deny rules for
  the duration of the run, not program-only blocks. Host network access
  may stop; adapters and pre-existing profile settings stay unchanged.
  Product's read-only sampled ActiveStore validation remains mandatory.
  No automatic mode fallback or policy bypass. Only exact owned rules
  removed after normal completion or confirmed no workload begun;
  ambiguity retains rules and receipt for explicit recovery after ALL
  owned workers stop. Unresolved receipt blocks either mode in the
  same work root; failed cleanup reports STOPPED_OR_BLOCKED.
  Recovery: --cleanup-firewall TOKEN --work <same private work root>,
  exact receipt and operator confirmation, verified removal only.
  Do not run through remote access; persistent rules can survive crash
  or reboot. Not a continuous packet, WFP, or adversarial containment
  attestation; actual Windows policy/API compatibility and rule cleanup
  remain to be observed. No outbound connectivity probe is authorized.
- Final runner focused offline checks 16/16 PASS (1.599s), Python 3.12
  grammar/compile checked on available Python 3.13.5, actual disposable
  local Git archive/tree/blob checks, synthetic CI and UAC/error
  conditions, token validation, exact rule creation/removal script
  scope, immutable receipts, inherited-mode rejection, recovery guards
  and non-Windows fail-closed CLI. PowerShell rule semantics and actual
  UAC/Windows policy enforcement NOT tested in this environment.
  This is the final script for a guarded operator acceptance attempt,
  not a claim of actual firewall acceptance or product readiness.
- Previous CI #353 operator preflight passed source acquisition/83
  blobs, R01 archive and pinned Paddle hashes; interrupted at explicit
  confirmation without fixture inference. Recheck exact new code and
  assets before use, reuse existing prepared environment, no new
  dependencies/weights/media. Missing representative inputs and
  independent gold remain blockers. Actual R01-R03 evidence and
  semantic review, R04 boundary and owner decision, R05 acceptance
  remain outstanding. Hard fence WP5_PAIRED_V2_ACTUAL_TRANSPORT_UNVERIFIED
  unchanged; R06 NOT AUTHORIZED, new authorized submissions/reservations
  0, provider internal requests UNKNOWN. No main merge or release.
  Freeze the CI #355 executable baseline against speculative changes;
  documentation-only descendant CI is distinct and does not change that
  verified code pin. RELEASE HOLD.


### 2026-12-07 — R01 actual firewall preflight failure: progress stream isolation

- Exact CI #355 operator run returned STOPPED_OR_BLOCKED before fixture
  inference. Return JSON 3242 bytes, SHA-256
  df650045882673de99203ee70d15dd30276738175c25049dc05399b247b6d6f4.
  Exact code/tree/83 blobs, R01 archive and pinned Paddle assets verified.
  AV_PADDLE_FIREWALL_UNVERIFIED; rules created, cleanup REMOVED_VERIFIED
  with removal receipt confirmed by operator. No results, no OCR started,
  no AGY/ACP or submission/reservation. Representative inputs absent.
- Bounded read-only follow-up returned READ_ACCESS_BLOCKED_NO_RULES_CREATED.
  JSON 516 bytes, SHA-256
  61aafb013d0ba1174dcafed3ab0c47464a17c7a9a9d616fb18a1dfec3103d6dc.
  Exit 0, stdout 16 bytes, stderr 4073 bytes, classified
  UNEXPECTED_POWERSHELL_OUTPUT. No rules created, no network probes,
  no OCR. The expected success marker READ_ACCESS_OK plus CRLF is
  16 bytes; actual stdout/stderr contents were not retained. Permission
  denial and exact gate rejection predicate are NOT established.
- Windows PowerShell may serialize progress records into redirected
  stderr (see Microsoft Learn about_Preference_Variables, PowerShell 5.1).
  Minimal correction to the failing R01 prerequisite: set
  ProgressPreference=SilentlyContinue before the first query, retain
  ErrorActionPreference=Stop, exact success marker, zero exit, empty
  stderr and all effective policy predicates. No XML/diagnostic text
  allowlist, no stderr discard, no privilege elevation of OCR. Distinct
  fixed error codes for exit, marker, stderr, timeout and launch failure
  allow the next actual operator attempt to distinguish the outcomes
  without leaking raw policy/host data. Existing firewall identity and
  physical mode unchanged. Extend existing mock regression to prove
  progress setting is applied before querying and all remaining stderr,
  including CLIXML, still fails closed. Progress is a plausible cause,
  not an independently proven description of the 4073 observed bytes;
  actual Windows policy gate remains unverified.
- Only av_specialist.py, test_av_specialist.py and this append changed.
  New full CI required before a revised operator runner is pinned.
  Prior removed-rule receipt preserved; no additional user execution,
  install, download, actual firewall mutation, AGY/ACP operation or
  release by this record. R05 BLOCKED, R06 NOT AUTHORIZED, RELEASE HOLD.


### 2026-12-07 — CI #357 — verified R01 progress-stream correction

- Primary R01 local execution prerequisite; R05 exact offline regression
  evidence only. PR #31 OPEN/DRAFT, development head
  33d26e5ba081acd620b2e538615079509f454835, main unchanged
  0b56dbec10c55c310e4e29cd357645af899c05ea. CI #357 run
  47772669469 attempt 1, actual checkout
  295f45c4bca85835b0fd482378171cadf39dd1da. All three jobs SUCCESS.
  CI #356 documentation-only run 47733943228 also reports SUCCESS
  (workflow metadata only for that run).
- Windows job 146472599063: 909/909 PASS, 698.461s, no skips.
  Ubuntu job 146472599097: 899 PASS + 10 expected Windows-only
  native API/file-handle skips, 198.228s. Zero failures/errors.
  Both PaddleFirewallContractTests (2/2) and PairedOfflineTests
  (26/26) individually PASS on each platform. All workflow steps
  successful or expected OS-specific skips. No error/warning annotations
  found in the retrieved job logs (not a separate annotation API audit).
  Audit job 146472515003: PUBLIC_SNAPSHOT_PASS files=202 violations=0;
  FINAL_SCOPE_PASS changed=13 locked_policy=9aaa942c9814c50aa95c85e9dfd8474530ab762e.
- Independent SHA-256 calculation of unique exact ASCII log JSON,
  no reserialization, empty and abc known-answer tests PASS:
  Windows 21118 bytes:
  76aa3a7cacd739134dbd99ecdce97b557039d22524e408243b67bf5782429d23
  Ubuntu 2470 bytes:
  6eb5ebf03083067e6cc5ce7dd7161b949d95d3f48ff1f9ccd1677aa09fb4e93d
  Both match logged digests; run/head/checkout/attempt also match.
  Windows all nine required Native checks true; Ubuntu journal_process_kill
  true; required_platform_evidence_complete=true on both.
  model_requests=0, LIVE_EXECUTION_AUTHORIZED=false,
  actual_transport=BLOCKED, provider_usage=UNKNOWN, RELEASE_READY=false,
  release=HOLD. Structural CI evidence, not external attestation.
- Review of actual correction diff confirms progress suppression before
  first query; all policy predicates retained, strict exit/marker/stderr
  checks and distinct exit/marker/stderr/timeout/launch failure codes.
  No reproduced CI regression requiring more product changes.
  Freeze the CI #357 executable/test baseline; this append is documentary.
  Do not infer actual firewall success from mock tests or green CI.
  Prior Windows return reports remain preserved; searchable copies located,
  but raw-byte materialization unavailable for independent historical hash
  verification. Prior cleanup REMOVED_VERIFIED is historical evidence.
  Exact stderr contents remain unknown; progress cause LIKELY_NOT_PROVEN.
- Next operator runner must reuse the exact CI #355 script (37902 bytes,
  SHA-256 9af2abb5fa4c03703e0a72a56aa9a1a984bc4e61a4d8ea758c5326d59a3470ee).
  Its original bytes were not retrievable from available project/library
  search or runtime; do not reconstruct the firewall/receipt contract
  from descriptions or the older CI #353 runner. No CI #357 runner
  finalized or delivered by this record. Obtain the original operator
  script, verify its digest, update only needed pins and progress/error
  handling, run focused offline checks before a single guarded local run.
  Reuse existing assets and media; no new downloads/installation.
- R01-R03 actual fixture/representative quality, independent gold and
  long pause/resume/export evidence remain outstanding. R04 actual
  boundary unverified, R05 BLOCKED, R06 NOT AUTHORIZED. No actual AGY/ACP
  launch, submission, reservation, production activation, model fallback,
  retry, replay, main merge or release. New authorized submissions and
  reservations 0; provider internal requests UNKNOWN. RELEASE HOLD.


### 2026-12-07 — R01 CI #357 actual operator gate rejection and bounded observation

- Exact CI #355 runner recovered from operator attachment: 37902 bytes,
  SHA-256 9af2abb5fa4c03703e0a72a56aa9a1a984bc4e61a4d8ea758c5326d59a3470ee.
  CI #357 runner delivered (42361 bytes, SHA-256
  894d0428e883bb257b2f35225bf27de3db22022a6bb446391074edc95c4d2f09).
  Prior missing-source blocker superseded. Exact executable pin remains
  33d26e5ba081acd620b2e538615079509f454835. Operator reports matching tree
  78c770d96cd176bcc37ad7f59b22209b56c1063f and 83 verified blobs.
  Documentation-only CI #358 run 47777632001 completed SUCCESS; Windows,
  Ubuntu and public audit job conclusions success (metadata only).
- Actual operator return JSON 4258 bytes, SHA-256
  df15fe207370f5cbc673d3c8cc026d2b710da18e5e0f4cd3f7d05d781ee7fee4.
  R01 ZIP, pinned Paddle assets, existing PyAV/Pillow/FFmpeg prerequisites
  verified as reported. Standard-user read-access preflight PASS:
  exit 0, stdout 16 bytes, stderr 0 bytes. This is not isolation evidence.
  Product gate failed at PRODUCT_FIREWALL_GATE with
  AV_PADDLE_FIREWALL_UNVERIFIED_EXIT, workload_started=false, results={},
  firewall_policy_active_sampled=false, cleanup REMOVED_VERIFIED.
  No inference, actual AGY launch, new model request/reservation/submission.
  No continuous packet attestation. Numeric original gate exit and
  specific rejected predicate or query exception not retained; root cause
  remains UNDETERMINED. Do not assume permission denial, enforcement enum
  mismatch, or progress-stream output as the new failure cause.
- Two historical repository cache candidates located, neither validated
  nor authorized as product Runtime. No representative groups/Gold supplied.
  Historical repo remains forbidden as a direct Runtime; no copy,
  acquisition or independent reference fabrication by this record.
- Operator runner-only revision ytr-local-acceptance-ci357-v2.py:
  52814 bytes, SHA-256
  187decc37aa1d9c427355752d86eaa86df7c85ff5cd37850c0d5434465ae3e0c.
  Retains exact product code/tree/CI, old private root, original gate and
  receipt lifecycle. On the initial product EXIT failure only, observes
  one separate read-only diagnostic sample while the owned rules remain
  present, then rethrows the original failure and follows existing cleanup.
  Diagnostic source extracted from the verified av_specialist.py Git blob
  2eabb2db803424f1e5d34308304b4ed0121a0e8d; strict source/anchor checks;
  first rejection or exception stage, direction, allowlisted value category,
  exit and stream lengths only. No raw policy/host data, connectivity probe,
  gate override or retry of product execution; a later diagnostic PASS
  cannot authorize OCR. If the original gate passes, existing fixture and
  evaluation path remains in use. Actual Windows semantics not validated.
  Python 3.12 grammar and compile checked on Python 3.13.5; literal copied
  from the retrieved gate tested with a test-only fixture blob pin; source
  mismatch rejection, ten mocked response/transport cases, prior function
  AST preservation (except main) PASS. No actual PowerShell, UAC, network
  or OCR execution in authoring environment.
- Preserve CI #357 executable baseline, strict firewall predicates and
  all existing hard fences. Root cause must be established before any
  product predicate correction. R01-R03 actual quality and independent
  representative Gold pending, R04 boundary unverified, R05 BLOCKED,
  R06 NOT AUTHORIZED. New authorized submissions/reservations 0; provider
  internal requests UNKNOWN; RELEASE HOLD. No main merge or release.


### 2026-12-07 — R01 owner-approved connected local pinned-model default

- CI #359 run 47782366867 reports completed SUCCESS (workflow metadata).
  CI #357 v2 actual diagnostic identified RULE_ENFORCEMENT_COUNT,
  Inbound, MULTIPLE, exit 2, empty stderr; sampled policy rejected,
  no OCR started, cleanup REMOVED_VERIFIED. Actual array values unknown.
  The remaining firewall diagnostic/compatibility work is now outside
  mandatory R01-R05 by explicit owner approval; no predicate relaxation
  or claim of actual firewall acceptance. Prior reports remain valid.
- Owner explicitly approved default LOCAL_PINNED_MODELS_V1, host network
  connected, no UAC or host adapter/firewall changes. Amend locked scope
  narrowly using the existing policy-transition mechanism and unchanged
  path allowlist. Local pinned assets, dependencies, model-directory
  guards, private caches, no download/fallback/remote dispatch unchanged.
  Connected mode cannot attest zero external traffic; no isolation claim.
- Three distinct policy identities remain valid for immutable job and
  bundle verification. New jobs default local; unfinished old jobs need
  original explicit policy. Invalid/conflicting policy/token fails closed;
  legacy valid token selects strict firewall mode. No auto fallback.
  Selected job execution checks policy/gate before started receipt.
  CLI preview records selected policy. Existing strict gate bodies
  retained. Tests exercise default/no PowerShell, explicit physical,
  token conflict/unknown, strict firewall failure, distinct job identity,
  resume mismatch and cross-policy sealed verification.
- Standard full Windows/Ubuntu CI required before pinning a revised
  operator runner or claiming engineering regression pass. No actual
  inference, AGY/ACP connection, acquisition, package/model installation,
  production write/reservation/submission or release by this change.
  R01-R03 actual applicable quality and independent Gold pending,
  R04 actual boundary unverified, R05 BLOCKED, R06 NOT AUTHORIZED.
  New model submissions and reservations 0, provider usage UNKNOWN.
  RELEASE HOLD.


### 2026-12-07 — CI #360 verified connected-local baseline and operator runner

- Exact executable head be1072be80bbcac2b725eb7e93b0a9292d87eb95,
  independently retrieved Git tree 67bbb8ac99635a3b080cea2b293893e2ed3a7980,
  83 ytresearch blobs, no truncated tree. Scope policy pin
  52b4e134771a41e8bcd95acd9cef7efe34fb4f48. PR #31 OPEN/DRAFT, main
  0b56dbec10c55c310e4e29cd357645af899c05ea unchanged.
- CI #360 run 47784898100 attempt 1, actual checkout
  47d507b5997665c43570a910caebad435721cc70, all three jobs SUCCESS.
  Windows job 146512635887: 910/910 PASS, 798.951s, zero skips/errors/failures.
  Ubuntu job 146512635913: 900 PASS + 10 expected Windows-only skips,
  160.199s, zero errors/failures. Both platforms individually pass all
  3 PaddleFirewallContractTests, 4 SelectedIntegrationTests and
  26 PairedOfflineTests. All existing preflight steps PASS or expected
  OS-specific installation skip. Audit job 146512555285:
  PUBLIC_SNAPSHOT_PASS files=202 violations=0;
  FINAL_SCOPE_PASS changed=8 locked_policy=52b4e134771a41e8bcd95acd9cef7efe34fb4f48.
  No logged error/warning annotation markers in retrieved logs;
  not a separate annotation API audit.
- Unique exact ASCII Acceptance JSON extracted directly, no
  reserialization, independent SHA-256 with empty/abc known-answer tests:
  Windows 21118 bytes
  e24510743e9114a2c3c41dcc7edf8970a4c0e0e9e164d1eddb521bfd9f05247d
  Ubuntu 2470 bytes
  6594e52b907e480c03ab2cd5cc2f48ada2825ff57f0108f0aaefb5ae1a7ead26
  Both match logged digests, exact head/checkout/run/attempt, unit suite
  counts and required_platform_evidence_complete=true. Nine Windows
  native checks and one Ubuntu journal_process_kill true. Model requests
  0, LIVE_EXECUTION_AUTHORIZED=false, actual_transport BLOCKED,
  provider_usage UNKNOWN, RELEASE_READY=false, release HOLD.
  Structural evidence only. No reproduced regression to fix.
- Actual CI #357 v2 return JSON independently rehashed: 4592 bytes,
  SHA-256 8a891672bcb89db65109fdc7c8684b7a6bbf305c9b43d1c2fb10267cc71c53f3.
  Inbound RULE_ENFORCEMENT_COUNT/MULTIPLE in second sample, exit 2,
  stderr 0, workload_started=false, cleanup REMOVED_VERIFIED. Array
  values unknown. Firewall diagnostic v3 unnecessary under owner policy;
  optional firewall compatibility remains unresolved and is not accepted.
- Connected-local operator runner ytr-local-acceptance-ci360.py:
  32632 bytes, SHA-256
  19536ab8fe2af7fa49d5f013444634bc4ff514881a0c130885b6acc9535bfda6.
  Derived from exact CI #357 runner (42361 bytes, SHA-256
  894d0428e883bb257b2f35225bf27de3db22022a6bb446391074edc95c4d2f09).
  Twenty unchanged function ASTs; only main/job_run revised, six
  firewall mutation/query/cleanup helper functions removed, two local
  policy/history validation functions added. No isolation/cleanup
  argument, UAC, adapter change, network probe, firewall diagnostics
  or rule mutation; existing fixed private YTR-local-355 root and lock
  retained. Read-only paired owner/removal receipt check stops on
  unresolved/malformed history; no current firewall-state assertion.
  Explicit RUN LOCAL consent, standard user, exact pinned Git archive,
  existing R01 ZIP and full Paddle asset verification, no inherited
  isolation selection or automatic fallback. New jobs and bundle must
  carry LOCAL_PINNED_MODELS_V1; historical verified reuse retains
  original policy. Actual absence of library traffic UNVERIFIED.
  Existing optional reviewed representative input config, fixture
  generation/reuse, quality evaluation, pause/resume/export and private
  return-summary contract retained. No automatic acquisition or Gold.
- Runner focused checks 23/23 PASS (2.495s); Python 3.12 grammar and
  compile checked on Python 3.13.5; real disposable local Git archive
  and exact blob verification, historical receipt cases, policy conflict,
  non-Windows rejection, mock Windows control-flow success, failure,
  interruption, consent, administrator, missing source and recovery
  blocks. Actual Windows execution and Paddle inference not performed
  in authoring environment. Exit 2 on collected evidence intentionally
  retains review required. Return only private return-summary.json;
  prior existing code checkout is not changed. Fetch exact new code
  objects only if absent, separately from runner; no installs/downloads
  of packages, model assets or media.
- Freeze executable CI #360 baseline. Documentary descendant does not
  change verified executable pin. R01 actual fixtures and per-type
  targets, R02 independent representative Gold and >=600s evidence,
  R03 actual bundle/pause/resume/export, R04 actual boundary remain
  outstanding. R05 BLOCKED, R06 NOT AUTHORIZED. No AGY/ACP launch,
  external AI dispatch, production write/reservation, retry, replay,
  main merge or release. Authorized new submissions/reservations 0,
  provider internal requests UNKNOWN; RELEASE HOLD.


### 2026-12-08 — R01 connected-local historical receipt classifier correction

- CI #361 documentation-only run 47829529513 completed SUCCESS
  (workflow metadata only). Executable baseline remains verified CI #360
  be1072be80bbcac2b725eb7e93b0a9292d87eb95. User fetched exact objects,
  verified runner SHA and tree, preserved existing local checkout.
  First invocation stopped OPERATOR_NOT_APPROVED, no work started.
  Subsequent RUN LOCAL approval accepted; actual return JSON 4113 bytes,
  SHA-256 f34c337c095c3e1d61533fb4be48cb538f31fb0d32f27978c06926d8ad8c1803
  independently computed from attached bytes. 83 blobs and prepared
  assets verified as reported; LOCAL_PINNED_MODELS_V1 identity correct.
  HISTORICAL_RECEIPT_CHECK rejected HISTORICAL_RECEIPT_NAME_INVALID,
  workload_started=false, results={}, no network adapter/firewall change,
  host diagnostics, AGY launch or new model requests.
- Runner defect: firewall-*.json glob also captures the historical
  read-only failure-check report namespace. Reproduced original rejection
  in a disposable directory using the previously recorded
  firewall-failure-check-<12 lowercase hex>.json naming format and
  synthetic paired receipts. Actual offending filename was not recorded
  in the latest report; this explains a concrete false-rejection path,
  not proof of the exact local directory contents.
- Corrected runner ytr-local-acceptance-ci360-v2.py, 33145 bytes,
  SHA-256 69477e98f527a42dd3c2f51c30d86f9369c80fbfacfedce0331084b4545558b3.
  Classify only the exact diagnostic namespace as non-receipt regular
  files, still reject links and malformed/unknown names. Diagnostic
  content cannot satisfy either ownership/removal pairing side.
  Report non_receipt_diagnostic_count; no host query or file mutation.
  Owner/removal schema and token pairing checks unchanged, unresolved
  pairs still block. Exact CI pins, fixed work root, consent, assets,
  existing fixture and quality contracts unchanged.
  Focused tests 15/15 PASS (0.020s), Python 3.12 grammar and compile
  PASS on authoring Python; 22 other function ASTs unchanged. Only
  receipt classifier and main report schema changed. Actual Windows
  execution not tested in authoring environment. No product code change,
  no new full product regression needed solely for this runner revision.
  Do not delete or rename old diagnostic reports or receipts.
- Reuse already fetched Git objects and prepared assets for the next
  authorized connected-local run. No new downloads, installations,
  isolation, actual AGY/ACP, production writes/reservations/submissions,
  retry of consumed AGY slots or release. Representative groups/Gold
  absent; R01-R03 actual quality still pending, R04 actual boundary
  unverified, R05 BLOCKED, R06 NOT AUTHORIZED. RELEASE HOLD.


### 2026-12-08 — R01 actual connected-local lecture failure and evidence preservation

- CI #362 documentation-only run 47954497275 completed SUCCESS
  (workflow metadata, not independently rehashed). Executable pin
  remains CI #360 be1072be80bbcac2b725eb7e93b0a9292d87eb95.
- Actual v2 return-summary JSON 4334 bytes, SHA-256
  4f10509ced96c42e000c9dc703455dd47241700b42dfe5126d52d1550ae77e23
  from attached bytes. Actual historical receipt classifier PASS:
  3 owner / 3 removal / 1 non-receipt diagnostic, no current firewall
  query, local policy verified. Workload started, fixture-lecture
  FIXTURE_EXECUTION stopped with generic Stop, no completed results.
- Subsequent owner read-only console evidence for the existing run:
  CLI returncode 1, status BLOCKED, failure_code ValueError, elapsed
  67.563s, stdout 129 bytes, stderr 0, pause_requested=false.
  Matching local job
  8a49dbe52443ed8e853df8171086cb4d707b292f2901b13ffe613499f2be1214
  started=true, scan.json present, 9 checkpoints, 0 OCR JSON files,
  visual.json and manifest.json absent. This proves observed scan
  completion and no persisted OCR result, not successful inference or
  a particular worker failure. Do not reset the job or redo the scan.
- Source review: av_cli.dispatch catches exceptions and
  research_batch.public_error_code returns generic ValueError for
  product ValueError; runner Stop(ValueError) loses the class again.
  PaddleWorker.close cleans temporary exchange including worker.log.
  Underlying exception is unknown; no speculative model/product fix.
- Runner-only correction ytr-local-acceptance-ci360-v3.py, 40245 bytes,
  SHA-256 5ab757c3a918ffa9e457307afee92fb2d3fdb8abebdbbb8f88986852cbcb9c43.
  Preserve original CLI result and explicit generic error class;
  observe original public_error_code and PaddleWorker.close in
  the archived child CLI without changing its return, exception,
  inference or cleanup behavior. Observation is best effort, not
  product acceptance. Only exact AV codes found in verified source,
  allowed exception classes, product module/function/line and bounded
  worker state/log metadata enter failure summary; retain up to 64 KiB
  raw worker tail privately if available before cleanup, never upload
  it automatically. Successful execution emits no failure diagnostic.
  Preserve existing scan/checkpoints and compare preexisting hashes
  around resume; no automatic retry of failed work. Explicit RUN LOCAL
  remains required. No product source alteration. Seven focused tests
  PASS (4.250s): actual subprocess using synthetic fake CLI/worker,
  generic/worker/projection error, success, bounded tail, code and
  function preservation; Python 3.12 grammar/compile checked. Twenty
  unchanged function ASTs; four modified, one added. No actual Windows
  or Paddle inference tested during runner authoring.
- Next local invocation resumes existing exact job via original
  extract-resume contract and returns summary including safe observation
  if failure recurs. Prior execution/receipts retained; no model or
  dependency installation, network isolation, AGY/ACP launch, provider
  request, reservation, production write or release. R01 actual OCR
  and quality pending; R02 representative Gold/long run missing;
  R03 actual bundle pending; R04 actual boundary unverified;
  R05 BLOCKED, R06 NOT AUTHORIZED. RELEASE HOLD.


### 2026-12-08 — R01 correct version-specific Paddle model initialization lifecycle

Primary R01; actual fixture-lecture blocked before first OCR persistence.
Minimum allowed files: av_specialist.py, test_av_specialist.py and this
append-only record. Scope lock, CI wiring and asset/engine identity
unchanged. CI #363 documentation-only run 47999611565 completed SUCCESS
(metadata only); previous executable baseline CI #360 remains verified.

- Actual v3 return-summary: 6089 bytes SHA-256
  99197717c1ab743206c0f1b6f042e88b30846f70c90a39545f31eb163580816f.
  Existing scan SHA-256
  2efc826d057b564ba1c25e7adf97215c5b7141e24771c360b4f97f4a7c4676c9
  and all 9 preexisting checkpoints reported preserved. Elapsed 47.109s,
  CLI exit 1 ValueError, parent AV_PADDLE_WORKER_STOPPED during __enter__,
  worker log observed AV_PADDLE_LOADED_MODELS, exit 1, READY absent,
  zero parent frame requests. Full private tail 2972 bytes SHA-256
  bf768289ff270b88427c38d15612cb5a56e8aa23854072a3056ad99f3ebf6210
  remains on operator PC; creation-name counts not directly acquired.
- Recovered exact embedded Python source from historical V4 PowerShell
  script text in Library (decoded 15197 bytes); same PPStructureV3
  constructor and pinned guarded model creation. V4 checks chart skip
  immediately but records loaded models in finally after warm-up and
  12 frame predictions. Prior independently verified V4 report records
  11 distinct models / 13 creation entries, not the constructor-time set.
  Original ZIP located but raw-byte access unavailable this turn.
- Version-matched vendor source PaddleX v3.3.12
  paddlex/inference/pipelines/table_recognition/pipeline_v2.py lines
  150-153 sets table_orientation_classify_model=None; lines 1159-1165
  creates it inside predict, and 1207-1217 may lazily create a duplicate
  OCR pipeline. Layout parsing pipeline_v2.py lines 1185-1206 calls
  table recognition with orientation flag forwarded; result key
  table_res_list at 1302. PaddleOCR v3.3.2 PPStructureV3 predict defaults
  to use_table_orientation_classify=True. The product's constructor-time
  equality of all 11 is incompatible with this lifecycle; it rejects a
  valid 10-eager-model startup. Actual per-name creation log unavailable,
  so additional runtime mismatch is not ruled out.
- Fix: require all ten eager models and allow only the single known
  deferred PP-LCNet_x1_0_doc_ori before READY; require all eleven when
  a frame produces table results before sealing raw output. Explicitly
  retain table orientation=True. Deferred model creation is restricted
  to _TableRecognitionPipelineV2; exact local paths, approved model set,
  no genai config, fallback rejection, reparse validation and full
  before/after asset hash checks preserved. Duplicate approved OCR
  constructors remain valid. No extra warm-up or model acquisition.
  No change to projection schema, immutable Job Identity, network
  policy, asset hashes, existing scan or checkpoint contract.
- Added four worker-lifecycle regression tests (ten synthetic cases):
  lecture without unused orientation, second-frame table with all 11
  and 13 constructor calls, missing eager/chart/lazy model rejection,
  wrong owner/path, remote config, unknown model and fallback rejection.
  In a local Python harness containing the corrected worker source,
  mocked prepared-asset/environment and vendor modules, 4/4 tests passed
  (0.057s). Standard Windows/Ubuntu full CI required for exact committed
  code. Actual Windows Paddle inference not performed in this turn.
  No relaxation of quality threshold or requirement to demonstrate
  actual table recognition, and no claim of current real model loading.
- Preserve the existing Lecture job and nine checkpoints; use only
  exact newly verified code after CI and explicit operator approval.
  R01-R03 actual quality pending, representative groups/Gold missing;
  R04 actual boundary unverified; R05 BLOCKED; R06 NOT AUTHORIZED.
  AGY/ACP launches, external AI dispatch, downloads, installation,
  production reservation/submission all zero. RELEASE HOLD.


### 2026-12-08 — R01 CI #364 committed test syntax correction

- Exact CI #364 run 48002480824, head
  994c93eb02b3bd7ea49f7b9c94d69dfaf9cb8693, merge checkout
  87130e5743907cd99774e6790c1cf27e2f3d1af9, completed FAILURE.
  Windows job 147260757576 and Ubuntu job 147260757578 both fail
  Compile source and tests: tests/test_av_specialist.py line 308,
  SyntaxError: unterminated string literal. Unit suite, all preflights,
  and safe Acceptance summary skipped. No new test counts or
  Acceptance hash exist for this failed run. Audit job 147260701803
  SUCCESS: PUBLIC_SNAPSHOT_PASS files=202 violations=0;
  FINAL_SCOPE_PASS changed=8 locked_policy=52b4e134771a41e8bcd95acd9cef7efe34fb4f48.
- The committed added test class contained a broken regex assertion
  across lines 308-309, unlike the separately tested local harness.
  Reproduced that exact syntax failure in the extracted class.
  Fix only the two broken lines: assertRaises(ValueError) followed by
  exact exception-message equality. This retains error-class and
  exact-code assertions without regex replacement ambiguity.
  Existing test scenarios, production av_specialist.py, pinned assets,
  scope policy and workflow untouched. Use literal split/join for the
  single exact edit, not replacement-string interpolation.
- Corrected added class (6383 ASCII bytes, FNV-1a 74ef2503) and
  unchanged worker excerpt (5828 ASCII bytes, FNV-1a 1e4d469b)
  matched the local focused harness's corresponding source fragments
  after trimming trailing whitespace and adding LF (worker excerpt
  excludes the initial def validate_paddle_loaded token). Python 3.12
  grammar parse and compile passed on local Python 3.13.5 for the
  harness files; all four lifecycle tests / ten subcases passed in
  0.046s. This is a focused synthetic test, not full repository
  compilation or real Paddle/Windows verification. FNV comparison
  is a non-cryptographic consistency check, not acceptance evidence.
  Full exact-commit Windows/Ubuntu CI still required.
- CI #360 remains last independently verified executable baseline.
  CI #364 is not usable as a new baseline. Preserve the existing
  Lecture scan and nine checkpoints. No operator rerun before a
  successful new CI baseline and revised runner; no AGY/ACP launch,
  model requests, new reservation, download of weights/dependencies,
  production modification, merge or release. R01-R03 actual quality
  pending, R04 actual boundary unverified, R05 BLOCKED,
  R06 NOT AUTHORIZED. RELEASE HOLD.


### 2026-12-08 — R01 CI #365 verified deferred-model lifecycle baseline

- Exact executable head 23a81fb8217a9c6b9894c44c361de7aa2e042bf2,
  Git tree 395addad1aff8dc57975ffe6d8b184ba3dd8f68b, 83 ytresearch
  blobs, untruncated tree. Product av_specialist.py blob
  4d21801660b33ea33b7d524ce214e729e2632e65 unchanged from R01 fix.
  Scope pin 52b4e134771a41e8bcd95acd9cef7efe34fb4f48 unchanged.
  PR #31 OPEN/DRAFT; main 0b56dbec10c55c310e4e29cd357645af899c05ea.
- CI #365 run 48003168737 attempt 1, actual merge checkout
  3665822a28b1e37e7dfe4119966d7cdcf2b9ff31, all three jobs SUCCESS.
  Windows job 147262996122: 914/914 PASS, 885.087s, zero skips,
  failures or errors. Ubuntu job 147262995921: 904 PASS + 10
  expected platform skips, 124.461s, zero failures/errors.
  Both platforms PASS all four PaddleLoadingLifecycleTests,
  three PaddleFirewallContractTests, four SelectedIntegrationTests
  and 26 PairedOfflineTests. Compilation and all existing WP4/WP5
  preflights PASS. CI #364 syntax regression resolved. Audit job
  147262943343: PUBLIC_SNAPSHOT_PASS files=202 violations=0;
  FINAL_SCOPE_PASS changed=8 locked_policy=52b4e134771a41e8bcd95acd9cef7efe34fb4f48.
  No error/warning annotation markers in retrieved logs; not a
  separate annotation API audit.
- Unique exact ASCII WP5_OFFLINE_ACCEPTANCE JSON independently
  SHA-256 hashed without reserialization (empty and abc known-answer
  tests passed). Windows 21118 bytes:
  f7b72cfa73ef23e2cdb2f49ce02271d50811799a88c4ff4b69206ad3edb9ac9b
  Ubuntu 2470 bytes:
  ec1792a6a35c72741ff2ab2a0894a6cc1d119a995fdaba0213c2ce8040ca2ae6
  Both match logged digests, run/attempt/head/checkout, unit counts,
  required_platform_evidence_complete=true. Windows nine required
  native checks true; Ubuntu journal_process_kill=true.
  model_requests=0, LIVE_EXECUTION_AUTHORIZED=false,
  actual_transport=BLOCKED, provider_usage=UNKNOWN,
  RELEASE_READY=false, release=HOLD. Structural evidence only.
- No new observed regression requiring source or test changes.
  Freeze executable CI #365 baseline; this append-only documentation
  descendant does not change it. The deferred-model correction is
  verified in synthetic regression, not yet actual Windows Paddle
  inference. Existing CI #360 v3 runner remains pinned to old code;
  revise and verify its pins before any separately approved local
  continuation. Preserve Lecture scan and nine checkpoints; do not
  redo selection, acquire assets, or reset existing evidence.
  R01-R03 actual applicable quality pending, representative groups
  and independent Gold missing, R04 actual boundary unverified,
  R05 BLOCKED, R06 NOT AUTHORIZED. No actual OCR, AGY/ACP launch,
  provider dispatch, reservation, production write, merge or release
  performed by this verification. RELEASE HOLD.


### 2026-12-08 — R01 exact CI #365 operator continuation runner

- Operator runner ytr-local-acceptance-ci365.py: 42493 bytes, 643 lines,
  SHA-256 cb3eab1ae9597721694ca5591e6754acf47621089446ddd099274e684505972f.
  Derived from rehashed CI #360 v3 runner (40245 bytes, SHA-256
  5ab757c3a918ffa9e457307afee92fb2d3fdb8abebdbbb8f88986852cbcb9c43).
  Exact verified CI #365 executable pin/tree/checkout/run/digests/counts,
  83 product blobs, unchanged scope pin and prior documentation pin
  7d2eec7502b07d34dcb9f867581323faa48d3c29. Schema
  ytr_local_acceptance_ci365_v1. No product source or test change.
- Existing private YTR-local-355 root, lock, historical receipt check,
  fixture inputs and existing prepared assets retained. Refuse to
  regenerate missing fixture inputs. Bind fixture-lecture directly to
  the exact previously observed job
  8a49dbe52443ed8e853df8171086cb4d707b292f2901b13ffe613499f2be1214,
  using product load/digest, source, selected-engine identity, no speech,
  started receipt presence and pinned scan SHA-256
  2efc826d057b564ba1c25e7adf97215c5b7141e24771c360b4f97f4a7c4676c9.
  Require nine existing bNNNNNN.json bucket files (inferred from
  previously observed nine checkpoints and zero persisted OCR; actual
  bucket filenames not yet independently observed). Stop on mismatch,
  never create a replacement Lecture job or redo its completed scan.
  Prior individual bucket hashes are not available in returned evidence;
  compare all current existing checkpoint hashes before/after resume.
  Original product verifies scan/index/source/PNG and OCR reuse; preserve
  completed verified bundles. Existing later fixture/representative
  paths and optional independent Gold config unchanged. No forced
  retry on failure. Original bounded private worker tail observation
  retained. Report actual network absence UNVERIFIED.
- Runner focused 18/18 PASS (4.754s) in Python 3.13.5 with Python 3.12
  grammar/compile. Six previous observation tests including real child
  processes with synthetic worker, nine resume tests including missing
  or changed scan/bucket, source/identity mismatch, exact existing job
  and simulated failure/mutation, three baseline/receipt/archive tests
  including real disposable local Git archive without checkout change.
  23 unchanged function ASTs; only job_run/main modified, one helper
  added. Actual Windows execution and Paddle inference still pending.
- Run under existing standard-user Python 3.12.10 -I -B, verify runner
  SHA and exact CI #365 tree; fetch only missing exact Git objects
  separately. Explicit RUN LOCAL consent. Return only return-summary.json;
  no raw private worker log submission. CI #366 documentation-only
  run 48006489354 last observed IN_PROGRESS; executable pin remains
  independently verified CI #365. No new AGY/ACP connection, model
  submission, reservation, asset download, installation, production
  write, main merge or release. R01-R03 actual applicable quality
  pending, R04 boundary unverified, R05 BLOCKED, R06 NOT AUTHORIZED.
  RELEASE HOLD.


### 2026-12-08 — R01-R03 actual CI #365 fixture completion, quality remains open

- Owner return-summary(6).json, 22273 bytes, independent SHA-256
  2b5d98b26a71fb3c487eff98cde9a7e28dcc5d6ae977df55061f62e2767a34a7.
  Schema ytr_local_acceptance_ci365_v1, exact CI #365 pins, 83 blobs,
  pinned assets and local policy verified as reported. Status
  LOCAL_EVIDENCE_COLLECTED_REVIEW_REQUIRED. All three actual local
  Paddle fixture jobs completed with verified export. Previous
  AV_PADDLE_LOADED_MODELS startup blocker no longer observed.
  Lecture exact existing job resumed, same pinned scan and nine
  preexisting checkpoint files preserved as reported. No observed
  timing gaps over policy, no audio streams; not actual long
  pause/resume or speech quality evidence. Model requests and AGY
  launches 0; provider internal requests UNKNOWN; actual network
  absence UNVERIFIED.
- Lecture 8440ms, 216.594s elapsed, 18 decoded frames/5 unique PNGs,
  manifest caf68ce00e35fb14e12a1f8113e9f1238356a0923500f6ba768a7b3436c86a4a.
  No applicable fixture threshold failure: raw/normalized CER 0,
  slide 18/18, salient text states 4/4, brief 1/1. Not independent
  semantic review or generalizable representative quality acceptance.
- Coding 8040ms, 164.563s, 17 decoded frames/4 unique PNGs,
  job 84e4ea9804938c8f51135fe6179415dbc122324f8b8ed0b9e21c9f3384f4d8c3,
  manifest 6c12f86ec324b922ef0f4d59d8449f4d6ddb7747b5fe0c0c1cda5d2c831b5088.
  Normalized CER 2/170=1.176%, raw 50/218=22.936%.
  Code 9/10, terminal 2/3, salient text states 2/4.
  Failed code_exact, terminal_required, salient_text_state_recall.
- Math/data 8040ms, 191.000s, 17 decoded frames/4 unique PNGs,
  job aeffcd8a373d0d8080c61f598dc0e4e0e83b32a4514915c9f5230468822b4cc6,
  manifest 0727bff303846a08c775199e29500ffb68d51e2f3131203edff3b08def050f91.
  Normalized CER 87/123=70.732%, raw 105/123=85.366%.
  Formula exact 2/3; formula tokens 31 correct of 41 expected and
  61 predicted; table cells 11/12, spans 9/10; chart labels 2/16,
  axis labels 12/12, calibrated chart points 0/6 (pixel errors
  4.5..7.25), chart series 0/6; diagram 1/1; salient states 0/4.
  Seven reported fixture failures. Table cell and chart-series
  numbers also below locked target, even if not separately listed
  by applicable evaluator; do not declare PASS or alter denominators.
- Total three execute elapsed 572.157s; not whole-run wall time or
  resource benchmark. No peak memory or actual long-run evidence.
  R01 initialization defect resolved on actual fixture execution;
  R01 quality exit OPEN, R02 OPEN, R03 short synthetic bundle/export
  evidenced but exit OPEN. Three representative human-Gold groups
  and >=600s pause/resume missing, independent semantic review pending.
- Do not rerun OCR merely to diagnose quality. Need only the two
  failed synthetic fixtures' exact sealed raw OCR, frame PNGs,
  projections, timeline and Gold to distinguish engine error from
  projection/evaluator defects. Local read-only collector
  ytr-ci365-quality-evidence.py, 7477 bytes, SHA-256
  f700cc7945d9ceff1a443ab26da9e9a13fd948300577a2e21bbe7be97bba1f9e.
  Fixed job/manifest/Gold/source identities; verify all manifest
  artifacts, export narrow subset plus index, maximum 8 MiB;
  no full media or representative videos included. Raw JSON can
  retain local paths: owner reviews before upload. Seven synthetic
  collector tests PASS; Python 3.12 grammar/compile PASS on authoring
  interpreter; real Windows collector not yet executed.
  No product modifications without actual discrepancy evidence;
  retain immutable completed jobs. R04 actual boundary unverified,
  R05 BLOCKED, R06 NOT AUTHORIZED. RELEASE HOLD.


### 2026-12-08 — R02 actual failed-fixture evidence and chart label metric fix

Primary R02: exact visible chart label evaluation, concrete false
negative caused by comparing unlocated strings in incompatible orders.
Only av_quality.py, test_av_quality.py, and append-only DEVELOPMENT.md
changed; no projection, raw OCR, job, manifest, Gold, policy or
threshold alteration. Existing CI #365 remains executable baseline.

- Owner ZIP ci365-quality-evidence-d2a20c8c742a.zip, 142957 bytes,
  SHA-256 3edf80dcd28b309cc14680a10708fa16d8011fd91938017ec2d1452e3bcaebfd.
  45 ZIP entries, 668036 uncompressed bytes; CRC PASS, all 44 indexed
  entry hashes/sizes match. Independently checked both pinned Gold
  and Manifest and job hashes; 19/30 and 19/36 included manifest
  artifacts independently match. Omitted artifacts only attested
  by the owner collector, not independently rechecked. Inspected
  eight unique PNGs and 18 stored raw OCR JSONs.
- Coding: raw value = theta vs visible zero; raw demo. py vs
  visible demo.py. Existing code scroll indentation geometry works.
  Math/data: raw ltem vs visible Item; matrix adds empty cells and
  array controls. Do not replace ambiguous characters or matrix
  cells by Gold, lexical guessing or unverified semantic repair.
  Table cells and spans share the header error. Formula fraction
  and superscript already correctly recognized. Diagram link correct.
- Chart frame f000005: 16 raw OCR labels and projected label texts
  all equal Gold multiset, but reference enumerates by plot while
  observations enumerate by screen row. Old positional score 2/16;
  exact text multiset 16/16. Reference lacks label coordinates or
  plot IDs for this list; content-only match is distinct from spatial
  assignment. Retain exact per-window multiplicity/case, axis/plot
  metric and chart point tolerance unchanged. Legacy evaluator
  keeps positional metric. Selected report retains old ordered
  score as chart_labels_ordered, declares chart_label_matching and
  chart_label_spatial_assignment_verified=false; no semantic pass.
  No change to 95% targets, denominator, first observation rule,
  missing/duplicate/wrong label penalties or other scores.
- Focused standalone Python excerpt tests 3/3 PASS (0.003s):
  actual submitted sealed chart, order contrast, duplicates/wrong
  labels, cross-window and empty reference. Python 3.12 grammar
  and compile PASS for excerpt. Two corresponding source tests
  added; exact full CI pending. Recalculated only chart-label
  content metric, not full evaluator or complete acceptance.
- Existing SCREEN_TEXT concatenates OCR boxes, not visual rows;
  actual table/diagram/chart row grouping and math LaTeX versus
  literal screen text require representation-aware projection
  design preserving sealed v1 evidence. Chart point sampling uses
  OCR label center as x anchor and saturated blue column, not
  independently visible x tick; observed errors 4.5..7.25px remain
  above locked 2px fixture tolerance. No calibration fit to Gold
  or tolerance expansion. Remaining OCR errors need justified
  pixel-based local recognition, not text substitutions. No OCR
  or provider call this turn. All remaining R01/R02/R03 exits
  OPEN, R04 actual boundary unverified, R05 BLOCKED,
  R06 NOT AUTHORIZED, RELEASE HOLD.


### 2026-12-08 — R01 read-only versioned projection review on actual retained evidence

Primary R01: physical row reconstruction, separate literal vs formula
observations, and chart pixel calibration. Concrete unmet fixture targets.
Allowed specialist/evaluator modules and their existing tests only, plus
this append-only record. New review candidate schema, NOT a replacement
for immutable v1 job identity, projection, checkpoints or manifest.

- Exact previous uploaded ZIP and existing CI #365 retained projections,
  PNGs and Gold reused; no new OCR or inference. Eight first-window
  native images examined; candidate function receives no Gold.
  7143 ASCII byte specialist helper SHA-256
  b3c755c33b22a864501d7b9358e6f15b72fde6e4f59bcb94f779950fbf2b5d1b
  in local source; consistency check FNV-1a 489f5df9.
  Nine focused local tests PASS including actual chart and synthetic
  rows/formula/ticks/ambiguous/absent trace and no mutation; Python
  3.12 grammar and compile PASS on authoring interpreter. Existing
  projection v1 implementation unchanged.
- Row review groups overlapping vertical OCR boxes with fixed anchor,
  original member words/confidences and candidate-only reading order.
  Formula engine LaTeX duplicates with matching region geometry are
  separated from literal screen OCR; two missing literal formula
  regions in first formula observation explicitly recorded. No
  guessed glyph, matrix cells, spelling or whitespace correction.
  Pixel calibration re-centers visible dark axis strokes and y ticks;
  x ticks preferred, else origin-aligned label candidate only, partial
  or ambiguous ticks or missing trace retain unresolved v1 candidate.
  Same existing scoring tolerance; no fit to Gold.
- Independent first-window replay of submitted actual evidence:
  Coding CER 2/170=1.176% and salient 2/4 unchanged. Math/data
  CER 20/123=16.260% (prior 87/123=70.732%), salient 2/4 (prior 0/4).
  Chart label content 16/16 (R02 correction); all six point candidates
  within 2px under the candidate fit, errors 0.5..1.5px versus
  4.5..7.25px before. Both actual plots lack explicit x ticks;
  origin-aligned label estimate only, not independently verified
  numeric/plot accuracy. Formula, code, terminal, table raw errors
  remain. This is partial read-only replay, not a full sealed-bundle
  evaluator invocation on the incomplete ZIP or general acceptance.
- Existing av_quality CLI --review-projection-v2 explicitly opts in:
  verify original v1 bundle, rehash exact PNG, in-memory review only,
  score same first observation / Gold / thresholds. Report distinct
  candidate_thresholds_met; fixture_thresholds_met is always false
  in review mode, exit 2 even if candidate scores pass. Old default
  evaluation unchanged except earlier R02 metric correction. New
  specialist tests and existing synthetic selected-bundle integration
  assertions cover no-clobber and tamper. Full exact CI pending;
  integration assertions not executed on authoring host. No new
  CLI command or automatic promotion. No actual user PC work this turn.
- Discuss AGY only: local candidate remains below locked visual
  targets. Existing R06 maximum two separately approved manual
  attempt slots, same 300s A speech-only then B joint AV only after
  A settles and passes independent review. Do not use extra attempts,
  per-region remote retries or automatic fallback. If owner wishes
  to permit a joint feasibility experiment before local quality
  exit, explicitly amend the R05/R06 prerequisite without waiving
  actual transport, Gold, fidelity, budget or release constraints.
  No scope amendment or launch/connection/submission authorized
  by this discussion. R01-R03 OPEN, R04 actual boundary unverified,
  R05 BLOCKED, R06 NOT AUTHORIZED. RELEASE HOLD.


### 2026-12-08 — R01 CI #370 verified projection-review regression baseline

- Exact executable head 23d7a50030d948a58bdcbdc20c951b71e1071231,
  tree 23bcdc218bb4a7fbbb5e7d7579f66aa56dbcefd6, 83 ytresearch
  blobs in untruncated tree. av_specialist.py blob
  cbc83099701287604c2f4eed77001137f2150614; av_quality.py blob
  a711991db4aec136c369045111d746d9118e2f52.
  Scope pin 52b4e134771a41e8bcd95acd9cef7efe34fb4f48 unchanged.
  PR #31 OPEN/DRAFT; main 0b56dbec10c55c310e4e29cd357645af899c05ea.
- CI #370 run 48015192765 attempt 1, merge checkout
  3478d63f2da54f6a65436a6f5028f552a4d8a6bb; all three jobs SUCCESS.
  Windows job 147302567868: 921/921 PASS, 963.525s, zero skips.
  Ubuntu job 147302567788: 911 PASS + 10 expected Windows-specific
  skips (nine native API, one native file handle), 200.793s.
  Zero failures/errors on both. Both pass all five
  PaddleReviewProjectionTests, two selected chart-label MetricTests,
  four SelectedIntegrationTests (including extended sealed-bundle
  review/no-clobber/tamper assertions), four PaddleLoadingLifecycleTests,
  three PaddleFirewallContractTests and 26 PairedOfflineTests.
  Compilation and all existing WP4/WP5 preflights PASS.
  Audit job 147302490357: PUBLIC_SNAPSHOT_PASS files=202 violations=0;
  FINAL_SCOPE_PASS changed=10 locked_policy=52b4e134771a41e8bcd95acd9cef7efe34fb4f48.
  No error/warning annotation markers in retrieved logs; not a
  separate annotation API audit.
- Unique exact ASCII WP5_OFFLINE_ACCEPTANCE JSON independently
  SHA-256 hashed without reserialization (empty and abc known-answer
  tests passed). Windows 21118 bytes:
  3be42019e91c4fb3a24d9706e7b91703701ee24e2b735a9517b6f1f4955f2e63
  Ubuntu 2470 bytes:
  55411506e4c7b7505b87b576747891994c8e142bbd12cf19d3686969faca6662
  Both match logged digests, exact head/checkout/run/attempt, unit
  counts and required_platform_evidence_complete=true. Windows nine
  native checks true; Ubuntu journal_process_kill=true.
  model_requests=0, LIVE_EXECUTION_AUTHORIZED=false,
  actual_transport=BLOCKED, provider_usage=UNKNOWN,
  RELEASE_READY=false, release=HOLD. Structural evidence only.
- No observed regression requires further source/test changes.
  Freeze CI #370 code baseline for read-only projection review;
  CI #365 remains provenance of actual sealed fixture jobs. No
  promotion of review-v2 candidates to actual product results.
  Prior partial actual-evidence replay remains Math/data CER
  20/123=16.260% vs locked <=5%, salient 2/4; chart point candidate
  6/6 is not independent spatial calibration. Raw OCR errors
  unresolved. Full actual sealed-bundle v2 review not performed
  this turn. Representative independent Gold and >=600s run missing.
  No new OCR, AGY/ACP launch, provider dispatch, reservation,
  production write, merge or release. R01-R03 OPEN, R04 actual
  boundary unverified, R05 BLOCKED, R06 NOT AUTHORIZED. No scope
  amendment: early paired feasibility requires separate owner
  decision; existing max two manual slots and all hard fences remain.
  RELEASE HOLD.


### 2026-12-08 — Owner-approved FINAL_SCOPE_V4 early feasibility and offline architecture contract

Primary R04; actual local visual quality failure despite CI #370; owner
explicitly approved scope v4 and offline implementation only. Exact
transition base ecf0f4f1c0e8b1cdc44868bedbf9b5512e8c246a; policy pin 0b7de28695968fe34d6f19cdb9100fb2dc9ee7b1.
Policy commit changes only FINAL_SCOPE.md, AGENTS.md, checker; mutable
path allowlist unchanged; existing workflow two pin literals only.
Historical v1/v2/v3 ancestry, development history and live hard fence
unchanged. No added budget, model, replay route or ledger.

- Existing A SPEECH_ONLY and B JOINT_AV exact 300s V2 submission contract
  unchanged, max two PROJECT_AGY_ATTEMPT_SLOT, A review PASS before B,
  manual, no retries/substitution, actual authority zero. R06 may precede
  R05 solely for the bounded early feasibility exception, after actual
  R04 and independent Gold/native evidence gates and separate approvals.
- AGY_ARCHITECTURE_COMPARISON_V1 binds exact existing V2 contract, source,
  Gold, frame index, Paddle manifest, code/CI, policy, and pre-A local
  observations derived from CI #370 v2 review projection. New immutable
  architecture-prepare, architecture-merge, architecture-compare sidecars
  use existing AV owner lock, safe paths and no-clobber verification.
  No new CLI command, dependency, OCR, network or provider call.
- AV_HYBRID_MERGE_V1 is conservative automatic candidate only:
  same retained frame/containing B interval; exact agreement deduplicates;
  single-source requires review; incompatible whole text or typed
  family abstains. Tables and charts kept atomic. No Gold passed to
  merge, no human conflict override or guessed repair. Independent
  supplied blind native review binds P/B/H candidate hashes. A supplied
  review boolean is not authenticated provenance. All candidates and
  raw evidence remain distinct; no automatic selection/acceptance.
- Common first-retained-frame metrics use exact chart-label multiset,
  explicit visible table cells and spans, exact other types and
  identical independent calibrated chart-value tolerance; unmatched B
  claims retained as hybrid penalties. Existing historical V2 scoring
  default unchanged. P+A, B, H+B compared, B speech gates for B/H,
  operational failure/critical fabrication stops. Hybrid can be
  candidate even when P and B individual visual scores fail. A/B
  review and native links checked; all comparison reports HOLD.
- Existing readiness digest incorporates verified pre-A extension hash
  when present, so existing production proposals/records bind it
  without a new ledger or changing V2 contract fields. Explicit
  architecture-readiness rejects absent extension and checks canonical
  history; no actual authority. Existing dormant production compare
  requires exact canonical A/B/review matches to new sidecars for an
  extension-bound pair; existing unconditional actual transport fence
  stays first. Actual provenance, attachment/session, billing,
  containment and original-source lineage remain unverified.
- Added eight focused synthetic architecture tests in existing
  test_av_speech.py and extended the existing exact 300s mocked-OCR
  CLI integration test through pre-A freeze, supplied A/B merge,
  common comparison, canonical input binding, idempotence and tamper
  rejection. Corrected a nonexistent helper call before publication.
  These tests are authored, not yet run; exact full CI pending; no local full
  repository execution in this turn (container GitHub DNS unavailable).
  Coarse whole-frame/family conflict abstention may limit quality;
  no claim of actual hybrid accuracy or human-assisted automation.
  R01-R03 OPEN, R04 actual transport BLOCKED, R05 BLOCKED,
  R06 NOT AUTHORIZED. Representative Gold, exact fresh 300s input and
  >=600s acceptance missing. New submissions/reservations 0, RELEASE HOLD.


### 2026-12-09 — R04 CI #372 verified scope-v4 architecture regression baseline

- Exact executable head 7af5b469975bf51a13a6ea0fafe4f994e4a9fdde,
  tree 86fe9863be7187e4b0cb7af7c91ef35c5f88c5b3, 83 ytresearch
  blobs in untruncated tree. Scope v4 pin
  0b7de28695968fe34d6f19cdb9100fb2dc9ee7b1, transition parent
  ecf0f4f1c0e8b1cdc44868bedbf9b5512e8c246a. PR #31 OPEN/DRAFT,
  main 0b56dbec10c55c310e4e29cd357645af899c05ea.
- CI #372 run 48022578299 attempt 1, actual merge checkout
  0d0409511009e7d8cc121b7db050a230fa1655c8. All three jobs SUCCESS.
  Windows job 147327161687: 929/929 PASS, 905.893s, zero skips.
  Ubuntu job 147327161595: 919 PASS plus 10 expected Windows-only
  skips (nine native API, one native file handle), 205.488s.
  Zero errors/failures. Both pass all 34 PairedOfflineTests including
  eight newly added architecture tests, and expanded
  test_paired_cli_real_local_bundle_supplied_capture_only.
  Compilation and all existing WP4/WP5 preflights PASS.
  Audit job 147327089877: PUBLIC_SNAPSHOT_PASS files=202 violations=0;
  FINAL_SCOPE_PASS changed=7 locked_policy=0b7de28695968fe34d6f19cdb9100fb2dc9ee7b1.
  No error/warning annotation markers in retrieved logs; not an
  independent annotation API audit.
- Unique exact ASCII WP5_OFFLINE_ACCEPTANCE JSON independently
  SHA-256 hashed without reserialization (empty and abc known-answer
  tests passed). Windows 21118 bytes:
  c026f852672f29f82080c52ea3bf2acbb9c46d6eae46448bc6b4687b13fc7c61
  Ubuntu 2470 bytes:
  4b7bf066b2c43b79b1ce1f583a805617c4c9c80ad9682de9a5ad8c2df57df398
  Both match logged digest, exact head/checkout/run/attempt, unit
  counts and required_platform_evidence_complete=true. Windows nine
  checks true, Ubuntu journal_process_kill=true. model_requests=0,
  LIVE_EXECUTION_AUTHORIZED=false, actual_transport=BLOCKED,
  provider_usage=UNKNOWN, RELEASE_READY=false, release=HOLD.
  Structural evidence, not actual provider operation or quality.
- Protected production_controller.py blob
  32bb540d1703bae6b30be1afd4eed432a923806e,
  wp5_authorization.py abe4b008016f6aaf2f9421d5175b716844969438,
  wp5_tui_launch.py 6b4c9a688c07b64ca8372ebffb098b6ec82cc2df
  remain identical to pre-amendment baseline. No observed regression
  requires a code/test fix. Freeze CI #372 as current verified code
  baseline; this append-only documentation update is not a new
  executable baseline. CI #365 remains actual fixture provenance,
  CI #370 projection review provenance. No actual hybrid result or
  source-lineage/transport proof established by synthetic tests.
- Early feasibility policy is active, not actual execution authority.
  Same fresh lawful 300s embedded-audio source, independent Gold,
  same-input local baseline, pre-A comparison freeze and real R04
  provenance/containment/billing/attachment/session gates still pending.
  Existing hard fence remains. Maximum two manual attempt slots A/B,
  zero new submissions/reservations authorized, zero AGY/ACP launches
  or connections in this verification. R01-R04 OPEN, R05 BLOCKED,
  R06 NOT AUTHORIZED. No actual OCR, production write, main merge
  or release. RELEASE HOLD.


### 2026-12-09 — R04 pre-A scoring readiness closure and remaining-scope classification

Primary R04: the v4 early feasibility gate requires a frozen evaluable
same-input baseline before the first attempt. Static review of CI #372
found that preview calibrates Gold ticks but does not check every
reference point is inside that calibration until calibrated_scores,
and first-frame coverage, native timing gaps and common evaluator
denominators are otherwise checked only at comparison. This can consume
a scarce A/B slot on an input that cannot be evaluated. Minimal change
within already mutable av_speech, release acceptance and existing tests.
No new phase, transport, diagnostics series, policy, ledger or workflow.

- architecture_input_preflight checks exact retained frame correspondence,
  timing gaps, every Gold evaluation window, actual local and reference
  typed-unit schemas, Gold point bounds in frozen calibration, and
  nonempty common reference denominators. Reuses architecture_sample,
  score_visual(common_metrics=True) and calibrated_scores on the
  existing local projection; reports score digest and CER, not accepted
  recognition. Poor local quality is explicitly NOT a readiness blocker.
  Candidate result is exposed by existing architecture-prepare and
  recomputed before any extension-bound readiness proposal; a blocked
  input produces AGY_V2_ARCH_INPUT_PREFLIGHT_BLOCKED. Preflight report
  is bound in readiness digest. No mutation of V2 contract, original
  Bundle or prepared sidecar artifact set; no historical V2 gate change.
- Exact 3226 ASCII-byte new helper SHA-256
  83dad130087e3683c07d063f9194354dbe0045cfd35e7d9daf8c2bafd2c9e838,
  FNV-1a 4369e538 matched locally authored fragment. Python 3.12 grammar
  and compile PASS under Python 3.13.5; six isolated helper tests using
  stub metrics PASS (including zero authority and no mutation).
  Added five full-module regression tests and extended existing CLI
  integration assertion, authored but not yet executed on exact repo.
  Full Windows/Ubuntu CI required; no actual user-PC run in this turn.
- Consolidated remaining classification against FINAL_SCOPE_V4:
  R01 local fixture engine path evidenced; selection-dependent quality
  remains OPEN, no further blind OCR tuning. R02 actual 300s fresh
  lawful source, independent human Gold, retained same-input local run,
  three representative groups and >=600s long run unavailable.
  R03 short actual local exports evidenced, actual selected route and
  long pause/resume/export remain OPEN. R04 offline candidate contracts
  and CI #372 regression evidence exist; this concrete pre-A gap fixed,
  exact new CI pending. Actual executable/distribution, historical
  original-source lineage, enforced containment, actual attachment and
  session correlation, billing, authenticated operational evidence and
  real transport cannot be inferred from code or supplied hashes.
  Existing hard fence remains. R05 BLOCKED on actual selected-route
  quality and explicit owner acceptance; R06 NOT AUTHORIZED.
- Next owner inputs: an authorized fresh original source (not merely a
  re-encoded historically reserved source), exact 300s MP4 with audible
  speech and required visible types, independent human-reviewed speech/
  visual Gold including brief states and native chart tick calibration,
  matching local sealed Paddle bundle, real history and required local
  executable/config evidence. Existing prepare/architecture-prepare/
  architecture-readiness cover structural checks; missing real evidence
  must be supplied, not simulated. No new diagnostic sweep or speculative
  product enhancement. No actual OCR, download, AGY/ACP launch or
  connection, new reservation/submission, private runtime/production
  write, main merge or release. Current authorizations zero. RELEASE HOLD.


### 2026-12-09 — R04 CI #374 final offline regression acceptance and baseline freeze

Owner authorized the append-only official development record and offline
baseline freeze after exact CI #374 review. This is a code/regression
baseline, not actual R01-R06 closure, provider attestation or release.

- Frozen executable head 64fd1c48a07a50e4f4efc30fefc7503ceff951c8,
  tree 91a14b76d75ee8f8531950eda053f5f9e9241ba4, untruncated tree
  with 202 tracked blobs and 83 ytresearch blobs. PR #31 OPEN/DRAFT,
  main 0b56dbec10c55c310e4e29cd357645af899c05ea. Scope FINAL_SCOPE_V4,
  policy pin 0b7de28695968fe34d6f19cdb9100fb2dc9ee7b1.
  av_speech.py blob 7c6fcb1b9ba3730b55376699dd9a8e905187adc2;
  wp5_release_acceptance.py blob 285f2d18ba4cca0da313a6cb1e148f6a6f49b9f2.
- CI #374 run 48246860235 attempt 1, merge checkout
  bfd3e8454f1486c4e4cd58ec2bf8fe2d528929f9, completed SUCCESS
  2026-12-09T07:05:16Z (last run update). All three jobs SUCCESS.
  Windows job 148107531554: 934/934 PASS, 814.241s, zero skips.
  Ubuntu job 148107531576: 924 PASS + 10 expected Windows-specific
  skips, 208.859s. Zero failures/errors. Both pass all 39
  PairedOfflineTests, all five new architecture_input_preflight tests
  (poor local quality allowed, empty denominator, invalid typed units,
  missing frame/timing gap, out-of-plot reference), and extended
  test_paired_cli_real_local_bundle_supplied_capture_only.
  Compilation and existing WP4/WP5 preflights PASS.
  Audit job 148107431568: PUBLIC_SNAPSHOT_PASS files=202 violations=0;
  FINAL_SCOPE_PASS changed=7 locked_policy=0b7de28695968fe34d6f19cdb9100fb2dc9ee7b1.
  CI #373 was cancelled, not a verified executable baseline.
- Exact logged ASCII WP5_OFFLINE_ACCEPTANCE JSON independently SHA-256
  hashed without reserialization (abc known-answer test passed).
  Windows 21118 bytes:
  b9c92b857468b2623c6c68a0384d1457a087139d206450c8ef540b77e0f02fd8
  Ubuntu 2470 bytes:
  ca477d9937221d0fb4e194e851992e04e963cd41889394fa99c533206057413a
  Both match logged digests, independently extracted raw evidence,
  unit summaries, exact head/checkout/run/attempt and all required
  platform checks. Windows nine checks true; Ubuntu one true.
  Six Windows ConPTY fault scenarios verified, all remain
  SYNTHETIC_TRANSPORT_UNKNOWN; parent handles 231 before and all
  eight samples, delta 0. Journal crash evidence four Windows/one
  Ubuntu independently checked for expected phase/receipt counts
  and no replay. Native journal first/final/reopen reserved 2/5/5,
  settled 2/4/4, new native attempts 2/3/0; disposable synthetic
  ledger attempts 2, reopen 0. No actual provider work inferred.
  No artifact ZIP published; evidence source is CI job logs.
  Full Python reducer not independently rerun; no external signature,
  independent annotation API audit or actual PC validation. Keep
  original report fields VERIFY_EXTERNALLY and PENDING_EXACT_FULL_CI
  unchanged; external workflow metadata supplies the SUCCESS result.
- No confirmed regression requiring a code/test fix. Freeze CI #374
  head above as current verified offline executable baseline. This
  documentation-only append is not a new executable baseline; any
  resulting documentation CI is separately identified. Preserve
  historical CI #365 actual fixture provenance, CI #370 projection
  review provenance and CI #372 scope-v4 architecture provenance.
  Protected production_controller.py, wp5_authorization.py,
  wp5_tui_launch.py, scope policy, checker and workflow remain outside
  this change. No speculative product enhancement or blind OCR tuning.
- Next stage: fresh lawful original-source lineage, exact 300s MP4,
  independent human-reviewed Gold, matching sealed local Paddle
  observations and pre-A evaluation readiness. Prior local visual
  quality failure is not waived for release; no actual selected-route
  quality or hybrid accuracy claim. Representative groups, >=600s
  run, selected-route pause/resume/export and actual R04 executable,
  distribution, containment, session/attachment, cost and transport
  evidence remain outstanding. R01-R04 OPEN, R05 BLOCKED,
  R06 NOT AUTHORIZED, RELEASE HOLD.
- Preserve actual transport hard fence and all manual A/B constraints:
  maximum two PROJECT_AGY_ATTEMPT_SLOT, A speech-only then B joint AV
  after A settlement and independent review PASS, no extra hybrid
  submission, retries, replay, fallback or substitution. Current new
  reservations/submissions authorized=0. CI model_requests=0;
  LIVE_EXECUTION_AUTHORIZED=false, actual_transport=BLOCKED,
  provider_usage=UNKNOWN, RELEASE_READY=false, release=HOLD.
  No new actual OCR, AGY/ACP launch/connection, model request,
  reservation/submission, production write, main merge or release
  in this verification and documentation freeze.

### 2026-12-09 — R04 cached media exclusion and independent synthetic input strategy

Owner approved recording the existing-cache exclusion and switching input
preparation to a new independently generated synthetic AV candidate.
This is preparation under the existing FINAL_SCOPE_V4 early feasibility
exception, not a scope change, live authorization, or R05/R06 exit.

- Frozen executable remains CI #374 head
  64fd1c48a07a50e4f4efc30fefc7503ceff951c8. Documentation CI #375
  run 48250174639 SUCCESS on 9845173a8b3a1c07b6eec8c817aa79a4b9576c1c:
  Windows 934 PASS; Ubuntu 924 PASS + 10 expected skips; public
  audit and scope PASS. The 83 product blobs remained unchanged.
- Owner-returned read-only survey report, independently parsed and
  hashed: 65923 bytes, SHA-256
  7e74281fbabefbf40ff06253c68c9a7bba7b2ecd1414c323bc2880968ce412d9.
  Schema ytr_media_selection_report_v1; pinned 83 blobs verified.
  Four observed roots, 60 directories, 98 observed records; 23 unique
  media assets at 49 locations, all REJECTED_HISTORICAL_USE.
  Two original YouTube sources account for 17 and 5 assets,
  respectively; one previously claimed 30s asset has unresolved
  original lineage. Four original cache renditions lack embedded
  audio; 19 historical derivatives have audio, including two exact
  300s derivatives. Distinct raw hashes do not establish freshness.
  No eligible or conditional shortlist, no selected candidate.
- Actual prior production root observed PASS_UNLOCKED_OBSERVATION:
  two generations, two consumed or reserved production slots,
  38 individual claim observations; returned deduplicated records
  contain 25 batch/media claim entries and 2 reservation entries,
  19 unique historical media hashes. History digest
  b6721721a8f010461331fb64aa6467e0ea8e2e211a3640e9ff348c62daf056dd.
  Two existing derived reports verified. No production lock taken;
  observation is not atomic and not the final canonical verification.
  Provider usage UNKNOWN; claim/reservation counts are not provider
  execution counts. Keep all previous attempts consumed as recorded.
- Remaining evidence: unresolved claimed media SHA-256
  e978c15432741bf76ac0353b13bc0043a8a649e4e4f99fb51443b45a6fab22f4
  and PATH_OUTSIDE_ROOT at one legacy manifest in the observed private
  source root. Prior archived synthetic comparison may provide the
  exact lineage; verify original bytes, archive manifest and batch
  links locally, do not presume identity or repair the old manifest.
  Inventory_complete and historical_lineage_verified remain false.
  Preserve all prior inputs and evidence; stop repeating broad surveys.
- Prepare one newly authored synthetic 300000ms local MP4 with embedded
  speech (local Korean/English TTS if already available), legible
  slide/code/formula/table/chart/diagram, terminal, explicit spans,
  axes/points, sustained and brief salient states, and silence.
  Local tool may generate media, authored reference candidates and
  render provenance, and perform targeted read-only lineage checks
  outside production. No download, package/model installation or
  provider call. No historical footage, audio, claims or captions as
  new source. Retain exact new source bytes/hash and creation evidence.
  Gold remains candidate-only until independent human review of actual
  rendered video and audible speech, actual retained frame binding
  and calibrated chart scoring. Keep Gold out of extraction/AGY.
  If local voices/fonts/encoders or required lineage evidence are
  unavailable, report the exact blockers; no hidden substitution.
- A synthetic candidate is a controlled feasibility input, not evidence
  of three authorized representative videos or >=600s actual local
  run, nor a guarantee of actual selected-route quality. Final
  eligibility requires rights, historical completeness, same-source
  sealed Paddle baseline, architecture input preflight, exact CI,
  operational gates and separate owner consent under current scope.
  R01-R04 OPEN; R05 BLOCKED; R06 NOT_AUTHORIZED; RELEASE HOLD.
- This append changes documentation only. One-off local preparation
  tool stays outside the product/repository. No product/test/workflow
  or policy mutation, no main merge, no actual AGY/ACP launch,
  connection, model request, new approval, reservation or submission.
  Maximum two prospective paired slots, no additional hybrid slot,
  no retry/replay/fallback; actual new authorization remains zero.

### 2026-12-11 — R04 actual synthetic input preparation and history recheck acceptance

Owner authorized the append-only record of actual local synthetic-media
generation and corrected history comparison. Close only the observed
cache-selection, synthetic generation and hash-comparison repair tasks;
do not close final historical-lineage acceptance, Gold, R01-R06 or release.

- Executable baseline remains CI #374 head
  64fd1c48a07a50e4f4efc30fefc7503ceff951c8, tree
  91a14b76d75ee8f8531950eda053f5f9e9241ba4. Documentation-only parent
  59d25614dbbcb01d5e12f2d4380e841b2fbd908a; CI #376 run
  48260648734 observed completed/success in workflow metadata on
  2026-12-11. This record does not constitute a separate full job-log
  or acceptance-reducer audit of CI #376.
- Owner-returned actual preparation report (2026-12-09T08:38:34Z),
  schema ytr_synthetic_preparation_v1, 13082 bytes, SHA-256
  5bb29761161bb5ced407436ddcd87a81a98feedc229018b9c43becdcb50d6525.
  Run 3a1ea6e9ccff4c608647a149d257038c, GENERATED_REVIEW_REQUIRED.
  Preparation tool SHA-256
  001ddf63ff77da53381728db3f3a7b1412422d1ec7c34cdc996db4531a166dbc.
  Actual recheck report returned 2026-12-11, schema
  ytr_synthetic_history_recheck_v1, 6559 bytes, SHA-256
  da0583d4fd1936184027270982964d1686080bffe7df8b8cb8e2f460af28fd96.
  Recheck tool SHA-256
  c5c78125cf71e636733ca8a3080cd6c002affd71a49db9a04558972fb73283ba.
  Both raw report and tool-file digests independently recomputed;
  parsed report chain binds the exact earlier 65923-byte survey
  (7e74281fbabefbf40ff06253c68c9a7bba7b2ecd1414c323bc2880968ce412d9).
  Both reports identify the pinned baseline; recheck verifies 83 blobs.
  No external signature or direct reviewer access to the PC media,
  native tools, or original ledger; local observations are owner-returned
  evidence, not independently rerun native operations.
- Freeze existing candidate bytes for further offline review:
  media/experiment.mp4, 2432469 bytes, SHA-256
  251a255998db93255da7635005b2cf48c697034357d269443347729be043a98a;
  original_source_id local-authored with that media digest (candidate
  identity, not conclusive original-source or rights attestation).
  Frozen source contract SHA-256
  79853a7e729629383abf05c9bc957d5c33a9909b59b43841f1dbc93c0f0e3731;
  unreviewed Gold candidate SHA-256
  9ec628caf7f662a3ddb6b02dc7d913a3a7e1d4f5a29cb40a432f61e066c8a8d6.
  Reported video and embedded audio both 300000ms, start 0ms,
  H.264/AAC, 1920x1080, 30 FPS, 9000 frames. Local Windows System.Speech
  SAPI Korean Heami and English Zira voices, 12 segment WAVs,
  13230044-byte narration WAV; no external footage reported.
  Seven actual decoded-frame samples include the 49800ms brief state;
  max mean absolute pixel difference 0.20696228780864198 on 0-255
  scale. Sample comparison is encoding evidence, not recognition or
  full frame/semantic coverage. Actual intelligibility, exact audible
  transcript, rights and human Gold remain unverified.
  Recheck PASS_EXISTING_BYTES_ONLY: exact media/source/Gold digests
  match preparation; 24 review artifacts verified. No regeneration.
- Correct one-off preparation tool history comparison defect: original
  selector stores digest(canon(snapshot)) in survey history_sha256;
  preparation erroneously compared the internal snapshot history_sha256
  against the entire snapshot digest, causing HISTORY_CHANGED_SINCE_SURVEY
  before and after. Standalone recheck compares the whole canonical
  snapshot against the survey digest and retains the internal ledger
  digest separately. Source inspection confirms the two different hash
  domains; no product, ledger or original-report mutation.
  Actual recheck before/after objects identical, each 7/7 checks true:
  whole snapshot digest, claim count/set, reservation count/set,
  generation count, consumed-or-reserved count. Both
  PASS_UNLOCKED_OBSERVATION. Snapshot digest matches the original survey:
  b6721721a8f010461331fb64aa6467e0ea8e2e211a3640e9ff348c62daf056dd.
  Internal ledger digest:
  2c82aebf40edc00b6783f7416b4ee63fd57bfa4278fce6ae7e27448fbe630ea9.
  Two generations, 38 claimed jobs, two consumed or reserved slots,
  two reservations, four existing derived-report verification operations.
  No omitted report writes or audit-guard denials reported. Repair is
  verified on actual returned recheck; no evidence of a changed observed
  snapshot. Non-atomic observation, no production lock acquired; does
  not establish continuous immutability or final locked readiness.
- Historical 30s unresolved media e978c15432741bf76ac0353b13bc0043a8a649e4e4f99fb51443b45a6fab22f4:
  ARCHIVE_CASE_BYTE_LINK_VERIFIED, comparison/case and three claimed
  research batches linked; UPSTREAM_AUDIO_AND_TRUTH_BYTE_LINK_VERIFIED.
  Archive manifest SHA-256
  10d1b60f2bb29e57a0c08b9be1f93ff4e25e464b5b40b908f253af24c430e27e;
  upstream MP3 SHA-256
  24c2e5478941a9671f008ab63fb002941fb855d8c5bcb9e0c51e4f7dd93c59ae;
  truth manifest SHA-256
  6f847de5bf4c8dbf4d6555d278f5fb043119014562da6c654b2865296b451316.
  Exact diagnostic objects match preparation and recheck. Creation
  recipe not independently verified; owner review required; remains
  excluded from fresh experiment input.
- Legacy manifest identified as data/pilot_candidate_1_manifest.json,
  digest da297d852b99770fbf5043c54e252863065cf1422b756c37e362cde824ffe47e.
  All four declared external assets (primary video, high-resolution
  video, audio, subtitle) EXTERNAL_BYTES_MATCH in both reports.
  Existing manifest unchanged; canonical validation remains
  BLOCKED_PATH_OUTSIDE_ROOT. This historical excluded input does not
  require repair or import for the new candidate. Keep inventory_complete
  and historical_lineage_verified false; owner must confirm history
  completeness, original-source provenance and rights. Do not repeat
  completed broad inventory, generation or byte-link checks absent
  changed evidence or a reproducible defect.
- Next: independently review actual displayed frames and audible
  speech, confirm ownership/rights and lineage, freeze Gold against
  exact media and actual retained frames with independent chart tick
  calibration. Execute the pinned local Paddle pipeline on the same
  bytes, preserve sealed evidence and perform architecture input
  preflight. Keep authored Gold, speech scripts and review assets out
  of extraction and AGY inputs; directory separation is not OS isolation.
  No automatic human attestation, no local quality waiver for release,
  no claim of representative three-video or >=600s acceptance. Early
  paired feasibility still requires all applicable R04 actual safety
  and authority evidence and separate owner approvals; not automatic.
- Standalone local tools are not product changes. Both returned reports
  record zero new OCR runs, AGY launches/connections, model requests,
  new reservations/submissions and production writes. No new media
  generation in recheck. Provider usage UNKNOWN. New authorization
  remains zero, eligible_for_selection=false, live_execution_authorized=false.
  Preserve FINAL_SCOPE_V4, maximum two prospective project attempt
  slots, A independent review PASS before separate B approval, no
  retry/replay/substitution/fallback or additional hybrid submission.
  R01-R04 OPEN, R05 BLOCKED, R06 NOT_AUTHORIZED, RELEASE HOLD.
  Documentation-only append; no product, policy, tests, workflow,
  main merge, actual OCR or provider operation authorized by this record.

### 2026-12-11 — R01 explicit TEXT_DET_MAX640_V1 inference profile

Owner approved formal integration of the observed mitigation, without
another diagnostic experiment. Primary R01, reproducible required
native inference failure, not a new engine or threshold sweep. Prior
executable CI #374 remains the last fully verified executable baseline
until exact new full Windows/Ubuntu CI is independently reviewed.

- Owner-returned local acceptance and resume reports (SHA-256
  095dc575135ff17f03f2b51a429dedfd8660bb5a9c5dffd7232a675984807efe,
  3b45769c6e900ff560210497ca0453cd7575c28c450ed2298968917d7319a286)
  report 9000 decoded frames, 382 retained frames, 26 unique PNGs,
  zero policy timing gaps, 7 reviewed evaluation frames, 11 reference
  types, 8 measured calibration anchors; operator Gold attestation
  recorded, identity not independently authenticated. Job
  638c0377ba8589da7267baaa1c48b9fa9ee5efa4dfa8fe4f8109bb0ffe757a30,
  index 6e07f13d5ccb0ac2730cacfbef75470d095da3f2dfd67b41c4ef946e7c91f472,
  Gold 5cb823954298a13bb92c25f8544206420254ad83576515ec8fb14c649f4fa311,
  pre-OCR seal 1f08ed941e7b5d17f6768132773d414f1c78058611c98e323721669f38f71b47.
  Two actual crashes, no completed OCR checkpoint; owner-returned
  Windows Application Error records 11232/11237 report phi.dll,
  0xC0000005, fault offset 0xA3889A, same WER bucket. Existing
  selected_worker/PaddleWorker source identical between CI #365 and #374.
- Single-frame crash trace SHA-256
  a444dc0e8b9cf90bc5deb3a67300023c47b042880456a24ca23abdb47d7cf339:
  READY, one request, TextDetPredictor -> PaddleInferChainLegacy
  static_infer.py:260 native run, no return, natural 0xC0000005 exit.
  Installed phi.dll SHA-256
  37dbfda161d38a97a1e92e143f554abe35bdc31c70cfbe5923ee28188225dfea,
  installed RECORD matches; vendor wheel independently unverified.
  Exact C++ kernel/root cause remains unknown.
- Actual one-request mitigation report, 8139 bytes, independently
  hashed SHA-256
  f70f812e849b7f6d8be50305eb8a77cea276f8cc588a32f83276fc83f83d4b03.
  Same native f000001 (1920x1080, 120817 bytes, SHA-256
  b51d1ff23a59d3577880d6e21d48c4f49efa090c11529f952d6be617d821e29e),
  same pinned assets and phi.dll, existing two TextDet configurations
  min=736, max_side_limit=4000. Explicit predict overrides max=640
  observed resize [352,640,3], native run returned, 304 trace events,
  result saved, natural exit 0; verified diagnostic raw SHA-256
  9128b8dcf6dc5e6d340467be5672b34cb5ad5ab949561dbf5cbe555d62c0988c.
  DIAGNOSTIC_REQUEST_PASS_NOT_ACCEPTANCE. No product job writes.
  This supports the mitigation, not a proved exact native root cause,
  full video stability, text accuracy or actual table recognition.
- New explicit job inference profile TEXT_DET_MAX640_V1 binds
  predict_overrides text_det_limit_side_len=640 and
  text_det_limit_type=max in the specialist identity and therefore the
  canonical job key, visual engine contract and sealed manifest.
  Use extract-video --paddle-root PATH --paddle-profile TEXT_DET_MAX640_V1
  or prepare(...,paddle_profile=...). Omitted profile retains historical
  LEGACY_PINNED_V4 behavior and exact serialized identities (including
  all three network policies); no implicit migration or fallback.
  Worker subprocess receives the job-selected profile, applies exact
  overrides to predict and emits a corresponding READY marker; resume
  uses sealed job identity, not a caller override. Reject unknown or
  mismatched profile and profile without engine. No model installation,
  config file edits, native frame resize, thread/precision change,
  network-policy change, or chart model activation.
- Scope: av_specialist.py, av_checkpoint.py, av_cli.py,
  test_av_specialist.py, test_av_acceptance.py, append-only this document.
  Existing lifecycle tests now cover profile-specific predict arguments
  and marker, exact legacy/new identity checks for all network policies,
  rejection of malformed/unknown profile, distinct new job, sealed
  engine contract, no old manifest mutation, no completed-job relaunch
  and explicit CLI selector. Actual OCR is NOT executed by standard CI;
  full new CI remains required. Keep old failed job and diagnostic
  outputs untouched. Reuse exact original MP4, native scan/frame and
  pre-OCR Gold review only after verification against new job/source/
  policy; new profile needs actual independent product OCR output and
  common quality/preflight, not diagnostic raw import. No further
  resolution/engine sweep authorized or necessary before that run.
- No scope policy, pinned model files, dependency, production controller,
  authorization, transport, workflow or main changes. No new actual
  inference, AGY/ACP launch/connection, model request, reservation,
  submission or production write in this development. Historical
  lineage, rights, actual R04 transport and paired authority remain
  unverified. New authorization zero, maximum two prospective slots,
  provider usage UNKNOWN. R01-R04 OPEN, R05 BLOCKED, R06 NOT_AUTHORIZED,
  RELEASE HOLD.

### 2026-12-11 — CI #378 independently verified executable baseline freeze

- Freeze executable HEAD 634accc9ae811f0997c2b14b7fc924d0672c161e,
  tree 0116f66e8d2a264befee0dde2a12d54e091e0540, PR #31 OPEN Draft.
  Run 48698474135, attempt 1, completed SUCCESS 2026-12-11T02:40:23Z.
  Checkout eab9d139fab3859ee5cca6d91575ead18f67d809 has parents
  main 0b56dbec10c55c310e4e29cd357645af899c05ea and executable HEAD;
  untruncated recursive tree comparison: 202 tracked blobs, 83 product
  blobs, zero path/mode/blob differences. No main merge.
- Jobs: public-source-audit 149691720619 SUCCESS, Windows 149691794222
  SUCCESS, Ubuntu 149691794311 SUCCESS. Public snapshot 202 files,
  zero violations; FINAL_SCOPE_PASS changed=10 (cumulative);
  locked policy 0b7de28695968fe34d6f19cdb9100fb2dc9ee7b1 unchanged.
  Windows 937/937 passed, no skip/error/fail, 588.306s. Ubuntu
  927 passed, ten expected Windows-only skips, no error/fail,
  178.033s. Exact 937 unique test identifiers on each platform;
  compared with executable CI #374: 934 retained, three additions,
  zero removals or duplicate identifiers, unchanged skip set.
  PairedOfflineTests 39/39 each. Phase 5E 16/16 and 5F 7/7 each;
  remaining standalone synthetic preflights and all required jobs
  successful. The three profile-specific additions plus the selected
  integration and CLI tests passed on both platforms.
- Acceptance schema wp5_v9_ci_acceptance_v1, evidence_origin
  CI_JOB_LOG_STRUCTURAL_EVIDENCE. Exact ASCII log payloads (no
  reserialization): Windows 21118 bytes, SHA-256
  a898e99e5584a1e47995a8e358773fb06fadb60c256c4978930eea0e53b07be8;
  Ubuntu 2470 bytes, SHA-256
  88dcf44cc45d06eed8d9751cf9349fc3de7106f92d0690726db5b6b0adfc76a3.
  Independent SHA-256 calculation matches both unique declared hashes;
  all context and suite fields match actual logs and run metadata.
  All 20 Windows and one Linux raw records match nested evidence;
  independently reimplemented structural predicates match nine
  Windows checks and one Linux check, all true. Windows six fault
  scenarios pass; four journal kill stages pass (Linux before_worker);
  owned parent handle baseline 231, eight samples all 231, delta 0;
  disposable ledger consumed/reserved 2, remaining 1, reopen attempts 0.
  No unsafe affirmative live/approval/reservation/replay or model
  request fields found. These are synthetic fixture records, not actual
  AGY transport, external attestation or kernel-wide cleanup.
  No downloadable CI artifacts; evidence was retrieved from job logs.
  Independent re-evaluation did not rerun Native tests or the complete
  Python reducer. OFFLINE_REGRESSION_VERIFIED=UNIT_SUITE_PASS_ONLY,
  OFFLINE_IMPLEMENTATION_COMPLETE=REQUIRED_SCOPE_IMPLEMENTED_UNVERIFIED,
  offline_scope_exit=PENDING_EXACT_FULL_CI, FULL_WORKFLOW_CONCLUSION
  and PUBLIC_SOURCE_AUDIT=VERIFY_EXTERNALLY are intentionally
  non-promoting internal labels; this external review confirms exact
  full workflow and audit success. No regression correction needed.
- Executable baseline frozen at CI #378, not the subsequent
  documentation-only commit. TEXT_DET_MAX640_V1 is the selected
  explicit local acceptance profile; legacy identities remain intact.
  Local integration script ytr-ci378-max640-local-av-acceptance.py,
  64149 bytes, SHA-256
  c8e8c97ea578582d68e6f8cedbb1bbd68d02b3cc53313769ef1bbd594443bced,
  18/18 targeted tests (synthetic/fixture and returned report binding);
  local execution must remain pinned to the above executable tree.
  No additional diagnostic sweep required.
- Subsequent owner console reports actual max640 product OCR completed
  and reached semantic review after sealed bundle verification and
  evaluation/preflight calculation. This is preliminary local evidence,
  not final local acceptance: final report, independent quality and
  preflight disposition, semantic review and rights/lineage are pending.
  No inferred zero critical fabrication count or semantic PASS.
  Actual R04 distribution/billing/containment/attachment/session and
  current locked history remain required. No source, model, policy,
  workflow, production or main changes in this freeze record.
  New AGY launches/connections/requests/reservations/submissions 0
  in this documentation operation; authorized new slots 0,
  prospective maximum 2, provider usage UNKNOWN, actual transport
  BLOCKED. R01-R04 OPEN, R05 BLOCKED, R06 NOT_AUTHORIZED, RELEASE HOLD.

### 2026-12-11 — Actual max640 local baseline and comparison input preflight

- Owner-returned final local report local-av-acceptance-20261211-132954-b72652.json,
  20192 bytes, independently recomputed SHA-256
  d913efa837325d7c7272bd2f4ec871686fbe85560315e873fb0ca008b3eb1b65.
  Schema ytr_ci378_max640_local_av_acceptance_v1; status
  LOCAL_COMPARISON_INPUT_PREFLIGHT_PASS_REVIEW_REQUIRED. Executable
  CI #378 HEAD 634accc9ae811f0997c2b14b7fc924d0672c161e, tree
  0116f66e8d2a264befee0dde2a12d54e091e0540, verified product blobs 83.
  Prior documentation-only CI #379 (run 48712569408) workflow metadata
  SUCCESS; no independent full log audit of #379 in this record.
  Exact actual input SHA-256
  251a255998db93255da7635005b2cf48c697034357d269443347729be043a98a.
  Local report metadata-only CI gate is distinct from prior independent
  complete CI #378 log review.
- Actual execution finished 2026-12-11T04:29:54.541674Z, elapsed
  1980.094s, Paddle elapsed 774.5s. Job
  56618b85f03aabcfacc3a342b5a43152e700ebb365a7cb2eb1aea1d5002532f1.
  TEXT_DET_MAX640_V1, pinned 11 models, unchanged CPU4/FP32 and
  LOCAL_PINNED_MODELS_V1. Worker exit 0, 26 actual inference requests,
  382 sealed OCR records and paired checkpoint paths, no unmatched
  raw/checkpoint paths, no wait failure or abort. 356/382 retained
  observations reuse exact native-image results (93.19% reduction
  in requests versus one request per retained frame).
  Bundle manifest SHA-256
  9ce6241463701e7ac8ade54335963254568a1d8fcd09ba620bbf66783546bb08.
  Worker log 2883 bytes, declared SHA-256
  9987bef061e35989250c83561e869c473e5314fd599f59b8bd196c1458f9103a.
  RESOLVED_FOR_TESTED_INPUT for the reproducible phi.dll crash;
  exact C++ kernel unknown, no claim of universal stability.
- Native scan and Gold preserved: 9000 decoded, 382 retained,
  26 unique PNGs, 375 buckets, no policy gaps, seven reviewed
  frames, 11 required reference types, eight measured chart anchors.
  Migration imported zero OCR records, old job writes zero, no
  re-scan or Gold re-review. Frame index SHA-256
  6e07f13d5ccb0ac2730cacfbef75470d095da3f2dfd67b41c4ef946e7c91f472;
  Gold 5cb823954298a13bb92c25f8544206420254ad83576515ec8fb14c649f4fa311;
  migration b0da46e620288850396dc1db262d9851f10078c6eef46d4699583d709336b655;
  new pre-OCR seal cbb1fd944c50effeec38191c571b993357f320ce1bebebed26acfd0ff2b0ec50.
  Human Gold operator attestation preserved, identity not authenticated.
  Prior independent review compared report chain, migration/seal,
  seven observation groups, all 382 reconstructed observations and
  common score hash. Inspection JSON 90472 bytes, SHA-256
  4f61ce8684d442e3feade39eb4d0d5b9a287d81a305d8d246b40c72092ad11f5.
  Full raw OCR files, native PNGs, bundle manifest and worker log
  bytes not returned; local verification claims are not independent
  reexecution or direct validation of every underlying artifact.
- Actual common visual normalized CER 88/537 = 16.387337% (limit 5%);
  raw CER 103/541 = 19.038817%, WER 54/116 = 46.551724%.
  Salient >=1s 3/6, brief 0/1, missing frame windows zero.
  Exact typed correct/expected/predicted: slide 0/11/0, code 0/4/2,
  formula 0/2/2, formula tokens 47/57/81, terminal 0/2/0,
  table 8/8/8, table spans 7/7/7, visible cells 7/7/7,
  chart labels 14/16/17, chart axis labels 0/12/0,
  chart series 0/6/0, diagram 0/2/0. Calibrated points 0/6/0,
  precision undefined for empty predictions. Chart reference tick
  calibration successful, actual chart extraction failed. Preserve
  all original denominators, exact string and token distinctions,
  missing structure and uncertainty; no score inflation for similar
  formulas or visible unstructured text. Base threshold checks 6/20
  true, 14 false including unmeasured speech/fixture-marker checks.
  Speech PENDING_NO_ASR_OR_AGY, not an observed speech error rate.
  Local selected route NOT ACCEPTED. Common score SHA-256
  26135f5f3638b5545dc306c19e34911ef6ab694764cab1d3951efa520c74437a;
  local observations SHA-256
  e74e126515403a85ee0568bd8587cd3e76be3eddec12609e7e99577588c0a602.
- Architecture input preflight ready=true, blockers=[], no empty
  applicable references, missing windows, typed unit errors or chart
  references outside windows. local_quality_pass_required=false;
  actual_authority_verified=false. Under existing early feasibility
  exception, preserve this actual failed-quality P baseline for
  separated, joint and hybrid comparison; no repeated OCR, parameter
  sweep or additional diagnosis absent a concrete new defect.
  P semantic review unrecorded, critical fabrication count null,
  owner lineage and rights unverified, historical observation not
  a current locked snapshot, pair contract not created. No actual
  AGY operation or selection authority. Provider usage UNKNOWN.

### 2026-12-11 — Owner direction: personal-use source-faithful extraction scope reduction

Owner states that the purpose is personal video extraction and acquisition
of original text, and that security and safety features are to be excluded.
Record this as an explicit product-scope direction, not a request for new
security engineering or a declaration that previous operational gates passed.

Proposed narrow interpretation for the next explicit Scope Lock revision:
- Keep the single-video URL/local MP4 to chronological source-faithful
  speech and visible text/structure output, native evidence, honest gaps,
  objective scoring, export, and the bounded comparison needed to select
  the extraction route. Do not add summary or translation as substitutes.
- Exclude standalone security/safety product features and additional
  enterprise-style hardening, network isolation/firewall/adapter controls,
  elaborate trust/attestation or general security audit subsystems from
  the remaining personal-use product backlog. Retain existing historical
  implementation, tests and evidence; do not delete code as a byproduct.
- Distinguish extraction correctness and basic operational controls from
  optional product security features: source fidelity, no invented content,
  evidence identity, recoverability, input rights, explicit consent for
  external transfer or spending, no unintended duplicate submission, and
  existing bounded attempt budget remain relevant to the personal-use goal.
  Do not send independent Gold into extraction or conflate data with
  instructions; this is also evaluation validity. Do not infer permission
  to disclose private files or bypass provider/tool permissions.
- The precise change to mandatory R04/R06 evidence predicates, policy pin,
  executable dispatch contract and remaining acceptance criteria must be
  separately enumerated in a coherent scope amendment before any change
  to the active machine-enforced contract. Owner product direction alone
  is not an actual operation authorization. No claim that an excluded
  product feature has already been removed from the implementation.
  This append changes documentation only. FINAL_SCOPE_V4 remains active;
  current hard fence WP5_PAIRED_V2_ACTUAL_TRANSPORT_UNVERIFIED retained,
  actual launches/connections/model requests/reservations/submissions
  zero in this operation, new authority zero, prospective maximum two
  slots unchanged. R01-R04 OPEN, R05 BLOCKED, R06 NOT_AUTHORIZED,
  RELEASE HOLD. No main merge or actual provider operation.

### 2026-12-11 — FINAL_SCOPE_V5 personal extraction transition and shortest remaining path

Owner explicitly approved V5 design and repository transition after actual
max640 completion and preflight PASS. Policy pin 333b21c5bf6d71151c696d7375d7493287c0dae3,
transition base cadce1ce797b36cdc06f19b68b7687090da1a259, previous pin 0b7de28695968fe34d6f19cdb9100fb2dc9ee7b1.
Personal source-faithful speech/visible-text and structured extraction,
not independent security/safety feature development. Retire prospective
enterprise-style attestation, standalone isolation/firewall/adapter,
extra trust/audit and security diagnostic backlog. Existing historical
code, tests, ledger, evidence, optional modes and V2 hard fence preserved.
No blanket permission bypass or reinterpretation of unknown facts.
No change to quality targets, representative/long-run requirements,
two-slot budget, separate A/B approval, no retry/replay, exact input/
capture and Gold independence. No actual operation authorized.

Remaining shortest path, using existing work IDs only:
1. R04: implement a distinct prospective personal-use minimum manual
   readiness/dispatch contract using existing AV/WP5 modules and shared
   ledger lock/budget; review affected tests and full exact CI. Current
   wp5_tui_launch.require_paired_live_transport unconditionally blocks
   paired_production_append; V5 policy alone does not enable execution.
   Do not change old v2 behavior or fabricate its required evidence.
2. R04: combine existing P semantic review (critical count UNKNOWN),
   synthetic-source provenance/rights confirmation and no-submit
   installed executable/config/cost/attachment/session preparation.
   Lock-based relevant historical exclusion and exact binding, normal
   supported permissions and limited input exposure; no extra enterprise
   attestation or OCR repeat. Freeze common Gold/P and architecture/
   merge before A. Stop if actual supported boundary is unavailable.
3. R06 early feasibility: after actual readiness and separate A consent,
   one speech-only submission; review/settle A before separate B
   approval. B one joint AV submission. Preserve strict full/short trace
   capture; score A+P, B, B+P without third call. Owner selects simplest
   passing route; if none passes, blocked, no automatic retry.
4. R01-R03: only actual selected-route deficiencies, retain exact
   extraction quality metrics and native evidence. Reuse earlier
   representative data where valid, actual end-to-end and >=600s
   contiguous acceptance, pause/resume and export; no additional
   remote operation authorized by this plan.
5. R05 then R06 final: one consolidated exact CI/quality/integration/
   evidence review, actual remaining acceptance only with separate
   consent, explicit owner release. No security-specific exit.

CI #378 is last independently verified executable baseline; V5 changes
policy, checker and pin plus append-only documentation only. No product
implementation changes, no new workflow, no live approval, reservation,
launch, connection or request. R01-R04 OPEN, R05 BLOCKED, R06 NOT_AUTHORIZED,
RELEASE HOLD; provider usage UNKNOWN. Verify new exact policy transition
CI before any further implementation. No main merge.

### 2026-12-11 — FINAL_SCOPE_V5 exact CI #381 independently verified freeze

Policy/CI baseline HEAD 638c83f207cfbf583daec3fc04ab71be6655f092,
tree fdd09cd44add70887bc264d44156e72e98a1a601, V5 policy pin
333b21c5bf6d71151c696d7375d7493287c0dae3. Run 48716307958,
attempt 1, completed SUCCESS 2026-12-11T05:05:17Z. Actual checkout
b8492c02f64ed17a6ca2b02872169c908672073a, parents main
0b56dbec10c55c310e4e29cd357645af899c05ea and exact HEAD.
Untruncated recursive tree comparison: 202 blobs, 83 product blobs
unchanged from executable CI #378, no checkout path/mode/blob delta.
Only policy, agent instructions, checker, workflow pin and development
history changed since #378. PR #31 OPEN Draft, no main merge.

Public audit job 149751616527 SUCCESS, 202 files/0 violations;
FINAL_SCOPE_PASS changed=2 locked_policy=333b21c5bf6d71151c696d7375d7493287c0dae3.
Windows job 149751675532: 937/937 PASS, 743.285s.
Ubuntu job 149751675548: 927 PASS + 10 expected Windows-only skips,
138.475s. No failures/errors, identical 937 unique test identifiers on
both platforms and against #378; no additions/removals or skip drift.
PairedOfflineTests 39/39 each; max640 and existing selected integration
tests PASS; Phase 5E 16/16 and Phase 5F 7/7 each; all standalone
preflight and required workflow steps successful.

Exact ASCII WP5_OFFLINE_ACCEPTANCE log payloads, independently hashed:
Windows 21118 bytes,
e613eaf1c98823f6050f8a142f0d396edf5e741f2ca04f8de448f35b40315ec2;
Ubuntu 2470 bytes,
098c04a6112fb3086933a5acdd625275995766c6e539f936e90a6039bedfe817.
Unique payload/hash, CI context and suite counts match; 20 Windows
and one Linux raw evidence records exactly match nested evidence.
Independently re-evaluated nine Windows and one Ubuntu structural
predicates, all true and equal product checks. Six native faults,
four Windows and one Linux crash stages PASS; parent handle 231
before and all eight samples, delta 0. Disposable ledger consumed/
reserved 2, remaining 1, reopen attempts 0. No unsafe affirmative
live/approval/reservation/replay or nonzero request fields found in
the checked Acceptance objects. No downloadable artifacts; logs
are the evidence source. Independent structural re-evaluation is
not a second native execution or full Python reducer rerun.
Internal VERIFY_EXTERNALLY and PENDING_EXACT_FULL_CI labels remain
unchanged; this external review confirms exact full CI and audit.
No regression correction needed.

Freeze #381 as verified V5 policy/regression baseline; #378 remains
actual max640 executable evidence baseline. No additional OCR or
enterprise security development required. This record is documentation
only; the existing V2 transport fence remains closed. Prospective
personal manual contract requires actual supported client boundary,
separate explicit slot approval and real evidence, not supplied flags.
New actual launches/connections/requests/reservations/submissions 0,
new authority 0, prospective max 2; provider usage UNKNOWN.
R01-R04 OPEN, R05 BLOCKED, R06 NOT_AUTHORIZED, RELEASE HOLD.

### 2026-12-11 — R04 V5 personal manual preparation and supplied comparison integration

Primary R04; minimum distinct personal-use offline review contract.
No additional enterprise containment/billing/distribution attestation
subsystem. Existing V2 hard fence, old ledger semantics and two-slot
limit unchanged. Added personal configuration and owner notes, strict
source/executable/current locked history and frozen architecture
readiness, A-only candidate proposal (no B shortcut), personal stage,
strict shared Full/Short capture classifier and trace preimage validation,
separate personal observation review without fabricated V2 containment
fields. Common speech metrics and architecture score/merge reused;
personal review-only comparison preserves actual source and Gold binding,
native review and unchanged thresholds. Failed operational B blocks
route scoring, not a fallback. All supplied results are candidates,
not real receipts or dispatch authority.

Files: av_speech.py, wp5_tui_launch.py, wp5_release_acceptance.py,
wp5_authorization.py, test_av_speech.py, append-only DEVELOPMENT.md.
Targeted tests cover distinct config and review schemas, no permission
bypass, identical metrics, stage and trace tamper rejection, strict
Full Primary conflict rejection, A-only proposal and old hard fence.
Actual supported client boundary and durable shared writer still BLOCKED:
no caller flag or supplied capture can enable actual production writes.
No new parallel journal or budget. No actual launch, connection,
submission, reservation, model call, installation or OCR. Exact new CI
pending; no claim of offline or actual acceptance before verified
results. Remaining minimum actual readiness and live writer integration
must be based on supported client boundary evidence and separately
approved operation, not dummy evidence or unbounded security research.
R01-R04 OPEN, R05 BLOCKED, R06 NOT_AUTHORIZED, RELEASE HOLD.

Additional offline integration: production_controller.personal_manual_reduce
uses the existing paired_replay/paired_event synthetic state machine as
the single in-memory budget/order reducer. Exact personal record chain,
slot-specific proposal/consent, reservation, stage, intent, raw capture,
derived receipt, inactive settlement, result review and failed-A stop
are validated. No persistent personal ledger or production writer exists;
supplied rehearsal records cannot grant live authority. Read-only
personal_manual_comparison_rehearsal binds the completed structural
pair to existing common comparison scoring. Added six targeted tests
total, including full-primary positive/negative trace and both complete
and failed-A transaction. Production controller legacy functions untouched.

### 2026-12-11 — R04 CI #383 failed consent fixture and exact correction

CI #383 run 48733960058 attempt 1, HEAD
12094014065420421b3a145835b3142f76323734, checkout
7a3c5783d335bd5c00f786736847cf76b0f6e2e5, completed FAILURE
2026-12-11T07:25:57Z. Exact recursive tree comparison 202 blobs,
zero checkout differences. Public audit job 149809756372 PASS
202 files/0 violations; FINAL_SCOPE_PASS changed=8, V5 pin
333b21c5bf6d71151c696d7375d7493287c0dae3 unchanged.
Windows job 149809836544: 942 passed, one error, 927.150s.
Ubuntu job 149809836447: 932 passed, one error, ten expected skips,
162.998s. Both ran 943 tests; 943 unique identifiers each, identical
sets, all 937 previous CI #381 identifiers retained plus six new,
unchanged skip set. Five of six personal tests passed on both.

Only observed error: test_personal_transaction_reuses_budget_and_stops_failed_a
at APPROVE, auth.validate_paired_production_consent -> shared
transcript_controller.review_digest -> WP4_CONTROLLER_REVIEW_ATTESTATION_REQUIRED.
Exact fixture reason "synthetic only" is 14 characters, below the
existing 25-character stripped minimum. Correct only the fixture
to a descriptive synthetic reason; add explicit negative 14/24-character
cases and unchanged state assertions within the same test. Preserve
the actual validation, all product code, test count and assertions.
The original failure occurred before reservation; downstream parts of
the failed test were not reached. New full CI is required to verify
the fix and remaining state transitions. No local execution claimed.

Failure Acceptance payloads, independently recomputed exact ASCII hashes:
Windows 21041 bytes,
66bbeada61d3b2668fff15070947787494544808475c32737d2dc7e038a9a70c;
Ubuntu 2392 bytes,
c655a01969a0cddf76ef548c0d0b4ea106146741a338229bf2b9bfe63ac044f5.
Unique payloads and declarations match; 20+1 raw evidence records
match nested records. Independent structural predicates match all nine
Windows and one Ubuntu checks. No nonzero model request or unsafe
affirmative live/approval/reservation/replay fields in checked records.
Both correctly report unit_suite=null and OFFLINE_REGRESSION_VERIFIED
=FAILED_OR_UNKNOWN despite required_platform_evidence_complete=true.
Standalone preflights after unit suite skipped, no downloadable artifacts.
No false PASS or promotion. Independent log review is not a native
rerun. CI #381 remains verified policy baseline; CI #378 actual OCR
baseline unchanged. No actual AGY/ACP operation, approval, reservation,
submission, OCR or main merge; new authority zero, RELEASE HOLD.


### 2026-12-11 — R04 prospective shared personal manual Writer integration

Primary R04: immutable personal record reader and next-record validation,
prospective writer using the existing PAIRED_V2 exclusive path, controller
lock, and personal reducer's existing two-slot order/budget. No independent
journal or counter. Foreign/partial records, stale tips and noncanonical
bytes block. Readiness context reloads the exact preparation/history;
read-only personal-pre-a returns the A proposal (not consent), and
personal-status reads the structural chain without automatic continuation.
Exact supplied full/short trace file import reuses the existing classifier.
Existing comparison evaluation and V2 gate unchanged. New separate V5
transport gate remains unconditional until actual supported client evidence
and separate owner authority are established. Do not remove the gate merely
to make a synthetic record writable. No actual Writer activation claimed.
Files: production_controller.py, wp5_release_acceptance.py, wp5_tui_launch.py,
av_cli.py, test_av_speech.py and this append. Scope/CI policy unchanged.
Targeted regression cases cover exact shared journal reading, stale tip,
foreign format, tamper, no-mutation live gate, exact trace import and CLI
read-only routing. CI #384 exact remote HEAD e0649f285bf6663097d23f66ca07ee24b030fccf
reported success (run 48736946469); new full CI required, no local execution
claimed. Actual installed client boundary, operator rights/semantic evidence,
separate consent and actual activation remain blocked; comparison is still
structural only. New actual launches/connections/reservations/submissions 0;
provider usage UNKNOWN. R01-R04 OPEN, R05 BLOCKED, R06 NOT_AUTHORIZED,
RELEASE HOLD. No main merge.


### 2026-12-11 — R04 CI #385 independent regression review and offline Writer baseline freeze

Exact executable HEAD f65b4b3e115a57232a26d080a0595166b5ea80df,
tree ac764133f71954fd46597a60f3d44c4dea9c520b, CI run 48741583866
attempt 1, completed SUCCESS 2026-12-11T08:15:03Z. Actual checkout
03673c6a264bf2b38d440f87933a6eadab5a3744, parents main
0b56dbec10c55c310e4e29cd357645af899c05ea and exact executable HEAD.
Recursive tree responses untruncated; 202 blobs, identical path/mode/blob
sets between HEAD and checkout. PR #31 OPEN Draft; no main merge.
Public audit job 149834879147 SUCCESS, 202 files/0 violations;
FINAL_SCOPE_PASS changed=9 locked_policy=333b21c5bf6d71151c696d7375d7493287c0dae3.
All required standalone preflight steps successful on both platforms.

Windows job 149834943192: 946/946 PASS, 554.630s.
Ubuntu job 149834943191: 936 PASS + 10 expected skips, 129.907s.
Zero errors/failures; 946 unique test identifiers per platform, identical
sets. Against CI #384 (run 48736946469, Windows 943 PASS 715.764s,
Ubuntu 933 PASS + 10 skips 205.451s), all existing identifiers and skip
sets retained. Exactly three additions: test_personal_capture_file_import_is_exact,
test_personal_pre_a_cli_routes_read_only, test_personal_writer_blocks_before_mutation.
PairedOfflineTests 48/48 and personal tests 9/9 on each platform.
Existing transaction test includes canonical shared journal read, stale tip,
foreign format and noncanonical-record rejection. CLI routing test mocks
the readiness/status targets; it is not an actual local Pre-A execution.

Exact ASCII WP5_OFFLINE_ACCEPTANCE log payloads, independently SHA-256
recomputed and matched to unique declarations:
Windows 21117 bytes,
d4155048cde64dde89279ee0b04e07e240a74f1d4a38f836e6548bf0dd40dfb8;
Ubuntu 2470 bytes,
42a0eed69c9cbcb90eae85613ccc6d8abf5a1a40fd513487af6558ead56dd082.
Context and unit-suite counts match; 20 Windows and one Ubuntu original
evidence record exactly match nested evidence. Independent key structural
predicate checks agree with all nine Windows and one Ubuntu product
checks; this is not a complete Python reducer rerun or a second native
execution. Six native fault scenarios, four Windows crash stages and
one Linux crash stage checked. Parent handles 231 before and all eight
samples, delta 0. Disposable legacy synthetic ledger native attempts 2,
consumed/reserved 2, remaining 1, reopen attempts 0; not personal A/B
budget consumption. No nonzero request or unsafe affirmative execution,
approval, reservation, replay or fallback fields found in checked reports.
No downloadable artifacts; job logs are evidence source. Internal
VERIFY_EXTERNALLY and PENDING_EXACT_FULL_CI labels remain unchanged.

Freeze #385 as verified executable offline personal Writer integration
baseline. No observed regression requiring source correction. This
append alone is documentation, not verification of a subsequent CI run.
Actual personal_manual_append remains gated before mutation by
WP5_PERSONAL_ACTUAL_CLIENT_BOUNDARY_UNVERIFIED; legacy V2 fence unchanged.
Do not confuse structural state replay, supplied traces, mocked CLI or
successful CI with actual client-boundary evidence or a live receipt.
Remaining R04: supported installed-client manual boundary and distinct
actual readiness/approval/dispatch integration under the same lock,
exclusive journal and existing shared two-slot budget; exact full CI
and consolidated no-submit local Pre-A readiness before separate A consent.
No removal of gate based on caller booleans or synthetic evidence.
If no supported boundary is established, keep BLOCKED. No additional
security subsystem, OCR rerun, dependency sweep or new work ID.
New actual launches/connections/reservations/submissions/model requests 0,
new actual authority 0, provider usage UNKNOWN. R01-R04 OPEN,
R05 BLOCKED, R06 NOT_AUTHORIZED, RELEASE HOLD. No main merge.


### 2026-12-11 — R04 consolidated no-submit Pre-A observations

Primary R04 unmet criterion: the existing Pre-A CLI routes to the real
local preparation but CI #385 only tested its mocked routing. The report
also did not distinguish an exact frozen CI reference from the current
local checkout or explicitly list the actual evidence still missing.
Add a separate read-only Pre-A observation projection, without changing
the frozen readiness/proposal hash or any historical record schema.
Recheck the tracked checkout HEAD and cleanliness with local Git only
(no fetch, no AGY/ACP); report mismatch or unavailable, never remote CI
proof. Existing frozen preparation revalidation, source bytes, history,
P bundle, native index, Gold, rights and exact requested prompt/executable
identities remain bound. Report the supplied P semantic review separately
from local quality (passing P quality is not required before A).
Owner notes and supplied reviews are not authenticated receipts. Report
the actual client boundary, remote CI/scope review, rights/Gold and
cost/access/session obligations explicitly as unresolved, and the actual
readiness as BLOCKED_NOT_ACTUAL_READY. No change to the V2 or personal
live fence, existing shared journal, budget or capture/settlement rules.

Minimum files: wp5_release_acceptance.py, tests/test_av_acceptance.py,
this append. Extend the existing actual local synthetic MP4/bundle test
to exercise the real legacy inventory, frozen personal preparation,
actual Pre-A CLI and local executable hash check (fake executable bytes,
no client invocation); verify the proposal digest, no ledger mutation,
no additional OCR inference, and changed-executable rejection. Add one
unavailable-Git observation regression. Existing tests retained. Exact
new full CI and independent Acceptance review required; no local test
execution or actual user-PC readiness claimed by this commit.

At initial and repeat remote check CI #386, run 48743831343 for frozen
doc HEAD d8d623cffd9a9ffd0da68e326eccab4d0d4a7fd9, public audit and Ubuntu
jobs SUCCESS; Windows still in progress. No final CI #386 verdict here.
Historical media experiments and TUI/ACP candidate code do not establish
a currently installed supported manual attachment/session boundary.
Do not reuse permission-bypass arguments or infer effective access from
the sandbox label. The personal Writer remains BLOCKED until actual
supported boundary evidence and separate approval. No separate ledger,
new provider submission path, diagnostics or extra infrastructure.
Actual AGY/ACP launches/connections/reservations/submissions/model requests
0, new actual authority 0, provider usage UNKNOWN. R01-R04 OPEN,
R05 BLOCKED, R06 NOT_AUTHORIZED, RELEASE HOLD. No main merge.


### 2026-12-11 — R04 CI #387 independent failure review and fixture correction

CI #387 run 48745908184 attempt 1 completed FAILURE at
2026-12-11T08:47:45Z. Exact HEAD 8e2b9b9868a5b5bfa9d8004f8bcbda02c4f1071f,
checkout 592095c008e22b943057b96c926f608650931885; both trees
eb899983a8d09015456aff625a4c85c9469efe11, 202 identical path/mode/blob
entries, untruncated. Public audit job 149849323553 SUCCESS.
Windows job 149849419878: 947 tests, 946 passed, one error, 777.738s.
Ubuntu job 149849419902: 947 tests, 936 passed, one error, 10 expected
skips, 213.398s. Same error in both: test_paired_cli_real_local_bundle_supplied_capture_only
at real personal_manual_readiness, AGY_V2_PERSONAL_INPUT_PREFLIGHT.
All 946 previous identifiers retained (CI #385 and #386 both independently
re-extracted); exact 947 cross-platform identifiers, unchanged Ubuntu
skip set, one addition test_personal_pre_a_checkout_unavailable_is_not_ci_proof.
48 PairedOfflineTests and ten test_personal_* tests each passed.
Standalone preflights after the unit suite skipped. No artifacts.

Independent SHA-256 of exact ASCII Acceptance payloads matches declarations:
Windows 21041 bytes,
fb650bd1d144060676984e4473e9f0fdfccd292462cc9dfbd44c1d92038809f2;
Ubuntu 2392 bytes,
716a6cae8af04d58f456d740b88828f0491f18d858f05f63be878594243e2edb.
20+1 original evidence records exactly match nested records. Context
matches. All reported nine Windows and one Ubuntu checks true;
six fault records, four Windows/one Ubuntu crash stages, no replay,
eight parent handle samples all 231 (initial 231, delta 0), disposable
legacy ledger attempts/consumed 2/2, remaining 1, reopen attempts 0.
No unsafe affirmative execution, approval, reservation, replay or
fallback flags or nonzero model request fields found. Both unit_suite
null and OFFLINE_REGRESSION_VERIFIED FAILED_OR_UNKNOWN correctly preserved.
This is log evidence comparison and targeted structural review, not
an independent full native rerun or provider attestation.

Primary R04 correction: the existing synthetic integration video is
300s at 1 fps, hence its final decoded timestamp is 299000ms, but the
original brief Gold window starts at 299500ms. The actual Pre-A input
gate requires a retained frame in every reference window. This is a
fixture mismatch, not justification to loosen readiness. The precise
inner blocker was not printed in the failed job; source analysis
predicts MISSING_EVALUATION_FRAMES for w2. Keep the original fixture
and assert the negative real readiness/CLI rejection and absence of
proposal/journal. For the positive path, use a separate synthetic
Gold partition with the 500ms brief window beginning at the retained
10000ms periodic frame and a remaining long window; bind its new Gold
review and recomputed quality to a new contract. Assert all windows
have frames and the actual preflight is ready before the positive
CLI assertions. Reuse the sealed bundle, no additional OCR, preserve
old test assertions and test count. No production code changed.
Minimum files tests/test_av_acceptance.py and this append.
Closure requires new exact full CI and Acceptance review; local
execution not performed. No real AGY/ACP launch, connection, approval,
reservation, submission or model request. Actual client boundary still
unverified, no new authority, provider usage UNKNOWN. RELEASE HOLD.


### 2026-12-14 — R04 CI #388 independent regression acceptance and offline baseline freeze

Freeze the exact verified executable offline regression baseline, not an
actual Writer activation or release. CI #388 run 48748834708 attempt 1,
completed SUCCESS 2026-12-11T09:13:07Z. Executable HEAD
d84d96dbfbce846d9be7956f3a7b224c1ae1127f, tree
01393fc3b052e4ba40bc3e684a96d1c7a5b1bf48. Actual checkout
25540a72c9103b469bf5e93ae66a7c64d16f873c, parents main
0b56dbec10c55c310e4e29cd357645af899c05ea and exact executable HEAD.
Recursive trees untruncated; all 202 path/mode/blob entries identical.
PR #31 remains OPEN Draft; no main merge.
Public audit job 149859188683 SUCCESS, 202 files/0 violations;
FINAL_SCOPE_PASS changed=10 locked_policy=333b21c5bf6d71151c696d7375d7493287c0dae3.
All five post-suite standalone preflights and final summary steps passed
on both platforms. No downloadable artifacts; actual job logs are the
evidence origin.

Windows job 149859262002: 947/947 PASS, 1093.377s.
Ubuntu job 149859261988: 937 PASS + 10 expected skips, 176.537s.
Zero failures/errors. Independently extracted all 947 unique identifiers
per platform; exact matching sets, no additions/removals versus #387,
and unchanged Ubuntu skip identifiers. PairedOfflineTests 48/48 and
test_personal_* 10/10 on each platform. The prior failing
test_paired_cli_real_local_bundle_supplied_capture_only now passes on
both platforms, as does test_personal_pre_a_checkout_unavailable_is_not_ci_proof.
The corrected integration fixture asserts missing-frame Preflight
rejection/no proposal, a separate valid synthetic Gold partition,
real readiness/CLI execution, exact evidence binding, changed executable
rejection, unchanged ledger and no additional OCR inference. This is
synthetic integration, not actual user-PC or provider evidence. No
production source was changed by the #387 fixture correction.
Windows full-suite elapsed time increased from 777.738s to 1093.377s;
Ubuntu decreased from 213.398s to 176.537s. No confirmed product
performance regression; no unrelated optimization initiated.

Exact ASCII WP5_OFFLINE_ACCEPTANCE payloads independently SHA-256
recomputed against unique declarations:
Windows 21119 bytes,
173cd7d8c09f76f3701f20176bc3c27174b1a83a4e58efb09ae9b875047d1cda;
Ubuntu 2470 bytes,
c56ea998d6cf440fc0b17fac25c5963ca4611af585ac785388bf8bdb3b3f87ec.
Run/head/checkout/attempt and unit-suite counts agree. All 20 Windows
and one Ubuntu original evidence records match nested JSON records.
Separate key structural predicates agree with all nine Windows and
one Ubuntu checks: native success, six faults, owned job lifecycle,
anonymous pipe, journal transitions, crash recovery, disposable legacy
ledger, denied job attribute and bounded handles as applicable.
Four Windows crash stages and one Ubuntu stage verified; zero reopen
attempts. Native journal reserved/settled/remaining: 2/2/4, 5/4/1,
5/4/1 on reopen with zero new attempts. Disposable legacy ledger
attempts/consumed 2/2, remaining 1, reopen attempts 0. These are distinct
synthetic ledgers, not personal A/B consumption. Parent handles initial
231 and eight samples all 231, delta 0 (current parent scope only).
No nonzero request or unsafe affirmative execution/approval/reservation/
replay/fallback fields found in checked reports. Independent review
is log comparison, SHA-256 recomputation and key predicate re-evaluation,
not a full independent Python reducer rerun or native process rerun.
Keep original UNIT_SUITE_PASS_ONLY, VERIFY_EXTERNALLY,
PENDING_EXACT_FULL_CI and REQUIRED_SCOPE_IMPLEMENTED_UNVERIFIED fields;
external review does not rewrite the evidence or establish live authority.

Result: CI #388 INDEPENDENTLY VERIFIED for offline regression; #387
fixture regression closed. No new regression requiring source correction.
Document-only append freezes the verified executable baseline above;
a later documentation CI is a separate execution and not pre-certified.
CI #378 actual max640 P baseline and FINAL_SCOPE_V5 unchanged.
Pre-A observations/CLI integration verified offline, actual user-PC
Pre-A not run. R04 actual client boundary and actual shared Writer
activation, authority, settlement/review and comparison remain BLOCKED.
Retain WP5_PERSONAL_ACTUAL_CLIENT_BOUNDARY_UNVERIFIED and
WP5_PAIRED_V2_ACTUAL_TRANSPORT_UNVERIFIED; do not unlock from synthetic
fixtures, notes, hashes or booleans. Remaining work: supported manual
client boundary, distinct actual evidence/authority and shared Writer
integration, consolidated local preparation and separate Slot A consent.
No new ledger/budget, OCR rerun, expanded security subsystem or new
work ID. Maximum two new PROJECT_AGY_ATTEMPT_SLOT, concurrency one,
MANUAL, retry zero; Slot B separately approved only after actual A
settlement and independent REVIEW_PASS. New actual AGY/ACP launches,
connections, approvals, reservations, submissions and model requests
0; provider usage UNKNOWN. R01-R04 OPEN (R04 actual activation BLOCKED),
R05 BLOCKED, R06 NOT_AUTHORIZED, RELEASE HOLD. No main merge.


### 2026-12-14 — R04 consolidated no-submit personal preparation and remaining contract disposition

Primary work ID R04. Unmet concrete criterion: reduce the existing
history/prepare/architecture-prepare/personal-pre-a sequence to one
explicit local preparation, and cover the existing personal rehearsal
chain through common native-bundle comparison in the integration test.
No actual client boundary established by this change. The frozen #388
independently verified executable baseline remains historical; #389
run 49194327852 on documentation HEAD
f1fefd0b71dac12839481e6e6bed5e92c8f45420 completed SUCCESS. Original job
logs: public 151336615019 202/0, FINAL_SCOPE_PASS changed=10, checkout
2f5509c5efdb0b9d4e4e6ae9626957d9d54f3a8b; Windows 151336667470 947 PASS
1014.853s, Ubuntu 151336667402 937 PASS + 10 skips 223.572s, both
947 unique IDs. This is metadata and log summary verification of #389,
not a fresh full independent Acceptance hash/predicate certification.

New extract-export --paired-phase personal-prepare requires the
existing AV job id/root, original source root, existing shared
production root and separate private supplied review evidence root.
No prior contract hash is supplied to this phase. Example (placeholders,
not permission to operate):
    python -m ytresearch extract-export JOB_ID --root AV_ROOT --source-root SOURCE_ROOT --paired-production-root EXISTING_PRODUCTION_ROOT --paired-evidence-root REVIEW_ROOT --paired-phase personal-prepare

Exactly six named input files are read from REVIEW_ROOT:
- prepare.json: executable_sha256, code_head, ci_run_id, timeout_seconds
  (same existing preparation fields; expected current executable hash
  and exact separately reviewed CI candidate, no client launch).
- gold.json: existing reviewed Gold for the exact source; no re-review
  or Gold creation by this command.
- rights.json, gold-review.json, paddle-review.json: existing exact
  owner/human review schemas and hashes, no manufactured approval.
  The supplied P quality hash must match recomputed existing evidence
  quality; poor P quality alone is not a structural preflight veto.
- owner.json: schema wp5_personal_owner_notes_v1; owner,
  source_provenance_note, cost_setting_note, access_scope_note,
  manual_submission, sandbox, permission_bypass, no_extra_paid_usage.
  These are explicit supplied observations, not independent proof.
  Existing personal config validation enforces nonempty bounded notes,
  manual_submission/sandbox/no_extra_paid_usage true and
  permission_bypass false; no assumption of effective permission or
  billing. No caller-supplied history/config can replace derived values.

Reuse current controller lock then AV owner lock, terminal legacy
inventory, prior media exclusion, installed executable hash-only
resolve, exact existing prepare_artifacts and personal_config.
Private evidence root is disjoint from source/AV/production roots;
existing other root layout preserved. Derive canonical history/config
from current data, use sealed local source/bundle/native index,
predeclared reviewed Gold and P evidence. Validate both sidecars and
preflight before sealing. Only the existing prepare and
architecture-prepare AV sidecars are written; prior partial/conflicting
sidecars fail closed and are not repaired, exact sealed sidecars can
be reused. No production event/receipt, no OCR inference, no media
acquisition, no client launch or model request. Ordinary personal
Pre-A reopens and validates the sealed evidence and current history
after lock release; intervening inconsistency stops. Its proposal is
not consent and its checkout is an observation, not remote CI proof.
A new contract hash is returned; personal-status and personal-pre-a
remain unchanged for later read-only checks.

Minimum changed files: ytresearch/wp5_release_acceptance.py,
ytresearch/av_cli.py, tests/test_av_acceptance.py, this append.
Extend existing SelectedIntegrationTests fixture, retaining original
negative/positive Pre-A cases; assert consolidated negative missing
frame, permission bypass rejection, evidence root overlap rejection,
ignored caller history/config, exact same contract and both sealed
sidecars, no journal change, no additional OCR, changed executable
rejection. Add in-memory 14-record A/B rehearsal of existing reducer,
strict raw traces, review receipt binding, native crop binding and
common P/B/H comparison; assert quality-blocked candidate, no actual
settlement/authority, incomplete B chain and non-gold-blind review
rejection. No new work ID, format, ledger or test deletion. Closure
requires exact new full CI and independent Acceptance review; no local
test execution claimed.

R04 remaining disposition: existing structural proposal, approval,
reserve, stage, intent, capture, settle, review, shared journal replay
and capture-file import remain offline implemented; actual writer
integration remains deliberately dormant. Consolidated preparation
and comparison coverage are the current bounded offline changes.
Actual supported installed client access/attachment/fresh-session/
submission boundary, cost setting and source lineage/human evidence
cannot be independently accepted here. An actual versioned readiness/
authority and writer entry must enforce that accepted boundary before
any reservation or submission-capable action; no boolean, supplied
note, fixture or synthetic receipt can enable it. Do not claim the
remaining actual-dependent contract implemented or activate it merely
because offline CI passes. Keep both existing hard fences. Do not
repeat OCR, historical surveys, diagnostics or add a second budget.
R01-R04 OPEN, actual R04 activation BLOCKED; R05 BLOCKED,
R06 NOT_AUTHORIZED. Maximum two prospective shared project attempt
slots, one concurrent, manual, zero retry, separate B approval after
actual A REVIEW_PASS. No real AGY/ACP launch, connection, approval,
reservation, submission or model request; provider usage UNKNOWN;
RELEASE HOLD. No main merge.


### 2026-12-14 — R04 CI #390 independent failure review and JSONL fixture correction

CI #390 run 49209412631 attempt 1 FAILURE 2026-12-14T04:13:28Z.
HEAD cea2945931f4274c2ff4a07550c4f9630a975d9b, checkout
99f3b80e443d4587a3f67708e3fa9bfb1eff745d, both trees
9fee3a31b40c63a7d910b92b915149fc6a228478; exact 202 path/mode/blob
entries, untruncated. Public audit 151385331216 SUCCESS, 202/0,
FINAL_SCOPE_PASS changed=10 pin 333b21c5bf6d71151c696d7375d7493287c0dae3.
Windows 151385385100: 947 tests, 946 PASS, one error, 616.971s.
Ubuntu 151385385120: 947 tests, 936 PASS, one error, ten expected
skips, 222.408s. Exact 947 IDs each, unchanged #389 ID/skip sets.
48 PairedOfflineTests and ten test_personal_* each passed.
Five later standalone preflights skipped; no downloadable artifacts.

Both errors test_paired_cli_real_local_bundle_supplied_capture_only,
line 493, personal_capture_payload -> _trace_pair -> _trace_rows,
AGY_V2_PRODUCTION_TRACE_TURN_COUNT. New consolidated preparation
assertions preceded the failure; A/B comparison not yet validated.
The synthetic trace incorrectly used b.json_bytes (indent=2) for
each JSONL envelope. Fix only test fixture with compact json.dumps
UTF-8 per outer row; preserve inner response bytes. Assert exactly
two lines, exact response byte round trip, rejection of old indented
trace. No product parser, authority, receipt, scoring or fence change.
No test deletion or new methods. Closure requires exact new full CI
and independent Acceptance review; no local Python/native run claimed.

Exact ASCII Acceptance independent SHA-256 matches:
Windows 21041 bytes
b757d44685beb9e33b7d5bb97bec5737d521a57671cd23f1a81f5f461d326d86;
Ubuntu 2392 bytes
e810f099086e1e107597e733704cc2a1dd21bee1c2a2a53a76d38c66b03e5dbb.
All 20+1 raw records match nested JSON; separate key predicate
re-evaluation agrees 9+1 checks. Six faults, four Windows/one Ubuntu
crash stages, zero reopen attempts; parent handle 231 all eight
samples, delta zero. Synthetic legacy ledger attempts/consumed 2/2,
remaining 1; journal reserved/settled/remaining 2/2/4 then 5/4/1,
reopen 5/4/1 with zero new attempts. unit_suite null and
FAILED_OR_UNKNOWN retained; context exact; no unsafe affirmative
authority or nonzero model request fields.

Additional #389 independent review: Windows 947 PASS 1014.853s,
Ubuntu 937 PASS + 10 skips 223.572s; 947 exact ID sets.
Windows 21119 bytes SHA-256
7dd8d86335e81e14e97cdd58713c707e48ba6ae009206385e2d0fa5a83a31b5b;
Ubuntu 2470 bytes
fbbe6f69b5aec189007ed8f09dec51a7f551ff2069f54924b721381f18148a66.
Both hashes, 20+1 raw records, 9+1 key checks, context and suite
counts agree. Log/predicate review, not full Python reducer or
native rerun. Prior #388 frozen executable baseline remains;
#390 not accepted. Minimum tests/test_av_acceptance.py and append.
Actual boundary unverified; both hard fences retained. No new actual
AGY/ACP launch, connection, approval, reservation, submission or
model request. Two shared slots, one concurrent, manual, retry zero,
separate B consent after actual A REVIEW_PASS. Provider usage UNKNOWN.
R04 actual activation BLOCKED, R05 BLOCKED, R06 NOT_AUTHORIZED.
RELEASE HOLD; no main merge.


### 2026-12-14 — R04 CI #391 independent acceptance and offline integration freeze

Primary work ID R04. Closure criterion: exact full CI and independent
Acceptance review of the consolidated personal preparation and A/B
structural comparison integration, including the #390 JSONL fixture
regression. No new product defect requiring source correction found.
Document-only append; no new test methods or policy changes.

Executable HEAD 9f8ad89e0cf889a59a70e44ea01e7be3d19deaa7,
tree 62cd76155d7062f4df8b1356cc966e523151a295, parent
cea2945931f4274c2ff4a07550c4f9630a975d9b. Run 49217017694 (#391),
attempt 1, completed SUCCESS, updated 2026-12-14T05:23:44Z.
All three job logs identify checkout
0992d3c206fc0cf653ad767187bbeb9a98413618, whose tree equals HEAD;
checkout parents exact main 0b56dbec10c55c310e4e29cd357645af899c05ea
and executable HEAD. Recursive tree not truncated, 202 regular
100644 blobs, 11 directory entries, 213 unique paths. Locked policy
333b21c5bf6d71151c696d7375d7493287c0dae3 unchanged. AGENTS, scope,
checker, development and regression-test blobs match handoff.
PR 31 open draft, main unchanged. Public audit job 151409702227
SUCCESS; PUBLIC_SNAPSHOT_PASS files=202 violations=0;
FINAL_SCOPE_PASS changed=10. Windows 151409774702: 947/947 PASS,
875.674s. Ubuntu 151409774673: 937 PASS + 10 expected skips,
167.503s. Five independent post-suite preflights and final summary
successful on both. Exact 947 unique test identifiers extracted from
each of eight #388-391 platform logs; identical sets, no added/deleted
methods, identical Ubuntu skip set. PairedOfflineTests 48/48 and
test_personal_* 10/10 per platform. No downloadable artifacts.

Exact Acceptance JSON and declared SHA-256 each unique per log.
Independently recalculated SHA-256 over original UTF-8 JSON bytes
(no terminal newline); implementation checked against SHA-256 abc.
Windows 21118 bytes:
bc9468865b8ec6268fcbe10647d18040c4ae19bd922eedb37095b38bc8a1514e
Ubuntu 2470 bytes:
dd377f686562829f0940d3d23ab9fa1f2a5498345f020c9342b5299a0839e38e
All 20 Windows and one Ubuntu raw evidence objects match their
nested JSON, preserving array order; separately evaluated nine
Windows and one Ubuntu key structural predicate groups all pass.
Six ConPTY fault scenarios, four Windows and one Ubuntu crash stages
confirmed, zero new reopen attempts. Parent handles before 231, all
eight samples 231, delta 0. Disposable legacy ledger native attempts
2, consumed/reserved 2, remaining 1, reopen attempts 0. Synthetic
journal first reserved/settled/remaining 2/2/4, final 5/4/1,
reopen 5/4/1 with no new attempt. No actual authority, reservation,
replay, fallback, production ledger modification or nonzero model
request in checked evidence. Context and unit-suite counts agree.
Acceptance retains UNIT_SUITE_PASS_ONLY, VERIFY_EXTERNALLY,
PENDING_EXACT_FULL_CI, ACTUAL_AGY_TRANSPORT_VERIFIED UNKNOWN,
LIVE_EXECUTION_AUTHORIZED false, RELEASE_READY false, provider
usage UNKNOWN and release HOLD. External full workflow reviewed
separately; no claim of actual transport, full independent Python
reducer rerun or native process rerun.

Both platforms pass
test_av_acceptance.SelectedIntegrationTests.test_paired_cli_real_local_bundle_supplied_capture_only.
Review of exact test source confirms consolidated personal-prepare,
negative preflight/owner/root/identity controls, canonical history
and configuration, compact two-row JSONL, exact response bytes and
rejection of pretty trace, 14 in-memory A/B transitions through
REVIEW_PASS, native frame/crop binding, common P/B/H comparison
retaining BLOCKED_QUALITY, incomplete B and non-gold-blind review
rejection, unchanged production inspection/manifest and unchanged
single synthetic OCR call count. Fixture failure #390 closed.
Freeze #391 as verified executable offline integration baseline;
this documentation commit and its later CI are separate, not
pre-certified. Structural rehearsal is not actual Writer activation.

R04 offline integration verified. Remaining actual local Pre-A inputs
and review: locate existing #378 source/AV bundle/private evidence and
shared production root, validate exact known hashes and inventory;
reuse actual P, no new OCR or video. Existing personal-prepare is
the consolidated local entry, with six supplied evidence files.
Actual owner rights/provenance, Gold/P semantic review, supported
installed client boundary, cost/access/fresh session/attachment
observations still required. Do not create affirmative evidence
from handoff, fake values, executable hash, or synthetic receipts.
No client execution for static discovery; any live no-submit
observation requires separate authorization and any submission-capable
action requires prior durable slot approval/reservation/intent.
Actual readiness/authority and shared Writer integration BLOCKED
until supported boundary accepted; retain both personal and V2 hard
fences. No scope expansion or generic extra infrastructure.
R01-R04 OPEN (R04 actual activation BLOCKED), R05 BLOCKED,
R06 NOT_AUTHORIZED. Maximum two shared PROJECT_AGY_ATTEMPT_SLOT,
concurrency one, MANUAL, retry zero; separately approve B only after
actual A REVIEW_PASS. New actual AGY/ACP launches, connections,
approvals, reservations, submissions and model requests zero;
provider usage UNKNOWN; RELEASE HOLD. No main merge.


## 2026-12-14 — FINAL_SCOPE_V6 owner-approved minimal product completion

- Owner approved recommendation A (development exclusions, consolidated verification, combined representative coverage, conditional limited personal pilot, anti-overdevelopment contract). Policy: FINAL_SCOPE_V6 / PERSONAL_EXTRACTION_SCOPE_V2 / MINIMAL_PRODUCT_COMPLETION_V1.
- Exact transition parent `e466c85fb0db63a854cbf99b5a2b14e2b19b4cec`; historical V5 pin `333b21c5bf6d71151c696d7375d7493287c0dae3`; V6 policy pin `57586e660aeb37ff9f94960d2eaa23af83323267`. Policy commit exactly FINAL_SCOPE.md, AGENTS.md and check_final_scope.py; activation exactly two workflow pin literals and this append. No product/test/dependency change, deletion, or wider allowlist.
- CI #391 independently verified execution evidence remains applicable to unchanged code/tests/dependencies: #391 to parent tree differs only DEVELOPMENT.md. CI #392 run 49223543010 SUCCESS (all three jobs; metadata/steps, not independently re-audited raw Acceptance). V6 exact scope and standard CI pending at activation; no claim of PASS yet.
- Only R01-R06; existing Linear BAK-2/3 -> BAK-4 -> BAK-5/6 -> BAK-7. Reuse exact existing evidence, complete minimum manual Writer, select one passing route, correct only observed deficiencies, consolidate acceptance and stop at closure. No separate security/enterprise/automation work or redundant research. Existing quality thresholds, three-group actual coverage and contiguous >=600s full acceptance unchanged; combined video evidence permitted. LIMITED_PERSONAL_PILOT requires separate owner acceptance after actual passing pair, is not release or extra operation authority.
- All historical contracts, both hard fences, two-slot sequential MANUAL/retry-zero shared budget, ordinary supported permissions, explicit consent and data fidelity preserved. New AGY/ACP launches/connections/approvals/reservations/submissions/model requests/acquisitions: 0; provider usage UNKNOWN. No main merge or release; HOLD.


## 2026-12-15 — R04 minimum manual stage/capture ordering (BAK-3)

- Exact previous CI #393 SUCCESS and prepared contract adb963985d37a526d9511144045159624f8fc359e977ce62f059baac8f268ace retained as historical preparation. User's approved single empty CLI observation: 1.5.16, Pro, Carbon/High, default, non-workspace access off, request-review, AI credits off; exit 0, one new brain directory (160->161). Provider internal requests UNKNOWN. No repeat diagnostic.
- Concrete gap: personal v1 STAGE required an already observed media-envelope digest before INTENT; current observation does not establish that envelope before any attachment-capable action. V2 candidate record schema separates intended media binding from observed post-intent capture, preserves v1 semantics and existing shared synthetic state reducer/budget. Capture must match all planned identity fields and existing exact full/short trace rules. No inferred envelope or actual delivery proof. Reuse native uniquely-fresh session/trace discovery and stable pair checks for the read-only personal candidate import; legacy paired gate and behavior retained. No new journal, runtime entry, dependency or automatic dispatch.
- Affected: wp5_tui_launch.py, production_controller.py, tests/test_av_speech.py. Add focused ordering/mixed-version/mismatch and native session missing/mixed-directory/changed/ambiguous regression checks. Exact CI pending; no PASS claimed. Existing preparation remains immutable; new code HEAD/CI must be rebound through existing preparation before actual use, not relabelled.
- Actual MP4 envelope/raw attachment correspondence, supported pre-dispatch boundary and actual shared Writer authority remain BLOCKED. Both hard fences unchanged. New actual approval/reservation/submission/AGY/ACP execution or connection/model requests 0. No release or main merge. Stop before unsupported live implementation.

## 2026-12-15 (KST) — FINAL_SCOPE_V7 policy transition (R04 prospective governance)

- Owner explicitly approved FINAL_SCOPE_V7 / AGY_PRIMARY_PERSONAL_EXTRACTION_V1 and continued exclusion of development not directly contributing to actual product completion. Preserve MINIMAL_PRODUCT_COMPLETION_V1. Policy parent 8c9fc7e58ec0db0dc8c49a81e21e0cccef162187; V7 immutable policy pin 81515d8bc4de0fd2b099e275339ce8fc54d45ab6; prior V6 pin 57586e660aeb37ff9f94960d2eaa23af83323267 retained as historical. Policy commit changes exactly FINAL_SCOPE.md, AGENTS.md and check_final_scope.py; activation changes exactly two workflow pin literals and appends this record. Existing 29 allowed paths, prior history, all tests, evaluator/thresholds/denominators and original V1/V2 prompts/contracts preserved.
- AGY primary speech and audiovisual source extraction; Python deterministic preparation, source/native evidence, shared ledger/lock, original response capture, independent evaluation, existing timeline/checkpoint/export. Existing PaddleOCR only conditional supplement. JOINT_AGY preferred if all criteria pass; HYBRID_AGY_PADDLE conditional on complete B capture and passing speech; no automatic SEPARATED fallback. Exact three V7 prospective prompt blocks preserved in policy, common bytes and evaluator-compatible contract specified; runtime constants, SHA-256 binding and actual quality are not implemented or verified by policy transition.
- Reuse independently verified CI #394 (Windows 949/949, Ubuntu 939 + 10 expected skips) as historical executable evidence, not V7 CI PASS. New exact policy scope and standard CI required; pending at commit time. Reuse existing media/Gold/native/P/pre-A; exact V7 rebinding required before actual use.
- BAK-2 remains Done; BAK-3 In Progress / actual BLOCKED; BAK-4..7 backlog. Actual ordinary permissions, MP4 dispatch boundary and actual input/session/full response correspondence remain unestablished. Both existing hard fences remain; late session binding V3 design only. No new diagnostic sessions, synthetic writer rehearsals, research sweep, infrastructure or losing-route optimization. Only mandatory existing R01-R06 criteria with concrete defect, reuse-insufficient reason, minimum files/tests and finite closure evidence.
- Shared PROJECT_AGY_ATTEMPT_SLOT remaining 2, unapproved; MANUAL sequential retry 0, A SPEECH_ONLY then actual independent REVIEW_PASS and separate B approval before B JOINT_AV. New actual AGY/ACP launch/connection/approval/reservation/acquisition/submission/model request/diagnostic launch authority 0. Provider usage UNKNOWN. No main merge or release; RELEASE HOLD.

## 2026-12-15 (KST) — CI #395 independent acceptance and V7 offline baseline freeze (R04)

- Owner requested formal recording and freeze of the independently accepted V7 offline policy-transition baseline, not actual Writer activation. Executed HEAD 677a4c18bcb21133f01fe781c56ccbe9b3f70f18, tree f18466e06e27a42df12d0bbe93ce97bbcb32d681; PR #31 merge checkout 168fb2a2f13ad29765b1eda177c2fc33b580279f, no content changes relative to executed HEAD. Main 0b56dbec10c55c310e4e29cd357645af899c05ea unchanged, PR OPEN/Draft. Immutable V7 policy pin 81515d8bc4de0fd2b099e275339ce8fc54d45ab6. [CI #395](https://github.com/mozzibara/youtube-ai-research/actions/runs/49477213339), run 49477213339 attempt 1, final 3/3 SUCCESS. Public-source job 152311610331: PUBLIC_SNAPSHOT_PASS files=202 violations=0; FINAL_SCOPE_PASS changed=2 at exact V7 pin.
- Independent review of actual job logs (Windows 152311676229; Ubuntu 152311676162): Windows 949/949 PASS in 780.256s; Ubuntu 939 PASS + 10 expected skips in 143.310s; zero failures/errors. Each OS has 949 unique test identifiers, exact same set as CI #394, no added/removed tests or altered skip set. PairedOfflineTests 50/50, personal-related 12/12 each. FFmpeg/compile, WP4 ledger, WP5 12/12 synthetic settlement, Phase5E 16/16, Phase5F 7/7 and Phase5D zero violations passed. Longer test runtime alone does not establish a product regression; no product source/test/dependency changes and no extra performance diagnostic.
- Exact ASCII WP5_OFFLINE_ACCEPTANCE JSON from job logs independently hashed, matching declared SHA-256: Windows 21118 bytes 10594c921e5cedf8dd99fcf4c28d0c43a6a0269d01e3ae536e9f81886548cbd9; Ubuntu 2469 bytes 76813d3d4cbec1319635cc4841f5ded67b640deb09dfbc6ef3f0d47d6ea025d0. Context run/attempt/head/checkout and unit-suite totals matched; required platform checks Windows 9/9, Linux 1/1. Raw log records matched aggregated evidence (20 Windows + 1 Ubuntu); no separate artifact ZIP, log-based structural contract. These are integrity/consistency checks of CI evidence, not independent proof of provider delivery or live capability. Prior independently reviewed evidence and legacy tests retained.
- No new regression defect identified, no fix or test changes required. Freeze CI #395 as the independently verified executable and V7 policy baseline. This owner-requested documentation-only append is not a new executable baseline or a new CI PASS claim. Reuse #395 only after exact non-document content identity is confirmed; record documentation HEAD and any automatically triggered CI metadata separately. Do not repeat historical audits solely because of this append. [Linear BAK-3 review](https://linear.app/bakedsubak/issue/BAK-3#comment-a293985a-ccf4-4b17-9d8c-124dbf653439).
- V7 policy/three prompt sources accepted as governance only; runtime prompt hash binding, actual extraction quality and actual Writer remain unimplemented/unverified as applicable. BAK-2 Done, BAK-3 In Progress / actual BLOCKED, BAK-4..7 Backlog. Decisive remaining boundaries: actual ordinary access/permissions, supported MP4 attachment and dispatch-capable action, actual input/session/full original Capture correspondence. Late Session Binding V3 DESIGN_ONLY; both hard fences preserved. Existing Pre-A evidence reused, exact future versioned preparation rebind required. No additional diagnostics, speculative implementation or redundant validation. Shared remaining A/B slots 2, unapproved; new actual AGY/ACP execution, connection, approval, reservation, acquisition, submission and model requests 0. Provider usage UNKNOWN. RELEASE HOLD. No main merge or actual R04/R05/R06 closure claimed.

## 2026-12-15 (KST) — R04 V7 exact prompt preparation (offline-only)

- Owner requested only essential permitted offline implementation. CI #396 run 49483122714 final 3/3 SUCCESS (metadata and job steps checked); document-only baseline reuses independently accepted #395. Primary R04/BAK-3 gap: approved V7 common/A/B were policy text only; legacy preview/validate and trace hashes intentionally bind different prompts. Do not overwrite legacy bindings or treat new prompt preparation as actual readiness.
- In av_speech.py embed exact three policy blocks, assemble BOM-free UTF-8 LF common and final A/B, hash and bind them in distinct av_personal_v7_prompt_preparation_v1 to existing verified legacy contract/architecture, exact job/media/window, requested Carbon/High and candidate current checkout/CI identity. New personal-v7-prepare sidecar uses existing no-clobber manifest, not a new journal. Legacy contract validators remain unchanged and reject the V7 preparation schema.
- Existing extract-export --paired-phase personal-v7-prepare uses supplied prepare.json (same four fields, current code_head/ci_run_id, unchanged executable_sha256/timeout_seconds), existing --paired-contract-sha256 for the historical prepared contract, existing separate evidence/source/AV/production roots, controller and AV job locks, existing personal context checks and local tracked checkout MATCH. Only new prompt preparation sidecar is written; reuse prior media/Gold/native/P/history/architecture; no scan/OCR/AGY or production records. Candidate CI identity is not remote CI proof; actual readiness, semantic/rights/permission/session/cost and separate approvals remain blocked.
- Affected: av_speech.py, wp5_release_acceptance.py, av_cli.py; existing test_av_speech.py (policy exact bytes, hashes, distinct legacy identity, tamper/no-clobber) and test_av_acceptance.py (existing local fixture/CLI, checkout mismatch, idempotent sidecar, legacy preservation). Exact full CI pending; no test success claimed at commit time. No synthetic Writer rehearsal or live Writer implementation. Stop after prompt preparation; actual trace/approval/settlement integration only if supported actual client boundary is established. General variable-duration/AV chunk and selected-route bundle integration deferred until route selection. Both hard fences unchanged, A/B remaining 2 unapproved, new actual launches/connections/approvals/reservations/acquisitions/submissions/model requests 0, provider UNKNOWN, RELEASE HOLD.

## 2026-12-15 (KST) — CI #397 independent acceptance and R04 V7 offline prompt baseline freeze

- Owner requested formal recording and freeze of independently verified CI #397 and completion of eligible offline work before actual testing. Executable HEAD 02252e8052d57080b328caba54c6e1fe52363d91, tree bc853624d253d06dd38f7380f9aa5150b16b647f; actual PR #31 checkout c0e2bbe54e73199dcb12e42a5345999d602bf136 (zero content diff), Main 0b56dbec10c55c310e4e29cd357645af899c05ea unchanged, PR OPEN/Draft. Immutable V7 pin 81515d8bc4de0fd2b099e275339ce8fc54d45ab6. [CI #397](https://github.com/mozzibara/youtube-ai-research/actions/runs/49487334565), run 49487334565 attempt 1, 3/3 SUCCESS. Public job 152345175280: PUBLIC_SNAPSHOT_PASS files=202 violations=0; FINAL_SCOPE_PASS changed=7.
- Independently compared raw job logs: Windows 152345262410, 951/951 PASS in 1059.475s; Ubuntu 152345262560, 941 PASS + 10 expected Windows-only skips in 128.119s. Zero errors/failures. Compared against #396: 949 unique prior IDs retained, exactly two new tests (test_v7_prompt_bytes_match_locked_policy, test_v7_prompt_preparation_binding_no_legacy_authority), both PASS on each OS; expanded test_paired_cli_real_local_bundle_supplied_capture_only PASS. PairedOfflineTests 52/52 and existing personal-named tests 12/12 each. Identical skip set. FFmpeg/compile, WP4, WP5 synthetic 12/12, Phase5E 16/16, Phase5F 7/7, Phase5D zero violations PASS. No proven product performance defect from CI elapsed time alone.
- Independent SHA-256 of exact ASCII Acceptance JSON: Windows 21119 bytes 2ac8b76dd83e41f37335e298be0311d1815a847c7325f2a629ba857732ce7c11; Ubuntu 2470 bytes 8bb61537d52e20bfea74ea32dcdd65135acbe9b86d6d9768b69066d8a9354ac4. Both match declarations; exact context/run/attempt and unit counts match; required checks 9/9 and 1/1 true; raw records 20+1 all match aggregates. Log-only contract; no ZIP. Structural evidence only, actual transport BLOCKED/UNKNOWN, provider UNKNOWN, no live authority or release. [Independent review](https://linear.app/bakedsubak/issue/BAK-3#comment-a258328c-6525-4215-adb6-f6c751d4fd0e).
- Freeze #397 as independent executable baseline for the implemented V7 prompt preparation only. No identified regression or corrective commit. This append does not claim a new executable CI PASS. Reuse #397 for identical non-document inputs after exact diff verification. Actual user-PC V7 sidecar not created; actual support, Capture/approval/Writer integration and selected-route extraction/export/quality remain open. No policy relaxation, new live approvals or reservations. Remaining A/B slots 2, unapproved; AGY/ACP launches, connections, acquisitions, submissions and model requests 0; RELEASE HOLD.

## 2026-12-15 (KST) — V8 simple manual product and consolidated practical trial

- Owner explicitly redirected to personal local completion, AGY capability determined by actual test, not documents, and excluded standalone safety/security and independent regression acceptance. V8 policy pin 0acf9c276a31833b5a99b55999cf2aff261f80cc; V7 and CI #397 baseline retained historically. Primary R03 missing product path: existing bundle/checkpoint is OCR/archived speech only and legacy Writer blocked. Added simple distinct manual job path in existing av_product.py, av_bundle.py, av_cli.py, av_speech.py. No new module/dependency, no AGY/ACP dispatch or old fence bypass. Exact original single <=300s MP4 copy, longer native-size FFmpeg chunks, actual duration-only prompt and parser, operator-supplied raw response, chronological text/typed output, CSV/frame images, explicit partial/invalid/missing outcomes, file-based pause/resume and output versions. Existing legacy parser default and research path remain. New V8 practical trial uses one existing fixture JOINT_AV manual submission within prior two-attempt cap; no extra attempts/automatic retry, no new live authority exercised here. No claim of old settlement or independent quality. Existing automatic CI may run, no extra independent regression gate/audit. Practical trial pending user PC; release HOLD. No local AGY execution or actual results claimed.

## 2026-12-15 (KST) — V8 actual JOINT_AV response format recovery

- Actual trial 300s fixture SHA 251a255998db93255da7635005b2cf48c697034357d269443347729be043a98a; operator reports ONE, MP4 SUPPORTED, Carbon/High, no new calls. First clipboard captured prompt; recovery ZIP v8-practical-trial-recovery-20261215-084014-361.zip preserves actual operator-copied answer 8465 bytes SHA 98c5274caefbf6a4829d08dcaee5701a9a64c079e933fa0c032dab6707b53b39. Export ran but strict JSON invalid; physical wrapped strings 3, unescaped text/frac/begin/end commands 4, matrix row separator 1. Origin (model vs clipboard) unverified. Actual defect R03, fixed only V8 manual import: strict first, bounded observed-format recovery on JSON syntax error, reparse exact existing schema, original raw unchanged, derived normalized response and explicit change report in bundle; inferred matrix formatting review required. Isolated replay of actual supplied raw yielded 25 speech events (12 spoken), 6 visual events, all typed families populated. No content accuracy claim or AGY retry. Legacy parse/manual strict parser unchanged, no new module/dependency. Windows actual export/Gold metrics pending using saved raw and new code. Existing research Writer/fences unchanged. User-directed no independent regression gate. One initial attempt used by operator report, provider internal usage UNKNOWN, release HOLD.

## 2026-12-15 (KST) — V8 practical product export and observed brief text omission

- User-returned v8-practical-format-result-20261215-084601-915.zip: actual Windows HEAD 1b446a590048a218f8ccc688d4384a5f7e4f1eab, original response SHA 98c5274caefbf6a4829d08dcaee5701a9a64c079e933fa0c032dab6707b53b39 (8465 bytes), normalized SHA bc803432f2dac18c03720938e4b273d9223f648d3505a0f41f7001b31a8aa4c6 (10913 bytes). All 28 manifest artifacts matched, 25 speech events (12 SPEECH, 95000ms claimed), six visual events, six PNG, table and chart CSV. COMPLETE response; MANUAL_EXPORT_PARTIAL_OR_REVIEW_REQUIRED due to documented format recovery, not a failed export. Six returned frames match main semantic content. No additional submission. Existing helper did not score (NOT_SCORED_NO_VALID_RESPONSE_OR_REFERENCE); exact cause unconfirmed. Independently recomputed CER/WER using prior gold-reviewed.json text and existing NFC/whitespace/edit-distance semantics: speech normalized 56/907=6.1742%, raw 67/907=7.3870%, WER 14/175=8%; screen normalized 55/537=10.2421%, raw 67/541=12.3845% with prior seven sampled windows. Whole reference audio timing and full original index/calibration were not reverified. Table/spans 8/8 positions and 7/7 anchors, chart series 6/6 exact value matches, not pixel-calibration claim.
- Concrete R01 defect: archived sampled local OCR observation at 49600ms contains extra line (Validation complete) absent in AGY 0..50000 event; Gold brief state 49600..50000 missing. Existing Paddle already observed it; no full OCR development or replay. Implemented optional same-source existing OCR bundle reuse in av_bundle.py / av_product.py / av_cli.py, append-only line changes with matching previous baseline, separate reviewable observation and native image, original AGY result unchanged. No Gold used in merge, no invented interval, no automated fallback. README usage. Actual Windows supplemented export pending; no claim all brief scenes detected or quality now passing. Default working export retained. One operator-reported trial used, no further AGY request. Release HOLD pending owner acceptance.

## 2026-12-16 (KST) — V8 practical local supplement confirmed and general-video user flow

- Owner-returned Windows execution at 58c1aac619af4d72b0ce06f5630431d09a1477c7: manual export b3f4b0e2a74b3d06681d, 25 speech / 6 visual / 6 primary frame images, local_text_candidate_count=1, zero program model requests. Actual supplemental-text.json confirms f000063 at 49600ms, frame SHA 908a3d79de9fc3905bc896fe2b49f2acb0bccb17551b6e080d7f7304d91c55f7, text "검증완료/Validationcomplete"; prior Gold has spaces, so semantic addition confirmed, exact whitespace not restored. Same local job 56618b85f03aabcfacc3a342b5a43152e700ebb365a7cb2eb1aea1d5002532f1, manifest 9ce6241463701e7ac8ade54335963254568a1d8fcd09ba620bbf66783546bb08. No new OCR or AGY in that test.
- R03 remaining general-video workflow: existing manual export accepts explicit --paddle-root and --source-root to create/reuse/resume the same-source existing local OCR checkpoint with TEXT_DET_MAX640_V1, 800ms requested sample and 3000 retained-frame limit. No automatic fallback, no extra model requests. Prior --local-visual-root/--local-visual-job remains usable and mutually exclusive with new OCR. AGY original preserved; additions remain review candidates. New general-video execution not yet observed. Single PowerShell helper guides URL download consent or local MP4 preparation, per-chunk manual capture, pause/resume and optional local supplement. No new module, dependency, top-level CLI command, or research gate. Existing 300s trial remains one operator-reported attempt; no new operation here. Main unchanged, release HOLD pending owner acceptance.

- Delivered single launcher ytr-personal.ps1; canonical identical ASCII/LF script embedded in README, 10792 bytes SHA-256 79937f86cab703511365165f6b8733b6fcd3443f4078eba3cbbb2016884211d4, product code pin c11d677ddeca8af6a52d0fe9d691c22ae85034fb. Default source/output directories are private local siblings, no new repository path. Explicit G/C/F/S/P/E flow prevents the observed prompt-as-answer error and does not overwrite clipboard automatically on resume; invalid previous copies retained. Existing 300s Windows results unchanged; no Windows execution of new launcher, no new general source/OCR trial, no AGY/ACP operation. No separate regression/security review performed.

## 2026-12-16 (KST) — actual YouTube use, AGY media size limit

- Owner Windows log: launcher c11d677ddeca8af6a52d0fe9d691c22ae85034fb downloaded a YouTube video and prepared 615366ms / three chunks. Actual AGY attachment rejected 81121057 bytes against 52428800 maximum. No successful submission reported for that rejection; provider internals unknown. Concrete R03 fix: version new manual preparation identity with AGY_50MIB_CAPPED_CRF_V1, actual per-clip 50MiB size check, reuse smaller existing clips, reencode oversized clips from original source using capped CRF15 with 48/44/40MiB bitrate targets and unchanged resolution/timing/optional audio. No truncation or new AGY call. New job preserves historical jobs and responses; no automatic response migration. Existing downloaded acquisition reused. Reencoding may reduce visual fidelity; actual quality and new Windows preparation pending. Original 300s trial evidence preserved. No new dependencies or security/regression gate. Main unchanged, release HOLD.

- Updated canonical launcher ytr-personal-v2.ps1 (11184 ASCII/LF bytes, SHA-256 b3e156dd9bd10865ae90616342e1e3939624f55cdfadc73b8dc9257e08a132a6), pin 59040e2212249b9989ab0e4b9281d3f688a57c98, measured size display and oversized historical clip warning. Re-enter original input with same roots; no re-download if receipt still valid. No actual Windows run of the correction in this chat.

## 2026-12-16 (KST) — V9 native ACP automatic extraction implementation

- Owner requested automatic AGY with no user copying/pasting and selected existing ACP reuse. Official 1.5.27 release documents embedded video/* in session/prompt; native local success remains unobserved. V9 policy pin 61f95c63bf8eb955098b8a644da5fcae81fc0c1e, old V8/V7 and legacy live/no-prompt fences preserved. Discarded unpublished TUI candidate; no GUI or permission bypass.
- Product av_product.py / av_cli.py reuse exact existing wp5_acp_transport metadata send/receive, wp5_acp_selection.select, wp5_structured_observer frame/response parsing. New distinct V9 product request encodes exact capped MP4 as Base64 embedded video/mp4 resource plus V7 prompt, one fresh session per selected missing clip, bounded stream, no thought text in response, explicit end_turn, raw wire/response persistence, no replay on uncertain failure. Existing parser/recovery/export/OCR reused. Separate request/attempt counts from UNKNOWN provider use; provider model and received-byte identity unknown. CLI --agy-auto with --chunk-index or explicit --max-chunks (default 1); initial actual research test remains max 1 with owner decision. No actual AGY process or prompt executed during development, no new dependency/module or independent regression audit. Main/release HOLD. 

- Single automatic launcher ytr-personal-v3.ps1, 9071 ASCII/LF bytes, SHA-256 07f22beadab112d616d2bee7e58ff3c05d70d377ddcae7cb33abc6862dfb840f, product pin 6d338988eb1e00425c468859e729d76d576bc44b, canonical copy in README. Reuses V8 preparation/download/optional OCR/export; removes user clipboard and per-clip capture menus, invokes ACP route with displayed explicitly selected count (default 1) and single RUN, retains base export on ACP failure. -PrepareOnly and -ExportOnly provide no-model paths. No real execution here. Actual Windows/native media acceptance pending. 

## 2026-12-16 (KST) — actual ACP 20MB resource limit correction

- Owner returned actual 1.5.31 session and turn evidence for job 4573093b5bb1949ea98b54d87093a9a26b7f84b37d40bfc5ecbc96c37d990e4b, chunk 1. New 615366ms video preparation had 39.00/35.61/3.09 MiB clips. ACP embeddedContext/audio/image advertised true, same-session Neon to Carbon / High readback matched, 54545425-byte prompt frame written. JSON-RPC -32602 explicitly said media exceeds 20MB limit. Owned child stopped. Provider usage UNKNOWN; no valid extraction. One manual trial and this attempted ACP trial exhaust the previous two-attempt research allocation conservatively; no refund, new attempt or replay authorized by this correction.
- Replace 50 MiB preparation ceiling for new ACP-primary jobs with conservative decimal 14800000 raw-byte and 20000000 entire serialized request-byte ceilings. The error does not distinguish decoded from encoded measurement; the extra wire ceiling is a local precaution, not an observed provider wire limit. Keep 300s windows and 192k audio; bitrate targets 14/13/12 million bytes, original source re-encode only oversized clips, reuse prior smaller compatible clips, old job and attempt preserved. Lower bitrate can reduce small-text fidelity; no new OCR/AGY trial, no claim quality passed. Exact request-length upper bound calculated without Base64 allocation during preparation and prelaunch; actual frame length checked before send. New job identity avoids mutation of old evidence, not new execution approval. Existing V9 50 MiB upper bound is tightened based on observed rejection. Main and release HOLD.

- Current launcher ytr-personal-v4.ps1: 9481 ASCII/LF bytes, SHA-256 8ad0c2bef2f3911228b9880bae1d2bfb70268cc7327d0bf1e4b87643a244c8d9, code pin e18ad89a84a3a928f803d99207198e46f9ce26d3. Shows media size and conservative serialized request upper bound. No new research attempt; prepare-only recommended. Exact script preserved in README. No Windows execution of correction during development.

## 2026-12-16 (KST) — actual Native ACP capture and minimal partial projection

- Owner separately approved one personal-use Native ACP prompt for chunk 1 of job 513a9abcca1a04eadc94c679550fe5eed93c36c38859915ffd7f6951c311a201. Prior two research attempts remain exhausted; this one personal attempt is also consumed, remaining approved prompts zero. Chunk 2/3 unapproved and untouched. Windows executable pin e18ad89a84a3a928f803d99207198e46f9ce26d3; prior docs HEAD d0eaf7f26addbcaabf84119443dab3200bd11229, CI #405 success metadata/steps. PrepareOnly reported 615366ms / 3 clips, 14066796 / 13944185 / 3238296 raw bytes; request upper bounds 18772569 / 18609089 / 4334568 bytes, no attempts. Actual v4 prompt chunk 1 (0..300000ms), AGY 1.5.31, exact media SHA 6c8214a5bff88d2df530c11e814b94d1a2f564e01fc740dabc00ef694f170b46, prompt SHA 97d801ef728f79dc81e32873fc675a048c1d36b08cba4cfaa8874459075322d5. EmbeddedContext/audio/image advertised; same-session matched candidate Carbon/High (initial Neon/High). Request and written frame 18769533 bytes, 3036 below conservative upper bound, request SHA 7dfa4dfffe95a17e8362bcbf2500232fa599743a8991d2d8d1f74dc674505a44. Capture CAPTURED, end_turn, 78 frames, 6 message chunks, 65 ignored thought chunks, owned child stopped; one send/frame, no retry. No 20MB rejection in this run. Provider usage, received media bytes and effective model/effort UNKNOWN. No claim of provider receipt or accuracy.
- Owner return ytr-v9-acp-chunk1-review-20261216-132231.zip: 51708 bytes SHA b0d9d3b25a0594e4db08f7942ed0b1b150976d109a98cf31032a971c7ceda9b2, 12 entries. Raw response 63677 bytes SHA 896fa7a09b522ffd81dee758763e675f2526a029fc953d9fc780ad857219a32b, valid PARTIAL (no format recovery). Export 40620be97e90db1c77f0, full identity 40620be97e90db1c77f0875de68e4bfec77fc26fbb45d5b7cade4ab29f431aeb, 58 manifest artifacts, 6/6 returned artifact bytes match, quality identical; other 52 not returned. Raw wire not returned, recorded SHA 489a13c3f4138e4409610ec3ab4f351670d7a4866544bfcc6ddcce603d27289b only. 65 SPEECH rows covering 300000ms, 39 visual rows covering 284200ms (94.73% interval presence, NOT accuracy); 251 slide labels, 408 chart labels, 5 table rows, 13 table spans, no chart_series. No independent source comparison; original/compressed media not returned. Prior V8 code/formula/terminal evidence retained; absence in this video does not establish unsupported types.
- 32 model-reported limitations: chart 10, screen text 8, media access 7, representation 3, table 2, timing 1, speech 1 (clip boundary). Visual gaps exactly [98800,104500), [115500,116800), [130800,132600), [136800,138500), [143800,145800), [177800,178800), [296500,298800), total 15800ms. Reported compression/scroll/zoom problems not independently attributed to reencoding. Existing timeline had only two VISUAL_MISSING events for unsubmitted chunks, not the seven within the partial result. Four explicit adjacent date/currency label pairs exist in captured text and chart_labels; numeric chart_series remains empty, OHLC/treemap calibration unavailable. Original status and limitations must remain intact.
- Concrete R01/R05 defect: partial visual gaps were not projected and existing local_added_lines skipped all observations in gaps. Minimal av_bundle.py change projects returned PARTIAL response gaps as existing VISUAL_MISSING events, reports count/duration, and permits explicit same-source existing OCR checkpoint observations inside those gaps as review-only point candidates, not restored intervals, excluding unsubmitted chunks. Concrete R02/R05 defect: preserve unambiguous full-date/currency adjacent text + chart-label pairs as separate review-only structure.json chart_label_candidates and existing CSV format charts/date-labels.csv; no invented numeric coordinates, no generic OHLC/heatmap extraction or changed evaluator/prompt. Version manual export identity to preserve previous exports; original responses untouched. Two focused offline tests in existing test_av_product.py, no new module/dependency/command or independent regression project. Existing OCR option remains explicit; actual source and original OCR observations unavailable here, no OCR execution or accuracy improvement claim. User-PC replay of revised export and existing automatic CI pending at this commit. Main/release HOLD, no further AGY operation or approval.

- Isolated local replay of the three copied projection helper functions from executable commit 7238b8589eecd95935f3e6b92790e78a75960910 against exact returned raw response SHA 896fa7a09b522ffd81dee758763e675f2526a029fc953d9fc780ad857219a32b: PASS, seven gaps/15800ms and four date/value candidates in video order (2026-10-21 $221.97, 2026-10-05 $238.90, 2026-12-15 $118.15, 2026-12-08 $132.89). Four are label candidates, not verified prices or numeric chart points. Synthetic OCR observations only: 14 boundary-valid deduplicated candidate samples, no actual OCR recovery. Invalid date, ambiguous pairs and nonadjacent pairs rejected. Not a full Windows export/CI verification. Current v5 launcher pinned to 7238b8589eecd95935f3e6b92790e78a75960910, 9484 ASCII/LF bytes SHA 5648ff65af84d0b56fa0d12c8bc0b2b8bbd8949f01ae60ff453085fba7689bfa; only first comment and pin changed from verified v4. Existing -ExportOnly path is the next no-model user-PC replay. No additional AGY launch/connection/submission or approval. CI #406 observed in progress, not PASS at time of this append. No new release authority.

## 2026-12-16 — R01 optional gap-only OCR after real full-scan cost blocker

Owner explicitly removed full-video OCR from mandatory personal-product acceptance and requested reuse of existing frames/OCR observations; no additional AGY execution authorized. CI #407 (49719201887) Windows 953/953, Ubuntu 943/953 + 10 expected Windows-only skips, source audit 202/0, V9 scope PASS, prior #406 cancelled by successor; non-document blobs equal executable 7238b85. Base Windows Export a4c4ceed3f9469dee381 completed; returned v2 review verified 9/9 returned manifest targets, local 59/59 reported. Original AGY PARTIAL unchanged. Full OCR default 512 MiB failed AV_EVIDENCE_BYTE_LIMIT; existing CLI 2 GiB local job d806bf58ff3e4b6567daf793eaa267032722567467b833f266f59142732c4bad completed scan but stopped with PermissionError (no detailed exception location). Returned ZIP ytr-v9-offline-review-20261216-140413-b312a2e8.zip SHA cabc7c45ba34ece96d9b99d868872209eb7a4eb3ba30c61f4c560a16af1f6771, scan SHA f9150faa84072e71af5295805e32ca3866a5d8f5f9addc06c8b88f373d26f3f7. 1922 retained PNGs, 1751814344 bytes reported, 18461 decoded frames, 453 OCR checkpoint records reported, no completed manifest. Returned scan has exactly 52 distinct target frames in seven known gaps (14/3/6/5/9/4/11), 28 fall within first 453 frames (possible reuse only; actual checkpoint content not returned). No new full scan, full OCR resume or deletion. Existing optional legacy full OCR retained, not required or recommended.
- Minimum explicit extract-export --gap-ocr mode uses existing matching local scan/job, source root and Paddle root. Source/scan verification, existing local-job lock, selected half-open intervals from valid PARTIAL responses only; cap 60 target frames per invocation (no truncation/fallback), no processing unsubmitted chunks. Verify selected old checkpoint raw/frame binding and independently reproject frame-local screen_lines, not contextual structure. New predictions only on absent sealed observations, reuse separate immutable per-frame cache under manual job, no writes to historical OCR records. Export raw selected observations and selection evidence alongside existing review-only candidates and unchanged gaps; separate export identity, no claim of complete local job or restored intervals. Reuse earlier complete base export. Existing five commands retained, no dependency/engine or full-scan changes. Focused synthetic test reuses one sealed observation, predicts one missing frame, verifies cache reuse/no historical manifest creation and rejects corrupt old raw. Actual Windows selective OCR remains unverified. Release HOLD; previous research 2/2 and personal 1/1 consumed; additional AGY authorization zero.

## 2026-12-17 — R05 cached-only partial OCR Export (no inference)

CI #408 (49755692197, head b914aec, PR checkout bfc331f) completed SUCCESS: Windows 954/954, Ubuntu 944/954 + 10 expected Windows-only skips; public snapshot 202 files/0 violations; V9 scope PASS. All 202 tracked blobs equal between head and checkout. Actual gap-only run returned ytr-v9-gap-review-20261217-091623-164b1b0e.zip SHA-256 0231097569435a39411dc7cdaab9f8847cbcf6c42c3b338c53581271f31334f7, 874834 bytes, 84 entries, CRC clean. Gap CLI 281.285s, exit 1, PermissionError (no traceback/path; stderr empty), no final supplement export. Reopened raw response SHA 896fa7a09b522ffd81dee758763e675f2526a029fc953d9fc780ad857219a32b and scan SHA f9150faa84072e71af5295805e32ca3866a5d8f5f9addc06c8b88f373d26f3f7: 52 target frames, 28 returned original sealed/raw pairs with matching frame/record/raw hashes, 5 matching saved cache records f000456..f000460 under existing selection 517275bd689b67064832, 19 absent observations; nonblank raw screen text in all 33. Four gaps have all selected samples, fifth 5/9, sixth and seventh none. Original before/after and historical OCR snapshots unchanged as reported; returned PNG bytes not supplied, no accuracy or interval restoration claim. Base export a4c4ceed3f9469dee381 manifest SHA f2e7cf9dc02a93c6268676174921a46bb8501cd5ee1ad7a294021ef044c2f16d remains valid as reported.
- Owner requests use only saved observations, no new inference, no Worker, no rescan or AGY. Add explicit --gap-ocr --gap-ocr-cached-only, reject Paddle root in this mode; reuse existing selection/cache identity, source/scan and frame/record/raw verification, skip absent records with frame/time/hash/reason and retain existing gaps. No runtime Paddle policy requirement for read-only cached observations; no worker creation, no cache writes. Separate partial export identity bound to existing base manifest, verify all base artifacts and reuse existing visual images; never invoke FFmpeg for new frames in cached-only mode. Require already-created base export, fail if damaged or absent rather than regenerate. Existing active gap mode and full-coverage historical exports unchanged. No new dependency/module/command. Tests extend existing mocked reuse case and verify cached-only image reuse, idempotence and corruption rejection. No additional actual OCR/AGY run authorized; release HOLD pending practical acceptance, no requirement to finish missing OCR observations.

## 2026-12-17 — CI #409 and cached-only actual Export acceptance; executable freeze

Status: OFFLINE_BASELINE_FROZEN / PRACTICAL_PARTIAL_EXPORT_VERIFIED / OWNER_FINAL_ACCEPTANCE_PENDING / RELEASE_HOLD. Owner authorized this append-only documentation freeze, not Main merge, release or another actual extraction. Frozen executable commit b5697174dfbb3bfe2c8caf6616dc6eb20a11949d, tree f8b1dc7cc48a47ad698185daa7e6026e3b82c60d, branch feature/wp1-research-batch, PR #31. FINAL_SCOPE_V9 policy pin 61f95c63bf8eb955098b8a644da5fcae81fc0c1e unchanged. This documentation-only successor does not change the executable pin.

- CI #409 run 49942377683 attempt 1, completed SUCCESS 2026-12-17 00:48:49 UTC. Windows job 153933505178: 955/955 PASS, 0 failed/errors/skips, 807.633s. Ubuntu job 153933505080: 945 PASS + 10 expected Windows-only skips out of 955, 0 failed/errors, 230.078s. Raw logs and WP5_OFFLINE_ACCEPTANCE checked. Public audit job 153933434069: PUBLIC_SNAPSHOT_PASS files=202 violations=0; FINAL_SCOPE_PASS changed=7, locked policy above. Full isolated suite, FFmpeg checks, compilation, existing WP4/WP5 and Phase 5D/E/F preflights PASS. Cached-only image reuse/no FFmpeg, sealed observation reuse, gap observation semantics and PARTIAL projection tests PASS on both OSes. Acceptance records model_requests=0, LIVE_EXECUTION_AUTHORIZED=false, RELEASE_READY=false, required_platform_evidence_complete=true, provider_usage UNKNOWN. Actual PR checkout 95ed33ce0fb1b150044297db15cb01a35d94dcac compared to executable head: all 202 tracked blobs identical, neither tree truncated. No repeated CI run or historical acceptance project needed for this freeze.
- Actual Windows cached-only run returned ytr-v9-cached-review-20261217-100558-091b2226.zip, 88431465 bytes, 210 entries, SHA-256 23ee53b7195ae22f072de8f6eb12f6cca37fc6fbc63f70438730208180b476d7, ZIP CRC clean. Exact executable pin b569717, CLI exit 0, phase DONE, CACHED_ONLY_EXPORT_REVIEW_EVIDENCE_READY, measured CLI time 25.14s. Manual job 513a9abcca1a04eadc94c679550fe5eed93c36c38859915ffd7f6951c311a201; local scan job d806bf58ff3e4b6567daf793eaa267032722567467b833f266f59142732c4bad. Raw response SHA 896fa7a09b522ffd81dee758763e675f2526a029fc953d9fc780ad857219a32b; scan SHA f9150faa84072e71af5295805e32ca3866a5d8f5f9addc06c8b88f373d26f3f7. Prior gap review ZIP SHA 0231097569435a39411dc7cdaab9f8847cbcf6c42c3b338c53581271f31334f7.
- Independent read-only review of returned bytes: all 125/125 final manifest-listed artifacts match sizes and SHA-256; no unlisted files in final export except manifest itself. Prior evidence files 64/64 byte-identical across returned ZIPs (including five saved cache records matched by selection/frame ID despite changed ZIP directory name). All 33 exported raw observations match historical raw/record bindings or saved cache bytes; all 31 supplemental candidate images match their frame hashes; 39/39 existing visual image hashes match base manifest. Before/after JSON snapshot bytes match for original 16 entries, historical local 3601 entries and cache 5 entries. These snapshot comparisons are operator-returned evidence, not independent inspection of all PC files or OS process monitoring. Original source MP4 not returned.
- Exact base export identity independently recalculated using repository json_bytes (UTF-8, sort_keys, indent=2, LF): a4c4ceed3f9469dee3812430f3031481a6fe2d0dfe0b216e94aee580adc49c67, manifest f2e7cf9dc02a93c6268676174921a46bb8501cd5ee1ad7a294021ef044c2f16d, 59 artifacts. Cached-only selection evidence SHA a1dda701e98197d8400cacf0665fcdb634a72987d0f1297e6b345dfc4a78d1a3; cached-only export identity independently recalculated and matched 6940b896de1efc8fd4e3080548f7695ba9f46bab95d6da78bb8f454ef8dcefa1, manifest c40a998d396d87cd65037d646d1b7fa149533bad63a63035b0413aac12a4e9e7. Final export directory exports/6940b896de1efc8fd4e3 under manual job. 56/59 base artifact identities unchanged, only quality.json, report.md, timeline.json differ in new export; 66 additions, including 33 raw OCR records, 31 candidate images, gap evidence and supplemental text. Base export remains preserved.
- Selected frames independently recomputed from scan and seven PARTIAL visual gaps: 52 total, 28 historical sealed observations + 5 saved cache observations = 33 observed, 19 explicitly missing. Raw observations preserved; 31 deduplicated review-only point candidates. By gap in chronological order selected/observed/candidate/missing: 14/14/12/0, 3/3/3/0, 6/6/6/0, 5/5/5/0, 9/5/5/4, 4/0/0/4, 11/0/0/11. Timeline 146 events (67 SPEECH, 39 VISUAL, 31 LOCAL_SCREEN_TEXT_CANDIDATE, 9 VISUAL_MISSING); removing new candidates reproduces base timeline of 115 events exactly. Seven internal gaps remain 15800ms, two other missing events are unsubmitted chunks. Four date/currency label candidates retained, not calibrated numeric chart data. Full-video OCR incomplete, no interval restoration or accuracy certification. Chunk 1 PARTIAL; chunks 2/3 MISSING; 615366ms full source, only first 300s returned by actual Native ACP. This is verified partial-result product behavior, not full-video extraction success.
- Returned execution record: one cached-only export, zero new OCR predictions, zero Worker launches, zero new cache files, zero frame extraction/scan/full OCR resume/AGY/ACP submission invocations by script; provider usage UNKNOWN. Existing code and CI verify the cached-only branch; no independent OS-wide process attestation. Prior PermissionError not root-caused, not a blocker to cached-only path. No additional OCR, AGY, image extraction, download, install or runtime experiment conducted for this freeze. Research attempts 2/2 consumed and separate personal attempt 1/1 consumed; new authorization 0, no replay, refund or implied approval of remaining chunks.
- Freeze decision: R01-R05 minimal functional implementation and practical partial-output acceptance evidence complete for the agreed personal scope, with above limitations. Whole-video OCR is optional and excluded from mandatory acceptance; no requirement to infer remaining 19 frames, resolve historical Worker PermissionError, add GPU/engine/dependency, improve unsupported modalities speculatively or repeat prior tests. Preserve historical code/tests/records, existing artifacts and policies. R06 remains owner final acceptance/closure decision, not automatically closed by this record. No Main merge, tag or release authorization; RELEASE HOLD. Reopen development only for a concrete reproducible defect in the accepted scope or an explicit new owner requirement. Future personal launcher/use contract and any actual submission require separate owner decision. No executable changes in this documentation-only freeze.

## 2026-12-17 — FINAL_SCOPE_V9 owner final acceptance and R06 development closure

Status: OFFLINE_BASELINE_FROZEN / PRACTICAL_PARTIAL_EXPORT_VERIFIED / OWNER_FINAL_ACCEPTED / R06_CLOSED / DEVELOPMENT_CLOSED / RELEASE_HOLD.

Explicit owner acceptance received 2026-12-17 KST. R01–R05 remain frozen; R06 is closed for the agreed personal minimum-product scope. Executable pin b5697174dfbb3bfe2c8caf6616dc6eb20a11949d, tree f8b1dc7cc48a47ad698185daa7e6026e3b82c60d, policy pin 61f95c63bf8eb955098b8a644da5fcae81fc0c1e and CI #409 run 49942377683 remain unchanged. Previous documentation head c2787673976d797344fe3563c76fa0bbe427d7c0 independently confirmed at branch feature/wp1-research-batch; PR #31 remains unmerged. All previous evidence is retained. No new extraction, Worker, inference, scan, frame extraction, manual CI dispatch, tag, merge or release is authorized. Research 2/2 and separate personal 1/1 consumed; new authority 0. Ordinary automatic PR CI may run on this documentation update; it is not a new acceptance experiment or prerequisite to the owner decision. The final Launcher remains an unexecuted static candidate, with Run locked; no PowerShell parser or Windows execution certification. The previous README v5 launcher is historical, not the frozen executable launcher. Do not execute current prohibited modes; View or existing files suffice. Reopen only for a reproducible mandatory defect or explicit owner-approved new requirement.

### Owner approval (Korean, paragraph spacing normalized)

YouTube-AI-Research의 FINAL_SCOPE_V9 개인용 최소 제품 범위에 대한 최종 인수를 승인합니다.

동결 실행 커밋 `b5697174dfbb3bfe2c8caf6616dc6eb20a11949d` 및 CI #409를 최종 실행 기준선으로 유지합니다.

R01~R05의 기능 구현과 실제 Native ACP 부분 응답 수집 및 캐시 전용 통합 Export 결과를 인수합니다. 전체 영상 추출 성공, 전체 OCR 완료 및 모든 모달리티의 정확도 인증은 이번 인수 범위에 포함하지 않습니다.

미제출 Chunk 2·3, 내부 화면 누락 7개 구간, 미처리 OCR 프레임 19개, 기존 PermissionError 및 수치 차트 복원 미검증 상태는 알려진 한계로 수용합니다.

전체 영상 OCR, 추가 OCR 추론, Worker 원인 조사, 신규 OCR 엔진, GPU 환경 구축 및 불필요한 기능 개발을 종료합니다.

최종 개인용 Launcher 정적 검토 후보와 사용 설명서를 인수 기록에 포함하고, 공식 DEVELOPMENT.md에 R06 최종 종료 결정을 추가 기록하는 것을 승인합니다.

기존 코드, 테스트, 실행 결과 및 역사적 개발 기록은 보존합니다.

이번 승인은 Main 병합, Release, 태그 생성 또는 신규 AGY·ACP·OCR 실행 승인을 포함하지 않습니다. 해당 작업은 별도의 명시적인 사용자 승인 이후에만 수행합니다.

향후 개발은 승인된 제품 범위에서 실제 재현 가능한 필수 결함이 발견되거나 새로운 요구사항이 명시적으로 승인된 경우에만 재개합니다.

### Accepted static candidate archival contract

Scope Lock and public tracked-file allowlist do not permit new launcher/guide paths. Preserve both exact artifact texts below in this allowed append-only document instead of creating new tracked files or changing policy. The guide is the historical pre-approval version, so its pending-acceptance wording and document HEAD refer to the preceding review, not the current R06 state. No edit to either accepted artifact. Extract the text between the named BEGIN and END markers, excluding Markdown fence lines, preserving UTF-8/LF and the final LF. Verify SHA-256 before local use. The launcher is ASCII/LF 11714 bytes, SHA-256 1f047c5500a61204be04ea62ba96990a8ff2ce05617720ab31a70a643cff52a6, Git blob d466dd2c4d1d8417820fe10a355ff20e611bb257. Guide UTF-8/LF 11102 bytes, SHA-256 c7e34e48bd19c7cabea33ee8bc19609b745ef59137b47bcc21037283bc2deb1e, Git blob 50b12fafd5a42cc96b40f68a7aed862bc07c59d8. Both Git blob identities matched the original local files before append.

<!-- BEGIN YTR_PERSONAL_V9_FINAL_PS1 -->
```powershell
# FINAL_SCOPE_V9 frozen executable launcher candidate. Windows PowerShell 5.1 / 7.
# No live authority is granted by this file. Existing results are the default.
[CmdletBinding()]
param(
    [ValidateSet('View','Status','Prepare','Run','Pause','Resume','Export','ReuseOCR','CachedOnly')]
    [string]$Mode = 'View',
    [string]$Video,
    [string]$JobId,
    [string]$ExportId,
    [string]$Repo = 'C:\kmj-ai-agent\YouTube-AI-Research-Public',
    [string]$Root = (Join-Path $env:LOCALAPPDATA 'YTR-Local'),
    [string]$SourceRoot = (Join-Path $env:LOCALAPPDATA 'YTR-Source'),
    [string]$LocalVisualRoot,
    [string]$LocalVisualJob,
    [ValidateRange(0,10000)][int]$ChunkIndex = 0,
    [switch]$CheckoutPin
)
$ErrorActionPreference = 'Stop'
$Pin = 'b5697174dfbb3bfe2c8caf6616dc6eb20a11949d'
$Tree = 'f8b1dc7cc48a47ad698185daa7e6026e3b82c60d'
# Closed until a separate owner decision. Not a new approval mechanism or ledger.
# Only a separately reviewed launcher may populate the exact job and chunk below.
$ApprovedLiveJob = ''
$ApprovedLiveChunk = 0

function File-Sha([string]$Path) {
    (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}
function Invoke-Ytr([string[]]$Arguments) {
    $lines = @(& $Python -B -m ytresearch @Arguments)
    $code = $LASTEXITCODE
    try { $r = ConvertFrom-Json -InputObject ($lines -join "`n") -ErrorAction Stop }
    catch { throw "YTR did not return JSON (exit $code): $($lines -join ' ')" }
    if ($code -ne 0 -or -not $r.status) { throw "YTR failed (exit $code): $($r.status) $($r.failure_code)" }
    return $r
}
function Show-State($State) {
    Write-Host "Job: $($State.job_id) | $($State.status) | $($State.duration_ms) ms"
    foreach ($chunk in @($State.chunks)) {
        Write-Host ("Chunk {0}: {1}; {2}-{3} ms; prior ACP attempt={4}" -f $chunk.index,$chunk.state,$chunk.start_ms,$chunk.end_ms,$chunk.acp_attempt_exists)
        if ($null -ne $chunk.acp_request_upper_bytes) {
            Write-Host ("  ACP request upper bound: {0} / 20000000 bytes" -f $chunk.acp_request_upper_bytes)
        }
    }
    Write-Host 'Provider usage/effective model: UNKNOWN. Partial/invalid/missing remains review-required.'
}
function Show-Result($Result) {
    $Result | ConvertTo-Json -Depth 40
    Write-Host "Output: $($Result.output_path)"
    Write-Host 'Read report.md and quality.json. OCR observations do not restore missing intervals.'
}

if ($Video -and $JobId) { throw 'Use -Video or -JobId, not both.' }
if ($Video -and $Mode -ne 'Prepare') { throw '-Video requires -Mode Prepare.' }
if ($Mode -eq 'Prepare' -and $JobId) { throw 'Prepare requires a URL or local MP4, not a JobId.' }
if ($ExportId -and $Mode -ne 'View') { throw '-ExportId is only for View.' }
if ($Mode -ne 'Run' -and $ChunkIndex -ne 0) { throw '-ChunkIndex is only for Run.' }
if ($Mode -in @('ReuseOCR','CachedOnly')) {
    if (-not $LocalVisualRoot -or $LocalVisualJob -cnotmatch '^[0-9a-f]{64}$') {
        throw 'Provide -LocalVisualRoot and exact -LocalVisualJob.'
    }
    $LocalVisualRoot = [IO.Path]::GetFullPath($LocalVisualRoot)
} elseif ($LocalVisualRoot -or $LocalVisualJob) { throw 'Local OCR arguments require ReuseOCR or CachedOnly.' }
if ($Mode -eq 'Run') {
    if (-not $ApprovedLiveJob -or $ApprovedLiveChunk -lt 1 -or
        $JobId -cne $ApprovedLiveJob -or $ChunkIndex -ne $ApprovedLiveChunk) {
        throw 'LIVE HOLD: research 2/2 and personal 1/1 consumed. No new execution approved. RUN input cannot grant authority.'
    }
}
$Root = [IO.Path]::GetFullPath($Root)
$SourceRoot = [IO.Path]::GetFullPath($SourceRoot)
if ($Mode -ne 'Prepare') {
    if (-not $JobId) { $JobId = (Read-Host 'Existing 64-character manual job ID').Trim() }
    if ($JobId -cnotmatch '^[0-9a-f]{64}$') { throw 'Invalid manual job ID.' }
    $JobPath = Join-Path (Join-Path $Root 'av-manual') $JobId
    if (-not (Test-Path -LiteralPath (Join-Path $JobPath 'job.json') -PathType Leaf)) {
        throw 'Existing manual job not found. Legacy local jobs are not accepted as the primary job.'
    }
}

# View never runs Git, Python, AGY, OCR, FFmpeg, or a new export.
if ($Mode -eq 'View') {
    $Exports = Join-Path $JobPath 'exports'
    if (-not (Test-Path -LiteralPath $Exports -PathType Container)) { throw 'No existing exports.' }
    if (-not $ExportId) {
        Get-ChildItem -LiteralPath $Exports -Directory | Where-Object {
            $_.Name -cmatch '^[0-9a-f]{20}$' -and (Test-Path -LiteralPath (Join-Path $_.FullName 'manifest.json') -PathType Leaf)
        } | Select-Object Name,FullName | Format-Table -AutoSize | Out-Host
        $ExportId = (Read-Host 'Existing 20-character export ID (Enter to exit)').Trim()
        if (-not $ExportId) { return }
    }
    if ($ExportId -cnotmatch '^[0-9a-f]{20}$') { throw 'Invalid export ID.' }
    $Target = Join-Path $Exports $ExportId
    $Manifest = Get-Content -LiteralPath (Join-Path $Target 'manifest.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($Manifest.schema -ne 'av_manual_bundle_v1' -or
        [string]$Manifest.export_sha256 -cnotmatch ('^' + $ExportId + '[0-9a-f]{44}$')) { throw 'Export identity mismatch.' }
    Write-Host "Output: $Target"
    Write-Host "Recorded status: $($Manifest.status) (manifest read only; not a new integrity audit)"
    Get-Content -LiteralPath (Join-Path $Target 'quality.json') -Raw -Encoding UTF8
    Write-Host "Report: $(Join-Path $Target 'report.md')"
    return
}

$Repo = [IO.Path]::GetFullPath($Repo)
$Python = Join-Path $Repo '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) { throw 'Existing Python environment not found. Set -Repo.' }
Push-Location -LiteralPath $Repo
try {
    $head = (& git rev-parse HEAD)
    if ($LASTEXITCODE -ne 0) { throw 'Not a Git checkout.' }
    $dirty = @(& git status --porcelain)
    if ($LASTEXITCODE -ne 0 -or $dirty.Count -ne 0) { throw 'Repository must be clean; preserve local changes. No reset or stash is performed.' }
    if ([string]$head -cne $Pin) {
        if (-not $CheckoutPin) { throw "Expected executable $Pin. Select -CheckoutPin to detach at the existing local pin; no automatic fetch." }
        & git checkout --detach $Pin
        if ($LASTEXITCODE -ne 0) { throw 'Local pin checkout failed. Obtain the exact commit separately; no automatic fetch.' }
    }
    $head = (& git rev-parse HEAD)
    if ($LASTEXITCODE -ne 0 -or [string]$head -cne $Pin) { throw 'Executable pin mismatch.' }
    $treeNow = (& git rev-parse 'HEAD^{tree}')
    if ($LASTEXITCODE -ne 0 -or [string]$treeNow -cne $Tree) { throw 'Executable tree mismatch.' }
    $dirty = @(& git status --porcelain)
    if ($LASTEXITCODE -ne 0 -or $dirty.Count -ne 0) { throw 'Checkout is not clean.' }

    if ($Mode -eq 'Prepare') {
        if (-not $Video) { $Video = (Read-Host 'YouTube URL or local MP4 path').Trim().Trim('"') }
        if ([string]::IsNullOrWhiteSpace($Video)) { throw 'No video selected.' }
        $Video = $Video.Trim().Trim('"')
        New-Item -ItemType Directory -Force -Path $Root,$SourceRoot | Out-Null
        $common = @('extract-video','--agy-manual','--root',$Root,'--source-root',$SourceRoot)
        if ($Video -match '^https?://') {
            $state = Invoke-Ytr -Arguments ($common + @($Video))
            if ($state.status -eq 'ACQUISITION_PLANNED_NO_NETWORK') {
                $receipt = Join-Path $SourceRoot ("av-acq\{0}\receipt.json" -f $state.acquisition_key)
                $download = @('--acquisition-key',[string]$state.acquisition_key)
                if (-not (Test-Path -LiteralPath $receipt -PathType Leaf)) {
                    if ((Read-Host 'Download the selected video? Type YES') -cne 'YES') { return }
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
        if ([string]$state.job_id -cnotmatch '^[0-9a-f]{64}$' -or -not $state.chunks) { throw 'Manual preparation incomplete.' }
        Show-State $state
        $state | ConvertTo-Json -Depth 40
        return
    }

    $statusArgs = @('extract-status',$JobId,'--root',$Root)
    $exportArgs = @('extract-export',$JobId,'--root',$Root)
    switch ($Mode) {
        'Status' { Show-State (Invoke-Ytr -Arguments $statusArgs) }
        'Pause' { Show-State (Invoke-Ytr -Arguments @('extract-pause',$JobId,'--root',$Root)) }
        'Resume' { Show-State (Invoke-Ytr -Arguments @('extract-resume',$JobId,'--root',$Root,'--source-root',$SourceRoot)) }
        'Export' { Show-Result (Invoke-Ytr -Arguments $exportArgs) }
        'ReuseOCR' {
            Show-Result (Invoke-Ytr -Arguments ($exportArgs + @('--local-visual-root',$LocalVisualRoot,'--local-visual-job',$LocalVisualJob)))
        }
        'CachedOnly' {
            # Do not rebuild base. Do not set --paddle-root. Do not fall back.
            $result = Invoke-Ytr -Arguments ($exportArgs + @('--source-root',$SourceRoot,'--local-visual-root',$LocalVisualRoot,'--local-visual-job',$LocalVisualJob,'--gap-ocr','--gap-ocr-cached-only'))
            if ($null -eq $result.local_ocr_new_predictions -or $result.local_ocr_new_predictions -ne 0 -or -not $result.quality.local_ocr_cached_only) { throw 'Unexpected cached-only result; inspect, do not retry.' }
            Show-Result $result
        }
        'Run' {
            # This path is unreachable in this HOLD candidate. One exact future-approved chunk only.
            $state = Invoke-Ytr -Arguments $statusArgs
            $selected = @($state.chunks | Where-Object { $_.index -eq $ChunkIndex })
            if ($selected.Count -ne 1 -or $selected[0].state -ne 'MISSING' -or $selected[0].acp_attempt_exists) {
                throw 'Not an unattempted missing chunk. No replay.'
            }
            $chunk = $selected[0]
            if ((Get-Item -LiteralPath $chunk.media_path).Length -gt 14800000 -or
                ($null -ne $chunk.acp_request_upper_bytes -and $chunk.acp_request_upper_bytes -gt 20000000)) { throw 'ACP media/wire cap exceeded.' }
            Show-State $state
            Write-Host "Approved selected chunk: $ChunkIndex. At most one prompt. Normal subscription, extra credits OFF."
            if ((Read-Host 'Confirm this separately approved execution: type RUN') -cne 'RUN') { return }
            $result = Invoke-Ytr -Arguments @('extract-resume',$JobId,'--root',$Root,'--source-root',$SourceRoot,'--agy-auto','--chunk-index',[string]$ChunkIndex,'--max-chunks','1')
            Show-State $result
            $result | ConvertTo-Json -Depth 40
            Write-Host 'No retry or implicit Export. Review captured state; use Export separately when authorized.'
        }
    }
} finally { Pop-Location }
```
<!-- END YTR_PERSONAL_V9_FINAL_PS1 -->

<!-- BEGIN YTR_PERSONAL_V9_FINAL_GUIDE_MD -->
````markdown
# YouTube-AI-Research — FINAL_SCOPE_V9 개인용 Launcher 사용 설명서

2026-12-17 KST · 최종 인수 승인 후보 · RELEASE HOLD

## 1. 기준선과 사용 조건

- 실행 커밋: `b5697174dfbb3bfe2c8caf6616dc6eb20a11949d`
- 실행 Tree: `f8b1dc7cc48a47ad698185daa7e6026e3b82c60d`
- 문서 HEAD: `c2787673976d797344fe3563c76fa0bbe427d7c0`
- 정책 Pin: `61f95c63bf8eb955098b8a644da5fcae81fc0c1e`
- Launcher: `ytr-personal-v9-final.ps1`
- SHA-256: `1f047c5500a61204be04ea62ba96990a8ff2ce05617720ab31a70a643cff52a6`
- ASCII/LF, 11,714 bytes. 기존 README v5 구조 재사용 및 CLI 소스 대조. 신규 Python 모듈/의존성 없음.
- 이번 검토에서는 스크립트나 제품을 실행하지 않았다. PowerShell 인터프리터가 없어 파서 검증도 하지 않았다. 새 Launcher는 Windows 실기동을 검증한 배포본이 아닌 정적 검토 후보이다.

현재 연구 2/2회 및 개인용 1/1회 실행 예산이 소진되었다. 신규 AGY/ACP 제출, OCR 추론, Worker 실행, 영상 재스캔 및 프레임 재추출은 승인되지 않았다. 이번 인수에서 추가 실행은 요구하지 않는다. 이미 확보된 산출물만 읽는 View가 기본이다. 신규 준비/일반 Export/완료 OCR 재사용 Export는 별도 허용된 실제 사용 단계에만 실시한다. R06 승인만으로 신규 실제 실행이 허용되지 않는다.

기본 경로는 기존 README v5를 계승했다. 실제 PC의 기존 저장 경로가 다르면 인자로 지정한다. Python 3.12/3.13 기존 `.venv`, Git, 기존 영상 준비용 FFmpeg/FFprobe 및 URL 다운로드용 yt-dlp가 필요할 수 있다. 신규 실제 ACP 사용 시 기존 설치된 native AGY >=1.5.27이 필요하다(실제 확인 버전 1.5.31). 새 설치, 패키지 다운로드, 자동 Git fetch는 Launcher가 수행하지 않는다. View는 Git/Python도 호출하지 않는다.

## 2. 기존 최종 산출물 읽기 (현재 권장, 재생성 불필요)

Launcher를 Downloads 폴더에 저장한 경우 PowerShell에서 다음 변수를 설정할 수 있다. 이 문서의 명령은 사용자 PC용이며 이번 검토에서 실행되지 않았다.

```powershell
$Launcher = "$HOME\Downloads\ytr-personal-v9-final.ps1"
$Job = '513a9abcca1a04eadc94c679550fe5eed93c36c38859915ffd7f6951c311a201'
$Root = Join-Path $env:LOCALAPPDATA 'YTR-Local'
$Final = '6940b896de1efc8fd4e3'
& $Launcher -Mode View -JobId $Job -Root $Root -ExportId $Final
```

View는 기존 manifest의 식별자와 저장된 상태를 읽고 quality.json 및 report.md 경로를 표시한다. 전체 산출물 해시의 신규 독립 검증은 수행하지 않는다. 실행 정책이 차단하는 환경에서는 조직/시스템 정책을 준수한다. 별도의 실행 정책 우회 설정을 요구하지 않는다.

스크립트 없이도 다음 경로의 report.md를 바로 열 수 있다.

```text
%LOCALAPPDATA%\YTR-Local\av-manual\513a9abcca1a04eadc94c679550fe5eed93c36c38859915ffd7f6951c311a201\exports\6940b896de1efc8fd4e3
```

기본 Export는 `a4c4ceed3f9469dee381`, 최종 cached-only Export는 `6940b896de1efc8fd4e3`이다. 기존 결과는 삭제하지 않는다.

| 파일 | 확인할 내용 |
|---|---|
| report.md | 시간순 텍스트, 화면 관측, 제한사항 |
| transcript.txt | 음성 추출 결과 |
| timeline.json | 시간 이벤트 및 누락 |
| structure.json | 구조화 시각 이벤트 |
| quality.json | 처리 상태와 누락, OCR 보완 수치 |
| manifest.json | 결과 식별자 및 산출물 메타데이터 |
| gap-ocr-evidence.json | 선택/관측/미처리 OCR 기록 |
| supplemental-text.json | 중복 제거된 OCR 검토 후보 |
| responses/, images/, gap-ocr-raw/, supplemental-images/ | 원본 응답 및 이미지 증거 |
| charts/date-labels.csv | 날짜/금액 라벨 후보(보정된 수치 차트 아님) |

## 3. Launcher 모드

| 모드 | 동작 | 제한 |
|---|---|---|
| View (기본) | 기존 Export 조회 | Git/Python/FFmpeg/AGY/OCR 미실행 |
| Status | 기존 manual Job 상태 조회 | 새 제출/추론 없음 |
| Prepare | URL 또는 MP4 준비 | 별도 허용된 신규 사용 단계, 다운로드는 YES 확인, 영상 분할 가능 |
| Run | 특정 미제출 Chunk의 Native ACP | 현재 무조건 차단; 별도 실제 승인 및 정확한 Job/Chunk가 반영된 검토본 필요 |
| Pause | 기존 manual Job pause marker | 실행 중 강제 종료 기능이 아님 |
| Resume | manual Job pause marker 해제 | `--agy-auto` 없음, 신규 제출 없음 |
| Export | 기본 결과 Export | 새 Export 시 FFmpeg 이미지 추출 가능, 현재 재실행 금지 |
| ReuseOCR | 완료된 기존 OCR 번들 재사용 | OCR Worker 미실행, 일반 Export 경로의 이미지 추출 가능; 미완료 scan을 완료 번들로 간주하지 않음 |
| CachedOnly | 기존 base Export 및 기존 scan/관측 재사용 | 기존 base 필수, 새 추론/Worker/FFmpeg/AGY 없음, 실패 시 fallback 없음 |

CLI 호출 모드는 깨끗한 Git checkout과 실행 Pin 및 Tree를 확인한다. 문서 HEAD에서 실행 Pin으로 옮겨야 할 경우 명시적으로 `-CheckoutPin`을 선택한다. 로컬에 커밋이 없으면 중단하고 자동 fetch하지 않는다. `-CheckoutPin`은 로컬 HEAD를 detached 상태로 바꾸므로 실제 필요할 때만 사용한다. View에는 필요 없다.

```powershell
& $Launcher -Mode Status -JobId $Job -Root $Root
```

## 4. 캐시 전용 부분 OCR 통합 (기존 결과 재사용만 필요한 경우)

아래는 기존 base와 기존 scan이 동일한 소스에 대해 실제 존재하는 경우의 계약 예시이다. 현재 Job의 통합 결과는 이미 검증되었으므로 다시 실행할 필요가 없다. `$LocalVisualRoot`는 실제 `av-jobs/<local-job>`가 있는 루트로 지정한다. 기존 스캔 루트가 `$Root`인 경우 아래 예시와 같다. `$SourceRoot`도 실제 기존 소스 루트로 맞춘다.

```powershell
$LocalJob = 'd806bf58ff3e4b6567daf793eaa267032722567467b833f266f59142732c4bad'
$LocalVisualRoot = $Root  # 기존 scan의 실제 위치가 다른 경우 수정
$SourceRoot = Join-Path $env:LOCALAPPDATA 'YTR-Source'
& $Launcher -Mode CachedOnly -JobId $Job -Root $Root `
    -SourceRoot $SourceRoot -LocalVisualRoot $LocalVisualRoot -LocalVisualJob $LocalJob
```

실제 CLI:

```text
python -B -m ytresearch extract-export JOB_ID --root OUTPUT_ROOT --source-root SOURCE_ROOT --local-visual-root OCR_ROOT --local-visual-job OCR_JOB_ID --gap-ocr --gap-ocr-cached-only
```

`--paddle-root`를 지정하지 않으며, 기본 Export를 선행 재생성하지 않는다. 기존 기본 Manifest/이미지가 없거나 불일치하면 중단한다. 실제 관측 33개, 후보 31개, 미처리 19개는 검증된 특정 영상의 수치일 뿐 다른 Job에 적용하지 않는다.

## 5. 향후 별도 승인 후 개인용 신규 영상 사용 절차

현재 실행 승인량 0이므로 아래 명령은 향후 승인된 사용 절차를 설명할 뿐이다. 신규 영상 준비에는 다운로드 및 영상 분할이 필요할 수 있고, 일반 Export에는 FFmpeg 이미지 추출이 필요할 수 있다. 기존 실험 영상 재실행, OCR 추가 추론, 미제출 Chunk 자동 재생은 허용되지 않는다.

```powershell
# 향후 승인된 영상 준비; 아래는 실제 URL/파일로 대체할 예시
& $Launcher -Mode Prepare -Video 'https://youtu.be/VIDEO_ID'
# 또는
& $Launcher -Mode Prepare -Video 'C:\Videos\lecture.mp4'
```

실행 전 해당 영상의 접근 및 외부 전송 권한, 허용된 소스와 Job, 정확한 Chunk, 실행 상한을 별도로 확정한다. `Run` 경로는 기본 후보에서 잠겨 있고 명령행 입력으로 해제되지 않는다. 별도의 사용자 실제 실행 승인 뒤 해당 Job/Chunk에 한정하여 검토된 Launcher의 `$ApprovedLiveJob` / `$ApprovedLiveChunk` 값을 반영하는 방식이다. 이는 새 예산 원장이나 보안 경계가 아니며, 현재 값은 비어 있고 변경하지 않는다. 한 번 승인된 Chunk의 재실행은 기존 ACP attempt/response 검사가 차단한다. RUN은 이미 승인된 실행의 마지막 확인일 뿐이다.

미래의 검토된 실행용 Launcher에서는 `-Mode Run -JobId <승인된 Job> -ChunkIndex <승인된 번호>`를 사용한다. 실제 호출은 기존 `extract-resume --agy-auto --chunk-index N --max-chunks 1` 계약을 사용하고, 기존 attempt가 있거나 response가 있는 Chunk는 재제출하지 않는다. MP4는 14,800,000 bytes, 전체 ACP request는 20,000,000 bytes 상한을 적용한다. 공급자 내부 모델/요청 수/사용량은 UNKNOWN이다. 오류/부분 응답 시 자동 재시도 및 fallback 없음. 실행 후 새 Export는 자동 수행하지 않는다.

별도 허용된 일반 Export는 다음과 같다.

```powershell
& $Launcher -Mode Export -JobId $Job
```

완료된 같은 영상의 기존 OCR bundle을 선택적으로 재사용하려면 `-Mode ReuseOCR -LocalVisualRoot ... -LocalVisualJob ...`을 사용한다. 저장 scan이 미완료이고 기존 base Export와 선택된 저장 관측이 있다면 CachedOnly를 사용한다. 저장 OCR이 없는 신규 영상은 기본 Export만으로 끝낸다. 신규 OCR 실행 경로는 이 Launcher에 제공하지 않는다.

## 6. 결과 해석 및 종료 조건

현재 영상 615,366ms 중 300,000ms만 PARTIAL 응답이며 나머지 315,366ms는 미제출이다. 내부 화면 누락 15,800ms는 보존되어 있고 33개 OCR 관측/31개 후보는 누락 전체 복원이 아니다. 4개 날짜/금액 라벨 후보는 수치 차트 복원이 아니다. 전체 영상 OCR 및 잔여 19개 프레임 추가 추론은 개발 제외. 기존 PermissionError 원인은 UNKNOWN이며 자동 재시도, Worker 변경이나 추가 진단 대상이 아니다.

R01~R05 동결, R06 사용자 최종 인수 대기. 신규 Launcher는 정적 후보이며 제품 CI #409를 새 스크립트의 실행 테스트로 간주하지 않는다. 이번 검토에서 GitHub 변경, Main 병합, 태그 또는 Release는 수행하지 않았다. 사용자 최종 인수 후 공식 문서에 append-only 기록할 수 있으며 Main/Release/신규 AGY 실행은 별도 승인 사항이다. 재개는 실제 재현 가능한 필수 결함 또는 명시적인 신규 요구사항이 있을 때만 한다.

## 7. 공식 근거

- https://github.com/mozzibara/youtube-ai-research/blob/c2787673976d797344fe3563c76fa0bbe427d7c0/docs/DEVELOPMENT.md
- https://github.com/mozzibara/youtube-ai-research/blob/c2787673976d797344fe3563c76fa0bbe427d7c0/docs/FINAL_SCOPE.md
- https://github.com/mozzibara/youtube-ai-research/blob/b5697174dfbb3bfe2c8caf6616dc6eb20a11949d/ytresearch/av_cli.py
- https://github.com/mozzibara/youtube-ai-research/blob/b5697174dfbb3bfe2c8caf6616dc6eb20a11949d/ytresearch/av_product.py
- https://github.com/mozzibara/youtube-ai-research/blob/b5697174dfbb3bfe2c8caf6616dc6eb20a11949d/ytresearch/av_bundle.py
- https://github.com/mozzibara/youtube-ai-research/actions/runs/49942377683
- https://github.com/mozzibara/youtube-ai-research/pull/31
````
<!-- END YTR_PERSONAL_V9_FINAL_GUIDE_MD -->

## 2026-12-17 — YTR-FULL-EXTRACTION-V1 PHASE 03–04 minimal projection correction

Owner explicitly approved correction of the observed COMPLETE visual-gap reporting
and planned chunk boundary defects. Preserve v0.1.0 Release, frozen executable
b5697174dfbb3bfe2c8caf6616dc6eb20a11949d and old artifacts; new candidate only.
CI #414 run 49979862402 SUCCESS, Windows 955/955 (747.473s), Ubuntu 945 PASS
plus 10 expected skips (229.818s), public audit 202/0. Main 499cb4ab;
previous document-only changes and personal operation launcher retained.
Actual private integrated ZIP SHA-256
349e3e4db448a2b528037b8a1aab67dbad90097fc635b96fed638f75736772a0,
manifest b195a3d05b419168b198260c03c8d6cdf0fbbfffca69485ca0ae2681f4d7c2bb,
two valid responses (PARTIAL, COMPLETE), 79 manifest artifacts, 60 images.
No new live invocation or claim of provider usage. Original source MP4/ACP
capture files not returned; no independent source accuracy claim.
Prior projection reported four visual gaps/65033ms, although COMPLETE also
had 112982ms unrepresented within its actual clip. Planned 300000ms boundary
has 33ms overlap; final clip is 33ms shorter than the planned source end.
New projection counts all valid-response unrepresented intervals and explicit
short clip tails within planned windows (expected 7 chunk-local gaps,
178015ms on returned timing data; not proof of missing content). Speech
and visual events clipped only at planned end, original absolute observed
end recorded; wholly out-of-window events retained in review limitations
and unchanged raw responses. No inferred words, time correction or
source-accuracy claim. Separate v3 export identity prevents reusing stale
v2 results. Existing cached-only base reuse supports v3 or legacy v2
when v3 absent; existing PARTIAL-only OCR selection remains unchanged.
Tests extend existing fixture and legacy cache path. No new module,
dependency, command, AGY/OCR invocation, source rescan, or Release change.
Branch candidate pending CI and owner acceptance; Main merge separate.


## 2026-12-17 — PHASE 03–04 CI #415 and artifact-only v3 candidate freeze

Owner approved recording and freezing the corrected candidate after CI and
actual returned-artifact projection review. Freeze applies to executable
candidate dc932bdad65244485604317d5becd1e59804fe33 on
fix/full-extraction-phase03-04 (Draft PR #32); this append-only documentation
commit is not a new executable validation target or Main merge. No further
code changes unless a concrete required defect or separately approved scope
change is established.

### Independent CI acceptance

- CI #415, run 49989153712, attempt 1, completed SUCCESS; all three jobs pass.
- PR head dc932bdad65244485604317d5becd1e59804fe33; actual CI merge checkout
  1984113677ba2e376d4c9531434ee09b9d873a8b; compare shows zero file differences.
- Windows job 154088385694: 956/956 PASS, 916.420s, no skips or failures.
  WP5 acceptance SHA-256
  617cb38baa9fbfdf44760105bd941d865e8a6677d5b46eff9f518ebce051f751.
- Ubuntu job 154088385716: 946 PASS, 10 expected skips, 173.860s, no failures.
  WP5 acceptance SHA-256
  2b25a6cabbb9ab5f667869b66efa298fb9c45d54bb613f8e91bbb9839b285a76.
- Public audit job 154088326630: 202 tracked files, zero violations.
  PR #31-specific Scope Lock job step skipped as designed; compare against
  Main confirms only av_bundle.py, test_av_product.py and DEVELOPMENT.md
  changed in the candidate. No new tracked paths or execution paths.
- Both OS logs confirm the new COMPLETE-gap/planned-window test and the
  existing partial projection and cached-only image reuse tests pass.
  Acceptance context matches head, checkout, run and attempt; model_requests
  0, LIVE_EXECUTION_AUTHORIZED false, RELEASE_READY false.
- https://github.com/mozzibara/youtube-ai-research/actions/runs/49989153712
- https://github.com/mozzibara/youtube-ai-research/pull/32

### Returned-artifact v3 projection acceptance

Private user-returned archives and source material remain private; only
digest and aggregate verification metadata are recorded here. Independently
reopened both ZIPs and audit JSON in this documentation review; verified CRC,
unique normalized archive paths and exact manifest entries, byte sizes and
SHA-256 for all 79 artifacts in each archive. No artifact rewrite or new
extraction performed.

- Input v2 export 8052583b48448037db96; ZIP SHA-256
  349e3e4db448a2b528037b8a1aab67dbad90097fc635b96fed638f75736772a0;
  manifest SHA-256
  b195a3d05b419168b198260c03c8d6cdf0fbbfffca69485ca0ae2681f4d7c2bb.
- Output v3 export 192ad528c9b02218813c; full export SHA-256
  192ad528c9b02218813cf826ca9f2d309c57b99017d003cf608538a0cf321e5f;
  ZIP 23011085 bytes, SHA-256
  48a8fcf24824d888f3da7e9bfed264dc1cb63a07f1e21534de0eba0e693bc379;
  manifest SHA-256
  eda78bfe61a072fe0f10b9063ed8854732e813cf74d19e7a4661c709268e0b84.
- Independent audit JSON SHA-256
  97bc48a2b49ecb015186894fa0c8f070881d7dd6803f22b1a161f3c5c0de6b2c;
  offline projection script SHA-256
  30fd3a05d6bda2663a90d51ccd6817b48d91c41bf8472ccbc896a972a907727b.
  Projection all_response_gaps_planned_windows_v3, av_bundle blob
  92a335f4a19c6ff3350264dad4cc8790d4b6c2b0.
- Both archives contain 79 registered artifacts plus manifest. All 62 raw
  response/image artifacts identical (two responses and 60 PNGs); 75/79
  registered artifacts byte-identical. Only timeline.json, quality.json,
  report.md and transcript.txt plus manifest changed. No extra artifacts.
- Response SHA-256 chunk 1 (PARTIAL)
  7b5e4ccb06fd6c103f95f07f0dfcf1955391934aab3cbd7752b430e82ddfa3e1;
  chunk 2 (COMPLETE)
  d3f53eab5f85308c70b1cd68794bfd5da870b67af05640c0e051a421bf940c0d.
- 449015ms planned duration, both responses valid; 132 speech events
  (76 SPEECH, 37 NONVERBAL, 18 SILENCE, one MISSING), 60 visual events,
  199 timeline events. Speech partition contiguous, zero boundary overlap.
  One projected speech event ends at 300000ms instead of 300033ms; observed
  end and original text retained. Last 33ms remains explicitly MISSING.
- Seven chunk-local visual gaps total 178015ms: four PARTIAL gaps totaling
  65000ms, two COMPLETE UNOBSERVED gaps totaling 112982ms, and a 33ms short
  clip tail. Visual event time coverage 271000ms. These are observations of
  response representation, not a measured source-content omission rate.
- Result ARTIFACT_ONLY_V3_PROJECTION_VERIFIED; quality remains
  MANUAL_EXPORT_PARTIAL_OR_REVIEW_REQUIRED, accuracy_verified false,
  actual_client_support_verified false, provider_usage UNKNOWN.
- This is artifact-only reproduction of projection rules, NOT a native
  build_manual/extract-export CLI acceptance. Original MP4, prepared chunk
  files and ACP wire/capture evidence were not supplied in this export.
  No independent source accuracy, exact frame PTS or submission count
  certification. The audit reports zero new AGY/OCR/external projection
  processes, rescans or frame extraction; this review performed none.

### Freeze and remaining acceptance boundary

PHASE03_04_OFFLINE_REGRESSION_ACCEPTED;
ARTIFACT_ONLY_V3_PROJECTION_VERIFIED;
PHASE03_04_CORRECTION_CANDIDATE_FROZEN.
Main stays 499cb4ab3a1f933075f4f6fc19d1e8b71c77c096. Original executable
b5697174dfbb3bfe2c8caf6616dc6eb20a11949d remains immutable. v0.1.0 tag
f27b91b5dbb1245997ed4408bd5fcfb5f0b2750a and published prerelease ID
485761131 verified unchanged (two original assets with original digests).
No Main merge, release, tag or operational launcher pin change authorized
by this record. Do not repeat CI #415 or extraction without a concrete need.
Any automatic CI on the document-only append is separate from the frozen
code evidence. Remaining review: representative-image alignment/source
fidelity and minimal native local export acceptance if required; owner
acceptance before Main merge or revised operational pin. No new AGY/OCR
approval, no video acquisition/rescan/frame extraction, no claim of full
source content fidelity.

## 2026-12-18 — YTR-LEAN-FINAL-PATH-V1 F01-F03 acceptance and final operation freeze

Owner approved F04-F05 after the read-only preservation follow-up; Main merge
and final launcher documentation are explicitly authorized. No additional
Python development, AGY/OCR execution, acquisition, rescans or frame extraction
are authorized by this change. Existing Release and historical records remain
unchanged. Final scope is practical personal video extraction, not a universal
source-fidelity guarantee.

### F01 — ACCEPTED_AND_CLOSED

- CI #416, run 50005931106, attempt 1, SUCCESS (3/3 jobs). Head
  06e7b3e17fc35be2a3f86ce213be91ba34e1d4c9; checkout
  2d783cd71d8bb74594f243f1884cdeb25212c801. Relative to CI #415 code,
  only DEVELOPMENT.md had 103 appended lines. Windows job 154143376611:
  956/956 PASS, 854.658s, no skips. Ubuntu job 154143376593: 946 PASS,
  10 expected skips, 163.002s. Public audit 154143291168: 202 files, 0
  violations. Projection, partial and cached-only image reuse tests pass.
- WP5 acceptance Windows SHA-256
  24a6a7d9e373f99bb460446c450e0e9e69d001847ab75b61acf6bd807e0d3643;
  Ubuntu SHA-256
  7fb5c8e715760f6629c8b1ae9abe1bc0a3a2fdf391b4bab6a40066bf74772d5c.
  Both CI contexts match head/checkout/run/attempt, model_requests 0,
  LIVE_EXECUTION_AUTHORIZED false, RELEASE_READY false.
- https://github.com/mozzibara/youtube-ai-research/actions/runs/50005931106

### F02 — ACCEPTED_WITH_DOCUMENTED_LIMITATIONS

- Owner authorized four bounded single-frame probes and one native Export
  with up to 60 representative PNG requests; no new AGY/OCR/acquisition/full
  scan. Returned report SHA-256
  f67b95ed524b07f03dbe2a3b1d4b21674b6f99970a41146ea22ba5626203d5fa.
- Four probe PNGs exactly matched existing PNG hashes. Requested clip time
  vs first-filter PTS candidate in milliseconds: 33000 vs 33033;
  145000 vs 145011.533; 167000 vs 167000.167; 65500 vs 65532.133.
  Differences within one nominal frame interval; these are not certified
  historical PTS or exact source-wide alignment. Four image/description
  disagreements observed, operator playback classifications all UNVERIFIED;
  all seven gap semantics UNVERIFIED. AGY timing/description scope is a
  plausible contributor; no demonstrated FFmpeg defect. Do not shift event
  times or change image selection speculatively. Source fidelity false.

### F03 — NATIVE_V3_ACCEPTED_AND_CLOSED

- Actual frozen product CLI exit 0, one native Export, 4 probe attempts;
  report new_agy_calls 0, new_ocr_calls 0, full_rescans 0. Both historical
  captures reported CAPTURED/end_turn, owned child stopped, response and
  wire hashes checked locally; PARTIAL/COMPLETE preserved. Provider usage
  UNKNOWN and historical total submission count not certified. No raw
  private media, wire or content published.
- Native ZIP SHA-256
  f8f17c434bf4f03ca048c2f7ea70f1de42403865573dce7f41392b20c926e676;
  manifest SHA-256
  eda78bfe61a072fe0f10b9063ed8854732e813cf74d19e7a4661c709268e0b84.
  Independent returned-artifact review found all 80 files (79 registered
  plus manifest) byte-identical to offline v3, 60/60 PNGs and both raw
  responses identical to v2; 132 speech, 60 visual, 199 timeline events,
  7 visual gaps totaling 178015ms, zero chunk boundary overlap. Status
  NATIVE_PROJECTION_ACCEPTED_IMAGE_REVIEW_REQUIRED; quality remains
  MANUAL_EXPORT_PARTIAL_OR_REVIEW_REQUIRED, accuracy_verified false.
- Initial preservation report original_evidence_preserved false, error
  Original v2 membership changed; tracked hash comparison passed before
  membership check. Owner returned read-only follow-up: expected 80 files,
  actual 81, extra images.zip, missing 0, changed artifacts 0, original
  manifest SHA-256 b195a3d05b419168b198260c03c8d6cdf0fbbfffca69485ca0ae2681f4d7c2bb.
  Registered artifact integrity accepted; strict directory membership did
  not pass, extra archive retained, creation provenance not certified.
  No deletion or repeat probes/Export required.

### F04-F05 — approved final operation documentation and closure boundary

- Frozen executable dc932bdad65244485604317d5becd1e59804fe33, tree
  3929490571dbadf58c557adbbe61606071b81e43; no Python or test changes after
  that candidate. README restores ytr-personal-final.ps1 from archive
  YTR_LEAN_FINAL_V1_PS1, ASCII/LF 17920 bytes, SHA-256
  4e8f2926d5e6a6afc77d07952244ab76309db05e124777d43bce82d6606ec3b3.
  Five exact textual substitutions to historical PHASE 01 launcher (two
  header comments, pin, tree, banner); all execution and approval behavior
  unchanged. Static review only; final launcher not actually executed or
  Windows parser-certified. Existing native v3 acceptance is not an
  end-to-end new-launcher run. Keep original launcher and guide immutable.
- v0.1.0 prerelease ID 485761131, tag
  f27b91b5dbb1245997ed4408bd5fcfb5f0b2750a, original two assets retained.
  No new Release required. Main merge is separately approved by owner in
  this F04-F05 request; this record precedes the actual merge result.
- Final functional development is closed for the accepted executable;
  remaining administrative acceptance is actual merge/README publication
  and automatic CI result confirmation, not more extraction or new tests.
  No further work absent a concrete required defect or explicit new scope.
  FULL_SOURCE_FIDELITY_NOT_VERIFIED; provider usage UNKNOWN; legacy release
  gates unchanged. No new live execution authority.

## 2026-12-18 — bounded maintenance: AV_MANUAL_MEDIA_LIMIT_UNSATISFIED

F05 closed on CI #417/#418 SUCCESS (Windows 956/956 each; Ubuntu 946
pass and 10 expected skips each; public audit 202/0 each; four Acceptance
SHA-256 recomputations and exact checkout comparisons passed). Frozen Main
52797c8a93f97f9ec6d210a3d9381688de1b297b, executable dc932bdad65244485604317d5becd1e59804fe33,
v0.1.0 tag and release retained.

Owner subsequently encountered a new real preparation failure in ordinary
use. Returned read-only evidence: sealed acquisition receipt; 3840x2160
AV1 with AAC, 668834ms, 326040434 bytes; three planned windows 0..300000,
300000..600000, 600000..668834ms; zero prepared clips/prompts, no chunks
manifest, no attempts or responses. Launcher stopped at
AV_MANUAL_MEDIA_LIMIT_UNSATISFIED before any AGY call. Actual discarded
encoder sizes and stderr are not available. Do not publish private URLs
or raw media. No redownload or actual encoding authorized here.

Owner approved maintenance of this defect only, preserving 300s windows,
dimensions, AAC 192kbps, media cap 14800000 and wire cap 20000000, planned
three submissions (no new live authority). Existing successful CRF/VBV
path and job identity unchanged. If every existing size attempt fails,
one bounded libx264 two-pass average-rate fallback targets 13000000 bytes
less audio allocation (154666 bps video for 300s with embedded audio);
reserve 1800000 bytes for overshoot/muxing. No CRF in fallback. Isolated
temporary pass logs, first pass no audio, second retains original audio
settings, same time range/resolution; existing final size, stream,
duration and wire checks still apply. Oversize remains fail-closed.
No new format, retry of AGY, OCR or new dependency. Existing prepared
jobs are reused before encoding and not migrated.

Synthetic regression additions: simulate four oversized CRF attempts,
two-pass success and oversize rejection, unchanged three windows,
no submission, temp cleanup and existing-job reuse; generated short
UHD AV fixture executes actual two-pass helper and checks dimensions,
AAC, duration, cap, source preservation and stats cleanup. Independent
local command smoke on a four-frame generated UHD fixture succeeded;
not the long real video and not source-fidelity evidence. Full CI and
actual local preparation acceptance remain separate. No main merge or
launcher repin until separate owner acceptance; no release changes.

## 2026-12-18 — CI #419 and actual UHD preparation acceptance; maintenance freeze

Owner approved recording acceptance, PR #33 merge and final launcher
repin only. Preserve v0.1.0 Release, existing original and three prepared
clips. No new Python changes, AGY/ACP/OCR, acquisition, encoding or export.

- CI #419 run 50203540461 attempt 1 SUCCESS (3/3 jobs).
  Head 2d0730900def4db6096bd6de947b55597ee5ce16; checkout
  6362ede7718b6bb9afb4103aa37884223ee0c331, zero file differences.
  Windows job 154830668960: 958/958 pass, 758.389s, 0 skips.
  Ubuntu job 154830668904: 948 pass, 10 expected skips, 129.169s.
  Public audit job 154830409913: 202 files, 0 violations.
  Both new tests (two-pass failure/success/reuse and real short UHD)
  and existing v3 projection/partial/cache tests passed both platforms.
- Acceptance SHA-256 independently recomputed from raw logged JSON:
  Windows 389cb5e72f117e240a87b5130f0b664d27a4cd35049a778ee9326c3e78720199;
  Ubuntu a1ea963f829278911648269e756b08d6927c95f47a3d55f8463419d531815c82.
  Context matched; required_platform_evidence_complete true,
  model_requests 0, LIVE_EXECUTION_AUTHORIZED false, RELEASE_READY false,
  provider usage UNKNOWN. PR31-only scope step skipped by existing
  condition; actual diff limited to three approved paths.
  https://github.com/mozzibara/youtube-ai-research/actions/runs/50203540461
- Actual preparation returned ACTUAL_PREPARATION_ACCEPTED. Returned JSON
  10425 bytes SHA-256
  8b6b504ea61d620906a6c38f22c2418209b38a33098a98abad34773a94a04ddd.
  One authorized preparation, 12 FFmpeg calls (6/4/2), approximately
  2526 seconds elapsed. Original acquisition five file hashes and job.json
  unchanged before/after. All three media/prompt hashes internally match
  returned registered-file evidence. Local file bytes verified by owner
  script; independent review covers the report digest and consistency,
  not independent possession of source or prepared MP4s.
- Chunk 1 CRF/VBV candidates (including initial CRF) produced 385237800,
  16827814, 16458439, 15646021 bytes; all exceed 14800000. Two-pass at
  154666 video bps produced 13307316 bytes, 2338705 fewer bytes than
  the smallest CRF candidate. Chunk 2 used existing CRF/VBV, 14740219
  bytes; Chunk 3 used existing CRF/VBV, 11805148 bytes.
  Wire upper bounds 17759933 / 19670473 / 15757040 bytes respectively.
  Planned windows unchanged; actual durations 300033 / 299999 / 68802ms.
  All three H.264/AAC at 3840x2160; configured audio 192k, not measured
  constant audio bitrate. All MISSING with no ACP attempt. No AGY,
  OCR, download or export. No additional real preparation required.
- MEDIA_LIMIT_DEFECT_RESOLVED, ACTUAL_PREPARATION_ACCEPTED,
  NO_ADDITIONAL_PYTHON_FIX_REQUIRED. Full source fidelity and screen
  readability NOT VERIFIED. Runtime optimization excluded.
- Executable pinned to 2d0730900def4db6096bd6de947b55597ee5ce16, tree
  ddc2b6faa55b43bac30e3a1b83fabd1adac1477e; product blob
  3e5537a13440f1943e71e759812575fb28993535. README adds a new launcher
  archive (YTR_LEAN_FINAL_CI419_PS1) without replacing earlier archives.
  Exactly two substitutions (Pin and Tree) from previous final launcher;
  17920 ASCII/LF bytes, SHA-256
  1626d98fcf98bad57cf638e0d92fcb413c0d01ae0ff0e288ebd3ed34f237d6a8.
  Static reuse review: original URL with same roots reuses acquisition
  receipt and existing chunks.json, not a newly staged local MP4 job.
  This is not a new end-to-end live launcher certificate.
- Owner approved Main merge in this request. Existing v0.1.0 prerelease
  ID 485761131, tag f27b91b5dbb1245997ed4408bd5fcfb5f0b2750a and assets
  preserved. Only README and DEVELOPMENT changed after accepted candidate;
  no additional product development. Actual merge and automatic final CI
  results must be checked externally. Maintenance functional scope closed;
  no new submission authority and no repeat encoding.

## 2026-12-18 — CI #420/#421 final maintenance acceptance and freeze

Owner requested final independent CI verification and documentation-only
closure. PR #33 merged at 2026-12-18 12:52:41 KST. Both automatic workflow
runs are completed/success, all six jobs successful, attempt 1.

| CI / platform | Run ID | Job ID | Tests | Passed | Skipped | Failures / errors | Seconds |
| --- | --- | --- | ---: | ---: | ---: | --- | ---: |
| #420 Windows | 50220412079 | 154886414851 | 958 | 958 | 0 | 0 / 0 | 796.057 |
| #420 Ubuntu | 50220412079 | 154886414833 | 958 | 948 | 10 | 0 / 0 | 143.712 |
| #421 Windows | 50220438833 | 154886516650 | 958 | 958 | 0 | 0 / 0 | 943.104 |
| #421 Ubuntu | 50220438833 | 154886516643 | 958 | 948 | 10 | 0 / 0 | 132.513 |

- #420 PR head b2b09ded5a73230481fd27e4afb243349a738b29;
  checkout e594a2bd24e07e4ea4255f2de2aad7cf1221017f.
  #421 Main head and checkout 3052035ed9d7e87fd1d1f27441d494cb9217bd7f.
  All four Acceptance contexts match the corresponding run/attempt/head
  and checkout. GitHub comparison of CI #419 executable against PR head
  and Main shows only README.md (+381) and docs/DEVELOPMENT.md (+61),
  zero deletions, no product/test/workflow changes. PR merge checkout
  versus Main compare reports no changed files (distinct merge commits).
- Public audit jobs 154886323061 and 154886409365: 202 files, zero
  violations each. PR31-only scope step skipped by existing condition;
  OS-specific FFmpeg setup steps skipped on the opposite OS. Ubuntu's
  10 unit skips are Windows-native tests, not failures. Full unit suite,
  compile, encoder verification and WP4/WP5/5D/5E/5F preflights passed
  on both platforms in both runs. Two-pass fallback and real short UHD
  fixture tests passed all four suites; cached-only reuse passed.
- Raw WP5_OFFLINE_ACCEPTANCE JSON from each job log independently
  hashed, all four SHA-256 values match the logged digest:
  #420 Windows 98778b0161d9739e649aa4eab7d9bd4b3300cbb3e4c21a5621142ef8e717c09d;
  #420 Ubuntu 76e76760c27cf1c2d3a354d0db3357d5be099d43e9b6075829f246d6b93b5b65;
  #421 Windows a73c65066511d0d651e6cdaf633efa24ea18e541b73d9d2283a39b21db55f098;
  #421 Ubuntu 1a02eae9bb8116d9128fa52a00d026da10ed796550e99f1558b1eb65cb534ca2.
  Required platform evidence complete true for all four. Both Windows
  Acceptance records have all nine checks true: anonymous pipe, bounded
  parent handles, disposable production ledger, job attribute failure,
  job lifecycle, journal process kill, native faults, native journal,
  native success; all eleven structural evidence groups present.
  These are synthetic/offline CI evidence, not actual provider delivery.
  All four model_requests 0, LIVE_EXECUTION_AUTHORIZED false,
  RELEASE_READY false, provider usage UNKNOWN, release HOLD.
- Sources:
  https://github.com/mozzibara/youtube-ai-research/actions/runs/50220412079
  https://github.com/mozzibara/youtube-ai-research/actions/runs/50220438833
- Launcher archive independently re-extracted from Main README:
  ytr-personal-final-ci419.ps1, 17920 ASCII/LF bytes, SHA-256
  1626d98fcf98bad57cf638e0d92fcb413c0d01ae0ff0e288ebd3ed34f237d6a8.
  Only Pin and Tree lines differ from previous final launcher. Execution
  pin 2d0730900def4db6096bd6de947b55597ee5ce16, tree
  ddc2b6faa55b43bac30e3a1b83fabd1adac1477e, unchanged. Static archive
  integrity verified; no new Windows parser or live launcher run.
- Existing CI #419 actual UHD preparation acceptance retained: three
  prepared clips, original acquisition and evidence preserved by prior
  owner-side verification. No fresh local-byte verification this turn.
  Existing v0.1.0 Release/tag/assets and historical launcher archives
  remain untouched by this closure.

Final decision: FINAL_MAINTENANCE_BASELINE_FROZEN; PR33_MAIN_MERGED;
MEDIA_LIMIT_DEFECT_RESOLVED; ACTUAL_PREPARATION_ACCEPTED;
NO_ADDITIONAL_PRODUCT_DEVELOPMENT_REQUIRED. Frozen executable is the
CI #419 pin above; tested integration snapshot is Main
3052035ed9d7e87fd1d1f27441d494cb9217bd7f (CI #421). This append-only
administrative record is not a new executable or a repin; any automatic
CI triggered by this documentation commit is separate from the tested
snapshot and does not require recursive freeze-record commits. No further
development unless a concrete necessary defect or explicit new scope is
identified. No new AGY/ACP/OCR, video acquisition, encoding, export,
release modification or live execution authorization. Source fidelity,
screen readability, provider usage and new launcher end-to-end operation
remain uncertified. Legacy release gates unchanged.

## 2026-12-18 — actual CI #419 launcher operation and visual quality

Owner returned local Windows console evidence and the actual Export
archive. This is subsequent operational evidence, not a new executable
or a repin of the frozen maintenance baseline.

- Owner-side preflight verified all eleven existing acquisition, source,
  job, chunk and prompt files by exact byte count and SHA-256 against the
  earlier preparation report. Restored 17920-byte frozen launcher hash
  1626d98fcf98bad57cf638e0d92fcb413c0d01ae0ff0e288ebd3ed34f237d6a8
  matched. Missing-script and host execution-policy blockers were resolved
  without product modifications (process-scoped RemoteSigned).
- Actual PrepareOnly returned exit 0 at executable
  2d0730900def4db6096bd6de947b55597ee5ce16; same acquisition/job and three
  existing windows, all MISSING with no previous attempts. No new download,
  chunk encoding, ACP, OCR or Export in that preparation run.
- Separate owner-approved RUN selected chunks 1, 2, 3; three sequential
  CLI submission attempts out of three allowed, each CHUNK_PARTIAL_CAPTURED.
  All three had valid captured responses and prior attempt=true. Launcher
  emitted FULL_VIDEO_PROCESSED and PERSONAL_OPERATION_REVIEW_REQUIRED;
  no automatic replay or OCR. Provider internal usage UNKNOWN. Capture
  checks passed according to launcher output; raw ACP wire/receipts not
  independently supplied. No inferred provider call count or billed usage.
- Export ad87c7be9d461166bdf6, MANUAL_EXPORT_PARTIAL_OR_REVIEW_REQUIRED,
  returned ZIP 85856891 bytes, SHA-256
  bf89676cfc603c932d8b324ad41f1428c96a4d4dc7d99e1aa43fe97fa9f60e86.
  Independent archive recheck: CRC pass, 117 files including manifest,
  all 116 declared artifacts match SHA-256 and sizes, quality matches
  manifest; v3 identity recomputation matches
  ad87c7be9d461166bdf6f495c3e5d25ffd7b21080a2a08956958881994f6e93d.
  Three raw responses, 246 speech events, 96 visual events/images,
  42 visual missing events (384 total timeline events). Raw evidence
  retained privately; no source URL, transcript or media published here.
- Speech MISSING 7 events, 16235ms; other reported speech states cover
  652599ms (97.57% of 668834ms). This is event coverage, not CER/WER,
  transcription correctness or independently verified alignment.
- Visual gaps total 434533ms (64.9687% of 668834ms), including clip tails;
  remaining 234301ms (35.0313%) is returned event range, not recognition
  accuracy. Chunk 1 112000/300000ms, chunk 2 53499/300000ms, chunk 3
  68802/68834ms. Code output empty despite visible code-editor content;
  calendar cell details not recovered. Other absent structured types
  cannot be graded without relevant source truth.
- Actual exported PNGs show severe grey blocks and pink/grey distortion
  in chunks 1 and 2 (e.g. 0001-0002, 0001-0005, 0001-0033, 0001-0037,
  0002-0003, 0002-0020); chunk 3 sampled images comparatively intact.
  AGY limitations also report widespread corruption. Frozen av_bundle.py
  derives representative PNGs from prepared transport clips, not the
  original acquisition. The original and clips were not included in
  the Export ZIP. Thus degradation is established in exported evidence,
  but the exact causal stage (source, encoder, decoder/seek, or other)
  is not established. Extremely constrained 4K video bitrate is a
  hypothesis, not a proved root cause. Approximate total stream/container
  rates: original 3900 kbps, clips 355/393/1373 kbps (audio included).
- Owner requests a single local read-only diagnostic: verify original
  and clip hashes, inspect stream metadata and software decode errors,
  compare corresponding source/clip frames and existing exported PNGs,
  distinguish input degradation from decode/seek-dependent effects.
  Diagnostic frame extraction and separate local evidence output only;
  no new video encoding, acquisition, AGY, OCR, product Export, source
  mutation or automatic replay. No quality fix or extra submission
  approved. Do not delete existing attempts or one-shot guard.

Decision: ACTUAL_LAUNCHER_END_TO_END_PASS;
PRACTICAL_PARTIAL_EXPORT_VERIFIED; EXTRACTION_QUALITY_ACCEPTANCE_FAIL;
VISUAL_QUALITY_ROOT_CAUSE_PENDING. The prior maintenance executable
and all historical evidence remain frozen; the newly observed quality
issue is a bounded diagnostic item, not authorization to change the
product or to certify source fidelity. RELEASE_READY false, legacy
release gates unchanged; no new live execution authority.

## 2026-12-18 — owner-directed new YouTube acquisition ceiling: 1080p

Owner requested that new YouTube downloads start at no more than 1080p,
rather than downloading UHD and then reducing transmission resolution.
This is a narrow acquisition-policy change following the observed UHD
transport quality failure; it is not proof of improved extraction quality.
The candidate default is 1080p; explicit lower heights remain available.
New persisted plans above 1080p are rejected, and new downloads from
unsealed historical plans above the ceiling are blocked before external
process invocation. Existing yt-dlp native MP4/M4A format filtering,
post-download resolution validation and explicit download consent remain.

Existing sealed 2160p receipts remain readable and verifiable by original
key. For default URL runs without an explicit height, prefer the exact
sealed new default receipt, otherwise the exact historical 2160p default
receipt for the same video and plan parameters; resolve/verify before
reuse, with no automatic reacquisition. Explicit height selects its own
plan identity. No migration, deletion or replacement of existing source,
job, clips, responses or exports. Cached/local media and historical
read-only validation retain their previous resolution support.
No change to FPS, audio, chunk windows, media/wire limits, OCR, AGY
submission contract or release gates. No real download, encoding, OCR,
AGY or product Export authorized by this change. Existing CI #419
launcher and Main executable remain frozen until candidate regression
acceptance and a separately recorded launcher pin update.

## 2026-12-18 — CI #424 independent acceptance and 1080p maintenance integration

- CI #424 (run 50239880361, pull_request, attempt 1) completed SUCCESS:
  Windows job 154949756587 961/961 passed in 826.448s; Ubuntu job
  154949756659 951 passed and 10 expected Windows-only skips in 227.566s;
  zero failures/errors. Public audit job 154949661217: 202 files, 0
  violations. Compilation, isolated suite and WP4/WP5/Phase 5D/5E/5F
  preflights passed. Three additional regression cases relative to #421.
- Raw WP5_OFFLINE_ACCEPTANCE JSON independently hashed from each job log:
  Windows dfcee9558f33f1d91c06ddaf30011b6ae745331952b19f32f1336a1acde28dc0
  Ubuntu 02e1ecd1bf2d6c320b6894dae3a6e36734192eae104a03dc885a96fc47d2392e
  Exact hashes match; context run/head/checkout/attempt matches. Windows
  nine native checks true, eleven evidence groups; Linux journal process
  kill true, both required_platform_evidence_complete true. Synthetic
  structural acceptance only; actual provider usage UNKNOWN, model_requests
  0, LIVE_EXECUTION_AUTHORIZED false, RELEASE_READY false, HOLD.
- Offline regressions for default 1080p planning, explicit lower height,
  rejecting above-cap new downloads, sealed legacy receipt reuse, format
  filters, consent/identity and no replay all passed on both platforms.
  Existing two-pass fallback and real short synthetic UHD fixture passed.
  No new regression defect found, no additional product change required.
- Tested PR head 4f6d86fa7afbc246ad55e9fad53fa9023417167b;
  CI merge checkout 5918adfc69da3beae12f7e165c6be018b5e65290;
  exact Git tree bd3d8d0d7543a0f6c3da8a155d38728611efdb2a for both.
  Owner approved PR #34 merge; actual merge e2a6a51b03b058358716a5225161ec21e3bd6cbb
  (2026-12-18 07:51:23 UTC), independently verified same tree and zero
  file differences from tested head. Main integration CI is separate.
  https://github.com/mozzibara/youtube-ai-research/actions/runs/50239880361
  https://github.com/mozzibara/youtube-ai-research/pull/34
- Current launcher README archive YTR_LEAN_FINAL_CI424_PS1:
  ytr-personal-final-ci424.ps1, 17920 ASCII/LF bytes, SHA-256
  569e62a39a1bbf19d296d0a48124666ed9586546bff27a8ea4a47761898a274d.
  Exact old archive verified; only Pin and Tree lines changed. Pin
  4f6d86fa7afbc246ad55e9fad53fa9023417167b, tree bd3d8d0d7543a0f6c3da8a155d38728611efdb2a.
  Prior CI #419 launcher and all historical archives remain preserved.
  Static verification only, no new Windows launcher execution. Source
  download ceiling applies only to new acquisitions; exact sealed legacy
  receipt reuse and existing data are preserved. No old assets migrated.
- Prior UHD diagnostic and quality failure remain separate. Actual 1080p
  download and screen readability improvement are NOT verified; no
  claim of complete source fidelity. No further changes to FPS, audio,
  chunk duration, transport caps, model submissions or OCR in this scope.
  No real download, encoding, AGY/ACP, OCR, product Export or release
  modification authorized or performed here.

Decision: CI424_OFFLINE_ACCEPTED; PR34_MAIN_MERGED;
NEW_YOUTUBE_ACQUISITION_1080P; LAUNCHER_REPINNED_STATIC;
NO_NEW_REGRESSION_DEFECT. This administrative record and README archive
do not become the executable pin. Existing v0.1.0 Release and prior
local evidence retained; legacy release HOLD unchanged. Automatic CI
for the merged Main and documentation snapshot is independently tracked;
no recursive documentation/CI freeze cycle required. Integration CI
conclusion not yet independently accepted in this record.

## 2026-12-18 — CI #426 final Main acceptance and 1080p maintenance freeze

- Independent GitHub Actions verification: push CI #426, run
  50251837964, attempt 1, SUCCESS for all three jobs. Exact tested
  Main head and checkout 2c618fed07d1bec28149a25369e2441a654fea10.
  Windows job 154989170616: 961/961 passed, 618.194s, no skip/error.
  Ubuntu job 154989170661: 951 passed, ten expected Windows-only
  skips, 135.013s, no failure/error. Audit job 154988956857:
  PUBLIC_SNAPSHOT_PASS files=202 violations=0. Compilation, required
  FFmpeg encoders, WP4/WP5 and Phase 5D/5E/5F preflights passed.
  https://github.com/mozzibara/youtube-ai-research/actions/runs/50251837964
- Original WP5_OFFLINE_ACCEPTANCE log JSON independently SHA-256
  recomputed and matched both logged digests:
  Windows c89c9f624fa12680312e5cdb68df79a3393ea3acd32c70168954eef452b147d1
  Ubuntu bd65f5b76c23a0ecbfcd40a92c7597d2a4f5a51badf35c279a8abb968391d615
  Run/head/checkout/attempt match. Both required_platform_evidence_complete
  true; Windows all nine checks true and eleven evidence groups present
  (six native fault cases, four journal crash cases, two owned-job
  cases); Linux journal_process_kill true. Structural synthetic
  acceptance only. Model requests 0, provider usage UNKNOWN,
  LIVE_EXECUTION_AUTHORIZED false, RELEASE_READY false, release HOLD.
- Both platforms passed new acquisition height-limit, lower-cap,
  native mux format, legacy sealed receipt reuse and no-replay tests,
  plus existing media size fallback and short synthetic UHD fixture.
  No new regression defects. CI #425 was cancelled, not a failed
  regression; #426 validates the later integrated Main snapshot.
  Cancellation cause not independently established.
- Exact executable pin remains 4f6d86fa7afbc246ad55e9fad53fa9023417167b
  (CI #424 accepted head), tree bd3d8d0d7543a0f6c3da8a155d38728611efdb2a.
  GitHub compare from pin to #426 tested Main shows only README +380
  and docs/DEVELOPMENT.md +54, no deletions or other changed files.
  PR #34 merge e2a6a51b03b058358716a5225161ec21e3bd6cbb retained.
  Current README blob 16d96771692c87179688f7a650bf282193e3c0d6;
  previously independently verified 17920-byte ASCII/LF archive
  YTR_LEAN_FINAL_CI424_PS1, ytr-personal-final-ci424.ps1, SHA-256
  569e62a39a1bbf19d296d0a48124666ed9586546bff27a8ea4a47761898a274d.
  Pin/tree lines and length rechecked; no archive changes or repin.
- New YouTube acquisition ceiling 1080p accepted offline. Existing
  sealed legacy 2160p acquisition reuse, all local historical assets,
  prior launcher archives and v0.1.0 Release remain preserved.
  No new actual download, user video encoding, AGY/ACP, OCR, product
  Export, release change or manual CI rerun. Actual new 1080p source
  acquisition, updated Windows launcher execution and screen readability
  improvement remain unverified. Prior UHD visual quality failure
  remains open; do not equate size/height compliance with fidelity.

Decision: CI426_FINAL_MAIN_OFFLINE_ACCEPTED;
FINAL_1080P_MAINTENANCE_BASELINE_FROZEN; PR34_MAIN_MERGED;
LAUNCHER_PIN_UNCHANGED; NO_ADDITIONAL_REGRESSION_FIX_REQUIRED.
The tested integration snapshot and executable pin above are frozen
independently of this append-only administrative record. Any automatic
CI triggered by this record is separate; no recursive freeze-record
cycle or redundant development is required absent a concrete failure.
No new live execution authority; legacy release HOLD unchanged.

## 2026-12-20 — actual CI #424 acquisition failure and environment recovery

Owner restored the exact 17920-byte CI #424 launcher and verified SHA-256
569e62a39a1bbf19d296d0a48124666ed9586546bff27a8ea4a47761898a274d.
Owner console confirmed checkout 4f6d86fa7afbc246ad55e9fad53fa9023417167b
and tree bd3d8d0d7543a0f6c3da8a155d38728611efdb2a. Explicit YES download
attempt for a new 1080p-capped plan stopped with AV_DOWNLOAD_FAILED_NO_REPLAY.
No new ACP attempts (0/0), no prepared chunks or sealed receipt reported.
The private acquisition directory contained plan.json (204 bytes),
intent.json (144 bytes), empty download-id.txt, no source.mp4 or receipt.
Do not remove or mutate that evidence. Exact video/key retained privately.

Owner metadata-only probe: Python 3.12.10, Deno 2.9.8, Node 22.23.3,
FFmpeg/FFprobe present, approximately 258.5 GB free. yt-dlp 2026.10.26
with EJS 0.8.0 emitted Deno n-challenge TypeError
a.addOnDisposeCallback is not a function and n-challenge solving failed;
format selection still succeeded at 2340x1080, exit 0. Existing pip check
reported no broken requirements. Owner upgraded only yt-dlp[default]
to 2026.12.12 (EJS 0.9.0); pip check passed. Same metadata-only probe
selected 2340x1080 (400+140-3 instead of 400+140-1), exit 0, without
reported challenge warnings. No new actual media download verified.
1080p height filter passed metadata selection; actual download and visual
quality remain unverified. Exact first-download cause cannot be recovered:
frozen av_acquire.py discarded stderr via DEVNULL. Challenge incompatibility
is a strong candidate, not proved as the original fatal error.

Owner approves narrow maintenance development only: persist private
downloader stderr and actual process exit status, preserve existing failed
acquisition bytes and allow one separately confirmed recovery attempt.
No automatic retry, no existing data deletion, no change to height,
format, chunk, encoding, OCR, AGY or release policies. Recovery must not
implicitly prepare chunks or submit to AGY. No actual download or
recovery execution approved in this development action.
CI #426 offline baseline remains historical accepted evidence; new
candidate requires regression acceptance before launcher repin/merge.

### Limited acquisition maintenance candidate

New acquisitions preserve download-stderr.txt and download-result.json
(private raw stderr; actual process returncode or null for no observed exit,
status, stdout/stderr byte counts and SHA-256). Both streams are flushed;
diagnostic metadata is created before success/receipt checks. Legacy sealed
receipts remain valid without new diagnostics. No raw stderr is published.

One separate acquisition-only operation:
`python -B -m ytresearch.av_product acquire --root <source-root> --key <failed-key> --confirm-recovery`.
The operator must first establish that the previous downloader has stopped.
Only the exact known empty-stdout, no-media, unsealed failure layout is
eligible (legacy three files or modern verified nonzero process exit plus
diagnostics). Timeout, unknown exit, partial/completed media, sealed receipt,
tampered evidence or an existing recovery slot block this operation.
An exclusive recovery subdirectory consumes the single recovery slot.
Original file bytes are retained and their SHA-256/size recorded in
recovery/recovery.json, then checked before new receipt sealing and reuse.
Recovery creates separate source, intent, stdout/stderr, result and receipt
files; ordinary acquire/resolve and default URL lookup reuse a verified
recovery receipt without another download. No replay on recovery failure.
No new schema for the original acquisition plan or existing receipt, no
change to acquisition key, 1080p selection, stream-copy mux, model or OCR.
Regression cases use mocked downloader and existing local test fixtures;
candidate CI acceptance remains required. No actual download performed.

## 2026-12-20 — CI #429 independent acceptance and acquisition recovery integration

- CI #429 (run 50634160651, pull_request, attempt 1) SUCCESS:
  Windows job 156239593244: 967/967 passed, 1076.445s;
  Ubuntu job 156239593250: 957 passed, ten expected Windows-only skips,
  126.016s. No failures/errors. Public audit job 156239509103:
  PUBLIC_SNAPSHOT_PASS files=202 violations=0. Compilation, required
  FFmpeg encoders and WP4/WP5/Phase 5D/5E/5F preflights passed.
  Six additional regression cases versus CI #426, all passed on both OSes:
  stderr/exit preservation, modern evidence/CLI consent and tamper check,
  timeout fail-closed, legacy one-shot recovery/reuse, failed recovery
  no replay/original preservation, existing media/receipt refusal.
  Prior 1080p cap, legacy UHD reuse, native mux, consent and two-pass
  synthetic fixture regressions passed. No new regression defect found.
- Raw WP5_OFFLINE_ACCEPTANCE JSON independently SHA-256 recomputed:
  Windows 2ae88d9999c63912893761021eddabd48086b6f2057c02cece92fcfbfd5365a6
  Ubuntu 48fe5a9e89d2fab22311e0650c80ac3d594a5283861b140951a2975886379dd3
  Both exact matches, run/head/checkout/attempt match. Windows nine
  native checks true, eleven evidence groups (six native faults,
  four journal crashes, two owned-job cases); Linux journal process
  kill true. Both required_platform_evidence_complete true. Structural
  synthetic evidence only. model_requests 0, provider usage UNKNOWN,
  LIVE_EXECUTION_AUTHORIZED false, RELEASE_READY false, HOLD.
- Tested head aacff41b1383ab7e87249fefcc03006ac9e3d407;
  CI merge checkout f87e0de26bb5b183afd46dbfdd361cfdc2400550;
  identical tree d717de79df5bbc67c11fff640dbf3eb6c02f27d3.
  Owner authorized PR #35 merge; actual Main merge
  3ae82dc1b7aa366bd9ff80eca5da88a56afe9b15 (2026-12-20 14:25:32 UTC).
  Independently checked merged tree equals tested tree, zero file
  differences. No additional product or test change after acceptance.
  https://github.com/mozzibara/youtube-ai-research/actions/runs/50634160651
  https://github.com/mozzibara/youtube-ai-research/pull/35
- New current README archive YTR_LEAN_FINAL_CI429_PS1:
  ytr-personal-final-ci429.ps1, 17920 ASCII/LF bytes, SHA-256
  58ddb0eea7ca47e0acd2612529bc65c591f453e3d4e0b24d3c72cbcd069de3c8.
  Prior CI #424 archive independently checked; only Pin and Tree
  lines changed. Pin aacff41b1383ab7e87249fefcc03006ac9e3d407, tree
  d717de79df5bbc67c11fff640dbf3eb6c02f27d3. Historical archives unchanged.
  README restore instructions now check the actual saved file and avoid
  interactive standalone else (observed owner restoration error).
  Static launcher verification only; no new Windows execution.
- Actual first-download stderr cannot be recovered retrospectively.
  Owner's yt-dlp/EJS upgrade and metadata probe are recorded above;
  actual new 1080p acquisition and explicit recovery remain unverified.
  Preserve private failed evidence and require separate recovery approval.
  No actual acquisition, AGY/ACP, OCR, user video encoding, product export
  or release change performed. Existing v0.1.0 Release remains intact.

Decision: CI429_OFFLINE_ACCEPTED; PR35_MAIN_MERGED;
DOWNLOAD_DIAGNOSTICS_AND_SINGLE_RECOVERY_OFFLINE_ACCEPTED;
LAUNCHER_REPINNED_STATIC; NO_NEW_REGRESSION_DEFECT.
The merged Main and administrative documentation snapshot have separate
automatic CI. This record is not a new executable pin. Final integrated
Main acceptance is pending; do not recursively repin documentation.
No new live execution authority; legacy release HOLD remains.

## 2026-12-20 — CI #431 final Main acceptance and recovery maintenance freeze

- Independent GitHub Actions verification: push CI #431, run
  50637361138, attempt 1, SUCCESS for all three jobs. Exact tested
  Main head and checkout ebc2717302aa1ec90e0de7ecddf888c33cb95b97.
  Windows job 156249692674: 967/967 passed, 939.569s, no skips.
  Ubuntu job 156249692716: 957 passed, ten expected Windows-only
  skips, 125.373s. No failures/errors. Audit job 156249619109:
  PUBLIC_SNAPSHOT_PASS files=202 violations=0. Compilation, required
  FFmpeg encoders, WP4/WP5 and Phase 5D/5E/5F preflights passed.
  https://github.com/mozzibara/youtube-ai-research/actions/runs/50637361138
- Original WP5_OFFLINE_ACCEPTANCE log JSON independently SHA-256
  recomputed and matched both logged digests:
  Windows f5ad485bffdc94213ea605076d5e7d0ed82b4e4dbbbe04a7c8af799cdf4d5242
  Ubuntu 42e57da125d2be4a0c2e6cd95cba6fc73d6234d68e44e5af5b41d22b8736995f
  Run/head/checkout/attempt matched. Both required platform evidence
  complete; Windows nine checks true and eleven evidence groups,
  Ubuntu journal_process_kill true. Structural offline evidence only.
  Model requests 0, provider usage UNKNOWN, LIVE_EXECUTION_AUTHORIZED
  false, RELEASE_READY false, release HOLD.
- All six added acquisition tests passed again on both platforms:
  stderr/exit persistence, modern failure evidence and CLI consent,
  timeout refusal, legacy one-shot recovery/reuse, failed recovery
  no replay/original preservation, existing media/receipt refusal.
  No new regression defect. CI #430 cancelled; cause not established.
- Exact executable pin aacff41b1383ab7e87249fefcc03006ac9e3d407,
  tree d717de79df5bbc67c11fff640dbf3eb6c02f27d3 retained. Compare
  from pin to tested Main: only README +385 and DEVELOPMENT.md +56,
  no deletions or other changes. PR #35 merge
  3ae82dc1b7aa366bd9ff80eca5da88a56afe9b15 retained.
  CI429 launcher 17920 ASCII/LF bytes, SHA-256
  58ddb0eea7ca47e0acd2612529bc65c591f453e3d4e0b24d3c72cbcd069de3c8.
  Owner console confirmed exact launcher restored and file hash matched.
  Owner recovery script stopped at missing independent freeze record,
  reporting zero recovery CLI attempts. This is expected protection,
  not a failed downloader attempt. No new actual download verified.
- This acceptance satisfies the independent record prerequisite for
  the existing one-shot acquisition-only recovery script, not consent
  to download or model dispatch. Separate owner RECOVER confirmation,
  original evidence checks, environment and process checks, exclusive
  recovery slot and no-replay rules remain required. No new actual
  downloads, encoding, AGY/ACP, OCR, export or release modification
  performed by this verification. Actual recovery and visual fidelity
  remain unverified. New YouTube height ceiling remains 1080p.

Decision: CI431_FINAL_MAIN_OFFLINE_ACCEPTED;
FINAL_ACQUISITION_RECOVERY_MAINTENANCE_BASELINE_FROZEN;
PR35_MAIN_MERGED; LAUNCHER_PIN_UNCHANGED;
NO_ADDITIONAL_REGRESSION_FIX_REQUIRED.
Tested integration snapshot and executable pin are frozen independently
of this append-only record. Any automatic documentation CI is separate;
no recursive freeze-record cycle absent a concrete failure.
No new live execution authority; legacy release HOLD unchanged.

## 2026-12-21 — actual 1080p recovery, byte-identical preparation and audio-access failure

Owner console evidence from CI #429 pinned executable (CI #431 accepted):
- Launcher restored with exact 17920-byte archive hash recorded above.
  Freeze gate initially stopped with zero attempts; after freeze passed.
  Separate RECOVER consent, verified original failure, Python dependencies
  and environment (yt-dlp 2026.12.12/EJS 0.9.0), one recovery CLI attempt.
  Actual downloader EXITED returncode 0; stdout 16 bytes, stderr 0 bytes,
  both hashes checked by receipt reverification. Existing legacy plan
  204 bytes, intent 144 bytes and empty download-id.txt retained and
  verified before/after. Exclusive recovery slot consumed; no replay.
  ACQUISITION_RECEIPT_SEALED, native mux policy, no new model requests.
  Actual first failure cause remains unproved (original stderr discarded).
  Actual codec preservation relative to YouTube input is not verified.
- Recovered MP4 10104565 bytes, SHA-256
  8074224b1d6c28068b31c9a6e705c72c1d2c8456a3b7aeee675d1953af29d32f.
  2340x1080 AV1 Main, 30 fps, 6009 frames, 200300 ms video,
  AAC LC stereo 44100 Hz, 200.364989 s audio, both start at zero.
  FFprobe video 268701 bps, audio 127999 bps, container 403446 bps.
  PrepareOnly reused sealed recovery without new download. One window
  0..200300 ms, zero boundary delta, original and prepared MP4 same size
  and SHA-256 (owner read-only verification); no preparation-added
  compression loss. Media 10104565 <= 14800000 bytes, ACP upper bound
  13489599 <= 20000000 bytes. Prompt hash matched. No additional
  encoding needed for this clip. Absolute source fidelity and complete
  stream decode were not established. Different content from prior UHD.
- Owner separately approved RUN with MaxChunks 1, Carbon/High requested,
  extra paid credits OFF per console, one new CLI attempt of one allowed.
  PARTIAL captured, all one chunk has valid response, practical partial
  Export generated, no OCR or automatic retry. Provider usage, effective
  model/effort and provider-received media hash remain UNKNOWN.
  FULL_VIDEO_PROCESSED denotes valid response coverage, not accuracy.

Independent review of supplied existing Export ZIP (no new inference):
- ZIP 54181077 bytes, SHA-256
  dc42074763357c900997afbd6694df3333a1b6508200338f6d6993e14c4315f7.
  CRC pass, 114 entries; 113 manifest artifact byte counts/hashes match.
  Response SHA-256
  2c00277763ef11ac6478fbcb43fc62d1191edb1798bff12613ba559a7537434c.
  All 91 PNGs decode, 2340x1080; all distinct hashes; contact-sheet
  review found no severe gray-frame collapse like prior UHD case.
  Visual events 91, returned interval union 200000/200300 ms (99.8502%),
  no internal gaps, final 300 ms unobserved. Response reports 1-fps
  visual sampling and 1000 ms precision; these are model-reported,
  not independent provider instrumentation. Prior UHD returned visual
  range 35.031%; comparison is descriptive across different videos.
- Speech events: one MISSING interval 0..200300 ms, zero speech text,
  100% missing versus prior UHD 2.427% missing. Model limitation reports
  no direct audio access and only sampled visual frames, explicitly
  refuses to substitute burned-in subtitles. The actual prepared file
  includes AAC and is byte-identical to the acquired MP4. Exact point
  of audio access loss (client/media decode/provider preprocessing/model
  context) is UNKNOWN; neither AV1 causation nor provider audio absence
  is independently proved. No new submission warranted by this record.
- Returned structures include 448 slide entries, 2133 chart labels
  (88 distinct), 36 diagram edges (one distinct), four tables/CSV,
  180 cells (153 nonempty, 8 empty strings, 19 null). No chart numeric
  series or axis-label structures. Empty code/formula/terminal arrays
  are not failures without corresponding source content. Screen/table
  inspection found Korean header and numeric transcription errors
  (including +100000 versus +300000) and representative-image/event
  mismatch at requested 169000 ms. Root cause of timing mismatch and
  global character/cell accuracy unverified without original video.
  Returned interval coverage is not actual frame observation or accuracy.
  Manifest/Export integrity PASS does not imply extraction quality PASS.

Decision: ACTUAL_SINGLE_RECOVERY_PASS; ACTUAL_1080P_PREPARATION_PASS;
SOURCE_CHUNK_BYTE_IDENTICAL; PRACTICAL_PARTIAL_EXPORT_VERIFIED;
EXTRACTION_QUALITY_ACCEPTANCE_FAIL; AUDIO_ACCESS_ROOT_CAUSE_PENDING.
Download maintenance closed for this observed case; offline CI #431
freeze and CI429 launcher unchanged. Preserve all existing acquisition,
attempt, response and export bytes; no automatic replay. Next authorized
investigation is read-only existing ACP attempt/session/send/sent/capture,
incoming response and incoming turn/stderr evidence, with existing job
and media hash anchors. The request digest and local write receipt are
not provider receipt proof; outgoing full frame is not persisted by this
product path. No new download, encoding, frame extraction, AGY, OCR,
speech inference or product Export in this investigation. No private
video ID, acquisition/job IDs, local paths, raw logs or transcript
published here. Release HOLD remains; no additional live authority.

### 2026-12-21 — existing ACP evidence-chain investigation closed

Owner returned read-only diagnostic ytr_ci429_acp_audio_readonly_v1:
39/39 checks passed, 15/15 existing files unchanged by size and SHA-256.
Job/acquisition/media/prompt/attempt/session/send/sent/capture/turn/
incoming/export manifest links verified. Source and chunk byte-identical.
AGY CLI 1.6.0, requested gemini-4-carbon/high; same-session config
readback candidate match only. Advertised audio/image/embeddedContext
all true; native MP4 support UNKNOWN. No provider effective model proof.

Request ID 3, 13486563 bytes recorded and written locally (equal).
Request digest recorded, outgoing full frame not retained and digest
not independently reconstructed. Pinned code embeds entire MP4;
provider-received media hash and actual audio availability UNKNOWN.
Capture: 88 frames, 17 agent message chunks, 64 ignored thought chunks,
six other updates, one end_turn response; session and message sequence
consistent, owned child stopped, no format recovery. Reconstructed
agent message, incoming and exported response 172024 bytes, identical
SHA-256 2c00277763ef11ac6478fbcb43fc62d1191edb1798bff12613ba559a7537434c.
Existing stderr empty (0 bytes). No local capture/export response loss
identified. Empty stderr and audio capability do not prove decoding.

Response explicitly reports no audio access, 1-fps sampled visuals,
one speech MISSING interval 0..200300 ms and 91 visual events.
This is model-reported limitation, not provider telemetry. Client MP4
decode, provider preprocessing, model context or inaccurate self-report
remain unresolved; AV1 causation not proved. No concrete local code
defect found in checked path. Prior UHD speech range is not a controlled
codec comparison. No need to repeat local evidence-chain investigation
absent new evidence or a concrete inconsistency.

Decision: LOCAL_EVIDENCE_CHAIN_VERIFIED_AUDIO_ROOT_CAUSE_UNRESOLVED;
LOCAL_EVIDENCE_INTEGRITY_REVIEW_CLOSED; EXTRACTION_QUALITY_ACCEPTANCE_FAIL.
No new AGY/ACP, download, encoding, OCR, ASR or Export; zero product
files written in diagnostic. Preserve CI #431 freeze, launcher pin,
existing original/captured/export evidence and release HOLD.
Owner requests source inventory and minimal local ASR integration design,
not actual inference or new model dispatch. No private identifiers,
session tokens, raw logs or transcript published.

### 2026-12-21 — minimal local ASR design (R01/R03, implementation pending)

Survey of exact CI429 executable tree: 83 ytresearch Python modules,
eight tools, three scripts and four requirements files retrieved and
searched for ASR engines and speech/timeline integration identifiers.
Relevant implementations and existing AV product/speech/quality tests
inspected in detail. No integrated acoustic ASR engine or dependency
identified. Collector imports captions; manual_verbatim and WP4/WP6
prepare/import/export supplied/provider transcripts, not local ASR;
timeline.py is the historical transcript/AGY summary path. Do not
rebuild these or conflate captions with actual speech.

Reuse av_source.inspect/recheck, av_acquire sealed recovery, manual_load/
manual_results, av_speech interval/state validation and speech_metrics,
av_quality scoring, av_bundle.build_manual and its verified cached-image
reuse pattern, existing extract-export dispatch and write_once.
Archived WP6 speech integration is source-bound historical import, not
an ASR engine and not the current manual-product speech supplement.
Current build_manual has only a visual supplement; no local speech hook.

Selected candidate: explicit local faster-whisper/CTranslate2,
multilingual Whisper large-v3, CPU int8 initial profile subject to
owner hardware/compatibility preflight. No engine/model sweep.
Optional dependency and pre-staged exact local model directory; pin
installed versions and model hashes before inference; no implicit
download, translation, cloud fallback or AGY/OCR. Decode only existing
AAC stream to 16-kHz mono PCM in memory; preserve source/clip hashes,
audio PTS offset, sample duration, raw ASR segments and diagnostics.
First actual target is already captured single full-MISSING window,
zero audio start offset. Record audio tail beyond video; do not invent
timestamps or silence, preserve MISSING for uncertain/uncovered spans.
Only project segments wholly inside original MISSING speech intervals;
retain AGY speech elsewhere; do not split text at an uncertain boundary.
ASR text is a candidate, not certified verbatim or provider output.

Minimal implementation candidate: av_speech.py local optional adapter
and evidence validation; av_bundle.py speech supplement plus verified
base image reuse (no FFmpeg visual extraction); av_product.py explicit
or cache-only supplement dispatch; av_cli.py additive extract-export
options; existing test_av_speech.py and test_av_product.py fixtures.
Use existing allowed paths; no new CLI commands or Python modules.
No default CI model installation. Explicit local runtime dependency
is a narrow exception requiring owner Scope approval under V9.
Keep old raw response, attempt, manifest and export bytes immutable.
Seal separate ASR evidence with source/job/response/model/config hashes;
new export identity binds exact base manifest and ASR digest. Preserve
visual, image, structure and raw AGY artifacts; emit attributed speech
candidate timeline/transcript/report and honest quality/missing metrics
with review required. No automatic rerun or silent status promotion.
Cache-only reuse must reject mismatched input or damaged artifacts.

Mocked tests: missing model/dependency, offset/duration and interval
validation, absent speech stays MISSING, overlap/cross-boundary refusal,
original speech retention, stale/tampered evidence rejection, exact
cached image preservation, no invocation of AGY/OCR/network/video
encoding, immutable prior export and stable legacy default path.
Actual one-job inference only under separate owner approval after
implementation acceptance; use existing audio, independent human
reference and existing raw/normalized CER/WER/onset evaluation;
existing normalized CER <= 0.10 criterion is a quality target, not a
claim. Report missing speech and timing separately; no forced precision
or fidelity assertion. Visual/table errors remain independent.
No local ASR installed, downloaded, executed or integrated here.

Decision: LOCAL_ASR_MINIMAL_DESIGN_SELECTED; SCOPE_AMENDMENT_PENDING;
NO_NEW_AGY_REQUIRED_FOR_EXISTING_CAPTURE; ACTUAL_ASR_QUALITY_UNVERIFIED.
CI431 maintenance freeze and CI429 launcher remain unchanged.

### 2026-12-21 — LOCAL_ASR_MINIMAL_SUPPLEMENT_V1 approved implementation candidate

Owner explicitly approved minimal V9 amendment and implementation.
Policy commit b428eae4b3860a7f7ce6a660ba11e605ddefa994 updates only
leading FINAL_SCOPE_V9 and AGENTS.md; archived prompts, historical
PR31 checker and workflow unchanged. Existing CI431 freeze and CI429
launcher untouched. Product candidate on separate feature branch;
no Main merge or release approval. R01 missing actual speech / R03
same-source timeline and output integration only.

- av_speech.py: optional locally staged faster-whisper/CTranslate2
  adapter, strict model/runtime manifest, audio-only PyAV resampling
  to 16000 Hz float32 mono, zero initial PTS and contiguous sample
  checks (one-sample rounding tolerance), <=301000 ms audio, within
  1000 ms of video. Record PCM hash/sample count/tail; no new media file.
  Runtime candidate large-v3 CPU int8, beam 5, transcribe, automatic
  language, temperature 0, no VAD/word timestamps/initial prompt,
  previous-text conditioning disabled. Consume one generator invocation.
  Preserve raw segment strings and diagnostics; reject invalid timing,
  overlap/nonfinite values. Conservative candidate screen: logprob >= -1,
  no-speech probability <= .6, compression ratio <= 2.4; these are
  screening thresholds, not calibrated accuracy or proof of silence.
  Out-of-range/cross-boundary/uncertain intervals remain MISSING.
  20 ms timestamp grid is nominal, not independently accurate.
- av_bundle.py: verify exact original v3 export identity, source,
  capture, response, manifest and every registered artifact, validate
  speech projection and visual/index links; cap reused artifacts at
  512 MiB. Copy existing raw responses, visual structures, tables,
  images, source and visual-index bytes unchanged. Generate attributed
  speech candidate timeline/transcript/report/quality and separate
  manifest. Preserve original PARTIAL and review-required status;
  do not convert uncovered speech into SILENCE. No image extraction.
- av_product.py and av_cli.py: explicit single-chunk local-ASR path
  only for already captured PARTIAL with zero-offset, byte-identical
  source/chunk and missing speech. Recheck source before/after,
  exclusive local-asr intent directory, no replay even on interruption,
  retain failure code. Seal canonical evidence.json, digest-bound
  cache-only reuse; no inference or model dependency on cache-only path.
  New export identity binds exact base manifest and evidence SHA.
  Legacy default, AGY, OCR and paired paths unchanged.
- Existing test_av_speech.py and test_av_product.py: synthetic/mock
  contract cases for evidence timing/overlap/uncertainty, existing
  speech preservation, model file/runtime pins, single fixed-option
  inference adapter, one-shot and cache reuse, original artifact
  preservation, altered evidence/exports, failure slot and option scope.
  Real model installation, decoding of owner's media and ASR not
  executed. CI regression and actual local runtime quality remain pending.

Optional runtime preparation contract (separate future owner operation):
Use a dedicated private, flat model directory with exactly config.json,
model.bin, preprocessor_config.json, tokenizer.json, vocabulary.json,
and ytr-asr-model.json. Candidate upstream model
https://huggingface.co/Systran/faster-whisper-large-v3/tree/edaa852ec7e145841d8ffdb056a99866b5f0a478
is the selected revision. Download/install only as a separately approved
environment setup; never from the product command. Manifest is canonical
research_batch.json_bytes of an object with schema av_local_asr_model_v1,
model Systran/faster-whisper-large-v3, revision above, files mapping each
of the five filenames to size_bytes/sha256, versions mapping
faster-whisper, ctranslate2, av, numpy, tokenizers to exact installed
distribution versions. Actual hashes and versions must be established
on owner PC; manifest pins local bytes, not independent upstream provenance.
The product compares all file hashes and versions before and after inference.
Tokenizer file required to prevent the library's missing-tokenizer fallback.
No optional ASR dependency is added to default requirements or CI.

After separate operational approval and candidate acceptance:
existing extract-export JOB --root ROOT --source-root SOURCE_ROOT
--local-asr-model-dir MODEL_DIR consumes one local inference slot;
--local-asr-evidence EVIDENCE_SHA256 instead reuses the sealed evidence
from the same job's local-asr/evidence.json, with no inference.
Flags mutually exclusive with each other and OCR/paired paths.
Both require the existing original captured export. No automated retry.
No actual provider model request is added; local inference count is
reported separately. The initial model must be validated on real audio
against independent reference before declaring speech quality accepted.

Decision: LOCAL_ASR_SCOPE_APPROVED; LOCAL_ASR_IMPLEMENTATION_CANDIDATE;
OFFLINE_REGRESSION_PENDING; ACTUAL_ASR_EXECUTION_NOT_AUTHORIZED.

### 2026-12-21 — CI #436 independent acceptance, PR #36 merge and minimal ASR operation

- CI #436, run 50705484248, pull_request attempt 1, SUCCESS.
  Windows job 156464049864: 973/973 passed, 511.613s.
  Ubuntu job 156464049785: 963 passed, ten expected Windows-only
  skips, 157.813s. Zero failures/errors. All six added local-ASR
  tests passed individually on both platforms. Compilation, FFmpeg
  encoders and WP4/WP5/Phase 5D/5E/5F preflights passed.
  Audit job 156463915971: PUBLIC_SNAPSHOT_PASS files=202 violations=0.
  Historical PR31-only scope stage skipped by condition; independently
  compared approved nine-file change set (+799/-4), no new files,
  default dependency or workflow changes. No new regression defect.
  https://github.com/mozzibara/youtube-ai-research/actions/runs/50705484248
- Raw WP5_OFFLINE_ACCEPTANCE independently SHA-256 recomputed:
  Windows 6afdc6fb20af41360e17fea1cb884ac2cc33dea7b7f7f79ca85ae0547da03a52
  Ubuntu ac8459521b27467a69a99bbd80abb1a0a7364e3ed1dd457cd6260d6d1c46a620
  Both match logged digest, run/head/checkout/attempt match.
  Required platform evidence complete; Windows nine true checks,
  eleven structural evidence groups; Ubuntu journal_process_kill true.
  Model requests 0, provider usage UNKNOWN, LIVE_EXECUTION_AUTHORIZED
  false, RELEASE_READY false, release HOLD. ASR tests synthetic/mock,
  not real acoustic inference or real AAC PTS/resampling acceptance.
- Tested head 6b7630d70deda190b0255c9dd8281c826eb74e09;
  checkout 08d2b122c722fc0b2b1eac26c05a46ef189fa0e9; common tree
  54c42e71109e7b5df6fd530cd119cad052ee3316.
  Owner authorized PR #36 merge. Main merge
  0fe2e43cca6e3f04c3e908fd246bd14b9d375c24 (2026-12-21 01:30:10 UTC).
  Verified exact tested tree, zero file differences.
  https://github.com/mozzibara/youtube-ai-research/pull/36
  Keep CI436 head/tree as explicit ASR candidate execution pin; no
  ordinary launcher change, no recursive repin to documentation commit.
  Main integrated regression is tracked separately before local inference.

Minimal operation (procedure selected, not executed):
1. Read-only owner hardware/Python preflight: CPU architecture/cores,
   total/available RAM and disk, GPU inventory (CPU remains selected),
   Python 3.12 x64, existing package versions and pip check, clean
   tracked Git status. Confirm free storage and CPU int8 availability
   before inference; suggested practical floor 16 GiB RAM and 10 GiB
   free space, not proven minimum or guarantee. If insufficient, stop.
2. Fetch and verify exact CI436 pin/tree and integrated Main acceptance.
   Preserve existing .venv and CI429 launcher. Prefer a separate private
   ASR virtual environment outside repository using existing Python 3.12.
   Candidate faster-whisper==1.2.1 with repository requirements-multimodal
   and compatible wheel dependencies; inspect resolver plan and pin
   resolved versions, pip check, import PyAV/NumPy/CTranslate2/tokenizers/
   faster_whisper; require int8 in supported CPU compute types.
   No unreviewed package upgrades or silent GPU/model fallback.
3. Separate approved environment preparation only: download the five
   files at exact Systran/faster-whisper-large-v3 revision recorded above,
   stage outside Git; approximately 3.09 GB model. Use staging separate
   from final flat directory (exclude downloader cache, README and
   metadata). Verify expected upstream revision and available upstream
   file digests, record actual sizes/hashes; generate canonical local
   ytr-asr-model.json using existing research_batch.json_bytes and exact
   installed versions. Verify using local_asr_model. Archive pip freeze
   privately. Model loading/profile preflight only, no transcribe call.
4. Before consuming the ASR slot, use existing manual_load/manual_results,
   av_source.recheck and av_bundle.local_asr_base to verify original
   captured PARTIAL, base export manifest/artifacts, source/chunk hashes
   and timing. Run existing local_asr_decode only for the approved clip
   (no acoustic inference or file creation); verify PCM metadata,
   contiguous PTS and audio duration. This is an optional read-only
   technical preflight before the single inference, not model replay.
   Stop for any actual defect, preserve all evidence.
5. After explicit separate owner approval, run exact pinned
   extract-export JOB --root ROOT --source-root SOURCE_ROOT
   --local-asr-model-dir MODEL_DIR once. No normal Launcher invocation.
   Set Hugging Face offline mode after staging; no network model fetch,
   new AGY/OCR, video download, video encoding or frame extraction.
   Existing one 200300-ms captured PARTIAL window only; no existing
   local-asr attempt directory allowed. No replay if slot exists.
6. Validate sealed ASR evidence and new manifest, exact hashes of
   original export and retained visual artifacts, source/response
   binding and remaining MISSING intervals. If evidence sealed but
   export failed, only consider exact digest-bound --local-asr-evidence
   after inspecting cause and output state; no new inference and no
   deletion. Damaged/unsealed destination requires review, not clobber.
   Independently listen and evaluate against actual reference with
   existing speech metrics; normalized CER target <=0.10, raw CER/WER,
   omissions, invented speech and timing separately. Keep REVIEW_REQUIRED
   and prior visual/table defects; no automatic quality promotion.

Decision: CI436_OFFLINE_ACCEPTED; PR36_MAIN_MERGED;
LOCAL_ASR_MINIMAL_OPERATION_SELECTED; ACTUAL_ASR_RUNTIME_UNVERIFIED;
ACTUAL_ASR_EXECUTION_NOT_AUTHORIZED.
No model/package download or installation, new inference, media changes,
provider call, OCR or Export performed here. Historical CI431 freeze,
CI429 launcher, original evidence and release assets preserved.

### 2026-12-21 — CI #438 final Main acceptance and local ASR offline baseline freeze

Independent final Main regression acceptance (push, attempt 1):
- CI #438 run 50708130227 completed SUCCESS; all three jobs successful.
  Windows job 156472405873: 973/973 passed, 770.336s.
  Ubuntu job 156472405892: 963 passed, ten expected Windows-only
  skips, 212.306s. Zero failures/errors on both platforms.
  Each of the six local-ASR tests passed individually on both platforms.
  Compilation, FFmpeg encoder check, WP4/WP5 and Phase 5D/5E/5F
  preflights passed. Public source audit job 156472346041:
  PUBLIC_SNAPSHOT_PASS files=202 violations=0.
  Historical PR31-only scope step skipped by condition, not a pass;
  approved change scope independently verified in CI436 acceptance.
  CI437 run 50707898843 cancelled; no pass claim or inferred cause.
  CI438 supplies the exact final Main evidence.
  https://github.com/mozzibara/youtube-ai-research/actions/runs/50708130227
- Extracted raw WP5_OFFLINE_ACCEPTANCE JSON from each actual job log;
  independently recomputed SHA-256 and matched logged digests:
  Windows 928cee787704c30a429b74bbacb4648f3ddbae08b0ecffaa20006d7d3159a04e
  Ubuntu 29b18d681da956e70fb2ff3500baae81a01fa0b1ace1cf9602f32717ea3d0f69
  Both bind exact run ID, attempt 1, head and checkout. Required
  platform evidence complete. Windows nine true checks and eleven
  structural evidence groups; Ubuntu journal_process_kill true.
  Raw acceptance is UNIT_SUITE_PASS_ONLY/PENDING_EXACT_FULL_CI;
  external workflow, audit and commit comparison supply offline
  acceptance, not actual transport or ASR quality attestation.
  Model requests 0, provider usage UNKNOWN, actual_transport BLOCKED,
  LIVE_EXECUTION_AUTHORIZED false, RELEASE_READY false, release HOLD.
- Exact tested Main head and checkout
  08c6be13bf5ee68490f86f5b005169a7293403c7
  tree 74c1670fc37daf71fb5da20d294ddbbeb0c46828.
  CI436 accepted execution pin 6b7630d70deda190b0255c9dd8281c826eb74e09
  tree 54c42e71109e7b5df6fd530cd119cad052ee3316 unchanged.
  Direct pin-to-tested-Main comparison: DEVELOPMENT.md +90/-0 only;
  no executable, tests, dependencies, workflow, policy or README
  differences. PR36 merge 0fe2e43cca6e3f04c3e908fd246bd14b9d375c24
  remains accepted. Keep the CI436 ASR execution pin/tree and CI438
  Main acceptance anchor separate. This append-only freeze record
  is administrative; do not recursively repin to its own commit.
- No regression fix indicated by the independently reviewed evidence.
  Freeze the optional single-chunk local ASR implementation and existing
  LOCAL_ASR_MINIMAL_OPERATION_V1. CI431 maintenance freeze and CI429
  ordinary launcher remain unchanged. Existing v0.1.0 release ID
  485761131 and both assets (893659309 / 11102 bytes;
  893659310 / 11714 bytes) preserved per release API.
- ASR tests remain synthetic/mock; real owner hardware, dependency
  resolver, large-v3 model files, CPU INT8 support, AAC PTS/resample,
  local inference, new export and CER/WER/timing fidelity unverified.
  Remaining work: owner hardware preflight, separately authorized
  optional environment/model staging, read-only source/base/PCM
  preflight, separately approved one local inference, and independent
  quality review. No automatic replay or new AGY/OCR/YouTube download,
  video encoding or frame extraction. No actual ASR execution
  authorization granted by this freeze.

Decision: CI438_FINAL_MAIN_OFFLINE_ACCEPTED;
LOCAL_ASR_OFFLINE_BASELINE_FROZEN; ASR_EXECUTION_PIN_UNCHANGED;
NO_ADDITIONAL_REGRESSION_FIX_REQUIRED; ACTUAL_ASR_RUNTIME_UNVERIFIED;
ACTUAL_ASR_EXECUTION_NOT_AUTHORIZED; RELEASE_HOLD.

### 2026-12-22 — actual local ASR preparation, PCM acceptance and first attempt failure

Operator V3 preparation: Intel i5-1335U (10 cores/12 threads), 16 GiB
installed, 6.18 GiB available at preparation, 246.72 GiB free disk,
Python 3.12.10 x64. Owner reduced available-RAM preparation threshold
from 8 to 4 GiB (not a proven inference memory minimum). Dedicated
venv and detached CI436 execution worktree; 37 resolved packages,
pip check PASS, faster-whisper 1.2.1, CTranslate2 4.9.4, av 17.1.0,
numpy 2.5.5, tokenizers 0.23.3, huggingface-hub 2.8.0.
CPU int8 supported; five model files verified at pinned upstream
revision, model load profile PASS (multilingual, 128 mels, CPU int8).
Model manifest SHA-256 2b32cd46bb049d63f3c3c4e8ff5ee788e6a71a5a48193cae2011c70509739869.
Prepared receipt SHA-256 d433243f6fd72ab7043b1ecb29993a54cf4519f3dc762335c44468f3c46cb353.
Environment preparation did not invoke acoustic inference.
Read-only source/base/PCM preflight PASS: existing 200300 ms single
chunk, 113 registered artifacts and 91 images verified; 16000 Hz
mono float32, 3205840 samples from zero, 200365 ms decoded audio,
1040 tail samples (65 ms). PCM SHA-256
636176deb11526772c43903090d6f6df500d960bd95f6ff917e39af2e2e5b340.

Operator explicitly approved RUN-ASR-ONCE; available RAM 6.28 GiB.
Preflight passed again. local_asr_infer returned its segment list
and language; av_product.py:575 called local_asr_validate, which
rejected a row at av_speech.py:2016 with AV_LOCAL_ASR_SEGMENT.
No individual failing predicate/value retained. Do not attribute
to timing overlap, model defect or resource exhaustion without evidence.
Read-only attempt inspection: intent.json 2429 bytes SHA-256
ae29a9740d9075ad093c843e287df997ecb039f2c294e7f852aea0ff5b7a9e8e;
failure.json 105 bytes SHA-256
409ae680915adc80dd5621b8df768d4294ba962a455d03e1c3989a058e6438db.
Independent canonical JSON reconstruction of intent, failure and
embedded model manifest matched all three reported sizes/digests.
This verifies submitted evidence consistency, not remote PC bytes.
Only those two attempt files exist; evidence.json absent, only
original export remains. Existing inference slot consumed, raw
results not persisted by old code, no official cache-only recovery.
No successful integrated export or actual ASR accuracy acceptance.

Confirmed defects: raw returned segment data lost on validation
failure; aggregate error obscures row/predicate; one rejected row
blocks all otherwise usable candidates. Preserve CI438 historical
offline PASS but actual operational acceptance FAIL. Owner approved
LOCAL_ASR_FAILURE_RECOVERY_V1: bounded corrective implementation,
raw-before-validation capture, explicit row-level rejection reasons,
conservative valid-only projection, immutable first failure and
at most one separate recovery inference after new CI acceptance
and explicit operator approval. No AGY/OCR/model or video download,
encoding or frame extraction; no inference in development. Exact
failed predicate remains UNKNOWN; no arbitrary timestamp repair.

### 2026-12-22 — LOCAL_ASR_FAILURE_RECOVERY_V1 corrective implementation candidate

Owner-approved scope amendment on separate recovery branch; the first
failure record on Main and CI438 historical freeze remain unchanged.
Changes within existing av_speech.py, av_product.py, av_bundle.py and
two existing tests. No new module, dependency, CLI command or workflow.

- Immediately seal raw-segments.json after local_asr_infer returns,
  before model recheck or result validation. Capture exact returned
  fields (nonfinite floats encoded as explicit tags), language and
  immutable intent. This covers the observed post-return validation
  failure, not an interrupted generator before return.
- Keep historical strict v1 evidence reader. New v2 evidence derives
  admissible segments and rejected zero-based row indices/reason codes
  from raw capture, binds canonical capture SHA and includes exact raw
  values. Reject all participants in valid-time overlapping/reversed
  pairs. No timestamp repair, text normalization, sorting or expansion
  of existing audio bounds. Uncertain/cross-boundary rows still follow
  existing projection rules. Invalid global envelope fails closed after
  raw capture. Empty admitted list preserves MISSING.
- Product verifies sealed raw/intent before evidence and on cached
  reuse; new export includes v2 evidence and raw/rejected counts.
  Original visual artifacts and existing valid speech unchanged.
- Explicit existing manual_export keyword local_asr_recovery takes
  intent_sha256 and failure_sha256. Only legacy first attempt with
  exactly intent.json and failure.json, AV_LOCAL_ASR_SEGMENT and
  retry_authorized false is eligible. Compare original intent to
  current job/base/model/config/PCM; never alter original files.
  One exclusive local-asr-recovery-v1 directory, no retry on failure.
  Cache-only recovery requires same link and sealed evidence/raw.
  Existing ordinary CLI does not acquire recovery authority.
- Five new synthetic/mock tests cover per-row diagnoses, nonfinite
  raw tags, overlap/order rejection, empty projection, global failure
  preservation, input mismatch, prior immutability, successful cache
  reuse and failure/no replay. Full cross-platform CI pending.
- Separate local recovery launcher must verify exact candidate pin/tree
  and future independently accepted CI record on Main; no actual run
  before owner acceptance and explicit execution confirmation. For
  launcher consumption, append these four contiguous exact lines to
  DEVELOPMENT.md only after independent acceptance (replace placeholders):
  ASR_RECOVERY_ACCEPTED_PIN: [tested commit]
  ASR_RECOVERY_ACCEPTED_TREE: [tested tree]
  ASR_RECOVERY_ACCEPTED_RUN: [verified run ID]
  ASR_RECOVERY_OFFLINE_ACCEPTED: true
  The record commit must be reachable from origin/main, and the accepted
  executable pin must also be reachable from origin/main (separate
  merge approval). Retain existing prepared venv/model and old code
  worktree; use separate detached recovery worktree.

Decision: LOCAL_ASR_FAILURE_RECOVERY_V1_IMPLEMENTED_CANDIDATE;
RECOVERY_CI_PENDING; RECOVERY_EXECUTION_NOT_AUTHORIZED.

### 2026-12-22 — CI #441 independent recovery acceptance and execution baseline freeze

Owner approved PR37 Main merge and acceptance record. Exact CI441 run
50998682418, attempt 1, completed SUCCESS for all three jobs:
- Windows 157446385839: 978/978 passed in 1029.095s, zero errors,
  failures or skips. Ubuntu 157446385781: 968/978 passed, ten expected
  Windows-native skips, 142.954s, zero errors/failures. All eleven
  local ASR tests (five new recovery tests and six existing) passed
  individually on both platforms. Compilation, FFmpeg encoder checks,
  WP4/WP5 and Phase 5D/5E/5F preflights successful.
- Public source audit 157446254478: PUBLIC_SNAPSHOT_PASS files=202
  violations=0. Historical PR31-only scope step conditionally skipped,
  not a pass. Independent diff verifies approved recovery scope:
  eight files, +413/-10, no new modules/dependencies/CLI/workflow.
- Raw WP5_OFFLINE_ACCEPTANCE JSON SHA-256 independently recomputed
  from actual job logs, exact matches:
  Windows f042610bb1a1a23c4a03cc3e5a9e72548def07d4782929e1a61c31d931a54bad
  Ubuntu 928ceb2220798c9af71c996de5dc374d950b1a840d6b03e6047695dc047405d5.
  Run ID/attempt/head/checkout match; Windows nine true checks,
  eleven structural evidence groups; Ubuntu journal_process_kill true.
  Required platform evidence complete. Raw UNIT_SUITE_PASS_ONLY and
  PENDING_EXACT_FULL_CI externally resolved by actual workflow/audit
  and tree comparison, not actual transport or ASR quality proof.
  All nested model_requests zero; no live approval/reservation/replay.
- PR head 15760adebbf8eab9d65c89a7cf0d0437b102fd5e, CI synthetic merge checkout
  6100df2df5947673b38f71617623bbeb89010031, identical tree
  8873799b2818cb5edd94a7412f0d6d946d98660a; no file differences.
  Owner-approved PR37 actual merge 35072a0331061ca74dc83b02255338bc02fe471b,
  same tree and zero file differences from accepted pin.
  https://github.com/mozzibara/youtube-ai-research/actions/runs/50998682418
- Freeze this exact recovery execution pin/tree, not the administrative
  acceptance record commit. Prior CI438/CI431/CI429 baselines, original
  consumed intent/failure, prepared model/venv, existing source/response
  and visual export remain preserved. No additional defect indicated
  in CI441; no additional source/test change. Actual recovery inference,
  new integrated export, CER/WER and timestamp fidelity not yet verified.
  Only separately confirmed one additional local ASR attempt allowed
  under LOCAL_ASR_FAILURE_RECOVERY_V1. No automatic replay, AGY/OCR,
  model or video redownload, encoding, frame extraction. Release HOLD.

ASR_RECOVERY_ACCEPTED_PIN: 15760adebbf8eab9d65c89a7cf0d0437b102fd5e
ASR_RECOVERY_ACCEPTED_TREE: 8873799b2818cb5edd94a7412f0d6d946d98660a
ASR_RECOVERY_ACCEPTED_RUN: 50998682418
ASR_RECOVERY_OFFLINE_ACCEPTED: true

Decision: CI441_FINAL_OFFLINE_ACCEPTED; PR37_MAIN_MERGED;
LOCAL_ASR_RECOVERY_EXECUTION_BASELINE_FROZEN;
NO_ADDITIONAL_REGRESSION_FIX_REQUIRED;
RECOVERY_EXECUTION_REQUIRES_EXPLICIT_OPERATOR_CONFIRMATION;
ACTUAL_ASR_QUALITY_UNVERIFIED; RELEASE_HOLD.

### 2026-12-22 — actual CI441 recovery success and independent ZIP acceptance

Owner explicitly confirmed one additional local ASR recovery, RAM 6.89 GiB.
CI441 pin/tree and official acceptance verified, prepared environment,
source/base/PCM reverified. Actual local inference returned 50 rows,
48 admitted, indices 13/14 rejected OVERLAP; 183000 ms candidates,
17300 ms MISSING (91.363% time coverage, not accuracy).
Both authorized ASR slots now consumed (initial failed + recovery);
no further inference authorized. No AGY/OCR, model/video download,
encoding or frame extraction. Separate export created:
bfb67031594bad86686a35b7332e8b4b77dd6d65f59f7fca73b7a04e3a695240.
Recovery evidence SHA-256 af57291e71191a2e151ece97a7f5a495c129db0c1bc161b2cfae590dfebcfdd0;
raw capture f0eca85dae1733f29dbccb905a3a8cfb9d55b9784934a5bb817bb2c6a675051d;
export manifest dd413a2b5497b351b2849f84ac6e8ec5b453c7cb4070d38084cafa67069a89e5.
Independent actual ZIP inspection (normalize Windows archive separators
only for lookup): new ZIP 54193128 bytes SHA-256
231a2968950fef01bb517f9e6214fd1fb0ed8ff7fcc79b824cd4bca8a5302ca0;
original ZIP 54181077 bytes SHA-256
dc42074763357c900997afbd6694df3333a1b6508200338f6d6993e14c4315f7.
Both CRC PASS, canonical manifests and exact registered entry sets,
114/114 and 113/113 artifact size/digest checks PASS; 109 original
artifacts and 91 PNGs byte-identical; four projected artifacts changed,
new asr-evidence.json added. Embedded raw capture digest MATCH.
Recovery execution and export integrity accepted; actual fidelity
unverified. Existing visual errors and ASR text discrepancies against
unverified screen subtitles do not establish CER/WER.

Confirmed DEFECT-ASR-04: raw index 13 ends at 54.400000000000006 s,
index 14 starts at 54.4 s, one representable float step apart
(7.105427357601002e-15 s), both project to 54400 ms. Actual pair
is a numerical false overlap, not evidence of acoustic overlap.
Independent re-evaluation of all 50 raw rows: only this adjacent-float
pair conflicts; no true overlap; all pass existing projection bounds
and score criteria. Expected cache-only result 190800 ms candidates,
9500 ms MISSING (95.257% coverage), +7800 ms, no new inference.
First lost attempt's exact predicate remains UNKNOWN.
Owner approved minimal correction and immutable cache reprojection.
Keep old v1/v2 evidence, first/recovery ledgers and both existing
exports unchanged. New derived evidence and distinct export only.
No relaxation of actual overlap, order, duration, audio bounds,
confidence, provenance or review requirements; no other development.

Exit condition: independent new cross-platform CI, verified exact
cache-only reprojection of sealed V2 evidence with both existing
exports unchanged, new manifest and timeline integrity, 50 candidates
and 9500 ms MISSING for this job, no added model execution. Record
limited operational acceptance and stop development. CER/WER and
timestamp accuracy require independent audio reference; do not claim
verified verbatim accuracy or release readiness without it. Release HOLD.

### 2026-12-22 — cache-only adjacent-float correction candidate

LOCAL_ASR_CACHE_BOUNDARY_FIX_V1: preserve strict historical V1/V2
verification; V3 derived evidence binds exact V2 digest and unchanged
raw capture. Boundary exception only for one adjacent binary64 step,
same rounded ms, forward strictly increasing start/end. No broad ms
tolerance; genuine overlap (including sub-ms) remains rejected.
Existing manual_export keyword local_asr_reproject=True requires exact
sealed recovery V2 digest and first failure link; model option excluded.
Verify prior V2 export deterministically without writing it; derive
separate V3 export with cache-only provenance and prior evidence hash.
No new inference, decode, model load or external processes. Original
ledgers and exports unchanged. Two new offline regression cases cover
actual 54.400000000000006 / 54.4 boundary, strict old schema, true overlap,
tampering, missing prior export, zero-inference cache replay and retained
artifact bytes. Actual ZIP independent calculation predicts 50 rows,
190800 ms candidates, 9500 ms MISSING. New CI and actual cache-only
export acceptance pending; no further ASR approval.

### 2026-12-22 — CI #445 independent cache-only acceptance and execution freeze

Owner approved PR38 merge after independent CI445 acceptance. Exact
run 51007683839 attempt 1, completed SUCCESS on all three jobs.
- Windows 157475982457: 980/980 passed, 1042.882s, zero failures,
  errors or skips. Ubuntu 157475982546: 970/980 passed, 138.561s,
  ten expected Windows-native skips, zero failures/errors.
  All thirteen ASR tests per platform, including two new boundary/cache
  tests, individually passed. Compilation, FFmpeg, WP4/WP5 and 5D/5E/5F
  preflight steps passed.
- Public audit 157475851528: PUBLIC_SNAPSHOT_PASS files=202 violations=0.
  Historical PR31-only scope step skipped; independent scope comparison
  eight files +200/-12; no module/dependency/CLI/workflow additions.
- Actual job log acceptance JSON SHA-256 independently recomputed:
  Windows 4ce1a3c31600d87a9d46c9aee93380a7f8b6906222ddb733b6de02b4c72c6d7b
  Ubuntu 5d4b706d3812353a0546e9f9c7c7cdb8f2fa4ea61ba08c06be12a680be4c180f.
  Both exact matches. Head/checkout/run/attempt match; Windows nine
  required checks true, eleven evidence groups; Ubuntu journal process
  kill true. Required platform evidence complete. Raw UNIT_SUITE_PASS_ONLY
  and PENDING_EXACT_FULL_CI resolved externally by workflow, audit and
  exact tree comparison, not by changing evidence. Zero model requests,
  no live execution authorization or replay, release HOLD.
- Exact accepted pin a97cf96212dcb8e9f4a142a479193ee5ecdbe6e7, synthetic CI checkout
  2c08e6f1ace40de03eaa150176fce6652d6cc313 and actual Main merge
  609d1e54c0f3116834eb32fb412fc61e181bb3da have identical tree
  06e3ab50a65f81d2f1936777f03b4941584f7ed7, zero file differences.
  https://github.com/mozzibara/youtube-ai-research/actions/runs/51007683839
- No additional actual regression defect found; no further source
  or test change. Retain CI441 historical evidence and both consumed
  ASR slots, old exports, model and venv. Cache-only operation binds
  exact prior V2 and raw capture; no inference, model load, decode,
  frame extraction, AGY/OCR, download, encoding or automatic replay.
  Expected 50 candidates, 190800 ms covered, 9500 ms MISSING; actual
  owner PC cache reprojection and independent new ZIP review pending.
  No accuracy or release claim. Freeze execution pin, not this
  administrative documentation commit.

ASR_CACHE_ACCEPTED_PIN: a97cf96212dcb8e9f4a142a479193ee5ecdbe6e7
ASR_CACHE_ACCEPTED_TREE: 06e3ab50a65f81d2f1936777f03b4941584f7ed7
ASR_CACHE_ACCEPTED_RUN: 51007683839
ASR_CACHE_OFFLINE_ACCEPTED: true

Decision: CI445_FINAL_OFFLINE_ACCEPTED; PR38_MAIN_MERGED;
LOCAL_ASR_CACHE_EXECUTION_BASELINE_FROZEN;
NO_ADDITIONAL_REGRESSION_FIX_REQUIRED;
CACHE_ONLY_OPERATION_PENDING; ADDITIONAL_ASR_AUTHORIZED_ZERO;
ACTUAL_FIDELITY_UNVERIFIED; RELEASE_HOLD.

### 2026-12-22 — final actual cache-only export, independent ZIP acceptance and limited development closure

Operator returned CACHE_ONLY_ASR_EXPORT_COMPLETE using the frozen
CI445 executable pin a97cf96212dcb8e9f4a142a479193ee5ecdbe6e7,
tree 06e3ab50a65f81d2f1936777f03b4941584f7ed7, acceptance record
a964d11881e18cfa8ad1e0961573205c4e0a843c. Reported both old
exports and both attempt directories unchanged; zero new ASR
inference, model load, audio decode, AGY/OCR, download, encoding
or frame extraction, one new derived export. Both inference slots
remain consumed. No further inference or replay authorized.

Independent inspection of actual submitted ZIPs:
- AGY base 54181077 bytes, SHA-256
  dc42074763357c900997afbd6694df3333a1b6508200338f6d6993e14c4315f7,
  113 registered artifacts.
- Recovery V2 54193128 bytes, SHA-256
  231a2968950fef01bb517f9e6214fd1fb0ed8ff7fcc79b824cd4bca8a5302ca0,
  114 registered artifacts.
- Final V3 a182b91794d6dde6c7b8.zip, 54193474 bytes, SHA-256
  d8c85a9010054506e9f947755a963fb8c36e31eb819038effad48a215f06fb59,
  115 archive entries including manifest, 114/114 artifacts verified.
  Manifest SHA-256 600c94693df2c61a5b081e83b2c6a1842826729c9475ac27075dc1b83b3a42d1.
  All three CRC, canonical manifest, exact entry set, artifact size
  and digest checks pass. Windows separators normalized for lookup.
  Byte comparison across all three: 109 retained artifacts, including
  91 PNGs, unchanged; all non-speech timeline rows identical; no
  deletions. V2 to V3 changes only asr-evidence, manifest, quality,
  report, timeline and transcript. Old attempt directories unchanged
  per operator report; not independently accessed on operator PC.

Canonical V3 independently reconstructed from V2 and exact raw rows:
V2 af57291e71191a2e151ece97a7f5a495c129db0c1bc161b2cfae590dfebcfdd0;
raw f0eca85dae1733f29dbccb905a3a8cfb9d55b9784934a5bb817bb2c6a675051d;
V3 034fecdb84fa7637a3feabe557bd727ecb34a81c3adc2915543fe511790688a3.
All match actual embedded bytes. Raw capture, model and binding
unchanged; prior intent and failure canonical digests independently
reconstructed from embedded link. Export identity recomputed
a182b91794d6dde6c7b8bdec4ea60785c301abcd74ddf27ca3e2b53a167df210.
Exact original 50 raw rows; only historical false overlap 13/14,
one adjacent binary64 step at 54400 ms. All 50 admitted/projected
with original text and rounded millisecond boundaries; zero rejects,
zero unprojected. Speech timeline contiguous nonoverlapping partition
0..200300 ms. 50 candidates 190800 ms (95.257% candidate coverage),
22 MISSING windows 9500 ms, max gap 1180 ms. Prior V2 48 candidates
183000 ms, 23 gaps 17300 ms. +7800 ms, 45.09% reduction of missing time.
91 visual observations and one 300 ms visual gap unchanged.
DEFECT-ASR-04 resolved in actual cache output.

LOCAL_ASR_CACHE_BOUNDARY_FIX_V1 final limited operational exit criteria
satisfied for this captured job. Stop further feature development,
experiments and unnecessary regression cycles. Freeze existing CI445
execution pin/tree; document-only closure does not repin. Personal
partial extraction use accepted within approved scope; no claim of
verified verbatim fidelity or generalization to other media. ASR
CER/WER, acoustic boundary accuracy and silence classification remain
unverified (no independently annotated reference audio); existing
screen text, table and chart fidelity limitations remain. Output
MANUAL_EXPORT_PARTIAL_OR_REVIEW_REQUIRED, RELEASE_HOLD, v0.1.0
unchanged. Owner final subjective quality signoff not inferred.
No product code, dependency, model or launcher changes in this record.

Decision: CACHE_ONLY_V3_ACTUAL_EXPORT_ACCEPTED;
FINAL_ZIP_INDEPENDENT_INTEGRITY_PASS; DEFECT_ASR_04_RESOLVED;
LIMITED_PERSONAL_OPERATIONAL_EXIT_CRITERIA_MET;
DEVELOPMENT_BASELINE_FROZEN; FEATURE_DEVELOPMENT_COMPLETE;
ADDITIONAL_ASR_AUTHORIZED_ZERO; ACTUAL_FIDELITY_UNVERIFIED;
RELEASE_HOLD.

### 2026-12-23 — new-PC optional runtime audit and YTR-PERSONAL-WEB-SERVICE-V1 specification

Owner requested verification of optional OCR/ASR installation and formal
recording of the previously defined personal web service specification.
This is an administrative design record, NOT reopening frozen extraction
engine development or authorizing any real operation.

#### New-PC installation audit

At Main 6f99a5e58b028c4d4c2aabc5fe79ded19820cf50, requirements.txt
contains only youtube-transcript-api>=1.2,<2; requirements-multimodal.txt
includes it plus av>=14,<18, Pillow>=10,<13, yt-dlp[default]>=2025.1.
requirements-dev.txt includes multimodal requirements; optional Windows
legacy TUI requirements-agy-media.txt contains pyautogui, pyperclip and
pygetwindow, not the native ACP or OCR/ASR runtime.
The ordinary new-PC README install and CI429 launcher require no PaddleOCR,
PaddlePaddle, faster-whisper, CTranslate2 or corresponding model download.
OCR and ASR default OFF. Ordinary native ACP does not need legacy TUI setup.
This is a static dependency and source audit, not an actual clean-PC install.

ASR is a separate optional prepared environment documented in README:
ytr-ci438-asr-prepare-v3.ps1, SHA-256
3c1e4d471b94d2caed6e1a4ac847fd9649e348646106e9530f8aae730c3eae8b
(as recorded in README, not re-hashed from a local script in this audit).
Independent venv, pinned Systran/faster-whisper-large-v3 revision
edaa852ec7e145841d8ffdb056a99866b5f0a478, exact five-file model and manifest,
CPU INT8. The preparation script is separately distributed, not tracked
in Git or a Release asset. Reuse only a verified prepared installation.
OCR is separately optional via an exact prepared R01 environment and
explicit existing --paddle-root / gap OCR contracts. Historical R01
development pins: CPU PaddlePaddle 3.2.0, PaddleOCR[doc-parser] 3.3.2,
PaddleX 3.3.12; PP-StructureV3/Korean PP-OCRv5, pinned local model inventory.
This is not a generally accepted production OCR stack. Public tree has no
complete fresh-PC OCR installer or OCR requirements file. Installing the
three packages alone is insufficient to satisfy the local model and
manifest contracts. Both optional runtimes are excluded by default;
a self-contained Git-only installer for both is NOT implemented.
No new installer, dependencies, inference, download or code changes
authorized. Web V1 needs neither optional runtime.

#### YTR-PERSONAL-WEB-SERVICE-V1 — recorded development contract

Status SPECIFICATION_DEFINED / GATE_0_PENDING / LIVE_EXECUTION_NOT_AUTHORIZED.
Purpose: private owner-only always-on web service accepting one YouTube
video URL, preparing media, explicitly authorizing a bounded AGY job,
showing progress and usage, returning a verified complete Export ZIP
and persistent history. No Telegram, public hosting, multiuser or billing.
Separate prospective repository mozzibara/youtube-ai-research-web
(private recommended); repository name/layout are design decisions,
not an assertion that the repository exists or has been created.
Existing youtube-ai-research remains immutable as an engine dependency:
general CI429 pin aacff41b1383ab7e87249fefcc03006ac9e3d407,
tree d717de79df5bbc67c11fff640dbf3eb6c02f27d3;
ASR CI445 pin a97cf96212dcb8e9f4a142a479193ee5ecdbe6e7,
tree 06e3ab50a65f81d2f1936777f03b4941584f7ed7.
Preserve FINAL_SCOPE_V9, AGENTS.md, all historical ledgers, evidence,
prior exports, prompts, tests, README launcher archive and v0.1.0 HOLD.
No modifications to engine modules, CLI, dependencies, policies or pins.
Separate app uses exact verified CLI JSON contracts in subprocess
argument arrays, not shell interpolation or automated YES/RUN keystrokes.
Web approval is a proposed explicit per-operation owner interface,
not a new standing authorization or permission bypass.

P0 requirements (FR-01..18 in order): URL validation; authorized capped
download; bounded chunk preparation; duplicate reuse; explicit AGY
approval; durable single-worker queue; actual stage/chunk progress;
existing native ACP extraction; official usage query; before/after
usage reporting; existing Export; complete ZIP; manifest/CRC/digest
verification; direct download; persistent history; report/transcript
preview; restart reconciliation; private owner-only access.
P1 deferred: image gallery, tables/charts preview, search/filter,
notifications, ASR integration and fully automatic URL-only approval.
OUT: new extraction engine, auto OCR, provider fallback, paid credits,
public registration, additional AI summary/RAG, streaming, React SPA,
Redis/Celery/Kubernetes, enterprise-scale architecture.

Screens: / dashboard (URL and download consent, usage snapshot/time,
server health, active/queued jobs, prepared plan/approval button);
/jobs persistent history (status, date, duration, size, result link);
/jobs/{id} detail (quality, limitations, before/after quota, program
attempt count, report/transcript, validated ZIP). Responsive HTML/CSS,
Jinja2 and vanilla JS; active-state polling every 3 seconds.
No fabricated model progress or ETA; display PARTIAL as review-required,
not a crash, and distinguish candidate coverage from accuracy.

Stack: Python 3.12, FastAPI/Uvicorn, Jinja2, SQLite3, one independent
Worker, subprocess, zipfile, hashlib, systemd on Linux if accepted,
Tailscale Serve private HTTPS; no React, distributed queue or DB service.
Bind backend to loopback, require trusted owner identity for every
request, deny direct/untrusted proxy header access; CSRF protection
for mutations, same-origin UI, URL allowlist/redirect validation,
no arbitrary URL fetch/commands/filesystem paths; escape extracted
text, avoid active HTML rendering. No credentials or runtime artifacts
in Git/logs. No external/public exposure or Funnel.

Initial proposed deployment limits (subject to real Gate 0 validation,
not guaranteed hardware minima): existing HomeLab Linux VM, 4 vCPU,
4 GiB RAM, >=100 GiB persistent disk, free >=20 GiB plus measured
working space. Windows Worker only if explicitly selected after
Linux assessment, no automatic platform fallback. One active job,
ten pending jobs, <=1800 seconds, <=6 new chunk attempts per job,
download <=1080p, existing 14800000-byte clip and 20000000-byte
ACP request limits. Check duration/availability before media download,
block unknown/over-limit/live/playlist input; recheck actual duration
and chunk count after preparation. No truncation to hide excess.
No automatic retries, reset-window resumption, deletion, OCR, ASR,
Gold or extra paid credits. URL entry plus explicit download consent
authorizes preparation only; separate visible approval for exact
prepared chunks is required. Any additional actual test separately
authorized by owner. Gate 0 itself does not send an inference prompt.

Job states: QUEUED_PREPARE -> PREPARING -> WAITING_APPROVAL ->
QUEUED_RUN -> RUNNING_AGY -> EXPORTING -> PACKAGING -> RESULT_READY
or REVIEW_REQUIRED; BLOCKED and CANCELLED for other terminal conditions.
Existing validated result can be reused without any new dispatch.
Separate state and download_available: review-required can have an
intact ZIP; an uncertain attempt is not equivalent to an available
result. Store actual stage and chunk counters. Reconcile on restart
against existing acquisition/job/ACP ledgers, never clear attempts or
repeat an uncertain/consumed operation; only proven unstarted work may
return to queue. No forced in-flight cancellation/replay; cancel
unstarted jobs only. Preserve partial output and stop on uncertain
capture, INVALID, recovery or pause. Normal sealed PARTIAL permits
next separately covered unattempted chunk, matching existing launcher.
Use existing extract-video --agy-manual for preparation, extract-status,
extract-resume --agy-auto --chunk-index N --max-chunks 1 for each
approved unattempted chunk, and extract-export for existing results.
Verify selected media, source, pin/tree, chunk index, plan and quota
at point of use. Existing per-chunk attempt evidence authoritative.
Record worker claim/lease in transaction and hold single-worker lock;
duplicate requests/approval do not increase authority. Do not create
a new source/job identity to bypass prior attempt limits.

REST /api/v1:
GET /health (readiness, no credentials);
GET /usage (latest snapshot, freshness), POST /usage/refresh;
POST /jobs (url, confirm_download), GET /jobs (bounded pagination);
GET /jobs/{id} (state, progress, attempts, download_available);
POST /jobs/{id}/approve (plan_sha256, chunk_indices,
max_new_attempts, confirm_agy_execution);
POST /jobs/{id}/cancel (unstarted only);
GET /jobs/{id}/result (quality, usage, export metadata);
GET /jobs/{id}/report, /transcript (safe text), /download (validated ZIP).
JSON API with stable error code; 202 queued, 200 existing/idempotent
result, 400 unsupported URL/request, 401/403 access denied, 404 missing,
409 state/plan conflict, 422 schema invalid, 429 queue full, 503 blocked
dependency. Plan digest binds web/YTR job, source/chunk/prompt hashes,
exact selected indices, engine pin/tree, attempt limit, requested
Carbon/High, paid credits off. Recheck before dispatch. Repeated
approval never extends plan. Validate normalized video ID and actual
engine identity; duplicate active/existing jobs return prior reference,
not hidden retry; failed/uncertain prior jobs remain review-required.
Download no arbitrary filesystem names; manifest-registered path only.

Usage contract: candidate official agy usage --json to be verified
on actual authenticated target server in Gate 0. Do NOT invent provider
fields or claim successful query. Retain bounded sanitized raw response
privately, timestamp, account/model-group/window identifiers if actually
available, remaining amount/unit/reset time; record pre/post snapshots.
Refresh before dispatch, recheck at each chunk and after run; no AGY
dispatch on unavailable, stale, unknown-required or insufficient quota.
Use only verified comparable snapshots from same group/account/window
and units; delta in percentage points only for percentage values,
unknown/null on reset, mismatch, absent fields or invalid data.
Account-level observed change is not exact per-job consumption.
Other devices or delayed accounting may alter it. Report program
prompt attempts and frames written separately from provider internal
requests, token counts, charges and effective model, UNKNOWN unless
actually established. Post-query failure must not discard valid ZIP.
No polling loop that opens model sessions or consumes extra credit.

SQLite minimal tables jobs, approvals, usage_snapshots, job_events,
artifacts. Include immutable plan digest, bounded approved indices,
attempt counters, claim/state timestamps, raw/sanitized usage and
verified archive metadata; never duplicate or replace authoritative
engine raw response/attempt ledger. Persist outside Git. Original
media/source receipts, local job/evidence, exports and archives stay
separate. ZIP includes exact manifest plus all registered artifacts,
no unregistered or web-usage file inside original Export; verify names,
size/digests, CRC and archive SHA-256, then atomically publish separate
ZIP without replacing an existing valid archive. Allow download only
of verified results; preserve source/evidence and both historical
ASR slots. No automatic retention deletion.

#### Separate repository development layout (prospective)

README.md — user setup, scope, deployment and usage
AGENTS.md — web-only scope, frozen engine and no live calls in development
docs/SPECIFICATION.md — this recorded V1 contract
docs/DEVELOPMENT.md — append-only web implementation/acceptance log
requirements.txt — web-only FastAPI/Uvicorn/Jinja2 dependencies
requirements-dev.txt — minimal test dependencies, only if needed
config.example.toml — no secrets; engine pins, paths, limits, owner policy
ytr_web/__init__.py
ytr_web/config.py — settings/paths/limits
ytr_web/app.py — FastAPI routes, HTML views, auth and input validation
ytr_web/db.py — schema, transactions, claims and history
ytr_web/worker.py — queue, reconciliation, explicit approval execution
ytr_web/engine.py — pinned CLI adapter and exact job/plan validation
ytr_web/usage.py — actual verified usage schema, snapshots and comparison
ytr_web/archive.py — manifest validation, immutable ZIP and download metadata
ytr_web/templates/{base,dashboard,jobs,job}.html
ytr_web/static/{app.css,app.js}
tests/ — offline unit/integration fixtures (synthetic, no real research)
deploy/ — only accepted platform service configuration and setup guide
.gitignore — runtime roots, env/secrets, DB, model/media/output and logs
No nested engine copy/submodule required: use independently checked-out
read-only pinned engine path and separate venv. Runtime outside repo
(e.g. /srv/ytr/data/{source,local,archives,usage,logs}, web.sqlite3).
Do not scaffold unused features or create a new public repository
without owner visibility decision. No actual repository creation in
this documentation-only operation.

#### Delivery sequence and exit criteria

GATE 0: inspect actual server resources, OS/architecture, native AGY
installation/auth/ordinary permission and credit settings, actual
usage JSON, FFmpeg/yt-dlp and private Tailscale reachability;
metadata-only ACP capability check if authorized, no inference.
Linux native actual capture is NOT proven by Ubuntu offline CI;
record unresolved capability and separately select real platform.
WP01 exact CLI adapter; WP02 SQLite queue/approval/reconciliation;
WP03 usage/ZIP; WP04 three web screens; WP05 deployment; WP06 acceptance.
Offline work uses synthetic/mock fixtures, no new real model calls.
No repeated exhaustive unrelated engine audits.

AC-01 frozen engine pin/tree; AC-02 private PC/mobile access;
AC-03 actual authorized URL preparation; AC-04 no unapproved dispatch;
AC-05 single worker/duplicate rejection; AC-06 normal PARTIAL preservation;
AC-07 actual quota/time; AC-08 valid delta/UNKNOWN handling;
AC-09 complete verified ZIP; AC-10 >=100 MB download verified (may
reuse existing authorized fixture, no extra AGY call for size);
AC-11 browser close does not terminate job; AC-12 restart preserves
history/ledgers; AC-13 no replay of uncertain attempt; AC-14 separate
engine/web records; AC-15 one separately authorized bounded new video
end-to-end actual acceptance. All 15 required before limited web
operational acceptance, then stop feature development. Actual quality
not inferred; existing engine release HOLD unaffected.

Decision: WEB_V1_SPECIFICATION_RECORDED; SEPARATE_PRIVATE_REPO_LAYOUT_DEFINED;
GATE_0_PENDING; OPTIONAL_OCR_ASR_DEFAULT_OFF;
FRESH_PC_OPTIONAL_INSTALLER_NOT_SELF_CONTAINED;
EXISTING_ENGINE_BASELINE_FROZEN; NO_LIVE_EXECUTION_AUTHORIZED.

### 2026-12-23 — integrated Web V1 scope revision and full engine reuse inventory

Owner superseded the previous separate-private-repository proposal.
Use current mozzibara/youtube-ai-research only. No new repository, duplicate
engine or submodule. Historical separate-repo record above stays intact;
this later amendment governs prospective Web implementation. Keep FR01-18,
three screens, REST contract, queue states, five DB tables, P0/P1 separation,
initial deployment limits and AC01-15 from prior section; AC14 now separates
modules/runtime records rather than repositories. Web V1 does not reopen
accepted extraction engine development. Approval here is documentation/scope
and offline future implementation only, not actual install or deployment.

#### Static source inventory at b6df8682b3ecb0f742730cba89818051728a455a

Recursive tree: 202 tracked blobs, not truncated; 83 ytresearch Python
modules, 76 test modules, 8 tools, 3 scripts. Retrieved all 83 Python
module sources for static module/function classification, inspected
key public entrypoints and their contracts, reviewed CLI429 versions and
CI445 diff, build dependencies, historical scope/public audit and CI,
and relevant regression tests. This is not a new line-by-line behavioral
proof of all 83 modules or full test rerun. No PC/server access or inference.

Reuse directly / through exact existing CLI:
- wp6_workspace.video_id (also av_source.video_id alias): syntax validation
  only, accepts bare ID/shorts/live paths. Web adds exact YouTube single
  URL policy, playlist/live/metadata availability/duration limits and
  canonical video ID; no arbitrary external URLs or redirects.
- av_cli.start / dispatch: extract-video --agy-manual plans/reuses acquisition;
  only exact --acquisition-key plus --confirm-download authorizes download.
  No --run-local, --ocr or --paddle-root for AGY manual preparation.
- av_acquire.plan, load, acquire(confirmed=True), verify, resolve and
  existing_default_receipt_key: deterministic acquisition and receipt reuse;
  recover is an explicit special operation, not Web auto-retry.
- av_source.inspect, resolve, recheck; transcript_workflow.windows;
  av_product.manual_prepare, manual_load, manual_results, manual_status:
  source/media hashes, bounded clip preparation, read-only state and
  existing response/ACP-attempt evidence. manual_status reports duration,
  chunk state, response digest, acp_attempt_exists, format_recovery,
  media/prompt paths; its model_requests=0 is status invocation only,
  never historical provider usage. Keep private paths off public UI.
- av_product.manual_auto via extract-resume --agy-auto --chunk-index N
  --max-chunks 1, --root and --source-root. Existing acp_request_upper_bytes,
  acp_media_frame, acp_collect_turn, _acp_product_once and underlying
  wp5_acp_selection.select, wp5_acp_transport, wp5_structured_observer
  remain internal, not new Web transport. manual_auto stops after PARTIAL;
  wrapper may advance only after normally sealed CAPTURED PARTIAL and
  existing explicit authorization for another unattempted chunk.
  Preserve the CI429 launcher hold/historical-job policy, validate actual
  source/clip/prompt hashes and exact plan again before every dispatch;
  no parallel CLI/manual operations on same roots or same account.
- av_product.manual_export via extract-export --root, optional source-root;
  av_bundle.build_manual and existing timeline/structure/PNG generation
  are the sole output builders. No second extraction/analysis pipeline.
- research_batch.safe_root, safe_path, read_bytes, parse_json, json_bytes,
  digest, sha, write_once; immutable files and private-root containment.
  These are reusable primitives, not all-sufficient Web auth/ZIP checks.
- av_bundle.verify validates av_bundle_v1 (local visual bundle), NOT
  av_manual_bundle_v1. build_manual existing-manifest fast path only checks
  export identity, then returns existing metadata. Therefore archive.py
  must independently verify actual manual manifest, identity, exact
  registered entries, safe names, size/digest and ZIP CRC before download
  and reuse; cannot infer integrity merely from CLI output. Reuse hashing
  and path helpers, no core manifest schema changes.
- av_speech.local_asr_model, local_asr_validate, local_asr_project,
  av_product.manual_local_asr/manual_export and av_bundle.local_asr_base/
  build_local_asr: preserve exact local optional contracts. Historical V3
  recovery cache is job-specific, not general ASR API. No Web execution.
- av_specialist.check_prepared(full=True), runtime_paddle_identity,
  selected_worker, av_checkpoint.prepare/execute, manual_export OCR and
  gap cache options remain optional, not Web execution. OCR check requires
  .venv/Scripts/python.exe and exact four contract files and eleven models.
- av_quality/quality_gate, av_visual/av_extract/av_structure, av_fixture,
  manual_verbatim, timeline, collector, evidence_refs and claim modules:
  existing offline/local/quality/caption/research functionality retained,
  no new Web analysis or truth claims.
- batch_queue, batch_budget, batch_plan, batch_checkpoint, batch_stress,
  batch_worker_contract, phase5f_* and transcript_controller are historical
  synthetic/dry-run or older contracts. In particular batch_queue uses
  SQLite BEGIN IMMEDIATE but outputs SIMULATED, not live; reuse design
  patterns only, do not promote synthetic leases/cost counters or use
  old research-state DB as the new Web execution ledger.
- storage.atomic_write/read_json and progress.report are existing
  persistence/logging helpers; do not call storage.connect to mutate
  legacy research registry for Web jobs.
- agent.Agy, pipeline, batch, multimodal, research_runner/state/report,
  timed_pilot, production_controller, video_evidence and other WP5/WP6
  rehearsal/GUI/approval/release modules remain historical independent
  routes; no alternate provider dispatch. multimodal.parse_agy_stream_json_usage
  and batch_worker_contract.normalize_agy_usage_contract parse per-session
  usage or synthetic normalized tokens, NOT current account quota.
  av_product.acp_collect_turn ignores usage_update for text capture.
  No verified current account quota parser in these routes. Implement
  usage.py ONLY after actual server agy usage --json schema is observed;
  no invented fields or billing precision. Verify candidate command in
  Gate 0. Existing no-prompt metadata probe can inform compatibility,
  not actual Linux capture or service identity proof.

#### Minimum new implementation in same repository

Use ytresearch/web/ subpackage (avoids generic top-level web import name);
config.py, app.py, db.py, worker.py, engine.py, usage.py, archive.py plus
__init__.py, four templates and two static assets. Existing __main__.py
and base package import must not require optional Web dependencies.
Entry examples: python -m uvicorn ytresearch.web.app:app and
python -m ytresearch.web.worker (future, not existing commands).
No duplicate engine installation/repository: single Git clone, separate
base/Web venv, optional same-clone detached CI429 worktree for exact
execution pin; pure helpers from frozen engine when bytes match, process
boundary for long commands. Do not switch a running Web checkout.
Use trusted local absolute interpreter/worktree, subprocess argument
arrays, bounded structured stdout/stderr, no shell, no exposed commands.
Store runtime roots, SQLite, archive and usage outside every Git worktree.

New functionality only: (1) HTTP/UI/config/private access; (2) exact
CLI adapter and bounded metadata/prepared approval; (3) durable queue,
single-worker claim/restart/deduplication; (4) real quota snapshots and
comparison; (5) manual Export integrity + separate ZIP/download; (6)
optional install entrypoint and service setup. Existing UI results show
review-required vs ready, speech/visual coverage not actual accuracy.
Test existing response reuse before any new acquisition/dispatch; no
new identity to bypass consumption; interrupted attempt stays blocked.
CLI/Web must not run concurrently on same account/roots; no implicit
resume after quota reset. Use prior REST API and UI contract unchanged.

Actual repo blocker: tools/check_public_snapshot.py has exact file
allowlist and only .py under ytresearch/; HTML/CSS/JS, Web requirements,
config and installer/deployment files would fail NON_ALLOWLISTED_FILE.
During implementation add only exact new approved paths to allowlist
and regression tests retaining literal/secret/private corpus detection.
Do not change historical tools/check_final_scope.py, its 29 paths,
pin or PR31-only conditional. Reuse existing CI with separate optional
Web-dev dependency and focused tests; base test path remains functional
without optional dependencies. No OCR/ASR packages/models in CI.
No need to change base requirements, engine modules or old tests.
Exact allowed paths in integrated amendment of FINAL_SCOPE.md.

#### Unified optional installation structure (design, not implemented)

One Windows PowerShell entrypoint scripts/install-ytr.ps1:
default = base only; independent switches -Web, -ASR, -OCR, combinable.
Optional inputs -AsrPrepareScript and -OcrAssetsRoot for exact verified
preparation material; paths and names are proposed interface, not an
existing script. Inspect, resolve chosen profiles and show plan before
explicit install confirmation. Reuse verified existing env; never
overwrite, reset a checkout, automatically download missing models,
or start a service/inference. Separate installation success from
runtime compatibility and operation authority.

Base: requirements-multimodal.txt existing, CPython 3.12 x64, git,
FFmpeg/FFprobe, native agy (>=1.5.27), ordinary login done separately.
No Paddle, Whisper, TUI or Web deps. Web: optional requirements-web.txt
with compatible pinned FastAPI/Uvicorn/Jinja2, separate .venv or private
environment; use existing base interpreter for engine subprocess.
Optional requirements-web-dev.txt for HTTP test dependency only.
No Web install inside frozen base venv. Use explicit local config and
start/deploy only after separate authorization.

ASR: separately distributed ytr-ci438-asr-prepare-v3.ps1 recorded
digest in README, not currently tracked; first obtain actual verified
bytes, then reuse/adapt as approved setup helper. Exact revision
edaa852ec7e145841d8ffdb056a99866b5f0a478 and five model files,
canonical ytr-asr-model.json, runtime version manifest, isolated venv.
Verify metadata and upstream digests when available, pip check,
CPU INT8 and existing local_asr_model contract. Explicit selected
model download only during authorized preparation. Existing prepared
receipt and model reused, no reinstall on verified environment.
No automatic model load/inference during ordinary installation.

OCR: current selected_worker/check_prepared hard-code Python 3.12.10
x64 and Windows .venv/Scripts/python.exe. Verify existing exact
assets-manifest.json, effective-pipeline-v4.yaml, requirements.lock,
wheel-manifest.json against pinned SHA-256 in av_specialist.PADDLE_FILES
and exact 11 models in PADDLE_MODELS. Rebuild venv at target from
verified lock/wheels with hash checking, preserve immutable assets;
do not copy a venv assuming relocation, invent missing lock, download
arbitrary replacements, rewrite pinned manifests or relax checks.
Historical PaddlePaddle/PaddleOCR/PaddleX versions alone insufficient.
Need operator-supplied verified R01 bundle and license/redistribution
review before any public helper or assets; no model weights in Git.
Missing optional material -> BLOCKED/NOT_PREPARED for that profile,
not base/Web failure nor inference. Existing OCR quality unaccepted.
Linux base/Web only pending Gate 0; no unsupported OCR/ASR claim.
All four profiles install independently; Web V1 executes AGY only.
Fresh Git-only optional installer not yet complete; do not report
future script/optional packages as installed. No installer execution
or actual environment changes in this task.

#### Lean delivery order (supersedes separate-repository plan)

GATE 0: actual target OS/CPU/RAM/disk, AGY CLI/login/ordinary credit
settings, sanitized real quota schema, FFmpeg/yt-dlp and Tailscale.
No prompt, actual media acquisition, deployment or model install
unless separately authorized. Linux actual ACP still unverified.
WP01: one base/Web optional installer and exact CLI adapter with
synthetic/mock tests; optional ASR/OCR preparation helpers only after
exact inputs are available; otherwise document explicit blocked profile
without holding AGY-only Web V1 acceptance. No new OCR/ASR inference.
WP02: one SQLite queue/approval/reconciliation, quota/ZIP contract.
WP03: three simple web views, API, private access, minimal test matrix
using current CI; no additional engine regression cycles without defect.
WP04: one accepted platform deployment, existing large ZIP download,
restart/duplicate/no-replay tests, one separately approved new video
end-to-end, all AC01-15, then freeze and close. No further experiments.
Existing extracted videos and frozen pins unchanged.
No real server test, package installation, new dependency/engine code,
new repository or actual AGY/ASR/OCR execution in this documentation task.

Decision: WEB_V1_INTEGRATED_SCOPE_APPROVED; SAME_REPOSITORY;
ENGINE_STATIC_REUSE_INVENTORY_COMPLETE; OPTIONAL_INSTALL_DESIGN_DEFINED;
OPTIONAL_INSTALLER_IMPLEMENTATION_PENDING; GATE_0_PENDING;
FROZEN_ENGINE_PRESERVED; LIVE_EXECUTION_NOT_AUTHORIZED; RELEASE_HOLD.

### 2026-12-23 — Gate 0 Windows reference observation (partial)

Operator supplied ytr_web_gate0_readonly_v1, role reference, started
04:41:22 UTC, finished 04:41:35 UTC. Reported Windows AMD64, Python
3.12.10 x64 venv, i5-1335U, 10 physical/12 logical cores, 15.745 GiB
visible/2.98 GiB available, 243.826 GiB free on selected disk. Git,
FFmpeg/FFprobe 9.0.2, libx264/AAC and yt-dlp 2026.12.12 observed.
CI429 exact checkout/tree clean; both historical pins available and
trees match. Existing base interpreter contains faster-whisper and
CTranslate2 (not required by fresh base install), no Web/Paddle
packages. Tailscale running, Serve not configured, reachability untested.
AGY 1.6.0: official usage JSON query once, exit 0, 5.063 s, 1862 bytes.
Observed envelope status SUCCESS, num_turns=0, input/output/total
tokens=0, command.data.groups[].buckets[] with name, window,
remaining_fraction [0,1], optional reset_time. Two model groups,
weekly and 5h buckets; second group lacked reset_time. IDs and account
data redacted; do not infer Carbon group mapping, account identity,
credit setting, actual per-job consumption or reset semantics.
Do not store real account quota values/raw output in public Git;
use synthetic fixture with same shape. Actual quota JSON available
for parser development, not verified target-worker authorization.
Reference report states zero prompts/ACP/OCR/ASR/downloads/encodes/
frames/exports/installs/config changes. Original raw stdout not
available for independent hash verification; observed report only.
HomeLab host and target service-user Gate 0 remain pending. No
Linux native capture or private PC/mobile access proof. No server
deployment/installation or new actual model operations authorized.
Owner requested offline WP01-WP03 implementation in same repository.
Keep frozen extraction engine and optional runtime inputs unchanged.

### 2026-12-23 — integrated Web V1 offline implementation candidate

Gate 0 reference observation committed separately on Main. Implemented
optional ytresearch/web package with config, CLI adapter, SQLite five-table
queue and immutable approval, one independent worker, observed quota
parser, ordinary manual-export/ZIP validation and three HTML views,
twelve REST endpoints, same-origin/owner access and safe text previews.
Engine CI429 pin/tree verified at use; no extraction source modification.
Exact per-chunk media/prompt binding, separate download/AGY consent,
metadata duration checks, held/existing job detection, no replay,
quota refresh and guard before dispatch. No precise quota-cost forecast;
positive quota does not guarantee completion. Global hold after uncertain
interruption or dispatch; no web reset. Valid completed chunks may be
exported when quota blocks subsequent unattempted chunks. Existing
validated ordinary export reused without new engine execution; no ASR
projection or OCR in Web. Manifest/registered bytes/response binding/CRC
and separate ZIP no-clobber publication. Raw usage not stored in public
Git; runtime retains normalized fields, raw digest and size only.
Comparison requires same-account attestation, group/window/reset match;
missing reset, noncomparable or unavailable observations UNKNOWN.

Implemented Windows install-ytr.ps1 base default with independent Web,
ASR, OCR and PlanOnly; isolated Web dependencies, ASR exact previously
distributed script wrapper (actual local file SHA-256 independently
matched README, wrapper needs that file), OCR exact R01 assets/wheels
and locked no-index venv reconstruction wrapper. No model inference or
service start. Optional OCR assets not supplied/verified, actual clean
Windows installation and target Linux deployment untested. ASR explicit
preparation may load model for compatibility, not transcribe. Web
dependency top-level versions selected from locally available compatible
package versions; full resolver/CI validation pending. No optional OCR/ASR
dependencies in base or CI. Existing launcher archive retained byte for
byte. Narrow public source allowlist and existing CI optional Web tests;
historical PR31 checker unchanged. New unit tests for usage, queue,
engine gate, archive, worker, API and installer static/embedded syntax.
No new actual provider or media operation; CI results pending independent
verification. GATE_0_HOST_AND_WORKER_PENDING; LIVE_EXECUTION_DISABLED;
IMPLEMENTATION_CANDIDATE_PENDING_CI; RELEASE_HOLD.

CI453 run 51251991834: public-source-audit failed before unit tests;
one NON_EXAMPLE_EMAIL in the new negative test fixture itself.
Construct the synthetic forbidden email at test runtime (as existing
negative tests do). Do not weaken the public checker or change the
expected rejection. No engine/runtime code change for this correction.
Full replacement CI pending.

### 2026-12-23 — CI454 independent regression review and minimal Windows path correction

CI454 run 51252406196 attempt 1, PR39 head
b2730574e43f0973cf314ade86925f3af9a8420a; actual checkout
26b34cb8f0d59ddf62127ac4f3419168f9c46b77, identical tree
d5c8c2ea83b41248f8d28c2ff8f69d80ff6a74e5. Overall FAILURE.
Public audit job 158314698667 PASS, 229 files, 0 violations;
historical PR31 conditional skipped (not counted as pass).
Windows job 158314936043: 994 tests, 1 error, 0 failures/skips,
1029.044 s, all other tests successful; native structural checks 9/9,
11 evidence groups, raw unit_suite null, FAILED_OR_UNKNOWN.
Ubuntu job 158314936131: 984 passed, 10 expected skips of 994,
228.719 s, no errors/failures, all WP4/WP5/5E/5F/5D steps passed.
Raw Acceptance JSON SHA-256 independently recalculated, exact log matches:
Windows d4e97c28e0de3446a361e9f087ca457dbf87398a870ec3afdb4fdac65f0fa54b
Ubuntu 5ccf6b5d5162fc4cc0fa79cc1315ebb2e209c7e1f6ed29b18344fd0793828525.
Both run/attempt/head/checkout bindings match, platform evidence complete,
model_requests=0, live authorization false, provider UNKNOWN, release HOLD.
No full-CI acceptance on a failing workflow, no Main merge.

Single error: test_web_archive exact_manifest_and_no_clobber,
archive.verify relative_to(root) mixed Windows short TEMP ancestor and
canonical long root. Canonicalize both paths using existing safe_root
(which rejects traversal, links/reparse points and Git runtime paths
before resolution), then enforce containment with safe_path. Apply same
canonical paths throughout package including ZIP writes and timeline read.
Preserve manifest/CRC/digest and atomic no-clobber checks. Extend regression
for both mixed spellings, outside root, traversal and link rejection
(mock reparse predicate only when directory symlink creation unavailable).
No core engine, launcher, dependency, policy, API or unrelated changes.
Replacement CI pending; no actual server operation or model inference.

### 2026-12-23 — CI455 independent acceptance and final offline merge review

CI455 run 51257343114 attempt 1, PR39 head
6fc7ee0f64984dfa72c72d0add3742482348ac8c, checkout
45edd6c64571d8a6ddeb2b73c3be937ee2c87f18, identical tree
8d16f2e3699ce12d892def11d251631b94b493bd. Overall SUCCESS.
Public audit job 158330864360 PASS, 229 files, zero violations.
Windows job 158331000274: 995/995 PASS, 1039.738 s.
Ubuntu job 158331000192: 985/995 PASS, 10 expected Windows-only
skips, 142.858 s. Zero errors/failures on both; all 15 new Web and
installer/public allowlist tests passed including prior ZIP path
failure and link rejection. All WP4/WP5/5D/5E/5F steps PASS.
Historical PR31-specific scope step skipped, not counted as pass.
Acceptance raw JSON digest independently recomputed, exact log matches:
Windows 274cc4199fef88109f2f924feb03341ce1ff7a147f4f4c3a241f96ec5efa5d56
Ubuntu d79772abd486d3b293526fce432d3ffb23368eb204b0238f81bfa60d8d317120.
Both exact run/head/checkout/attempt bindings and required platform
evidence verified; Windows nine checks and eleven evidence groups,
Ubuntu journal_process_kill. Raw UNIT_SUITE_PASS_ONLY /
PENDING_EXACT_FULL_CI reconciled externally against successful workflow.
model_requests=0, provider UNKNOWN, actual transport BLOCKED, live false,
release HOLD. CI455 regression accepted for its exact tree.

Final merge review: 33 changed paths versus Main within integrated
scope, zero core engine changes, no prior baseline rebind. Found same
proven Windows alias mismatch at config.load: it called safe_root for
validation but discarded canonical data path. Existing-job lookup
and report/transcript preview subsequently compare safe_path outputs
against the original raw root. Minimal fix retains safe_root result
at config load; no relaxation of original path checks. One offline
synthetic end-to-end regression exercises real config, existing
Export lookup, worker reuse, ZIP publication, preview/download API,
and tamper refusal without subprocess/model/network calls. Do not
claim target-server acceptance from this test. Replacement exact
full CI required before merge; PR39 remains open. No other product
features or engine changes in this review.

Minimum remaining path: replacement CI and explicit owner merge
acceptance, then actual HomeLab host and target worker Gate 0,
choose supported platform, verify account/Carbon quota mapping,
credits OFF, native CLI, resources, private Tailscale, install only
base/Web, persist private roots and config, test service restart and
reuse existing large ZIP before any new model call. One separately
owner-authorized bounded new video for remaining operational ACs;
no retry, OCR or ASR. Optional R01 assets still not supplied; ASR
external verified script remains optional, neither blocks AGY Web V1.
No separate deployment framework, automatic recovery of consumed
attempts, or quality experiment. Service manager config on selected
platform is part of WP04, not a new extraction development package.
Live flags stay OFF until target prerequisites and separate bounded
authorization; release HOLD unchanged.

### 2026-12-23 — CI456 exact offline acceptance, PR39 Main merge and VPS deployment direction

CI456 run 51261339569 attempt 1, head
1dd592d3b271a67b0c9a7e84e1a5305a6f15105d, checkout
a488b8b2ced4482afbea5d30623816eecfc7091a, identical tree
829972cdd97e70dfa6dcf86fd8a272549401d8f7. Overall SUCCESS.
Public audit 158343961792: 229 files, zero violations. Historical PR31
conditional skipped, not counted as pass. Windows job 158344257166:
996/996 PASS, 873.995 s. Ubuntu job 158344257269: 986/996 PASS plus
10 expected skips, 142.492 s. Zero errors/failures. All 16 Web/install
related tests passed, including canonical config, existing Export
reuse, report/transcript preview, ZIP delivery and tamper refusal.
All WP4/WP5/5D/5E/5F standalone checks successful.
Raw Acceptance SHA-256 independently recalculated, exact matches:
Windows f6f15ba98b8ccbdee73ad98a14a692b054688430ab75ca5b458fa7e4939f1776
Ubuntu 96d1b42f82134b4d90424fc05c5f377ba9c5339962196f368d1c68ebdd5c4913.
Both run/head/checkout/attempt bindings verified; required platform
evidence complete, Windows 9 checks/11 groups, Ubuntu journal kill.
Raw UNIT_SUITE_PASS_ONLY / PENDING_EXACT_FULL_CI reconciled externally
against exact successful full workflow. No new regression defect.
Provider UNKNOWN, model_requests=0, actual transport BLOCKED, live
authorization false, release HOLD.

Owner explicitly authorized PR39 Main merge after CI456 acceptance.
Merge f9f60d9559f47c8627982c2c346d37c34ccd5747 verified Main and PR merged,
tree 829972cdd97e70dfa6dcf86fd8a272549401d8f7 exactly identical to
CI456 head/checkout. Zero file differences head to merge.
33 paths, +1984/-0 vs preceding Main, approved scope only, existing
core engine/requirements/launcher/policies unchanged. Freeze this exact
Web offline baseline; subsequent documentation commits do not rebind it.
Historical CI429 and CI445 pins remain immutable. No actual installs,
downloads, prompts, OCR/ASR or deployment performed. Main push CI
is follow-up evidence, not claimed completed by this record.

Owner revised intended deployment: public domain on Internet, no
Tailscale; external VPS preferred over local mini-PC. Interpret public
reachability as owner-only authenticated service, not anonymous use
or multiuser access to personal quota/data. HomeLab host report not
received; Windows reference report is the only actual Gate 0 evidence.
VPS Gate 0 supersedes HomeLab resource test if VPS selected. Initial
candidate Ubuntu 24.04 LTS amd64, 4 vCPU, 4 GiB floor target/8 GiB
preferred, 100+ GiB disk and 20+ GiB free plus measured workspace,
one worker, no GPU/OCR/ASR. Resource estimates not load-tested minima.
Verify host region/provider allows AGY account access, headless OAuth,
service-user credential persistence after restart, actual Carbon/High
selection, quota group, credits OFF, ordinary permissions and exclusive
account; YouTube metadata/download availability from VPS IP and
network/storage throughput remain unverified. No evasion or fallback.

Public deployment BLOCKED on frozen Web code: config.load requires
.ts.net origin; app middleware trusts Tailscale identity at loopback.
Do not fake Tailscale headers or remove authentication. Proposed narrow
public-domain deployment amendment (design only, not code approval):
one Caddy TLS reverse proxy with owner-only authentication (strong
unique hashed password or stronger approved identity gateway),
authenticated proxy header overwritten and backend private trust
binding, exact HTTPS origin/Host and existing CSRF, no anonymous routes,
no direct backend exposure, login abuse control, SSH key-only and
restricted management port. Secrets outside Git, no credential logs,
non-root services, persistent private data and backup. Preserve all
engine/approval/quota/no-replay/ZIP contracts. Only config/app,
deployment config, targeted auth tests and scope/README/allowlist as
necessary; no new extraction features. Scope Lock still prohibits
public access until explicit revised policy and implementation acceptance.
No server selected, purchased, configured or publicly exposed here.

Minimum deployment sequence: (1) choose VPS/domain and verify Gate 0
on actual non-root worker using existing diagnostic, replace Tailscale
criterion with public HTTPS/auth checks; (2) narrowly approve and
implement authenticated domain access with offline regression;
(3) install base/Web only in isolated environments, one clone and
detached CI429 worktree, verify exact pins, use official AGY login
and confirm noninteractive quota query under real service identity;
(4) configure DNS/TLS/firewall and two service processes, test blocked
anonymous/spoofed/direct access, restart and existing >=100 MB
verified ZIP delivery before prompt; (5) separately authorize one
new short single-chunk video, verify all existing ACs with AC02
replaced by authenticated public domain PC/mobile access, no retry,
then final operational freeze. No automatic enabling live flags.
Do not classify optional OCR/ASR install as required for VPS V1.

Decision: CI456_EXACT_OFFLINE_ACCEPTED; PR39_MAIN_MERGED;
WEB_V1_OFFLINE_BASELINE_FROZEN; VPS_PUBLIC_DOMAIN_DESIGN_PENDING;
PUBLIC_DEPLOYMENT_BLOCKED; TARGET_GATE0_PENDING;
LIVE_EXECUTION_NOT_AUTHORIZED; RELEASE_HOLD.

### 2026-12-23 — owner approval of public-domain VPS extension

Owner approved YTR-PUBLIC-DOMAIN-DEPLOYMENT-V1 and
YTR-VPS-INSTALL-LAUNCHER-V1. Exact scope amendment recorded.
CI456 baseline remains frozen. Implement only public-domain authentication
and minimal fresh Ubuntu VPS installation/acceptance tooling in a new branch.
No real server, packages, credentials, models or provider operations
authorized during development. Main merge requires new CI acceptance.

### 2026-12-23 — public-domain VPS implementation candidate

Public-domain Config and app middleware now require exact HTTPS host,
single owner header and independent 256-bit private proxy value on
Unix ASGI peer (no IP); reject legacy spoof, duplicates, wrong origin
and TCP peer. Legacy Tailscale remains intact for historic installations.
Caddy template uses hashed generated high-entropy password, restricted
systemd Unix socket, separate non-root Caddy and YTR users, no admin API,
no Authorization/legacy identity forwarding, access log field stripping
and Fail2ban for repeated 401. No external direct backend port.
Launcher is Bash + standard-library Python, with plan/install/login/
configure-domain/verify/activate/accept/status/resume/backup. Exact CI
tree and accepted checkout required, root-owned code/venvs, explicitly
reviewed installer SHA for official AGY/Deno, headless OAuth under
service user. Separate explicit phases. Fresh VPS only, no automatic
repair of a partial installation; preserve data. Existing >=100 MB ZIP
reuse, external HTTPS/auth/CSRF/direct socket and real filter match,
service restart and normalized usage query prior to activation. First
activation exact single new video, max one chunk, 300s, one prompt plan;
normal operation only after bounded result and manual AC attestation.
No model prompt by launcher, no new core engine, queue or archive code.
CI tests cover public auth, legacy compatibility, static units and Linux
read-only plan. Actual install, TLS, Fail2ban, systemd socket activation,
provider login/native ACP and VPS network remain target verification,
not certified by static tests. New CI and independent Main acceptance
pending. Existing CI456 frozen; actual live execution remains OFF.

Pre-CI review: require public GitHub successful workflow and actual Main
ancestry for supplied Web pin; exact deployed launcher bytes on later
phases. Keep proxy secret out of AGY child environment. Local independent
Uvicorn 0.48.0 synthetic inherited Unix fd probe confirmed ASGI client=None;
added actual Linux socket Web regression to verify owner/secret contract.
This local probe did not run YTR product code or actual Caddy/systemd.

### 2026-12-23 — CI459 exact offline acceptance and public-domain VPS launcher freeze

CI459 run 51271044920 attempt 1, PR40 head
12a92d480889e7c16dd01ca37c471b586c3a26b4, actual checkout
f2aee49aac82dd622540f35168fb0c6012686946, identical tree
1e82522d3cbe42dd98a05d353946a514bc1b5a84. Overall SUCCESS.
Public audit job 158375676004: 238 files, zero violations.
Historical PR31 conditional scope check skipped, not counted as pass.
Windows job 158375939264: 1000 passed of 1001, one expected
Linux-only Unix socket skip, 1070.556 s, no errors/failures.
Ubuntu job 158375939238: 991 passed of 1001, ten expected
Windows-only skips, 231.544 s, no errors/failures.
All applicable Web and installation tests passed: 20 Windows,
21 Ubuntu, including actual inherited Unix socket HTTP connection on
Linux, public-domain owner/secret/Host/CSRF checks, configuration
validation, installer plan and exact deployment allowlist.
All WP4/WP5/5D/5E/5F standalone steps successful.
Raw Acceptance JSON SHA-256 independently recomputed, exact matches:
Windows 571cee66bb1c51dff210446a3a18c6006c632b5f804562dcb008683837f86b5b
Ubuntu 9d1a02960a86b288a41f638911ff7016717dfd32a001404cb3d904f6e95944be.
Exact run/head/checkout/attempt bindings verified; required platform
evidence complete, Windows 9 checks/11 groups, Ubuntu journal kill.
Raw UNIT_SUITE_PASS_ONLY / PENDING_EXACT_FULL_CI reconciled externally
against exact successful full workflow. No actual regression defect
identified; no product-code change needed. Model requests 0,
provider UNKNOWN, actual transport BLOCKED, live false, release HOLD.

Owner explicitly authorized Main merge after CI acceptance. PR40 merged
at 89e833477af05e5edb54e43aab38f9965b7e2266, verified Main at merge,
tree 1e82522d3cbe42dd98a05d353946a514bc1b5a84 identical to tested
head and checkout, zero file differences from PR head. Scope checked:
20 approved paths, +1188/-10 against preceding Main; core engine,
CI429/CI445/CI456 historical baselines, old launcher bytes and base
requirements preserved; DEVELOPMENT.md history append-only.

Freeze public-domain VPS execution baseline at this merge commit/tree
and CI run, not a moving Main or this documentation commit.
Exact merged ASCII/LF launcher content independently SHA-256 checked:
scripts/install-ytr-vps.sh (153 bytes)
f4bb0520be1660852b31b26db562ba0e6202b1a72bab5a868b66daf70870a4df
scripts/ytr-vps-admin.py (31034 bytes)
36f048968d7b2029403893b82679b623ed4e59eb8fc50db63ddfbabbbdcae50f.
Use the two files from the same accepted repository checkout; the Bash
entrypoint alone is not a standalone installer. Official install
arguments: --web-pin 89e833477af05e5edb54e43aab38f9965b7e2266
--web-tree 1e82522d3cbe42dd98a05d353946a514bc1b5a84
--ci-run 51271044920. Default --plan is read-only. Owner must supply
actual domain and approve installation separately on a fresh Ubuntu
24.04 amd64 VPS. Main push CI is follow-up evidence; not claimed passed
by this record. No installation or public exposure performed.

Scope of acceptance: offline only, not full VPS installation or
Internet operation. Actual package resolution on Ubuntu 24.04,
Caddy/TLS, Fail2ban, systemd activation and restart, server-side Google
login, quota group and credits-off attestations, data-center IP YouTube
availability, actual native Linux ACP, external PC/mobile access and
existing large ZIP reuse still require target Gate 0 and operator
acceptance. CI verifies the static installer and Linux read-only plan,
not execution of privileged installation stages. No automatic retries,
new inference, video downloads or server configuration changes here.
Separate bounded one-video/one-chunk approval before first live run.
No new release; v0.1.0 and historical execution pins unchanged.

Decision: CI459_EXACT_OFFLINE_ACCEPTED; PR40_MAIN_MERGED;
VPS_INSTALL_LAUNCHER_OFFLINE_BASELINE_FROZEN;
TARGET_VPS_GATE0_PENDING; ACTUAL_PUBLIC_DEPLOYMENT_UNVERIFIED;
LIVE_EXECUTION_NOT_AUTHORIZED; RELEASE_HOLD.

### 2026-12-23 — owner approval of low-memory VPS and export-only retention

Owner approved both policies. Implement on separate branch from frozen CI459 Main. No live operations authorized. See scope amendment for quality and retention gates.

### 2026-12-23 — low-memory VPS implementation candidate

Added opt-in low-memory job marker and fixed 1/2/1 preparation decoder,
encoder and filter threads; ordinary artifact sink writes immutable
bytes immediately and holds only registry metadata (JSON/timeline still
materialized, no claim of constant total memory). Existing frame command
unchanged; manifest sealed last, unsealed destination refuses replay.
No supplement on low-memory job. General engine default unchanged.
Web adapter pins exact new accepted Web tree in separate low-memory
engine worktree; standard CI429 fixed. New direct acquisition only,
1080p, 512 MiB source budget, 300 s/one chunk/queue one. Headroom guards
256 MiB MemAvailable, 1 GiB free swap, 4 GiB nominal total (1 MiB header
tolerance). Preserve 20 GiB disk floor. All are provisional admission
limits, not performance certificates. No automatic promotion of duration.
New retention module binds fresh acquisition and job, exact plan,
source/chunk sizes/hashes, direct receipt, capture and committed DB result,
full verified ordinary export and ZIP. Only those two MP4 files removed
after checks; no hardlinks, shared references, historical or uncertain
work. Immutable intent/outcome and no automatic replay. Failed retirement
leaves verified output downloadable and records review event.
VPS installer records profile, separate engine pin, cgroup memory stats,
owner offline quality/resource attestation and same invocation/OOM/retirement
checks for bounded first operation. Actual target no-inference benchmark
not yet performed; operator must execute and retain evidence before
activation. No low fixed MemoryMax; systemd MemoryAccounting enabled.
Added real generated-frame byte parity and partial write tests,
synthetic FFmpeg flag checks, actual DB/archive retirement and refusal
tests, and installer plan check. No actual server, source deletion,
network acquisition or model request performed during development.
CI and independent merge acceptance pending; CI459 frozen, release HOLD.

Pre-CI review: retirement additionally checks durable exact one-chunk
approval at removal time; regression covers package failure and an
interrupted second unlink (first deletion intent preserved; no replay),
low-memory config limits and headroom rejection. No actual media removed.

### 2026-12-23 — CI462 exact offline acceptance and low-memory VPS baseline freeze

CI462 run 51284806694 attempt 1, PR41 head
cfc117a14c09720821f2b80af354bc62ed80e0e3, actual checkout
f0e4014a3c73f61a5b2259ae1f99b34d81e0fa7c, identical tree
0c1cc855c5ec8df6c72851b636748faf5bb74e69. Overall SUCCESS,
completed 2026-12-23T08:31:49Z. Public audit job 158421006154:
240 files, zero violations; historical PR31 conditional skipped.
Windows job 158421146278: 1003/1013 PASS, 10 expected Linux-only
skips (9 retention tests and 1 Unix socket), 739.517 s.
Ubuntu job 158421146290: 1003/1013 PASS, 10 expected Windows-only
skips, 153.583 s. No failures/errors. New tests: Windows 3 passed,
9 skipped; Ubuntu all 12 passed. Generated-frame ordinary/streamed
artifact byte parity, unsealed write failure, preparation thread
flags, low-memory configuration and headroom, installer plan,
committed DB/ZIP retirement, reuse without MP4, hardlink/shared/
historical/uncertain-capture refusal, package failure and interrupted
unlink/no replay covered. All WP4/WP5/5D/5E/5F steps successful.

Raw Acceptance JSON SHA-256 independently recomputed, exact matches:
Windows a03e1de3bc6fd035969680c7c3cc9149385f2dc281cf7618e38252efeacd7207
Ubuntu 0a08cbfa20b431e45009fa2cd9664bd9c4fbf3fbb0bb7ee6b44e55cb5d439806.
Run/head/checkout/attempt bindings verified; required platform evidence
complete, Windows 9 checks/11 groups, Ubuntu journal process kill.
Raw UNIT_SUITE_PASS_ONLY / PENDING_EXACT_FULL_CI reconciled externally
against exact successful full workflow. Model requests 0, provider
UNKNOWN, actual transport BLOCKED, live false, release HOLD.
No actual regression defect identified; no additional product-code fix.

Owner explicitly authorized PR41 Main merge after CI462 acceptance.
Merge 07f849a22a0f657b5fb56cff38bc60c115220e1d verified on Main,
tree 0c1cc855c5ec8df6c72851b636748faf5bb74e69 identical to tested
head and checkout, zero file differences from PR head. Approved 16
paths, +927/-18 versus preceding Main. Existing CI429/445/456/459
historical pins and Windows launcher bytes preserved; DEVELOPMENT.md
history append-only. No release change.

Freeze low-memory Web and separate low-memory engine worktree at
this exact merge commit/tree, not moving Main or documentation commit.
Standard engine still CI429. Independently recomputed ASCII/LF SHA-256:
scripts/install-ytr-vps.sh (153 bytes)
f4bb0520be1660852b31b26db562ba0e6202b1a72bab5a868b66daf70870a4df
scripts/ytr-vps-admin.py (36119 bytes)
611b29787088022e045c2ab4fbc1a27c1bb60116f9443ed7b187517283b90054.
Use complete accepted repository checkout. Explicit --low-memory
--install with --web-pin 07f849a22a0f657b5fb56cff38bc60c115220e1d
--web-tree 0c1cc855c5ec8df6c72851b636748faf5bb74e69
--ci-run 51284806694; --plan --low-memory is read-only.
Main push CI is follow-up evidence, not claimed completed here.

Acceptance is offline only. Fresh Ubuntu 24.04 amd64, >=2 vCPU,
>=1.5 GiB visible RAM, nominal 4 GiB swap, cgroup v2, >=20 GiB free
disk remain provisional admission limits; 256 MiB MemAvailable and
1 GiB free swap guards are not measured sufficient runtime minima.
Single job/300 s/one chunk, 1080p cap, 512 MiB source budget, OCR/ASR
off even in production profile. Retire only newly owned source and
chunk MP4 after exact capture, committed result and verified ZIP;
retain evidence, PNG, Export, ZIP, metadata and historical media.
No automatic retry or deletion on uncertain work. Existing VPS
services and free space require target Gate 0; no forced reinstall.
Actual no-inference FFmpeg/Export quality and peak memory/swap/OOM
measurement, Caddy/systemd, AGY login/usage and Linux native ACP,
external access and separately authorized single live acceptance
remain pending. No target installation, video acquisition, inference,
actual user media deletion or server configuration performed here.

Decision: CI462_EXACT_OFFLINE_ACCEPTED; PR41_MAIN_MERGED;
LOW_MEMORY_VPS_OFFLINE_BASELINE_FROZEN;
MEDIA_RETENTION_EXPORT_ONLY_OFFLINE_ACCEPTED;
TARGET_VPS_GATE0_PENDING; ACTUAL_LOW_MEMORY_OPERATION_UNVERIFIED;
LIVE_EXECUTION_NOT_AUTHORIZED; RELEASE_HOLD.

### 2026-12-28 — CI462 target VPS measured no-inference acceptance

Owner supplied actual target bootstrap, installation, transfer, failed
attempt diagnostics and successful acceptance.json. Fresh Alibaba VPS
Ubuntu 24.04.5 amd64, Python 3.12.3, FFmpeg 6.1.1-3ubuntu5,
2 vCPU, 1691455488 bytes visible RAM, 4294963200 bytes usable swap,
40 GB system disk, cgroup v2. Post-reboot sudo and persistent swap
verified; swappiness changed from 0 to 20 with backup, cloud-init hold
preserved. ModemManager disabled only after no modem check. Base
installation completed; Web proxy and worker not started. No AGY
login or live submission. Source for host observations: owner terminal
logs, not direct remote inspection.

First benchmark stopped at input, Git exit 128, before encoding or
export. Owner read-only root/nonroot/sandbox diagnostics isolated
.git/index mode 0600 root:root; status and ls-files returned Permission
denied for the unprivileged user, while HEAD/tree/ls-tree succeeded.
No product defect identified. Recovery used an independent local
no-hardlink benchmark checkout at the same commit/tree with readable
index, preserving the original installer and failed workspace.
Successful report paths identify second workspace ci462-acceptance-02.
No global safe.directory relaxation, product patch or automatic replay.

Official evidence identifier: CI462-TARGET-VPS-NO-INFERENCE-20261228.
Owner-provided acceptance.json, 68033 bytes, independently parsed and
SHA-256 recomputed over the exact uploaded bytes:
f0d75068c10e360836c6cf8ed85bb5c498aeb7b0616a283f53b33e06868ee820.
Schema ytr_ci462_no_inference_acceptance_v1; status
OFFLINE_TARGET_MEASURED_REVIEW_REQUIRED. Report pin
07f849a22a0f657b5fb56cff38bc60c115220e1d, tree
0c1cc855c5ec8df6c72851b636748faf5bb74e69 match the frozen CI462
execution baseline. Benchmark launcher (36294 bytes) verified on
target from owner log, SHA-256
c083660717fdbfc8b4339c1013d0502de0fa3c8f4566737839f073cf915a9661.
Raw private report, videos, response content, images, credentials
and host addressing are not uploaded to this public repository.
This document records the evidence digest and bounded findings.

All seven reported phases PASS, no phase errors; final input unchanged.
Input 177 files, original 156 registered artifacts, 126 PNGs,
289722 ms video, 127968715-byte source. Historical manifest digest
33125b675485ef9d989cdf16d0ff826c0384b2b40c10eeeb0de5c3644e5821ce.
Source SHA-256 ff6c008b562bee6ea0b191d17fb1ca44d2b98cc355c64a84e2c350971db34bfd;
historical chunk f1c54d91782ecb91a8333b775509bf16bff0c0b01f977682cf0b9f1a2c6257e7;
captured response e7cbdc6c0ac812f87861f07cb33efc0414d90162133b89ab408992b585babb0c.
New ordinary/low-memory encodes are separate test outputs, neither
has a historical response attached. Export comparison uses the
original submitted chunk and sealed response only.

Measured cgroup memory.peak (bytes) and elapsed seconds:
input 493793280 / 4.753; standard encode 607862784 / 250.801;
low encode 508071936 / 250.306; quality 119140352 / 469.749;
standard export 368480256 / 64.827; low export 306769920 / 66.177;
retention 508268544 / 29.006; final 282521600 / 4.065.
Independent arithmetic: encode reduction 99790848 bytes (16.417%);
export reduction 61710336 bytes (16.747%); sampled anonymous export
peak 257224704 -> 123543552 bytes (51.970573% reduction).
Encode decoder/encoder/filter thread limits 1/2/1 confirmed.
Encode plus export 315.628 -> 316.483 seconds (+0.271%); sum of
all measured phases 1139.684 seconds, not a production E2E latency.
Memory includes charged file cache; anonymous peak is sampled,
not an RSS or exact instantaneous maximum. Minimum system
MemAvailable 773132288 bytes, min SwapFree 4294426624 bytes,
all phase cgroup swap peaks zero, system swapout 4 pages, swapin
zero, OOM/kill/system OOM-kill deltas all zero. Final disk free
30882025472 bytes. Headroom review flag false in the report.
Single sequential workload on this target only, not a universal
memory bound or proof of actual AGY memory.

Both encodes 1920x1080, 8683 frames, 30000/1001 fps, H.264/AAC,
44100 Hz stereo, video duration 289.722767 s, audio 289.721995 s.
Output bytes standard 14029588, low 14094911. Source-to-standard
SSIM 0.873384, PSNR 26.851142 dB; source-to-low SSIM 0.873873,
PSNR 26.996388 dB. Deltas +0.000489 and +0.145246 dB satisfy
provisional -0.005/-0.5 guards. Both decoded PCM 51109888 bytes,
same SHA-256 f0ef9a199944c8369185aa99844339241d39c026e5a34135582940f526ca9d9b.
Not lossless relative to source; human visual/audio review still
required, no new AI content accuracy measurement.

Independent comparison of both reported file dictionaries: all
157 path/size/digest entries identical (156 artifacts plus manifest),
126 PNGs totaling 158120320 bytes. Common regenerated manifest
c26e434af8ba080d0691e0c46230697833e41f34b467466aece0800e64e88ef3.
Historical Windows manifest differs and remains unchanged; parity
is same-target Ubuntu ordinary vs streamed output, not cross-OS
byte parity. Actual remote binaries were not independently retrieved.

Retention: 9 regression tests passed; actual copied input bytes,
synthetic acquisition/approval, committed sandbox DB/verified ZIP,
two sandbox MP4s removed (141215981 bytes), exact export parity
and reuse without MP4 true. Original inputs deleted zero; production
media deletions zero. Receipt SHA-256
ed437b50d3cd67ad55dec3839205539b0429d603c04cb1d2f1fb739933960d89;
test ZIP SHA-256
6e781c27d7a983f8711ff471143a5704bd1a341604735ec3ceda369a634b80db.
All phases and top-level report record zero new AGY prompts/sessions,
OCR/ASR inference and video downloads. This is cached AGY response
projection, not a Gemini run or server-side model installation.

Decision: CI462_TARGET_VPS_OFFLINE_MEASUREMENT_ACCEPTED_BOUNDED;
LOW_MEMORY_ENCODING_AND_EXPORT_MEASURED_PASS;
SAME_TARGET_EXPORT_BYTE_PARITY_PASS;
MEDIA_RETENTION_SANDBOX_PASS; ORIGINAL_INPUTS_PRESERVED.
Retain 2 vCPU/2GB-class RAM/4GiB swap, swappiness 20 trial setting,
20GiB free disk floor, 1080p/512MiB/300s/one chunk/one job limits,
OCR/ASR off and no automatic retry. No evidence-based need for
additional product changes or immediate VPS upgrade at this stage.
Raw report independently checked internally, not a signature or
independent remote cgroup/binary attestation.

Human sample review, actual AGY/Deno install/login/quota and Linux
native ACP, HTTPS and existing large ZIP Web reuse, real AGY peak
memory and live one-video acceptance remain open. Installer
--verify creates preflight.json only after external access/reuse
and explicit owner LOW-MEMORY-OFFLINE-QUALITY-AND-RESOURCES-VERIFIED
confirmation; do not synthesize it or bypass it here. Report
installer_attestation_automatically_written=false and
actual_agy_memory_verified=false. This documentation acceptance
does not authorize --activate, production deletion or live execution.
CI462 product pin/tree and historical releases unchanged; no new
product code, model calls, server changes or private asset upload.
LIVE_EXECUTION_NOT_AUTHORIZED; RELEASE_HOLD.

### 2026-12-28 — CI462 target VPS authenticated Web no-inference preflight freeze

Evidence identifier: CI462-TARGET-VPS-WEB-PREFLIGHT-20261228.
Continuation of CI462-TARGET-VPS-NO-INFERENCE-20261228 above.
Source: owner-supplied terminal logs, cached quota observation, job
database read-only output and printed official preflight/status JSON.
Prior measured acceptance digest and all earlier records preserved.
The owner reported PC/mobile/firewall and low-memory quality review
via the installer confirmation contracts. No independent remote
inspection or independent human audio/visual accuracy certification.
Public repository records bounded findings and digests only; no
account address, domain/IP, credentials, raw provider response,
private video content or authentication configuration uploaded.

Frozen execution commit 07f849a22a0f657b5fb56cff38bc60c115220e1d,
tree 0c1cc855c5ec8df6c72851b636748faf5bb74e69 remain unchanged.
The preceding document-only CI465 (run 52239058307) completed
successfully as observed through GitHub workflow metadata; no
replacement execution pin or fresh product regression claim.

**Installation and provider authentication.** Existing low_memory_v1
base installation and --resume integrity checks passed. Dedicated
nologin service account ytr, home /var/lib/ytr mode 0700.
Official AGY installer HTTPS 200/TLS verification result 0, 7866
bytes, 244 lines, syntax passed, observed SHA-256
588bcc376fb7c3ba60f3720bccb3c431644e1e19aebffb32db2be857dcbd15d5.
Reviewed source uses platform-specific release manifest, SHA-512
payload check, stages and installs native binary and invokes native
install setup. This trusts provider distribution, not independently
signed binary attestation; script hash does not pin mutable release
manifest. Deno official script redirected to install@v0.3.3, 3002
bytes/116 lines, observed SHA-256
83f19ea13f6d7884f4dc0e2f92e7e08e7589204138d9b6edfcd53c3f07b3273b.
It does not verify binary checksum and can invoke JSR shell setup
with all permissions. Owner executed reviewed alternative direct
official release installation, no shell setup; ZIP and checksum
verification and unzip test passed. Deno 2.9.10, Linux x86_64 GNU,
installed binary SHA-256
33a65bff89cc744cdd766078f37b5076e0b1f3b1b3b0c18d1ef1c0025c0638c2.
AGY installed via frozen --login, version 1.6.4 (minimum 1.5.27),
observed binary SHA-256
043f28fec0cb2dcf11e48e3789bef1c3588ed820a852bb0f02ddcd666132c9b9.
Google AI Pro sign-in as service user and login status succeeded.
AGY_CLI_DISABLE_AUTO_UPDATE=true observed; this is the environment
setting, not proof of long-term update suppression. Account identity
and subscription observed; Carbon/High availability in actual Linux
ACP, overage/extra paid credits OFF and exclusive use still require
owner confirmation. No new model prompts during login/quota checks.

Cached provider quota snapshot captured 2026-12-28T07:09:38.788120Z,
status OBSERVED, raw SHA-256
6b303f1f9cdadfde0be93cb598a98c3b6d27f34a3d159e4ac842ba9270c2c71b.
Gemini weekly and 5h remaining fractions both 1.0 at that time;
reset 2026-12-29T08:26:50Z and 2026-12-28T12:09:38Z.
Claude/GPT group fractions 1.0 with no reset timestamps; no claim
of entitlement. Cached read generated zero new requests. Subsequent
official verify quota requests succeeded; historical 100% is not a
current quota reading nor evidence of provider internal billing.

**Authenticated public HTTPS and partial deployment recovery.**
Owner DNS A matched intended public IPv4, AAAA absent, TCP 80/443
free, cloud security group permits 80/443, SSH 22 and ICMP.
SSH password and keyboard-interactive authentication off, public
key on; root SSH permitted in observed config; no SSH policy changes.
Restrict SSH ingress and review root login separately, without
risking administrative access. Caddy 2.6.2 and Fail2ban 1.0.2.
Initial --configure-domain stopped with ValueError after Fail2ban
enable --now; original precise failed command/stderr not recorded.
Subsequent read-only diagnostics found healthy service, ping pong,
config test exit 0, ytr-http-auth jail, access-log polling and
iptables nf_tables backend. Startup service at 15:25:45 CST, jail
ready 15:25:46.159 CST. Missing bounded readiness wait before reload
is a plausible startup race, not a proven exact root cause.
No persistent Fail2ban failure. Existing Caddyfile/proxy.env/web.toml
and filter/jail preserved. Original generated Web password not
displayed before stop. First separate recovery helper stopped at
open('/dev/tty','r+') with io.UnsupportedOperation (non-seekable
terminal), before config replacement; root-only original backup
retained. V2 separate read/write streams succeeded, owner saved
new password, validated Caddy config, replaced only bcrypt owner
hash, verified protected files unchanged, enabled Web socket and
custom Caddy only. No CI462 product patch, no provider re-login.
External Windows HTTPS returned HTTP 401 without authentication;
owner confirmed authenticated Web UI access. Worker stayed inactive.
Do not replay --configure-domain or discard existing configuration.

**Historical Export canonical ZIP import and recovery.** Original
Windows ZIP 103900875 bytes, observed SHA-256
c36980f6f0a26c5c5899d29ed9132cfa2296ab3874ff04ab1cfadadfc67d34dc.
Initial import verified job and export directory but verify_zip
rejected ZIP_ENTRY_MISMATCH. Actual ZIP 161 entries (4 directory
entries), all under export-ID prefix, no duplicates; expected flat
relative paths 157 (156 artifacts plus manifest), all 157 absent
under exact expected names. Packaging format difference, not a
reason to weaken validation. Original ZIP retained. Product
archive.package in new stage produced verified standard ZIP,
103890957 bytes, SHA-256
a0e776f7dce02cf63c725469a9397c8a3e26ffb8814ae95a02856ff6dea4fdba,
manifest SHA-256
33125b675485ef9d989cdf16d0ff826c0384b2b40c10eeeb0de5c3644e5821ce.
First publish stopped at mv because destination av-manual parent
missing (separate import helper omission, not product archive defect).
Preserved staged data and earlier failed staging; recovery verified
job/manifest/ZIP again, created only missing parent with ytr ownership,
moved existing artifacts without overwrite or repack, reverified
final export and ZIP. No source MP4 or chunk imported into Web
operating job. Original benchmark inputs remain protected.
Historical export 156 artifacts, 126 PNGs, 289722 ms duration,
speech_missing_ms=0, visual_unobserved_ms=18900; coverage not accuracy.
Final job DB read-only report: REVIEW_REQUIRED, error null, attempts
0, frames 0, result integrity_verified=true, manifest and ZIP digest
and size above; product status MANUAL_EXPORT_PARTIAL_OR_REVIEW_REQUIRED.
No new download, encode, frame extraction, AGY/OCR/ASR inference.

**Official --verify.** Early invocation before successful import
stopped with ValueError; exact failing check unknown (no stderr).
After publishing, --verify reached PC/mobile/firewall confirmation
then OWNER_CANCELLED, not a technical failure. Source order verified:
TLS, unauthenticated and spoofed headers 401, authenticated health
200/live off, wrong-origin POST 403, direct socket without secret
403, no backend TCP 8000 listener, Fail2ban real log regex match,
quota, exact existing result reuse, result API, HTTPS streaming
download matching expected size/digest, Web service restart and
result persistence, quota again, then owner confirmations. Existing
DB job reused on explicit repeat, no automatic replay or model
submission. Owner subsequently entered both
PC-MOBILE-HTTPS-AND-FIREWALL-VERIFIED and
LOW-MEMORY-OFFLINE-QUALITY-AND-RESOURCES-VERIFIED.
Final message NO_INFERENCE_PREFLIGHT_VERIFIED; separate activation
required. Official preflight.json printed and status confirms exists.

**Official preflight evidence and bounded resource measurement.**
Schema ytr_vps_preflight_v1, exact frozen commit/tree, domain matches
configured target, ZIP bytes/digest above; quota_observed=true,
owner_external_access_attested=true, login_abuse_filter_matched=true,
low_memory_offline_attested=true, live_execution_authorized=false.
Server-reported preflight.json SHA-256
b029ecd89dbbd06e51a05319bea7ebae4ac2143c96d4ff626228ec2a9c58e839.
Raw file not supplied; hash not independently recomputed from bytes.
Preflight resource bytes: RAM 1691455488, available 1226227712,
swap total 4294963200/free 4245385216, disk free 29842620416,
2 CPU, Ubuntu 24.04 amd64/systemd. Caddy current 10096640, peak
13950976; Web current 47259648, peak 47955968; both swap current 0
and all memory.events counters zero. Worker null (inactive).
Later status: available 1235423232, disk free 29842591744,
Caddy current 9928704, Web current 47259648; same reported peaks.
Socket/Web/Caddy active, Worker inactive, preflight_exists=true,
operation_exists=false, live_enabled=false. Peaks are per-cgroup,
not a simultaneous aggregate peak or a live AGY bound.
Owner later attempted Web password change; separate helper stopped
at USE_16_TO_64_PRINTABLE_ASCII_CHARACTERS before hashing, backup,
configuration replacement or service restart. This was a helper
policy constraint, not a Caddy failure; original password expected
unchanged by execution order. No successful password rotation
reported. No password or hash of the Web password recorded here.

**Decision and freeze.** CI462_TARGET_VPS_WEB_PREFLIGHT_ACCEPTED_BOUNDED;
AUTHENTICATED_HTTPS_PASS; EXISTING_EXPORT_WEB_REUSE_PASS;
LARGE_ZIP_HTTPS_INTEGRITY_PASS; WEB_RESTART_PERSISTENCE_PASS;
OFFICIAL_PREFLIGHT_EXISTS; OWNER_ATTESTATIONS_RECORDED.
Keep original CI462 execution pin/tree, low_memory_v1 profile,
2 vCPU/2GB-class RAM/4GiB swap/swappiness 20, 20GiB disk floor,
1080p/512MiB/300s/one chunk/one job, OCR/ASR off, export-only
retention and no automatic retry. No further offline benchmark
or broad product development needed for this bounded acceptance.
Deployment helper errors and likely readiness gap documented;
no claim of corrective product code or regression tests here.
Preserve previous failure evidence and original exports; no
automatic cleanup, no private data published. Existing releases
and Scope Lock unchanged. Remaining: confirm correct account,
Carbon/High, extra credits OFF and exclusive usage, verify actual
Linux ACP one authorized new video with memory/quota observations,
real production media retention and final operation acceptance
before normal operation. Any activation is separate explicit
owner approval; no new prompts, no VPS changes by this record.
ACTUAL_AGY_MEMORY_UNVERIFIED; OPERATION_ACCEPTANCE_PENDING;
LIVE_EXECUTION_NOT_AUTHORIZED; RELEASE_HOLD.

### 2026-12-28 — Web password rotation V2 target acceptance

Owner reported successful execution of the operator-only V2 helper:
8–64 printable ASCII characters, matching confirmation and no edge
spaces, bcrypt hash only, private root backup, Caddy validation and
restart, new password HTTPS health status 200, protected proxy.env,
web.toml and preflight.json byte parity, external browser login success.
No new AGY prompts, live authorization remains false. The earlier
16-character floor rejection did not change the original configuration.
Recommend unique random 16+ character password, not eight as a target.
Official maintenance runbook: [VPS-MAINTENANCE.md](VPS-MAINTENANCE.md),
including the V2 launcher (private domain literal replaced by reading
installation.json; this portability substitution not separately tested).
Observed normal path only; rollback paths not exercised on target.
No passwords, credential hashes, proxy secrets or private backup
contents committed. No repeat rotation needed. No product/Scope Lock
changes or server actions by this documentation update.
CI462 execution pin/tree and official preflight retained.
WEB_PASSWORD_CHANGE_V2_TARGET_ACCEPTED_BOUNDED.
Actual Carbon/High and credits-off owner checks, fresh quota and
single new authorized video operation acceptance still pending.
No production activation authorized.

### 2026-12-29 — Browser bootstrap defect, bounded fix candidate

Target owner screenshot showed health stuck at initial text, empty recent
jobs and no action from prepare button. Target read-only Deno parse failed
with SyntaxError; installed Git blob 5e9228b3f89c26a657c1736e5e1c919909ba09f4
matches frozen CI462. Raw LF inside quoted lines.join argument confirmed
(one occurrence; escaped form absent). Existing API-only CI missed JS parse.
Target DB showed only historical REVIEW_REQUIRED job, zero attempts/frames;
worker active with NRestarts=0 and peak 24371200 bytes. No new acceptance
job observed, not an independent verification of every attempt ledger.
Candidate fixes only literal LF, displays configured limits from existing
Config, adds rendered limit test and mandatory Node syntax check to existing
Windows/Ubuntu workflow (CI only, not VPS runtime). Existing API, engine,
queue, media, model and authorization contracts unchanged. UI redesign,
self-hosted Pretendard assets and browser interaction coverage require a
separate bounded scope decision. Existing CI462 installation and activation
must remain unchanged pending reviewed deployment/migration contract; no
new inference, restart, reactivation or live deployment here.

### 2026-12-29 — Owner-approved Frontend UX V2 W01-W05 implementation candidate

Owner approved YTR-FRONTEND-UX-V2, scope commit 0d8f838d10e0231d93cd9af83073fceb67be30ee.
PR #42 only. Existing target syntax error, stale limit display and
activation observation recorded above. Added exact official Pretendard
Variable v1.3.9 WOFF2 and OFL license; font SHA-256
9599f12fd42fc0bce1cd50b47a0c022e108d7aa64dd0d1bb0ed44f3282d900b4,
2057688 bytes; exact binary public audit exception, no broad allowance.
Added previously missing exact VPS-MAINTENANCE.md allowlist entry to
retain existing public maintenance documentation. See FRONTEND-UX-V2.md
for approved requirements. Redesigned existing three pages with shared
help/preferences, responsive theme, observed quota, two-stage consent,
status/error/event views and research result tabs. Read-only history and
events extensions, manifest-bound bounded artifact list/access; original
ZIP checks, DB schema, engine/worker/usage/retention contracts unchanged.
No extra live runtime package/process. Browser regression uses real
Chromium and synthetic in-process ASGI responses; provider query stub,
no real requests to AGY/YouTube. Node syntax and full Windows/Ubuntu
CI are required; do not claim PASS until exact workflow evidence exists.
No VPS deployment, no new inference, no new activation slot or worker
restart. W06-W08 pending; original CI462 pin and release HOLD retained.

CI475 source audit succeeded. Ubuntu runner 26.04.1 rejected Playwright
1.51 browser dependency installation before tests (unsupported platform).
Pinned CI-only Playwright 1.66.1; upstream v1.66.1 hostPlatform and
nativeDeps explicitly support ubuntu26.04-x64. No OS matrix reduction,
no skip or fallback of browser regression. Also expose outstanding jobs
using additive OPEN history filter so a long-lived job is not hidden by
recent completed jobs; result/retirement labels remain distinct. Exact
updated candidate requires fresh full CI; actual target unchanged.

### 2026-12-29 — CI477 Frontend UX V2 independent bounded offline acceptance

Decision: CI477_FRONTEND_OFFLINE_ACCEPTED_BOUNDED. Owner explicitly
approved W06 documentation, PR42 Main merge and offline baseline freeze.
This approval does not authorize W07 deployment or W08 live execution.

Evidence: GitHub Actions Public offline regression CI #477, run
52422453532, attempt 1, completed success at 2026-12-29T01:28:02Z.
All three jobs succeeded. Exact reviewed PR42 head
9ce0d6eb88b64ee7458beec52ea59c9751526a7c, tree
c67fddd28000c607d4311f02b454214063daf8b2; base Main
429471fb59baf75ac0fc9794c1bfdb5d20d91bd9. CI checkout
a8bb4471ba1f65dac5209e04411fca10bd6f9cec has those two parents
and exactly the reviewed tree. Source audit job 162161588689:
PUBLIC_SNAPSHOT_PASS files=245 violations=0. The PR31-only scope
checker was conditionally skipped; independent PR42 path review
used the owner-approved UX V2 allowlist, not a claim of PR31 gate success.

Windows job 162161705772: 1022 collected, 1012 passed, 10 platform
skips, 0 failures/errors, 1102.931 seconds.
Ubuntu job 162161705784: 1022 collected, 1012 passed, 10 platform
skips, 0 failures/errors, 187.246 seconds. Windows skips are Linux
Unix socket (1) and service-owned media retention (9); Ubuntu skips
are Windows native API (9) and file handles (1). No browser skip.
Node syntax, Python compile, FFmpeg/encoders, Chromium installation,
full isolated suite and every standalone regression step succeeded.
Phase5E 16/16, Phase5F 7/7 on each OS. Phase5D per OS: 12 workers,
3 rounds, 36 claims, 3 granted leases, 33 denied, 3 checkpoint
crashes and 3 idempotent replays, actual_agy_calls=0, violations=0.

Actual headless Chromium five tests on each OS (10/10): dashboard,
theme/font/responsive/consent, exact changed plan and approval,
visible failed submit without replay, history/result tabs and artifact
download, core theme contrast. CI YTR_BROWSER_REQUIRED=1 prevents
missing browser/dependency skips. Real FastAPI ASGI and disposable
SQLite with synthetic fixtures, trusted test identity, external requests
blocked, no provider query, no actual YouTube download or model call.
Tested 360/768/1440 widths on dashboard, persisted dark theme,
actual font load, 6 core contrast pairs per theme and keyboard result
tab navigation; not a whole-product accessibility certification.

Original WP5_OFFLINE_ACCEPTANCE JSON log payloads independently
SHA-256 recomputed, exactly matching emitted digests:
Windows ca4a7e8631bb7670395868d408de4b55c752a3471a221d9681ff9a4feea1ab3b
Ubuntu 645e4656da4709d07c87f94e48b6ef03e0479036799a190ec7e00b922a47f064.
Run/attempt/head/checkout bindings, suite counts and required platform
evidence consistent; model_requests=0; live execution unauthorized.
Evidence origin CI_JOB_LOG_STRUCTURAL_EVIDENCE; no uploaded artifact.
This is log integrity/consistency, not external signature, actual
provider delivery/model/effort, billing, or live operation proof.
Preserve original WP5 release HOLD and unknown predicates.

UX-AC01..16 and AC20..21: bounded offline PASS (18).
AC17 PARTIAL: core contrast and keyboard tab evidence, not exhaustive
focus/AA coverage. AC18 PARTIAL: authenticated ASGI, Host/Origin/CSRF,
spoof/duplicate headers, new GET route access and Linux socket checks;
new UI real target HTTPS/Caddy and complete CSP behavior not attested.
AC19 PARTIAL: reviewed 3s/5s/10s/60s scheduling, in-flight dedupe,
hidden/terminal behavior in source; no automatic provider refresh in
browser test; no dedicated timed request-count regression. AC22
PENDING: separately authorized target upgrade and preservation checks.
These limitations are not confirmed product failures; do not widen
scope or claim all 22 passed. No additional code fix needed based
on reviewed CI evidence.

Exact recursive Git tree comparison against frozen execution CI462
commit 07f849a22a0f657b5fb56cff38bc60c115220e1d, tree
0c1cc855c5ec8df6c72851b636748faf5bb74e69: 240 to 245 files,
220 identical blobs/modes, 25 changed or added paths, of which 24
are PR42 and the other is earlier VPS-MAINTENANCE.md. All 24 PR
paths within authorized 20 modified and 4 added paths. Protected
engine, worker, usage, retention, config, av_product, av_bundle,
av_speech, installer/admin, Web/socket/worker/Caddy units and base
requirements unchanged (15/15). Font exact declared upstream blob
49c54b5152a184a243e85f7281ed338b6569987e, 2057688 bytes, license
c0592ca0072da4537bdc064eb935d88e9bb4361d; CI exact binary audit
and both Chromium font checks passed. JS 36781 bytes and CSS
12516 bytes, total 49297 bytes (<150 KiB target), font excluded.
Target Web resource usage after upgrade still unmeasured.

W05 accepted bounded; W06 independent review complete. Owner
authorizes merge preserving reviewed commit history. Record-only
append to this file must be compared to the exact reviewed tree;
do not describe new documentation or Main workflow as CI477-tested
bytes. Main freeze is bounded to the reviewed source plus this
append if the merged tree is verified identical to that candidate.
Any new Main CI run is separate evidence and must not be called
successful before completion. No new Release or runtime pin change.
Preserve existing CI462 execution pin, operation/preflight, job
database, existing activation slot, InvocationID, configuration,
worker, all historical evidence and exports. W07 requires a separate
reviewed Web pin/service-path and rollback contract, read-only target
verification and explicit deployment authorization. No git pull,
worker restart, repeated --activate, provider calls, new AGY/OCR/ASR
inference, actual media download/encoding/deletion or VPS changes
authorized here. W08 remains the original bounded single-video
operation acceptance; no additional slot or retry.
RELEASE_HOLD; VPS_DEPLOYMENT_NOT_AUTHORIZED.

### 2026-12-29 — CI479 final Main independent acceptance and offline development closure

Decision: CI479_FRONTEND_FINAL_MAIN_ACCEPTED_BOUNDED.
Owner explicitly requested this final record and offline development
closure. W00-W06 complete within the approved bounded offline scope.
No new product defect confirmed by the final regression review.
W07 target upgrade and W08 original single-video operation acceptance
remain separate, unexecuted and not newly authorized by this record.

PR42 merged at 2026-12-29T01:38:10Z (10:38:10 KST), preserving
commit history. Exact final tested Web source pin:
commit 2f047e5029431da899947859e02b29b59d04b7c4,
tree a43410d2cedd0306152dc19a130c1616d593c9e1.
Merge parents 429471fb59baf75ac0fc9794c1bfdb5d20d91bd9
and 964d2d0d6d12e31d7edd1fbb4564be9375037aeb.
CI478 (run 52426549352, attempt 1) completed success; metadata
verified, not a second independent log/hash review. CI477 historical
independent evidence above remains intact.

CI479 (run 52426651897, attempt 1, push/main) completed success
at 2026-12-29T01:56:13Z (10:56:13 KST); elapsed 18 minutes.
All three jobs succeeded. Exact head and checkout equal tested Main.
Public audit job 162175728323: 245 files, zero violations.
PR31-only checker conditionally skipped as designed; PR42 scope
verified by earlier exact path review and current tree comparison.
Windows job 162175831366: 1022 collected, 1012 passed, 10 platform
skips, zero failures/errors, 896.063 seconds.
Ubuntu job 162175831347: 1022 collected, 1012 passed, 10 platform
skips, zero failures/errors, 189.210 seconds.
Same platform skip reasons as CI477: Linux socket (1) and Linux
retention (9) on Windows; Windows native API (9) and native file
handle (1) on Ubuntu. No browser skip. All mandatory syntax,
dependency, FFmpeg/encoder, isolated suite and standalone steps passed.
Actual Chromium 5/5 per OS: dashboard/theme/font/responsive/consent,
changed-plan approval, failed submit/no replay, history/result tabs
and artifact download, core theme contrast. Synthetic ASGI/SQLite
fixtures, no live provider or actual video acquisition.

Independent SHA-256 recomputation of exact WP5_OFFLINE_ACCEPTANCE
JSON log payloads matched emitted values:
Windows e099180a83a0f96353af8d0313af6d54337eaeca0885e17ccec0d15b2ee16f48
Ubuntu c6734d6557f1f1fec541683da57ba0965cd115e572ad42624e035f308cd879af.
Run ID, attempt, head, checkout, suite counts and platform evidence
consistent; required_platform_evidence_complete=true on both.
Evidence origin CI_JOB_LOG_STRUCTURAL_EVIDENCE; no uploaded artifact.
WP4/WP5 standalone checks succeeded; Phase5E 16/16 and Phase5F
7/7 per OS. Phase5D per OS 12 workers, 3 rounds, 36 claims,
3 granted, 33 denied, 3 checkpoint crashes, 3 idempotent replays,
actual_agy_calls=0, violations=0. Model requests zero in acceptance.
Preserve original structural/unknown predicates, actual provider
delivery, model/effort and billing unknown, live authorization false,
release HOLD. Log digest verification is not external attestation.

Exact recursive tree comparisons: CI477 to CI479, 245 files,
244 identical, only DEVELOPMENT.md changed. CI462 to CI479,
240 to 245 files, 220 unchanged blobs/modes, 25 changed/added
paths (24 PR42 and earlier VPS-MAINTENANCE.md). Protected execution
engine, worker, usage, media retention, config, AV modules, installer,
systemd units and base requirements unchanged. No scope expansion.
UX-AC01..16 and AC20..21 bounded PASS (18); AC17 accessibility,
AC18 target HTTPS/CSP, AC19 timed polling/request counts PARTIAL (3);
AC22 target deployment and ledger preservation PENDING (1).
No new regression defect observed; do not equate partial evidence
with failure or full certification. W07 must check relevant residual
acceptance requirements on target before W08.

Freeze the CI479 tested commit/tree above as the Web source candidate
for W07, not a moving Main ref. Existing CI462 actual execution pin:
commit 07f849a22a0f657b5fb56cff38bc60c115220e1d,
tree 0c1cc855c5ec8df6c72851b636748faf5bb74e69.
The present closure is a documentation-only append; subsequent
documentation head or automatic push CI does not replace either
tested pin, and must not be represented as already tested by CI479.
Do not require recursive record-only commits to advance the product pin.
No tag/release, runtime pin, Scope Lock, dependency or product changes.

Next: separately design and authorize W07 minimal Web-only upgrade,
verify existing service paths and runtime identities read-only,
preserve CI462 Worker and InvocationID, DB/schema, preflight,
operation/activation ledger and original acceptance slot, provider
login/credentials, configuration, Caddy, historical exports and ZIPs.
Use exact reviewed Web pin, reversible service-path switch and
post-upgrade HTTPS/UI/API, existing export integrity and resource
verification, without new inference. Do not restart Worker, repeat
--activate, run git pull on live code, reinstall, mutate existing
operational evidence, download/encode/delete media, or call providers
under this documentation authorization. W08 only after separate
target acceptance and owner approval under original bounded contract.
No additional acceptance slots or retries.
OFFLINE_DEVELOPMENT_CLOSED_BOUNDED; W07_W08_PENDING; RELEASE_HOLD.

### 2026-12-29 — W07 Web-only target deployment, V1 failure/rollback, V2 recovery and bounded operational freeze

Decision: W07_V2_SERVER_ACCEPTANCE_PASS_BROWSER_PENDING.
Owner approved YTR-W07-WEB-ONLY-DEPLOYMENT-V1 and subsequently
YTR-W07-WEB-ONLY-RECOVERY-V2 as separate single-transition contracts.
This record accepts the completed server-side upgrade only, freezes
the observed dual-pin operational baseline, and retains W07 browser
acceptance and W08 as separate pending work. It supersedes the earlier
W07 deployment-pending observation, not the original execution limits.
No new live inference or normal-operation authorization follows from it.

**Source and governance.** CI480 (run 52431250732, Main head
876eacea62d18e0a3003133195994fb08d6df69a, tree
20a3504812a18a9dd818a37fad06960acec3afd7) completed success;
run metadata verified, not another independent log/artifact review.
CI479 remains the exact reviewed and deployed Web source:
2f047e5029431da899947859e02b29b59d04b7c4 / tree
a43410d2cedd0306152dc19a130c1616d593c9e1. CI462 remains the
original APP, Worker and Engine source:
07f849a22a0f657b5fb56cff38bc60c115220e1d / tree
0c1cc855c5ec8df6c72851b636748faf5bb74e69.
Existing installer verify_installed binds APP and low-memory Engine
to the original installation pin; do not rewrite that binding to
pretend the whole installation was upgraded. CI462-to-CI479 protected
runtime modules, DB schema, write/approval routes, units and Web
requirements unchanged; use independent root-owned Web checkout
/srv/ytr/web-releases/ci479-2f047e502943 and original Web venv.
Only the Web service working directory and a start-time guard are
added via /etc/systemd/system/ytr-web.service.d/90-w07-web-source.conf.
Original ExecStart, user, Unix socket, authentication, environment,
config, Worker, APP, Engine and provider installation preserved.
Drop-in SHA-256 2202b4ef8abc302f3c1416e40caec079d1a8aada9ff49005111443968ca3212b.
Guard checks exact commit/tree, clean tree, source ownership/write
permissions, existing dependency versions and import paths; no app
factory invocation in candidate import preflight.

**Pinned operator delivery, not product Main.** Separate
ops/w07-readonly-diagnostic-v1 branch; direct VPS HTTPS raw download,
fixed commit and SHA-256, syntax check before execution; Windows SCP
fallback only. No moving branch deployment or curl-to-shell.
- scripts/ytr-w07-readonly-diagnostic-v1.py:
  commit 891485be61b421c87fcfbb4f9c5e99bb2d862442,
  tree f3664c62c4560f3887b376f3999b9cb3ea12181a,
  blob 8c590db9715e2dba5080988a127605a2a71ed505,
  SHA-256 101f3b70a19448b8e7329c874bfc6ed7fd2291e088fe1a99df2970e1455a9b04.
- scripts/ytr-w07-web-deployment-v1.py:
  commit 6f845eb177ee38d894bda9e8b63cc4c50bfbbe52,
  tree afb39a2f7a8ff014efbdc56533fa551a5e431fd1,
  blob ba773a48a7851a28addf65869cd67dad45ad0b41,
  SHA-256 56e19f7973f9a7dbef75f9ddb04cd14a3219bfc67220c41a9d79c8848bb2649e.
- scripts/ytr-w07-web-deployment-v2.py:
  commit 648b96744ce2b7454c6901ff165f7e4236c5a9bf,
  tree 829a475397cd2b56bdc3b192e8c8d1c7dda79d01,
  blob bc1dd2d40752f09c2e0505e7f8fa917add8ca0af,
  SHA-256 27efc1d1085eb918b0f185d89d1896eb950daf0795155c049599083ba997d455.
Raw/content parity verified at delivery. Prior offline launcher tests
reported V1 18/18 and V2 14/14, not a new product CI or target systemd
test; not rerun for this documentation append. Do not merge these
operator-only paths into Main or widen the public snapshot allowlist.
Keep root-only server evidence, credentials, domain, IP, account and
acceptance video identifiers out of Git; record digest references only.

**W07-B read-only discovery.** Owner returned actual target evidence
2026-12-29T02:43:37.166014Z, diagnostic exit 0, errors zero.
DISCOVERY_COLLECTED_REVIEW_REQUIRED (not deployment authorization).
JSON SHA-256 9176538df7889c30577df83d03f56852d29d0240e27ac215dec1aa31ac1ed82a.
Ubuntu 24.04 amd64, Python 3.12.3, 2 vCPU, visible RAM 1691455488
bytes, swap 4294963200 bytes (nominal 4GiB with existing tolerance),
swappiness 20, cgroup v2, disk free 29836697600 bytes. Both original
Git pins clean; original installation and AGY binary hash matched
(installation record 1.6.4; no new invocation); Deno binary hash
observed, recorded version null, no reinstall/update needed.
All five services/socket active, no existing drop-ins, no observed
stop propagation from Web to protected services. Original activation
and preflight bindings valid, live_enabled true from historical
activation, one pre-issued unconsumed slot; no operation.json.
Original Worker invocation matched activation-runtime.json.
One historical REVIEW_REQUIRED job, zero approvals, seven cached usage
snapshots, four events, one registered ZIP; zero open/hold jobs,
attempts/frames and slot rows. Schema, foreign keys and quick_check
passed; journal mode DELETE. Before/after DB, ledger and unit snapshots
identical. No provider calls/service changes reported.

**V1 actual failure and recovery.** At 2026-12-29T03:49:02.179527Z,
candidate preflight, actual CI479 start and all 11 authenticated HTTPS
check groups passed, but snapshot failed PROTECTED_UNIT_CHANGED.
Automatic rollback removed the owned drop-in, restored CI462 Web
and passed original Health; final rollback snapshot hit the same
comparison failure. Exit 2, BLOCKED_OR_REVIEW_REQUIRED, owned drop-in
absent. Failure JSON SHA-256
576190d1b2f5171c4bd081a8aceeffe033e5ec3beda326e6b803c5e814eb4436.
Do not represent this as a successful V1 final deployment or a
confirmed product regression. V1 one-shot marker consumed and retained.

Follow-up read-only failure analysis JSON SHA-256
2e46d7674e5fc3354d886df232373837efb205b7208e0fe5a0d52da6bf689366
was verified on the target in the owner's terminal. Returned field
observations: all eight protected assets identical, all four protected
service identities and unit files preserved; dependencies had identical
members but changed order. Socket/Caddy original raw hash reconstructed
by restoring order. Worker also had ExecStart runtime metadata reset
(start_time n/a, stop_time n/a, PID 0, code null, status 0/0) after
daemon-reload, although actual process PID, InvocationID, executable
arguments and working directory remained original. Static path/argv/
ignore_errors matched; reconstructing original ExecStart using actual
ExecMainStartTimestamp and original PID matched the initial digest.
This confirmed the V1 comparison defect, not a Worker restart.
Original CI462 Web runtime check passed, no drop-in, candidate pin/
tree/clean and guard unchanged, original attempt marker intact.
W07_V1_COMPARATOR_DEFECT_CONFIRMED_ROLLBACK_VERIFIED_BOUNDED.
Full failure-analysis file not independently rehashed off-server;
its target check and returned observations are the evidence boundary.

**V2 correction and actual recovery.** SHA-pinned V1 adapter retained
original start/guard/HTTPS/rollback contracts, and reconstructs only
the proven unordered dependency lists and Worker ExecStart metadata;
requires exact original complete effective-property digest afterward.
Checks actual Worker argv/cwd/executable, PID/InvocationID, unit files,
restart count and OOM events. Unrecognized static changes or unexpected
metadata remain fail-closed; record per-unit failed checks.
No relaxation of original protected asset hash comparison.
Recovery binds original diagnostic, V1 failure, read-only analysis,
V1 attempt marker and preserved candidate; distinct V2 marker,
no V1 marker removal, no source redownload or package installation.
Owner ran approved V2 once; exit 0, no rollback, status
W07_WEB_DEPLOYED_SERVER_CHECKS_PASS_BROWSER_PENDING,
timestamp 2026-12-29T04:20:44.801308Z. V1 marker byte parity
reported PASS; V2 marker consumed and preserved, SHA-256
f134a0eff07c8f192925322ca570451249356c793087abee49f349f45b8afb9d.
Both markers under /srv/ytr/web-releases/w07-v1-control;
guard.py and original deployment-attempt.json retained, separate
deployment-attempt-v2.json. Do not repeat either deployment.

**Independent evidence review.** Extracted LF JSON payloads from
owner-returned terminal files and recomputed original diagnostic
(28032 bytes), V1 failure (27448 bytes), and V2 recovery (46953 bytes)
SHA-256; all match their emitted values. V2 result SHA-256
5357921903c4813f286ede7a4a7a535b9c514246148343d8b9b228d6270973df.
Recomputed canonical sorted compact JSON hashes from all eight initial
protected objects (APP, Engine, installation, protected files,
operational evidence, DB, ledger, exports) and compared to all three
V2 snapshots: 24/24 exact matches; whole DB/ledger/exports and hash
objects equal before/pre-switch/after. All 12/12 unit comparator checks
reported original hash reconstruction success. Independently compared
returned four protected units to original identities, active state,
restart count, unit-file hashes and sorted dependency members; all
equal. Raw effective-property strings are not returned; reconstructed
raw digest pass is launcher evidence, not independently recreated here.
No remote shell access or external signed attestation by the reviewer.

**Actual server acceptance.** Web alone transitioned to CI479,
one owned drop-in, original unit hash retained, NRestarts=0,
single cgroup process, all observed OOM counters zero. Original Worker
PID/InvocationID, Socket, Caddy and Fail2ban identities preserved;
no Worker restart commands or provider calls reported. All eleven
server checks passed: Health/limits, three HTML pages, CSS/JS/WOFF2
byte hashes, history filter, result, events, cached usage, artifact
index, text/PNG previews, full HTTPS ZIP size/hash, TLS and CSP/HSTS/
no-store/nosniff. No actual browser rendering or active-job test in
this server smoke. Historical ZIP 103890957 bytes, 156 artifacts,
126 PNG, all registered hashes/manifest and DB binding retained.
Final DB unchanged: one REVIEW_REQUIRED historical job, approvals 0,
usage snapshots 7, events 4, artifacts 1, attempts 0, frames 0,
slot rows 0, open/hold jobs 0, schema/foreign keys/quick_check PASS.
Original acceptance slot remains unconsumed within observed evidence.
V2 observed Web cgroup current 47448064 bytes, peak 51945472 bytes,
swap 0; Worker current 24072192 bytes, peak 24596480 bytes, swap 0.
MemAvailable 1222258688 bytes, disk free 29825069056 bytes, swap free
4238032896 bytes, resource floor PASS. Per-cgroup observed peaks are
not synchronized load benchmarks or live AGY resource guarantees.

**Acceptance and operational freeze.** UX-AC01..16 and 20..21 retain
CI479 bounded PASS; AC22 actual deployment/ledger preservation now
PASS_BOUNDED. Total 19 bounded PASS, three PARTIAL, zero pending
in the UX-AC inventory (partial does not mean complete). AC17
actual keyboard/focus/contrast and responsive owner verification
pending; AC18 actual target TLS/CSP headers and authenticated GET
observed, complete browser behavior and target CSRF coverage partial;
AC19 actual idle/cached and hidden polling observation pending,
active/waiting polling deferred to the separately approved W08.
No new product defect confirmed. Do not claim complete accessibility,
security, timed polling, extraction accuracy, provider requests,
billing or live operation acceptance. W07 browser acceptance remains
pending; no new deployment or rollback required to collect it.
Keep exact CI462 Engine and CI479 Web pins, frozen dual-pin service
path, existing profile and private evidence. Preserve low_memory_v1,
1080p, 512MiB, 300s, one chunk/job/attempt, export_only, OCR/ASR OFF,
explicit separate preparation and approval, no automatic retry.
No tag/release, Main product files, Scope Lock, public allowlist,
runtime dependencies, VPS settings or operational evidence changes
by this record. A new documentation commit/CI does not replace the
deployed Web pin or original Engine pin.

Next: owner read-only browser checks using existing HTTPS and old
export, no Submit/Approve/Cancel/provider Refresh; keyboard/focus,
themes/layout, history, six result tabs, external download, console/
network and idle/hidden poll checks. Record actual findings without
inventing browser results. W08 requires separate approval after
bounded W07 review, reuse original activation and single pre-issued
slot only; do not rerun --activate or restart Worker, issue another
slot, run AGY/OCR/ASR, acquire/encode media or consume quota under
this record. Existing live_enabled=true is a historical config
attestation, not permission for new work. Actual provider behavior,
single live result, memory/quota and media-retirement receipt, owner
review and official --accept settlement remain pending. Normal
operation/production activation and release remain HOLD.
W07_SERVER_ACCEPTED_BOUNDED; W07_BROWSER_PENDING;
DUAL_PIN_OPERATIONAL_BASELINE_FROZEN; W08_HOLD; RELEASE_HOLD.

### 2026-12-29 — W07 owner browser acceptance and bounded closure

Decision: W07_BROWSER_ACCEPTED_BOUNDED; W07_CLOSED_BOUNDED.
Following the frozen W07 server acceptance above, the owner returned
all 20/20 PASS on the actual existing YTR browser checklist:

- Dashboard 4/4: new YTR Studio dashboard; Pretendard and layout;
  help/preferences; Light/Dark/System theme switching.
- History 3/3: one existing job; search/state filter/sort; detail
  navigation.
- Research output 5/5: all six overview/speech/visual/structure/
  report/files tabs; speech candidate search and report viewing;
  PNG viewing/enlargement; file search/preview; existing ZIP download.
- Accessibility/responsive 4/4: visible Tab focus; arrow-key result
  tabs; usable narrower window; distinguishable text and primary
  controls in dark theme.
- Browser behavior 4/4: no repeated JavaScript console errors;
  no failed essential API requests; no observed automatic provider
  refresh or new job request; hidden-tab automatic polling stopped.

Evidence origin OWNER_REPORTED_TARGET_BROWSER_CHECKLIST, not an
independent instrumented browser session. No screenshot, HAR,
precise viewport/contrast measurement, timed request-count trace,
or separately computed client ZIP digest supplied. Existing server
full ZIP hash/size and CI479 browser test evidence remain applicable;
do not represent these as newly collected client-side measurements.
No new product defect reported. No additional product development,
VPS deployment or rollback needed for the bounded W07 scope.

UX-AC17 now PASS_BOUNDED on actual owner keyboard/focus/responsive/
dark-theme observation plus existing CI479 core contrast and keyboard
tests; not exhaustive WCAG 2.2 AA certification. AC18 remains PARTIAL:
target authenticated HTTPS, security headers, browser operation and
offline Host/Origin/CSRF tests available, no target negative CSRF
POST or full CSP violation audit. AC19 remains PARTIAL: hidden pause
and no observed automatic refresh/new-job requests now owner-attested;
exact timed counts, overlap and active/waiting polling not newly
measured. Observe active/waiting behavior only during separately
authorized W08; no artificial live jobs or mutation probes solely
to inflate acceptance. Retain bounded AC01..17 and AC20..22 PASS
(20), AC18..19 PARTIAL (2), zero pending UX-AC inventory items.
Partial evidence is not a confirmed defect or full certification.

W07 server and browser scope accepted bounded and closed; no new
server snapshot after the browser report, so latest independent
server asset/slot parity remains the V2 acceptance evidence above.
Keep frozen CI479 Web and CI462 APP/Worker/Engine pins, guard,
drop-in and original V1/V2 consumed markers unchanged. Preserve
all historical operational evidence and existing unconsumed-observed
acceptance slot; revalidate the actual state before any W08 work.
No new activation, Worker restart, provider refresh, AGY/OCR/ASR,
acquisition/encoding or release authorized by this record.

Prior governance Main 75f090564d9ed4332d57abdc3f663ffe6b1e3c1f
/ tree d8a4df8052568b8dbdf8b4617f5fdd56245b2f3a. CI481 run
52449266790 was in_progress, conclusion null, on metadata review
before this append; do not claim success. This append is new owner
browser evidence only, not a product pin change or a reason to
repeat deployment. W08 remains HOLD pending separate bounded
single-video approval, fresh pre-execution verification of the
original activation/slot/worker and actual account/model/credits
conditions, and the original official operation acceptance contract.
No new slot or retry. Normal operation and release HOLD.
W07_CLOSED_BOUNDED; DUAL_PIN_OPERATIONAL_BASELINE_FROZEN;
W08_APPROVAL_PENDING; RELEASE_HOLD.

### 2026-12-29 — W08 approved single-slot preflight, preparation block, and future low-memory multichunk candidate

Governance baseline CI482 / run 52450004039, commit
23b67f1ed1ad2ae5c5eefce91709e0707b24055c, tree
02d3daad2115de2e743ccb216aa78c6d2d4ccc16. CI481 (run 52449266790)
cancelled while Windows regression incomplete; Ubuntu 1012 PASS,
10 platform skips. Cancellation consistent with workflow
cancel-in-progress, not evidence of a product test failure.
CI482 completed SUCCESS, Windows and Ubuntu each 1012 PASS,
10 skips, Chromium 5/5 each, Phase 5E 16/16, 5F 7/7;
public audit 245 files, zero violations. Acceptance JSON hashes
independently recomputed from logs: Windows
0254d5f385287e01c39dbc89f2d530a70d3febda5c316757f337c58f41438ab7;
Ubuntu a0268433e293d72fa0c66ee2ffa84532ac0c26f427ebf4a7abb0e5fd07982fbc.
No separately uploaded Acceptance artifact. CI479-to-CI482 recursive
tree differs only in DEVELOPMENT.md. No new runtime pin.

Owner approved YTR-W08-SINGLE-VIDEO-FINAL-ACCEPTANCE-V1: original
CI462 APP/Worker/Engine and CI479 Web, original Activation and slot,
one existing approved video submission/preparation, separate exact
Web plan approval, maximum one Chunk/Attempt, normal Export and ZIP,
conditional fresh-owned Source and Chunk retirement. Existing
BEFORE_CHUNK and AFTER_RUN observations and at most one optional
manual refresh; no new slot/activation, retry, OCR/ASR, product
changes, redeployment or production/release authorization. Official
--accept requires actual result review and evidence; not yet allowed.

W08-A V1 stopped PROTECTED_SNAPSHOT_CHANGED solely for DB parity;
all four protected units and seven other assets passed. Failure
JSON digest 883d98c3dbfc11f772ec5ac52d1ae33a735bb0b4cbbf8f3e0ab6fd67814a0ada.
Read-only DB drift report digest
c6c5c9e82364f834edff788e15dc67bf4fa4544292056f24699e1a833a534e0e:
all four other table digests unchanged, original seven usage rows
identical, exactly one unlinked MANUAL_REFRESH row appended
(id 8, 2026-12-29T04:28:01.013222Z), no metadata changes,
schema/foreign keys/quick_check PASS, zero attempts/frames/approvals.
Owner subsequently confirmed the manual refresh was their action.
This was after W07 deployment and before W08 approval; no retroactive
authorization claim; conservatively debit the one optional refresh
budget, zero additional manual refresh allowed.
W08-A V2 fixes exact logical DB hash to
5e20d6fa6400ad60bfa449f1bcf3f7058f9f314af882b21c59f4706810fa9d7c,
retaining original W07 evidence and strict comparison for every
other asset. No database mutation. Delivery commit
695fa68ad4497c7baa3cdb40d60e57b3cbe7cc7d, tree
6c66a8238c1190d32e84404cd31428fa1746e5ed,
scripts/ytr-w08-a-readonly-v2.sh, SHA-256
fe6a59fa0927819e118cf408d4436629b389afe357476c67b2b4c90ccbf734e5.
Target 2026-12-29T05:41:22.868008Z exit 0, evidence digest
bd7d9eb16e918011f030c8b892fdf284267e77637c9e599986f2b48592d05ec3.
All nine pinned inputs, eight protected assets and four protected
unit comparisons passed. Original Worker/Web invocation preserved;
slot unconsumed observed; no operation.json; zero provider calls,
service changes, video submissions or AGY attempts from precheck.
Owner confirmed original account, Carbon/High request settings,
paid credits OFF and exclusive use. This is owner attestation,
not independent provider-side model/credit proof.

W08-B owner submitted existing approved video once via CI479.
Actual Web state sequence QUEUED_PREPARE / PREPARING / BLOCKED.
Returned local diagnostic: one new slot DB row,
OPERATION_STOPPED_NO_RETRY, no engine job or plan binding, no
approval, attempts=frames=0, no result. jobs 1->2, job_events 4->7;
usage_snapshots 8, approvals 0, artifacts 1 unchanged. Schema
exact, foreign key violations 0, quick_check OK, no open/hold or
unknown states. Existing ledger remains one historical job,
slot engine jobs 0; evidence-set SHA-256
343fc2a9dc83ef900a719eb18e468da56069c8bf3d52230fe8f13e9f6dd12148.
No matching acquisition found, ledger shows no acquisition dirs;
no observed child process at diagnostic sampling. These do not
prove no past metadata request: no persistent download/plan or
new media evidence, but initial metadata query is upstream.
The slot's submission row exists; do not call this an unsubmitted
slot even though the model Attempt is unconsumed. Store.submit
returns the old row for the same video. No owner re-submit, delete,
state reset, activation repeat, replacement video or automatic
recovery permitted. W08_B_PREPARATION_BLOCKED; root cause unresolved.

Source review of CI462 engine.py / worker.py / av_cli.py / av_acquire.py:
before plan persistence the path includes normalization and historical
job checks, require_live, instantaneous resource guard, Git/AGY path
checks, yt-dlp metadata (90s wrapper timeout), ID/extractor/type/
not_live/positive <=300s duration, each filesystem 20GiB floor,
fresh-acquisition cache/other-root and identity guards, isolated
Engine CLI and write-once acquisition plan. Engine.invoke captures
stdout/stderr but loses exact reason on failure; Worker catches
exceptions and stores only OPERATION_STOPPED_NO_RETRY. No durable
initial metadata capture established. Therefore no-acquisition
evidence localizes the boundary, not the precise failure or cause.
Additional read-only retrospective launcher delivered separately:
scripts/ytr-w08-b-preplan-diagnostic-v1.py, commit
def8c444e4b61cf7ed591f4999c6381930c19250, tree
80ad16a7a99fac79d66c7dfc01ecc34b0f5fdb6b,
SHA-256 2252f7dc486a09f5049f7d38eea65f66d2906f59142bf23557ebe90d006f1573.
Fixed raw source parity verified; target AST and execution pending.
Reads exact existing failed row/event timing, bounded sanitized
journal hints, protected evidence, current root/path/resource checks
and non-network service-user package/path/access probes; no yt-dlp
metadata requery, media download, model/provider invocation or
service changes. Current DAC probe is not historical or systemd
sandbox reproduction. No definitive retrospective reason promised.
If evidence exhausted, require a separately approved one-shot
metadata-only diagnostic before any recovery design; no re-submit
or new Acquisition. Never publish raw private logs or video IDs.

#### Future candidate: YTR-LOW-MEMORY-MULTICHUNK-V2 (DESIGN ONLY)

Owner requested recording a future development candidate, including
separate evaluation of increasing the Source cap to 1 or 2 GiB.
Not an approved Scope Lock amendment, implementation, deployment or
live operation. Prerequisite: resolve or formally close W08, then
separate owner approval and offline acceptance. Original
YTR-LOW-MEMORY-PROFILE-V1 / MEDIA_RETENTION_EXPORT_ONLY_V1 unchanged.

Candidate low_memory_v2: retain 2 vCPU, >=1.5 GiB visible RAM,
nominal 4 GiB swap, >=256 MiB MemAvailable, >=1 GiB SwapFree,
>=20 GiB free floor; cgroup v2, Ubuntu 24.04. Maximum duration
1800s, existing efficiency windows <=300s, <=6 chunks and <=6
total reserved program attempts, <=1 per chunk; one open job,
one Worker, one FFmpeg, one native AGY session at a time. 1080p
height, 512 MiB Source baseline, 14800000-byte Chunk and
20000000-byte ACP request caps; Carbon/High requested, credits OFF,
OCR/ASR OFF, no automatic retry/downgrade. Preserve original
H264 fast CRF15/VBV/two-pass, AAC192k, decoder1/encoder2/filter1.
Reuse existing windows, sequential Worker loop, exact full plan
digest/indices approval, one ACP invocation per Chunk, before-each
quota check, after-run observation, existing projection and ZIP.
No scheduler, parallelization or new protocol. Keep all original
MP4s until the final sealed Export/ZIP and committed DB result.
Early chunk deletion violates existing full-plan recheck and PNG
projection. Preserve all failed/partial execution media and ledgers.
All N chunks must have valid captured PARTIAL/COMPLETE responses
under existing quality contract, attempts=frames=N, no uncertain
or missing chunk, exact approval/ownership and verified export
before retiring only fresh owned Source plus N Chunk MP4s.
A partial response is not full accuracy certification.
Quota stop after prior capture may produce existing partial Export;
an uncertain ACP exception stops without automatic replay, and
no retirement. Normal N+1 usage observations are distinct from
provider-internal inference count or exact billing.

Minimum candidate change surfaces: web/config.py, av_product.py,
av_bundle.py, web/engine.py, web/worker.py, web/media_retention.py,
web/db.py (enforce one open job atomically including active states),
scripts/ytr-vps-admin.py (separate approved operational activation),
config example, CI479 Web runtime labels, docs and targeted tests.
Review each low_memory_v1 literal; retain V1 job identity and
historical readers. Do not broaden V1 acceptance slot or --accept.
General code, prompt, ACP and result schema unchanged unless a
verified compatibility defect demands it. No DB migration assumed.
Retain legacy full-plan integrity, exclusive ownership, file hashes,
single-link and no-sharing checks, immutable retirement intent and
result, fail-closed interrupted deletion. No glob delete.
Boundaries 300/301/600/1800/1801s; exact indices, quota stop,
uncertain attempt, duplicate approval, V1/standard regressions,
wrong-owner/shared-path/partial retirement rejection. Verify
no-inference fixtures for 2 and 6 chunks, memory/swap/OOM, disk,
time, actual encoding/media limits and Export/ZIP parity. Longer
response JSON/timelines can still grow despite sequential PNG
write and streaming ZIP; 30-minute performance not established.
First separately approved actual candidate <=600s, <=2 attempts
only after offline/target resource and quality review. Higher
limit requires explicit measured acceptance, not implicit promotion.

#### Separate candidate: YTR-LOW-MEMORY-SOURCE-BUDGET-V2

Evaluate 512 MiB baseline (536870912 bytes), 1 GiB (1073741824),
2 GiB (2147483648). At 1800s approximate total average bitrates
are 2.39/4.77/9.54 Mbps respectively, excluding container overhead.
No change to Chunk/ACP limits, 1080p cap, window size or inference
budget; no automatic resolution reduction. Larger original media
does not increase the maximum provider media payload. Existing
yt-dlp --max-filesize is not a guaranteed combined-transfer,
temporary storage or merged-output cap; retain final source
inspection and size bound. Explicit approved source budget must
bind config, Acquisition plan, source inspection, job/plan,
runtime health/UI and retention ownership; no silent fallback
or altered historical job. Prefer 1 GiB as first candidate only
if 512 MiB actually restricts expected use; 2 GiB conditional
on measured resource/space headroom. Latest W08-A free disk
29824532480 bytes (~27.78 GiB), ~7.78 GiB above existing 20 GiB
floor. This is only a point observation, not an authorization or
complete storage budget. Account per filesystem for native mux
input streams plus combined Source, temporary encoding and
pass logs, all <=88.8 MB prepared Chunk media, PNG/response
artifacts, temporary/final ZIP and retained historical results.
Use conservative peak-space admission/reservation estimate, verify
free space before download, mux, preparation, export and package;
if reserve not met, block. Avoid treating 2x Source allowance
as proven worst case. No automatic historical file cleanup.
Test exact cap boundaries and >cap, separate-stream merge,
partial/temp failure, size metadata unknown, disk floor,
source/Chunk fidelity and retention. Local/synthetic or existing
authorized fixtures only during no-inference validation; no
new network acquisition approved by design. Consider 2 GiB only
after 1 GiB target results and realistic 1080p long-video storage
tests. No VPS resize, configuration edits, new AGY attempt or
W08 scope change from these candidate records.

W08_A_ACCEPTED_BOUNDED; W08_B_PREPARATION_BLOCKED;
W08_SUBMISSION_RECORDED_ATTEMPT_UNCONSUMED;
W08_C_AND_SETTLEMENT_HOLD; FUTURE_MULTICHUNK_AND_SOURCE_BUDGET_DESIGN_ONLY;
RELEASE_HOLD.

### 2026-12-29 — W08 terminal failed bounded closure and YTR-SOURCE-INPUT-V2 design

Owner explicitly closes W08 as FAILED_BOUNDED_NO_AGY_CONSUMPTION.
This is a governance closure, not successful product acceptance, not
a runtime deactivation or new production authorization. Do not run
--accept or fabricate operation.json. CI462 APP/Engine/Worker and
CI479 Web remain the deployed pins; existing Activation, slot, failed
Web job, permission repair, recovery and diagnostic markers remain.
The unspent model attempt is not transferred to a new job, slot or
future acceptance. No further W08 submissions, preparations, metadata
queries, usage refresh, AGY dispatch, cleanup or retries authorized.
Release HOLD. Runtime was not changed by this documentation update;
the last observed live-enabled config and running services are not a
new operating permission. Any physical deactivation requires a
separately authorized, evidence-preserving operational action.

CI483, run 52462299873, head
2c3e52fad85316b0aa197dc0fa09b33878ec48c5, tree
762179bbc6dbb9c6642f25f61bd83f27c5f788cb: run COMPLETED/SUCCESS.
Re-read run and all three job/step metadata: public-source-audit and
Windows/Ubuntu Python 3.12 offline jobs succeeded; unit suite,
browser JavaScript parse, FFmpeg, WP4/WP5, Phase 5E/5F/5D and
summary steps succeeded on both platforms. Platform-specific setup
skips and PR-only scope enforcement skip are recorded as skips, not
passes. No new detailed test count or acceptance JSON digest claimed
without logs. Previous recursive tree comparison established only
DEVELOPMENT.md changed from CI482. CI483 is governance only.

#### Actual W08 evidence chain (private evidence remains on target)

W08-A preflight and owner attestations remain ACCEPTED_BOUNDED as
recorded above. Initial W08-B failure event CLAIMED at
2026-12-29T05:46:39.896848Z, BLOCKED at 05:46:39.910766Z:
0.013918s. Preplan retrospective diagnostic SHA-256
79ce2762b41ad36265101d7fe0abc7149f51d29f5a2c1dea05e04a554d3a5452
(target exit 0). Same Worker, no OOM, no acquisition or new Engine
job, no journal hints, general service-account DAC checks passed.
No original exception or metadata output retained.

Network-isolated local-prefix diagnostic commit
0456dd7507d4efc126bb1d36cdb6860cf8d4302b, tree
76369cc7fdc6adb7b1d50f4dfbafe9b646f64125,
scripts/ytr-w08-b-local-prefix-v1.py SHA-256
a9372dab3a6195e02abfd6636b5a8fb4d45a2d392a8962bffa69ef47dadb90a8;
target report digest
4a43810bb9b1ff53ae046d13810fba99750223a702649f3129bd7993fcb2395a.
Config, normalize, existing, require_live and resource guard passed;
Engine.pin failed ENGINE_COMMAND_FAILED. HEAD/tree rc0, git status
rc128 with PERMISSION. No metadata executed. Exact network-isolated
read-only git stderr digest
65551d9de963e54af2e2eb3aec40fcdc1782480ac49625661b6dec07706a9681:
fatal: /srv/ytr/app/.git/worktrees/engine/index: index file open failed: Permission denied
Index was root:root 0600, all relevant parent directories 0755.
This reproduced a concrete defect in the initial preparation path.
Original initial exception not persisted; permission defect itself
confirmed and corrected. Root-only clean-tree checks missed it.
Creation/recreation event that caused 0600 not proven.

Owner approved YTR-W08-B-INDEX-PERMISSION-REPAIR-V1 only:
root:root 0600 -> root:ytr 0640 for that one linked worktree index;
no DB write or preparation retry. Delivery commit
376c71052949418499683407b8c1c61a23df8974, tree
e055550b2d8bf4360d2e5d89c1e9967c5576e120, source SHA-256
bd75add21f236b494f87849698dafea3b11798c703f09535d4c733adf0276ef0.
Target report digest
48a9a29420b0f2a619840850b8c9b3483e5d8d02d7a517adb60fc868d29aac64,
2026-12-29T07:05:14.163329Z exit 0,
W08_B_INDEX_PERMISSION_REPAIR_PASS_BLOCKED_JOB_PRESERVED.
Index size 23242 bytes, inode 139146, device 64771, mtime unchanged,
one link, SHA-256 before/after
768c207961f86a0fceed51dfbf101c70d618133649a71d2a0348fb005c131e94.
After: uid0 gid987 (ytr), 0640, all six actual local prefix checks
pass including clean git status rc0. Same Worker PID14651,
InvocationID 66c0ef54ebc546c38438706390ace207, NRestarts0.
Protected snapshot identical, blocked DB digest
a7a8306d566454b43bb884e63b9aeb576a4990a835207a812da8d51036d7a60e.
No provider/metadata/download/DB/service changes from repair.
Repair accepted bounded; no repeat or broad permission change.

Owner then explicitly approved YTR-W08-B-PREPARE-RECOVERY-V1 once,
same failed job only, before any AGY execution. Delivery commit
b2f10223d97846605330612b39b13f6fde4b8e49, tree
3c4e98be64a5bf54ebded8f8df9d4b7b61c085bf, SHA-256
c8b47d0eac8667a2d6a9f82a228c834e10fdef269fbd7874ef10e6613acaa492.
Prior delivery review reported 12/12 offline groups; target result
is separately established: exit0, report digest
d65424c02fa6cec0458a3feb8c60388171433018d03aa5147e5f14abc74d9733,
commit returned success, reservation created,
W08_B_PREPARE_RECOVERY_QUEUED_ONCE.
At 07:22:44.865726Z one existing job became QUEUED_PREPARE,
error cleared after preserving original row and events in a root-only
durable marker, updated_at changed, one OWNER_PREPARE_RECOVERY_V1
event appended under BEGIN IMMEDIATE. No other row changed at commit.
Counts jobs2 approvals0 usage8 events8 artifacts1.
Original failed job digest
6d116aaed2a9bab62a3adea31ec5d1dd490137d456099b9a3f647fd7a8a40937,
failed events digest
66a1389eab498ded61acb11e862f0fe245b629f7df896e3983e5b7986973955e,
queued job digest
0b88d33afa5e9072e3199bfccb4af99cffeafd7cf0aa88769a2193c6ffc85e1e.
Committed jobs table digest
d26896a42f51929e95ceaf2a2af522bfeb305f9bbe739694d7fc09328704dbd0,
events digest
7618fc6df79bd73f9af5e3ad71516aaf0981f1b9a2a71771711c9ba3fc825766.
Original private rows retained on host, not published.
Recovery commit accepted, but actual Worker preparation failed again.
Second CLAIMED 07:22:45.962390Z, BLOCKED 07:22:48.434372Z:
2.471982s, original first eight global events preserved.
Read-only second-failure report SHA-256
efe6052004052af1c7b1ecb4bc305361a8703f5cf3df3567024d45954ed162dc.
Index 0640/hash unchanged; same Worker invocation, no restart or OOM.
Worker cumulative peak 98181120 bytes vs prior 24866816; not a
child-specific measurement. No acquisition, Engine job, plan,
approval or result; attempts/frames zero. Journal no hints.
Exact logical DB digest, recomputed from returned canonical snapshot:
e46fb64b0d6dd1054dec6eb4b5234bccbf6200ab39e4ae37e3ef619581cdd038.
Counts jobs2 approvals0 usage8 events10 artifacts1; schema exact,
quick_check true, FK violations0, open/hold/unknown0.
Jobs table digest
1a59a08a0e39eb770ec6cef3ecadc9ee2ae5ce56ad6d9b823498724b1efe8a17,
events
09142c6e62d2ff74a056590fe6249c20c57a6cbd862c14dc5c5a46213120e427,
approvals
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855,
usage
454505461fb28c6e4ef26f32569ca9edd171efdf5e4cf8e6f5bc2fe6f2111d14,
artifacts
b858e4a01b38a913525ce4894f74fa09e0671d1c7c5a5b03e4d35bf93305cff7.
Existing ledger unchanged
343fc2a9dc83ef900a719eb18e468da56069c8bf3d52230fe8f13e9f6dd12148.
One historical job/export only, zero slot engine jobs. Recovery
allowance 1/1 consumed. No further retry.

Owner approved YTR-W08-B-METADATA-DIAGNOSTIC-V1 once, no download,
no preparation, no model/usage request, no DB or service changes.
Delivery commit 6f28d141dffbd7d54caf3e70f301b35a7519339c, tree
f7d184b8a750abea05376ea002ed4b939854e707, SHA-256
49ce87f15dccde2a100e01f7c9e877f2c7d5e2d13c245abaacd1170614fdef36.
Prior delivery review reported 15/15 offline groups. Actual target
2026-12-29T07:49:45.583454Z exit0 (collection success), result
W08_B_METADATA_DIAGNOSTIC_COLLECTED_REVIEW_REQUIRED.
Reconstructed returned JSON 1874 bytes, independently rehashed
30dd2e72733a4847ba8cbad87090a25e50d82c680861d2ff27a14c492eb60ceb.
All six local prefix checks pass, git status clean rc0, diagnostic
reservation created, metadata launched once with original CI462
yt-dlp argv and Worker mount/network namespace, same service UID.
yt-dlp rc1 ENGINE_COMMAND_FAILED, elapsed 2.220839s, stdout5 bytes,
stderr417 bytes, full bounded scan, hints BOT_OR_LOGIN_REQUIRED and
OTHER_ERROR_TEXT, no remaining owned process group. No raw output
returned. Protected snapshot identical. Pattern classification is
not exact stderr reconstruction: login/bot/cookie-related failure
reproduced, strongly consistent with second preparation failure,
not definitive historical attribution or proof of IP-wide ban.
Duration, video type and live status remain UNKNOWN; no normal
metadata obtained. No verified length/size violation.
Diagnosis allowance 1/1 consumed; no further probes.

Final budget: video submission 1/1, explicit preparation recovery
1/1, metadata diagnostic 1/1, conservative manual refresh debit 1/1,
AGY approval 0, program attempts 0/1, confirmed prompt frames 0.
NO_AGY_CONSUMPTION refers to observed program/approval/frame ledger;
provider-internal counts and actual billing not independently
observed. W08-A accepted bounded; W08-B failed twice, initial index
defect repaired; W08-C/D/E not completed. Existing historical
export preserved, no new Source/Chunk/Export/ZIP/retirement receipt.
No production activation, no successful acceptance, no release.
Terminal disposition FAILED_BOUNDED_NO_AGY_CONSUMPTION.

#### Future candidate design decision: YTR-SOURCE-INPUT-V2

Owner requested comparison and final design of alternative Source
input. Design frozen, implementation and live operation not approved.
Retain both URL and owner-supplied local MP4 input as explicit,
independent paths. Prefer local MP4 when permitted source bytes
are already available; no automatic URL-to-file fallback or retry.
URL path continues existing explicit metadata/acquisition consent
contract. Block with actionable normalized error if authentication
required. Do not route around access restrictions by proxy/IP
rotation, automated login or token harvesting. No embedded browser,
Google credentials or default cookie storage on VPS. Existing
yt-dlp --ignore-config means a generic config change is not enough.
Official yt-dlp FAQ describes cookie authentication and risk of
exporting all-site cookies; PO Token Guide describes changing
client requirements and blocking risk. A pinned yt-dlp/EJS/JS
runtime compatibility review is worthwhile but cannot guarantee
access. Any authenticated URL support is separate optional work,
only with owner-authorized access, minimal secret handling and
distinct explicit approval, not V2 P0. Official permitted source
options include original owner file and own-upload export via
YouTube Studio or Takeout (Studio MP4 360p/720p may limit fidelity).
References: https://github.com/yt-dlp/yt-dlp/wiki/FAQ
https://github.com/yt-dlp/yt-dlp/wiki/PO-Token-Guide
https://support.google.com/youtube/answer/56100
No claim of official YouTube full-video download API for arbitrary
videos. Use only files owner has authority to obtain and process.

Actual CI462 source reuse: av_source.inspect reads local MP4 via
PyAV file handle with external demux references disabled; resolve
(local_media=...) returns av_source_v1 kind LOCAL_MP4, video_id None,
visual/speech metadata, source SHA-256 and size; recheck supports
LOCAL_MP4. av_cli.start already exposes --local-media and
--agy-manual; direct manual_prepare has no inference/download.
However local CLI currently calls resolve without args.max_bytes;
low_memory_v1 manual_prepare allows ACQUIRED_YOUTUBE only.
Web Engine.plan/check_next tie checked video_id to URL video_id;
Store.jobs video_id TEXT NOT NULL UNIQUE and URL NOT NULL; retention
identity/register/retire require actual fresh acquisition receipt
and one chunk. These are explicit compatibility changes, not a
working local-upload feature today. Do not call local upload a
YouTube download, synthesize a YouTube video ID, or fabricate an
acquisition receipt. Existing V1/legacy identities/readers preserved.

P0 user flow: authenticated existing YTR Studio job form, choose
YouTube URL or Local MP4 (original file selected on PC/mobile).
One bounded raw MP4 streaming upload endpoint; reuse current
authentication, TLS, origin and CSRF checks. Prefer raw request
stream with file Content-Length over buffering multipart into RAM;
reject absent/invalid/excess length, enforce actual received bytes
and disk reserve throughout. Unique server-generated private
staging id, .part file O_EXCL, no user path or filename used as
filesystem path, reject symlinks/shared files, bounded time,
incremental SHA-256, size and fsync before atomic publication.
One upload/open job reservation at a time, serialized admission
against URL jobs; no automatic resumable upload, parallel upload,
public file server, object storage or separate scheduler.
After receipt, explicit preparation confirmation (not AGY approval)
creates or returns exact content-bound job. Stream failure never
creates runnable job. Retain incomplete/failed evidence within a
bounded staging budget, explicit owner cleanup only; no historical
cleanup. Existing owner-authorized SFTP staging may be optional
later but not a required second product input route.

Source import contract (new versioned receipt, not acquisition
receipt): origin LOCAL_MP4, exact owned staged file path,
content SHA-256, byte count, import id, observed media metadata,
receipt digest, requested caps and explicit owner consent;
network_download_performed=false, source_faithfulness_verified=false
unless separately evidenced. Local source URL/video association
may be owner-supplied descriptive provenance, never used as proof
or identity or a reason to access YouTube. Source identity typed:
YOUTUBE:<canonical video id> or LOCAL_MP4:<content SHA-256>.
Database design needs explicit compatible identity handling:
versioned migration candidate with source_kind/source_key UNIQUE,
video_id and URL nullable for local input; preserve existing job IDs,
all field values and linked approvals/events/artifacts and usage.
No fake video_id. Freeze exact migration after dependency audit;
test transactional migration, FK check, rollback and historic
downloads. No schema mutation in W08. Duplicate local bytes must
return existing job/status, never silent new attempt; no cross-kind
dedup based on user-claimed URL equivalence.

Validate source byte cap and final file hash before engine handoff;
pass max_bytes explicitly through local CLI, enforce <=1080 height,
actual duration cap, one video stream and <=1 audio as existing
inspect contract. No automatic transcoding of invalid input or
silent quality downgrade. No network access in local-source probe
and preparation. Existing LOCAL_MP4 source manifest, manual_prepare,
efficiency windows, prompt, ACP, response schema and projection
reused. Add explicit profile gate for local_source_v2 or combined
low_memory_v2 (avoid duplicate execution engines); exact approved
plan binds typed source identity, import receipt digest, media
hash, caps, pin/tree, indices, prompt/chunk hashes and attempt cap.
Separate owner Web AGY consent remains mandatory. Source recheck
and check_next must use typed identity and original bytes.
For local files no embedded audio must be represented accurately
and never silently invent speech. Imported owned copy and chunks
are eligible for export-only retention only with new import
ownership binding, complete approved captures, sealed Export/ZIP
and committed DB result. Never delete original user PC file,
external source, shared media, failed or partial media or old
V1 results. Existing fresh-download retention unchanged.

Initial source-input offline acceptance baseline: <=300s,
one Chunk/Attempt, <=512 MiB, 1080p, existing 14.8MB and 20MB caps,
one active job and one encoder/AGY session, OCR/ASR off,
no automatic retry. Source input does not itself increase budget.
Multichunk and 1/2 GiB candidate policies recorded above remain
separate gates; test 2 and 6 chunks and 1 GiB first only after
source-input integrity, admission and retention contracts pass.
2 GiB contingent on actual disk/temporary/export peak proof.
No historical media or old slot reused for new acceptance.
Separate new acceptance scope/approval required before live
source preparation or AGY. No live execution authorized now.

#### Mandatory future minimal operational fixes

YTR-PREPARE-DIAGNOSTICS-V2: retain normalized failure stage and
allowlisted error code for PRECHECK_PIN / METADATA_QUERY /
METADATA_CONTRACT / ACQUISITION_PLAN / DOWNLOAD / SOURCE_VERIFY /
CHUNK_PREPARE / PLAN_REGISTER. Preserve bounded sanitized stderr
category, subprocess return code, elapsed time and retry prohibition;
no raw URL, cookies, signed headers, full response or sensitive
stderr in logs/UI/GitHub. Reuse existing jobs.error and event
mechanism where compatible; old OPERATION_STOPPED_NO_RETRY remains
readable. No global exception swallowing or inferred precise cause
when only hints exist. Add user-facing actionable error explanation
and safe failure preservation. No universal logging platform.
Installer/operational gate: verify actual Worker UID/GID, Git
index readable and not writable, root ownership, clean status
in service mount environment, GIT_OPTIONAL_LOCKS=0 for admin read
checks, revalidate after worktree recreation/update; reject drift,
no broad chmod or weakened Git checks. Preserve no-replay policy.
P0 source-input, error diagnostics and permission regression before
optional authenticated URL expansion or larger resource caps.

Minimum development sequence after this terminal W08: approved
Scope Lock V2 amendment; typed source/receipt and upload admission;
reuse local Engine and bounded retention; diagnostic/installer
regressions; Windows/Ubuntu and target offline tests (including
truncated upload, duplicate content, wrong hash, size/time/height
bounds, disk reserve, legacy schema and retention preservation,
no URL call in local mode, no AGY without exact approval); separate
new actual acceptance approval only after these pass. No implementation,
runtime changes, source acquisition, metadata or model calls made
by this governance update. Design decision only.

W08_TERMINAL=FAILED_BOUNDED_NO_AGY_CONSUMPTION;
YTR_SOURCE_INPUT_V2=DESIGN_FROZEN_NOT_IMPLEMENTED;
FUTURE_MULTICHUNK_SOURCE_BUDGET_DIAGNOSTICS=SEPARATE_APPROVAL_REQUIRED;
RELEASE_HOLD.

### 2026-12-29 — URL P0 priority and first offline candidate
Owner explicitly requires YouTube URL as the central product function.
Supersede the prior relative priority of local MP4; it remains supplemental.
Implement candidate on a separate branch, no new actual W08 execution.
Official references: https://github.com/yt-dlp/yt-dlp/wiki/FAQ
https://github.com/yt-dlp/yt-dlp/wiki/EJS
https://github.com/yt-dlp/yt-dlp/wiki/PO-Token-Guide
Existing direct URL authentication failure does not imply every IP or
video is blocked. Official supported owner authentication is a candidate,
not a guarantee; credential rotation and account risk remain.
First candidate adds optional owner_cookie to Linux low-memory profile,
uses fixed systemd-supplied read-only credential and an ephemeral copy
for both metadata and explicit download, with no default credential use
or fallback. Adds safe public metadata error classes and sanitized
authenticated download diagnostics, retains existing source and model
budgets. Synthetic regression tests added. Offline CI not yet accepted.
No real cookie, target network query, new slot, download, AGY, deployment
or Main change authorized. Installation credential lifecycle and real
URL acquisition must be independently accepted before production.

### 2026-12-29 — CI485 independent offline review / URL-first V2 design freeze

CI485 run 52480061956 attempt1 PR43 completed SUCCESS.
Head fa6c2ab58aa8da4babc0ed53daabf16aa843bf85, tree
2de6e8b676ecf1bc6dcc438b8b47e22b32511ba2. Actual CI checkout
8d2afdd36745c1c368bd776090978b4a7f63c229 is the PR merge commit,
parents Main dfdbc81df5eb59dc77485b8fd49488bbb9be477c and the
candidate head; its tree is exactly the candidate tree. Checked
run/job/step metadata and all three raw job logs. Public audit
job162352142019 PASS 245 files, violations0; PR31-only scope
step skipped (not a pass or new scope authorization).
Windows job162352254354 Python3.12: total1029 pass1017 skip12,
fail0 error0 706.159s. Linux job162352254415 Python3.12:
total1029 pass1019 skip10 fail0 error0 189.187s.
New YouTubeAuthCandidateTests: Windows5 pass/2 Linux-only skips,
Ubuntu7 pass; browser5/5 both. Phase5E16/16 and 5F7/7 both,
WP4/WP5/Phase5D and FFmpeg/JS/compile steps success.
Acceptance JSON raw compact ASCII rehashed independently (no LF):
Windows a76aaf76419b596ae3c0dfe4e1013a573e951809184220317f79db36fb2d6e52
Linux 1464cafc67a29eb8cd5f51bbb21cd06ba9388b58e7738139fdc434f8676f1240
Both equal printed digests, bind exact run/head/checkout, suite
counts and required_platform_evidence_complete=true. Model requests0,
live_execution_authorized=false, release HOLD, actual transport
BLOCKED/unknown. No separately uploaded artifacts. CI confirms
offline candidate only; actual YouTube access not verified.
No observed CI failure and no product patch in this review.
Source review: same-jar test mocks CLI, does not execute authenticated
download_once or prove real systemd credential loading. Remaining
integration/negative/secret-log tests and operational lifecycle
implementation required before target acceptance; not passed by
CI485. Metadata error differentiation is implemented; download
failures still need stage-specific public error propagation in
diagnostics work, existing no-replay fallback retained. Cookie
registration and rotation are design only. Credential file presence
does not establish login validity or provider acceptance.
CI484 Main completed SUCCESS metadata checked earlier; no new
detailed CI484 counts asserted here.

Freeze URL-first design in FINAL_SCOPE.md on this draft branch.
P0: direct URL access/download before local MP4 or resource expansion.
Credential lifecycle U0-U4 with explicit registration, revocation,
controlled idle-only reload/restart and actual new URL acceptance;
official systemd LoadCredential source read at service start.
V2-W01..08 ordering and resource gates documented. No historical
W08 reopening; no old attempt transfer, no actual credentials,
metadata query, download, inference, DB or VPS writes. Main remains
dfdbc81df5eb59dc77485b8fd49488bbb9be477c. Exact implementation
expansion, deployment and new live approval remain separate.
CI485_OFFLINE_CANDIDATE_ACCEPTED_BOUNDED;
URL_P0_ACTUAL_ACQUISITION_UNVERIFIED;
URL_FIRST_V2_DESIGN_FROZEN;
RELEASE_HOLD.

### 2026-12-29 — owner-approved V2-W02 implementation
Owner authorizes offline W02 implementation, not live actions or Main merge. Extend explicit credential enrollment/rotation/revocation admin commands with live-off/fully stopped admission gate; worker-start verification; exact Index permission checks, backup exclusion, stage-limited failure propagation and synthetic authenticated acquisition tests. No real credentials, URLs, downloads or model calls performed. Final CI and target systemd/termination checks remain required; old W08 failure and pins preserved. 

W02 follow-up review: credential lifecycle helper exact Git blob 9757088238faca3c162889b8a1e79c87acf242b2 independently copied into an isolated temporary Linux filesystem and Git blob digest rechecked. Ten local groups passed: directory, permissions, registration, no-clobber, foreign-domain refusal, rotation, symlink and hardlink refusal, exact-path revocation, invalid formats. This is actual helper execution with synthetic bytes only, not target systemd or full authenticated downloader execution. Added offline integration test uses local FFmpeg fixture and substitutes an actual local child for yt-dlp; success receipt, sanitized errors, timeout and no replay tested by pending CI. Stage boundary for combined CLI distinguishes acquisition, source verification and chunk preparation in Web-only context. Existing standalone CLI behavior retained. Credential operation pending marker blocks activation on interrupted configuration. Revoke exact live and staged files only; backup excludes credential directory. Admin lifecycle requires all units inactive and live disabled; no automatic service stop/start. Current W02 source candidate remains unaccepted until full follow-on CI and U1 target evidence.

### 2026-12-29 — CI496 final independent acceptance / V2-W02 baseline freeze

Owner explicitly requests the official W02 offline acceptance record
and baseline freeze on existing draft PR #43. This is a governance
append only; no product correction, Scope Lock change, merge, release,
VPS change or actual credential/provider operation authorized.

Frozen tested implementation:
- Branch: dev/ytr-youtube-url-p0-v2, PR #43 (draft, unmerged).
- Candidate commit: 717208b9ae189e40749a9dd058bc0797d73b4230.
- Candidate tree: f2b3d989b31b8dea359fc1b9f8b77f29465f77f7.
- Main/base: dfdbc81df5eb59dc77485b8fd49488bbb9be477c.
- CI496 run 52486760183, attempt 1, COMPLETED/SUCCESS.
- Actual PR CI checkout: 0b09654d6cb3181ef3c8c943d20a409f070ef86a.
  Its parents are the above Main and candidate; its tree equals the
  tested candidate tree exactly. Tested implementation pin is not
  replaced by the subsequent documentation-only commit.

Independent final review of all three raw job logs, final run/job/step
metadata, test declarations and platform skip reasons:
- Windows Python 3.12 job 162374905527: 1044 total, 1020 passed,
  24 skipped, 0 failures, 0 errors; 1067.967 seconds.
- Ubuntu Python 3.12 job 162374905443: 1044 total, 1034 passed,
  10 skipped, 0 failures, 0 errors; 230.939 seconds.
- Combined platform executions: 2088 total, 2054 passed, 34 skipped,
  0 failures/errors. These are executions, not unique test cases.
- Chromium browser 5/5 each. Phase 5E 16/16 and Phase 5F 7/7 each,
  zero failed scenarios. WP4/WP5 and Phase 5D 12x3 synthetic stress,
  FFmpeg encoder checks, JS parse and Python compile succeeded.
- Public audit job 162374756422: 247 tracked files, 0 violations.
  PR31-only locked-scope enforcement step skipped, not credited as
  a pass. Platform-specific dependency setup skips expected.

W02 new test file tests/test_web_url_lifecycle.py: 15 distinct
test functions. Ubuntu 15/15 pass; Windows 3 pass, 12 deliberate
Linux-only skips. Prior YouTubeAuthCandidateTests: Ubuntu 7/7,
Windows 5 pass, 2 Linux-only skips. Windows total 24 skips:
1 inherited Unix socket, 2 prior authentication, 9 service-owned
media retention, 7 new credential lifecycle, 4 new owner-cookie
acquisition, 1 new Index permission. Ubuntu total 10 skips:
Windows native APIs/file handle. Verified individual skip messages;
no regression failure was observed in the executed tests.

New W02 evidence (synthetic only):
- Credential lifecycle: seven tests cover registration, rotation,
  revocation, invalid rotation preservation, no-clobber/permissions,
  symlink/hardlink refusal, invalid-content revocation, exceptional
  temporary-jar cleanup and stopped-service admission (the seven
  test functions collectively cover these conditions).
- Authenticated download: four tests run real acquisition control
  paths with synthetic credentials and a local child in place of
  the yt-dlp network downloader; actual local FFmpeg fixture/receipt,
  sanitized auth failure and no replay, missing credential before
  download, timeout/intent preservation. All pass on Linux.
- Combined preparation stage boundary: one test distinguishes source
  verification from chunk preparation failure.
- Three preparation-error tests: allowlisted CLI error propagation,
  Linux Index permission predicates, Worker safe error persistence
  and no approval/retry. The three cross-platform W02 tests execute
  on both platforms. Actual target systemd/Worker integration is
  not established by these tests.

Acceptance original compact JSON from job logs, independently
recomputed SHA-256 (no appended LF):
Windows:
6c6b93c994f940c55824aaf5dd932685a563bb6c4f8c13aa11ec530f3c976296
Ubuntu:
69cad82d99f83a8fa12c2d5983fa4c345391073e059f4a5cfbffb6673d719d80
Both match the logged digests. Run ID, attempt, candidate head and
checkout SHA match; unit counts and required_platform_evidence_complete
=true match. Windows nine required native/synthetic checks true
(anonymous pipe, bounded parent handles, disposable production
ledger, job attribute failure, job lifecycle, journal process kill,
native faults, native journal, native success); Ubuntu required
journal process kill true. Model requests 0, live authorization
false, actual transport BLOCKED, release HOLD, RELEASE_READY false.
No separately uploaded artifacts; evidence is the CI log JSON and
associated final metadata. The embedded offline_scope_exit
PENDING_EXACT_FULL_CI and FULL_WORKFLOW_CONCLUSION VERIFY_EXTERNALLY
are preserved verbatim; final workflow outcome independently
verified after all jobs completed. No rewriting of raw evidence.

Disposition: V2_W02_OFFLINE_ACCEPTED_BOUNDED.
All observed CI regression failures/errors = 0. No corrective product
changes required or made by the final review. Freeze the exact
CI496 tested implementation commit/tree for future W03 planning;
documentation-only follow-up does not constitute a new tested code
revision. If a new docs-only CI is triggered, its result is separate
and is not assumed successful. No code edits to the frozen candidate
without a newly authorized scope or a demonstrated defect.

Boundaries remain: U1 target-specific evidence is still outstanding
(actual systemd LoadCredential, Worker UID/GID and mount-namespace
Index readability/non-writability, process termination and stale
credential cleanup). Offline acceptance is not complete U1 target
acceptance, U2 deployment authorization or U3 actual URL acceptance.
No real credential enrollment/rotation/revocation, provider lookup,
video download, AGY/OCR/ASR, usage query, new slot, old job replay,
service change, Main merge or release performed or authorized here.
Actual YouTube URL access and direct Source acquisition remain
UNVERIFIED; URL is still mandatory P0 and MP4 only supplemental.
W08 terminal FAILED_BOUNDED_NO_AGY_CONSUMPTION remains immutable;
old CI462 APP/Engine/Worker and CI479 Web remain last recorded
runtime pins, not reverified on target in this review. Preserve
historical evidence, failed Job, slot and execution markers; no
transfer of unconsumed AGY allowance. W03 READY_FOR_PLANNING only,
separate operational approval required. Release HOLD.

V2_W02_OFFLINE_ACCEPTED_BOUNDED;
V2_W02_TESTED_IMPLEMENTATION_FROZEN_CI496;
V2_W03_READY_FOR_PLANNING_NOT_AUTHORIZED;
URL_P0_ACTUAL_ACQUISITION_UNVERIFIED;
MAIN_MERGE_PROHIBITED;
RELEASE_HOLD.

### 2026-12-29 — W03-A target read-only acceptance and W03-B/C authorization

Owner approved YTR-V2-W03-PRESERVED-RUNTIME-TRANSITION-V1.
CI496 tested implementation remains 717208b9ae189e40749a9dd058bc0797d73b4230,
tree f2b3d989b31b8dea359fc1b9f8b77f29465f77f7. No Main merge.
W03-A delivery branch ops/w07-readonly-diagnostic-v1:
V1 commit c726323616c370aaa79c67349aeb6bcb2507e1f6, tree
47db820b47aff444103a3c0831cf864c6a6ccf0b, source SHA-256
6c4912230b0851e60dd71afefc5852afbee6e0f2f8e843f1ef15a762e304ae73.
Actual V1 report 38544 bytes, SHA-256
2820be3a0f6bdf9273005a8f5133473cbd95e34d2fc0425a08c85768bfda4c48,
exit2, 15/17 readiness, 5/5 preservation. Worker probe failed.
Unprivileged child dereferenced /proc/1/ns/net after UID drop,
which can fail EACCES (reproduced locally; exact target V1 stderr
not available). V1 also used truthiness of formatted LoadCredential
property, resulting in false registration indication. Web expected
display compared CI479 against CI462. Corrected only diagnostic:
privileged isolated net inode binding passed to child, typed D-Bus
a(ss) counts for LoadCredential/LoadCredentialEncrypted, correct
Web pin display, bounded error hints. No permission weakening.
V2 commit 7afaccb2f79860421ad23fa462bc86b63cc56ffa, tree
f5d716179257d21f5a234bb488494221637d42e0, SHA-256
3261f98a2b3de2996bcfa0b58e0dff12c2634533922b403eb2597c8e06016406.
Shared base SHA-256 101f3b70a19448b8e7329c874bfc6ed7fd2291e088fe1a99df2970e1455a9b04.
V2 actual target 2026-12-29T12:46:48.804045Z, exit0,
W03_A_COLLECTED_REVIEW_REQUIRED. Returned JSON independently
reconstructed 39181 bytes, SHA-256
5a78d24dbc15eaae1e36f75f9ccdda6420102d8d0dceaace368c30bc5e885f6c.
17/17 checks, 5/5 stability, errors0. DB, ledger, protected and
process snapshots equal before/after; all 11 historical reports MATCH.
APP/Engine CI462, Web CI479 clean, prior installation binding intact.
Worker PID14651, same invocation, no restarts, no observed provider
children, OOM counters0. UID/GID and supplementary groups match;
linked Index root:ytr 0640, single regular link, readable not writable,
SHA-256 768c207961f86a0fceed51dfbf101c70d618133649a71d2a0348fb005c131e94;
HEAD/tree/status all rc0. systemd255, LoadCredential and encrypted
reference counts both0; actual delivery untested. No credential dir.
DB logical digest e46fb64b0d6dd1054dec6eb4b5234bccbf6200ab39e4ae37e3ef619581cdd038,
file SHA-256 cb886a0ff8ebf73ad3b3835e3d7c4d8b157753ce3761b25c604c1adc6b36fa32.
Counts jobs2 approvals0 usage8 events10 artifacts1, blocked slot
attempts/frames0, active/unknown/hold0, FK0 quick_check true.
Ledger SHA-256 343fc2a9dc83ef900a719eb18e468da56069c8bf3d52230fe8f13e9f6dd12148.
Research inventory 167 entries, 208706330 bytes, digest
fd52e0b0ad7f0ca597ea77711c903fa743ca5b8ba1914d80cd8929cfc5a4b3f9;
acceptance inventory 10 entries 7700 bytes, digest
35ef24290d310f1617f2ad32d7e4970f6277cd556c717c69aff3175dad4ca060.
Historical ZIP 103890957 bytes, 156 artifacts/126 PNG, registered
hashes and DB binding match. No raw evidence or credential published.
Ubuntu24.04 x86_64, CPU2, RAM1691455488 available1207599104,
swap4294963200 free4235411456, disk29814259712, cgroup v2.
Python3.12.3 both, engine yt-dlp2026.12.12 EJS0.9.0 PyAV17.1.0
Pillow12.3.0, web FastAPI0.128.2 Uvicorn0.48.0 Jinja2 3.1.6,
pip check both pass, Deno2.9.10, FFmpeg6.1.1-3ubuntu5 libx264/AAC/PNG,
AGY1.6.4 recorded binary verified without execution. No demonstrated
dependency upgrade requirement. Inventory is not provider compatibility.
Actual live_enabled remains true on old runtime; no new operation
authorized. No actual Credential delivery, active firewall rules,
TLS private-key content or provider billing verification. Preserve
old W08 terminal FAILED_BOUNDED_NO_AGY_CONSUMPTION; no slot replay.
W03-A final V2_W03_A_READONLY_ACCEPTED_BOUNDED.
Owner authorizes W03-B/C launcher development and offline verification
only. Prepare independent pinned CI496 staging, reuse existing venvs,
test synthetic credential delivery/cleanup, local fixture acquisition,
chunk/plan and temporary DB under isolated target transient units.
No actual target execution in this task; existing services, data,
credentials, provider calls, Main and release unchanged. Actual
staging and temporary synthetic systemd units require distinct owner
approval; D/E/F transition still prohibited. Release HOLD.

#### W03-B/C staging and synthetic launcher development
Delivery commit 3654bd2d1f5fe7c9e9053ee76ea43951aab8022b, tree
b7e0d98b61c025fad9345689572d1fc646f64e47, parent W03-A V2 delivery.
Only new scripts/ytr-v2-w03-bc-v1.py in ops branch, 18634 bytes,
blob 19f901a6f42c3cfa6612de07a74c68e5872d8d17, SHA-256
073c6f9a2666bd7d244e6e7c498e48720644a6e8878f81f229b4fda1b43e6362.
API and Raw byte/hash parity verified for BC, A V2 and shared base.
Future target invocation explicitly --stage-synthetic-only, bound
to the accepted W03-A report digest and full fresh A pre/post parity.
Stage at new /srv/ytr/v2-staging/ci496-<unique id>, fetch only exact
CI496 source from GitHub, detached APP and linked Engine, root-owned
index 0640 with ytr group. No installation replacement, package update
or root-owned historical source modification. Preserve staged sources
and synthetic results for review; synthetic original credential
removed on normal launcher cleanup. Only unique disposable transient
units, engine/web Python separated, PrivateNetwork, AF_UNIX-only,
PrivateTmp, ProtectSystem strict, production paths inaccessible,
separate writable synthetic work directory, MemoryMax512M TasksMax64,
runtime cap300s/unit. AGY path check uses inert fixture stub, not AGY.
Synthetic credential actual LoadCredential delivery, readonly original,
normal and exceptional jar cleanup, separate forced SIGKILL cleanup
probe. Local FFmpeg 2s fixture substitutes one local child for yt-dlp
inside actual acquisition branch; receipt fields generated by frozen
product are synthetic and must never count as network/URL acceptance.
Source, chunk/prompt envelope, three frozen failure-path tests, actual
Engine.pin/plan, ownership and temporary Store/Worker approval fence
are target tests; no provider or actual AGY/usage call. Return bounded
report and preserved pre/post evidence, no raw credential output.
Offline executed: Python compile, snapshot Bash syntax, accepted
report+digest, DB drift and unit drift rejection, partial/wrong digest
rejection, exclusive result mode, transient unit scope, actual local
Git linked worktree + dirty rejection (local fixture instead of remote
fetch), unit termination status mocked, no stop of inactive unit mocked,
actual FFmpeg fixture. Eleven groups PASS. Container lacks active
systemd, PyAV and unshare privilege; no integrated target unit, actual
credential delivery, kill cleanup, full product media/DB test or
target GitHub fetch executed here. CI496 product remains frozen.
W03_BC_LAUNCHER_IMPLEMENTED_OFFLINE_BOUNDED;
W03_BC_TARGET_EXECUTION_NOT_AUTHORIZED;
W03_D_E_F_HOLD; RELEASE_HOLD.

#### W03-B/C first target execution and bounded initial failure investigation

2026-12-29 UTC. Owner had authorized independent CI496 staging and
synthetic credential/media transient units only, not transition.
Returned first target report: ytr_v2_w03_bc_v1, STAGING_SYNTHETIC_ONLY,
W03_BC_BLOCKED_REVIEW_REQUIRED, exit 2. Preflight, staging and
preserved checks true; phase engine, parent ValueError COMMAND_FAILED.
Engine did not complete; Web, Kill and final staging checks not run.
No provider requests, actual video downloads, AGY, Usage queries or
real credentials; transition_authorized=false. Existing production
remains the old W08 runtime, live_enabled=true; no new submissions,
approval, cancellation or Usage Refresh during investigation.

Evidence (bytes, SHA-256; four reported independent digest matches):
- W03-BC 20261229T133143Z-70ac957d8249, 995,
  b17d8e3167de98153dc0b2027378df04c861af6493a5f10b4dc04e93a6b14ae5.
- A preflight 20261229T133143_545973Z, 39181,
  3dd11efd39626844e705ac90b573fadc44a3a7031ece07df81278da4426e10f1.
- A postflight 20261229T133150_438441Z, 39182,
  6531e23efd45945f8e7e40ac76b3d55da56f5cfd25948a4fbf6e01eeebc0acac.
- Accepted A V2 20261229T124648Z, 39181,
  5a78d24dbc15eaae1e36f75f9ccdda6420102d8d0dceaace368c30bc5e885f6c.
Returned follow-up ytr_w03_bc_failure_diagnostic_v1:
evidence 4/4; protected parity 11/11 (protected, DB, ledger, exports,
APP, Engine, Web, installation, dependencies, Worker probe, systemd
support); production unit parity 5/5 (web service, socket, worker,
Caddy, fail2ban). Existing independent CI496 staging
/srv/ytr/v2-staging/ci496-70ac957d8249: original probe digest matched,
both APP/Engine HEAD and Tree matched and clean, synthetic credential
absent. Work directory exists; local/source/archives, fixture MP4,
synthetic job, temporary DB and kill-ready absent. All acquisition,
receipt, source, manual job, chunk and media counts zero. Prior three
test units inactive/not-found; Result=success on collected unit is
not historical success. Engine journal 3 messages, process_exit,
status=2/INVALIDARGUMENT only. Follow-up diagnostic unit starts/stops,
provider requests and production writes zero. These are owner-returned
target evidence summaries, not a new VPS execution or a raw report
published to GitHub.

Source investigation: exact delivery V1 file API/Raw parity (18634
bytes, blob 19f901a6f42c3cfa6612de07a74c68e5872d8d17). unit_args
supplies engine Python -I -B probe.py --child engine <staging-root>.
Four argv elements including script match the explicit child branch;
no argparse in the launcher. V1 catches any ordinary child exception,
prints only the exception class and exits 2; parent run discards
captured stderr and replaces nonzero return with COMMAND_FAILED.
Thus 2/INVALIDARGUMENT is not proof of bad argv or a product defect.
The first data creation is at V1 line 168; initial child starts at
line 133. Root/UID, restricted socket, inaccessible paths, audit hook,
frozen product imports, LoadCredential read/readonly check, Config,
PyAV/Pillow and av_product imports precede that boundary.
Root cause remains UNCONFIRMED; no evidence warrants FFmpeg, PyAV,
yt-dlp, receipt, product code or dependency change. Prior failed
stderr was not retained; prior chat evidence confirms no further
exception detail. Do not rerun whole V1 or recreate staging.

Minimal diagnostic correction, ops branch only:
scripts/ytr-v2-w03-init-diagnostic-v1.py, delivery commit
408028e1a3948ae71f619390fb3373c6335235c8, tree
656be1487998b96f76ea48ae9b5366ef21d9423b, parent
3654bd2d1f5fe7c9e9053ee76ea43951aab8022b, 13014 bytes,
blob 075e14fec9e961ec624fc0974c8c0d2292bfc4e7, SHA-256
fd84ffc3ea36a57053918b4b938fd3d70fbd0e4ff2d926e033670c7ba3c55022.
Local tested Git blob, API blob and Raw bytes matched; ops comparison
adds only this file. Reuse original pinned probe and its exact unit
arguments/sandbox, verify old reports/digests, both Git pins and
clean status, work layout, previous units inactive and no residual
synthetic credential; repeat accepted read-only A pre/post parity.
Use new random transient Engine name, new independent probe file and
exclusive synthetic credential; no staging refetch or overwrite.
Compile only the V1 child prefix preceding line 168, replacing the
first data write and all following statements with a deliberate
boundary exception; trace source line and fixed phase labels.
Preserve real systemd-run return code, entry marker, allowlisted
exception/code/module/errno and stderr categories, observed journal
exit statuses and after-wait unit state without raw stderr or
credential data. Remove only the created synthetic credential,
clean up only the new transient unit, retain original evidence.
No fixture generation, acquisition, Chunk, Web or Kill test, no
production unit change, real provider or AGY. A boundary-reached
result is diagnostic only, not W03-C acceptance and not proof
of the historical cause if the failure does not reproduce.

Offline executed: Python compilation; six unittest methods PASS
with copied exact initial child prefix and local/mocked fixtures:
normal boundary with no mkdir, credential error, missing av import,
invalid root; exact child argv replacement, nonzero return and
stderr allowlisting, collected unit state; exclusive creation and
digest/no-clobber; error allowlist and exit status; existing-stage
preconditions with mocked V1 tree verification, residue and active
unit rejection; invalid CLI argument return 2. Actual VPS systemd
and PyAV unavailable locally, no target Unit started. Direct Raw
network in local container unavailable; GitHub connector Raw/API
content equality and local Git blob match verified instead.
New initial-only target execution requires bounded owner approval.
Full synthetic resume helper and product changes only after confirmed
cause and appropriate offline regression. Preserve existing CI496
implementation and prior failure reports. CI499 GitHub status
completed/success; public audit and Windows/Ubuntu jobs successful,
individual Acceptance artifacts not independently rehashed here.
W03_B_STAGING_INTEGRITY_PASS; W03_C_BLOCKED_REVIEW_REQUIRED;
W03_INIT_DIAGNOSTIC_OFFLINE_BOUNDED; ROOT_CAUSE_UNCONFIRMED;
W03_D_E_F_HOLD; W04_HOLD; MAIN_MERGE_PROHIBITED; RELEASE_HOLD.

#### W03-C initial failure reproduced: service credential reader

2026-12-29 14:17 UTC, owner-returned actual initial-only diagnostic:
ytr-v2-w03-init-20261229T141721Z-a99635fe9898.json, 1596 bytes,
SHA-256 7fb47c93580e97a3690068e7f9bc0e86353c3fc25688d8c8554fa5968c58d8d0.
Independently reconstructed returned JSON with final newline and
recomputed matching SHA-256; VPS file itself not remotely retrieved.
A preflight 20261229T141722_091859Z,
753ac3699bb6c63f08d4f6a2426ad307513bcb99500a317e41d41bf43688e008;
A postflight 20261229T141728_672844Z,
a04c19685a642da2703009d31a60e4aabacccf71c919857463a1e25027815e6e.
These two SHA-256 values are reported, not independently rehashed.
Source integrity and syntax PASS, accepted A parity preserved=true,
errors=[], existing CI496 staging reused, new unit created and
inactive after return, entry_marker=true, child_entered=true.
Returncode 2 and journal 2/INVALIDARGUMENT reproduced. Failure at
V1 line 158, CREDENTIAL_READ, YouTubeInputError
YOUTUBE_AUTH_CREDENTIAL_INVALID; boundary_reached=false.
This isolates the reproduced failure to read_service_credential();
not malformed launcher argv, initial product import, FFmpeg, PyAV
or acquisition. No provider requests, AGY, production writes or
transition. W03-C full synthetic acceptance remains blocked.

Pinned av_acquire.py reader rejects nonregular file, link count !=1,
owner not root/service, st_mode & 0077, invalid size, changed length
or invalid cookie syntax with the same public error code. A mere
code/outer line cannot identify which predicate failed.
Strong compatibility hypothesis: systemd 254+ may grant credential
access using a named-user POSIX ACL; stat reports 0440 due to ACL
mask even when owning group/other have no actual access. See upstream
https://github.com/systemd/systemd/issues/29435 and
https://systemd.io/CREDENTIALS/. Independently reproduced locally on
Linux by setting a real ACL on a root-owned synthetic file and
reading from a nonprivileged UID: mode 0440, allowed named UID read,
no write, other reader metadata predicates satisfied, original
0077 predicate rejects. This proves a compatibility defect for this
ACL layout, not the actual target file layout. Target mode/ACL and
format remain unobserved; do not weaken permission checks blindly.
Do not change source credential 0600 or temporary jar 0600, systemd
configuration, filesystem permissions or CI496 product before
target predicate evidence and approved minimal fix.

New ops-only credential predicate diagnostic:
scripts/ytr-v2-w03-credential-diagnostic-v1.py
commit 668736e38cf438d0c26db9ccef62999bf895981b,
tree 2f3bc4d765e72e05eb772afcdfaab5e53301327d,
parent 408028e1a3948ae71f619390fb3373c6335235c8,
blob 7f0f2bc0d5a3a59c7ea4efae1666eab02f5e4041,
16326 bytes, SHA-256
af4987ee3db4951b3aedb2fafaa5ad01a197f91fc5588b4cfd518491c1181c44.
API/Raw text equality and independently computed local Git blob
match; only one new ops file. Reuse initial-only sandbox/prefix,
verify prior seven report digests, original staging, all previous
test units inactive and fresh A pre/post parity. New unique Engine
unit, exact same synthetic credential, no data/media creation,
no Web/Kill. Trace only pinned reader frame; capture same open FD
metadata, ACL entries (named user identity classified only),
readonly mount, effective read/write access, each original
predicate, positional read length, synthetic byte match and frozen
format validator outcome; record internal exception line. No raw
credential, raw ACL bytes or real identifiers returned. Original
reader unchanged and still decides pass/fail. Additional read
uses pread and does not move original file offset.
Offline Python compilation and eight unittest methods PASS:
six previous initial diagnostic cases plus actual kernel POSIX
ACL with dropped UID, and copied pinned reader trace failure
0440/success 0400 with mocked surrounding imports/sandbox and
fixture format validator. No actual target systemd or PyAV run.
Require separately authorized one synthetic predicate-only unit;
no full W03-C resume, real credential handling, production change,
or provider. CI500 last observed in progress.
W03_C_FAILURE_REPRODUCED_CREDENTIAL_READ;
TARGET_REJECTED_PREDICATE_UNCONFIRMED;
ACL_COMPATIBILITY_DEFECT_REPRODUCED_LOCAL;
W03_CREDENTIAL_DIAGNOSTIC_OFFLINE_BOUNDED;
W03_D_E_F_HOLD; W04_HOLD; MAIN_MERGE_PROHIBITED; RELEASE_HOLD.

#### W03-C: actual systemd ACL predicate confirmed; minimal candidate correction

Owner-returned 2026-12-29 14:28 UTC credential-predicate report
ytr-v2-w03-credential-20261229T142831Z-e8d9e4f0e107.json,
2757 bytes, SHA-256
34ae076a38870c4876af5ea68eba48dcae165503f1a1dd25359411c90dcfd73c.
Exact reconstruction of returned JSON (including final newline)
independently matched; raw VPS file not retrieved remotely.
Reported A preflight 20261229T142831_746620Z SHA-256
4273e6da9b6fa7b07177759eb1d952c2af86c108df4c1a89e37a31c94c752121;
A postflight 20261229T142838_407581Z SHA-256
b4554a51bdd856963cf298c944cdb122638fa72bcfcdeb16d1ea52731c6696a9.
These two digests not independently rehashed. Existing staging
ci496-70ac957d8249 preserved=true, errors=[], unique Engine unit
created and inactive; no provider, AGY, production writes or
transition. No media, Web or Kill test; command exit 2 and Journal
2/INVALIDARGUMENT. Child line 158, product exception line 76,
YOUTUBE_AUTH_CREDENTIAL_INVALID. Credential observation: root-owned
regular file, mode 0440, nlink 1, 79 bytes, readonly mount, service
read true/write false. ACL owner r, named service UID r, owning
group none, mask r, other none. All eight reported predicates true
except mode_no_group_other. The synthetic bytes and frozen cookie
validator agree. Target evidence confirms the POSIX ACL mask causes
the original st_mode & 0077 rejection. Not a systemd delivery fault,
credential content fault, or FFmpeg/AV/dependency defect.

Minimal correction on existing PR43 (not on Main): only
ytresearch/av_acquire.py and existing tests/test_web_url_lifecycle.py
plus this governance record. Legacy owner-only predicate unchanged;
for group/other mode bits, accept only exact root-owned 0440 with
nonroot service UID, readonly mount on same open FD, exact Linux
POSIX access ACL v2 (owner r, this UID r, group none, mask r, other
none), no additional entries. Missing, malformed or unreadable ACL,
writable mount, broader permissions, different UID or owner fail
closed. Other reader predicates, O_NOFOLLOW, size/length and cookie
format unchanged. Source credential and ephemeral jar 0600 contract
unchanged; no chmod, systemd config or dependency changes.
Four new Linux unit methods cover legacy 0400/0600, observed ACL,
13 negative ACL/permission subcases and existing metadata/content
guards incl. symlink. Local isolated reader/validator fixture tests
5/5 PASS (four new methods with mocked stat/ACL/mount as applicable,
plus real Linux ACL and dropped UID: actual writable mount rejected,
mocked readonly flag accepted with actual xattr). No full repository
suite executed locally; CI required. New snippets matched local
Git blob hashes before submission. Target actual systemd integration
and full synthetic W03-C acceptance remain unverified.
Preserve CI496 original staging, probe and all evidence; do not
in-place update old worktrees or pretend CI496 is the fixed pin.
After candidate CI independent acceptance, plan bounded new linked
worktrees using existing local Git objects if available, exact new
commit/tree and distinct probe/work directory; no production
switch, no real credential or actual provider/AGY. W03-D/E/F HOLD.
ROOT_CAUSE_CONFIRMED_SYSTEMD_ACL_MASK;
PRODUCT_FIX_CANDIDATE_PENDING_CI_AND_TARGET; RELEASE_HOLD.

#### W03-C: CI502 independent acceptance and corrected implementation freeze

Owner requests formal recording and freeze of the independently
verified ACL correction; scope remains existing PR43 only.
CI502 run 52542581517, pull_request, attempt 1, completed/success
2026-12-29 14:55:42 UTC (created 14:34:33 UTC).
https://github.com/mozzibara/youtube-ai-research/actions/runs/52542581517

Freeze exact corrected implementation:
- Candidate commit 73088adbd209d3356d87283a6afc6712c12e55d6.
- Candidate tree ff0160c16be56b604d5724f28b903c27e1c98966.
- Actual CI checkout 4cbc80f756f3ecdaef486f7b816f0d8e1efef946,
  same tree; parents Main dfdbc81df5eb59dc77485b8fd49488bbb9be477c
  and exact candidate above. GitHub Git commit data and job logs
  independently confirm identity; not a Main merge.
- Main unchanged; PR43 open/unmerged; ops delivery head
  668736e38cf438d0c26db9ccef62999bf895981b.
- Corrected av_acquire.py blob 87ff89e82bedc81c34a6a236dff9555228e96675;
  test_web_url_lifecycle.py blob c5f48b732517d815587ed4018db58109090c47cf.
  CI496 preserved; only these two non-document files differ from
  CI496. Scope Lock unchanged. This subsequent documentation commit
  is governance only, not the CI502-tested implementation SHA.

Independent regression review from actual GitHub job logs and job
metadata, not merely overall workflow conclusion:
- Public audit job 162563966995: PUBLIC_SNAPSHOT_PASS files=247
  violations=0. PR31-only scope guard skipped as expected for PR43.
- Windows job 162564100495: 1048 tests, 1020 PASS, 28 skipped,
  0 failures, 0 errors, 1124.326s.
- Ubuntu job 162564100375: 1048 tests, 1038 PASS, 10 skipped,
  0 failures, 0 errors, 195.108s.
- CI496 comparison: both total +4; Windows PASS unchanged, skips
  +4 due solely to Linux-only ServiceCredentialAclTests; Ubuntu
  PASS +4, skips unchanged. All four new ACL test methods passed
  on Ubuntu and were intentionally skipped on Windows. New methods:
  test_exact_readonly_service_acl, test_existing_metadata_and_content_guards,
  test_legacy_owner_only_unchanged, test_reject_broader_or_unverified_acl.
  Existing and new test_web_url_lifecycle: Ubuntu 19 PASS;
  Windows 3 PASS, 16 expected platform skips.
- Both: Chromium browser tests 5/5; FFmpeg/required encoders,
  JS parse and Python compile PASS; WP4 shared ledger PASS,
  WP5 synthetic sequential 12/12 settled (no model request);
  Phase 5E 16/16 PASS, Phase 5F 7/7 PASS.
  Phase 5D 12 workers x 3 rounds, 36 claims, 3 grants, 33 denied,
  3 crash checkpoints, 3 idempotent replays, 3 simulated 429 pauses,
  3 blocked global claims, 3 reconciliations, 6 simulated jobs,
  actual AGY calls 0, violations 0.

Acceptance source is CI_JOB_LOG_STRUCTURAL_EVIDENCE; no uploaded ZIP
artifact exists for CI502. Extract exactly one raw ASCII
WP5_OFFLINE_ACCEPTANCE JSON and its recorded SHA-256 from each job,
recompute SHA-256 independently over the exact serialized bytes
(no newline), and parse for identity, count, checks and live fences.
Windows 21122 bytes, recorded and recomputed equal:
202957a1733f205c3016695f2d9bbc9e394180bda02827b50529b43068abefea.
Ubuntu 2472 bytes, recorded and recomputed equal:
db25a4db13d240e8968e44adb12c4b66eb2089157e43087ac9b6977c365cad24.
Both match candidate head, actual checkout, run ID and attempt;
unit suite totals reconcile with unittest summary. Required platform
evidence complete=true, all 9 Windows checks and sole Linux check
true. Native evidence remains structural/synthetic, not provider
transport verification. model_requests=0, LIVE_EXECUTION_AUTHORIZED
=false, RELEASE_READY=false, provider_usage=UNKNOWN, release=HOLD.
The embedded report's PENDING_EXACT_FULL_CI and VERIFY_EXTERNALLY
fields are intentional; external workflow/public-audit/identity/
hash review performed here, not a claim of live readiness.
CI500/501 cancelled; not accepted as successes.
No new defect found in this bounded independent regression review.
No additional product/test change, CI re-run or target execution
needed to freeze this implementation. Governance follow-up CI,
if triggered, is not yet verified at time of writing.

Formal state:
CI502_OFFLINE_ACCEPTED_BOUNDED; CORRECTED_IMPLEMENTATION_CI502_FROZEN.
W03-A READONLY_ACCEPTED_BOUNDED; W03-B STAGING_INTEGRITY_PASS
(original CI496 staging only); W03-C OFFLINE_FIX_VERIFIED,
TARGET_SYNTHETIC_ACCEPTANCE_PENDING.
Root cause confirmed; no further diagnosis required for the known
ACL mismatch. Keep old CI496 staging, historical failures and all
reports; do not mutate its APP/Engine worktrees. Next separately
scoped work: minimal corrected-pin synthetic resume helper and
offline validation; reuse local Git objects, venvs and dependencies
where safe, distinct corrected linked worktrees/probe/work directory,
exact CI502 commit/tree, preserve original evidence. No target unit
execution authorized by this freeze. After separate actual approval,
verify Engine then Web then Kill and before/after protected parity;
only then consider W03-D/E/F separate transition approval.
No production service/DB/credential changes, no actual YouTube,
video download, AGY, usage, OCR/ASR or research export. Existing
W08 FAILED_BOUNDED_NO_AGY_CONSUMPTION remains terminal; existing
live_enabled=true runtime not physically deactivated; avoid Studio
submissions, approvals, cancellation and usage refresh.
Actual URL acquisition remains mandatory and unverified; synthetic
receipt is not provider evidence. W03-D/E/F HOLD; W04 HOLD;
MAIN_MERGE_PROHIBITED; RELEASE_HOLD.

#### W03-C5: corrected-pin full synthetic resume helper; offline bounded acceptance

Frozen implementation remains CI502 commit
73088adbd209d3356d87283a6afc6712c12e55d6, tree
ff0160c16be56b604d5724f28b903c27e1c98966. Do not use governance
HEAD as the execution pin. Owner requested offline implementation
and validation only, reusing CI496 staging and Git objects;
no actual YouTube or AGY, no production changes or transition.

Ops-only new helper scripts/ytr-v2-w03-bc-resume-v1.py:
commit a82b76c586ba89121cd882a038da839e09f0167a,
tree b0b1ba8910e0b033f48d03cf7e56de078a808dee,
parent 668736e38cf438d0c26db9ccef62999bf895981b,
blob af53704510b50e6c8deab65606dd04ec137be4a6,
11377 bytes, SHA-256
c566436e7bf62bc3d65e3bb20deb0298bc357a3f9e5994389116daf4061a4046.
One added ops file, 214 lines; no existing ops files modified.
GitHub API/Raw content parity and local Git blob independently
matched. Source-only launcher downloads exact pinned helper;
reuse A and W07 diagnostics from previous launcher directory
when hashes match. Bash outer/inner syntax checked; Python compile
PASS. No target launcher invocation in this task.

Reuse exact original CI496 staging ci496-70ac957d8249, probe.py
(V1 SHA-256 073c6f9a2666bd7d244e6e7c498e48720644a6e8878f81f229b4fda1b43e6362),
and probe-init-e8d9e4f0e107.py (credential diagnostic SHA-256
af4987ee3db4951b3aedb2fafaa5ad01a197f91fc5588b4cfd518491c1181c44)
by digest and safe root-owned regular file. Reuse diagnostic old
staging checks; verify ten historical report digests and prior
test units inactive. A pre/post snapshots still use original
accepted CI496 read-only contract; compare production assets,
DB/ledger/export, pins, dependencies, units and worker parity.

Corrected staging ci502-<fresh token> is exclusive and distinct.
Initialize new local Git metadata and point new object's alternates
to original CI496 app/.git/objects. Copy shallow boundary into
new metadata if present; original refs/index/worktree registration
are not changed. Check candidate commit availability locally;
if absent, one exact shallow GitHub source fetch only (no tags,
submodules, auto GC, file/ext transport); no source fetch when
present. Verify exact candidate commit/tree and clean APP and
new linked Engine worktree, Engine index root:ytr 0640, new work
directory ytr 0700. The new staging depends on preserved old object
store; it is not a standalone checkout and must not outlive or
modify that store. Git object reuse does not guarantee reduced
network bytes; no production repo access for fetching. Reuse
installed engine/web interpreters, existing dependencies, new
inert AGY stub and synthetic cookie only.

Generate child-only probe from exact V1 bytes, remove old parent
main, change exactly three anchors (pin, tree, child root pattern),
retain Engine/Web/Kill child body and original sandbox contract.
All four anchors confirmed unique in actual V1 source. Compile
generated probe before target units. Engine/Web marker records
bounded returncode, safe error code/type and child line instead of
discarding diagnostics. Sequential single Engine, Web, Kill units;
Engine checks delivered credential, read-only, cleanup, local
FFmpeg fixture, fake downloader, receipt/chunk and three frozen
failure paths; Web verifies pin/plan/ownership and temporary DB
WAITING_APPROVAL, attempts/frames 0; Kill reuses exact owned unit
SIGKILL/private jar cleanup. No network address families beyond
AF_UNIX, private network, inaccessible production paths, strict
filesystem, existing audit and resource bounds, no actual provider.
Abort on first failure, no automatic retry; stop only new units,
remove only own matching synthetic credential, reverify original
and corrected trees and A parity. Preserve synthetic results,
old failures and all evidence; seven checks required for collected
review status, not an automatic operational acceptance.

Offline tests: 10/10 PASS. Actual local shallow Git fixtures:
candidate present/no fetch, candidate absent/exact fetch via local
file fixture (explicit test-only transport override), wrong tree
rejected before Engine creation; compare old file hashes/modes/owner
before/after. Five contract methods: child-only probe generation
using small V1-shaped fixture, scope and digest rejection, result
validation, marker parse and old verification delegation. Two
mocked parent orchestration methods: successful ordered stages
and Engine failure preventing Web/Kill, both credential removal and
pre/post parity invocation. Initial orchestration fixture lacked
mock SHA string; corrected test fixture only and reran both PASS.
Local Git and Python runtime used, not actual target systemd;
PyAV and yt-dlp not installed in this test environment. No full
target child/FFmpeg/credential integration performed. Existing
V1 Kill contract reused, actual private tmp cleanup remains target
evidence. No claim all future target integration failures resolved.

W03-C5 SYNTHETIC_RESUME_HELPER_OFFLINE_ACCEPTED_BOUNDED.
W03-C6 TARGET_SYNTHETIC_ACCEPTANCE_PENDING; separate owner approval
required for one invocation --resume-ci502-synthetic-only, one
bounded GitHub source fetch if needed, sequential synthetic units
only. Return RESULT, SHA256, JSON, LAUNCHER_EXIT; do not retry
automatically. CI502 remains frozen; CI503 not independently
accepted by this task. W03-D/E/F and W04 HOLD; no production
transition, Main merge, release, actual YouTube/download/AGY,
Usage/OCR/ASR or research export. Existing W08 history remains
terminal and runtime live_enabled=true unchanged.

#### W03-C6: CI502 actual VPS full synthetic bounded acceptance

Owner returned successful actual execution of W03-C resume V1,
2026-12-29 15:23:51 UTC (2026-12-30 00:23:51 KST).
Launcher /tmp/ytr-v2-w03-resume.Wc6qwJYs, source integrity and
syntax PASS, A and W07 reused, LAUNCHER_EXIT=0.
Result /tmp/ytr-v2-w03-resume-20261229T152351Z-1cd4f0f8832d.json,
2263 bytes, SHA-256
8b22c8c88e70d34e553c5dcf5d53435c8239934ffd85ce077a42e05702df0a7a.
Independently reconstructed exact returned JSON (indent=2,
ensure_ascii, final newline) and recomputed matching SHA-256.
Schema/scope/7 checks/zero counters/child return and result contract
reviewed. Owner-returned evidence, not direct VPS file retrieval.
Independently retrieved exact frozen V1 and resume helper from
ops commit a82b76c586ba89121cd882a038da839e09f0167a, rehashed
both sources (matching recorded SHA-256), regenerated child probe
by removing parent main and replacing the three unique anchors
and appending the exact CHILD_TAIL. Expected probe 16066 bytes,
SHA-256 1f6d65175e82727c92bbcb66f5d81fa08a6606d4bc592543933e1c83c01ba7a9
matches actual reported probe digest. No target execution repeated.

Implementation commit 73088adbd209d3356d87283a6afc6712c12e55d6,
tree ff0160c16be56b604d5724f28b903c27e1c98966, CI502 frozen.
Original /srv/ytr/v2-staging/ci496-70ac957d8249 retained.
Corrected /srv/ytr/v2-staging/ci502-1cd4f0f8832d.
old_objects_alternate=true, candidate_present_locally=false,
github_fetch_performed=true (one fixed source fetch contract),
app_engine_verified=true, index_mode=0640.
Original object store remains a dependency; do not delete/prune it.
No claim of measured network byte savings.
All seven checks true: preflight, staging, engine, web, kill,
staging_final, preserved. errors=[].
New units ytr-w03bc-1cd4f0f8832d-{engine,web,kill}.service only.

Engine returncode 0, entered=true: real target systemd synthetic
credential delivered/read-only, normal and exception jar cleanup,
receipt/chunk true; local synthetic 2000 ms, media 30138 bytes
(<14800000 cap), wire upper 57033 bytes (<20000000 cap);
synthetic_network_downloader_replaced=true, frozen failure path
tests 3/3 passed. Prior ACL mask incompatibility no longer blocks
credential read in actual sandbox. This is actual synthetic
integration evidence, not real YouTube auth or provider access.
Web returncode 0, entered=true: pin, plan, ownership and temporary
DB WAITING_APPROVAL all true; attempts=0, frames=0.
Kill forced_sigkill=true, private_jar_absent_after=true,
unit_inactive=true. Owned synthetic unit only. Parent cleanup
and final original/corrected tree checks passed per report.

Reported A preflight /tmp/ytr-v2-w03-a-20261229T152351_934038Z.json
733fdfa7ed774278088dfc92825c24435e01f405d74eaec0a701174ae8fa855a;
postflight /tmp/ytr-v2-w03-a-20261229T152402_742081Z.json
c04a7c3913290ed32384de585fcf4c1b68b862cbdb0b8dd9d0146b380f94ca8f.
Raw A files not independently retrieved or rehashed in this review;
preserved=true and errors=[] are helper-reported A parity and
old staging/evidence checks, not independent remote inspection.
provider_requests=actual_video_downloads=agy_executions=
usage_queries=real_credentials=0, transition_authorized=false.
Bounded acceptance of owner-returned actual synthetic result:
W03_B_CORRECTED_STAGING_ACCEPTED_BOUNDED;
W03_C_TARGET_SYNTHETIC_ACCEPTED_BOUNDED;
ROOT_CAUSE_SYSTEMD_ACL_FIXED_TARGET_SYNTHETIC.
No new defect reported or identified within this evidence. No retry
or additional product/test edits. Preserve both staging directories
and all historical W08/W03 reports. CI502 implementation stays
frozen; governance updates are documentation only. CI504 last
observed in progress, not independently accepted.

W03-D/E/F still HOLD pending separate approved transition plan
and fresh actual read-only state checks. W08 terminal
FAILED_BOUNDED_NO_AGY_CONSUMPTION unchanged; physical production
live_enabled=true remains unmodified. Do not submit, approve,
cancel or refresh Usage through current Studio. No production
switch, service stop, config/DB/ledger mutation, credential
registration, actual URL acquisition, provider/AGY, OCR/ASR,
research export, Main merge or release authorized by this record.
Actual mandatory YouTube URL acquisition remains unverified;
synthetic media/receipt/plan not interchangeable with provider
evidence. W04 HOLD; MAIN_MERGE_PROHIBITED; RELEASE_HOLD.

#### W03-D/E/F integrated transition plan (design freeze, not execution approval)

YTR-W03-DEF-INTEGRATED-TRANSITION-V1 refines remaining U2 under
YTR-V2-W03-PRESERVED-RUNTIME-TRANSITION-V1. Owner requests complete
remaining-work review and minimal integrated plan, not implementation,
actual transition, credential operation, provider/AGY or Main merge.
Target V2_W03_TARGET_OFFLINE_ACCEPTED_LIVE_OFF; W03-D/E/F remain HOLD
until separate scoped execution authorization and helper validation.
CI502 implementation 73088adbd209d3356d87283a6afc6712c12e55d6,
tree ff0160c16be56b604d5724f28b903c27e1c98966, frozen.
Original CI496 staging and accepted CI502 staging
/srv/ytr/v2-staging/ci502-1cd4f0f8832d remain intact.
Existing production last observed CI462 APP/Engine/Worker,
CI479 Web override; W08 FAILED_BOUNDED_NO_AGY_CONSUMPTION terminal,
live_enabled=true not physically disabled.

Source review at exact CI502: AGENTS, FINAL_SCOPE U0-U4/W01-W08,
DEVELOPMENT, admin install/verify/activate/accept/backup/auth,
config, app/db/worker/engine, Caddy template, units, A/C diagnostics.
All four tracked systemd units, both dependency requirements and
Caddy template byte-identical between CI462 and CI502 (Git blobs).
SCHEMA literal identical in CI462, CI479, CI502; no DB migration.
Actual installed files still require target check. Admin hardcodes
/srv/ytr/app, /srv/ytr/engine and /srv/ytr/acceptance; verifies its
own source, installation pin/tree, config and exact linked index.
Existing CI479 90-w07-web-source.conf overrides Web cwd and guard;
archive exact known drop-in after checking digest and effective
unit properties, remove from active service path only on approval.
Keep CI479 checkout and W07 control/attempt/guard evidence.
No reinstall, git pull/reset, dependency update, recursive chmod,
re-run old W03-C or actual provider tests.

Critical gaps identified by source, not a new observed target defect:
(1) install requires fresh paths and CI pin on Main; inappropriate
for existing runtime and frozen unmerged candidate.
(2) verify invokes quota twice, Store.submit and possibly Worker.once,
writes preflight and restarts Web; forbidden here.
(3) accept requires successful attempt/frame/export/usage and writes
operation.json; cannot close failed W08. backup stops ingress and
archives all data; no need to run it solely for a minimal transition.
(4) activate reads exact preflight, rejects existing activation.json,
queries quota and enables Worker; old preflight/slot cannot transfer.
(5) app.py submit and cancel have no cfg.require_live guard; live-off
blocks approve/usage refresh and Worker, but not all DB mutation.
UI disable alone insufficient. Plan temporary method fence at existing
Caddy ingress (GET/HEAD only, deny all other methods before proxy);
no product patch, preserve original Caddyfile bytes privately,
auth/hash, proxy header secret, TLS, Fail2ban and socket identity.
Validate adapted config and actual safe negative request to harmless
non-mutating path; never test a valid submit/cancel against production.
If fence cannot be proved, keep public ingress off; no public read-only
acceptance claim. Existing Unix socket remains restricted to ytr/caddy;
no bypass or direct untrusted backend exposure. Method fence stays
through W03 until separately approved W04 admission; never auto-remove.

Minimum path: one future ops helper with read-only plan/precheck,
one explicit operator-authorized invocation D->E->F and no replay.
All preflight checks/prepare candidate before service interruption
where possible. Use exact fresh A report and historical accepted
digests (no provider), verify both staging trees and C6 evidence,
capacity (CPU2, RAM>=1.5 GiB, swap>=4 GiB, available>=256 MiB,
swap free>=1 GiB, disk>=20 GiB each relevant FS), no active/pending/
uncertain job/reservation/child, no stale transition marker, no
unexpected service/config/credential/DB drift, exclusive transition
lock. Inspect all effective Unit properties and dependencies;
if any divergence, return blocked before mutation. New isolated
local APP Git repo prepared from accepted CI502 staging using
bounded exact local fetch (no GitHub fetch required; file transport
limited to verified source); must be self-contained, no alternates
or hardlink dependency on historical staging, verify clean pin/tree.
Offline test local shallow/alternate source transfer, canonical
worktree creation and historical move/repair before authorization.

D physical W08 closure: close ingress Caddy first then socket/Web,
recheck DB/ledger/jobs/child idle, stop and disable Worker only
when idle, prevent restart/boot (disable, verify no triggers;
temporary runtime mask if needed within approval). No force kill
of actual provider process; drift/active work blocks. Atomically
write live_enabled=false and clear old activation-related config
fields only after units stopped. Capture private root-only minimum
rollback bundle (config/installation, changed unit/drop-in and
Caddyfile, consistent small SQLite DB and relevant existing sidecars
under stopped writers), hashes/ownership/modes, exact paths and
checkpoint journal. Never log secrets. Keep failed row, original
slot, preflight, activation/runtime, package records, raw evidence,
W07 control and exports. Archive original W08 acceptance directory
unchanged under /srv/ytr/runtime-history/w08-closed/acceptance,
separate old configuration/evidence and transition manifest;
no overwrites, exclusive path; no operation.json fabrication.
Historical live=true bytes are evidence only, never restore to
active config. Capture old configuration before mutation.
No full research-data duplicate or deletion.

E canonical runtime switch, still all YTR units stopped:
archive original APP/Engine pair under w08-closed/app and engine
on same FS, preserve tracked source and raw linked Git metadata
backup; verify archived original pin/tree/clean and worktree
relationship. If relocation needs git worktree repair, allow only
exact archived link metadata, preserve original bytes separately
and verify both old worktrees; test reversible rename/repair offline.
Do not mutate CI496 or CI502 staging. Promote independent prepared
CI502 APP to /srv/ytr/app, create new detached linked Engine at
/srv/ytr/engine, root-owned exact Index root:ytr 0640, only targeted
permission change. Verify new source, config and admin source
binding. Update only installation web_pin/tree/ci_run=52542581517
and minimal transition binding; preserve other factual installed
domain/owner/AGY hashes/versions, do not claim fresh install.
New /srv/ytr/acceptance namespace, distinct transition record; no
old activation/operation/preflight reused. Preserve data paths and
venvs, AGY home (no AGY binary invocation), proxy secret, domain,
Caddy/TLS/Fail2ban config except method fence, firewall and accounts.
Config exact engine pin/tree, live_enabled=false, gate0_accepted=false,
paid_credits_off_verified=false, exclusive_account_verified=false,
quota_group='', acceptance_video_id='', max_duration_s=300,
max_attempts=1, queue_limit=1, low_memory_v1/export_only/public_domain,
youtube_auth_mode=anonymous; no real credential directory/drop-in
creation. Validate candidate TOML with frozen Config loader, update
atomic writes and fsync. Archive only exact W07 override; verify
effective Web/Worker cwd and import binding to canonical APP,
no old guard/override active; daemon-reload once. Validate method
fence; do not regenerate credentials or change base units if match.

F no-inference acceptance (one bounded pass, Worker never start):
F01 exact new APP/Engine/actual Web import pin/tree, clean;
F02 historical CI462/CI479/CI496/CI502 source and evidence retained;
F03 installation/config/admin binding, Live OFF and old slot cleared;
F04 Worker inactive/disabled, no auto triggers/provider processes;
F05 actual ytr UID/GID Index readable not writable and Git clean,
using no-network service-equivalent probe (not worker main);
F06 dependency/resource/cgroup inventory, no install or AGY command;
F07 original DB 5-table schema/logical row hashes/counts/quick_check/
FK and old job/attempt/frame/approval/usage/event parity, byte hash
and sidecar parity separately (unexpected byte drift review, not
automatic restore); compare old slot using archived activation,
not new empty namespace; no DB row mutation, no Store.submit/reconcile;
F08 ledger/research inventory exact, historical markers/digests and
registered Export/ZIP hashes preserved;
F09 effective units/socket/backend TCP absence and Caddy/Fail2ban
auth, TLS, proxy headers and method fence;
F10 start socket and Caddy only, Web socket-activated on authenticated
GET, verify CI502 actual process and health false, existing history/
result/registered ZIP GET-only access, no valid submit/approve/cancel/
refresh request; external owner PC/mobile review if needed, no
provider or new export. Store initialization may take DB write lock;
exact schema unchanged, verify pre/post DB bytes and logical content;
F11 no new activation, runtime slot, operation, actual credential,
AGY/provider/usage/download/inference; transition journal no errors;
F12 final preservation and safe rollback readiness; fresh final
report with exact pin/tree and F01-F12, owner review. No full old A
predicate reuse after transition since intentionally changed paths/
unit identity/slot; reuse raw read-only inspection components and
compare permitted-delta vs exact invariant sets. No fake quota or
low-memory quality attestation. Any failure stop ingress and Worker,
keep live off and preserve evidence; rollback exact owned paths/
config/unit changes only after stage-aware check, restore historical
runtime read-only only if safe and explicitly permitted, never
reactivate W08; no automatic data restore/overwrite or repeat.
Stop on interruption with durable stage state; manual recovery
review, no auto retry. Verify final zero provider/AGY counters and
record actual observed process state, not provider billing claims.

W04 deferred: new approved credential enrollment (all YTR units
inactive, queue/uncertain checks, owner-only private transfer),
new preflight/activation contract bound to CI502 and separate new
video/slot; stock --verify/--activate cannot be invoked as part of
W03. Do not copy old preflight or set quota_observed=true or
low_memory_offline_attested=true without actual required evidence;
review minimal W04 adapter or separately authorized valid new
preflight in W04 planning. Actual URL mandatory; no MP4 substitution.
W03 acceptance does not imply W04 ready for immediate stock activate.
W03-D/E/F plan frozen; helper implementation and offline tests
pending; actual execution not authorized. Scope Lock unchanged;
CI502 product/test unchanged; Main/release HOLD.

#### W03-D/E/F T01-T10 implementation and bounded offline acceptance

Owner approves YTR-W03-DEF-INTEGRATED-TRANSITION-V1 and offline
implementation/testing only. Actual transition, provider, YouTube,
AGY, Usage, OCR/ASR, credential enrollment, Main merge and release
remain prohibited. CI502 exact implementation stays frozen:
73088adbd209d3356d87283a6afc6712c12e55d6,
tree ff0160c16be56b604d5724f28b903c27e1c98966.
No product, product test or Scope Lock edits.

Ops branch ops/w07-readonly-diagnostic-v1 adds two files only:
commit 16b40b9314cfdcd1016c1c5f4ea79423fb976e44,
tree 2bfd43a0c4424aacfe21056e51216e5bcd0dac79,
parent a82b76c586ba89121cd882a038da839e09f0167a.
scripts/ytr-v2-w03-def-v1.py (309 lines, 26649 bytes)
blob dd888e48a0203d2d0ca1c72d8496251c099c865a;
SHA-256 4e8f1b1810a271efe239fa2781f52f7985893126c6fd1cfa7050424c883fbb8a.
scripts/test_def.py (85 lines, 9593 bytes)
blob beef43eb0743781ee9cbfe5978784a92963f34ed;
SHA-256 f154565e38009f69ff50cbe5a1beb362374f64cc3aaf0cc8224ce34a0f6d7929.
Both retrieved GitHub API/Raw contents equal, blob hashes equal to
local test files, exact two additions confirmed by compare.
Source delivered with fixed SHA-256 and independent Python AST
parse; outer and inner PuTTY Bash launcher syntax PASS locally.

Implemented T01-T10 as one operator helper plus offline tests.
--plan: fresh no-network read-only A report under original mount
and net namespace; verify exact C6 report and A pre/post digests,
both staging pins and probe, old evidence and Unit state parity.
No production write or service action. --apply-live-off: separate
future approval, exclusive flock, exact TTY confirmation
W03-DEF-CI502-LIVE-OFF, existing Web password read privately
via getpass and never logged, one loopback authenticated health
request before preparation, one bounded transition. Fresh A
parity rechecked immediately before closing admission. No automatic
replay. A/B/resume helpers reused by hash; original V1 and credential
diagnostic loaded from preserved CI496 staging with fixed digests.
Do not run --apply-live-off on this offline approval alone.

Prepare independent CI502 shallow local repository from accepted
CI502 staging via explicit file URI; fsck and no alternates or
hardlinked object files. No GitHub source fetch required on target.
Retain old CI496/CI502 staging unchanged. Before service changes,
back up original config/installation/Caddy/known W07 drop-in with
digest and original metadata; adapt candidate Caddyfile and require
exact GET/HEAD matcher on sole reverse proxy. Actual installed Caddy
adapt/validate remains a target gate. D: disable/stop Caddy then
socket and stop Web, recheck idle DB/ledger/research/export and
worker invocation/PID/cgroup, disable and stop only verified idle
Worker; set live off and clear activation-related config. Take
read-only stopped-state evidence and verified SQLite backup under
root-only history; no automatic DB overwrite; require old rollback
journal mode and no sidecars as known A contract. Move acceptance
into w08-closed/acceptance without overwrite; preserve all old
records including failed W08 slot; new empty acceptance namespace.
E: archive old APP/Engine pair preserving original linked metadata,
repair moved Worktree binding and verify old pins; promote new
APP, create linked Engine and exact root:ytr 0640 Index; update
only approved installation/config fields. Archive/remove known
W07 drop-in, apply Caddy GET/HEAD method fence (nonread requests
405), reload systemd, validate Caddy as caddy account, verify
no active old override and canonical CWD, actual ytr Index read/
no-write and clean, import path, config, dependencies, resources.
F: start socket and Caddy only, Worker inactive/disabled; actual
Web socket activation via loopback TLS GET, auth/no-auth checks,
harmless POST /health denied, existing history/result/ZIP hash,
direct socket without proxy secret denied, actual UID/GID,
unit properties/socket owner and mode, no port 8000, Fail2ban
status. Compare original DB physical/logical hashes, row counts,
ledger/research/export, normalized moved acceptance and original
control files, historical report hashes, protected config metadata
except approved changed files, dependency and TLS metadata.
F01-F12 marked only on full gated pass. No new slot/preflight/
operation or real credential directory. Record final before/after
evidence hashes in root-only transition manifest and return
V2_W03_TARGET_OFFLINE_COLLECTED_REVIEW_REQUIRED, not auto-accept.

Checkpoint intents/completions fsynced, same-FS non-overwrite
moves, atomic config writes preserving owner/mode. Failure closes
ingress if closure begun, maintains live off when Worker stop is
verified. Before idle/stop is proven, do not force-stop a possibly
active Worker or falsify physical closure; keep ingress closed
and report review required. SIGTERM/ordinary exceptions handled;
abrupt kill/power loss requires journal/path inspection. No auto
rollback to live=true, no auto rerun and no automatic database restore.
Stage-aware manual recovery only after explicit review: inspect
journal and current paths/units, use exact private backup and
archive, restore old source/link relationship only if safe and
authorized, reconstruct live-off config; do not restore old
activation entitlement or reopen W08.

Offline 15/15 PASS under Python 3.13.5, Git 2.47.3:
- real shallow/alternate source transfer, source hidden afterward
  proves independent destination; both original fixture inventories
  unchanged; wrong tree refused before destination creation;
- real archived Linked Worktree move/repair and reverse move/repair,
  preserved original index digest and engine .git bytes;
- new Index ownership/mode; config TOML roundtrip and Live OFF;
  atomic replacement and symlink rejection; preservation mismatch;
- Caddy source fence and adapted JSON matcher using fixture only,
  stop-ingress order, GET-only Web acceptance request sequence,
  invalid scope and read-only plan dispatch;
- three mocked orchestration failure paths: prepare failure
  never stops services, final idle drift stops ingress only (no
  Worker stop), post-Worker-stop failure leaves live off and
  verifies ingress cleanup. No successful full target orchestration
  was executed; no real Caddy/systemd/production SQLite/HTTPS
  on this test host. No provider/AGY, no actual VPS operations.
  Local unit test command: python3 -m unittest -v test_def
  from scripts in an isolated root-owned Linux test environment.
  Actual F gates and permissions/resource observations remain
  unverified until separate target approval. This is limited offline
  helper acceptance, not a promise of target success.

Fixed launcher uses raw GitHub at ops commit above, downloads new
Helper only if prior A/B/resume files are reused by verified SHA,
or retrieves missing auxiliaries at same pin; parses all scripts.
Default MODE=--plan; only after separate owner approval may set
MODE=--apply-live-off and enter exact TTY phrase/password.
Return safe RESULT/SHA256/JSON/LAUNCHER_EXIT; do not disclose
private backup, Caddyfile or credentials. No execution performed.
CI502 frozen, later docs-only CI results separate. W03-D/E/F
HELPER_OFFLINE_ACCEPTED_BOUNDED; TARGET_TRANSITION_NOT_AUTHORIZED;
W04 HOLD; MAIN_MERGE_PROHIBITED; RELEASE_HOLD.

#### W03-D/E/F initial read-only plan blocked; bounded failure diagnosis

Owner returned actual --plan launcher output (2026-12-30 KST).
Launcher /tmp/ytr-v2-w03-def.TrWo8Vas; all four source SHA checks
and Python syntax PASS; W03_DEF_BLOCKED:ValueError; exit 2.
No transition report or specific predicate code returned. Source
review confirms --plan calls sources/preflight and returns before
transition; no D/E/F or actual provider call in this branch.
Current production parity not independently re-established.
Actual blocking predicate remains UNKNOWN; do not weaken guards,
change CI502 product or attempt --apply-live-off.

Confirmed observability defect: top-level handler reports exception
class only; nested V1 snapshot may also discard command failure
details. New ops-only read-only diagnostic wrapper:
scripts/ytr-v2-w03-def-plan-diagnostic-v1.py
commit cb1bf7a7f2f154374b8c0ee825de0b59094c46eb
tree d858c6f89609dbf4a37f2add409db023021e7b75
blob 503df0bec1869263788faccce9cda63da0f68b9a
4984 bytes, SHA-256
07422b1bf4ee3c564bdd44980432f7e07035e94ac01ce8b3c2a21ea5efa264be.
Exact original four downloaded files are reused and rehashed,
no modification or re-download of existing helpers. Invoke original
main('--plan') directly once, guard transition and request functions
against invocation, capture bounded failure code, safe frame names
and line numbers, known file basename, parity difference field names
and A-report failed checks/errors where a fresh report exists.
Do not emit raw messages or locals, secrets, full DB or config.
Write private /tmp result with digest. AST and three local diagnostic
fixture tests PASS (known code/unit, redaction of free-form message,
parity section mismatch). No actual target run or full integration
test by assistant. GitHub API/Raw content and local blob match;
only one ops file added. V1 transition helper unchanged.
Return RESULT, SHA256, JSON and exit. One read-only diagnosis
requested, no auto retry or further synthetic tests.
CI502 stays frozen; W03-D/E/F PLAN_BLOCKED_REVIEW_REQUIRED;
actual transition not authorized. W04/Main/release remain HOLD.

#### W03-D/E/F plan diagnostic result: historical Worker binding drift

Owner returned read-only diagnostic output at 2026-12-30 KST.
Launcher /tmp/ytr-w03-def-diag.W5zvXFu3, source digest/syntax PASS,
exit 2. Report /tmp/ytr-w03-def-plan-diagnostic-30rdqr4p.json,
1273 bytes independently reconstructed from returned JSON;
SHA-256 d5593e51c4a3cef7d56d3cbe88862d630d967bd29d0fc9e9bcc1cfeabe08c405
matches. Original helper main line 233 -> preflight line 153 ->
V1 probe snapshot line 70 -> run line 33 -> need line 20;
COMMAND_FAILED due to A diagnostic non-success. Fresh A report
/tmp/ytr-v2-w03-a-20261230T001108_748598Z.json, reported SHA-256
abefdb4dd8ec38384e0b1d38764e66ce595f01de3f1388a89b20ae6760c68112,
not independently retrieved. PARTIAL_OR_DRIFT_REVIEW_REQUIRED;
failed_checks exactly historical_worker_identity_match and
historical_w08_binding, unstable=[], errors=[] (15/17 checks and
5/5 stability according to fixed A schema). No D/E/F entered.

Exact A source lines 247/249 reviewed. Historical identity requires
PID 14651, InvocationID 66c0ef54ebc546c38438706390ace207, NRestarts 0.
Historical W08 binding additionally requires current invocation
matching activation-runtime record and all original static bindings
and evidence hashes. Likely service identity change explains both;
actual PID/invocation/restart cause and individual W08 predicates
not yet established. No evidence in returned summary of product,
DB, ledger, export, pinned protected-file or provider-child check
failure. Fresh A failed before cross-time v.parity could execute;
do not infer complete historical parity. Obtain only sanitized
fields/differences from existing digest-pinned A report and accepted
historical report; no new A full scan required for diagnosis.
If exclusively dynamic Worker identity/binding drift, design
transition-specific narrow rebaseline preserving all historical
bytes and exact other checks, including fresh idle/current identity
and within-run stability. No retroactive change to historical A,
W08 activation or activation-runtime. No reactivation or transfer
of old slot. No product/ops source change in this record; actual
transition blocked pending evidence and scoped correction.

#### W03 transition identity evidence: static assets match; effective Unit drift unresolved

Owner returned EXISTING_REPORTS_ONLY comparison (3/3 reported hash
matches: original A, CI502 C6 postflight, 2026-12-30 00:11 UTC A).
The underlying three VPS reports were not retrieved by assistant;
comparison is owner-returned evidence. Both historical-to-current
and CI502-postflight-to-current show zero static section differences,
zero protected differences excluding activation_worker_invocation_match,
worker_probe equal excluding PID. Activation and activation-runtime
hashes unchanged. All static W08 binding predicates true; operation
absent; only activation_worker_invocation_match now false.
Current Worker PID 35152 / InvocationID 58451a3802b646bd8c7b91a929695d57
vs historical 14651 / 66c0ef54ebc546c38438706390ace207; active/running,
NRestarts 0, cgroup.procs 1, no observed provider process, stable 5/5.
Both originally failing A predicates explained by changed invocation.
Identity-change cause (manual restart, host reboot, etc.) not established.
No new product/data defect identified in the returned static evidence.

However BOTH comparisons report exactly eleven Unit field differences:
Web, Worker and Fail2ban MainPID and InvocationID (six fields);
effective_properties_digest changed for Web, Socket, Worker, Caddy,
Fail2ban (five fields). Unit files, ActiveState and NRestarts did not
differ under original comparison. Do NOT treat this as exclusively
Worker identity drift or silently exclude all effective properties.
Original W07 units() digest hashes systemctl show props excluding
MainPID/InvocationID/NRestarts/ActiveState/SubState; includes ExecStart
with runtime metadata, ControlGroup, dependency strings, paths,
identity, Environment and protection properties. Potential runtime
metadata or ordering drift plausible; historical raw properties not
persisted, exact historical raw digest reconstruction not possible
from summary alone. Need focused read-only safe Unit projection and
current effective contract review, not full A/research inventory scan.
Compare existing sanitized unit projections, dependency sets/order,
ExecStart digest and current argv-to-declaration checks; inspect
current identity, load/enable state, protection settings and
NeedDaemonReload; no raw environment/credentials emitted. Preserve
all historical reports and W08 bytes. No new baseline accepted yet.
Next correction must retain exact historical static parity and
fresh current contract/idle/stability plus exact same-run parity,
with explicit reviewed treatment of dynamic fields. Never rewrite
W08 activation-runtime or reuse old entitlement. Actual D/E/F remains
HOLD; no product/ops source modifications or VPS actions this turn.
CI502 frozen, W04/Main/release HOLD.

#### W03 reviewed Unit drift and bounded transition identity rebase V1

Owner returned READONLY_UNIT_CONTRACT_ONLY focused review.
Three source/report digests matched per returned result; no full
raw VPS reports retrieved by assistant. All five units match
historical declared file digests, static sanitized projection and
dependency sets; ordering changed for all five. All five currently
match both ExecStart and ExecStartPre declarations, no reload
required, stable 5/5, provider_processes_observed={}. Last A-to-now
identities, static projections, dependency ordering, ExecStart
and effective digests unchanged. Historical Web/Worker/Fail2ban
instances changed; ExecStart digest changed for these three only.
Socket/Caddy identities and ExecStart digest unchanged.
Boot time 2026-12-28T04:04:32+00:00; Worker started 06:46:56 CST,
Web and Fail2ban 06:46:57 CST on 2026-12-30, consistent with service
restarts and not host reboot; initiating cause not established.
Historical raw effective properties cannot be reconstructed; do
not assert that every unrecorded historical property is identical.
Current contract reviewed sufficiently for bounded specific
rebase, not blanket exemption for all subsequent changes.

Reviewed identity tuples (PID, invocation, effective digest):
Web 35187 / 1ccd3b0678be41ce847013f6a62b660c /
5f70c7604646ffa1db257a50169258e9829ed2657f2f9f72c54a72a02409bcec;
Socket null / f964a9a2fa2f48b785b5980517d6d54c /
44720d682ee9b66a638aa9dd5f6f2d15695f26361d5ea2ae43a796ecf3c22dde;
Worker 35152 / 58451a3802b646bd8c7b91a929695d57 /
9c8003f45c510e89c2fc0c360bdd2aedfc1004c27c5c4e206a25e41b4e53e8ce;
Caddy 14596 / d0e67bcf199845a9a8ee00e0daa660ea /
408225506204e6ba1300182fafbeb45813e0efa86c9b8c321ab9a0cea9a65ad1;
Fail2ban 35179 / 6b090f30d26647f2a0a9303e8a985364 /
c989eee188317a3a6d77e92ec6f6abf943e1c48d5cd480b1ce19fdd676defc43.

Ops-only implementation W03-TRANSITION-IDENTITY-REBASE-V1:
commit fcf82c2ec9f94e9b92f36d12433f32fc5e9846ca,
tree 3dfbd4a6615a6ba926f9c58b4d9f6ff69a6d96a1,
parent cb1bf7a7f2f154374b8c0ee825de0b59094c46eb.
scripts/ytr-v2-w03-def-rebase-v1.py, 105 lines, 7262 bytes,
blob c03876ea60798b3f78766f157da58f9883b24570,
SHA-256 ee37b23d1ca89064c66166c935cf01ff91949bce030aaaf35996bac3a6c7978e.
scripts/test_rebase.py, 54 lines, 6231 bytes,
blob f1caed6d1d43cc748280a79f72aa72ba77ddb301,
SHA-256 17d0a86e1cb71bec0fdd22d78c97fb5f961c3d643505444b92ef6a275e2753b9.
Both exact local tested Git blobs match API and Raw; two additions
only. Original DEF V1, A, W07, CI502 implementation, old evidence
unchanged. Rebase is a wrapper around exact pinned DEF V1 main.
Bind the existing partial A report by exact reported SHA-256
abefdb4dd8ec38384e0b1d38764e66ce595f01de3f1388a89b20ae6760c68112
and the five reviewed identity/effective digest tuples. Validate
original report schema/scope, exactly two known false checks
and remaining 15 true, all five stability checks true, no errors,
no provider observations, zero launcher side-effect counters.
Accept original A exit 2 only if exact report contract passes;
preserve the raw partial status, do not rewrite or fabricate
A success. Historical comparison strips only invocation-binding
boolean and probe PID, compares all static sections and protected
evidence exactly; normalized unit dependency sets, other static
fields, socket and cgroup limits/process counts must match.
Historical runtime metadata/digest differences permitted only
for the explicitly reviewed current instance/digest tuples.
Original preflight checks including C6, old staging, enable state,
base Unit and drop-in hashes, Live ON old state, no credential and
no prior history path retained. Fresh A must match reviewed report
through original exact v.parity and additional current projection
checks. Original v.parity is not replaced globally; the V1
second snapshot before ingress shutdown also uses the reviewed
strict adapter. Unknown later restart, new digest or any other
failure blocks, requires focused review rather than auto-rebase.
No W08 invocation entitlement transfer or historical rewrite.
No automatic weakening for future reboot/restart.

Local Python 3.13.5: compile PASS; 15/15 unittest fixture tests
PASS (reviewed acceptance, extra failed check, instability,
unexpected identity/digest, protected/static/dependency/unit file/
cgroup limit drift, input immutability, exact current comparator,
provider guard, bound snapshot adapter, invalid scope).
Tests use representative mocked A reports and adapter, not real
VPS full report/systemd or actual D/E/F. No target execution.
Fixed launcher should add new rebase script to existing intact
/tmp/ytr-v2-w03-def.TrWo8Vas directory or verified copies;
all four original helper digests rechecked. Default --plan only;
original owner-gated --apply-live-off remains unapproved.
Return safe plan output or bounded error code. One fresh read-only
A scan required before actual transition; no repeat C6 synthetic
or Git source fetch required. W03-D/E/F rebase offline accepted
bounded, actual corrected plan pending. No actual transition,
provider, YouTube, AGY, Usage, Main merge or release.

#### W03 Identity Rebase V1 actual read-only plan accepted (bounded)

Owner returned corrected VPS --plan launcher output, 2026-12-30.
Launcher /tmp/ytr-w03-def-rebase.DfdiSrGk; all five source digest
checks and AST syntax PASS; four previous helpers reused;
W03_DEF_PLAN_READY_REVIEW_REQUIRED; LAUNCHER_EXIT=0.
Fresh A /tmp/ytr-v2-w03-a-20261230T005630_302493Z.json,
reported SHA-256
cba7b46dea668a389fcecd15a0ecda7c821229090aaa1ea6674c638042abaf66.
Reviewed A SHA-256 abefdb4dd8ec38384e0b1d38764e66ce595f01de3f1388a89b20ae6760c68112
matches exact pinned Rebase V1 source. Fresh A filename time
2026-12-30 00:56:30 UTC (09:56:30 KST).
No raw new A report independently retrieved or rehashed by assistant.
Owner-returned summary is not a signed attestation or direct remote
inspection. Rebase V1 source re-read via API and Raw, exact blob
c03876ea60798b3f78766f157da58f9883b24570 matches, contents equal.
Under that source contract, success requires exact known two
historical false checks and remaining 15 true, stable 5/5,
no errors, zero launcher-side-effect counters, no observed provider
children, exact reviewed current five Unit identities/digests,
historical static parity and strict reviewed-to-fresh parity,
C6/staging/evidence checks and original V1 preflight guards.
Raw A remains partial by design; no rewrite of historical reports
or retroactive success/activation. Plan exit 0 confirms bounded
rebase actual read-only acceptance on owner-returned evidence.
transition_authorized=false; provider_requests=0; agy_executions=0.
No D/E/F service or path changes performed; old Live ON remains
last verified condition. No actual YouTube/AGY/Usage authorized.

W03_DEF_REBASE_TARGET_PLAN_ACCEPTED_BOUNDED.
W03-D/E/F actual transition remains NOT_AUTHORIZED / HOLD until
separate explicit owner scope approval. Actual transition must
invoke pinned Rebase wrapper, not original V1 direct apply.
Fresh preflight within the authorized apply remains mandatory;
new Unit drift blocks, no automatic rebase/retry. No need for
additional standalone plan or C6 synthetic rerun absent drift.
F01-F12, real Caddy adapt/validate, real stopped-state DB parity,
runtime switch and Web socket activation remain untested on target.
Keep CI502 frozen, original and corrected staging, W08 evidence,
historical assets and Main unchanged. PR43 unmerged. W04/HOLD,
MAIN_MERGE_PROHIBITED, RELEASE_HOLD. No product or ops code edits
in this record. CI511 last observed in progress, no new CI acceptance.

#### W03-D/E/F owner approval: single limited Live OFF transition

Owner explicitly approves limited actual W03-D/E/F transition
using verified Rebase helper and existing launcher directory only.
Scope YTR-W03-DEF-INTEGRATED-TRANSITION-V1, CI502 implementation
73088adbd209d3356d87283a6afc6712c12e55d6, tree
ff0160c16be56b604d5724f28b903c27e1c98966. Preserve W08 historical
FAILED_BOUNDED_NO_AGY_CONSUMPTION, existing research/DB/ledger/
exports, CI496 and CI502 staging; no new provider, YouTube,
AGY, Usage, OCR/ASR, real credential, W04 admission, Main merge
or release. Worker must remain stopped/disabled and live=false
at accepted finish. No old entitlement transfer.

Fixed ops commit fcf82c2ec9f94e9b92f36d12433f32fc5e9846ca,
tree 3dfbd4a6615a6ba926f9c58b4d9f6ff69a6d96a1. Reuse existing
/tmp/ytr-w03-def-rebase.DfdiSrGk, all five source SHA-256 checks,
root-owned private directory, regular single-link root-owned
non-group/other-writable sources, AST parse; no downloads or
replacement if missing. Existing history path blocks attempt.
Invoke only ytr-v2-w03-def-rebase-v1.py --apply-live-off once,
with interactive /dev/tty; existing explicit TTY phrase
W03-DEF-CI502-LIVE-OFF and existing Web password prompt retained.
Fresh in-apply preflight and final exact parity remain mandatory;
no automatic rebase or repeated standalone plan. Local launcher
outer/inner bash syntax checked (not executed). No new helper,
product code or scope changes; no target actions by assistant.
On nonzero return do not retry or restore Live ON; inspect returned
stage and evidence. If preflight fails before D, old Live ON may
remain: do not claim physical closure. Abrupt interruption requires
read-only review; no automatic rollback or DB overwrite.
Return RESULT/SHA256/JSON/LAUNCHER_EXIT, or full bounded error
if pre-transition block, never secret configuration or password.

Owner approval limited to one attempt. Actual target execution
and F01-F12 acceptance pending; expected successful collection
V2_W03_TARGET_OFFLINE_COLLECTED_REVIEW_REQUIRED, independent
review required. Existing target Caddy/systemd/DB transition
not yet exercised; no promise of success. W04 HOLD; Main merge
prohibited; release HOLD. CI512 last observed in progress;
CI502 remains execution baseline.

#### W03 actual transition: D/E completed; F preservation drift, stopped

Owner returned single approved --apply-live-off attempt on
2026-12-30 KST, existing /tmp/ytr-w03-def-rebase.DfdiSrGk.
Five source SHA-256 and AST checks PASS; exact TTY approval entered.
Manifest /srv/ytr/runtime-history/w08-closed/transition-manifest.json,
reported SHA-256
fd073e2faac0009adb4d60675a5b6747286721c7fdbff699784445117672d716.
Original manifest bytes not independently retrieved. Exit 2,
W03_DEF_BLOCKED_REVIEW_REQUIRED, checks D=true,E=true, F absent.
Initial preflight /tmp/ytr-v2-w03-a-20261230T011710_628321Z.json
reported SHA-256 6562726cd7e7ffd8b6f0e88e2e7b2d347983576431d680454e4a391ffae5b2c0;
last preflight /tmp/ytr-v2-w03-a-20261230T011746_455739Z.json
reported SHA-256 e14b3b2af3910432ef1399af4348af24a31818a1b040d8b078734bbbdfc1f108.
Both bind reviewed Rebase SHA-256 abefdb4dd8ec38384e0b1d38764e66ce595f01de3f1388a89b20ae6760c68112.
D_COMPLETE and E_COMPLETE recorded; F_INGRESS_INTENT then
STOPPED_REVIEW_NO_RETRY. F ValueError PRESERVATION_DRIFT.
failure_ingress_stopped=true, failure_live_off_verified=true,
worker_stop_verified=true, ingress_stop_attempted=true.
All returned provider/AGY/Usage/video/credential counters zero.
No independent current VPS access by assistant.

Exact DEF V1 source reviewed: E parity and config load pass before
E_COMPLETE. F line 277 performs web_accept, then inspect-new
snapshot, then parity. PRESERVATION_DRIFT in phase F implies
web_accept returned (401 unauthenticated, 200 health Live OFF,
405 harmless POST, two historical jobs, result and ZIP digest)
and snapshot returned, but at least one of db,db_sha256,ledger,
exports,research,history,control,reports,dependencies,tls_metadata
differed. Remaining F checks and final evidence write not reached.
No F01-F12 formal success. Actual failed key UNKNOWN; TLS metadata
change after Caddy start is a hypothesis only, not a finding.
Do not infer data loss or permit broad exemption. Original
transition attempt consumed. No re-run, rollback, DB restore,
new source download or reactivation of old W08. Keep new CI502
Live OFF, ingress closed, Worker disabled. Read-only stopped-state
comparison against evidence/before.json using original isolated
inspect-new, verify returned manifest and preflight bindings,
DB backup and original backup digests, report only differing keys
and safe aggregate details; transient F mismatch may not persist.
If needed focused evidence review before new scoped F-only
recovery approval. Preserve original failed manifest and journal.
No product/ops source edits. W04/Main/release HOLD.

#### W03 F stopped-state preservation diagnostic: TLS metadata only

Owner returned ytr_w03_f_preservation_diagnostic_v1,
STOPPED_CI502_READONLY_ONLY, W03_F_READONLY_DIAGNOSTIC_COMPLETE.
Reported source 4/4, failed manifest and both preflights MATCH;
before.json SHA-256 4d28dd5fbd03c78082865b37566d3ef24b0cc040fc9066a7a312b6928d0bbc0a.
All four configuration backup hashes match, current and archived
runtime pins match; CI502 config pin/tree correct and live off.
All nine non-TLS preservation sections match; protected_differences
and db_differences empty. DB before/current/backup SHA-256 all
cb886a0ff8ebf73ad3b3835e3d7c4d8b157753ce3761b25c604c1adc6b36fa32.
Five table counts unchanged (jobs 2, approvals 0, usage_snapshots 8,
job_events 10, artifacts 1), all five row hashes match. Existing
exports match. Worker inactive PID 0 and disabled, Web inactive
PID 0, socket inactive, Caddy inactive PID 0; Fail2ban active PID
35179. No retry or recovery authorized. Underlying VPS bytes not
independently retrieved by assistant; bounded owner evidence.

Only tls_metadata differs in stopped-state comparison. Before:
16 entries, 6939 regular bytes, digest
3899ea8e2c2e024b9f9aaae6eadc4369f153baecda484b2155424a0325498df1.
Current: 16 entries, 7095 regular bytes, digest
1227adbfdcd96831678ed6a75fdd57b3c9f4805db60d2e1be8793df58233966b.
Both metadata-only. Delta +156 bytes, entry count unchanged.
Do not claim original discarded F snapshot independently recovered
or exact file attribution proven. Caddy service uses identical
XDG_DATA_HOME and XDG_CONFIG_HOME=/var/lib/ytr-caddy; original
inventory therefore includes config autosave.json as well as TLS
assets. Caddy documented autosave behavior and changed method fence
make autosave the leading hypothesis. Need focused confirmation of
autosave presence/metadata, adapted old/new config and current saved
JSON semantic equality, certificate/other storage metadata and
transition-time changes. Never emit secret config or private keys.
Historical per-file TLS metadata absent; aggregate cannot prove
exact historical file-level parity. No blanket TLS exclusion.

Proposed F-only recovery (not approved or implemented): reuse current
CI502 APP/Engine and all original evidence; do not repeat D/E.
Bind failed manifest, before evidence and stopped-state diagnostic
hashes. Retain all nine original non-TLS comparisons and protected
file parity. Independently identify permitted Caddy-generated
metadata delta; establish per-file stopped-state storage baseline,
require all non-allowlisted paths unchanged on F start, validate
autosaved config against exact method-fenced Caddyfile and verify
TLS/HTTPS trust and owner auth. No certificate/key deletion,
replacement, renewal trigger, ACME command or raw secret export.
If attribution uncertain, preserve stopped state and review.
After separate scoped owner approval, resume only F, keep Worker
inactive/disabled and Live OFF, original web_accept GET/harmless
POST and all remaining F gates, preserve failed manifest unchanged,
write new recovery journal and final evidence before acceptance.
On failure record exact differing fields and stop ingress, no
automatic retry/rollback. CI502 frozen, Main/PR43 unchanged,
W04 HOLD, actual YouTube/AGY/Usage prohibited.

#### W03-F-RESUME-V1 approved offline implementation and bounded tests

Owner approved F-only helper implementation, TLS metadata contract
correction, offline verification and GitHub storage; actual F
recovery and YouTube/AGY/Usage execution expressly prohibited.
D/E remain completed per returned target manifest; no rollback,
reinstall, re-download, DB restore, original W08 reactivation,
credential enrollment or product code change. CI502 stays frozen.

Official Caddy conventions/running/API documentation and upstream
caddy.go reviewed: config directory persists last active config
by default, autosave writes cfgJSON, and config/data paths may be
overridden by XDG variables. This supports the autosave hypothesis,
not definitive historical attribution. Original aggregate before
inventory lacks per-file details and private-key contents; no
retroactive file-level claim. New helper checks actual stopped
aggregate exactly against reviewed digest, Caddy old/new exact
fenced declaration, isolated caddy adapt JSON, saved config
semantic equality, compact Go-style JSON size and exact +156 byte
delta. If attribution predicate fails, block before service start.
No broad TLS exclusion; new per-file baseline includes device,
inode and ctime in addition to old metadata. No private key content
read/hash or secret output; autosave JSON is read only in memory.
Non-autosave entries must remain identical; autosave size, mode,
owner, group and link count unchanged, semantic content must
still match the fenced declaration. Current metadata acceptance
does not prove historical private key equality.

Ops commit 829a0a63e0acfa0e112b7b0e2df81aeae3d87dd6,
tree ccc9c148d3cb37386da4129ba50a23d90cf6f385,
parent fcf82c2ec9f94e9b92f36d12433f32fc5e9846ca.
scripts/ytr-v2-w03-f-resume-v1.py: 227 lines, 17478 bytes,
blob a12455aad451a219757a40fca103140a80cd9fee,
SHA-256 6548a1d0b4d5045e3d0af9c52b30b4f22eec557bfcef36ef1c273d00185bc7fc.
scripts/test_f_resume.py: 92 lines, 9450 bytes,
blob f494fa60bfc4da63b60e74f6542ac2c543e03564,
SHA-256 d90585b21bf4882beda5af07cd0f6fba92fe7cf59392b3b5242db3696670021e.
Both exact locally tested blobs match GitHub API and Raw; two
additions, 319 lines, no other changes. Original DEF/Rebase/A/W07
and all historical records preserved. Main unchanged; PR43 open.

F helper binds original failed manifest SHA-256
fd073e2faac0009adb4d60675a5b6747286721c7fdbff699784445117672d716
and before evidence 4d28dd5fbd03c78082865b37566d3ef24b0cc040fc9066a7a312b6928d0bbc0a;
verified preflights, config backups, DB backup, original historical
and current runtime pins, archived index backup, exact active
CI502 Live OFF config and installation state, original method
fence, no active old slot/credential, no unexpected unit overrides
or reload/worker trigger, preserved C6 evidence and independent
APP object store. Reuse original isolated inspect-new, web_accept,
protected/report parity and pin verification. All nine non-TLS
sections remain exact, including physical DB bytes. Mode --plan
only reads and never starts or writes recovery journal. Future
--resume-f-live-off requires explicit TTY phrase, password,
exclusive lock, no prior recovery dir, complete preflight before
any start. No D/E calls, product/config writes, Worker start,
actual YouTube/AGY/Usage. Only socket/Caddy enable/start; check
GET health/history/result/ZIP, harmless POST 405 and direct
socket denial, Web UID/GID and process binding, no Web TCP
listener, Fail2ban, no error-priority YTR unit journal entries.
F01-F12 flags individually marked after associated gates;
these remain target-pending. Before/observed/TLS active metadata
evidence captured privately in new f-resume-v1 directory; original
failed manifest and before/DB backup hashes rechecked, no overwrite.
On failure attempt each ingress stop independently, verify stopped
and Live OFF separately, preserve bounded failure code/evidence,
no automatic retry. Abrupt kill still requires manual review.

Local Python 3.13.5 AST PASS for both files; 23/23 unittest tests
PASS (0.123s), metadata fixture tests, exact delta and semantic
mismatch, permission, symlink, inode/ctime and other-file drift,
nine preservation sections, original protected gate, manifest
binding, no apply/activate/inspect scope, read-only plan no resume,
mock complete F individually marked, pre-start failure no service
changes, web and DB/TLS failure evidence and ingress cleanup,
partial stop failure still attempts remaining stops. Tests are
fixtures/mocks; not real Caddy adapt or systemd integration. No
Caddy binary in local test environment; actual 156-byte semantic
attribution and all real F gates remain pending. No live action.
Status W03_F_RESUME_OFFLINE_ACCEPTED_BOUNDED. F actual recovery
NOT_AUTHORIZED; no actual recovery launcher execution. Next
separate owner approval may authorize one F-only attempt using
fixed ops source and existing four original helpers. W04 HOLD,
Main merge prohibited, Release HOLD.

#### W03-F-RESUME-V1 owner approval: single F-only recovery

Owner explicitly approves one limited F-only actual recovery attempt
with the fixed Ops commit 829a0a63e0acfa0e112b7b0e2df81aeae3d87dd6,
tree ccc9c148d3cb37386da4129ba50a23d90cf6f385. Existing D/E completion,
CI502 Live OFF runtime, W08 history, failed transition manifest,
before evidence, DB backup and research assets must remain preserved.
No D/E replay, rollback, reinstallation, data restore, Worker start,
actual YouTube/AGY/Usage, new credentials, intentional certificate
issuance, W04 activation, Main merge or release.
Use only --resume-f-live-off on pinned F helper. TTY phrase
W03-F-CI502-LIVE-OFF and existing Web password prompt retained.
One in-mode preflight; no separate full --plan or C6 rerun.

Single PuTTY launcher putty-w03-f-resume-live-off.sh,
SHA-256 23d1816b9e56bfa931d7c6d06c45e0aea87c999056ba054ceb448c7548e2ca0d.
Reuse /tmp/ytr-w03-def-rebase.DfdiSrGk, four fixed original
helpers, download only F helper from immutable Ops commit if absent,
verify SHA-256 and identity before no-overwrite publication.
Verify original failed manifest, before evidence and DB backup
hashes before invocation. Root-owned private directories, AST
checks, existing f-resume-v1 path blocks. No replacement of a
mismatching file. Outer and inner Bash syntax checks PASS locally;
not executed against VPS. Rechecked F source and test SHA-256,
GitHub API/Raw equality; reran 23 fixture/mock tests PASS
(0.086s). No actual Caddy/systemd test performed locally.
Actual F preflight must bind reviewed stopped state, verify saved
config/delta and all other invariants; otherwise stop before
starting ingress. Caddy may perform its normal background TLS
maintenance on start; no explicit certificate issuance requested.
Only Socket/Caddy enable/start and Web read-only acceptance under
the original method fence. On failure return code/evidence and
review; no retry even for preflight failure, no Live ON restoration.
Actual F01-F12 acceptance pending. Expected success collection
V2_W03_F_RESUME_COLLECTED_REVIEW_REQUIRED, independent review
required. Keep original failed manifest intact; new evidence in
f-resume-v1. No actual VPS actions by assistant; no helper or
product source changes in this approval record. CI502 frozen,
Main unchanged, PR43 open/unmerged, W04 HOLD, release HOLD.

#### W03-F-RESUME-V1 actual recovery: TLS attribution passed; ingress connection refused

Owner returned one approved --resume-f-live-off invocation with fixed
Ops 829a0a63e0acfa0e112b7b0e2df81aeae3d87dd6, existing launcher
/tmp/ytr-w03-def-rebase.DfdiSrGk; five source checks, original failed
manifest, before evidence, DB backup and AST checks passed. Recovery
manifest /srv/ytr/runtime-history/w08-closed/f-resume-v1/recovery-manifest.json,
reported SHA-256 c68a493eb7439050bd4eeedc1e3fa691e78b943b4d1c6301fc0eef11f6cb8420.
Raw target manifest not independently retrieved by assistant.
Original manifest and before digests match prior approved values.
Steps F_RESUME_INTENT, F_INGRESS_INTENT, STOPPED_REVIEW_NO_RETRY.
Checks empty; ConnectionRefusedError / REVIEW_REQUIRED; exit 2.
failure_ingress_stopped=true, failure_live_off_verified=true.
All five returned execution counters zero; live_execution_authorized=false.
Attempt consumed; F01-F12 not accepted. D/E not replayed.

Actual tls_review autosave_matches_fenced_config=true,
adapted_delta_bytes=156, saved_bytes=1512,
historical_file_level_parity_proven=false. This passes the narrow
stopped-state attribution gate and explains observed aggregate size
increase (1356 -> 1512 config bytes, total 6939 -> 7095).
Do not infer exact historic file-level parity or final active TLS
parity; post-start checks were not reached. Original manifest preserved.

Exact F V1 source at lines 166-170 starts Socket and Caddy via
systemctl enable --now then immediately calls original h.web_accept.
No TCP readiness wait. Original request connects to 127.0.0.1:443
with SNI/HTTPS trust. ConnectionRefusedError with no F10 implies
web acceptance did not finish; exact request stage not recorded.
A startup-readiness race is plausible, not confirmed. Caddy early
exit, binding failure, or later listener loss also possible.
Need focused read-only unit/journal timeline around tls-stopped.json
and recovery manifest mtime, current stopped state and TLS metadata
comparison against saved stopped baseline; never emit raw logs/secrets.
Do not rerun full preservation inventory or service starts solely
for diagnosis. No new recovery authorization; retain both consumed
attempt directories. Any future F-only correction must preserve
readiness and TLS gates, use new evidence directory, and obtain
separate owner approval. No product or Ops changes in this record.
CI502 frozen; actual YouTube/AGY/Usage prohibited; W04/Main/release HOLD.

#### W03 F ingress diagnostic: missing readiness gate and reviewed autosave drift

Owner returned ytr_w03_f_ingress_diagnostic_v1,
EXISTING_FAILURE_READONLY_ONLY, W03_F_INGRESS_DIAGNOSTIC_COMPLETE.
Recovery manifest and original evidence hashes reported MATCH.
Six-second journal window, 16 classified events, none flagged
error priority. UTC 2026-12-30: socket listener 02:01:32.288385;
Caddy systemd STARTED 02:01:32.611902; Caddy listener event
02:01:32.651430 (+39.528 ms); CADDY_READY and AUTOSAVED
02:01:32.652736 (+40.834 ms); Caddy shutdown
02:01:32.925444; normal STOPPED 02:01:32.929673.
No recorded binding failure, main-process failure or auto-restart.
No Web or Worker classified startup event. Unit Result success,
Caddy/Web/Worker NRestarts=0, no daemon reload required.
All four units inactive; socket/Caddy/Worker disabled, Web static,
no current TCP 443 listener, Live OFF and Worker disabled.
No retry. Underlying journal and raw VPS evidence not independently
retrieved by assistant. Exact connection-refusal timestamp/request
stage unknown. Startup race strongly supported, not conclusively
timed. Exact CI502 Caddy unit has no explicit Type (simple);
F V1 lines 166-170 enable/start socket and Caddy, immediately call
web_accept. Missing application readiness gate is a confirmed
implementation gap, without product or unit defect demonstrated.

TLS stopped-after-failure comparison against f-resume-v1/
tls-stopped.json: entry set equal, exactly one changed entry
(autosave.json), zero non-autosave changes, saved config matches,
resume_tls_parity=true. Aggregate 16 entries / 7095 bytes,
metadata-only digest
33f2872f153cfb41c4c86d5f2861622006a5afe692d0e99d7570990eb826d8d8.
Prior reviewed stopped aggregate was 1227adbfdcd96831678ed6a75fdd57b3c9f4805db60d2e1be8793df58233966b.
This supports permitted config autosave metadata change on the
second attempt; historical pre-D/E file-level equality remains
unproven. Do not overwrite old baseline or broaden TLS exception.
F V1 hard-coded prior aggregate now stale.

Proposed W03-F-RESUME-V2 (not yet approved or implemented):
reuse pinned F V1 core and original DEF read-only inspection;
bind both failed manifests and original evidence, verify prior
tls-stopped.json aggregate against reviewed V1 baseline, enforce
V1 per-file parity to current reviewed aggregate and exact
autosave semantic/delta predicates. Use distinct f-resume-v2
directory, no D/E replay or old attempt overwrite. Add bounded
monotonic readiness deadline after one socket/Caddy start, check
unit activity/identity and loopback 443 listener ownership, then
verified TLS/SNI/unauthenticated GET health expecting 401.
Only transient connection refusal during startup may be polled;
no retry of auth/TLS validation, unexpected status, service
failure or full operation. Record readiness duration/stage,
safe error and state evidence before cleanup; retain original
web acceptance and all F gates. Review additional confirmed
post-start contract defects offline; no speculative broad relax.
Mock and local delayed-listener fixture tests required; actual
target readiness and F01-F12 remain pending. No new VPS actions
or actual recovery authorization. Original D/E and both consumed
attempts preserved. CI502 frozen; Worker inactive/disabled,
Ingress stopped last verified, Live OFF; W04/Main/release HOLD.

#### W03-F-RESUME-V2 approved readiness correction and offline verification

Owner approves implementation, reviewed TLS baseline correction,
remaining F contract inspection, offline tests including a real
delayed listener, and GitHub storage. Actual VPS recovery,
YouTube/AGY/Usage execution prohibited. No D/E replay or rollback,
CI502 product/unit changes, credential or certificate operations.
Both consumed attempts and original evidence remain immutable.

Ops-only commit 7d3fe2fe0766476d87a1fb2e60af0b273f9b52fe,
tree 773f63450607d223cdfced03b36d8a1bf6562e3c,
parent 829a0a63e0acfa0e112b7b0e2df81aeae3d87dd6.
scripts/ytr-v2-w03-f-resume-v2.py: 186 lines, 14299 bytes,
blob 7068ee72ea2b322543c9a06d9e0031092e4a7183,
SHA-256 2ec63c993c7be938b86dabe93dbe29ea82bd7f9c6d279f8eecde9420befae0b7.
scripts/test_f_resume_v2.py: 111 lines, 12138 bytes,
blob e9e577b7f2cf6c7652cb2e7af9edd5e0b9a26f03,
SHA-256 b6302601b98b2aac2cb937d8c623920557e7142ec420c876f736a21274240d90.
Exact locally tested Git blobs confirmed via API and Raw.
Two new files, 297 added lines, zero existing files changed.
Original F V1/DEF/Rebase/A/W07 sources retained.

V2 loads exact F V1 source; reuses original preflight, bindings,
snapshot, preservation, TLS parity, saved config, live_checks,
and original web_accept. Both failed manifests pinned. Prior F V1
manifest c68a493eb7439050bd4eeedc1e3fa691e78b943b4d1c6301fc0eef11f6cb8420,
exact failed scope/counters/TLS review, and original failure and
before/backup evidence bound. Read prior tls-stopped.json,
require root private regular file and reconstruct previous inventory
digest 1227adbfdcd96831678ed6a75fdd57b3c9f4805db60d2e1be8793df58233966b;
require reviewed current aggregate 16 entries/7095 bytes/digest
33f2872f153cfb41c4c86d5f2861622006a5afe692d0e99d7570990eb826d8d8,
original per-file parity except autosave, actual autosave delta,
exact semantic/size checks. In-memory V1 baseline only rebased.
Prior full metadata file digest captured at preflight and rechecked;
its extra inode/ctime fields were not independently pinned by
historic aggregate. Historic TLS file-level parity still unproven.
No private-key contents read or raw credentials exported.

Single start of socket/Caddy; monotonic readiness budget 30s,
poll spacing 250ms, unit state and Caddy PID/InvocationID stable,
NRestarts=0, Worker inactive/disabled; check 443 listener ownership,
loopback TLS CA+hostname verification and unauthenticated GET
health 401. Only missing listener/connection refusal polled;
unexpected HTTP, TLS, timeout, foreign listener, unit failure or
identity drift fail immediately. Remaining deadline applied to
subprocess and connect/handshake/HTTP operations; no overall
hard process kill or service retry. Final Caddy identity/listener
ownership rechecked. Preserve original authenticated Web/GET
history/result/ZIP and harmless POST 405 checks and F01-F12 gates.
Source reviewed remaining F contracts (config, pin, archived index,
C6, dependency/resource, DB/research, Web UID/socket, Fail2ban,
journal, TLS, evidence). No additional proven target product defect.
No claim of actual systemd/Caddy integration or all possible
latent defects removed; inherited checks retained.
New f-resume-v2 evidence directory only; prior paths immutable.
Readiness trace duration/polls/refusals/stage, safe web stage,
error phase/code and pre-cleanup unit snapshot recorded; separate
stop attempts and Live OFF verification, no automatic retry.

Local Python 3.13.5 AST PASS; new V2 21/21 (0.727s), F V1 23/23
(0.119s), Rebase 15/15 (0.018s), total 59/59. Actual local TLS
fixture uses ephemeral loopback port, temporary one-day trusted
localhost cert, delayed listen 150ms, observed real connection
refusals and later verified TLS + HTTP 401; no external traffic
or actual VPS certificate operations. Other tests fixtures/mocks:
listener ownership, unit drift, timeout, TLS/HTTP fail-fast,
prior binding/metadata rebase, plan no execution, individual F
flags, failures before and after ingress, preservation evidence.
Not full CI502 Windows/Ubuntu rerun; no real target F acceptance.

Status W03_F_RESUME_V2_OFFLINE_ACCEPTED_BOUNDED.
Future pinned launcher may reuse four original helpers and F V1,
download only V2; separate explicit owner approval required before
--resume-f-live-off, TTY phrase W03-F-V2-CI502-LIVE-OFF. No target
launcher executed or authorized here. CI502 frozen, D/E complete,
last verified Live OFF and Worker/ingress stopped, W04 HOLD,
Main unchanged, PR43 unmerged, release HOLD.

#### W03-F-RESUME-V2 owner approval: one bounded F-only target recovery

Owner explicitly approves one F V2 recovery attempt; repeated identical
messages do not increase attempt count. Fixed Ops commit
7d3fe2fe0766476d87a1fb2e60af0b273f9b52fe, tree
773f63450607d223cdfced03b36d8a1bf6562e3c. Preserve CI502 frozen
product, completed D/E, both failed manifests, W08 and research
assets. No D/E replay, Worker activation, Live ON, real YouTube,
AGY or Usage calls, credentials, Main merge or release.
Single PuTTY launcher putty-w03-f-resume-v2-live-off.sh,
SHA-256 52e5cabd118c87dd5af0e08e54c58ef36eeecefe4a6a93b170d27f0f16680302.
Reuse existing /tmp/ytr-w03-def-rebase.DfdiSrGk and five original
helpers (DEF/A/W07/BC Resume/F V1); download only V2 if absent
from immutable Ops commit. Verify both failed manifests, before
evidence and DB backup hashes; source identity and AST check.
No overwrite (ln -T); existing f-resume-v2 path blocks.
V2 SHA-256 2ec63c993c7be938b86dabe93dbe29ea82bd7f9c6d279f8eecde9420befae0b7.
Local exact source/test hashes and Git blobs checked; API/Raw
V2 equal. Outer and inner Bash syntax PASS. V1/V2 44/44 local
tests rerun PASS (0.440s), including real delayed localhost TLS
listener. Prior 59-test result retained, Rebase not rerun this time.
No real VPS/systemd/Caddy execution performed by assistant.

Invoke only --resume-f-live-off on V2. Interactive phrase
W03-F-V2-CI502-LIVE-OFF and existing Web password; internal
preflight and 30s monotonic readiness gate. No separate plan,
no whole-operation retry. Preserve 401/405 and authenticated
read-only Web acceptance, F01-F12 and final live-off checks.
Successful collection status V2_W03_F_RESUME_V2_COLLECTED_REVIEW_REQUIRED;
return original safe manifest output and SHA-256 for independent
review. Failure status W03_F_RESUME_V2_BLOCKED_REVIEW_REQUIRED
or preflight block; do not retry or restore Live ON. If interrupted,
inspect state before further actions. Actual acceptance pending;
no guarantee of real target integration. W04 HOLD; PR43 remains
open/unmerged; Main and release HOLD. No product or helper code
change in this approval record.

#### W03 final bounded target acceptance: F Resume V2 completed

Owner returned the single approved F V2 target execution output.
All six source hashes, original transition manifest, prior F V1
manifest, before evidence, DB backup, AST checks PASS. Only V2
downloaded; existing five helpers reused. Ops pin
7d3fe2fe0766476d87a1fb2e60af0b273f9b52fe.
Recovery manifest /srv/ytr/runtime-history/w08-closed/f-resume-v2/recovery-manifest.json,
SHA-256 5a227ee6775244673f98a8ce59a616535bb3c876a05fd3ab67702368597be9d8.
Assistant reconstructed returned JSON using original jbytes
contract (2210 bytes) and independently computed matching SHA-256.
This is returned-content integrity, not independent VPS access
or signed remote attestation. Exact pinned V2 blob
7068ee72ea2b322543c9a06d9e0031092e4a7183 re-read through API and Raw,
contents equal. Manifest schema, candidate pin/tree, all 12 exact
true F flags and ordered step sequence match source contract.
F_COMPLETE, V2_W03_F_RESUME_V2_COLLECTED_REVIEW_REQUIRED,
LAUNCHER_EXIT=0; errors empty.

Prior failed manifests unchanged and bound:
transition fd073e2faac0009adb4d60675a5b6747286721c7fdbff699784445117672d716;
F V1 c68a493eb7439050bd4eeedc1e3fa691e78b943b4d1c6301fc0eef11f6cb8420.
Prior TLS stopped evidence SHA-256
11083698b6339022f6fbee03162f8f765a3a15bc7b9dce4e5a8a0c4b9eaa7460.
Before evidence 4d28dd5fbd03c78082865b37566d3ef24b0cc040fc9066a7a312b6928d0bbc0a,
DB backup cb886a0ff8ebf73ad3b3835e3d7c4d8b157753ce3761b25c604c1adc6b36fa32.
New readiness stage READY, polls=1, refusals=0,
listener_missing=0, elapsed_ms=149.335 (gate duration, not entire
startup or HTTP latency). Web stage ZIP, F10 passed original
401/health Live OFF/405/history/result/existing ZIP digest checks.
No preservation differences across nine non-TLS sections;
original protected/report parity passed. F07 DB physical/logical
and F08 ledger/exports/research preserved; original code/records,
configuration, dependencies and index binding checked. F04/F09
and final observe show Worker inactive/disabled, Socket/Caddy
active/enabled, Web active, Fail2ban active, Caddy identity stable,
listener owned and direct backend socket auth denial. No reported
priority 0..3 unit journal entries within checked interval.
All returned provider/AGY/Usage/video/credential counters zero,
live_execution_authorized=false. Counters describe bounded helper
contract, not independent network monitoring.

TLS attribution maintained: adapted delta 156 bytes, saved 1512,
semantic equality true. Autosave metadata changed=true; V2
per-file parity passed for all non-autosave entries.
After aggregate 16 entries / 7095 regular bytes, metadata-only
digest ac51b98a48b8dc77d83c16fb4624e810a2a5e2f8d0d4307606fccad51c03eb2e.
Historical file-level parity remains explicitly unproven.
New reported evidence hashes:
after.json and observed.json both
c395393f7b0d34ba1d8e41e91d8e3ba3f87e83c36b54f63880b1e9867c44afd0;
tls-stopped.json 3ced9ab5a137cb89536b72cacb70c306d988c275d35c5cdf50dc7a982ee3ed78;
tls-active.json afa79b5e18b05b240eb4ea207b4db708a977bb175413a3f81e18f1bc3a3738d9.
Underlying four files not separately retrieved/rehash-verified
by assistant. No new raw TLS or secret export requested.

W03_FINAL_TARGET_ACCEPTED_BOUNDED: A-C prior bounded acceptance,
D/E completed, F V2 12/12 accepted on returned evidence.
Last verified operating state CI502 LIVE OFF, read-only HTTPS
ingress active, Worker inactive/disabled, historical W08 closed,
existing research and DB preserved. No further W03 replay, plan,
synthetic rerun, or repair justified by returned result.
V2 approved recovery attempt consumed successfully.
CI502 product and Ops pins unchanged; Main unchanged,
PR43 open/unmerged. CI521 last observed in progress; no new CI
acceptance inferred. W04 credential enrollment/live execution
requires separate approval and updated minimum plan; actual
YouTube/AGY/Usage still prohibited. W05-W08 new-scope acceptance
pending, MAIN_MERGE_PROHIBITED and RELEASE_HOLD retained.
No target action, product or Ops change in this governance update.

#### Offline precheck diagnostics, W04-W08 gap analysis and process proposals (2026-12-30 KST)

Branch agent/ytr-development, created from 431176c8 by owner instruction.
PR43, its branch, Main, CI502 pin 73088adb and Ops pin 7d3fe2fe unchanged.
CI502..431176c8 changes only this file, so product source equals CI502.
No VPS, YouTube, AGY, Usage or credential operation in this work.

Corrected inside the approved W02 paths (safe stage/error diagnostics):
(A) Disk floor, low-memory headroom and existing-job conflict were all
stored as PRECHECK_FAILED, so a failed bounded attempt did not show its
cause. The three existing stable codes now reach the job record and have
Korean labels. Other exception text still collapses to PRECHECK_FAILED.
This covers the preparation stage only. Low memory after plan approval is
still stored as OPERATION_STOPPED_NO_RETRY with zero attempts, as before.
(B) activate checked total swap, but the Worker guard also needs 256 MiB
MemAvailable and 1 GiB SwapFree. Activation could therefore issue the
one-time slot and the Worker then block the video before any network
access; submit returns the old row for that video, so it cannot be used
again. activate now checks the same floor before issuing the slot.
No limit, retry, approval, schema or workflow change.

W04 blockers found by reading source and accepted W03 evidence (not run
on the target):
1. The deployed W03 ingress answers every non-GET/HEAD request with 405.
   Web submission and plan approval are POST. No product or Ops tool
   removes this fence.
2. admin --verify expects 403 for its cross-origin POST, gets 405 behind
   the fence and stops with HTTPS_STATUS_MISMATCH.
3. W03 F confirmed preflight.json absent, and activate requires it, so
   fence removal must come before verify and activate.
4. verify and activate both observe Usage; W04 approval must include it.
5. Credentials are not enrolled. Enrollment needs all YTR units stopped.
Proposed minimum W04 order, one approval for the whole stage:
status (memory, swap, disk) -> stop units -> youtube-auth-init/register ->
restore the unfenced Caddyfile with backup and validation -> start ingress
-> verify -> activate one new owner video -> U3 to WAITING_APPROVAL ->
separate exact-plan U4 approval -> accept -> Live OFF.
Preconditions for that order:
- verify needs --reuse-job with an existing job whose Export is at least
  100 MB (recorded ZIP 103,890,957 bytes qualifies), and adds a reuse row
  to the Web DB.
- verify ends with two owner attestations: PC/mobile HTTPS and firewall,
  and low-memory offline quality and resources. No record of the second
  one for the CI502 pin was found; the owner must have that evidence first.
- Submit no video between fence removal and activate. Submission does not
  check Live OFF, so it would leave a queued row: activate then stops with
  QUEUE_OR_HOLD_PRESENT and that video no longer counts as new.
Recommendation: run W04 on the deployed CI502 pin and check status values
by hand, then ship this correction with the W05 candidate. That avoids an
extra target transition only for diagnostics.

Remaining stages:
W05 not started: no low_memory_v2 in source; config, engine and
media_retention fix one chunk, 300 s and one attempt. Offline work is
possible without the target but needs its path/scope approval.
W06 depends on W05 and on measured target disk and memory use.
W07 LOCAL_MP4 import is independent of W05/W06 but gated after URL PASS;
DB migration and paths need approval.
W08 final regression and extended URL acceptance follow all of the above.

Process proposals (NOT approved, nothing below is implemented):
P1 One approval per W stage, covering bounded repeats of steps that make
   no provider request and change no evidence. Provider calls, AGY plan
   approval, credential changes and deletion keep separate approval.
P2 Documentation-only commits run the public source audit only. After
   CI502, 20 documentation-only commits started 20 full Windows/Ubuntu
   runs (503-522): 8 passed, 12 were cancelled, about 261 minutes total.
P3 Allow the owner to resubmit a video whose job is BLOCKED with zero
   attempts by a purely local precheck before any network request.
   Everything after the first request keeps no-replay.
P4 Record each target run once: result, manifest hash, next step. Do not
   restate unchanged history in every approval entry.

Verification of 906627e: CI523 (52734134394) passed the public audit and
1054 tests each on Ubuntu (10 skipped) and Windows (28 skipped). Independent
review YTR-W02-DIAG-01-REV returned PASS with no code defect: reverting the
fix fails the new tests, and 160 meminfo combinations gave the same result
in activate and the Worker guard. Its three document findings are included
above. Offline evidence only; the target was not contacted.
Scope note: FINAL_SCOPE approves W02 "on PR43 only". The owner later named
agent/ytr-development for autonomous development inside existing approvals,
but no entry extends W02 to it by name. This correction is not in PR43 and
needs owner confirmation before it is moved there.

#### YTR-AUTONOMOUS-COMPLETION-V1: W02 rest and W04-W08 offline candidate (2026-12-30 KST)

Scope: last section of FINAL_SCOPE. Branch agent/ytr-development from
9207219. This also settles the scope note above: the owner accepted 906627e
and 9207219 on this branch. P1-P4 are adopted. The earlier recommendation to
run W04 on the CI502 pin is withdrawn; W04 waits for this candidate.

Product:
- low_memory_v2 profile: up to 1800 s in up to 6 sequential chunks, one
  attempt per chunk, 1024 MiB source by default. low_memory_v1 unchanged.
- Web DB schema 2. An old database is backed up beside the original and
  converted in one transaction; existing jobs keep their IDs and results and
  get external_stage UNKNOWN.
- external_stage is written before each metadata request, download and AGY
  submission. Free disk is checked before the metadata request and again
  before the download. A job stopped at NONE can be registered again.
- One failed chunk no longer loses the others: captured chunks are exported.
  The owner can approve the chunks that were never sent. An uncertain chunk
  sets a hold that stops the queue until the owner releases it.
- MP4 upload with content SHA-256 as identity, streamed to disk. Not
  available on low_memory_v1 or while an acceptance video is set.
- Media retirement covers all chunks of a job and uploaded copies.
- resource_check: offline encode/export of a synthetic video of chosen
  length and size, reporting SSIM, time and peak disk use.

Operation tools (details in VPS-MAINTENANCE.md): GET/HEAD fence on and off,
activation that returns to Live OFF when a step fails, --deactivate,
--services-stop/--services-start, --readiness, --measure, --upgrade with
backup and rollback, reuse of the largest stored Export in --verify.

CI: the changes job decides full or documentation-only, ci-gate always
reports. A documentation-only run is never accepted for deployment.

Not proven by this work: real server behavior, YouTube access with or
without credentials, AGY results on real video, memory and quality on the
target. Synthetic data only; no VPS, YouTube, AGY, usage or credential
operation was performed.

#### YTR-CI528-VPS-OPERATION-V1: stage 1 operation on the VPS (2026-12-31 KST)

Result: STAGE1_OPERATION_ACCEPTED_LIVE_OFF. No open defect. This replaces the
CI502 pin as the operating baseline.

Baseline:
- Commit 928a570091f9fc8251cde4c72500fe092bad4c6e
- Tree 6bebefd835c83635a1a25352bb52faed5c669057
- CI528, run 52793169790: 1,255 tests each on Windows and Ubuntu, 0 failed
  (51 and 13 skipped)
- Previous pin 73088adbd209d3356d87283a6afc6712c12e55d6
- Profile low_memory_v2, Web DB schema 2, Live OFF, Worker stopped and
  disabled, ingress GET/HEAD only
Later documentation-only commits on this branch do not change the installed
pin.

Target runs, once each, all exit 0 (KST):
- 03:35 upgrade: UPGRADED_LIVE_OFF, no rollback.
- 03:37 measure, synthetic 1800 s / 1024 MiB, no network and no AGY: passed.
- 11:36 verify, run by the owner: AGY usage observed, stored Export
  downloaded again with matching hash (103,890,957 bytes, SHA-256
  a0e776f7dce02cf63c725469a9397c8a3e26ffb8814ae95a02856ff6dea4fdba), both
  owner attestations recorded, live_execution_authorized false.
- 11:41 final readiness: all 12 checks PASS, including DB integrity, queue,
  disk, memory and preflight. Free then: memory 1,238,323,200 bytes, swap
  4,216,676,352 bytes, disk 29,725,544,448 bytes.

Measured on the target (2 CPUs, 1,691,455,488 bytes RAM):

| Item | Value |
| --- | --- |
| Total time | 3,651.796 s |
| Encode per 300 s chunk (6 chunks) | 486-515 s |
| SSIM | 0.9113-0.9115 |
| Export | 117,662,829 bytes, 180 PNG, 98.955 s |
| Peak disk use | 1,423,201,884 bytes |
| Peak memory / swap of the unit | 1,253,097,472 / 20,381,696 bytes |
| OOM events / kills | 0 / 0 |

Independent review YTR-CI528-OPS-REV (read-only, after measure and before
verify): PASS, no defect.

Limits of this evidence:
- The measure verdict line was outside the journal lines the operator could
  read. PASS follows from exit 0, which the tool returns only after checking
  status and oom_kill; verify checked the stored result again.
- SSIM is for synthetic video. The tool floor of 0.5 only detects broken
  video. Legibility of real lecture text is not measured.
- The Worker unit has no memory limit. Memory during an AGY run is unmeasured.
- The upgrade backup was not inspected; the tool creates it before any change.
- Readiness always prints usage_current, paid_credits_off, exclusive_account,
  agy_login and youtube_access as UNVERIFIED. AGY login worked for the usage
  query at 11:36. The other items remain unverified.

Not performed: YouTube request, credential enrollment, AGY extraction, Live
ON, main merge, release. Next, each needing owner approval: enroll YouTube
credentials, then accept one real video of at most 300 s and 512 MiB.

#### YTR-FINAL-ACCEPTANCE-PERFORMANCE-V1: one capped encode per chunk (2026-12-31 KST)

Cause of the slow preparation, measured on the target (2 vCPUs, FFmpeg 6.1.1):
FFmpeg takes 99.5% of chunk preparation. With several chunks, the first
attempt was an uncapped CRF15 encode that ran to the end before its size was
checked. For synthetic 300 s video it passed 14.8 MB after 18.4 s, ran for
309.5 s and was thrown away; the capped retry then took 213.6 s.

Change:
- The first attempt is already capped: libx264 veryfast, CRF15,
  rc-lookahead 30, trellis 1, maxrate R, bufsize 10R, with
  R = (14.2 MB - audio) / (length + 9 s). x264 starts with the buffer 90%
  full, so this bounds the video. The 13 MB, 12 MB and two-pass attempts stay
  as fallbacks; they shrink only the video. The 14.8 MB check is unchanged.
- AAC audio up to 192 kbit/s is copied with -copypriorss:a 0. Without that
  option, a player that ignores edit lists plays the audio about 5 s late.
- The audio share of R is the size of the packets inside the chunk. Review
  showed that the file average fails when the sound sits in one chunk: with
  600 s of silence and then 300 s at 128 kbit/s, all four attempts exceeded
  14.8 MB. The same file now fits at the first attempt (13.98, 13.98 and
  14.07 MB, FFmpeg 6.1.1 on Windows). A chunk with at most two audio packets
  is re-encoded, because a copy could leave it without audio.
- Low-memory preparation uses 2 decoder, 3 encoder and 1 filter threads.
- MANUAL_MEDIA_POLICY has a new name. Jobs of the previous policy stay
  readable and exportable.
- Resolution, frames, chunk boundaries, prompts and image settings are
  unchanged.

Encoding time and SSIM (luma: mean / lowest 1% / minimum) of 300 s synthetic
video on the target:

| Input | Before | After |
| --- | --- | --- |
| Lecture, single chunk | 195.1 s, 0.99755 / 0.99156 / 0.98398 | 120.9 s, 0.99965 / 0.99880 / 0.99836 |
| Lecture, several chunks | 373.3 s, same clip | 120.9 s, same clip |
| Test pattern, several chunks | 523.1 s, 0.92525 / 0.91270 / 0.90535 | 158.9 s, 0.92998 / 0.91514 / 0.90868 |
| Still slides, several chunks | 149.9 s, 0.99997 / 0.99992 / 0.99985 | 107.5 s, 0.99990 / 0.99965 / 0.99871 |

Still slides lose a little SSIM because their uncapped encode used to fit.

Rejected after measurement or review: two-pass first (slower, larger than its
target on lectures), preset faster, longer buffers, two chunks in parallel
(0-5% faster, 76% more memory), overlapping preparation with the AGY wait (it
changes the approval contract), 10 fps (drops frames) and a faster PNG level
(18% larger files).

Known limit: a low_memory_v2 upload whose preparation failed under the previous
policy cannot be registered again (RETENTION_SHARED_SOURCE). The target has no
such upload: CI502 could not prepare uploads and CI528 was never Live ON. The
retention check was therefore not relaxed. Consider this case before renaming
the policy again on an installation that has been Live ON.

Not yet shown: the installed product on the target with this change, later
chunks of a long video, real lecture video, and AGY results. The CI528 pin
stays the operating baseline until an upgrade is recorded.
