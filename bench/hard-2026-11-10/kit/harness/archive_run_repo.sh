#!/usr/bin/env bash
# Archive a run repository on GitHub (read-only, kept). Never deletes.
#   archive_run_repo.sh <repo-name>
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
. "$here/ghlib.sh"
[ $# -eq 1 ] || { echo "usage: archive_run_repo.sh <repo-name>" >&2; exit 2; }
require_name "$1"
gh_call repo archive "$GH_OWNER/$1" --yes
echo "archived: $GH_OWNER/$1" >&2
