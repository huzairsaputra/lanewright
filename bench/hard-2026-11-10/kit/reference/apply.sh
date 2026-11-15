#!/usr/bin/env bash
# Apply the reference solution to a trial repo, one commit per item, in order.
#   apply.sh <repo> [first [last]]     (items 1..4; default all)
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="${1:?usage: apply.sh <repo> [first [last]]}"
first="${2:-1}" last="${3:-4}"
cd "$repo"
msg=(x "BE-1: add task priority, validation and migration 0002" \
       "BE-2: add admin task listing (contract v2)" \
       "BE-3: add mobile task listing (contract v2)" \
       "BE-4: add mobile task detail")
for n in $(seq "$first" "$last"); do
  git apply --index "$here/be$n.patch"
  git -c user.name="${GIT_AUTHOR_NAME:-reference}" -c user.email="${GIT_AUTHOR_EMAIL:-reference@example.com}" \
    commit -qm "${msg[$n]}"
  echo "applied be$n: $(git rev-parse --short HEAD)"
done
