#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
for file in env.sh bin/wpk-graph bin/wpk-pdf bin/plugin-eval; do
  bash -n "$file"
done
export PYTHONDONTWRITEBYTECODE=1
python3 -B -m unittest discover -s tests -v
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export HOME="$work"
python3 -IB install.py
source "$HOME/.local/share/workspace-proofkit/env.sh"
python3 -IB "$WPK/verify.py"
