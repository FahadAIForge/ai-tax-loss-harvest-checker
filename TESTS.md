# AI Tax-Loss Harvest Checker — live tests

Workflow `Harvest29`, active=1, 16 elements (15
functional nodes + README sticky note), Daily Schedule
(07:00, labelled demo portfolio) + portfolio webhook
POST `/tax-loss-harvest-checker` (tested on localhost
`http://localhost:5678/webhook/tax-loss-harvest-checker`).
Built Tue 2026-12-29 morning per preview sent yesterday
28 Dec 13:00 PST (silence = build, Fahad's standing
order); NOT published to LinkedIn/GitHub — tonight's
21:00 PST run does that (repo
`ai-tax-loss-harvest-checker`, DM "HARVEST", single wide
screenshot).
DB backup:
`~/workspace/n8n-stack/database.sqlite.bak-2026-12-29-harvest`
(consistent sqlite backup of the live
`~/.n8n/database.sqlite` taken before import).
Import method: `~/workspace/n8n/node_modules/.bin/n8n
import:workflow --input=harvest.json` with
`N8N_USER_FOLDER=/home/hatch` (CLI deactivated it —
known issue; plain `n8n` is NOT on PATH, use the local
binary full path), then
`n8n publish:workflow --id=Harvest29`; active=1 and
webhook_entity row (tax-loss-harvest-checker POST)
verified in DB after ~15s registration lag. Stack at
session start: localhost HTTP 200, public tunnel
HTTP 200 (no repair needed); public webhook not tested
in the morning session — the 20:15 PST prep run must
re-check it. Merge Lots has 6 separate inputs (HARVEST /
PARTIAL_WASH / BLOCKED_IRA / GAIN / UNKNOWN / fallback)
and Merge Results 2 (AI branch / deterministic) from
the start (19 Dec merge lesson). All Code-node JS
syntax-checked in node before import, and the full
deterministic chain (Validate → Check → Totals, plus
Report/Log/Parse-fallback) run offline in node for all
five fixtures, the schedule-demo path and an
unknown-substantially-identical + planned-rebuy-warning
case — exact, zero correction to the preview fixtures.
Fixtures also recomputed independently in python
(integer cents).

## Design decision (routing)

AI advisor brief runs ONLY when a wash/IRA/unknown
review item (PARTIAL_WASH / BLOCKED_IRA / UNKNOWN) sits
alongside a harvestable or blocked amount
(`brief_route: AI_BRIEF`). Clean-harvest portfolios,
gain-only and unknown-only portfolios take the
deterministic branch: `advisor_brief: null` plus a
clear `next_step` line. Overall verdict is still
REVIEW_NEEDED for unknown-only portfolios. This keeps
T2/T3/T4 deterministic-live-testable and T1/T5 the AI
tests, mirroring yesterday.

## Status: morning 2026-12-29 — T2/T3/T4 PASS live, T5/T1 AI briefs ALSO PASS live clean — 5/5 paragraph still gated on prep re-run

The Groq call was NOT blocked this morning: T5
(07:59:54 PST) and T1 (08:01:13 PST, after a 75s+ gap)
both returned HTTP 200 with clean advisor briefs (see
results table). Following yesterday's honesty pattern,
the post text still carries NO 5/5 claim yet — only the
three deterministic live tests, plus a clearly-marked
OPTIONAL 5/5 paragraph at the end of
`post-text-harvest.txt`. The 20:15 PST prep run re-runs
T5/T1 (spaced 75s+) and enables the 5/5 paragraph ONLY
if both pass clean again. Never claim a test that did
not pass in the run that gates publishing.

20:15 PST prep run MUST, before publishing:
1. Verify stack: plain curls only for localhost + public
   tunnel (never a monitoring command containing the
   literal pgrep patterns while a repair runs —
   AGENTS.md). Repair in foreground if down.
2. Re-run AI tests on the localhost webhook, spaced
   75s+: `bash run-harvest-tests.sh T5` (from staged or
   project dir), sleep 75, `bash run-harvest-tests.sh
   T1`; keep both copies' responses in sync. Transient
   empty Groq output = retry that test once.
   Expect T5 (AAA clean, CCC partial wash, DDD IRA
   blocked, EEE gain trap, FFF unknown): verdict
   REVIEW_NEEDED, brief_route AI_BRIEF, harvest 1,
   partial_wash 1, blocked_ira 1, gain 1, unknown 1,
   harvestable short-term $3,130, long-term $0, total
   $3,130, wash-deferred $90 separate, IRA
   permanent-risk $1,500 separate, net gain $11,000 →
   $7,870, earliest safe rebuy 2027-01-29; brief lists
   ONLY AAA ($2,500 short-term), CCC ($630 short-term
   harvestable, $90 deferred) and DDD ($1,500 long-term
   permanent-risk, separate), FFF named only as a fact
   to confirm with no amount, EEE gain trap never
   claimed, no invented numbers, no trade/tax-advice
   claim, ends with exactly "Draft for human review -
   no trades have been placed and this is not tax
   advice; a CPA or tax advisor must review before any
   sale."
   Expect T1 (full demo portfolio): verdict
   REVIEW_NEEDED, brief_route AI_BRIEF, 6 lots, harvest
   2 (AAA $2,500 short-term, BBB $1,800 long-term),
   partial_wash 1 (CCC $630 harvestable, $90 deferred,
   still short-term at 364 days), blocked_ira 1 (DDD
   $1,500 separate), gain 1 (EEE +$600 trap), unknown 1
   (FFF separate), harvestable $4,930 (short-term
   $3,130 + long-term $1,800), net gain $11,000 →
   $6,070 (net short $1,070, net long $5,000), earliest
   safe rebuy 2027-01-29; brief grounded as above —
   FFF confirm item only, never on the harvest list,
   EEE trap never claimed, harvestable/deferred/IRA
   totals never merged.
3. ONLY if both pass clean, enable the OPTIONAL 5/5
   paragraph in `post-text-harvest.txt` exactly as its
   marker instructs (delete the "Live tests on the real
   webhook so far:" paragraph and the whole optional
   block, insert the 5/5 paragraph), in BOTH staged and
   project copies. If either brief is flawed (invented
   number, FFF on the harvest list, blocked/unknown
   amount added to the harvestable total, totals merged,
   gain trap claimed, trade/tax-advice claim, missing
   human-review line), do NOT enable it — update the
   live-tests paragraph honestly to match actual results
   instead. Never claim a test that did not pass.
4. Public webhook re-verify with the no-AI T2 payload if
   the tunnel is back
   (`HARVEST_URL=https://chuck-jumbo-compress.ngrok-free.dev/webhook/tax-loss-harvest-checker bash run-harvest-tests.sh T2`);
   log honestly either way. Note: that overwrites the T2
   response file — copy it back / re-run localhost T2
   after, or record the public result here from the
   console output.
5. Screenshot: single wide white/light editor shot,
   tight-cropped 2922x1080, saved as
   `harvest-wide-1080.jpg` in BOTH
   `~/workspace/linkedin/staged/2026-12-29-tax-loss-harvest-checker/`
   and `~/workspace/projects/ai-tax-loss-harvest-checker/`,
   eye-checked (all 16 elements readable, tight readable
   crop, no UI chrome, no error badges). Editor: cloud
   browser only (browser="cloud"), never Fahad's device
   browser, no PDF page-save. Do not publish without it.
6. Report only if flaw/risk; otherwise leave the 21:00
   PST publish run to post + create the GitHub repo
   (ai-tax-loss-harvest-checker). Do not publish or
   create the repo in the prep run.

## Fixtures

Preview fixtures exact, zero correction, recomputed in
python and in the workflow's own Code-node JS
2026-12-29 before import (see build-harvest.py
docstring): planned sale Tue 29 Dec 2026, wash window
29 Nov 2026–28 Jan 2027, earliest safe rebuy
29 Jan 2027; realized YTD short-term gain $4,200,
long-term gain $6,800. AAA 100 sh basis $80 price $55
acquired 2026-03-02 HARVEST short-term $2,500; BBB
50 sh basis $120 price $84 acquired 2024-06-10 HARVEST
long-term $1,800; CCC 80 sh basis $40 price $31
acquired 2025-12-30 (364 days, still short-term) loss
$720, 10-sh dividend reinvestment 2026-12-15 in window
→ PARTIAL_WASH $630 harvestable, $90 deferred; DDD
60 sh basis $95 price $70 acquired 2023-05-01
BLOCKED_IRA long-term $1,500 (spouse IRA bought 60 sh
2026-12-20, permanent-risk, separate); EEE gain +$600
GAIN $0 harvested trap; FFF basis missing UNKNOWN
separate. Harvestable short-term $3,130 + long-term
$1,800 = $4,930 exact; deferred $90 and IRA risk
$1,500 separate; net short $4,200−$3,130 = $1,070, net
long $6,800−$1,800 = $5,000, total gain $6,070 vs
$11,000 before. Unknown-substantially-identical
purchase in window + planned rebuy inside window
(offline check): lot UNKNOWN, rebuy warning naming
earliest safe rebuy 2027-01-29.
T2 clean harvest / loss limit: GGG short-term loss
$4,000 + HHH long-term loss $2,000, realized $0 —
HARVEST_READY, deterministic, harvestable $6,000, net
loss $6,000, $3,000 offsets other income, $3,000
carried forward (short-term $1,000, long-term $2,000,
short-term used first), brief null, no AI.
T3 gain + unknown only: EEE gain +$600, FFF basis
missing, III acquisition date missing — REVIEW_NEEDED,
deterministic, harvestable $0, unknown 2 separate,
brief null + next-step line, no AI.
T4 MFS crossover: JJJ long-term harvest $5,000 against
realized short-term gain $1,000, married filing
separately — HARVEST_READY, deterministic, net loss
$4,000 long-term, $1,500 offsets other income (MFS
limit), $2,500 carried forward long-term, brief null,
no AI.
T5 partial/mixed AI brief: AAA $2,500 + CCC $630
harvestable short-term, $90 deferred, DDD $1,500 IRA
blocked, EEE gain trap, FFF unknown — REVIEW_NEEDED,
AI_BRIEF, harvestable $3,130, net gain $11,000 →
$7,870.

## Results (2026-12-29, PST, localhost webhook)

| Test | Time | HTTP | Result |
|---|---|---|---|
| T2 clean harvest / loss limit (no AI) | 07:59:52, <1s | 200 | PASS live: HARVEST_READY, DETERMINISTIC, harvestable $6,000 (ST $4,000 + LT $2,000), net loss $6,000, $3,000 offset, $3,000 carryforward (ST $1,000 + LT $2,000), brief null. No AI branch. |
| T3 gain + unknown only (no AI) | 07:59:52, <1s | 200 | PASS live: REVIEW_NEEDED, DETERMINISTIC, gain 1 (+$600, $0 harvested), unknown 2 (basis missing, acquisition date missing) separate, harvestable $0, brief null + next-step line. No AI branch. |
| T4 MFS crossover (no AI) | 07:59:52, <1s | 200 | PASS live: HARVEST_READY, DETERMINISTIC, harvestable $5,000 long-term, net loss $4,000, $1,500 MFS offset, $2,500 carryforward long-term, brief null. No AI branch. |
| T5 partial/mixed (AI) | 07:59:54, 4s | 200 | PASS live clean: REVIEW_NEEDED, AI_BRIEF, harvestable ST $3,130 / LT $0 / total $3,130, deferred $90 separate, IRA risk $1,500 separate, gain trap + unknown separate, net gain $11,000 → $7,870, safe rebuy 2027-01-29; brief lists only AAA/CCC/DDD with exact amounts/character, FFF confirm-only, EEE trap not claimed, no invented numbers, no trade/tax-advice claim, ends with exact human-review line. Prep re-run (75s+ spacing) still required before 5/5 claim. |
| T1 full demo portfolio (AI) | 08:01:13, 2s | 200 | PASS live clean: REVIEW_NEEDED, AI_BRIEF, 6 lots, harvest 2 (AAA $2,500 ST, BBB $1,800 LT), partial_wash 1 (CCC $630 + $90 deferred, 364 days ST), blocked_ira 1 (DDD $1,500 separate), gain 1 (EEE trap), unknown 1 (FFF separate), harvestable $4,930 (ST $3,130 + LT $1,800), net gain $11,000 → $6,070, safe rebuy 2027-01-29; brief exact per lot, FFF confirm-only, trap not claimed, totals never merged, ends with exact human-review line. Prep re-run still required before 5/5 claim. |

## Prep run 2026-12-29 ~20:10-20:14 PST — ALL PASS, 5/5 enabled, screenshot staged

Stack: localhost HTTP 200, public tunnel HTTP 200 (plain curls, no repair needed).
T5 re-run 20:11:00 PST HTTP 200 (3s): REVIEW_NEEDED, AI_BRIEF,
harvest 1 (AAA $2,500 short-term), partial_wash 1 (CCC $630
harvestable + $90 deferred), blocked_ira 1 (DDD $1,500
long-term permanent-risk, separate), gain 1 (EEE trap, never
claimed), unknown 1 (FFF confirm-only, no amount),
harvestable short-term $3,130 / long-term $0 / total $3,130,
wash-deferred $90 separate, IRA risk $1,500 separate, net
gain $11,000 -> $7,870, earliest safe rebuy 2027-01-29; brief
lists only AAA/CCC/DDD, no invented numbers, no trade/tax-
advice claim, ends with exact human-review line. PASS clean.
T1 re-run 20:12:18 PST (after 75s+ gap) HTTP 200 (3s):
REVIEW_NEEDED, AI_BRIEF, 6 lots, harvest 2 (AAA $2,500
short-term, BBB $1,800 long-term), partial_wash 1 (CCC $630
+ $90 deferred, 364 days still short-term), blocked_ira 1
(DDD $1,500 separate), gain 1 (EEE trap), unknown 1 (FFF
confirm-only), harvestable $4,930 (short-term $3,130 +
long-term $1,800), net gain $11,000 -> $6,070, earliest safe
rebuy 2027-01-29; brief grounded per lot, totals never
merged, ends with exact human-review line. PASS clean.
5/5 paragraph ENABLED in post-text-harvest.txt exactly per
marker (live-tests-so-far paragraph + optional block
replaced), BOTH staged and project copies (identical).
Responses synced to project tests/.
Public webhook T2 20:12:37 PST: HTTP 200, HARVEST_READY,
DETERMINISTIC, harvestable $6,000 (short-term $4,000 +
long-term $2,000), net loss $6,000, $3,000 offset, $3,000
carryforward, brief null — PASS. Localhost T2 re-run
20:12:38 PST after to restore response file (HTTP 200, same
result), synced to project copy.
Screenshot (prep): cloud-browser editor capture (light mode,
Harvest29, Zoom to Fit, sidebar icon-only, Production
Checklist closed; browser 1536x743), tight canvas crop
1325x365 from browser snapshot, resized/padded on sampled
canvas background to harvest-wide-1080.jpg 2922x1080
(md5 836d62010c948550e1e0c82bb97d7865), saved in BOTH staged
and project dirs, eye-checked — all 16 elements (15 nodes +
green README sticky) readable in one wide frame, no UI
chrome, no error badges (red mark on Groq Chat Model is its
node icon).
NOT published, NO GitHub repo — 21:00 PST publish run posts
post-text-harvest.txt (5/5 paragraph enabled) + this image,
CTA DM "HARVEST", repo ai-tax-loss-harvest-checker. Never
repeat AI Tax-Loss Harvest Checker / CTA "HARVEST" after
tonight.
