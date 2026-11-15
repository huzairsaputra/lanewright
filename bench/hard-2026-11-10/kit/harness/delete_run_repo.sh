#!/usr/bin/env bash
# Delete a run repository on GitHub. Not called by any other script; archive is the default end of a run.
#   ALLOW_DELETE=1 delete_run_repo.sh <repo-name>
# Refuses unless ALLOW_DELETE=1, the name matches bench-<yyyymmdd>-<cell-id>-<rep>, and the repo is private.
# The GitHub token of this machine has scopes repo and workflow only, so the call fails until the product owner runs
#   gh auth refresh -h github.com -s delete_repo
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
. "$here/ghlib.sh"
[ $# -eq 1 ] || { echo "usage: ALLOW_DELETE=1 delete_run_repo.sh <repo-name>" >&2; exit 2; }
name="$1"
[ "${ALLOW_DELETE:-0}" = 1 ] || { echo "refusing: set ALLOW_DELETE=1 to delete a repository (archive_run_repo.sh is the default)" >&2; exit 2; }
require_name "$name"
slug="$GH_OWNER/$name"
priv="$(gh_call repo view "$slug" --json isPrivate -q .isPrivate 2>/dev/null)" || { echo "refusing: cannot read $slug (does not exist?)" >&2; exit 1; }
[ "$priv" = true ] || { echo "refusing: $slug is not private" >&2; exit 1; }
if ! gh_call repo delete "$slug" --yes; then
  echo "delete failed. The token needs the delete_repo scope: run  gh auth refresh -h github.com -s delete_repo  (product owner), then retry." >&2
  exit 1
fi
echo "deleted: $slug" >&2
