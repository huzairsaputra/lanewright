#!/usr/bin/env bash
# Build one run repository locally and publish it as a PRIVATE repo under the account in the template.
#   new_run_repo.sh <repo-name> <lanewright|scrumkit> [--roles-model ID] [--advisor MODEL] [--kit-patch JSON]
# env: HARNESS_OUT (default <harness>/out), GH_BIN (default gh), REMOTE_BASE (default https://github.com/<owner>).
# The local repo is built by template/make_repo.sh under ${HARNESS_OUT}/repos/<repo-name>; kit.json (with
# forge.project = <owner>/<repo-name>, and models.roles when --roles-model is given) is part of the init commit, which
# is made before anything is published. --advisor MODEL writes "advisorModel": MODEL into .claude/settings.json (created
# or merged) and folds it into that init commit, so every role worktree inherits it (both forms). --kit-patch JSON (an
# object) is merged into .claude/kit.json (objects merged key by key, anything else replaced) and folded into the same
# init commit, so it is committed and pushed like the other template files (test 110b: people, merge). Then: gh repo create --private, remote, push staging and main, default
# branch staging. Refuses when `gh repo view` says the repo exists. Prints the local path on the last line.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
. "$here/ghlib.sh"
usage() { echo "usage: new_run_repo.sh <repo-name> <lanewright|scrumkit> [--roles-model ID] [--advisor MODEL] [--kit-patch JSON]" >&2; exit 2; }
[ $# -ge 2 ] || usage
name="$1" form="$2"; shift 2
roles=() advisor="" kitpatch=""
while [ $# -gt 0 ]; do
  case "$1" in
    --roles-model) [ $# -ge 2 ] || usage; roles=(--roles-model "$2"); shift 2 ;;
    --advisor) [ $# -ge 2 ] || usage; advisor="$2"; shift 2 ;;
    --kit-patch) [ $# -ge 2 ] || usage; kitpatch="$2"; shift 2 ;;
    *) usage ;;
  esac
done
case "$advisor" in *[!A-Za-z0-9._-]*) echo "bad --advisor model id: $advisor" >&2; exit 2 ;; esac
if [ -n "$kitpatch" ]; then
  py -I -c "import json,sys; d=json.loads(sys.argv[1]); sys.exit(0 if isinstance(d, dict) and d else 1)" "$kitpatch" 2>/dev/null     || { echo "bad --kit-patch: not a non-empty JSON object" >&2; exit 2; }
fi
require_name "$name"
case "$form" in lanewright|scrumkit) ;; *) usage ;; esac
out="${HARNESS_OUT:-$here/out}"
slug="$GH_OWNER/$name"
dest="$out/repos"

if gh_call repo view "$slug" >/dev/null 2>&1; then
  echo "refusing: $slug already exists on GitHub (use run_cell.sh --resume to continue it)" >&2; exit 1
fi
mkdir -p "$dest"
echo "building $dest/$name ($form${roles[*]:+ ${roles[*]}})" >&2
"$here/../template/make_repo.sh" "$name" --form "$form" --dest "$dest" ${roles[@]+"${roles[@]}"} >&2
repo="$dest/$name"
if [ -n "$advisor" ]; then
  py -I - "$repo/.claude/settings.json" "$advisor" <<'PYEOF'
import json, os, sys
p = sys.argv[1]
s = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
s["advisorModel"] = sys.argv[2]
os.makedirs(os.path.dirname(p), exist_ok=True)
with open(p, "w", encoding="utf-8", newline="\n") as f:
    json.dump(s, f, indent=2)
    f.write("\n")
PYEOF
  git -C "$repo" add .claude/settings.json
  git -C "$repo" -c user.name="${GIT_AUTHOR_NAME:-trial}" -c user.email="${GIT_AUTHOR_EMAIL:-trial@example.com}" commit -q --amend --no-edit
  git -C "$repo" branch -f main staging
  echo "advisorModel $advisor in the init commit" >&2
fi
if [ -n "$kitpatch" ]; then
  py -I - "$repo/.claude/kit.json" "$kitpatch" <<'PYEOF'
import json, sys
p = sys.argv[1]
kit = json.load(open(p, encoding="utf-8"))
def merge(a, b):
    for k, v in b.items():
        a[k] = merge(a[k], v) if isinstance(v, dict) and isinstance(a.get(k), dict) else v
    return a
merge(kit, json.loads(sys.argv[2]))
with open(p, "w", encoding="utf-8", newline="\n") as f:
    json.dump(kit, f, indent=2)
    f.write("\n")
PYEOF
  git -C "$repo" add .claude/kit.json
  git -C "$repo" -c user.name="${GIT_AUTHOR_NAME:-trial}" -c user.email="${GIT_AUTHOR_EMAIL:-trial@example.com}" commit -q --amend --no-edit
  git -C "$repo" branch -f main staging
  echo "kit patch merged into kit.json of the init commit: $kitpatch" >&2
fi
py -I - "$repo/.claude/kit.json" "$slug" <<'PYEOF'
import json, sys
kit = json.load(open(sys.argv[1], encoding="utf-8"))
got = (kit.get("forge") or {}).get("project") or (kit.get("forge") or {}).get("proyek")
assert got == sys.argv[2], "kit.json forge project is %r, expected %r" % (got, sys.argv[2])
PYEOF
[ "$(git -C "$repo" rev-list --count HEAD)" = 1 ] && [ -z "$(git -C "$repo" status --short)" ] || { echo "init commit missing or tree dirty" >&2; exit 1; }

gh_call repo create "$slug" --private >&2
git -C "$repo" remote add origin "$REMOTE_BASE/$name.git"
git -C "$repo" push -q origin staging main >&2
gh_call repo edit "$slug" --default-branch staging >&2
echo "published: $slug (private), local: $repo" >&2
echo "$repo"
