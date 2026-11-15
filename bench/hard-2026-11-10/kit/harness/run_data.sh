#!/usr/bin/env bash
# Run the REAL data schedule from harness/out. Not for pilots.
#   run_data.sh <1|2|extra>                       serial: out/schedule-<stage>.json, results in out/
#   run_data.sh <1|2|extra> --platform claude|codex   one lane of the cross-vendor parallel run (pre-registration 8b):
#                                                 out/schedule-<stage>-<platform>.json, results in out/data-<platform>/
#   extra args: [--from N] [--to N]  (0-based, inclusive; see run_schedule.sh)
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
case "${1:-}" in 1|2|extra) stage="$1"; shift ;; *) echo "usage: run_data.sh <1|2|extra> [--platform claude|codex] [--from N] [--to N]" >&2; exit 2 ;; esac
lane=""
if [ "${1:-}" = "--platform" ]; then
  case "${2:-}" in claude|codex) lane="$2"; shift 2 ;; *) echo "--platform needs claude or codex" >&2; exit 2 ;; esac
fi
if [ -n "$lane" ]; then
  export HARNESS_OUT="$here/out/data-$lane"; sched="$here/out/schedule-$stage-$lane.json"
else
  export HARNESS_OUT="$here/out"; sched="$here/out/schedule-$stage.json"
fi
[ -f "$sched" ] || { echo "no schedule: $sched (run plan_order.py, and split_schedule.py for lanes)" >&2; exit 2; }
mkdir -p "$HARNESS_OUT"
exec bash "$here/run_schedule.sh" "$sched" --profile run "$@"
