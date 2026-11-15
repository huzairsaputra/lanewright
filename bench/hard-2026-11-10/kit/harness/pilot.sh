#!/usr/bin/env bash
# Run ONE cell of the throwaway Codex pilot schedule (out/pilot/schedule-pilot-codex.json). Pilot runs are not data.
#   pilot.sh <index 0..3> [--resume]
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
export HARNESS_OUT="$here/out/pilot"
case "${1:-}" in 0|1|2|3) ;; *) echo "usage: pilot.sh <0..3> [--resume]" >&2; exit 2 ;; esac
idx="$1"; shift
exec bash "$here/run_cell.sh" "$HARNESS_OUT/schedule-pilot-codex.json" "$idx" --profile run "$@"
