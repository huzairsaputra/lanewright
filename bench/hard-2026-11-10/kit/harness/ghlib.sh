#!/usr/bin/env bash
# Sourced by new_run_repo.sh, archive_run_repo.sh, delete_run_repo.sh and run_cell.sh. Not run directly.
# Run repositories live only under the account below and only with names bench-<yyyymmdd>-<cell-id>-<rep>.
GH_OWNER="${GH_OWNER:?set GH_OWNER to the GitHub owner of the run repositories}"
GH="${GH_BIN:-gh}"
# Remote base URL for git push (default GitHub over https, which needs `gh auth setup-git` or a credential helper).
REMOTE_BASE="${REMOTE_BASE:-https://github.com/$GH_OWNER}"

valid_name() { [[ "$1" =~ ^bench-[0-9]{8}-[a-z0-9]+(-[a-z0-9]+)*-[0-9]+$ ]]; }

require_name() {
  valid_name "$1" || { echo "refusing: '$1' is not a run repo name (bench-<yyyymmdd>-<cell-id>-<rep>)" >&2; exit 2; }
}

# gh_call <args...>: every argument that names an owner/repo must be $GH_OWNER/bench-...; nothing else reaches gh.
gh_call() {
  local a
  for a in "$@"; do
    case "$a" in
      */*) case "$a" in
             "$GH_OWNER"/bench-*|repos/"$GH_OWNER"/bench-*) ;;
             "$GH_OWNER"/*|repos/"$GH_OWNER"/*|*"$GH_OWNER"*) echo "refusing gh call on a repo that does not start with bench-: $a" >&2; return 2 ;;
           esac ;;
    esac
  done
  "$GH" "$@"
}
