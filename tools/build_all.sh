#!/usr/bin/env bash
# build_all.sh — يـcompili كل مشروع فيه platformio.ini (+ envs ديال CI: [env:ci-*])
set -euo pipefail
cd "$(dirname "$0")/.."

# sed ماشي grep -P: باش يخدم حتى على macOS
ci_envs() { sed -n 's/^\[env:\(ci-[^]]*\)\].*/\1/p' "$1"; }

build_one() {   # $1 = dir, $2 = log
  pio run -d "$1" > "$2" 2>&1 || return 1
  for e in $(ci_envs "$1/platformio.ini"); do
    pio run -d "$1" -e "$e" >> "$2" 2>&1 || return 1
  done
}

fail=0
for ini in $(find . -name platformio.ini -not -path '*/.pio/*' | sort); do
  dir=$(dirname "$ini")
  log="/tmp/pio_$(basename "$dir").log"
  echo "▶ $dir"
  if build_one "$dir" "$log"; then
    echo "  ✅ OK"
  else
    echo "  ❌ FAILED — tail:"
    tail -20 "$log"
    fail=1
  fi
done
exit $fail
