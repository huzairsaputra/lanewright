#!/usr/bin/env bash
# Run ONE cell of the throwaway Claude pilot schedule (out/pilot-claude/schedule-pilot-claude.json). Pilot runs are not data.
# Separate output dir from pilot.sh so a Claude pilot can run beside a Codex pilot.
#   pilot_claude.sh <index 0..2> [--resume]
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
export HARNESS_OUT="$here/out/pilot-claude"
case "${1:-}" in 0|1|2) ;; *) echo "usage: pilot_claude.sh <0..2> [--resume]" >&2; exit 2 ;; esac
idx="$1"; shift
exec bash "$here/run_cell.sh" "$HARNESS_OUT/schedule-pilot-claude.json" "$idx" --profile run "$@"
