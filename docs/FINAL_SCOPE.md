# Final product scope lock (v4, AGY early feasibility and architecture comparison)

Status: ACTIVE / LOCKED. Owner amendment: 2026-12-08 (KST).
AGY_OPERATIONAL_POLICY_V2 / AGY_AV_PAIRED_PILOT_V2 authorized for
policy activation and offline development only; actual launch, connection,
submission, acquisition and reservation authorization remain ZERO.
Canonical remaining scope for PR #31, branch feature/wp1-research-batch.
This replaces the sequencing and open-ended work lists in earlier roadmaps.
It does not change historical evidence, source fidelity requirements, the
historical v1 runtime/ledger semantics, or authorize any network, model or
runtime operation. Only the prospective bounded v2 boundary below changes.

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

R01-R06 are exhaustive, not a backlog seed. No new work IDs, milestones, goals, subprojects or optional features.
The single AGY subscription candidate may jointly extract audio and visual
claims in the bounded R06 paired comparison; PaddleOCR remains the local
baseline until actual evidence and owner selection. R01-R03 can proceed with local computation on a connected host; no new
network operation or remote inference is authorized. R04 decision can be
evaluated in parallel without connecting.
R05 follows R01-R04. R06 normally follows R05 and separate actual-operation
approval. The owner-approved AGY_EARLY_FEASIBILITY_AMENDMENT_V1 below permits
only the existing bounded R06 pair before R05 exit; no new attempt budget.

### Owner-approved early feasibility exception (2026-12-08)

The CI #370 verified regression baseline and CI #365 actual local fixtures
establish a functioning local baseline with unmet visual quality. Local
quality PASS is not a prerequisite for this one early comparison. Before
any actual A action, require actual local execution/failure evidence,
exact current Windows/Ubuntu CI and audit PASS, preserved native evidence,
one fresh lawful exact 300s MP4 with embedded audio, independent frozen
human-reviewed Gold and calibrated scoring, same-input sealed Paddle
baseline, pre-A sealed architecture/merge contract, actual R04 boundary,
distribution, billing, containment, attachment/session and historical
lineage evidence, and separate explicit A consent. Freeze exact code,
policy, inputs, prompts, model, effort and all binding hashes. No gate
may be satisfied solely by supplied booleans, synthetic records or green
CI. Any readiness action capable of dispatch consumes authorized budget
or is blocked. A review PASS and separate B approval remain mandatory.

R05 remains BLOCKED until actual selected-route requirements are accepted.
The exception is not a release, a reservation, a connection, a submission
or an R01-R05 exit. Current authorizations are zero. If selected-route
quality ultimately meets all requirements, retain failed local baseline
scores as historical failures; do not require a losing baseline to
separately pass. All three representative groups, independent human Gold,
contiguous >=600s run, integration and safety conditions remain required.
Any later remote acceptance beyond this pair requires separate owner
approval; no additional submission authority is created here.
Stop at each exit, do not expand testing after a pass without a concrete
regression. A failed exit stays open, or becomes BLOCKED with evidence and
the exact owner decision needed. A task is not DONE merely because code
exists or mocks pass. Record per-ID evidence and status in DEVELOPMENT.md
(append only); the canonical scope below stays unchanged.

### R01 - Close only material visual extraction gaps (P0-B/C)

OPEN. Reuse av_visual, av_extract, av_structure and av_bundle. Select a
single local recognition stack: benchmark the existing Tesseract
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

Owner-approved R01 execution-policy amendment (2026-12-07):
LOCAL_PINNED_MODELS_V1 is the default for local PaddleOCR computation on
an internet-connected host. No adapter change, firewall mutation or UAC
is required. Keep the exact prepared environment, model/asset hashes,
local model binding, dependency versions, private caches, no implicit
installation/download, no fallback and no external AI/API dispatch.
This is not network containment or proof of zero third-party traffic.
Use only authorized local media; actual network absence is UNVERIFIED
in this mode. PHYSICAL_ISOLATION_SAMPLED_V4 and
HOST_FIREWALL_DENY_ALL_SAMPLED_V1 remain explicit optional modes with
unchanged strict predicates and distinct immutable job identities.
Preserve historical jobs, receipts and reports; do not relabel them.
Firewall compatibility/diagnostics are no longer required for R01-R05;
optional modes are not additional active work. No automatic fallback
from a selected isolation mode. R02/R03 quality thresholds and all R04/R06
model/transport/budget/approval/production fences are unchanged.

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

The approved single AGY challenger may be compared only under the R06
paired contract. Keep the selected local stack and deterministic native
source/frame/crop evidence intact. No extra engine sweep or remote visual
calls; final selection is evidence-based, not assumed.

Exit: preserve actual local engine output on R02 fixtures and functioning
native evidence paths for each required type, not just mock or placeholder.
Record actual missing/unsupported items. The owner-selected route must meet
all R02 applicable targets; local-only quality failure can remain a recorded
baseline failure if an alternative route is independently accepted under
the early feasibility exception. No extra general-purpose recognition
features.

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

Use existing evaluator v2/v3; allow one sealed paired comparison on the
same exact 300s source with common independent gold and denominators.
AGY_ARCHITECTURE_COMPARISON_V1 and AV_HYBRID_MERGE_V1 extend the v2 pair
with a separately sealed pre-A contract, without changing historical v2
records. Compare SEPARATED (A speech + P visual), JOINT_AGY (B speech and
visual), HYBRID_AGY_PADDLE (B speech + B/P visual). Same native sample
partition, metric semantics, calibrated tolerance, penalties and per-class
thresholds. Freeze the local projection version and merge before A; never
use Gold or scores to select claims. Merge only same frame/time and typed
families; agreement deduplicated, single-source candidate requires native
review, conflict remains UNKNOWN absent independently reviewed native
evidence. Human-assisted resolution, if later supported, must be reported
separately from automation. Preserve raw sources and claim provenance.
An AGY projection is a claim, not original evidence. Require actual
local frame/crop binding and independent review; no gold-guided selection.
Reuse exact sealed Paddle outputs or one matched-input local run.
Extend only required missing metrics: actual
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

Exit: one actual native/local baseline run and accepted selected-route
integration with validated source, explicit speech reuse or honest missing
status, complete reviewable bundle and quality evaluation; pause/resume/
export tested. Alternative or hybrid claims remain versioned, distinct
from original local evidence. Actual speech connection only in selected
R04 route. No refactor unrelated to this
end-to-end path; reuse prior tests rather than duplicating them.

### R04 - AGY subscription candidate and bounded submission contract

OPEN for offline implementation; actual transport BLOCKED. AGY subscription
is the single approved candidate for speech and joint audiovisual analysis.
The v1 infeasibility decision remains valid under its historical boundary.
Budget unit: one project AGY submission/attempt slot, not an internal
provider request. Vendor internal retries, executions and effective
provider model/media receipt remain UNKNOWN unless independently verified.
No claim of absolute provider count or cost. Project retries/substitution,
unapproved billable credits, duplicate dispatch and concurrent submissions
remain forbidden. Stop on observed model/effort mismatch, refusal, partial
capture, ambiguous submission, rate limit, unexpected tool/agent use,
unsafe containment or missing required observable evidence.

Require official distribution provenance, pinned executable, exact requested
and observable model/effort, local MP4 and prompt binding, fresh isolated
session, actual attachment evidence and enforced least privilege. A sandbox
flag alone is not containment; permission-bypass is forbidden without
verified effective containment. Gold/other result/private files inaccessible
to the analysis agent except required vendor auth. Do not assume headless
or ACP supports native media. Reuse existing TUI candidate and historical
evidence; no new diagnostic series, gateway, hook or transport sweep.
Manual only initially. No automatic submission from AV CLI, resume/export
or staging. No actual launch/connection/submission authorized here.

Use a separate versioned offline paired contract and projection; preserve
v1 ledger, failed slots, duplicate checks and hard fences verbatim.
Any future live integration must pass existing reservation/lock protection
and a separately reviewed v2-specific dispatch fence before submission;
no legacy bypass or reinterpretation. No direct API or ASR parallel
development. Normal per-video authorization and sequential automation
require actual acceptance and separate owner decision.

Exit: one bounded approved candidate, offline contract/validation and
integration with tests, explicit residual risks and actual verification
plan. Actual transport and quality remain R06. No green test can certify
actual provider behavior or release.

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
Exit: R01-R03 actual applicable selected-route evidence accepted, R04 owner
decision/offline implementation accepted, exact full CI PASS, no unresolved
offline must-have defect. The narrow R06 early feasibility exception may
precede this exit; it never makes R05 PASS. If actual representative evidence is unavailable,
do not close this stage. No more offline development after PASS unless a
specific acceptance failure maps to an existing ID.

### R06 - Actual product acceptance and stop (not authorized)

OPEN / BLOCKED. Only AGY_AV_PAIRED_PILOT_V2 may use the bounded paired
experiment: maximum two new attempt/submission slots on ONE fresh lawful
exact 300s MP4, same source/media/window/model/effort/config, distinct
purpose/plan/prompt/session. A speech-only; B same speech instruction plus
visual extraction. Same-input exposure is a narrowly scoped prospective
exception, not replay, and never applies to previously reserved inputs.
A must be settled and independently reviewed with all speech gates passed
before separately approving B. Each slot separately authorized; reserve
durably before submission-capable action, record one-use intent before
one manual submission; ambiguity consumes and stops, never refund/replay.
No third attempt, retry, fallback, automatic clicks, additional calibration
or extra actual connection. A failure/inconclusive result is a valid stop.
Any readiness action capable of dispatch is not free; block until its
boundary is established. Current live approvals remain zero.

Freeze exact source, physical 0..300000ms and native frame evidence,
independent human-reviewed gold, common scoring partition, both prompts,
schemas, model/effort/config, binary identity, cost setting, rights and
historical inventory before A. Fresh sessions, no gold or cross-slot
result access. Exact retained Paddle result on the same source/config or
one separately approved local run. No fabricated precision or hidden
source reconstruction. Speech both <=10% normalized CER, complete
windows and zero critical fabrication; B increase <=2 percentage points
(engineering threshold, not statistical noninferiority). All selected-route visual results must meet unchanged R02 per-class
thresholds and native evidence linkage. Score B, P and the frozen merged
candidate independently; a losing baseline need not pass. Missing/unknown
is not correct. Compare observed time, resource and quota evidence, not
assumed provider cost. Actual provider count UNKNOWN. Prefer simpler
passing architecture for tested scope; if joint fails but A and P pass,
retain separated candidate. Hybrid may be eligible even if both individual
visual scores fail, only if its own merged result meets every applicable
threshold and B passes speech and operational gates. No hybrid eligibility
after operational failure, incomplete capture or critical fabrication.
If no route meets all criteria, BLOCKED. No route selected automatically. The single pair is feasibility only;
three representative videos and contiguous >=600s, longer URL-to-bundle
acceptance and release still require separate approval/evidence. No
further submission under this pair contract. Preserve prior failure,
Gate 0 local CLOSED and provider usage UNKNOWN. RELEASE HOLD.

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
project automatic retries/fallbacks, multi-video live queues, multi-account,
distributed/cloud hosting, GUI/web dashboard, summary/translation,
search/vector DB, document beautification, unsupported hidden-content
reconstruction, and release automation. Keep legacy code/tests intact.
Only maintain a failing prerequisite that directly blocks an existing
criterion and is permitted by the file fence.

Machine fence: owner approved AGY early feasibility and architecture
comparison amendment on 2026-12-08, from exact documentation head
ecf0f4f1c0e8b1cdc44868bedbf9b5512e8c246a
and previous v3 pin 52b4e134771a41e8bcd95acd9cef7efe34fb4f48. Preserve
all prior ancestry, exact mutable-path allowlist, append-only development
history and workflow-only pin substitution. Policy commit changes only
this document, AGENTS.md and the pinned checker; no actual authority.
The historical owner-approved R01 local pinned-model execution amendment
on 2026-12-07, from exact documentation head 54d6c2f7a0e2d1fb4ea3928ee4531b99bd40fece
and previous v2 pin 9aaa942c9814c50aa95c85e9dfd8474530ab762e. Preserve the existing exact
mutable-path allowlist, immutable prior policy ancestry, append-only
development history, and workflow-only pin substitution. The new policy
commit changes only this document, AGENTS.md and the pinned checker.
The following historical AGY_V2_MINIMAL_INTEGRATION amendment (2026-12-04)
remains binding for R04:
Transition from exact CI #343 head c10c25b276e272ff6cb0252cb078e568d2a39018
and previous v2 pin 27e32494bc94ef1d64ef0634e3d24ce588de076e; preserve v1 ancestry.
Policy commit changes only this document, AGENTS.md and pinned checker;
existing workflow may change only the two previous pin literals.
Append-only development history preserved from exact transition base.
In addition to the existing AV allowlist, ONLY these paths are mutable
for primary R04's bounded paired integration:
- ytresearch/wp5_release_acceptance.py
- ytresearch/wp5_authorization.py
- ytresearch/production_controller.py
- ytresearch/wp5_tui_launch.py

Preserve v1 behavior and historical records. Versioned v2 paired journal
and approval/intent/capture/settlement contracts share the existing
controller lock and validate actual old ledger history. Compare raw
media SHA independent of prompt/model; explicitly resolve historical
source lineage, never infer freshness from different encodings. No
parallel independent production counter, no legacy authority during v2
reservation/approval and no cross-version replay. Offline rehearsal
only in disposable synthetic roots, never promoted to production.
Unknown effective containment, actual media delivery and session
correlation block live dispatch. Do not implement an observation
bypass or unconditional permission-bypass flag. Actual execution,
connection, approval, reservation and submission remain unauthorized.
Existing v1 hard fences, prompt/parser and old observation contracts stay
unchanged; no wider path additions. The checker is cooperative, not OS
containment or branch protection. No deletion or automatic merge.

No new target, approval, AGY/ACP connection, provider call, real media
download, private runtime change, production reservation, release or main
merge is authorized by this document. RELEASE HOLD.
