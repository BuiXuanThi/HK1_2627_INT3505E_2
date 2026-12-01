#!/usr/bin/env bash
set -e
BASE="http://localhost:8022"

echo "=== Lớp 4: Auth – 401 without token ==="
curl -i "$BASE/items"
echo ""

echo "=== Lớp 1: Get token (secrets from env) ==="
TOKEN=$(curl -s -X POST "$BASE/token" \
  -H "Content-Type: application/json" \
  -d '{"username":"admin"}' | python3 -c "import sys,json;print(json.load(sys.stdin)['token'])")
echo "TOKEN=$TOKEN"

echo ""
echo "=== Lớp 4: Validation – 422 invalid name ==="
curl -i -X POST "$BASE/items" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"name":"","price":10}'

echo ""
echo "=== CRUD: Create → 201 ==="
curl -i -X POST "$BASE/items" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"name":"Laptop","price":999}'

echo ""
echo "=== CRUD: List ==="
curl -i "$BASE/items" -H "Authorization: Bearer $TOKEN"

echo ""
echo "=== CRUD: Update → 200 ==="
curl -i -X PUT "$BASE/items/1" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"name":"Laptop Pro","price":1299}'

echo ""
echo "=== CRUD: Delete → 200 ==="
curl -i -X DELETE "$BASE/items/1" -H "Authorization: Bearer $TOKEN"

echo ""
echo "=== Lớp 2: Talisman headers (check CSP, X-Content-Type-Options) ==="
curl -I "$BASE/healthz"

echo ""
echo "=== Lớp 3: Rate limit → 429 ==="
for i in $(seq 1 12); do
  CODE=$(curl -s -o /dev/null -w "%{http_code}" -X POST "$BASE/items" \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer $TOKEN" \
    -d "{\"name\":\"item$i\",\"price\":$i}")
  echo "  Call $i → $CODE"
done
