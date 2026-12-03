# Final product scope lock (v1)

Status: ACTIVE / LOCKED. Owner instruction: 2026-12-03 (KST).
Canonical remaining scope for PR #31, branch feature/wp1-research-batch.
This replaces the sequencing and open-ended work lists in earlier roadmaps.
It does not change historical evidence, source fidelity requirements, the
frozen safety boundary, or authorize any network, model or runtime operation.

## 1. Fixed product and finish line

One authorized YouTube URL (or an authorized local MP4) in; one chronological,
source-faithful, reviewable audiovisual evidence bundle out. Cover the full
physical duration: audible speech, visible slide/text, code and terminal
commands/results, equations, tables, charts, diagrams, meaningful on-screen
changes. Preserve original evidence, actual time, uncertainty and missing
intervals. No summary/translation as a substitute; no hidden text, invented
data, inferred actions presented as fact, or guarantee of every pixel/word.
One video/job, local private runtime, existing CLI. An unreadable or missing
item is marked, not counted as successful extraction. Release may only
describe scope actually accepted; a blocked route or failed quality target
does not become PASS by reducing the denominator.

## 2. Completed foundation: maintenance only

| Reference | Evidence and scope |
|---|---|
| CI #303 | 9e289cf08fe0f3dda0beb01c60961d5ff18e5b86; frozen historical WP4/WP5 offline runtime |
| CI #308 | bf2334630f7b391f827878d8c477d4e9e3ff782c; Gate 0 adapter; Gate 0 local acceptance CLOSED, vendor trust UNKNOWN |
| CI #316 | b21ab6c5acf6078039d56b388aa1837fb724d575; Windows 848/848, Ubuntu 838 + 10 skips; product foundation |
| CI #319 | c67cde7105b057371a443cd70202feba10f3a10a; run 47035884605, attempt 1, checkout f3194681d7a0b6f3100b1fdb7634b5f78053f75b; latest verified quality evaluator v2 |

CI #319: all three jobs SUCCESS, Windows 860/860 (694.423s),
Ubuntu 850 PASS + 10 expected Windows-only skips (113.368s), 46 AV
and 12 quality tests including both fixes PASS on each platform, 194
public files/0 violations, all existing preflights PASS, no logged warning.
Raw acceptance JSON digests independently recomputed:
Windows (21118 bytes)
6ced25455b3c198c9faf63f52af86de945ed8a5595c937cdad081f94f890a1dd
Ubuntu (2470 bytes)
e5520a249e60730dadca3614d2677174367946c85a1cee89d9cc83700adcf982

Do not redevelop: URL/ID and local/cache input, acquisition contract/receipt
and local stream-copy mux, source hash/PTS checks, adaptive frame index,
exact PNG reuse, local OCR TSV/geometry interface, bounded jobs, checkpoint/
pause/resume and cooperative lock, chronological Markdown/TXT/JSON/CSV
bundle and no-clobber manifest, basic extract-video/status/pause/resume/export
CLI, gold fixture and evaluator v2 (including table cell coordinates and
incomplete speech rejection), WP4 windows and WP5 approval/ledger/failure
preservation. These are offline-foundation passes, not actual site, OCR,
specialist, long-video or speech acceptance. Preserve all old tests and
historical evidence. No extra foundation work unless a concrete failure
blocks one of R01-R06 below; only the smallest affected fix and regression
test, within allowed paths. A defect outside allowed paths requires owner
approval; do not bypass by rewriting another module.

## 3. The only remaining work IDs

R01-R06 are exhaustive, not a backlog seed. No new work IDs, milestones,
goals, model routes, subprojects or optional features. R01-R03 can proceed
offline; R04 decision can be evaluated in parallel without connecting.
R05 follows R01-R04; R06 follows R05 and separate actual-operation approval.
Stop at each exit, do not expand testing after a pass without a concrete
regression. A failed exit stays open, or becomes BLOCKED with evidence and
the exact owner decision needed. A task is not DONE merely because code
exists or mocks pass. Record per-ID evidence and status in DEVELOPMENT.md
(append only); the canonical scope below stays unchanged.

### R01 - Close only material visual extraction gaps (P0-B/C)

OPEN. Reuse av_visual, av_extract, av_structure and av_bundle. Select a
single offline local recognition stack: benchmark the existing Tesseract
baseline and one layout candidate (PaddleOCR PP-StructureV3 from the
previous roadmap) on the same bounded held-out samples. If an engine
cannot be installed/run or is incompatible, report the blocker; no
unbounded alternative search. Add only the missing specialist component
for a required type if the selected stack cannot meet the target.
Prefer built-in/local deterministic geometry when sufficient. Pin
dependencies/weights and record engine versions; no implicit downloads,
cloud OCR, or remote model calls. Local package/weight installation in an
approved environment is separate from this plan; do not modify user PC
without consent. Benchmark only what is needed for selection.

Deliverables (all required for the original content types):
- Screen/slide: legible Korean/English text and regions, reading order,
  title/body and visible reveal/revision linked to original frame/crop.
- Code/terminal: exact legible lines, visible indentation/file/line labels
  when present, unique scroll/edit overlap, commands and outputs separated;
  no executing code or reconstructing hidden lines.
- Formula: region and original image, visible symbols and LaTeX candidate
  for fraction/script/matrix/linear math when supported, ambiguity explicit.
- Table: cell coordinates, header/units and visible spans, missing cells,
  CSV/JSON and image; do not guess cell values.
- Chart: type, observed axes/scale/legend/labels/numbers. Digitize only
  supported calibrated visible series with uncertainty, not invisible raw
  source data. For uncalibrated chart, retain image/labels and mark unknown.
- Diagram/UI: visible elements and observed links, meaningful before/after
  changes and timestamp/evidence. No general action-understanding engine
  or inferred operator intention. Unknown semantics stay unknown.
- Add native-resolution crop reference, transform/bbox, extractor version,
  raw/normalized content and uncertainty only where missing. Address
  brief/localized changes or VFR only if the required fixture/benchmark
  exposes missed evidence; no new scene-detection research sweep.

Exit: each required type has a functioning local path with actual engine
output on R02 fixtures, not just a declared type, mock, heuristic label or
placeholder. Record actual missing/unsupported items. Meet R02 applicable
targets, or record specific failure and fix only that failure. No extra
general-purpose recognition features.

### R02 - Minimum objective quality and performance evidence (P2-H offline)

OPEN. Extend the existing av_fixture/av_quality, not a new evaluation
framework. Minimum corpus: three compact generated fixture groups
(lecture/reveal with Korean and English; coding/terminal scroll and edit;
math/data with fraction/script/matrix, merged table, linear/log chart,
diagram), including brief overlay, no-audio and irregular PTS/boundary
case; reuse existing corrupt-input and injection-as-data checks where
sufficient. Include a short independent known-speech reference (local
recorded/synthetic speech only if authorized and identified as such).
Use existing 16s fixture for regression; do not multiply similar cases.
Three authorized representative videos (lecture, coding, math/data)
with independently human-reviewed held-out samples; mixed Korean/English.
Reuse one of these for a long local performance run and any later actual
acceptance where identity and scope match. No downloading or obtaining
private media without separate approval. Gold remains out of extraction.

Use current evaluator v2; extend only required missing metrics: actual
salient-state recall (not color marker), legible region text, code lines,
formula symbol/token, explicit table cell/spans, chart labels and calibrated
numeric tolerance, observed diagram links; distinguish precision, recall,
unknowns and abstentions. Evaluate each video/type, not pooled-only.
Choose calibrated chart tolerance from measured tick/pixel resolution
before scoring (record method; uncalibrated numbers not accepted). Check
zero critical invented content by independent review. Retain source hashes,
denominators, raw CER/WER and actual measurements (elapsed, peak memory
if available, disk, retained gaps); do not invent a throughput SLA.

Locked minimum targets from existing roadmap:
- Physical partition and evidence-link/hash integrity 100%; zero unmarked
  decode/missing intervals, zero unauthorized dispatch/replay; zero critical
  fabricated content in reviewed sample.
- Screen normalized CER <=5% on legible gold; speech normalized CER <=10%
  on reviewed exact windows (plus complete states, no missing/unmatched);
  report raw CER/WER. Speech target only scored on audio sources.
- Salient visual state recall >=95% for defined states visible >=1s;
  shorter separately reported. Exact visible code line, formula symbol/
  token, table cell, chart axis/legend/visible label >=95%; report precision
  and recall separately. Retain existing 95% precision/recall per applicable
  typed evaluator class (slide, code, formula, table, chart, diagram);
  specialist chart coordinate scoring is calibrated tolerance, not exact
  invisible raw points. No empty applicable denominator passes.
- One actual local representative long video covering at least two
  contiguous 300s speech windows (>=600s); verify bounded resources,
  no unmarked gaps, pause/resume and verified export. This is not proof
  of 24h/4K maximum capacity. Report actual parameters; fix only failures
  that prevent this required run.

Exit: generated fixtures and actual local engine tests plus three
representative human-gold evaluations for applicable visual targets and
the one long local run are evidenced. Speech scores require R04/R06 as
applicable; keep them explicitly pending rather than faking a pass.
No real benchmark can be replaced by a mock or a green test count.
If inputs/engine weights or human gold unavailable, BLOCKED and request
only the missing input/approval.

### R03 - Finish single-video integration (P1-E/F/G offline)

OPEN, limited integration delta. Reuse the five existing CLI commands,
existing source/receipt/job/checkpoint and bundle schemas, 300s default
and 120s quality speech profiles, zero overlap; reuse compatible verified
archived speech without altering old bytes. Bind selected local extractor
identity/weights and per-type evidence into job/manifest and reuse checks.
Keep speech vs visible content vs inference separate; align actual windows
and PTS, explicit missing regions and review queue. Provide existing
report.md, transcript.txt, timeline.json, structure/type JSON, table CSV,
calibrated chart CSV if available, images, quality and manifest. No new
output formats or front end. Fix only user-blocking CLI defects, including
a real python -m ytresearch subprocess test, and an end-to-end local
authorized/synthetic run; one preview shows resolution/resource/coverage
and planned speech slots, separate network/model consent. No interactive
automation or prompt submission from resume/export. No mandatory new
CLI commands. If needed, use a versioned sidecar without breaking
immutable previous jobs. The current read-only evaluator has explicit
exit blockers: bind eventual acceptance to evidence and owner review,
not a hardcoded PASS or removal of blockers.

Exit: one local run with actual selected visual engine, validated source,
explicit speech reuse or honest missing status, complete reviewable bundle
and quality evaluation; pause/resume/export tested. Actual speech
connection only in selected R04 route. No refactor unrelated to this
end-to-end path; reuse prior tests rather than duplicating them.

### R04 - One speech route decision and minimum integration (P0-D/P1-E)

BLOCKED for real transport. Historical Flash Medium not safe to assume.
First make one documented feasibility decision using existing evidence and
vendor documentation; AGY subscription preferred if and only if actual
trust/model/effort/native media transport and exclusive upstream request
cap can be demonstrated, including background work, retries/fallback.
If proof is unavailable, stop AGY work, present a direct API or local ASR
alternative with costs, credentials/compute and quality tradeoffs; owner
selects exactly one route. Do not develop all alternatives, extend
terminal/ACP/UIA/ConPTY/Statusline diagnostics, repeat Gate 0, or relax
existing live fences. If a remote route selected, a new narrowly scoped
versioned adapter may be implemented offline only after explicit route
approval, with same-source verified inputs, one-use durable permit before
forward and no hidden retries/automatic substitution. Existing WP4/WP5
ledger and hard fences preserved; a new adapter is not an alternative
way around them. Local ASR is an alternative owner decision, with pinned
local model/engine and actual quality evidence, no remote request.
No route selection, installation, staging, approvals, reservations,
network or connection authorized by this plan.

Exit: exactly one owner-approved route, evidence-supported bounded request
contract (or local-only compute/engine contract), actual verification plan,
minimal integrated offline code and tests, no automatic dispatch. If
boundary cannot be established, BLOCKED; no indefinite experiments. Actual
remote model/input/effort verification and pilots remain R06 separately
authorized. Preserve historical WP4/WP5 semantics and failed reservations.

### R05 - Offline development exit (no additional features)

OPEN. Perform one consolidated review against R01-R04 and exact final
Windows/Ubuntu standard CI. Check actual local evidence from R02/R03,
accepted targets, explicit gaps, selected route and documented remaining
live-only gates. Run affected tests plus existing standard CI; no new
workflow, generic audit, stress matrix, architecture review or repetition
without a reproducible product defect. Only fix failing required criteria.
Record evidence hashes, exact commit/CI, blocked reasons and acceptance
scope. The code's current offline_product_exit=BLOCKED cannot be
overridden by documentation or green tests. To transition, use explicit
evidence/owner decision, distinguish offline engineering readiness from
live acceptance, and keep provider/release blockers intact.
Exit: R01-R03 actual applicable evidence accepted, R04 owner decision/
offline implementation accepted, exact full CI PASS, no unresolved
offline must-have defect. If actual representative evidence is unavailable,
do not close this stage. No more offline development after PASS unless a
specific acceptance failure maps to an existing ID.

### R06 - Actual product acceptance and stop (not authorized)

OPEN / BLOCKED. Separate explicit consent for permitted YouTube
acquisition, candidate staging, no-submit connection and each actual
model budget. Existing Gate 0 local CLOSED, vendor trust UNKNOWN,
zero eligible staged pair in historical report, ledger remaining 0.
No new approved model requests, AGY executions/connections or ACP
connections; provider historical usage UNKNOWN. Preserve prior failed
slots, no refund/replay, no auto fallback or retry. Keep MANUAL only;
ASSISTED/AUTO disabled. If a remote route is selected, keep the existing
two independent 300s pilot contract: separate one-call approval each,
second only after first fully settled and human-reviewed, exact native
input/model/effort and upstream cap proven before dispatch. Two pilots
alone cannot establish full-video acceptance. Contiguous >=2 chunks and
subsequent representative longer URL-to-export acceptance require separate
authorized budgets; reuse R02 representative videos where appropriate.
If owner chooses local ASR, no provider pilots are implied; verify
corresponding full-video local evidence under the separately approved
route. Evaluate actual speech and visual outputs with independent gold,
targets and zero critical fabrication; source acquisition, timing, all
evidence and real CLI path. No new product goals on a failure; smallest
R01-R05 correction or report BLOCKED. Only explicit owner release decision
after all applicable gates; if only two remote calls ever approved, limit
release scope to what is validated rather than claim full-video automation.
Stop development on accepted scope; no automatic main merge, release or
future feature roadmap.

## 4. Scope and change control (mandatory)

Every proposed change must cite exactly one primary R01-R06 ID, the
specific unmet criterion or reproducible defect, the minimum affected
files/tests, and evidence for closure. Changes may touch multiple already
allowed files to meet that criterion, not create a new work package.
Do not turn a limitation, warning, test count or speculative idea into a
new goal. No opportunistic refactor, generic diagnostics, dependency
upgrade unrelated to acceptance, or extra experiments. Report optional
ideas only as OUT OF SCOPE, not tasks. No repeated work after pass except
reproducible product defect. If a request conflicts with this contract,
stop and obtain explicit owner change approval; a general "continue",
"complete all" or "improve" is not scope-change approval.

Out of scope, even if convenient: further Gate 0 / executable / transport
diagnostic series, WP1-WP3 parameter/model sweeps, generalized ledger/
Native/CI feature development, alternative simultaneous speech routes,
automatic retries/fallbacks, multi-video live queues, multi-account,
distributed/cloud hosting, GUI/web dashboard, summary/translation,
search/vector DB, document beautification, unsupported hidden-content
reconstruction, and release automation. Keep legacy code/tests intact.
Only maintain a failing prerequisite that directly blocks an existing
criterion and is permitted by the file fence.

Machine fence: existing PR #31 public-source-audit runs a checker from
the pinned policy commit (not a mutable worktree copy); it requires the
policy ancestor, only exact named mutable paths, no deletions, append-only
development log, and the exact authorized one-time CI wiring. Existing
frozen source and workflow are protected from subsequent edits by this
check. Additional new source files allowed only av_specialist.py
(R01), av_speech.py (R04 after approval), and three specifically named
test modules for specialist/speech/acceptance work. Other exact mutable
paths are listed in the pinned checker; membership is necessary, not
sufficient, and never authorization for live action. No globs that permit
arbitrary new source or tests. Policy text and AGENTS.md are immutable
under this fence. CI scope check is a cooperative GitHub check on this
PR/branch, not semantic proof, not an OS security boundary, not an owner
approval system and not a repository branch protection setting. A
privileged maintainer could change the workflow itself; do not do so
without an explicit owner scope-change decision. Do not assume CI is a
required merge check; do not merge without owner approval. If change
truly unavoidable outside fence, record exact reason and obtain explicit
owner approval for a new versioned scope/pin; no self-authorized exception.

No new target, approval, AGY/ACP connection, provider call, real media
download, private runtime change, production reservation, release or main
merge is authorized by this document. RELEASE HOLD.
