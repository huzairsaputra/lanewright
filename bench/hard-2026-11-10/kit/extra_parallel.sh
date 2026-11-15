#!/usr/bin/env bash
# Extra phase, deviations D11 + D12 (PRAREGISTRASI.md): one lane per Claude subscription account, two lanes at once.
#   bash extra_parallel.sh akun1|akun2
# Each lane walks schedule-extra.json in order and takes the first cell that is neither recorded in results.jsonl nor
# claimed by the other lane (claim = atomic mkdir out/extra-claims/<index>), runs it with run_cell.sh (gate, repo, run,
# score, archive: unchanged harness), and tags the run with its account in out/extra-accounts.tsv. Cut runs
# (terputus-batas) are resumed by the lane that finds them, after the new cells. Exit 3 from the gate (a wait over
# 12 h): akun2 stops; akun1 waits for its weekly reset (Sun 15 Nov 00:10 WIB) once, then goes on.
# Reuse for another schedule (advisor phase): env LANE_SCHEDULE (default out/schedule-extra.json) and LANE_PREFIX (repo
# name prefix of that phase's rows in results.jsonl, default bench-20261115-). Claims and the accounts file are named
# after the schedule: out/<tag>-claims/ and out/<tag>-accounts.tsv with <tag> = file name minus schedule- and .json
# (extra -> the files above). LANE_PROFILE overrides the gate profile (account 1 defaults to run-akun1 from D13). e.g. LANE_SCHEDULE=out/schedule-advisor.json LANE_PREFIX=bench-20261116- bash extra_parallel.sh akun1
set -uo pipefail
lane="${1:?akun1|akun2}"
H="$(cd "$(dirname "$0")/harness" && pwd)"
out="$H/out"; res="$out/results.jsonl"
sched="${LANE_SCHEDULE:-$out/schedule-extra.json}"; prefix="${LANE_PREFIX:-bench-20261115-}"
tg="$(basename "$sched" .json)"; tg="${tg#schedule-}"
acc="$out/$tg-accounts.tsv"; claims="$out/$tg-claims"; mkdir -p "$claims"
export HARNESS_OUT="$out"
case "$lane" in
  akun2) profile=run; export CLAUDE_CONFIG_DIR="${LANE2_CONFIG_DIR:?set LANE2_CONFIG_DIR}" CLAUDE_PROJECTS_ROOT="$LANE2_CONFIG_DIR/projects" ;;
  akun1) profile=run-akun1; unset CLAUDE_CONFIG_DIR CLAUDE_PROJECTS_ROOT ;;  # D13: 5h start cap 100
  *) echo "lane must be akun1 or akun2" >&2; exit 2 ;;
esac
profile="${LANE_PROFILE:-$profile}"   # advisor phase: LANE_PROFILE=run for both accounts (PO 2026-11-14)
AKUN1_RESET=1794676200   # 2026-11-15 00:10 WIB
log() { echo "$(date -u +%FT%TZ) [lane $lane] $*"; }
total="$(py -I "$H/cell_lib.py" count "$sched")" || exit 2
recorded() { [ -f "$res" ] && py -I -c "
import sys, json
rows = [json.loads(l) for l in open(sys.argv[1], encoding='utf-8') if l.strip()]
print(any(r.get('schedule_index') == int(sys.argv[2]) and r['repo_name'].startswith(sys.argv[3]) for r in rows))" "$res" "$1" "$prefix" | grep -q True; }
cut_cells() { [ -f "$res" ] && py -I -c "
import sys, json
rows = [r for r in (json.loads(l) for l in open(sys.argv[1], encoding='utf-8') if l.strip()) if r['repo_name'].startswith(sys.argv[2])]
done = {r['repo_name'] for r in rows if r.get('resumed') and r.get('status') != 'terputus-batas'}
print(' '.join(str(r['schedule_index']) for r in rows if r.get('status') == 'terputus-batas' and not r.get('resumed') and r['repo_name'] not in done))" "$res" "$prefix"; }
tag() { local name; name="$(py -I "$H/cell_lib.py" summary-line "$sched" "$1" | cut -d' ' -f2)"
  py -I -c "
import sys, json
rows = [json.loads(l) for l in open(sys.argv[1], encoding='utf-8') if l.strip() and json.loads(l).get('repo_name') == sys.argv[2]]
if rows: print('%s\t%s\t%s' % (rows[-1]['run_name'], rows[-1]['status'], sys.argv[3]))" "$res" "$name" "$lane" >>"$acc"; }
# run one cell (or its resume); returns run_cell's exit code
one() { local i="$1"; shift; log "cell $i $*"; bash "$H/run_cell.sh" "$sched" "$i" --profile "$profile" "$@"; local rc=$?; tag "$i"; log "cell $i exit $rc"; return "$rc"; }
on_limit() {  # exit 3 from the gate
  if [ "$lane" = akun1 ] && [ "$(date +%s)" -lt "$AKUN1_RESET" ]; then
    log "weekly limit: waiting for the akun1 reset (Sun 00:10 WIB)"
    while [ "$(date +%s)" -lt "$AKUN1_RESET" ]; do sleep 30; done; return 0
  fi
  log "weekly limit: lane stops"; return 1; }

# optional 2nd argument: the order this lane tries cells in, e.g. "11,8,15" (D12 addendum: cheapest first, set by the
# PO); cells not listed follow in schedule order
order="$(py -I -c "
import sys
first = [int(x) for x in sys.argv[1].split(',') if x.strip()]
assert all(0 <= x < int(sys.argv[2]) for x in first), first
print(' '.join(map(str, first + [i for i in range(int(sys.argv[2])) if i not in first])))" "${2:-}" "$total")" || exit 2
log "schedule $sched prefix $prefix claims $claims order: $order"
while :; do
  took=""
  for i in $order; do
    recorded "$i" && continue
    mkdir "$claims/$i" 2>/dev/null || continue   # the other lane has it
    took="$i"; break
  done
  if [ -z "$took" ]; then   # no new cell left: resume cut runs, then stop
    for i in $(cut_cells); do
      mkdir "$claims/r$i" 2>/dev/null || continue
      one "$i" --resume || { log "resume of $i failed"; exit 1; }
    done
    log "no cell left"; exit 0
  fi
  one "$took"; rc=$?
  case "$rc" in
    0) ;;
    3) rmdir "$claims/$took"; on_limit || exit 3 ;;
    *) log "stopping: run_cell exit $rc at cell $took (claim kept; check before restarting)"; exit "$rc" ;;
  esac
done
