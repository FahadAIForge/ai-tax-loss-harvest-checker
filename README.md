# AI Tax-Loss Harvest Checker

An n8n workflow that checks every candidate tax lot
before a December 31 harvest sale — because a loss that
looks harvestable can be deferred by a dividend
reinvestment, or lost forever by a purchase inside an
IRA.

## The problem

Two days before December 31, a **$1,500** tax loss
looked harvestable — until a purchase inside an IRA
turned it into a loss that could vanish forever.

Checks the checker applies, in deterministic Code
(integer cents, never AI arithmetic):

- **Character first** — held more than one year =
  long-term, one year or less = short-term. CCC was
  acquired 2025-12-30 and the planned sale is
  2026-12-29: 364 days, still **short-term**, one day
  short of long-term.
- **Wash-sale window** — 30 calendar days before
  through 30 after the sale (29 Nov 2026–28 Jan 2027
  for a 29 Dec sale). A substantially identical
  purchase anywhere in that 61-day window, in taxable,
  spouse or IRA accounts, disallows the loss.
- **Partial wash** — only the matched shares are
  disallowed. CCC's 10-share dividend reinvestment on
  2026-12-15 defers **$90** of its $720 loss into the
  replacement basis; **$630** is still harvestable.
- **IRA permanent-loss risk** — DDD's $1,500 long-term
  loss is **blocked**: a spouse IRA bought 60 shares on
  2026-12-20. An IRA purchase gets no basis increase
  (Rev. Rul. 2008-5), so selling now risks losing the
  loss permanently. It is kept separate, never in the
  harvestable total.
- **Gain lots are never harvested** — EEE is up $600:
  $0 harvested.
- **Schedule D netting** — short vs short, long vs
  long, then crossover. Demo: net gain **$11,000 →
  $6,070** after harvesting $4,930 (short-term $3,130 +
  long-term $1,800). A net loss offsets other income up
  to **$3,000** ($1,500 married filing separately), the
  rest carried forward keeping character, short-term
  used first.
- **Earliest safe rebuy** — sale + 31 days:
  **29 Jan 2027** for the demo sale.

**Honest limits:** missing basis, acquisition date or
price, or unknown substantially-identical status =
**UNKNOWN**, never guessed, and kept separate from
every total (FFF on the demo). Harvestable,
wash-deferred and IRA permanent-risk totals are never
merged. Substantially identical is a facts question the
workflow never decides on its own. The AI never places
trades. No trades have been placed and this is not tax
advice; a CPA or tax advisor must review before any
sale.

## How it works

Trigger: portfolio webhook `POST /tax-loss-harvest-checker`
plus a daily Schedule Trigger (07:00) that runs the
labelled demo portfolio until a real portfolio feed is
connected.

Input: `portfolio_label`, `planned_sale_date`,
`filing_status`, `realized_short_term`,
`realized_long_term`, `carryover_short_term_loss`,
`carryover_long_term_loss`, `planned_rebuy_date`,
`lots` — symbol, shares, basis per share, current
price, acquisition date, and recent purchases of the
same security (account type, shares, purchase date,
substantially-identical flag).

Deterministic Code decides in integer cents — AI never
touches the numbers:

- **HARVEST** — clean loss, no wash-sale purchase in
  the window
- **PARTIAL_WASH** — part deferred into replacement
  basis (and/or part IRA-blocked), rest harvestable
- **BLOCKED_IRA** — IRA purchase in the window,
  permanent-disallowance risk, kept separate
- **GAIN** — gain lot, $0 harvested
- **UNKNOWN** — basis/date/price missing or
  substantially-identical status unknown, never
  guessed, kept separate

Overall verdict **REVIEW_NEEDED** when any lot is
partial-wash/blocked/unknown (or a planned rebuy falls
inside the window), else **HARVEST_READY**. The AI
(Groq) only drafts the advisor brief when a wash/IRA/
unknown review item sits alongside a harvestable or
blocked amount, only from the verified numbers;
clean/gain/unknown-only portfolios get the deterministic
report with `advisor_brief: null`. No Gmail/Sheets
nodes.

## Demo portfolio (Tue 29 Dec 2026)

Realized year-to-date: short-term gain $4,200,
long-term gain $6,800.

| Lot | Basis → price | Acquired | Result |
|---|---|---|---|
| AAA 100 sh | $80 → $55 | 2026-03-02 | HARVEST $2,500 short-term |
| BBB 50 sh | $120 → $84 | 2024-06-10 | HARVEST $1,800 long-term |
| CCC 80 sh | $40 → $31 | 2025-12-30 (364 days) | PARTIAL_WASH $630 harvestable, $90 deferred |
| DDD 60 sh | $95 → $70 | 2023-05-01 | BLOCKED_IRA $1,500 permanent-risk (separate) |
| EEE 40 sh | $25 → $40 | 2025-01-15 | GAIN +$600, $0 harvested |
| FFF 25 sh | basis missing → $18 | 2025-05-01 | UNKNOWN (separate) |

Harvestable: **$4,930** (short-term $3,130 + long-term
$1,800). Wash-deferred **$90** separate. IRA
permanent-risk **$1,500** separate. Net gain after
harvest **$6,070** vs $11,000 before. Earliest safe
rebuy **29 Jan 2027**.

## Run it

Import `harvest.json` into n8n (workflow `Harvest29`),
publish it, then:

```bash
bash run-harvest-tests.sh        # T2 T3 T4 T5, 75s gap, T1
HARVEST_URL=https://your-n8n/webhook/tax-loss-harvest-checker bash run-harvest-tests.sh T1
```

See `TESTS.md` for fixtures and live results.
