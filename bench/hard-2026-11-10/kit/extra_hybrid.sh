#!/usr/bin/env bash
# Extra phase, deviation D11 (PRAREGISTRASI.md): run schedule-extra.json serially, first with the second Claude
# subscription account (CLAUDE_CONFIG_DIR=.claude-2) from now; when its gate stops (exit 3), continue with the
# first account from Sun 15 Nov 2026 00:10 WIB. Every recorded run gets its account in out/extra-accounts.tsv.
# The harness itself is unchanged; this only sets the environment and the --from index.
#   bash extra_hybrid.sh
set -uo pipefail
H="$(cd "$(dirname "$0")/harness" && pwd)"
out="$H/out"; res="$out/results.jsonl"; acc="$out/extra-accounts.tsv"; sched="$out/schedule-extra.json"
AKUN2_DIR="${LANE2_CONFIG_DIR:?set LANE2_CONFIG_DIR}"
AKUN1_FROM=1794676200   # 2026-11-15 00:10 WIB
log() { echo "$(date -u +%FT%TZ) [extra-hybrid] $*"; }
lines() { [ -f "$res" ] && wc -l <"$res" || echo 0; }
# rows written since line $2 get account $1
mark() { tail -n +"$(( $2 + 1 ))" "$res" 2>/dev/null | py -I -c "
import sys, json
for l in sys.stdin:
    if l.strip():
        d = json.loads(l); print('%s\t%s\t%s' % (d['run_name'], d.get('status'), sys.argv[1]))" "$1" >>"$acc"; }
# next schedule index = 1 + highest recorded schedule_index (0 when nothing is recorded)
next_index() { [ -f "$res" ] && py -I -c "
import sys, json
ix = [json.loads(l).get('schedule_index', -1) for l in open(sys.argv[1], encoding='utf-8') if l.strip()]
print(max(ix) + 1 if ix else 0)" "$res" || echo 0; }
# schedule indices of cut runs (terputus-batas) that no later resumed attempt finished
cut_cells() { [ -f "$res" ] && py -I -c "
import sys, json
rows = [json.loads(l) for l in open(sys.argv[1], encoding='utf-8') if l.strip()]
done = {r['repo_name'] for r in rows if r.get('resumed') and r.get('status') != 'terputus-batas'}
print(' '.join(str(r['schedule_index']) for r in rows if r.get('status') == 'terputus-batas' and not r.get('resumed') and r['repo_name'] not in done))" "$res"; }
# resume every cut run with the account of the current environment ($1 = account label)
resume_cuts() { local i n rc
  for i in $(cut_cells); do
    n=$(lines); log "resuming cut cell $i on $1"
    HARNESS_OUT="$out" bash "$H/run_cell.sh" "$sched" "$i" --profile run --resume; rc=$?
    mark "$1" "$n"
    [ "$rc" = 0 ] || { log "resume of cell $i exited $rc"; return "$rc"; }
  done; }

[ -f "$sched" ] || { log "no schedule $sched"; exit 2; }

# ---- lane A: second account
n=$(lines); from=$(next_index)
log "lane A (akun2) from index $from"
( export CLAUDE_CONFIG_DIR="$AKUN2_DIR" CLAUDE_PROJECTS_ROOT="$AKUN2_DIR\\projects"
  bash "$H/run_data.sh" extra --from "$from" ); rc=$?
mark akun2 "$n"
log "lane A exit $rc"
case "$rc" in
  0) log "schedule finished on akun2"
     ( export CLAUDE_CONFIG_DIR="$AKUN2_DIR" CLAUDE_PROJECTS_ROOT="$AKUN2_DIR\projects"; resume_cuts akun2 ); exit $? ;;
  3) ;;
  *) log "lane A stopped with $rc: not continuing automatically"; exit "$rc" ;;
esac

# ---- lane B: first account, after its weekly reset
while [ "$(date +%s)" -lt "$AKUN1_FROM" ]; do sleep 30; done
unset CLAUDE_CONFIG_DIR CLAUDE_PROJECTS_ROOT
export HARNESS_OUT="$out"
resume_cuts akun1 || exit $?
n=$(lines); from=$(next_index)
log "lane B (akun1) from index $from"
bash "$H/run_data.sh" extra --from "$from"; rc=$?
mark akun1 "$n"
log "lane B exit $rc"
[ "$rc" = 0 ] && { resume_cuts akun1 || exit $?; }
exit "$rc"
