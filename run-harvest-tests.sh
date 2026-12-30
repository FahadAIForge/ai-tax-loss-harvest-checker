#!/bin/bash
set -u
DIR="$(cd "$(dirname "$0")" && pwd)"
URL="${HARVEST_URL:-http://localhost:5678/webhook/tax-loss-harvest-checker}"
run_one() {
  local key="$1"; local payload="$DIR/tests/test-${key}.json"; local out="$DIR/tests/test-${key}-response.json"
  echo "=== TEST $key $(TZ=America/Los_Angeles date '+%H:%M:%S PST') ==="
  local code start end elapsed
  start=$(date +%s)
  code=$(curl -s -o "$out" -w "%{http_code}" --max-time 240 -X POST "$URL" -H "Content-Type: application/json" --data @"$payload")
  end=$(date +%s); elapsed=$((end - start))
  echo "HTTP $code in ${elapsed}s"
  if [ "$code" = "200" ]; then python3 - "$out" <<'PYEOF'
import json, sys
d = json.load(open(sys.argv[1]))
print("verdict:", d.get("verdict"), "brief_route:", d.get("brief_route"), "totals:", d.get("totals"))
print("lots:", d.get("lot_lines"))
print("harvest:", d.get("harvest_lines"))
print("netting:", d.get("netting_line"))
print("next_step:", (d.get("next_step") or "-")[:400])
print("advisor_brief:", (d.get("advisor_brief") or "-")[:1400])
PYEOF
  else echo "FAILED - see $out"; head -c 500 "$out"; echo; fi
}
if [ $# -gt 0 ]; then for k in "$@"; do run_one "$k"; done; else
run_one T2; run_one T3; run_one T4; run_one T5; sleep 75; run_one T1
fi
