#!/usr/bin/env bash
# build_all.sh — يـcompili كل مشروع فيه platformio.ini
set -euo pipefail
cd "$(dirname "$0")/.."

fail=0
for ini in $(find . -name platformio.ini -not -path '*/.pio/*' | sort); do
  dir=$(dirname "$ini")
  echo "▶ $dir"
  if pio run -d "$dir" > "/tmp/pio_$(basename "$dir").log" 2>&1; then
    echo "  ✅ OK"
  else
    echo "  ❌ FAILED — tail:"
    tail -20 "/tmp/pio_$(basename "$dir").log"
    fail=1
  fi
done
exit $fail
