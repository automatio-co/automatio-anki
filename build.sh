#!/usr/bin/env bash
# The file to upload to AnkiWeb.
set -euo pipefail
cd "$(dirname "$0")/addon"
mkdir -p ../dist
rm -f ../dist/automatio.ankiaddon
zip -q ../dist/automatio.ankiaddon ./*.py config.json config.md manifest.json LICENSE
