#!/usr/bin/env bash
# Run ONE cell of a schedule end to end: gate, repo, prompt, agent, checks, result line, archive.
#   run_cell.sh <schedule.json> <index> [--profile run|afk] [--resume]
# index is 0-based. env: HARNESS_OUT, HARNESS_PLUGINS, GH_BIN, REMOTE_BASE, SKIP_PROBE, RUN_TIMEOUT_MIN as in the other
# scripts; HARNESS_GATE_CURRENT="P5,P7[,RESET5,RESET7]" replaces the quota reading of the gate (tests only).
# Optional cell fields: kit_patch (object, merged into kit.json of the init commit), claude_shim (true, Codex only: a
# logging `claude` stand-in first on Codex's PATH, calls in out/<run>.claude-shim.log; test 110b).
# Exit: 0 recorded (also invalid or limit-cut runs), 2 usage/setup, 3 limit wait would exceed 12 h, 4 gate could not
# read a utilization, 5 ABORT-API (recorded first), 6 repo build/publish failed (nothing recorded).
# Writes only under out/ (and out/repos/ for the temp repos); plugins/ is only read.
set -uo pipefail
# whole-script block: bash parses the entire { ... } before running it, so editing this file while a run is in progress cannot break that run
{ # whole-script block
here="$(cd "$(dirname "$0")" && pwd)"
. "$here/ghlib.sh"
usage() { echo "usage: run_cell.sh <schedule.json> <index> [--profile run|afk] [--resume]" >&2; exit 2; }
[ $# -ge 2 ] || usage
sched="$1" idx="$2"; shift 2
profile="run" resume=0
while [ $# -gt 0 ]; do
  case "$1" in
    --profile) [ $# -ge 2 ] || usage; profile="$2"; shift 2 ;;
    --resume) resume=1; shift ;;
    *) usage ;;
  esac
done
[ -f "$sched" ] || { echo "no such schedule: $sched" >&2; exit 2; }
case "$idx" in ''|*[!0-9]*) usage ;; esac
out="${HARNESS_OUT:-$here/out}"
plugins="${HARNESS_PLUGINS:-$here/plugins}"
mkdir -p "$out"
log() { local m; m="$(date -u +%FT%TZ) [cell $idx] $*"; echo "$m" >&2; echo "$m" >>"$out/run_cell.log"; }
cl() { py -I "$here/cell_lib.py" "$@"; }
# wait_until <epoch>: short sleeps that re-read the wall clock each round, so a machine standby cannot stretch the wait
# (one long `sleep` stops counting while the machine sleeps; found 2026-11-10, deviation D8)
wait_until() { local t="$1"; while [ "$(date +%s)" -lt "$t" ]; do sleep 30; done; }

eval "$(cl env "$sched" "$idx")" || exit 2
name="$CELL_REPO_NAME"
require_name "$name"
slug="$GH_OWNER/$name"
repo="$out/repos/$name"
log "cell $CELL_ID rep $CELL_REP: $CELL_PLATFORM $CELL_MODEL arm=$CELL_ARM setting=$CELL_SETTING repo=$slug local=$repo profile=$profile resume=$resume out=$out"

# attempt number and run name (resumed attempts get their own stream files; the repo stays the same)
attempt=1
run="$name"
if [ "$resume" = 1 ]; then
  [ -d "$repo/.git" ] || { log "cannot resume: no local repo at $repo"; exit 2; }
  attempt=2
  while [ -e "$out/$name-r$attempt.summary.json" ]; do attempt=$((attempt + 1)); done
  run="$name-r$attempt"
fi
export PROFILE="$profile"

CELL_PLUGIN="${CELL_PLUGIN%/pack}"  # stage 1-2 schedules write lw-portable/pack, later ones the folder only
# ---- (0) prerequisites: fail BEFORE the gate and before any repo exists (found by the first pilot, 2026-11-10)
if [ "$CELL_PLATFORM" = claude ] && [ "$CELL_ARM" != none ]; then
  [ -d "$plugins/$CELL_PLUGIN" ] || { log "plugin directory missing: $plugins/$CELL_PLUGIN (run make_lw_pack.py / make_sk_variants.py)"; exit 2; }
elif [ "$CELL_PLATFORM" = codex ] && [ "$CELL_ARM" = lanewright-portable ]; then
  [ -d "$plugins/${CELL_PLUGIN:-lw-portable}/pack" ] || { log "pack missing: $plugins/${CELL_PLUGIN:-lw-portable}/pack (run make_lw_pack.py)"; exit 2; }
fi
shimdir="" shimlog="-"
if [ "$CELL_CLAUDE_SHIM" = 1 ]; then
  [ "$CELL_PLATFORM" = codex ] || { log "claude_shim is for Codex cells only"; exit 2; }
  shimdir="$out/$run.claude-shim" shimlog="$out/$run.claude-shim.log"
  rm -rf "$shimdir"
  "$here/make_claude_shim.sh" "$shimdir" "$shimlog" >/dev/null || { log "make_claude_shim failed"; exit 2; }
  : >"$shimlog"
  log "claude shim: $shimdir (log $shimlog)"
fi

# ---- (a) gate: GO / WAIT until the window resets, at most 12 hours
deadline=$(( $(date +%s) + 12 * 3600 ))
while true; do
  cur=()
  if [ -n "${HARNESS_GATE_CURRENT:-}" ]; then cur=(--current "$HARNESS_GATE_CURRENT")
  elif [ "$CELL_PLATFORM" = codex ]; then
    c="$(cl codex-current "$out/codex_last_limits.json" 2>/dev/null || true)"
    if [ -n "$c" ]; then cur=(--current "$c"); else log "gate: no Codex limits reading yet, starting without a gate"; break; fi
  fi
  v="$(py -I "$here/gate.py" "$profile" "$CELL_EST_5H_PCT" "$CELL_EST_7D_PCT" ${cur[@]+"${cur[@]}"} 2>"$out/gate.err")"; rc=$?
  log "gate rc=$rc: $v $(tr '\n' ' ' <"$out/gate.err")"
  [ "$rc" = 0 ] && break
  [ "$rc" = 3 ] || { log "gate failed (rc=$rc)"; exit 4; }
  ep="$(cl wait-epoch "$v")"; now="$(date +%s)"
  if [ "$ep" = unknown ]; then target=$((now + 300)); else target=$((ep + 60)); fi
  if [ "$target" -gt "$deadline" ]; then log "limit wait would exceed 12 hours (reset epoch $ep); stopping"; exit 3; fi
  log "waiting until epoch $target ($((target - now)) s)"
  wait_until "$target"
done

# ---- (a2) GitHub Actions must be operational before a repo is created (pilot finding 2026-11-10: an Actions outage fails every CI run)
while true; do
  py -I "$here/ci_health.py" status >"$out/ci_status.json" 2>/dev/null; rc=$?
  [ "$rc" = 0 ] && break
  now="$(date +%s)"
  if [ $((now + 600)) -gt "$deadline" ]; then log "GitHub Actions not operational for too long ($(cat "$out/ci_status.json")); stopping"; exit 3; fi
  log "GitHub Actions not operational ($(cat "$out/ci_status.json")); waiting 10 minutes"
  wait_until $((now + 600))
done

# ---- (b) repo
if [ "$resume" = 1 ]; then
  gh_call repo unarchive "$slug" --yes >/dev/null 2>&1 && log "unarchived $slug for the resumed attempt" || log "unarchive skipped (repo not archived or call failed)"
else
  rargs=()
  [ "$CELL_ARM" = lanewright ] && [ -n "$CELL_ROLES_MODEL" ] && rargs=(--roles-model "$CELL_ROLES_MODEL")
  [ -n "$CELL_ADVISOR_MODEL" ] && rargs+=(--advisor "$CELL_ADVISOR_MODEL")   # optional cell field (advisor phase)
  [ -n "$CELL_KIT_PATCH" ] && rargs+=(--kit-patch "$CELL_KIT_PATCH")           # optional cell field (test 110b)
  "$here/new_run_repo.sh" "$name" "$CELL_FORM" ${rargs[@]+"${rargs[@]}"} >/dev/null || { log "repo build/publish failed"; exit 6; }
fi
repo_native="$(cd "$repo" && pwd -W 2>/dev/null || (cd "$repo" && pwd))"

# ---- (c) prompt (the same text for every arm, plus the arm line; two neutral operational lines below)
prompt="$out/$run.prompt.md"
py -I "$here/prompts/compose.py" "$CELL_ARM" "$CELL_FORM" >"$prompt" || { log "compose failed"; exit 2; }
if [ "$CELL_PLATFORM" = codex ] && [ "$CELL_ARM" = lanewright-portable ]; then
  printf '\nThe Lanewright pack is the directory ../pack (relative to this repository); read its SKILL.md first.\n' >>"$prompt"
fi
if [ "$resume" = 1 ]; then
  printf '\nA previous session on this repository was interrupted. Continue the sprint from the current state of the repository and GitHub.\n' >>"$prompt"
fi
log "prompt: $prompt"

# ---- (d) run
if [ "$CELL_PLATFORM" = claude ]; then
  pargs=()
  if [ "$CELL_ARM" != none ]; then
    [ -d "$plugins/$CELL_PLUGIN" ] || { log "plugin directory missing: $plugins/$CELL_PLUGIN (run make_lw_pack.py / make_sk_variants.py)"; exit 2; }
    pargs=(--plugin-dir "$plugins/$CELL_PLUGIN")
  fi
  log "run_claude: $run model=$CELL_ORCH_MODEL plugins=${pargs[*]:-none}"
  "$here/run_claude.sh" "$run" "$repo" "$prompt" "$CELL_ORCH_MODEL" ${pargs[@]+"${pargs[@]}"} >/dev/null
else
  if [ "$CELL_ARM" = lanewright-portable ]; then
    [ -d "$plugins/${CELL_PLUGIN:-lw-portable}/pack" ] || { log "pack missing: $plugins/${CELL_PLUGIN:-lw-portable}/pack"; exit 2; }
    rm -rf "$out/repos/pack" && cp -r "$plugins/${CELL_PLUGIN:-lw-portable}/pack" "$out/repos/pack"
    log "pack copied to $out/repos/pack (= ../pack of the repo)"
  fi
  log "run_codex: $run slug=$CELL_ORCH_MODEL"
  if [ -n "$shimdir" ]; then
    CODEX_CLAUDE_SHIM="$shimdir" "$here/run_codex.sh" "$run" "$repo" "$prompt" "$CELL_ORCH_MODEL" >/dev/null
    log "claude shim calls: $(grep -c '"kind": "version"' "$shimlog") version, $(grep -vc '"kind": "version"' "$shimlog") other"
  else
    "$here/run_codex.sh" "$run" "$repo" "$prompt" "$CELL_ORCH_MODEL" >/dev/null
  fi
fi
status="$(py -I -c "import json,sys; print(json.load(open(sys.argv[1]))['status'])" "$out/$run.summary.json" 2>/dev/null || echo no-summary)"
log "agent finished: status=$status stream=$out/$run.jsonl summary=$out/$run.summary.json"

# ---- (e) checks
mcf="-"
if [ "$CELL_PLATFORM" = claude ]; then
  roles=any; { [ "$CELL_ARM" = lanewright ] || [ "$CELL_ARM" = scrumkit ]; } && [ -n "$CELL_ROLES_MODEL" ] && roles="$CELL_ROLES_MODEL"
  mcf="$out/$run.models_check.json"
  py -I "$here/models_check.py" "$out/$run.jsonl" "$repo_native" "$CELL_ORCH_MODEL" "$roles" >"$mcf" 2>/dev/null
  log "models_check: expected orch=$CELL_ORCH_MODEL roles=$roles -> $(py -I -c "import json,sys; print(json.load(open(sys.argv[1])).get('ok'))" "$mcf" 2>/dev/null || echo unreadable)"
fi
costf="$out/$run.cost.json"
if [ "$CELL_PLATFORM" = claude ]; then
  py -I "$here/cost.py" claude --stream "$out/$run.jsonl" --repo "$repo_native" >"$costf" 2>/dev/null || costf="-"
else
  py -I "$here/cost.py" codex --events "$out/$run.jsonl" --slug "$CELL_ORCH_MODEL" >"$costf" 2>/dev/null || costf="-"
fi
scoref="$out/$run.score.json"
py -I "$here/score_hard.py" "$repo_native" --form "$CELL_FORM" --gh "$slug" >"$scoref" 2>"$out/$run.score.err" || scoref="-"
gradef="$out/$run.grade.json"
py -I "$here/../grade.py" "$repo_native" >"$gradef" 2>/dev/null || gradef="-"
cif="$out/$run.ci_health.json"; py -I "$here/ci_health.py" repo "$slug" >"$cif" 2>/dev/null || cif="-"
cih="-"; [ "$cif" != "-" ] && cih="$(cat "$cif" 2>/dev/null)"   # never `cat -` (it would read stdin)
log "cost=$costf score=$scoref grade=$gradef ci_health=$cif $cih"

# ---- (f) result line
cl record --schedule "$sched" --index "$idx" --run-name "$run" --repo-dir "$repo_native" --out "$out" \
  --models-check "$mcf" --cost "$costf" --score "$scoref" --grade "$gradef" --ci-health "$cif" --claude-shim-log "$shimlog" --resumed "$resume" --attempt "$attempt" >/dev/null \
  || { log "could not write the result line"; exit 2; }
log "recorded in $out/results.jsonl: $(cl last "$out/results.jsonl" | tr '\t' ' ')"

# ---- (g) archive (never delete)
if "$here/archive_run_repo.sh" "$name" >/dev/null 2>"$out/$run.archive.err"; then log "archived $slug"; else log "archive FAILED for $slug (see $out/$run.archive.err)"; fi

[ "$status" = ABORT-API ] && { log "ABORT-API: apiKeySource was not none; stopping"; exit 5; }
exit 0
}
