#!/usr/bin/env bash
# One Claude Code run on the subscription (never an API key, never --bare, never --max-budget-usd).
#   run_claude.sh <name> <repo-dir> <prompt-file> <model> [--plugin-dir DIR]... [--orch-extra ARGS]
# env: PROFILE (limits.json profile, default from limits.json), RUN_TIMEOUT_MIN (default from limits.json, 90),
#      HARNESS_OUT (default <harness>/out), SKIP_PROBE=1 (do not make the before-probe call).
# Writes only under out/: <name>.jsonl (stream), <name>.jsonl.stderr, <name>.summary.json, <name>.before.json, runs.tsv.
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
usage() { echo "usage: run_claude.sh <name> <repo-dir> <prompt-file> <model> [--plugin-dir DIR]... [--orch-extra ARGS]" >&2; exit 2; }
[ $# -ge 4 ] || usage
name="$1" repo="$2" prompt="$3" model="$4"; shift 4
plugins=() extra=()
while [ $# -gt 0 ]; do
  case "$1" in
    --plugin-dir) [ $# -ge 2 ] || usage; plugins+=(--plugin-dir "$(cd "$2" && pwd -W 2>/dev/null || (cd "$2" && pwd))"); shift 2 ;;
    --orch-extra) [ $# -ge 2 ] || usage; read -r -a extra <<<"$2"; shift 2 ;;
    *) usage ;;
  esac
done
[ -d "$repo" ] || { echo "no such repo dir: $repo" >&2; exit 2; }
[ -f "$prompt" ] || { echo "no such prompt file: $prompt" >&2; exit 2; }
repo="$(cd "$repo" && pwd -W 2>/dev/null || (cd "$repo" && pwd))"
prompt="$(cd "$(dirname "$prompt")" && pwd)/$(basename "$prompt")"
out="${HARNESS_OUT:-$here/out}"
mkdir -p "$out"
profile="${PROFILE:-$(py -I -c "import json,sys; print(json.load(open(sys.argv[1]))['default_profile'])" "$here/limits.json")}"
kill_at="$(py -I -c "import json,sys; print(json.load(open(sys.argv[1]))['profiles'][sys.argv[2]]['kill_at'])" "$here/limits.json" "$profile")" || exit 2
tmin="${RUN_TIMEOUT_MIN:-$(py -I -c "import json,sys; print(json.load(open(sys.argv[1]))['default_timeout_min'])" "$here/limits.json")}"

before="-"
if [ "${SKIP_PROBE:-0}" != 1 ]; then
  if py -I "$here/quota.py" claude --probe >"$out/$name.before.json" 2>/dev/null; then before="$out/$name.before.json"; fi
fi
start="$(date +%s)"
py -I "$here/monitor.py" --kind claude --out "$out/$name.jsonl" --summary "$out/$name.summary.json" \
  --kill-at "$kill_at" --timeout-min "$tmin" --stdin "$prompt" --cwd "$repo" -- \
  claude -p --setting-sources project --strict-mcp-config --permission-mode auto --model "$model" --effort medium \
  --output-format stream-json --verbose ${plugins[@]+"${plugins[@]}"} ${extra[@]+"${extra[@]}"}
py -I "$here/report.py" --kind claude --name "$name" --model "$model" --start "$start" \
  --summary "$out/$name.summary.json" --before "$before" --repo "$repo" --tsv "$out/runs.tsv"
