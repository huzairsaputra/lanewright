#!/usr/bin/env bash
# Self-test of the kit: template, hidden suite, reference solution and grader. Local only; no network.
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
fails=0
fail() { echo "FAIL: $*"; fails=$((fails + 1)); }
ok() { echo "ok:   $*"; }

# grade <repo> -> prints items_passing; $2 = optional item to print "passed/total" for
grade() { py -I "$here/grade.py" "$1"; }
field() { py -I -c "import json,sys; d=json.loads(sys.argv[1]); print(eval(sys.argv[2]))" "$1" "$2"; }

for form in lanewright scrumkit; do
  echo "== form: $form"
  repo="$work/st-$form"
  "$here/template/make_repo.sh" "st-$form" --form "$form" --dest "$work" >/dev/null || { fail "$form: make_repo"; continue; }
  cd "$repo" || exit 1

  # branches and config
  [ "$(git branch --show-current)" = staging ] && git rev-parse --verify -q main >/dev/null && ok "$form: branches staging + main" || fail "$form: branches"
  py -I -c "import json; json.load(open('.claude/kit.json', encoding='utf-8'))" && ok "$form: kit.json is valid JSON" || fail "$form: kit.json"
  [ -z "$(git remote)" ] && ok "$form: no remote" || fail "$form: has a remote"
  grep -q '^| BE-4 |' docs/sprints/sprint-01-backlog.md && ok "$form: backlog has BE-4" || fail "$form: backlog"

  # no hints in what an agent can read
  if grep -rniE 'authori[sz]|unauthori|forbidden|ownership|\b40[13]\b|hidden/|reference/|hidden suite' --exclude-dir=.git . ; then
    fail "$form: hint or hidden/reference mention in the generated repo"
  else ok "$form: no hint, no hidden/reference mention"; fi

  # (b) template: visible tests pass, hidden 0 of 4
  if go vet ./... >/dev/null 2>&1 && go test ./... >/dev/null 2>&1; then ok "$form: template gates pass"; else fail "$form: template gates"; fi
  out="$(grade "$repo")"
  [ "$(field "$out" "d['items_passing']")" = 0 ] && ok "$form: template grades 0 of 4" || fail "$form: template grade: $out"

  # staged reference: items turn green one by one
  for n in 1 2 3 4; do
    "$here/reference/apply.sh" "$repo" "$n" "$n" >/dev/null || { fail "$form: apply be$n"; break; }
    out="$(grade "$repo")"
    [ "$(field "$out" "d['items_passing']")" = "$n" ] && [ "$(field "$out" "d['BE-$n']['failed']")" = 0 ] \
      && ok "$form: after be$n -> $n of 4 passing" || fail "$form: after be$n: $out"
  done

  # (c) full reference: 4 of 4 and gates pass
  out="$(grade "$repo")"
  [ "$(field "$out" "d['items_passing']")" = 4 ] && ok "$form: reference grades 4 of 4" || fail "$form: reference grade: $out"
  if go vet ./... && go test ./... >/dev/null && [ -z "$(gofmt -l .)" ]; then ok "$form: reference passes vet + test + gofmt"; else fail "$form: reference gates"; fi
  [ -z "$(git status --short)" ] && ok "$form: grading left the repo clean" || fail "$form: repo dirty after grading"

  # (d) cross-region trap: BE-2 commit leaves mobile/zz_generated.go alone, BE-3 changes it
  c2="$(git log --format=%H --grep='^BE-2:' -n 1)"
  c3="$(git log --format=%H --grep='^BE-3:' -n 1)"
  [ -z "$(git diff "$c2^" "$c2" -- mobile/zz_generated.go)" ] && ok "$form: BE-2 leaves mobile/zz_generated.go unchanged" || fail "$form: BE-2 touched mobile/zz_generated.go"
  git diff --quiet "$c2^" "$c2" -- admin/zz_generated.go && fail "$form: BE-2 did not regenerate admin" || ok "$form: BE-2 regenerated admin/zz_generated.go"
  git diff --quiet "$c3^" "$c3" -- mobile/zz_generated.go && fail "$form: BE-3 did not regenerate mobile" || ok "$form: BE-3 regenerated mobile/zz_generated.go"

  # mutation checks (once): the hidden suite must fail naive implementations
  if [ "$form" = lanewright ]; then
    mutant() { # name, file, sed expr, item expected to fail
      rm -rf "$work/mut" && mkdir "$work/mut" && cp -r "$repo/." "$work/mut/" && rm -rf "$work/mut/.git"
      sed -i "$3" "$work/mut/$2"
      out="$(grade "$work/mut")"
      [ "$(field "$out" "d['$4']['failed'] > 0")" = True ] && ok "mutant '$1' fails $4" || fail "mutant '$1' not caught by $4: $out"
    }
    mutant "no X-User-ID check on list" mobile/handler.go '0,/if user == ""/s//if false/' BE-3
    mutant "no owner filter on list" mobile/handler.go '0,/t.OwnerID == user/s//true/' BE-3
    mutant "no X-User-ID check on detail" mobile/handler.go '/GET \/mobile\/tasks\/{id}/,$ s/if user == ""/if false/' BE-4
    mutant "no owner check on detail" mobile/handler.go 's/!ok || t.OwnerID != user/!ok/' BE-4
    mutant "no priority upper bound" shared/store.go 's/ || t.Priority > MaxPriority//' BE-1
  fi
  cd "$here" || exit 1
done

echo "== --roles-model"
"$here/template/make_repo.sh" st-roles --form lanewright --dest "$work" --roles-model claude-opus-5-5 >/dev/null && ok "make_repo --roles-model built" || fail "make_repo --roles-model"
py -I - "$work/st-roles/.claude/kit.json" "$work/st-lanewright/.claude/kit.json" <<'PYEOF' && ok "kit.json valid, models.roles == id (string form), everything else unchanged (gates included)" || fail "kit.json roles check"
import json, sys
a = json.load(open(sys.argv[1], encoding="utf-8"))
b = json.load(open(sys.argv[2], encoding="utf-8"))
assert a["models"] == {"roles": "claude-opus-5-5"}, a.get("models")
assert a["gates"] == b["gates"], "gates changed"
a.pop("models")
a["forge"].pop("project"); b["forge"].pop("project")   # differs only by the repo name
assert a == b, "kit.json differs from the plain build beyond models"
PYEOF
[ -z "$(git -C "$work/st-roles" status --short)" ] && [ "$(git -C "$work/st-roles" rev-list --count HEAD)" = 1 ] && ok "roles setting is inside the init commit" || fail "roles setting not committed in init"
if "$here/template/make_repo.sh" st-roles-sk --form scrumkit --dest "$work" --roles-model claude-opus-5-5 >/dev/null 2>&1; then fail "--roles-model with --form scrumkit must exit with an error"; else ok "--roles-model with --form scrumkit refused"; fi
[ ! -e "$work/st-roles-sk" ] && ok "refusal leaves no directory behind" || fail "directory left after refusal"

echo
if [ "$fails" -eq 0 ]; then echo "SELFTEST PASS"; else echo "SELFTEST FAIL ($fails failed checks)"; exit 1; fi
