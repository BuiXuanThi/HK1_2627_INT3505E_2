#!/usr/bin/env bash
set -e
BASE="http://localhost:8011"

echo "=== 1. No token → 401 ==="
curl -s -o /dev/null -w "%{http_code}" "$BASE/items" && echo

echo "=== 2. Get token ==="
TOKEN=$(curl -s -X POST "$BASE/token" \
  -H "Content-Type: application/json" \
  -d '{"username":"tester"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['token'])")
echo "TOKEN=$TOKEN"

echo "=== 3. Create item → 201 ==="
curl -i -X POST "$BASE/items" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"name":"Widget A"}'

echo ""
echo "=== 4. Rate limit test → 429 (after 10 rapid calls) ==="
for i in $(seq 1 11); do
  CODE=$(curl -s -o /dev/null -w "%{http_code}" -X POST "$BASE/items" \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer $TOKEN" \
    -d "{\"name\":\"item$i\"}")
  echo "  Call $i → $CODE"
done
