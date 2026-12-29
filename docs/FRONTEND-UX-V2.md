
# YTR-FRONTEND-UX-V2

Owner approved 2026-12-29 KST. W01-W05 implementation on PR #42.
Existing CI462 engine and active single-video acceptance slot are immutable.

## Design

YTR Studio, Pretendard Variable v1.3.9, locally hosted official WOFF2 and
license. Light tokens: bg F1F4F8, surface FAFBFD, muted E8EDF4, text 1E293B,
secondary 526174, border D8E0EA, primary 4F46E5, success 047857,
warning B45309, danger BE123C. Dark: 101720, 182330, 223041, E5EBF3,
A8B5C7, 334155, 818CF8, 34D399, FBBF24, FB7185. No pure black/white UI
tokens; keep source images unchanged. 14px body, 28px page, 20px section,
44px controls; responsive desktop/tablet/mobile, keyboard focus, reduced
motion. Default system theme; KST/default, local/UTC optional; compact
density optional. No external resources, no JS framework.

## Screens and requirements

Dashboard: cached weekly/5h quota, observation/reset times, explicit
refresh, actual Config limits, separate download and AGY consent, current
and recent jobs, service connection distinct from live configuration.
History: entire DB search ID/video/URL, literal parameterized q, state
filter, created/updated sorting, pagination, verified ZIP links.
Detail: server states/events, exact plan digest, chunks, model/effort,
consent reset when changed, no automatic approval; result with error is
review-required, not certified success. Six tabs: summary, speech,
visual, structure, report, files. Existing result/usage/retention events,
text search/copy, PNG original lazy gallery 12/page and 2 concurrent,
registered JSON/CSV/text and individual download, hashes and manifest.
Do not invent title when absent, use existing verified source metadata.
No actual accuracy claims. Use observed_delta_pp, not recomputed billing.
Help/settings in shared panels; no extra pages.

## API and performance

Existing routes and response defaults preserved. Add health configuration,
jobs q/state/sort, three GET endpoints events/artifacts/artifacts/{id}.
No DB schema change. Artifact list verifies whole export; single target
binds job, exact canonical manifest digest and registered file digest;
safe_path, 16MiB maximum, no executable previews. Manifest itself
addressable by fixed registered synthetic entry. Existing ZIP unchanged.
No full-export RAM loads or repeated full audit per PNG. No new runtime
dependencies except static font. JS+CSS target <=150KiB. Poll active 3s,
waiting 5s, dashboard 10s, cached quota 60s; stop hidden/terminal,
dedupe in-flight; provider refresh only explicit. No new worker.
No changes to extraction, media, prompts, usage, worker or queue semantics.

## Acceptance checklist

UX-AC01 JS parse; 02 browser bootstrap; 03 health/quota/jobs;
04 prepare and consent; 05 no unapproved run; 06 changed plan;
07 actual low-memory limits; 08 errors/buttons; 09 full history;
10 text preview; 11 gallery; 12 individual artifacts; 13 tampering/path/
auth; 14 theme persistence; 15 font load; 16 360/768/1440 responsive;
17 keyboard/focus/contrast; 18 CSP/HTTPS/CSRF; 19 polling/refresh;
20 full Windows/Ubuntu CI; 21 immutable execution engine;
22 separately accepted deployment and original slot/InvocationID preservation.
All are acceptance requirements, not claims of success at implementation.
W01-W05 offline only. W06-W08 separately authorized. Release HOLD.

## Font provenance

Upstream orioncactus/pretendard tag v1.3.9, packages/pretendard/dist/web/
variable/woff2/PretendardVariable.woff2, exact Git blob
49c54b5152a184a243e85f7281ed338b6569987e, 2057688 bytes, SHA-256
9599f12fd42fc0bce1cd50b47a0c022e108d7aa64dd0d1bb0ed44f3282d900b4.
OFL license exact upstream root LICENSE blob
c0592ca0072da4537bdc064eb935d88e9bb4361d. No font modification.
Public audit validates exact binary identity (and exact license blob).

Dashboard OPEN filter is the bounded union of existing ACTIVE/PENDING
states (no new persisted state). CI uses Playwright 1.66.1: upstream
platform and native-dependency tables explicitly support Ubuntu 26.04
used by ubuntu-latest. Keep existing Windows/Ubuntu matrix.
