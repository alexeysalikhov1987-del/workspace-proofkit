#!/usr/bin/env bash
# Run in a disposable home. stdout is one machine-readable verification report.
set -euo pipefail
if (( $# > 1 )) || { (( $# == 1 )) && [[ $1 != --ffmpeg ]]; }; then
  echo 'Usage: bash try.sh [--ffmpeg]' >&2
  exit 2
fi
# Keep the caller's working directory so relative TMPDIR still works.
installer="$(dirname -- "${BASH_SOURCE[0]}")/install.py"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export HOME="$work"
if (( $# == 0 )); then
  python3 -IB "$installer"
else
  python3 -IB "$installer" > "$work/core.json" || { cat "$work/core.json"; exit 1; }
  python3 -IB "$work/.local/share/workspace-proofkit/verify.py" --suite ffmpeg
fi
