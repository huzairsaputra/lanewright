#!/usr/bin/env bash
# One Codex CLI run on the ChatGPT subscription, with a throw-away CODEX_HOME holding only a copy of auth.json.
#   run_codex.sh <name> <repo-dir> <prompt-file> <slug>
# env: PROFILE, RUN_TIMEOUT_MIN, HARNESS_OUT as in run_claude.sh; CODEX_AUTH (default ~/.codex/auth.json, copied, never printed);
# CODEX_CLAUDE_SHIM=<dir> (optional, test 110b): <dir> (from make_claude_shim.sh) goes FIRST on Codex's PATH, after the
# real `claude` folders are dropped as in D16, so Codex sees a logging stand-in instead of Claude Code.
# CODEX_HOME = $HOME/.codex-bench/<name> (NOT under Temp), deleted after the run once rollouts and events are copied to
# out/<name>/. The prompt is an ARGUMENT; stdin is /dev/null. Writes only under out/ and the per-run CODEX_HOME.
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
usage() { echo "usage: run_codex.sh <name> <repo-dir> <prompt-file> <slug>" >&2; exit 2; }
[ $# -eq 4 ] || usage
name="$1" repo="$2" prompt="$3" slug="$4"
case "$name" in */*|*..*|"") echo "bad run name" >&2; exit 2 ;; esac
[ -d "$repo" ] || { echo "no such repo dir: $repo" >&2; exit 2; }
[ -f "$prompt" ] || { echo "no such prompt file: $prompt" >&2; exit 2; }
shim=""
if [ -n "${CODEX_CLAUDE_SHIM:-}" ]; then
  [ -f "$CODEX_CLAUDE_SHIM/claude" ] && [ -f "$CODEX_CLAUDE_SHIM/claude.cmd" ] || { echo "CODEX_CLAUDE_SHIM has no claude + claude.cmd: $CODEX_CLAUDE_SHIM" >&2; exit 2; }
  shim="$(cd "$CODEX_CLAUDE_SHIM" && pwd)"
fi
repo="$(cd "$repo" && pwd -W 2>/dev/null || (cd "$repo" && pwd))"
prompt="$(cd "$(dirname "$prompt")" && pwd)/$(basename "$prompt")"
out="${HARNESS_OUT:-$here/out}"
mkdir -p "$out"
profile="${PROFILE:-$(py -I -c "import json,sys; print(json.load(open(sys.argv[1]))['default_profile'])" "$here/limits.json")}"
kill_at="$(py -I -c "import json,sys; print(json.load(open(sys.argv[1]))['profiles'][sys.argv[2]]['kill_at'])" "$here/limits.json" "$profile")" || exit 2
tmin="${RUN_TIMEOUT_MIN:-$(py -I -c "import json,sys; print(json.load(open(sys.argv[1]))['default_timeout_min'])" "$here/limits.json")}"

root="$HOME/.codex-bench"
home="$root/$name"
auth="${CODEX_AUTH:-$HOME/.codex/auth.json}"
[ -f "$auth" ] || { echo "no auth file to copy" >&2; exit 2; }
[ ! -e "$home" ] || { echo "CODEX_HOME exists already: $home" >&2; exit 2; }
cleanup() { case "$home" in "$root"/?*) rm -rf "$home" ;; esac; }
trap cleanup EXIT
mkdir -p "$home" && cp "$auth" "$home/auth.json" && chmod 600 "$home/auth.json" 2>/dev/null
winhome="$(cygpath -w "$home" 2>/dev/null || echo "$home")"

# the "before" reading is a COPY taken now: codex_last_limits.json is overwritten at the end of this run, and the first pilots
# recorded before == after because report.py read the overwritten file (found 2026-11-10)
before="-"; if [ -f "$out/codex_last_limits.json" ]; then cp "$out/codex_last_limits.json" "$out/$name.before.json" && before="$out/$name.before.json"; fi
# D16: hide the Claude Code CLI from Codex (two arm-A runs had delegated every role to `claude -p`)
nopath=""; IFS=:; for d in $PATH; do
  [ -e "$d/claude" ] || [ -e "$d/claude.exe" ] || [ -e "$d/claude.cmd" ] || nopath="${nopath:+$nopath:}$d"
done; unset IFS
[ -n "$shim" ] && nopath="$shim:$nopath"   # test 110b: the logging stand-in, never the real CLI
start="$(date +%s)"
PATH="$nopath" py -I "$here/monitor.py" --kind codex --out "$out/$name.jsonl" --summary "$out/$name.summary.json" \
  --kill-at "$kill_at" --timeout-min "$tmin" --cwd "$repo" --codex-home "$winhome" --append-prompt "$prompt" -- \
  codex exec --json -m "$slug" -c 'model_reasoning_effort="medium"' --sandbox danger-full-access --skip-git-repo-check

# keep evidence, then delete the per-run CODEX_HOME (done by the trap)
mkdir -p "$out/$name"
find "$home/sessions" -name 'rollout-*.jsonl' -exec cp {} "$out/$name/" \; 2>/dev/null
cp "$out/$name.jsonl" "$out/$name/events.jsonl" 2>/dev/null
py -I -c "
import json,sys
d=json.load(open(sys.argv[1])); l=d.get('limits')
if l: json.dump(l, open(sys.argv[2],'w'))
" "$out/$name.summary.json" "$out/codex_last_limits.json" 2>/dev/null
py -I "$here/report.py" --kind codex --name "$name" --model "$slug" --start "$start" \
  --summary "$out/$name.summary.json" --before "$before" --repo "$repo" --tsv "$out/runs.tsv"
