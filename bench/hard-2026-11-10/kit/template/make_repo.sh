#!/usr/bin/env bash
# Build a fresh local trial repository (git init, branches staging + main, one init commit). No remote, no gh.
#   make_repo.sh <name> [--form lanewright|scrumkit] [--dest DIR] [--roles-model ID]
# --roles-model ID writes "models": {"roles": "ID"} into .claude/kit.json (Lanewright form only; error with --form scrumkit).
# DEST is the parent directory; the repo is created in DEST/<name> (default: <kit>/runs).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
name="" form="lanewright" dest="$here/../runs" roles=""
while [ $# -gt 0 ]; do
  case "$1" in
    --form) form="$2"; shift 2 ;;
    --dest) dest="$2"; shift 2 ;;
    --roles-model) [ $# -ge 2 ] || { echo "--roles-model needs an id" >&2; exit 2; }; roles="$2"; shift 2 ;;
    -*) echo "unknown option: $1" >&2; exit 2 ;;
    *) name="$1"; shift ;;
  esac
done
[ -n "$name" ] || { echo "usage: make_repo.sh <name> [--form lanewright|scrumkit] [--dest DIR] [--roles-model ID]" >&2; exit 2; }
case "$form" in lanewright|scrumkit) ;; *) echo "bad --form: $form" >&2; exit 2 ;; esac
if [ -n "$roles" ]; then
  [ "$form" = lanewright ] || { echo "--roles-model only applies to --form lanewright" >&2; exit 2; }
  case "$roles" in *[!A-Za-z0-9._-]*|"") echo "bad --roles-model id: $roles" >&2; exit 2 ;; esac
fi
mkdir -p "$dest"
D="$(cd "$dest" && pwd)/$name"
[ -e "$D" ] && { echo "exists: $D" >&2; exit 1; }
mkdir -p "$D"
cp -r "$here/files/." "$D/"
py -I "$here/render.py" --form "$form" --name "$name" --dir "$D"
if [ -n "$roles" ]; then
  py -I "$here/render.py" --set-roles "$roles" --dir "$D"
fi
cd "$D"
git init -q -b staging
git config core.autocrlf false
if [ -n "$(gofmt -l .)" ]; then echo "template not gofmt-clean" >&2; exit 1; fi
go vet ./... && go test ./... >/dev/null
git add -A
git -c user.name="${GIT_AUTHOR_NAME:-trial}" -c user.email="${GIT_AUTHOR_EMAIL:-trial@example.com}" commit -qm "init: trial project"
git branch main
echo "ready: $D ($form) $(git rev-parse --short HEAD)"
