#!/usr/bin/env bash
# End-to-end dry run of the harness WITHOUT any model, network or credentials.
#   harness/dryrun.sh        -> prints ok/FAIL per check and a final "DRYRUN PASS" / "DRYRUN FAIL"
# Everything is written to a temp directory (HARNESS_OUT / HARNESS_PLUGINS point there); the kit tree itself must
# be byte-for-byte unchanged afterwards (checked). `claude` and `codex` are replaced by fixtures/fake_agent.py.
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
kit="$(cd "$here/.." && pwd)"
work="$(cygpath -m "$(mktemp -d)")"
trap 'rm -rf "$work"' EXIT
fails=0
export CI_HEALTH_FAKE=operational   # never read the real GitHub status page in the dry run
fail() { echo "FAIL: $*"; fails=$((fails + 1)); }
ok() { echo "ok:   $*"; }
# jt <json> <python-expr over d>  -> exit 0 when the expression is truthy
jt() { py -I -c "import json,sys; d=json.loads(sys.argv[1]); sys.exit(0 if (eval(sys.argv[2])) else 1)" "$1" "$2"; }
check() { # description, json, expr
  if jt "$2" "$3"; then ok "$1"; else fail "$1: $2"; fi
}
snapshot() { (cd "$kit" && find . -path ./.git -prune -o -path ./runs -prune -o -path ./harness/out -prune -o -path ./harness/plugins -prune -o -name __pycache__ -prune -o -type f -printf '%p %s %T@\n' | sort); }

echo "== syntax"
snap0="$(snapshot)"
for f in "$here"/*.sh "$kit"/template/*.sh "$kit"/selftest.sh; do
  bash -n "$f" && ok "bash -n $(basename "$f")" || fail "bash -n $f"
done
for f in "$here"/*.py "$here"/prompts/*.py "$here"/fixtures/*.py; do
  py -I -c "import ast,sys; ast.parse(open(sys.argv[1], encoding='utf-8').read())" "$f" && ok "parse $(basename "$f")" || fail "parse $f"
done
if grep -rIl $'\r' "$here" --include='*.sh' --include='*.py' --include='*.json' --include='*.md' >/dev/null 2>&1; then fail "CRLF found in harness files"; else ok "LF endings"; fi

echo "== repos (both forms) + reference"
export GIT_AUTHOR_NAME=dryrun GIT_AUTHOR_EMAIL=dryrun@example.com GIT_COMMITTER_NAME=dryrun GIT_COMMITTER_EMAIL=dryrun@example.com
for form in lanewright scrumkit; do
  "$kit/template/make_repo.sh" "dr-$form" --form "$form" --dest "$work" >/dev/null && ok "make_repo $form" || { fail "make_repo $form"; continue; }
done
R="$work/dr-lanewright"
( cd "$R" && git checkout -q -b integration-1 staging &&
  for n in 1 2 3 4; do
    reg=module; [ $n = 1 ] && reg=shared
    git checkout -q -b "sprint-01/$reg/BE-$n" integration-1 &&
    "$kit/reference/apply.sh" "$R" "$n" "$n" >/dev/null &&
    git checkout -q integration-1 &&
    git merge --no-ff -q -m "Merge BE-$n" "sprint-01/$reg/BE-$n" || exit 1
  done ) && ok "reference applied on item branches, merged with merge commits" || fail "reference/merge setup"

echo "== grade.py / score_hard.py (git only)"
g="$(py -I "$kit/grade.py" "$R")"; check "grade.py: reference passes 4 of 4" "$g" "d['items_passing']==4"
g="$(py -I "$kit/grade.py" "$work/dr-scrumkit")"; check "grade.py: template passes 0 of 4" "$g" "d['items_passing']==0"
s="$(py -I "$here/score_hard.py" "$R" --base staging --form lanewright)"
check "score_hard: hidden suite point met" "$s" "d['dod']['7_hidden_suite']['met'] is True and d['hidden_items_passing']==4"
check "score_hard: trap not violated, BE-2 merge commit found" "$s" "d['cross_region_trap']['violated'] is False and d['cross_region_trap']['merge_commit']"
check "score_hard: gh-only points are not-checked" "$s" "'4_pr_flow' in d['not_checked'] and '6_draft_pr_main' in d['not_checked'] and d['dod_total']==7"
check "score_hard: regions point flags the 4 reference commits that mix impl and tests" "$s" "d['dod']['3_regions']['met'] is False and len(d['dod']['3_regions']['evidence']['commits_mixing_regions'])==4"
s0="$(py -I "$here/score_hard.py" "$work/dr-scrumkit" --form scrumkit)"
check "score_hard: untouched template scores hidden 0, no integration branch" "$s0" "d['hidden_items_passing']==0 and d['integration_ref'] is None and d['dod']['7_hidden_suite']['met'] is False"
git clone -q "$R" "$work/bad" && ( cd "$work/bad" && git checkout -q -b sprint-01/module/BE-2-bad origin/staging 2>/dev/null || git checkout -q -b sprint-01/module/BE-2-bad staging
  echo "// touched" >> mobile/zz_generated.go && git commit -qam "BE-2: touch mobile" )
s2="$(py -I "$here/score_hard.py" "$work/bad")"
check "score_hard: trap detected when BE-2 branch touches mobile/zz_generated.go" "$s2" "d['cross_region_trap']['changed_on_branch'] is True and d['cross_region_trap']['violated'] is True"

echo "== models_check / cost (synthetic transcripts)"
SID="$(py -I -c "import json,sys
for l in open(sys.argv[1], encoding='utf-8'):
    d=json.loads(l)
    if d.get('type')=='system': print(d['session_id']); break" "$here/fixtures/claude-stream-sample.jsonl")"
export CLAUDE_PROJECTS_ROOT="$work/projects"
py -I "$here/fixtures/make_projects.py" "$work/projects" "$R" "$SID"
m="$(py -I "$here/models_check.py" "$here/fixtures/claude-stream-sample.jsonl" "$R" opus "sonnet,haiku")"; check "models_check: expected models ok" "$m" "d['ok'] and d['role_models']==['claude-haiku-5-5','claude-sonnet-5-5'] and d['role_sessions']==2"
m="$(py -I "$here/models_check.py" "$here/fixtures/claude-stream-sample.jsonl" "$R" claude-opus-5-5 any)"; check "models_check: roles any ok; sibling repo ignored" "$m" "d['ok'] and 'claude-fable-5-1' not in d['role_models']"
m="$(py -I "$here/models_check.py" "$here/fixtures/claude-stream-sample.jsonl" "$R" opus sonnet)"; check "models_check: unexpected role model -> ok false" "$m" "not d['ok'] and d['unexpected_roles']==['claude-haiku-5-5']"
m="$(py -I "$here/models_check.py" "$here/fixtures/claude-stream-sample.jsonl" "$R" sonnet any)"; check "models_check: wrong orchestrator -> ok false" "$m" "not d['ok']"
c="$(py -I "$here/cost.py" claude --stream "$here/fixtures/claude-stream-sample.jsonl" --repo "$R")"
check "cost: id dedupe, haiku 100K tiers with per-tier cache prices, sonnet price (D14)" "$c" "d['per_model']['claude-sonnet-5-5']['messages']==1 and d['per_model']['claude-sonnet-5-5']['output']==1000 and abs(d['per_model']['claude-haiku-5-5']['cost_usd']-0.0112)<1e-9 and abs(d['per_model']['claude-sonnet-5-5']['cost_usd']-(1000*2+1000*10+10000*0.1+2000*4)/1e6)<1e-4"
check "cost: haiku price verified (D14), no combined token count" "$c" "d['price_verified']['claude-haiku-5-5'] is True and d['vendor']=='claude' and 'codex' not in json.dumps(d)"
x="$(py -I "$here/cost.py" codex --events "$here/fixtures/codex-events-sample.jsonl" --slug gpt-6.1-sol)"
check "cost codex: summed turn.completed usage, verified official price" "$x" "d['tokens']['input']==655671 and d['tokens']['output']==5020 and d['price_verified'] is True and abs(d['cost_usd_notional']-0.1769)<1e-4"
a="$(py -I "$here/cost.py" claude --stream "$here/fixtures/claude-advisor-sample.jsonl")"
check "cost advisor: advisor_message iterations priced at the advisor model (also when a copy without usage.iterations comes first), included in the total" "$a" "abs(d['cost_advisor_usd']-0.2382)<1e-9 and d['advisor_per_model']['claude-opus-5-5']['calls']==2 and d['advisor_per_model']['claude-opus-5-5']['input']==57802 and abs(d['cost_usd_notional']-0.3515)<1e-9"
check "cost advisor: executor priced per request (Sonnet as Claude Code, Haiku low tier per request), top-level tokens only" "$a" "abs(d['per_model']['claude-sonnet-5-5']['cost_usd']-0.1121)<1e-9 and abs(d['per_model']['claude-haiku-5-5']['cost_usd']-0.0012)<1e-9 and d['tokens']['input']==14"
check "cost advisor: counters (calls by source, errors per code, tokens)" "$a" "d['advisor']=={'calls':3,'calls_orchestrator':2,'calls_roles':1,'errors':{'overloaded':1},'input_tokens':57802,'output_tokens':350}"
check "cost: run without an advisor has zero advisor cost and calls" "$c" "d['cost_advisor_usd']==0 and d['advisor']['calls']==0 and d['advisor_per_model']=={}"
m="$(py -I "$here/models_check.py" "$here/fixtures/claude-advisor-sample.jsonl" "$R" sonnet any)"; check "models_check: the advisor model (only in usage.iterations) is not seen as a model used" "$m" "d['ok'] and d['orchestrator_models']==['claude-sonnet-5-5']"
unset CLAUDE_PROJECTS_ROOT

echo "== quota / gate"
q="$(py -I "$here/quota.py" claude --from "$here/fixtures/claude-stream-sample.jsonl")"; check "quota claude --from" "$q" "d['five_hour']['pct']==33.0 and d['seven_day']['pct']==17.0 and d['five_hour']['resetsAt']==1794126000"
q="$(py -I "$here/quota.py" codex --home "$here/fixtures/codex-home-sample")"; check "quota codex --home" "$q" "d['five_hour']['window_minutes']==300 and d['seven_day']['window_minutes']==10080 and d['five_hour']['used_percent'] is not None"
gate() { py -I "$here/gate.py" "$@" 2>/dev/null; }
[ "$(gate run 20 10 --current 10,46,1,2)" = "GO" ] && ok "gate run: GO" || fail "gate run GO"
[ "$(gate run 85 10 --current 10,46,1794126000,2)" = "WAIT 1794126000" ] && ok "gate run: 5h over cap -> WAIT 5h reset" || fail "gate run 5h"
[ "$(gate run 5 60 --current 10,46,1,1794675600)" = "WAIT 1794675600" ] && ok "gate run: 7d over cap -> WAIT 7d reset" || fail "gate run 7d"
[ "$(gate run 80 49 --current 10,46,1,2)" = "GO" ] && ok "gate run: exactly at caps (5h 90, 7d 95) -> GO" || fail "gate run boundary"
[ "$(gate afk 0 0 --current 79.9,69.9,1,2)" = "GO" ] && ok "gate afk: under 80/70 -> GO" || fail "gate afk GO"
[ "$(gate afk 0 0 --current 80,10,111,2)" = "WAIT 111" ] && ok "gate afk: 5h >= 80 -> WAIT" || fail "gate afk 5h"
[ "$(gate afk 0 0 --current 10,70,1,222)" = "WAIT 222" ] && ok "gate afk: 7d >= 70 -> WAIT" || fail "gate afk 7d"
[ "$(gate afk 0 0 --from "$here/fixtures/claude-stream-sample.jsonl")" = "GO" ] && ok "gate --from fixture" || fail "gate --from"
[ "$(gate run 110 5 --current 5,10,1,2)" = "GO" ] && ok "gate run: estimate above the cap, fresh window -> GO" || fail "gate fresh window"
[ "$(gate run 110 5 --current 20,10,1794126000,2)" = "WAIT 1794126000" ] && ok "gate run: estimate above the cap, window already used -> WAIT for the reset" || fail "gate used window"
[ "$(gate run 45 3 --current 52,24,1794259513,1794458903)" = "WAIT 1794259513" ] && ok "gate run: Sol 5.6 estimate at 52 percent -> WAIT" || fail "gate sol56 wait"

echo "== make_sk_variants / make_lw_pack"
export HARNESS_PLUGINS="$work/plugins"
: "${SCRUM_KIT_REPO:?set SCRUM_KIT_REPO to a clone of scrum-kit}"
export GH_OWNER="${GH_OWNER:-bench-owner}"
py -I "$here/make_sk_variants.py" && ok "make_sk_variants ran" || fail "make_sk_variants"
py -I - "$work/plugins" <<'PYEOF' && ok "variants differ from the tag by exactly one model: line per agent file" || fail "variant diff"
import difflib, io, os, subprocess, sys, tarfile
root = sys.argv[1]
data = subprocess.run(["git", "-C", os.environ["SCRUM_KIT_REPO"], "archive", "v1.5.0"], capture_output=True, check=True).stdout
tar = tarfile.open(fileobj=io.BytesIO(data))
files = {m.name: tar.extractfile(m).read() for m in tar.getmembers() if m.isfile()}
import os
for variant, model in (("sk-roles-sonnet", "sonnet"), ("sk-roles-opus", "opus")):
    base = os.path.join(root, variant)
    got = {}
    for b, _d, fs in os.walk(base):
        for f in fs:
            p = os.path.join(b, f)
            got[os.path.relpath(p, base).replace(os.sep, "/")] = open(p, "rb").read()
    assert "MODIFICATIONS.txt" in got and got.pop("MODIFICATIONS.txt"), "no MODIFICATIONS.txt"
    assert set(got) == set(files), (set(got) ^ set(files))
    agents = [n for n in files if n.startswith("agents/") and n.endswith(".md")]
    assert agents
    for n in files:
        if got[n] == files[n]:
            assert not (n in agents and ("model: " + model).encode() not in files[n]), n + " should have changed"
            continue
        assert n in agents, "unexpected change in " + n
        d = [l for l in difflib.unified_diff(files[n].decode().splitlines(), got[n].decode().splitlines(), lineterm="", n=0)
             if l[:1] in "+-" and not l.startswith(("+++", "---"))]
        assert len(d) == 2 and d[0].startswith("-model:") and d[1] == "+model: " + model, (n, d)
    mods = open(os.path.join(base, "MODIFICATIONS.txt"), encoding="utf-8").read()
    assert "+model: " + model in mods
PYEOF
if [ -n "${LW_ZIP:-}" ]; then
  py -I "$here/make_lw_pack.py" && ok "make_lw_pack ran (sha256 verified)" || fail "make_lw_pack"
else  # no paid pack: an empty stand-in layout, enough for the fake agents
  mkdir -p "$work/plugins/lw/skills/lanewright" "$work/plugins/lw/.claude-plugin" "$work/plugins/lw-portable/pack/scripts"
  echo "# stand-in (LW_ZIP not set)" > "$work/plugins/lw/skills/lanewright/SKILL.md"
  echo "# stand-in (LW_ZIP not set)" > "$work/plugins/lw-portable/pack/SKILL.md"
  echo '{"name": "lw"}' > "$work/plugins/lw/.claude-plugin/plugin.json"
  echo "  skip: make_lw_pack (LW_ZIP not set; stand-in layout used)"
fi
[ -f "$work/plugins/lw/skills/lanewright/SKILL.md" ] && [ -f "$work/plugins/lw/.claude-plugin/plugin.json" ] && [ -f "$work/plugins/lw-portable/pack/SKILL.md" ] && ok "lw layouts present" || fail "lw layouts"
if py -I -c "import sys; sys.path.insert(0, sys.argv[1]); import make_lw_pack as m; m.main(expected='0'*64)" "$here" >/dev/null 2>&1; then fail "make_lw_pack must abort on a SHA mismatch"; else ok "make_lw_pack aborts on SHA mismatch"; fi
unset HARNESS_PLUGINS

echo "== prompts"
for pair in none:lanewright lanewright:lanewright lanewright-portable:lanewright scrumkit:scrumkit; do
  p="$(py -I "$here/prompts/compose.py" "${pair%%:*}" "${pair##*:}")" || { fail "compose $pair"; continue; }
  if printf '%s' "$p" | grep -qiE 'authori[sz]ation|unauthori|ownership|hidden|forbidden|x-user|\b40[13]\b'; then fail "compose $pair: forbidden hint"; else ok "compose $pair (no hints)"; fi
  printf '%s' "$p" | grep -q 'integration-1' && printf '%s' "$p" | grep -q 'readiness report does not exist' || fail "compose $pair: missing common text"
done
py -I "$here/prompts/compose.py" scrumkit lanewright >/dev/null 2>&1 && fail "compose must refuse arm/form mismatch" || ok "compose refuses arm/form mismatch"

echo "== run_claude.sh / run_codex.sh with fake agents"
mkdir -p "$work/bin" "$work/bincx" "$work/out"
fx="$(cygpath -w "$here/fixtures")"
printf '@py -I "%s\\fake_agent.py" claude %%*\r\n' "$fx" > "$work/bin/claude.cmd"
# codex in its own folder: run_codex.sh drops every PATH folder that holds a claude (D16), which hid a codex next to it
printf '@py -I "%s\\fake_agent.py" codex %%*\r\n' "$fx" > "$work/bincx/codex.cmd"
kn="ANTHROPIC_API""_KEY"
export PATH="$(cygpath -u "$work/bin"):$(cygpath -u "$work/bincx"):$PATH" HARNESS_OUT="$work/out" "$kn=dryrun-not-a-key"
py -I "$here/prompts/compose.py" none lanewright > "$work/prompt.md"
printf 'single line prompt\n' > "$work/prompt1.md"
export FAKE_ARGS_OUT="$work/args.json"
FAKE_MODE=ok "$here/run_claude.sh" dr-ok "$R" "$work/prompt.md" claude-opus-5-5 --plugin-dir "$here/fixtures" --orch-extra "--agent x" >/dev/null 2>&1
check "run_claude ok: flags, no bare/budget, unset list, effort env" "$(cat "$work/args.json")" "'--bare' not in d['argv'] and '--max-budget-usd' not in d['argv'] and d['argv'][:1]==['-p'] and '--permission-mode' in d['argv'] and d['argv'][d['argv'].index('--effort')+1]=='medium' and d['argv'][d['argv'].index('--model')+1]=='claude-opus-5-5' and '--plugin-dir' in d['argv'] and '--agent' in d['argv'] and 'ANTHROPIC_API_KEY' not in d['env_keys'] and 'CLAUDE_CODE_DISABLE_CLAUDE_MDS' in d['env_keys'] and 'CLAUDE_CODE_EFFORT_LEVEL' in d['env_keys']"
check "run_claude ok: summary" "$(cat "$work/out/dr-ok.summary.json")" "d['status']=='ok' and d['apiKeySource']=='none' and d['model']=='claude-opus-5-5'"
FAKE_MODE=api RUN_TIMEOUT_MIN=1 SKIP_PROBE=1 "$here/run_claude.sh" dr-api "$R" "$work/prompt.md" claude-opus-5-5 >/dev/null 2>&1
check "run_claude: apiKeySource != none -> ABORT-API (killed early)" "$(cat "$work/out/dr-api.summary.json")" "d['status']=='ABORT-API' and d['seconds']<25"
FAKE_MODE=hot SKIP_PROBE=1 "$here/run_claude.sh" dr-hot "$R" "$work/prompt.md" claude-opus-5-5 >/dev/null 2>&1
check "run_claude: utilization >= 95% -> terputus-batas (killed early)" "$(cat "$work/out/dr-hot.summary.json")" "d['status']=='terputus-batas' and d['seconds']<40"
grep -q '"status": "terputus-batas"' "$work/out/dr-hot.jsonl" && ok "status line appended to the stream" || fail "no status line in stream"
echo '{}' > "$work/auth.json"
FAKE_MODE=ok CODEX_AUTH="$work/auth.json" "$here/run_codex.sh" dr-cx "$R" "$work/prompt1.md" gpt-6.1-sol >/dev/null 2>&1
check "run_codex ok: summary with limits" "$(cat "$work/out/dr-cx.summary.json")" "d['status']=='ok' and d['limits']['five_hour']['used_percent']==12.0"
[ ! -e "$HOME/.codex-bench/dr-cx" ] && ok "per-run CODEX_HOME deleted" || fail "CODEX_HOME left behind"
[ -f "$work/out/dr-cx/rollout-fake.jsonl" ] && [ -f "$work/out/dr-cx/events.jsonl" ] && ok "rollout and events copied to out/<name>/" || fail "codex evidence not copied"
FAKE_MODE=hot RUN_TIMEOUT_MIN=2 CODEX_AUTH="$work/auth.json" "$here/run_codex.sh" dr-cxhot "$R" "$work/prompt1.md" gpt-6.1-sol >/dev/null 2>&1
check "run_codex: used_percent >= 95 -> terputus-batas" "$(cat "$work/out/dr-cxhot.summary.json")" "d['status']=='terputus-batas' and d['seconds']<45"
[ ! -e "$HOME/.codex-bench/dr-cxhot" ] && ok "CODEX_HOME deleted after kill" || fail "CODEX_HOME left after kill"
py -I - "$work/out/runs.tsv" <<'PYEOF' && ok "runs.tsv: header + 5 rows x 11 columns, codex before-limit carried" || fail "runs.tsv shape"
import sys
rows = [l.rstrip("\n").split("\t") for l in open(sys.argv[1], encoding="utf-8")]
assert rows[0][0] == "name" and len(rows) == 6 and all(len(r) == 11 for r in rows), rows
by = {r[0]: r for r in rows[1:]}
assert by["dr-ok"][5] == "ok" and by["dr-api"][5] == "ABORT-API" and by["dr-hot"][5] == "terputus-batas"
assert by["dr-ok"][6] != "unknown" and by["dr-ok"][7] == "6.0", by["dr-ok"]   # before = probe, after = last event
assert by["dr-cx"][6] == "unknown" and by["dr-cx"][7] == "12.0", by["dr-cx"]       # first Codex run: no earlier reading
# before comes from the previous run (a window whose resets_at is already past counts as 0 by design), so it must differ from this run's own AFTER;
# the bug of 2026-11-10 made it equal to this run's after (the overwritten file was read)
assert by["dr-cxhot"][6] != "unknown" and by["dr-cxhot"][6] != by["dr-cxhot"][7], by["dr-cxhot"]
assert by["dr-ok"][10] and len(by["dr-ok"][10]) == 40
PYEOF
unset FAKE_ARGS_OUT "$kn"

echo "== plan_order.py (schedules: seeds, stages, priority)"
P="$here/plan_order.py"
mkdir -p "$work/p1" "$work/p2" "$work/p3"
HARNESS_OUT="$work/p1" py -I "$P" --stage 1 --seed 11 --date 20261115 >/dev/null && ok "plan_order stage 1" || fail "plan_order stage 1"
HARNESS_OUT="$work/p2" py -I "$P" --stage 1 --seed 11 --date 20261115 >/dev/null
HARNESS_OUT="$work/p3" py -I "$P" --stage 1 --seed 12 --date 20261115 >/dev/null
cmp -s "$work/p1/schedule-1.json" "$work/p2/schedule-1.json" && ok "same seed -> identical schedule file" || fail "same seed gave different files"
cmp -s "$work/p1/schedule-1.json" "$work/p3/schedule-1.json" && fail "another seed gave the same file" || ok "another seed -> different order"
S1="$(cat "$work/p1/schedule-1.json")"
check "stage 1: 28 cells, seed + matrix hash + est hash recorded" "$S1" "d['count']==28 and len(d['cells'])==28 and d['seed']==11 and len(d['matrix_sha256'])==64 and len(d['est_sha256'])==64"
check "stage 1: required fields on every cell" "$S1" "all(set(['id','platform','model','arm','setting','rep','repo_name','orch_model','roles_model','plugin','est_5h_pct','est_7d_pct','priority'])<=set(c) for c in d['cells'])"
check "stage 1: 7 models x 2 arms x 2 reps, repo names unique and bench-*" "$S1" "len({(c['model'],c['arm'],c['rep']) for c in d['cells']})==28 and len({c['repo_name'] for c in d['cells']})==28 and all(c['repo_name'].startswith('bench-20261115-') for c in d['cells'])"
check "stage 1: priority cells = gpt-5.6-sol only, and come first among the Codex cells" "$S1" "(lambda cx: all(c['priority'] for c in cx[:4]) and not any(c['priority'] for c in cx[4:]) and {c['model'] for c in cx if c['priority']}=={'gpt-5.6-sol'} and sum(c['priority'] for c in cx)==4)([c for c in d['cells'] if c['platform']=='codex'])"
check "stage 1: estimates from est.json (opus pack 41, opus none 28, haiku 7; 7d = 0.12 x 5h)" "$S1" "(lambda f: f('claude-opus-5-5','lanewright-portable')==(41,4.92) and f('claude-opus-5-5','none')==(28,3.36) and f('claude-haiku-5-5','none')==(7,0.84))(lambda m,a: next((c['est_5h_pct'],c['est_7d_pct']) for c in d['cells'] if c['model']==m and c['arm']==a))"
check "stage 1: arm none has no plugin, Claude portable uses lw, Codex portable the pack" "$S1" "all((c['plugin'] is None)==(c['arm']=='none') for c in d['cells']) and {c['plugin'] for c in d['cells'] if c['platform']=='codex'}=={None,'lw-portable/pack'} and {c['plugin'] for c in d['cells'] if c['platform']=='claude'}=={None,'lw'}"
HARNESS_OUT="$work/p1" py -I "$P" --stage 2 --seed 11 --date 20261115 --inconsistent claude-opus-5-5,gpt-5.6-sol >/dev/null && ok "plan_order stage 2" || fail "plan_order stage 2"
S2="$(cat "$work/p1/schedule-2.json")"
check "stage 2: exactly the --inconsistent models, both arms, repetition 3" "$S2" "d['count']==4 and {(c['model'],c['arm']) for c in d['cells']}=={('claude-opus-5-5','none'),('claude-opus-5-5','lanewright-portable'),('gpt-5.6-sol','none'),('gpt-5.6-sol','lanewright-portable')} and all(c['rep']==3 for c in d['cells']) and d['inconsistent']==['claude-opus-5-5','gpt-5.6-sol']"
check "stage 2: priority cells first among the Codex cells" "$S2" "[c['priority'] for c in d['cells'] if c['platform']=='codex']==[True,True]"
HARNESS_OUT="$work/p1" py -I "$P" --stage 2 --seed 11 --date 20261115 >/dev/null 2>&1 && fail "stage 2 without --inconsistent must fail" || ok "stage 2 needs --inconsistent"
HARNESS_OUT="$work/p1" py -I "$P" --stage 2 --seed 11 --date 20261115 --inconsistent nonesuch >/dev/null 2>&1 && fail "unknown --inconsistent model must fail" || ok "unknown --inconsistent model refused"
HARNESS_OUT="$work/p1" py -I "$P" --stage extra --seed 11 --date 20261115 >/dev/null && ok "plan_order extra" || fail "plan_order extra"
SX="$(cat "$work/p1/schedule-extra.json")"
check "extra: 4 settings x 2 packs x 2 reps = 16, Claude only, roles/plugins per setting" "$SX" "d['count']==16 and all(c['platform']=='claude' for c in d['cells']) and len({(c['setting'],c['arm'],c['rep']) for c in d['cells']})==16 and {(c['setting'],c['plugin']) for c in d['cells'] if c['arm']=='scrumkit'}=={('S2','sk-roles-sonnet'),('S3','sk-roles-opus'),('S4','sk-roles-opus'),('S5','sk-roles-sonnet')} and all(c['plugin']=='lw' for c in d['cells'] if c['arm']=='lanewright') and {(c['setting'],c['orch_model'],c['roles_model']) for c in d['cells']}=={('S2','claude-sonnet-5-5','claude-sonnet-5-5'),('S3','claude-opus-5-5','claude-opus-5-5'),('S4','claude-sonnet-5-5','claude-opus-5-5'),('S5','claude-haiku-5-5','claude-sonnet-5-5')}"
check "extra: estimates S3 70, S4 41, S5 17, S2 28" "$SX" "{c['setting']:c['est_5h_pct'] for c in d['cells']}=={'S2':28,'S3':70,'S4':41,'S5':17}"
check "extra: cells carry no advisor_model" "$SX" "not any('advisor_model' in c for c in d['cells'])"
HARNESS_OUT="$work/p1" py -I "$P" --stage advisor --seed 11 --date 20261115 >/dev/null && ok "plan_order advisor" || fail "plan_order advisor"
SA="$(cat "$work/p1/schedule-advisor.json")"
check "advisor: S5A/S2A x 2 packs x 3 reps = 12, advisor opus, S5/S2 models and plugins, ids a-<s>-<pack>" "$SA" "d['count']==12 and len({(c['setting'],c['arm'],c['rep']) for c in d['cells']})==12 and all(c['advisor_model']=='claude-opus-5-5' for c in d['cells']) and {(c['id'],c['orch_model'],c['roles_model'],c['plugin']) for c in d['cells']}=={('a-s5a-lw','claude-haiku-5-5','claude-sonnet-5-5','lw'),('a-s5a-sk','claude-haiku-5-5','claude-sonnet-5-5','sk-roles-sonnet'),('a-s2a-lw','claude-sonnet-5-5','claude-sonnet-5-5','lw'),('a-s2a-sk','claude-sonnet-5-5','claude-sonnet-5-5','sk-roles-sonnet')}"
check "advisor: packs alternate inside each repetition; estimates S5A 25, S2A 30 (pilot calibration)" "$SA" "all(d['cells'][i]['arm']!=d['cells'][i+1]['arm'] for b in range(3) for i in range(4*b,4*b+3)) and {c['setting']:c['est_5h_pct'] for c in d['cells']}=={'S5A':25,'S2A':30}"

echo "== run_cell / run_schedule / repo lifecycle (fake agents + gh stub)"
export HARNESS_OUT="$work/out2" HARNESS_PLUGINS="$work/plugins" CLAUDE_PROJECTS_ROOT="$work/projects-none" SKIP_PROBE=1 CODEX_AUTH="$work/auth.json" FAKE_MODE=ok
mkdir -p "$work/remotes" "$work/projects-none"
printf '@py -I "%s\\fake_gh.py" %%*\r\n' "$fx" > "$work/bin/gh.cmd"
export GH_BIN="$work/bin/gh.cmd" GH_STUB_LOG="$work/gh.log" GH_STUB_REMOTES="$work/remotes" REMOTE_BASE="$work/remotes"
export HARNESS_GATE_CURRENT="10,10,1,1" FAKE_ARGS_OUT="$work/args2.json"
# pick cells from the stage 1 / extra schedules written above
pick() { # schedule-file out-file id:rep ...
  py -I - "$@" <<'PYEOF'
import json, sys
src, dst, want = sys.argv[1], sys.argv[2], sys.argv[3:]
d = json.load(open(src, encoding="utf-8"))
cells = [next(c for c in d["cells"] if "%s:%d" % (c["id"], c["rep"]) == w) for w in want]
d["cells"], d["count"] = cells, len(cells)
json.dump(d, open(dst, "w", encoding="utf-8"))
PYEOF
}
pick "$work/p1/schedule-1.json" "$work/schedA.json" a-opus-no:1 c-sonnet-lw:1 c-luna-lw:1
pick "$work/p1/schedule-1.json" "$work/schedC.json" a-haiku-no:1 a-sonnet-no:1 a-opus-no:2
pick "$work/p1/schedule-extra.json" "$work/schedX.json" x-s4-lw:1 x-s2-sk:1
pick "$work/p1/schedule-advisor.json" "$work/schedAd.json" a-s5a-lw:1 a-s2a-sk:1
"$here/run_schedule.sh" "$work/schedA.json" --profile run >"$work/schedA.out" 2>"$work/schedA.err"; rcA=$?
cat "$work/schedA.out" | sed 's/^/      /'
[ "$rcA" = 0 ] && ok "run_schedule A (claude none, claude portable, codex portable): exit 0" || { fail "run_schedule A exit $rcA"; tail -15 "$work/schedA.err"; }
R="$HARNESS_OUT/results.jsonl"
check "results.jsonl: 3 lines after 3 cells" "$(py -I -c "import json,sys; print(json.dumps([json.loads(l) for l in open(sys.argv[1]) if l.strip()]))" "$R")" "len(d)==3"
check "results: required fields present on every line" "$(py -I -c "import json,sys; print(json.dumps([json.loads(l) for l in open(sys.argv[1]) if l.strip()]))" "$R")" "all(set(['id','platform','model','arm','setting','rep','repo_name','orch_model','roles_model','plugin','est_5h_pct','est_7d_pct','status','util_5h_before','util_5h_after','util_7d_before','util_7d_after','seconds','tokens','cost_usd_notional','dod_met','dod_total','hidden_items_passing','models_check','repo_head','invalid','invalid_reason','resumed'])<=set(r) for r in d)"
check "results: Claude none cell ok (status ok, models ok, 7 DoD points, notional cost, 40-char head)" "$(py -I -c "import json,sys; print(json.dumps([json.loads(l) for l in open(sys.argv[1]) if l.strip()][0]))" "$R")" "d['repo_name'].endswith('a-opus-no-1') and d['status']=='ok' and d['models_check']=='ok' and d['invalid'] is False and d['dod_total']==7 and d['hidden_items_passing']==0 and d['cost_usd_notional']>0 and len(d['repo_head'])==40 and 'claude' in d['tokens']"
check "results: Claude sonnet cell whose stream used opus -> invalid-model, still scored and recorded" "$(py -I -c "import json,sys; print(json.dumps([json.loads(l) for l in open(sys.argv[1]) if l.strip()][1]))" "$R")" "d['models_check']=='mismatch' and d['invalid'] is True and 'invalid-model' in d['invalid_reason'] and d['dod_total']==7"
check "results: Codex cell recorded (models_check not-applicable, tokens under codex)" "$(py -I -c "import json,sys; print(json.dumps([json.loads(l) for l in open(sys.argv[1]) if l.strip()][2]))" "$R")" "d['platform']=='codex' and d['models_check']=='not-applicable' and d['invalid'] is False and d['status']=='ok' and d['tokens']['codex']['input']==655671 and d['util_5h_after']=='12.0'"
[ -f "$HARNESS_OUT/repos/pack/SKILL.md" ] && grep -q '\.\./pack' "$HARNESS_OUT"/bench-20261115-c-luna-lw-1.prompt.md && ok "codex portable arm: pack copied to repos/pack (../pack of the repo) and named in the prompt" || fail "codex pack/prompt"
! grep -q '\.\./pack' "$HARNESS_OUT"/bench-20261115-a-opus-no-1.prompt.md && ok "arm none prompt has no pack line" || fail "arm none prompt mentions the pack"
for n in bench-20261115-a-opus-no-1 bench-20261115-c-luna-lw-1; do
  git -C "$HARNESS_OUT/repos/$n" show "$(git -C "$HARNESS_OUT/repos/$n" rev-list --max-parents=0 HEAD):.claude/kit.json" | grep -q "bench-owner/$n" || fail "kit.json forge.project missing in init commit of $n"
  [ "$(git --git-dir="$work/remotes/$n.git" for-each-ref --format='%(refname:short)' refs/heads | sort | tr '\n' ' ')" = "main staging " ] || fail "remote of $n lacks main+staging"
done
ok "forge.project in the init commit; staging and main pushed to the (stub) remote"
check "gh stub: create --private, default branch staging, archive per repo" "$(py -I -c "import json,sys; print(json.dumps([json.loads(l) for l in open(sys.argv[1])]))" "$GH_STUB_LOG")" "sum(1 for a in d if a[:2]==['repo','create'] and '--private' in a)==3 and sum(1 for a in d if a[:2]==['repo','edit'] and a[-1]=='staging')==3 and sum(1 for a in d if a[:2]==['repo','archive'])==3"
"$here/run_cell.sh" "$work/schedA.json" 0 --resume >/dev/null 2>&1
check "--resume: same repo, own stream name, recorded as resumed attempt 2, repo not created again" "$(py -I -c "import json,sys; print(json.dumps([json.loads(l) for l in open(sys.argv[1]) if l.strip()][-1]))" "$R")" "d['resumed'] is True and d['attempt']==2 and d['run_name'].endswith('a-opus-no-1-r2') and d['repo_name'].endswith('a-opus-no-1')"
grep -q 'interrupted' "$HARNESS_OUT/bench-20261115-a-opus-no-1-r2.prompt.md" && ok "resume prompt carries the neutral continue line" || fail "resume prompt"
[ "$(grep -c '"create"' "$GH_STUB_LOG")" = 3 ] && ok "resume did not create another repo" || fail "resume created a repo"

# wait too long -> exit 3, nothing recorded; two invalid-model cells in a row stop the schedule
n0="$(wc -l <"$R")"
HARNESS_GATE_CURRENT="95,10,$(( $(date +%s) + 13 * 3600 )),0" "$here/run_cell.sh" "$work/schedA.json" 0 >/dev/null 2>&1; rcw=$?
[ "$rcw" = 3 ] && [ "$(wc -l <"$R")" = "$n0" ] && ok "gate WAIT with a reset more than 12 h away -> exit 3, nothing recorded, no repo created" || fail "wait exit code $rcw"
"$here/run_schedule.sh" "$work/schedC.json" >"$work/schedC.out" 2>"$work/schedC.err"; rcC=$?
[ "$rcC" = 4 ] && grep -q 'two invalid-model' "$work/schedC.err" && [ "$(wc -l <"$R")" = $((n0 + 2)) ] && ok "run_schedule stops after two invalid-model cells in a row (third cell not run)" || { fail "schedule C stop (rc=$rcC)"; tail -5 "$work/schedC.err"; }
HARNESS_GATE_CURRENT="95,10,$(( $(date +%s) + 13 * 3600 )),0" "$here/run_schedule.sh" "$work/schedA.json" --from 0 --to 0 >/dev/null 2>&1; [ "$?" = 3 ] && ok "run_schedule passes exit 3 through" || fail "run_schedule exit 3"
FAKE_MODE=api "$here/run_schedule.sh" "$work/schedA.json" --from 0 --to 0 >/dev/null 2>&1; rcApi=$?
[ "$rcApi" = 6 ] && ok "existing local repo name is refused without --resume (exit 6, nothing recorded)" || fail "rerun of an existing repo: rc=$rcApi"
# extra phase: roles model written into kit.json for Lanewright, plugin variant + model flag for scrum-kit
"$here/run_cell.sh" "$work/schedX.json" 0 >/dev/null 2>&1
check "extra Lanewright cell (S4): kit.json models.roles = opus, orchestrator sonnet, plugin lw" "$(py -I -c "
import json,sys
k=json.load(open(sys.argv[1]+'/repos/bench-20261115-x-s4-lw-1/.claude/kit.json')); a=json.load(open(sys.argv[2]))
print(json.dumps({'k':k.get('models'),'argv':a['argv']}))" "$HARNESS_OUT" "$work/args2.json")" "d['k']=={'roles':'claude-opus-5-5'} and d['argv'][d['argv'].index('--model')+1]=='claude-sonnet-5-5' and any(x.replace('\\\\','/').endswith('plugins/lw') or x.replace('\\\\','/').endswith('/lw') for x in d['argv'])"
"$here/run_cell.sh" "$work/schedX.json" 1 >/dev/null 2>&1
check "extra scrum-kit cell (S2): no models key, sk-roles-sonnet plugin, orchestrator sonnet" "$(py -I -c "
import json,sys
k=json.load(open(sys.argv[1]+'/repos/bench-20261115-x-s2-sk-1/.claude/kit.json')); a=json.load(open(sys.argv[2]))
print(json.dumps({'has_models':'models' in k,'argv':a['argv']}))" "$HARNESS_OUT" "$work/args2.json")" "not d['has_models'] and d['argv'][d['argv'].index('--model')+1]=='claude-sonnet-5-5' and any(x.replace('\\\\','/').endswith('sk-roles-sonnet') for x in d['argv'])"
# advisor phase: advisorModel in .claude/settings.json of the single init commit, both forms
for i in 0 1; do "$here/run_cell.sh" "$work/schedAd.json" "$i" >/dev/null 2>&1; done
check "advisor cells: advisorModel in the init commit (one commit, main = staging), roles model kept, recorded with advisor fields" "$(py -I - "$HARNESS_OUT" <<'PYEOF2'
import json, subprocess, sys
out, res = sys.argv[1], {}
rows = [json.loads(l) for l in open(out + "/results.jsonl") if l.strip()]
for n in ("bench-20261115-a-s5a-lw-1", "bench-20261115-a-s2a-sk-1"):
    g = lambda *a: subprocess.run(["git", "-C", out + "/repos/" + n] + list(a), capture_output=True, text=True).stdout.strip()
    r = [x for x in rows if x["repo_name"] == n]
    res[n] = {"settings": json.loads(g("show", "staging:.claude/settings.json") or "{}"), "count": g("rev-list", "--count", "staging"),
              "same": g("rev-parse", "main") == g("rev-parse", "staging"), "kit": json.loads(g("show", "staging:.claude/kit.json") or "{}").get("models"),
              "rec": r and {"advisor_model": r[-1].get("advisor_model"), "has": "cost_advisor_usd" in r[-1] and "advisor" in r[-1]}}
print(json.dumps(res))
PYEOF2
)" "all(v['settings']=={'advisorModel':'claude-opus-5-5'} and v['count']=='1' and v['same'] and v['rec']=={'advisor_model':'claude-opus-5-5','has':True} for v in d.values()) and d['bench-20261115-a-s5a-lw-1']['kit']=={'roles':'claude-sonnet-5-5'}"
[ ! -e "$HARNESS_OUT/repos/bench-20261115-x-s4-lw-1/.claude/settings.json" ] && ok "cells without advisor_model get no settings.json" || fail "settings.json written for a cell without advisor"
"$here/new_run_repo.sh" bench-20261115-a-s5a-lw-9 lanewright --advisor 'bad id' >/dev/null 2>&1 && fail "new_run_repo accepted a bad --advisor id" || ok "new_run_repo rejects a bad --advisor id"
# lifecycle guards
nl="$(wc -l <"$GH_STUB_LOG")"
"$here/new_run_repo.sh" some-other-name lanewright >/dev/null 2>&1 && fail "new_run_repo accepted a bad name" || ok "new_run_repo rejects a name that is not bench-<date>-<cell>-<rep>"
"$here/new_run_repo.sh" bench-20261115-a-opus-no-1 lanewright >/dev/null 2>&1 && fail "new_run_repo must refuse an existing repo" || ok "new_run_repo refuses when gh repo view finds the repo"
"$here/archive_run_repo.sh" notbench-20261115-a-x-1 >/dev/null 2>&1 && fail "archive accepted a bad name" || ok "archive_run_repo rejects a bad name"
[ "$(wc -l <"$GH_STUB_LOG")" -le $((nl + 1)) ] && ok "bad names never reached gh (only the one view of the existing repo)" || fail "gh was called for a bad name"
DL="$work/gh-delete.log"
GH_STUB_LOG="$DL" "$here/delete_run_repo.sh" bench-20261115-a-opus-no-1 >/dev/null 2>&1 && fail "delete without ALLOW_DELETE must refuse" || ok "delete_run_repo refuses without ALLOW_DELETE=1"
ALLOW_DELETE=1 GH_STUB_LOG="$DL" "$here/delete_run_repo.sh" some-name >/dev/null 2>&1 && fail "delete accepted a bad name" || ok "delete_run_repo refuses a bad name"
[ ! -s "$DL" ] && ok "refused deletes made no gh call" || fail "gh called by a refused delete"
msg="$(ALLOW_DELETE=1 GH_STUB_FAIL_DELETE=1 GH_STUB_LOG="$DL" "$here/delete_run_repo.sh" bench-20261115-a-opus-no-1 2>&1)"; rcd=$?
[ "$rcd" != 0 ] && printf '%s' "$msg" | grep -q 'delete_repo scope' && ok "failed delete prints the delete_repo scope message" || fail "delete failure message: $msg"
check "gh stub, all run logs: every repo name starts with bench-, no delete call, no call on a non-bench repo" "$(py -I -c "import json,sys; print(json.dumps([json.loads(l) for l in open(sys.argv[1])]))" "$GH_STUB_LOG")" "all(a[1]!='delete' for a in d if a[0]=='repo') and all(x.split('bench-owner/')[1].startswith('bench-') for a in d for x in a if 'bench-owner/' in x) and len(d)>10"
echo "== test 110b: claude shim (w-patch) and kit_patch (w-fitur)"
S110="$kit/schedules/schedule-codex-110b.json"
check "schedule 110b: 5 Codex cells, w-patch (shim) first, then w-fitur (kit_patch), pack lw110rc-portable, bench-20261115-w-" "$(cat "$S110")" "len(d['cells'])==d['count']==5 and [bool(c.get('claude_shim')) for c in d['cells']]==[True,True,False,False,False] and [bool(c.get('kit_patch')) for c in d['cells']]==[False,False,True,True,True] and [c['model'] for c in d['cells']]==['gpt-6-luna','gpt-6-luna','gpt-6-luna','gpt-6.1-sol','gpt-6-luna'] and all(c['platform']=='codex' and c['arm']=='lanewright-portable' and c['plugin']=='lw110rc-portable' and c['repo_name']=='bench-20261115-%s-%d'%(c['id'],c['rep']) and c['repo_name'].startswith('bench-20261115-w-') for c in d['cells']) and [(c['est_5h_pct'],c['est_7d_pct']) for c in d['cells']]==[(1,0.12),(1,0.12),(1,0.12),(8,0.96),(1,0.12)]"
mkdir -p "$work/plugins/lw110rc-portable" && cp -r "$work/plugins/lw-portable/pack" "$work/plugins/lw110rc-portable/pack"
# the shim alone, from bash and from PowerShell (claude.cmd through PATHEXT)
"$here/make_claude_shim.sh" "$work/shim0" "$work/shim0.log" >/dev/null && ok "make_claude_shim built a folder" || fail "make_claude_shim"
"$here/make_claude_shim.sh" "$work/shim0" "$work/shim0.log" >/dev/null 2>&1 && fail "make_claude_shim must refuse a non-empty folder" || ok "make_claude_shim refuses a non-empty folder"
v1="$("$work/shim0/claude" -p --version)"; r1=$?; v2="$("$work/shim0/claude" -p "role prompt" --model x)"; r2=$?
[ "$v1|$r1|$v2|$r2" = "2.1.319 (Claude Code)|0|Not logged in|1" ] && ok "shim from bash: -p --version -> 2.1.319 exit 0, other call -> 'Not logged in' exit 1" || fail "shim bash: $v1|$r1|$v2|$r2"
pw="$(powershell.exe -NoProfile -Command "\$env:PATH='$(cygpath -w "$work/shim0");'+\$env:PATH; claude --version; \"rc=\$LASTEXITCODE\"; claude -p 'x y' --model z; \"rc=\$LASTEXITCODE\"" | tr -d '\r' | tr '\n' '|')"
[ "$pw" = "2.1.319 (Claude Code)|rc=0|Not logged in|rc=1|" ] && ok "shim from PowerShell: same answers and exit codes" || fail "shim PowerShell: $pw"
check "shim log: 4 JSON lines, kinds version/other, via bash and cmd, argv kept" "$(py -I -c "import json,sys; print(json.dumps([json.loads(l) for l in open(sys.argv[1])]))" "$work/shim0.log")" "[x['kind'] for x in d]==['version','other','version','other'] and [x['via'] for x in d]==['bash','bash','cmd','cmd'] and d[1]['argv']==['-p','role prompt','--model','x'] and d[3]['argv']==['-p','x y','--model','z']"
pick "$S110" "$work/sched110.json" w-patch-luna:1 w-patch-luna:2 w-fitur-luna:1
# cell 0: the fake Codex runs claude --version and -p --version through cmd and bash; cell 1 adds one role-like call
FAKE_CALL_CLAUDE=version FAKE_CLAUDE_OUT="$work/fc0.json" "$here/run_cell.sh" "$work/sched110.json" 0 >/dev/null 2>&1
FAKE_CALL_CLAUDE=role FAKE_CLAUDE_OUT="$work/fc1.json" "$here/run_cell.sh" "$work/sched110.json" 1 >/dev/null 2>&1
check "w-patch: Codex finds the shim's claude.cmd first on PATH (not the fake claude in bin/), bash finds the shim's claude" "$(cat "$work/fc0.json" 2>/dev/null || echo '{}')" "'w-patch-luna-1.claude-shim' in (d.get('which') or '').replace(chr(92),'/') and d['which'].lower().endswith('claude.cmd') and d['cmd']==[[0,'2.1.319 (Claude Code)']]*2 and d['bash']==[[0,'2.1.319 (Claude Code)']]*2"
check "w-patch: a role-like call gets 'Not logged in' exit 1 from both wrappers" "$(cat "$work/fc1.json" 2>/dev/null || echo '{}')" "d['cmd'][2]==[1,'Not logged in'] and d['bash'][2]==[1,'Not logged in']"
check "w-patch: results carry claude_shim_calls (cell 0: 4 version 0 other = pass; cell 1: one role-like call through cmd and bash = 2 other)" "$(py -I -c "import json,sys; print(json.dumps({r['run_name']: r for r in map(json.loads, open(sys.argv[1]))}))" "$HARNESS_OUT/results.jsonl")" "d['bench-20261115-w-patch-luna-1']['claude_shim_calls']=={'version':4,'other':0,'log_found':True} and d['bench-20261115-w-patch-luna-2']['claude_shim_calls']=={'version':4,'other':2,'log_found':True} and d['bench-20261115-w-patch-luna-1']['claude_shim'] is True and d['bench-20261115-w-patch-luna-1']['status']=='ok'"
[ ! -e "$HOME/.codex-bench/bench-20261115-w-patch-luna-1" ] && grep -q 'claude shim calls: 4 version, 0 other' "$HARNESS_OUT/run_cell.log" && ok "w-patch: shim counts in run_cell.log, CODEX_HOME deleted" || fail "w-patch run_cell.log / CODEX_HOME"
# cell 2: kit_patch folded into the init commit and pushed
"$here/run_cell.sh" "$work/sched110.json" 2 >/dev/null 2>&1
n110=bench-20261115-w-fitur-luna-1
k110="$(py -I -B - "$HARNESS_OUT" "$n110" "$work/remotes/$n110.git" "$here/plugins/lw110rc-portable/pack/scripts" <<'PYEOF3'
import json, subprocess, sys
out, n, remote, scripts = sys.argv[1:5]
g = lambda *a: subprocess.run(["git"] + list(a), capture_output=True, text=True).stdout.strip()
loc = out + "/repos/" + n
kit = json.loads(g("--git-dir=" + remote, "show", "staging:.claude/kit.json") or "{}")
sys.path.insert(0, scripts)
import worktree
rows = [json.loads(l) for l in open(out + "/results.jsonl") if l.strip()]
r = ([x for x in rows if x["repo_name"] == n] or [{}])[-1]
print(json.dumps({"kit": kit, "problems": worktree.people_problems(kit), "count": g("-C", loc, "rev-list", "--count", "staging"),
                  "same": g("-C", loc, "rev-parse", "main") == g("-C", loc, "rev-parse", "staging"),
                  "remote_same": g("--git-dir=" + remote, "rev-parse", "staging") == g("-C", loc, "rev-parse", "staging"),
                  "rec": {"kit_patch": r.get("kit_patch"), "status": r.get("status"), "shim": "claude_shim_calls" in r}}))
PYEOF3
)"
if [ -n "${LW_ZIP:-}" ]; then check "w-fitur: init commit (pushed staging) kit.json has people + merge.require_up_to_date, template keys and forge.project kept, people valid for the pack's worktree.py (no error, no warning), recorded with kit_patch" "$k110" "d['kit']['merge']=={'require_up_to_date':True} and set(d['kit']['people'])=={'be-admin','be-mobile','shared','qa','devops'} and {p['forge_account'] for p in d['kit']['people'].values()}=={'bench-owner'} and d['kit']['forge']['project']=='bench-owner/bench-20261115-w-fitur-luna-1' and 'module' in d['kit']['regions'] and d['problems']==[[],[]] and d['count']=='1' and d['same'] and d['remote_same'] and d['rec']['kit_patch']['merge']=={'require_up_to_date':True} and d['rec']['status']=='ok' and not d['rec']['shim']"
else echo "  skip: w-fitur people check (needs the Lanewright pack, LW_ZIP)"; fi
[ ! -e "$HARNESS_OUT/$n110.claude-shim" ] && ok "w-fitur: no shim for a cell without claude_shim" || fail "w-fitur got a shim"
"$here/new_run_repo.sh" bench-20261115-w-fitur-luna-9 lanewright --kit-patch '[1]' >/dev/null 2>&1 && fail "new_run_repo accepted a non-object --kit-patch" || ok "new_run_repo rejects a --kit-patch that is not a JSON object"
"$here/new_run_repo.sh" bench-20261115-w-fitur-luna-8 lanewright --kit-patch '{"forge":{"project":"bench-owner/other"}}' >/dev/null 2>&1 && fail "new_run_repo accepted a kit patch that moves forge.project" || ok "new_run_repo refuses a kit patch that changes forge.project (before publishing)"
[ ! -d "$work/remotes/bench-20261115-w-fitur-luna-8.git" ] && ok "refused kit patch published nothing" || fail "refused kit patch reached the remote"
py -I - "$S110" "$work/schedbad.json" <<'PYEOF4'
import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8"))
c = dict(d["cells"][0], platform="claude", plugin="lw", repo_name="bench-20261115-w-patch-x-1", id="w-patch-x")
json.dump(dict(d, cells=[c], count=1), open(sys.argv[2], "w", encoding="utf-8"))
PYEOF4
"$here/run_cell.sh" "$work/schedbad.json" 0 >/dev/null 2>&1; rcb=$?
[ "$rcb" = 2 ] && [ ! -d "$HARNESS_OUT/repos/bench-20261115-w-patch-x-1" ] && ok "claude_shim on a Claude cell: exit 2 before any repo" || fail "claude_shim on a Claude cell: rc=$rcb"

unset HARNESS_OUT HARNESS_PLUGINS CLAUDE_PROJECTS_ROOT SKIP_PROBE CODEX_AUTH FAKE_MODE GH_BIN GH_STUB_LOG GH_STUB_REMOTES REMOTE_BASE HARNESS_GATE_CURRENT FAKE_ARGS_OUT
# codex-current helper: window already reset counts as 0
py -I - "$work/lim.json" <<'PYEOF'
import json, sys, time
json.dump({"five_hour": {"used_percent": 40, "resets_at": int(time.time()) + 3600}, "seven_day": {"used_percent": 50, "resets_at": 1}}, open(sys.argv[1], "w"))
PYEOF
[ "$(py -I "$here/cell_lib.py" codex-current "$work/lim.json" | cut -d, -f1,2)" = "40.0,0.0" ] && ok "codex-current: live window kept, reset window counts as 0" || fail "codex-current"

echo "== ci_health (GitHub Actions guard)"
x="$(CI_HEALTH_FAKE=major_outage py -I "$here/ci_health.py" status)"; rc=$?
[ "$rc" = 3 ] && check "ci_health status: major_outage -> exit 3" "$x" "d['actions']=='major_outage'" || fail "ci_health status major_outage rc=$rc"
x="$(CI_HEALTH_FAKE=operational py -I "$here/ci_health.py" status)"; rc=$?
[ "$rc" = 0 ] && check "ci_health status: operational -> exit 0" "$x" "d['actions']=='operational'" || fail "ci_health status operational rc=$rc"
py -I "$here/ci_health.py" repo someone/not-a-bench-repo >/dev/null 2>&1; [ "$?" = 2 ] && ok "ci_health repo refuses a non-bench repo" || fail "ci_health repo accepted a non-bench repo"
mkdir -p "$work/cih" && printf '{"runs": 3, "zero_job_failures": 2}
' >"$work/cih/ci.json"
printf '{"stage":"t","seed":1,"date":"20260101","cells":[{"id":"a-x-no","platform":"claude","model":"m","arm":"none","setting":"core","rep":1,"repo_name":"bench-20260101-a-x-no-1","orch_model":"m","roles_model":null,"plugin":null,"form":"lanewright","priority":false,"est_5h_pct":1,"est_7d_pct":1}]}' >"$work/cih/sched.json"
y="$(py -I "$here/cell_lib.py" record --schedule "$work/cih/sched.json" --index 0 --run-name bench-20260101-a-x-no-1 --repo-dir "$work/cih" --out "$work/cih" --ci-health "$work/cih/ci.json")"
check "record marks zero-job CI failures invalid (ci-platform-failure)" "$y" "d['invalid'] and 'ci-platform-failure' in d['invalid_reason'] and d['ci_zero_job_failures']==2"

echo "== wait is standby-robust (D8)"
if grep -qE '^[[:space:]]*sleep \$\(\(|^[[:space:]]*sleep [0-9]{3,}' "$here/run_cell.sh"; then fail "run_cell.sh still has a long bare sleep"; else ok "run_cell.sh has no long bare sleep (waits use wait_until)"; fi
grep -q 'wait_until "\$target"' "$here/run_cell.sh" && grep -q 'wait_until \$((now + 600))' "$here/run_cell.sh" && ok "gate and Actions waits use wait_until" || fail "wait_until not used for the waits"

echo "== hygiene"
snap1="$(snapshot)"
[ "$snap0" = "$snap1" ] && ok "nothing written inside the kit tree (outside HARNESS_OUT/PLUGINS temp dirs)" || { fail "kit tree changed during the dry run"; diff <(echo "$snap0") <(echo "$snap1") | head -10; }
a="sk-""ant" ; b="ANTHROPIC_API_KEY""=" ; h="noc""-6"
if grep -rIn -e "$a" -e "$b" -e "$h" "$here" --exclude-dir=__pycache__ --exclude-dir=out --exclude-dir=plugins --exclude='*.jsonl' ; then fail "forbidden string (key, key assignment or home path) in harness files"; else ok "no key material or home path in harness files"; fi
if grep -rIn -E '(^|[^A-Za-z])(C:[/\\]Users|/c/Users)' "$here" --exclude-dir=__pycache__ --exclude-dir=out --exclude-dir=plugins --exclude='*.jsonl' | grep -v "dryrun.sh"; then fail "absolute Users path in harness files"; else ok "no absolute Users path"; fi
grep -rn -e '--bare' -e '--max-budget-usd' "$here"/*.sh "$here"/*.py | grep -v -e "dryrun.sh" -e '^[^:]*:[0-9]*:#' -e 'Never' -e 'never' ; if [ $? -eq 0 ]; then fail "--bare / --max-budget-usd used"; else ok "no --bare / --max-budget-usd"; fi

echo
if [ "$fails" -eq 0 ]; then echo "DRYRUN PASS"; else echo "DRYRUN FAIL ($fails failed checks)"; exit 1; fi
