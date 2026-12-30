#!/usr/bin/env python3
"""Build the AI Tax-Loss Harvest Checker n8n workflow JSON.

Two days before December 31, a $1,500 tax loss looked
harvestable - until a purchase inside an IRA turned it
into a loss that could vanish forever. Trigger:
tax-loss-harvest-checker webhook POST (one taxable
portfolio: planned sale date, filing status, realized
short/long gains-losses YTD, carryover losses, candidate
tax lots with shares / basis per share / current price /
acquisition date, recent purchases of the same security
in taxable, spouse and IRA accounts, planned rebuy date)
+ a daily Schedule Trigger that runs the labelled demo
portfolio until a real portfolio feed is connected.
Deterministic Code (integer cents) applies: per-lot
gain/loss and character (held more than one year =
long-term, one year or less = short-term); wash-sale
window 30 calendar days before through 30 after the
sale (61 days); partial repurchase disallows only the
matched shares' loss (deferred into replacement basis in
a taxable account); IRA repurchase flagged PERMANENT-loss
risk (Rev. Rul. 2008-5, no basis increase), kept separate
never in the harvestable total; gain lots never
harvested; missing basis / acquisition date / price or
unknown substantially-identical status = UNKNOWN, never
guessed. Harvestable loss split short/long, wash-blocked
amounts separate, Schedule D netting (short vs short,
long vs long, then crossover), net loss offsets other
income up to $3,000 ($1,500 married filing separately)
with the rest carried forward keeping character
(short-term used first), earliest safe rebuy date =
sale + 31 days. AI (Groq) drafts ONLY the advisor brief,
only when a wash/IRA/unknown review item sits alongside
a harvestable or blocked amount, only from verified
numbers; it never places trades and never gives tax
advice. CPA/advisor review required; substantially
identical is a facts question the workflow never decides
on its own. Clean/gain/unknown-only portfolios get the
deterministic report with advisor_brief=null.

Verified 2026-12-28: wash sale = loss disallowed if
substantially identical stock/securities acquired within
30 days before or after sale, incl. IRA/Roth IRA
purchases (IRC 1091, IRS Pub. 550); taxable-account
disallowed loss added to replacement basis, IRA purchase
gets no basis increase so loss can be permanently lost
(Rev. Rul. 2008-5); capital losses offset gains in full,
then up to $3,000/yr other income ($1,500 MFS), remainder
carries forward indefinitely keeping short/long
character, short-term used first (IRC 1211(b)/1212(b),
Pub. 550). Sources checked 2026-12-28:
https://finabase.io/learn/taxes/capital-loss-carryover
and https://skylinefinancialcpa.com/wash-sale-rule/
(both citing IRC/Pub. 550).

Demo fixtures (python-verified, exact): planned sale
Tue 29 Dec 2026, wash window 29 Nov 2026-28 Jan 2027,
earliest safe rebuy 29 Jan 2027; realized YTD short-term
gain $4,200, long-term gain $6,800. (1) AAA 100 sh,
basis $80, price $55, acquired 2026-03-02 -> short-term
loss $2,500 clean. (2) BBB 50 sh, basis $120, price $84,
acquired 2024-06-10 -> long-term loss $1,800 clean.
(3) CCC 80 sh, basis $40, price $31, acquired
2025-12-30 -> loss $720 but STILL short-term (364 days),
10-share dividend reinvestment 2026-12-15 inside the
window -> $90 wash-deferred, $630 harvestable.
(4) DDD 60 sh, basis $95, price $70, acquired
2023-05-01 -> long-term loss $1,500 BLOCKED: spouse IRA
bought 60 sh 2026-12-20, permanent-disallowance risk,
separate. (5) EEE gain lot +$600 -> not harvested.
(6) FFF 25 sh, price $18, basis missing -> UNKNOWN
separate. Harvestable short-term $3,130, long-term
$1,800, total $4,930; wash-blocked $90 deferred + $1,500
permanent-risk separate; netting after harvest: net
short gain $1,070, net long gain $5,000, total $6,070
vs $11,000 before.
"""
import json
import uuid

WORKFLOW_ID = "Harvest29"
WORKFLOW_NAME = "AI Tax-Loss Harvest Checker"
WEBHOOK_PATH = "tax-loss-harvest-checker"
GROQ_CREDENTIAL_ID = "7JX1ltl0qs1xrSEY"
WEBHOOK_ID = "b7d2e9a4-5c31-4f8e-a6d2-9e1c4b7f2058"
ENDING = ("Draft for human review - no trades have been placed and "
          "this is not tax advice; a CPA or tax advisor must "
          "review before any sale.")


def nid():
    return str(uuid.uuid4())


VALIDATE_JS = """const body = $json.body || $json;
// Schedule Trigger runs carry no portfolio: fall back to
// the labelled demo portfolio so the daily run is
// runnable as-is. In live use the webhook forwards one
// taxable portfolio. Missing basis / acquisition date /
// price are kept missing on purpose - the checker marks
// them UNKNOWN, never guesses. Substantially identical
// is a facts question: purchases carry an explicit
// substantially_identical flag, unknown stays unknown.
const DEMO = {
  portfolio_label: 'Demo taxable portfolio - Tue 29 Dec 2026',
  planned_sale_date: '2026-12-29',
  filing_status: 'single',
  realized_short_term: 4200,
  realized_long_term: 6800,
  carryover_short_term_loss: 0,
  carryover_long_term_loss: 0,
  planned_rebuy_date: null,
  lots: [
    {lot_id: 'L1', symbol: 'AAA', shares: 100, basis_per_share: 80, current_price: 55, acquisition_date: '2026-03-02', recent_purchases: []},
    {lot_id: 'L2', symbol: 'BBB', shares: 50, basis_per_share: 120, current_price: 84, acquisition_date: '2024-06-10', recent_purchases: []},
    {lot_id: 'L3', symbol: 'CCC', shares: 80, basis_per_share: 40, current_price: 31, acquisition_date: '2025-12-30', recent_purchases: [{account_type: 'taxable', shares: 10, purchase_date: '2026-12-15', substantially_identical: true, note: 'dividend reinvestment'}]},
    {lot_id: 'L4', symbol: 'DDD', shares: 60, basis_per_share: 95, current_price: 70, acquisition_date: '2023-05-01', recent_purchases: [{account_type: 'spouse_ira', shares: 60, purchase_date: '2026-12-20', substantially_identical: true}]},
    {lot_id: 'L5', symbol: 'EEE', shares: 40, basis_per_share: 25, current_price: 40, acquisition_date: '2025-01-15', recent_purchases: []},
    {lot_id: 'L6', symbol: 'FFF', shares: 25, basis_per_share: null, current_price: 18, acquisition_date: '2025-05-01', recent_purchases: []}
  ]
};
const hasLots = Array.isArray(body.lots);
const src = hasLots ? body : DEMO;
if (!src.lots.length) throw new Error('Invalid portfolio: lots must be a non-empty array');
function norm(v) {
  if (v === null || v === undefined) return null;
  const s = v.toString().trim().toLowerCase().replace(/[\\s-]+/g, '_');
  return s === '' ? null : s;
}
function cents(v) {
  return (typeof v === 'number' && isFinite(v)) ? Math.round(v * 100) : null;
}
function dateOk(v) {
  return (typeof v === 'string' && /^\\d{4}-\\d{2}-\\d{2}$/.test(v.trim())) ? v.trim() : null;
}
const meta = {
  portfolio_label: (src.portfolio_label || 'Taxable portfolio').toString().trim(),
  planned_sale_date: dateOk(src.planned_sale_date),
  filing_status: norm(src.filing_status),
  realized_short_term_cents: cents(src.realized_short_term) || 0,
  realized_long_term_cents: cents(src.realized_long_term) || 0,
  carryover_short_term_loss_cents: Math.max(0, cents(src.carryover_short_term_loss) || 0),
  carryover_long_term_loss_cents: Math.max(0, cents(src.carryover_long_term_loss) || 0),
  planned_rebuy_date: dateOk(src.planned_rebuy_date),
  source: hasLots ? 'webhook' : 'schedule-demo'
};
if (!meta.planned_sale_date) throw new Error('Invalid portfolio: planned_sale_date (YYYY-MM-DD) is required');
return src.lots.map(function(x, i) {
  if (!x || !x.symbol) throw new Error('Invalid portfolio: lot #' + (i + 1) + ' needs a symbol');
  const purchases = Array.isArray(x.recent_purchases) ? x.recent_purchases.map(function(p) {
    return {
      account_type: norm(p && p.account_type),
      shares: (p && typeof p.shares === 'number' && isFinite(p.shares)) ? p.shares : null,
      purchase_date: dateOk(p && p.purchase_date),
      substantially_identical: (p && p.substantially_identical === true) ? true
        : (p && p.substantially_identical === false) ? false : 'unknown',
      note: (p && p.note) ? p.note.toString().trim() : null
    };
  }) : [];
  return {json: Object.assign({}, meta, {
    seq: i,
    lot_id: x.lot_id ? x.lot_id.toString().trim() : 'L' + (i + 1),
    symbol: x.symbol.toString().trim().toUpperCase(),
    shares: (typeof x.shares === 'number' && isFinite(x.shares)) ? x.shares : null,
    basis_per_share_cents: cents(x.basis_per_share),
    current_price_cents: cents(x.current_price),
    acquisition_date: dateOk(x.acquisition_date),
    recent_purchases: purchases
  })};
});
"""

CHECK_JS = """// Deterministic per-lot tax-loss harvest check - AI
// never touches this. Integer cents. Character: held
// more than one year = long-term, one year or less =
// short-term. Wash-sale window: 30 calendar days before
// through 30 after the planned sale (61 days). Partial
// repurchase disallows only the matched shares' loss:
// taxable-account matches are deferred into replacement
// basis; IRA matches are PERMANENT-loss risk (Rev. Rul.
// 2008-5, no basis increase) and are matched first as
// the worst case. Gain lots are never harvested.
// Missing basis / acquisition date / price / shares, or
// a purchase in the window whose substantially-identical
// status is unknown, = UNKNOWN, never guessed.
function money(c) { return c === null || c === undefined ? 'UNKNOWN' : '$' + (c / 100).toFixed(2); }
function parseDate(s) {
  const p = s.split('-');
  return Date.UTC(+p[0], +p[1] - 1, +p[2]);
}
function fmtDate(ms) { return new Date(ms).toISOString().slice(0, 10); }
const DAY = 86400000;
const IRA_TYPES = {ira: 1, roth_ira: 1, spouse_ira: 1, spouse_roth_ira: 1};
const TAXABLE_TYPES = {taxable: 1, spouse_taxable: 1, spouse: 1, joint_taxable: 1};
return $input.all().map(function(item) {
  const e = item.json;
  const flags = [];
  const unknown_reasons = [];
  const saleMs = parseDate(e.planned_sale_date);
  const winStart = saleMs - 30 * DAY;
  const winEnd = saleMs + 30 * DAY;
  let character = null, gain_c = 0, loss_c = 0;
  let harvestable_c = 0, deferred_c = 0, blocked_c = 0;
  if (e.shares === null || e.shares <= 0) unknown_reasons.push('share count is missing or invalid');
  if (e.basis_per_share_cents === null) unknown_reasons.push('basis per share is missing, so gain/loss cannot be computed');
  if (e.current_price_cents === null) unknown_reasons.push('current price is missing, so gain/loss cannot be computed');
  if (!e.acquisition_date) unknown_reasons.push('acquisition date is missing, so short/long character cannot be decided');
  let held_days = null;
  if (e.acquisition_date) {
    held_days = Math.round((saleMs - parseDate(e.acquisition_date)) / DAY);
    const acq = new Date(parseDate(e.acquisition_date));
    const oneYear = Date.UTC(acq.getUTCFullYear() + 1, acq.getUTCMonth(), acq.getUTCDate());
    character = saleMs > oneYear ? 'long-term' : 'short-term';
  }
  const wash = {ira_shares: 0, taxable_shares: 0, details: []};
  (e.recent_purchases || []).forEach(function(p) {
    if (!p.purchase_date || p.shares === null) {
      unknown_reasons.push('a recent purchase of ' + e.symbol + ' is missing its date or share count, so the wash-sale window cannot be checked');
      return;
    }
    const ms = parseDate(p.purchase_date);
    if (ms < winStart || ms > winEnd) return;
    if (p.substantially_identical === 'unknown') {
      unknown_reasons.push('a ' + p.shares + '-share purchase of ' + e.symbol + ' on ' + p.purchase_date
        + ' sits inside the wash-sale window but whether it is substantially identical is unknown - a facts question a CPA must decide, never guessed');
      return;
    }
    if (p.substantially_identical !== true) return;
    if (IRA_TYPES[p.account_type]) { wash.ira_shares += p.shares; }
    else if (TAXABLE_TYPES[p.account_type]) { wash.taxable_shares += p.shares; }
    else {
      unknown_reasons.push('a purchase of ' + e.symbol + ' on ' + p.purchase_date + ' inside the wash-sale window has account type "'
        + (p.account_type || 'missing') + '", so taxable-vs-IRA treatment cannot be decided');
      return;
    }
    wash.details.push(p.shares + ' sh in ' + p.account_type + ' on ' + p.purchase_date + (p.note ? ' (' + p.note + ')' : ''));
  });
  if (!unknown_reasons.length) {
    const perShare_c = e.current_price_cents - e.basis_per_share_cents;
    const total_c = Math.round(perShare_c * e.shares);
    if (total_c >= 0) {
      gain_c = total_c;
      flags.push(e.symbol + ' is a ' + character + ' gain lot (+' + money(gain_c) + ', held ' + held_days
        + ' days) - gains are never harvested, $0 harvestable');
    } else {
      loss_c = -total_c;
      const perShareLoss_c = -perShare_c;
      const iraMatched = Math.min(e.shares, wash.ira_shares);
      const taxMatched = Math.min(e.shares - iraMatched, wash.taxable_shares);
      blocked_c = Math.round(perShareLoss_c * iraMatched);
      deferred_c = Math.round(perShareLoss_c * taxMatched);
      harvestable_c = loss_c - blocked_c - deferred_c;
      flags.push(e.symbol + ' ' + character + ' loss ' + money(loss_c) + ' (' + e.shares + ' sh, basis '
        + money(e.basis_per_share_cents) + ', price ' + money(e.current_price_cents) + ', held ' + held_days + ' days)');
      if (blocked_c > 0) flags.push(e.symbol + ' BLOCKED_IRA - ' + wash.details.join('; ')
        + ' inside the wash-sale window ' + fmtDate(winStart) + ' to ' + fmtDate(winEnd)
        + ': ' + money(blocked_c) + ' of the loss risks PERMANENT disallowance (IRA purchase gets no basis increase, Rev. Rul. 2008-5) - kept separate, never in the harvestable total');
      if (deferred_c > 0) flags.push(e.symbol + ' PARTIAL_WASH - ' + wash.details.join('; ')
        + ' inside the wash-sale window: only the matched shares are disallowed, ' + money(deferred_c)
        + ' deferred into replacement basis, ' + money(harvestable_c) + ' still harvestable');
      if (blocked_c === 0 && deferred_c === 0) flags.push(e.symbol + ' HARVEST - no substantially identical purchase inside the wash-sale window '
        + fmtDate(winStart) + ' to ' + fmtDate(winEnd) + ', full ' + money(harvestable_c) + ' harvestable');
    }
  } else {
    flags.push(e.symbol + ' UNKNOWN - ' + unknown_reasons.join('; ')
      + '; kept separate from every harvestable and blocked total, never guessed');
  }
  const status = unknown_reasons.length ? 'UNKNOWN'
    : (gain_c > 0 || loss_c === 0 ? 'GAIN'
      : (blocked_c > 0 && harvestable_c === 0 && deferred_c === 0 ? 'BLOCKED_IRA'
        : (blocked_c > 0 || deferred_c > 0 ? 'PARTIAL_WASH' : 'HARVEST')));
  const action_item = status === 'BLOCKED_IRA'
    ? e.symbol + ': do not sell into the IRA purchase - ' + money(blocked_c)
      + ' ' + character + ' loss risks permanent disallowance; wait until the wash-sale window clears and get CPA review'
    : (status === 'PARTIAL_WASH'
      ? e.symbol + ': ' + money(harvestable_c) + ' ' + character + ' harvestable now'
        + (deferred_c > 0 ? ', ' + money(deferred_c) + ' wash-deferred into replacement basis' : '')
        + (blocked_c > 0 ? ', ' + money(blocked_c) + ' blocked as IRA permanent-loss risk' : '')
      : (status === 'HARVEST'
        ? e.symbol + ': ' + money(harvestable_c) + ' ' + character + ' loss harvestable, no wash-sale purchase in the window'
        : (status === 'UNKNOWN'
          ? e.symbol + ': confirm ' + unknown_reasons.join('; ') + ' - kept separate, never guessed'
          : null)));
  const line = e.symbol + ': ' + status
    + (character ? ' (' + character + (held_days !== null ? ', held ' + held_days + ' days' : '') + ')' : '')
    + (loss_c > 0 ? ', loss ' + money(loss_c) + ', harvestable ' + money(harvestable_c) : '')
    + (deferred_c > 0 ? ', deferred ' + money(deferred_c) : '')
    + (blocked_c > 0 ? ', IRA permanent-risk ' + money(blocked_c) + ' (separate)' : '')
    + (status === 'GAIN' ? ', gain +' + money(gain_c) + ', $0 harvested' : '')
    + (status === 'UNKNOWN' ? ' (separate, never guessed)' : '');
  return {json: Object.assign({}, e, {
    status, character, held_days, flags, action_item, lot_line: line,
    unknown_reasons,
    wash_window_start: fmtDate(winStart), wash_window_end: fmtDate(winEnd),
    earliest_safe_rebuy_date: fmtDate(saleMs + 31 * DAY),
    gain_cents: gain_c, loss_cents: loss_c,
    harvestable_cents: harvestable_c, deferred_cents: deferred_c,
    blocked_ira_cents: blocked_c,
    gain_amount: gain_c / 100, loss_amount: loss_c / 100,
    harvestable_amount: harvestable_c / 100,
    deferred_amount: deferred_c / 100,
    blocked_ira_amount: blocked_c / 100
  })};
});
"""

TOTALS_JS = """const meta = $('Validate Lots').first().json;
// Merge Lots appends HARVEST / PARTIAL_WASH / BLOCKED_IRA
// / GAIN / UNKNOWN (+fallback). Dedupe by lot_id, restore
// lot order, then deterministic totals + Schedule D
// netting in integer cents: short vs short, long vs
// long, then crossover; net loss offsets other income up
// to $3,000 ($1,500 married filing separately), remainder
// carried forward keeping character, short-term used
// first. Harvestable, wash-deferred, IRA permanent-risk
// and unknown are kept separate - never merged, never
// guessed. AI advisor brief runs ONLY when a wash/IRA/
// unknown review item sits alongside a harvestable or
// blocked amount; clean/gain/unknown-only portfolios
// return the deterministic report with advisor_brief=null.
// No trades are placed and this is not tax advice.
const seen = {};
const lots = [];
$input.all().forEach(function(i) {
  const t = i.json;
  if (t && t.lot_id && !seen[t.lot_id]) { seen[t.lot_id] = true; lots.push(t); }
});
if (!lots.length) throw new Error('Harvest check failed: no lots reached the report');
lots.sort(function(a, b) { return a.seq - b.seq; });
function money(c) { return (c < 0 ? '-$' : '$') + (Math.abs(c) / 100).toFixed(2); }
function sumIf(pred, key) {
  return lots.filter(pred).reduce(function(s, t) { return s + (t[key] || 0); }, 0);
}
function count(status) { return lots.filter(function(t) { return t.status === status; }).length; }
const harv_st_c = sumIf(function(t) { return t.character === 'short-term'; }, 'harvestable_cents');
const harv_lt_c = sumIf(function(t) { return t.character === 'long-term'; }, 'harvestable_cents');
const harv_c = harv_st_c + harv_lt_c;
const deferred_c = sumIf(function() { return true; }, 'deferred_cents');
const blocked_c = sumIf(function() { return true; }, 'blocked_ira_cents');
const gain_not_harvested_c = sumIf(function(t) { return t.status === 'GAIN'; }, 'gain_cents');
// Schedule D netting, integer cents, signed gains.
const st_before_c = meta.realized_short_term_cents - meta.carryover_short_term_loss_cents;
const lt_before_c = meta.realized_long_term_cents - meta.carryover_long_term_loss_cents;
const total_before_c = st_before_c + lt_before_c;
const st_after_c = st_before_c - harv_st_c;
const lt_after_c = lt_before_c - harv_lt_c;
let net_gain_c = 0, net_loss_c = 0, st_loss_c = 0, lt_loss_c = 0;
if (st_after_c >= 0 && lt_after_c >= 0) {
  net_gain_c = st_after_c + lt_after_c;
} else if (st_after_c < 0 && lt_after_c < 0) {
  st_loss_c = -st_after_c; lt_loss_c = -lt_after_c;
  net_loss_c = st_loss_c + lt_loss_c;
} else {
  const combined = st_after_c + lt_after_c;
  if (combined >= 0) { net_gain_c = combined; }
  else {
    net_loss_c = -combined;
    if (st_after_c < 0) st_loss_c = net_loss_c; else lt_loss_c = net_loss_c;
  }
}
const isMfs = meta.filing_status === 'married_filing_separately' || meta.filing_status === 'mfs';
const filingKnown = ['single', 'married_filing_jointly', 'mfj', 'head_of_household', 'hoh',
  'married_filing_separately', 'mfs'].indexOf(meta.filing_status) !== -1;
const limit_c = isMfs ? 150000 : 300000;
let allowance_c = 0, carry_st_c = 0, carry_lt_c = 0, limit_unknown = false;
if (net_loss_c > 0) {
  if (!filingKnown) { limit_unknown = true; }
  else {
    allowance_c = Math.min(net_loss_c, limit_c);
    let remaining = allowance_c;
    const fromSt = Math.min(st_loss_c, remaining);
    carry_st_c = st_loss_c - fromSt; remaining -= fromSt;
    const fromLt = Math.min(lt_loss_c, remaining);
    carry_lt_c = lt_loss_c - fromLt;
  }
}
const carry_c = carry_st_c + carry_lt_c;
const first = lots[0];
const rebuy_warning = (meta.planned_rebuy_date
  && meta.planned_rebuy_date >= meta.planned_sale_date
  && meta.planned_rebuy_date <= first.wash_window_end)
  ? 'Planned rebuy ' + meta.planned_rebuy_date + ' falls inside the wash-sale window (through '
    + first.wash_window_end + ') - rebuying substantially identical shares then would wash the harvested loss; earliest safe rebuy is '
    + first.earliest_safe_rebuy_date + '.'
  : null;
const review = lots.filter(function(t) { return t.status !== 'HARVEST' && t.status !== 'GAIN'; });
const verdict = (review.length || rebuy_warning || limit_unknown) ? 'REVIEW_NEEDED' : 'HARVEST_READY';
const brief_route = (review.length && (harv_c > 0 || blocked_c > 0)) ? 'AI_BRIEF' : 'DETERMINISTIC';
const flags = [];
lots.forEach(function(t) { t.flags.forEach(function(f) { flags.push(f); }); });
if (rebuy_warning) flags.push(rebuy_warning);
if (limit_unknown) flags.push('Filing status "' + (meta.filing_status || 'missing')
  + '" is unknown, so the $3,000 vs $1,500 capital-loss limit is UNKNOWN, never guessed');
const totals = {
  lots_total: lots.length,
  harvest_count: count('HARVEST'),
  partial_wash_count: count('PARTIAL_WASH'),
  blocked_ira_count: count('BLOCKED_IRA'),
  gain_count: count('GAIN'),
  unknown_count: count('UNKNOWN'),
  harvestable_short_term_total: harv_st_c / 100,
  harvestable_long_term_total: harv_lt_c / 100,
  harvestable_total: harv_c / 100,
  wash_deferred_total: deferred_c / 100,
  ira_permanent_risk_total: blocked_c / 100,
  gain_not_harvested_total: gain_not_harvested_c / 100,
  planned_sale_date: meta.planned_sale_date,
  wash_window_start: first.wash_window_start,
  wash_window_end: first.wash_window_end,
  earliest_safe_rebuy_date: first.earliest_safe_rebuy_date,
  filing_status: meta.filing_status,
  net_short_before: st_before_c / 100,
  net_long_before: lt_before_c / 100,
  total_before: total_before_c / 100,
  net_short_after: st_after_c / 100,
  net_long_after: lt_after_c / 100,
  net_gain_after: net_gain_c / 100,
  net_loss_after: net_loss_c / 100,
  loss_offset_other_income: allowance_c / 100,
  loss_limit: filingKnown ? limit_c / 100 : null,
  carryforward_total: carry_c / 100,
  carryforward_short_term: carry_st_c / 100,
  carryforward_long_term: carry_lt_c / 100
};
const harvest_lines = lots.filter(function(t) { return t.action_item && t.status !== 'UNKNOWN'; })
  .map(function(t) { return t.action_item; });
const confirm_lines = lots.filter(function(t) { return t.status === 'UNKNOWN'; })
  .map(function(t) { return t.action_item; });
const action_lines = lots.filter(function(t) { return t.action_item; })
  .map(function(t) { return t.action_item; });
const netting_line = 'Schedule D netting: before harvest net short ' + money(st_before_c)
  + ', net long ' + money(lt_before_c) + ', total ' + money(total_before_c)
  + '; after harvesting ' + money(harv_c) + ' (short-term ' + money(harv_st_c)
  + ' + long-term ' + money(harv_lt_c) + ') net short ' + money(st_after_c)
  + ', net long ' + money(lt_after_c)
  + (net_gain_c > 0 ? ', net gain ' + money(net_gain_c) : '')
  + (net_loss_c > 0 ? ', net loss ' + money(net_loss_c)
    + (limit_unknown ? ', capital-loss limit UNKNOWN (filing status unknown)'
      : ', ' + money(allowance_c) + ' offsets other income (limit ' + money(limit_c)
        + (isMfs ? ', married filing separately' : '') + '), ' + money(carry_c)
        + ' carried forward (short-term ' + money(carry_st_c) + ', long-term ' + money(carry_lt_c) + ')') : '')
  + '. Wash-deferred ' + money(deferred_c) + ' and IRA permanent-risk ' + money(blocked_c)
  + ' are kept separate and are NOT in the harvestable total. Earliest safe rebuy '
  + first.earliest_safe_rebuy_date + ' (sale + 31 days).';
const brief_context = 'Portfolio: ' + meta.portfolio_label + '. Planned sale ' + meta.planned_sale_date
  + ', wash-sale window ' + first.wash_window_start + ' to ' + first.wash_window_end
  + ', earliest safe rebuy ' + first.earliest_safe_rebuy_date + '. Filing status: '
  + (meta.filing_status || 'unknown') + '. ' + lots.length + ' lots checked. Harvestable: short-term '
  + money(harv_st_c) + ' + long-term ' + money(harv_lt_c) + ' = ' + money(harv_c)
  + '. Wash-deferred (taxable replacement basis): ' + money(deferred_c)
  + ' (kept separate). IRA permanent-loss risk: ' + money(blocked_c)
  + ' (kept separate, never in the harvestable total). Gain lots not harvested: '
  + totals.gain_count + ' (+' + money(gain_not_harvested_c) + ', $0 harvested - do not claim them). Unknown: '
  + totals.unknown_count + ' lot(s), kept separate, never guessed. ' + netting_line
  + ' Lot action list (the ONLY lots to discuss): ' + (harvest_lines.length ? harvest_lines.join('; ') : 'none') + '.'
  + ' Confirm list (facts to confirm, do NOT put these on the harvest list and do NOT add any amount for them): '
  + (confirm_lines.length ? confirm_lines.join('; ') : 'none') + '.'
  + (rebuy_warning ? ' Rebuy warning: ' + rebuy_warning : '');
const next_step = verdict === 'HARVEST_READY'
  ? 'Harvest-ready as entered: ' + money(harv_c) + ' harvestable (short-term ' + money(harv_st_c)
    + ' + long-term ' + money(harv_lt_c) + '), no wash-sale purchase in the window, earliest safe rebuy '
    + first.earliest_safe_rebuy_date + '. ' + netting_line
    + ' No trades have been placed and this is not tax advice; a CPA or tax advisor must review before any sale.'
  : (brief_route === 'AI_BRIEF'
    ? 'Advisor brief draft below. No trades have been placed and this is not tax advice; a CPA or tax advisor must review before any sale.'
    : 'Next step: no verified harvestable amount needs an advisor brief on this portfolio, but review is still needed - '
      + (confirm_lines.join('; ') || netting_line)
      + '. No trades have been placed and this is not tax advice; a CPA or tax advisor must review before any sale.');
return [{json: {
  portfolio_label: meta.portfolio_label, planned_sale_date: meta.planned_sale_date,
  filing_status: meta.filing_status, source: meta.source, lots: lots,
  lot_lines: lots.map(function(t) { return t.lot_line; }),
  harvest_lines: harvest_lines, action_lines: action_lines,
  totals: totals, verdict: verdict, brief_route: brief_route,
  flags: flags, netting_line: netting_line, rebuy_warning: rebuy_warning,
  brief_context: brief_context, advisor_brief: null, next_step: next_step,
  note: 'Planned sale ' + meta.planned_sale_date + ': harvestable ' + money(harv_c)
    + ' (short-term ' + money(harv_st_c) + ' + long-term ' + money(harv_lt_c) + '), wash-deferred '
    + money(deferred_c) + ' separate, IRA permanent-risk ' + money(blocked_c) + ' separate, '
    + totals.unknown_count + ' unknown separate, ' + totals.gain_count + ' gain lot(s) $0 harvested. '
    + netting_line + ' No trades have been placed and this is not tax advice; a CPA or tax advisor must review before any sale.'
}}];
"""

PARSE_JS = """// AI Agent output {output: '<json>'} for the flagged
// portfolio - recover the advisor brief draft and
// re-attach it to the checked portfolio. Every number
// always comes from Harvest Totals Check, never the AI.
// The brief is a draft for a human to review - no trades
// are placed, this is not tax advice, and a CPA or tax
// advisor must review before any sale.
const base = $('Harvest Totals Check').first().json;
function textOf(raw) {
  if (typeof raw === 'string') return raw.trim();
  if (raw && typeof raw === 'object') return (raw.output || raw.text || raw.message || '').toString().trim();
  return '';
}
let raw = textOf($json.output);
raw = raw.replace(/```json/gi, '').replace(/```/g, '').trim();
let parsed = null;
try { parsed = JSON.parse(raw); } catch (e) {
  const m = raw.match(/\\{[\\s\\S]*\\}/);
  if (m) { try { parsed = JSON.parse(m[0]); } catch (e2) { parsed = null; } }
}
let draft = parsed && parsed.advisor_brief ? parsed.advisor_brief.toString().trim() : '';
const fallback = 'Advisor brief draft for this portfolio: ' + base.harvest_lines.join('; ')
  + '. Harvestable total $' + base.totals.harvestable_total.toFixed(2)
  + ' (short-term $' + base.totals.harvestable_short_term_total.toFixed(2)
  + ' + long-term $' + base.totals.harvestable_long_term_total.toFixed(2)
  + '); wash-deferred $' + base.totals.wash_deferred_total.toFixed(2)
  + ' and IRA permanent-risk $' + base.totals.ira_permanent_risk_total.toFixed(2)
  + ' kept separate. ' + base.netting_line + ' '
  + (base.action_lines.length > base.harvest_lines.length
    ? 'Also confirm: ' + base.action_lines.filter(function(l) { return base.harvest_lines.indexOf(l) === -1; }).join('; ') + '. '
    : '')
  + 'Draft for human review - no trades have been placed and this is not tax advice; a CPA or tax advisor must review before any sale.';
return {json: Object.assign({}, base, {advisor_brief: draft || fallback})};
"""

BUILD_REPORT_JS = """const d = $json;
function esc(v) {
  return (v === null || v === undefined ? '-' : v.toString())
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}
function money(v) { return v === null || v === undefined ? 'UNKNOWN' : '$' + v.toFixed(2); }
const rows = d.lots.map(function(t) {
  return '<tr><td>' + esc(t.symbol) + '</td><td>' + esc(t.character || '-') + '</td><td>'
    + esc(t.status) + '</td><td>' + money(t.loss_amount) + '</td><td>'
    + money(t.harvestable_amount) + '</td><td>'
    + (t.deferred_amount > 0 ? money(t.deferred_amount) + ' deferred' : '-')
    + '</td><td>'
    + (t.blocked_ira_amount > 0 ? money(t.blocked_ira_amount) + ' IRA permanent-risk (separate)' : '-')
    + '</td><td>' + esc(t.flags.join('; ') || '-') + '</td></tr>';
}).join('');
const t = d.totals;
const html = '<!DOCTYPE html><html><head><meta charset="utf-8"><title>Tax-Loss Harvest Check - ' + esc(d.portfolio_label) + '</title></head><body>'
  + '<h1>Tax-Loss Harvest Check</h1>'
  + '<p>' + esc(d.portfolio_label) + ' | Planned sale: ' + esc(d.planned_sale_date)
  + ' | Wash-sale window: ' + esc(t.wash_window_start) + ' to ' + esc(t.wash_window_end)
  + ' | Earliest safe rebuy: ' + esc(t.earliest_safe_rebuy_date) + ' | Verdict: ' + d.verdict + '</p>'
  + '<p><strong>Harvestable ' + money(t.harvestable_total) + ' (short-term ' + money(t.harvestable_short_term_total)
  + ' + long-term ' + money(t.harvestable_long_term_total) + '). Wash-deferred ' + money(t.wash_deferred_total)
  + ' separate. IRA permanent-risk ' + money(t.ira_permanent_risk_total) + ' separate. '
  + t.gain_count + ' gain lot(s) $0 harvested, ' + t.unknown_count + ' unknown separate.</strong></p>'
  + '<p>' + esc(d.netting_line) + '</p>'
  + '<table border="1" cellpadding="6"><tr><th>Symbol</th><th>Character</th><th>Status</th><th>Loss</th><th>Harvestable</th><th>Wash-deferred</th><th>IRA risk</th><th>Flags</th></tr>' + rows + '</table>'
  + (d.advisor_brief ? '<p><em>' + esc(d.advisor_brief) + '</em></p>' : '<p><em>' + esc(d.next_step) + '</em></p>')
  + '<p><small>Deterministic code decides in integer cents: character held more than one year = long-term, one year or less = short-term; wash-sale window 30 days before through 30 after the sale; partial repurchase disallows only matched shares (taxable = deferred into replacement basis, IRA = permanent-loss risk with no basis increase, Rev. Rul. 2008-5); gain lots never harvested; missing basis/acquisition date/price or unknown substantially-identical status = UNKNOWN, never guessed, kept separate. Schedule D netting short vs short, long vs long, then crossover; net loss offsets other income up to $3,000 ($1,500 married filing separately), remainder carried forward keeping character, short-term used first. AI only drafts the advisor brief from the verified numbers when a wash/IRA/unknown review item is present. No trades are placed and this is not tax advice; a CPA or tax advisor must review before any sale. Substantially identical is a facts question the workflow never decides on its own.</small></p>'
  + '</body></html>';
return [{json: Object.assign({}, d, {report_html: html})}];
"""

LOG_JS = """const d = $json;
return [{json: {
  logged: true,
  portfolio_label: d.portfolio_label,
  planned_sale_date: d.planned_sale_date,
  source: d.source,
  verdict: d.verdict,
  totals: d.totals,
  flags: d.flags,
  summary: 'Tax-loss harvest check ' + d.portfolio_label + ': ' + d.verdict + ', $'
    + d.totals.harvestable_total + ' harvestable (short-term $'
    + d.totals.harvestable_short_term_total + ' + long-term $'
    + d.totals.harvestable_long_term_total + '), $'
    + d.totals.wash_deferred_total + ' wash-deferred separate, $'
    + d.totals.ira_permanent_risk_total + ' IRA permanent-risk separate, '
    + d.totals.unknown_count + ' unknown separate.'
}}];
"""

DRAFT_PROMPT = (
    "={{ '<context>You draft a short advisor brief for one taxable portfolio checked by deterministic code - you did NOT decide any number, and you must never say any trade has been placed, never recommend a specific trade as tax advice, and never decide whether a security is substantially identical. A CPA or tax advisor must review before any sale. Use ONLY the verified numbers and lists given; never invent a number, symbol or fact that is not in the input. The lot action list is the ONLY lots to discuss, each with its exact character, harvestable amount, and any deferred or IRA-blocked amount kept separate. Unknown lots go on a separate confirm list only, never on the harvest list, with no amount added for them. Gain lots are never claimed as harvestable. Harvestable, wash-deferred and IRA permanent-risk totals are never merged.</context>'"
    " + '<task>Return ONLY one JSON object, no markdown, no fences, no commentary, with flat keys: verdict, advisor_brief.</task>'"
    " + '<input>Verdict: ' + $json.verdict + ' | ' + $json.brief_context + '</input>'"
    " + '<rules>verdict must be exactly the verdict given. advisor_brief: under 200 words, plain and direct, addressed to the advisor/CPA reviewing the planned sale. Name each action-list lot with its character and exact harvestable amount, any wash-deferred amount as deferred into replacement basis, and any IRA amount as permanent-loss risk kept separate. Then the harvestable short-term, long-term and total amounts, the wash-deferred and IRA permanent-risk totals separately, the Schedule D netting result exactly as given, and the earliest safe rebuy date. Then name each confirm-list lot only as a fact to confirm, with no amount for it. Never add a number or fact not in the input. End with exactly: " + ENDING + "</rules>' }}"
)

STICKY = """## AI Tax-Loss Harvest Checker (demo portfolio - schedule runs labelled demo)
Two days before December 31, a $1,500 tax loss looked harvestable - until a purchase inside an IRA turned it into a loss that could vanish forever. Portfolio Webhook POST /tax-loss-harvest-checker ({portfolio_label, planned_sale_date, filing_status, realized_short_term, realized_long_term, carryover_short_term_loss, carryover_long_term_loss, planned_rebuy_date, lots:[{lot_id, symbol, shares, basis_per_share, current_price, acquisition_date, recent_purchases:[{account_type: taxable|spouse_taxable|ira|spouse_ira|roth_ira, shares, purchase_date, substantially_identical}]}]}) + daily Schedule (07:00, demo portfolio until a real portfolio feed is connected). Deterministic Code in integer cents: character held >1 year = long-term, <=1 year = short-term (CCC acquired 2025-12-30, sold 2026-12-29 = 364 days, still short-term); wash-sale window 29 Nov 2026-28 Jan 2027 (30 days before/after sale); partial repurchase disallows only matched shares (CCC 10-sh dividend reinvestment 2026-12-15: $90 deferred into replacement basis, $630 harvestable); IRA repurchase = PERMANENT-loss risk, no basis increase, Rev. Rul. 2008-5 (DDD $1,500 blocked, spouse IRA bought 60 sh 2026-12-20, kept separate); gain lots never harvested (EEE +$600 trap, $0); missing basis = UNKNOWN, never guessed (FFF separate). Harvestable $4,930 (short-term $3,130 + long-term $1,800); Schedule D netting net gain $11,000 -> $6,070; net loss offsets other income up to $3,000 ($1,500 MFS), rest carried forward keeping character; earliest safe rebuy 29 Jan 2027. AI (Groq) drafts the advisor brief ONLY when a wash/IRA/unknown review item is present, only from verified numbers; clean/gain/unknown-only portfolios get the deterministic report, brief=null. No trades placed, not tax advice; CPA/advisor review required."""


def switch_rule(status, field="status"):
    return {
        "conditions": {
            "options": {"caseSensitive": True, "leftValue": "",
                        "typeValidation": "loose", "version": 2},
            "conditions": [{
                "id": str(uuid.uuid4()),
                "leftValue": "={{ $json." + field + " }}",
                "rightValue": status,
                "operator": {"type": "string", "operation": "equals"},
            }],
            "combinator": "and",
        },
        "renameOutput": True,
        "outputKey": status,
    }


def node(name, ntype, version, x, y, params, extra=None):
    n = {"id": nid(), "name": name, "type": ntype, "typeVersion": version,
         "position": [x, y], "parameters": params}
    if extra:
        n.update(extra)
    return n


def build():
    nodes = [
        node("README Note", "n8n-nodes-base.stickyNote", 1, 0, 0,
             {"color": 4, "content": STICKY, "height": 400, "width": 680}),
        node("Daily Schedule (07:00 demo)", "n8n-nodes-base.scheduleTrigger", 1.2, 0, 460,
             {"rule": {"interval": [{"field": "cronExpression",
                                     "expression": "0 7 * * *"}]}},
             {"notes": "Daily tax-loss harvest check 07:00. Runs the labelled demo taxable portfolio until a real portfolio feed is connected; live portfolios arrive on the webhook."}),
        node("Portfolio Webhook", "n8n-nodes-base.webhook", 2, 0, 680,
             {"httpMethod": "POST", "options": {}, "path": WEBHOOK_PATH,
              "responseMode": "responseNode"},
             {"notes": "POST one taxable portfolio here (JSON): {portfolio_label: 'Taxable portfolio', planned_sale_date: '2026-12-29', filing_status: 'single', realized_short_term: 4200, realized_long_term: 6800, carryover_short_term_loss: 0, carryover_long_term_loss: 0, planned_rebuy_date: null, lots: [{lot_id: 'L1', symbol: 'AAA', shares: 100, basis_per_share: 80, current_price: 55, acquisition_date: '2026-03-02', recent_purchases: []}, ...]}. Missing basis/date/price or unknown substantially-identical status = UNKNOWN, never guessed. No trades placed, not tax advice; CPA review required.",
              "webhookId": WEBHOOK_ID}),
        node("Validate Lots", "n8n-nodes-base.code", 2, 280, 560,
             {"jsCode": VALIDATE_JS}),
        node("Check Harvest Risk", "n8n-nodes-base.code", 2, 520, 560,
             {"jsCode": CHECK_JS}),
        node("Route by Status", "n8n-nodes-base.switch", 3.2, 760, 560,
             {"mode": "rules",
              "rules": {"values": [switch_rule("HARVEST"),
                                   switch_rule("PARTIAL_WASH"),
                                   switch_rule("BLOCKED_IRA"),
                                   switch_rule("GAIN"),
                                   switch_rule("UNKNOWN")]},
              "options": {"fallbackOutput": "extra",
                          "renameFallbackOutput": True,
                          "fallbackOutputKey": "UNKNOWN"}}),
        node("Merge Lots", "n8n-nodes-base.merge", 3, 1000, 560,
             {"mode": "append", "numberInputs": 6, "options": {}}),
        node("Harvest Totals Check", "n8n-nodes-base.code", 2, 1240, 560,
             {"jsCode": TOTALS_JS}),
        node("Route by Verdict", "n8n-nodes-base.switch", 3.2, 1480, 560,
             {"mode": "rules",
              "rules": {"values": [switch_rule("DETERMINISTIC", "brief_route"),
                                   switch_rule("AI_BRIEF", "brief_route")]},
              "options": {"fallbackOutput": "extra",
                          "renameFallbackOutput": True,
                          "fallbackOutputKey": "AI_BRIEF"}}),
        node("AI Advisor Brief Draft", "@n8n/n8n-nodes-langchain.agent", 3.1, 1720, 300,
             {"promptType": "define", "text": DRAFT_PROMPT,
              "options": {"systemMessage": "You draft a short advisor brief for one flagged taxable portfolio, only from the verified numbers and lists given. Action list only for harvestable/deferred/blocked amounts, each kept separate; unknown lots are confirm items only with no amount; gain lots are never claimed. Never say any trade was placed; never give tax advice; a CPA or tax advisor must review before any sale; never invent numbers. Return ONLY the JSON object - no markdown, no fences, no extra commentary."}}),
        node("Parse Brief", "n8n-nodes-base.code", 2, 1960, 300,
             {"jsCode": PARSE_JS, "mode": "runOnceForEachItem"}),
        node("Merge Results", "n8n-nodes-base.merge", 3, 2200, 560,
             {"mode": "append", "numberInputs": 2, "options": {}}),
        node("Build Harvest Report", "n8n-nodes-base.code", 2, 2440, 560,
             {"jsCode": BUILD_REPORT_JS}),
        node("Respond — Harvest Check", "n8n-nodes-base.respondToWebhook", 1.1, 2680, 560,
             {"respondWith": "text",
              "responseBody": "={{ JSON.stringify($json) }}",
              "options": {"responseHeaders": {"entries": [
                  {"name": "Content-Type", "value": "application/json; charset=utf-8"}]}}}),
        node("Log Run Summary", "n8n-nodes-base.code", 2, 2920, 560,
             {"jsCode": LOG_JS}),
        node("Groq Chat Model", "@n8n/n8n-nodes-langchain.lmChatGroq", 1, 1720, 60,
             {"model": "openai/gpt-oss-120b",
              "options": {"temperature": 0.3, "maxTokensToSample": 8000}},
             {"credentials": {"groqApi": {"id": GROQ_CREDENTIAL_ID, "name": "Groq account"}}}),
    ]

    connections = {}
    for src, dst, inp in [
        ("Daily Schedule (07:00 demo)", "Validate Lots", 0),
        ("Portfolio Webhook", "Validate Lots", 0),
        ("Validate Lots", "Check Harvest Risk", 0),
        ("Check Harvest Risk", "Route by Status", 0),
        ("Merge Lots", "Harvest Totals Check", 0),
        ("Harvest Totals Check", "Route by Verdict", 0),
        ("AI Advisor Brief Draft", "Parse Brief", 0),
        ("Parse Brief", "Merge Results", 0),
        ("Merge Results", "Build Harvest Report", 0),
        ("Build Harvest Report", "Respond — Harvest Check", 0),
        ("Respond — Harvest Check", "Log Run Summary", 0),
    ]:
        connections.setdefault(src, {"main": [[]]})
        connections[src]["main"][0].append({"index": inp, "node": dst, "type": "main"})
    connections["Route by Status"] = {"main": [
        [{"index": i, "node": "Merge Lots", "type": "main"}] for i in range(6)
    ]}
    # DETERMINISTIC (clean harvest, gain-only, or
    # unknown-only) skips the AI: brief stays null,
    # next_step carries the action. AI_BRIEF (wash/IRA/
    # unknown review item + harvestable/blocked) and
    # fallback go to the AI draft.
    connections["Route by Verdict"] = {"main": [
        [{"index": 1, "node": "Merge Results", "type": "main"}],
        [{"index": 0, "node": "AI Advisor Brief Draft", "type": "main"}],
        [{"index": 0, "node": "AI Advisor Brief Draft", "type": "main"}],
    ]}
    connections["Groq Chat Model"] = {"ai_languageModel": [
        [{"index": 0, "node": "AI Advisor Brief Draft", "type": "ai_languageModel"}],
    ]}

    return {"id": WORKFLOW_ID, "active": True, "connections": connections,
            "name": WORKFLOW_NAME, "nodes": nodes, "pinData": {},
            "settings": {"executionOrder": "v1"}}


if __name__ == "__main__":
    wf = build()
    out = "/home/hatch/workspace/projects/ai-tax-loss-harvest-checker/harvest.json"
    with open(out, "w") as f:
        json.dump(wf, f, indent=1, ensure_ascii=False)
    print("wrote", out, "nodes:", len(wf["nodes"]), "id:", wf["id"])
    print("webhookId:", WEBHOOK_ID)
