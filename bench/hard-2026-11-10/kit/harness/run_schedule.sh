#!/usr/bin/env bash
# Run the cells of a schedule one after another (serial, never two at once).
#   run_schedule.sh <schedule.json> [--from N] [--to N] [--profile run|afk]
# N is a 0-based index, both ends inclusive. Stops on: run_cell exit 3 (limit wait over 12 h), ABORT-API (exit 5), any
# other non-zero exit, or two invalid-model cells in a row. Prints one line per cell:
#   <index> <repo-name> <status> invalid=<bool> models=<ok|mismatch|not-applicable> dod=<met>/<total> hidden=<n>/4
set -uo pipefail
# whole-script block: bash parses the entire { ... } before running it, so editing this file while a run is in progress cannot break that run
{ # whole-script block
here="$(cd "$(dirname "$0")" && pwd)"
usage() { echo "usage: run_schedule.sh <schedule.json> [--from N] [--to N] [--profile run|afk]" >&2; exit 2; }
[ $# -ge 1 ] || usage
sched="$1"; shift
from=0 to="" profile=run
while [ $# -gt 0 ]; do
  case "$1" in
    --from) [ $# -ge 2 ] || usage; from="$2"; shift 2 ;;
    --to) [ $# -ge 2 ] || usage; to="$2"; shift 2 ;;
    --profile) [ $# -ge 2 ] || usage; profile="$2"; shift 2 ;;
    *) usage ;;
  esac
done
[ -f "$sched" ] || { echo "no such schedule: $sched" >&2; exit 2; }
out="${HARNESS_OUT:-$here/out}"
total="$(py -I "$here/cell_lib.py" count "$sched")" || exit 2
[ -n "$to" ] || to=$((total - 1))
[ "$to" -lt "$total" ] || to=$((total - 1))
bad_in_row=0
for ((i = from; i <= to; i++)); do
  before="$(wc -l <"$out/results.jsonl" 2>/dev/null || echo 0)"
  "$here/run_cell.sh" "$sched" "$i" --profile "$profile"
  rc=$?
  after="$(wc -l <"$out/results.jsonl" 2>/dev/null || echo 0)"
  if [ "$after" -gt "$before" ]; then
    IFS=$'\t' read -r nm st inv mc dod hid < <(py -I "$here/cell_lib.py" last "$out/results.jsonl")
    echo "$i $nm $st invalid=$inv models=$mc dod=$dod hidden=$hid/4"
    if [ "$mc" = mismatch ]; then bad_in_row=$((bad_in_row + 1)); else bad_in_row=0; fi
  else
    echo "$i $(py -I "$here/cell_lib.py" summary-line "$sched" "$i" | cut -d' ' -f2) NOT-RECORDED rc=$rc"
  fi
  case "$rc" in
    0) ;;
    3) echo "stop: limit wait would exceed 12 hours at cell $i (resume later with --from $i)" >&2; exit 3 ;;
    5) echo "stop: ABORT-API at cell $i (apiKeySource was not none)" >&2; exit 5 ;;
    *) echo "stop: run_cell exited $rc at cell $i" >&2; exit "$rc" ;;
  esac
  if [ "$bad_in_row" -ge 2 ]; then echo "stop: two invalid-model cells in a row (cell $i); fix the setting, then continue with --from $((i + 1))" >&2; exit 4; fi
done
echo "schedule done: cells $from..$to"
}
