#!/usr/bin/env bash
# Runs the packed add-on inside real Anki (needs `pip install aqt[qt6]`, a display).
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
base=$(mktemp -d)
out=${1:-$root/e2e-out}
mkdir -p "$out" "$base/addons21/automatio" "$base/addons21/zz_driver"
cp "$root"/addon/*.py "$root"/addon/*.json "$root"/addon/config.md "$base/addons21/automatio/"
cp "$root/e2e/driver/__init__.py" "$base/addons21/zz_driver/"
python3 "$root/e2e/setup_profile.py" "$base"
python3 "$root/e2e/fake_api.py" &
fake=$!
trap 'kill $fake; rm -rf "$base"' EXIT
E2E_OUT="$out" QT_QPA_PLATFORM=xcb timeout 180 xvfb-run -a anki -b "$base" -p test || true
cat "$out/result.json"
python3 - "$out/result.json" <<'PY'
import json, sys
result = json.load(open(sys.argv[1]))
assert result.get("backs") == ["Le chien dort.", "Le chien dort."], result
print("OK: both notes were filled inside Anki")
PY
