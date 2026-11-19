#!/usr/bin/env bash
set -euo pipefail

URL="${1:?hasznalat: smoke_test.sh <url> [verzio]}"
VERSION="${2:-}"

ok() { echo "OK   - $*"; }
fail() { echo "FAIL - $*" >&2; exit 1; }

for i in $(seq 1 30); do
  curl -fs "$URL/health" >/dev/null 2>&1 && break
  [ "$i" -eq 30 ] && fail "nem indult el az app"
  sleep 1
done

health=$(curl -fsS "$URL/health")
[ "$(jq -r .status <<<"$health")" = "ok" ] || fail "health: $health"
running=$(jq -r .version <<<"$health")
ok "health (verzio: $running)"

if [ -n "$VERSION" ]; then
  [ "$running" = "$VERSION" ] || fail "rossz verzio fut: $running, kellett: $VERSION"
  ok "a jo verzio fut"
fi

page=$(curl -fsS "$URL/")
grep -q "Ételrendelő mini app" <<<"$page" || fail "fooldal"
ok "fooldal"

n=$(curl -fsS "$URL/api/menu" | jq length)
[ "$n" -ge 1 ] || fail "ures etlap"
ok "etlap ($n db)"

order=$(curl -fsS -X POST "$URL/api/orders" -H "Content-Type: application/json" \
  -d '{"customer":"Smoke Teszt","address":"Kistarcsa","items":[{"item_id":3,"qty":2}],"coupon":"ELSO20"}')
id=$(jq -r .id <<<"$order")
total=$(jq -r .total <<<"$order")
[ "$total" = "5584" ] || fail "rossz vegosszeg: $total"
ok "rendeles leadva (#$id, $total Ft)"

status=$(curl -fsS "$URL/api/orders/$id" | jq -r .status)
[ "$status" = "fogadva" ] || fail "statusz: $status"
ok "rendeles lekerdezes ($status)"

status=$(curl -fsS -X PATCH "$URL/api/orders/$id/status" -H "Content-Type: application/json" \
  -d '{"status":"készül"}' | jq -r .status)
[ "$status" = "készül" ] || fail "statusz valtas: $status"
ok "statusz valtas ($status)"

code=$(curl -s -o /dev/null -w '%{http_code}' -X POST "$URL/api/orders" \
  -H "Content-Type: application/json" \
  -d '{"customer":"X","address":"Y","items":[{"item_id":999,"qty":1}]}')
[ "$code" = "400" ] || fail "hibas rendelesre $code jott"
ok "hibas rendeles -> 400"

echo "minden rendben"
