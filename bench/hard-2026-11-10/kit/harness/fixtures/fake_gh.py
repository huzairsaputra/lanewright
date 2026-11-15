"""Stand-in for `gh` used only by dryrun.sh (no network, no GitHub).

  env: GH_STUB_LOG = file receiving one JSON line (the argv) per call; GH_STUB_REMOTES = directory holding one bare
  git repo per "created" repository (so `git push` to REMOTE_BASE=<that directory> works locally).

  repo view <slug> [--json isPrivate -q .isPrivate]  exit 1 "Could not resolve" unless created; else prints true
  repo create <slug> --private                        makes the bare repo, records it
  repo edit <slug> --default-branch B                 records
  repo archive <slug> --yes                           records
  repo delete <slug> --yes                            records (dryrun asserts it never happens in the run logs);
                                                      fails when GH_STUB_FAIL_DELETE is set
  api ...                                             prints [] (no PRs, no runs)
"""
import json
import os
import subprocess
import sys

argv = sys.argv[1:]
log = os.environ.get("GH_STUB_LOG")
if log:
    with open(log, "a", encoding="utf-8") as f:
        f.write(json.dumps(argv) + "\n")
remotes = os.environ["GH_STUB_REMOTES"]
slug = next((a for a in argv[2:] if "/" in a and not a.startswith("-")), "")
bare = os.path.join(remotes, slug.split("/")[-1] + ".git") if slug else ""

if argv[:2] == ["repo", "view"]:
    if os.path.isdir(bare):
        print("true")
        sys.exit(0)
    print("GraphQL: Could not resolve to a Repository with the name '%s'." % slug, file=sys.stderr)
    sys.exit(1)
if argv[:2] == ["repo", "create"]:
    os.makedirs(remotes, exist_ok=True)
    subprocess.run(["git", "init", "-q", "--bare", bare], check=True)
    print("https://github.com/" + slug)
    sys.exit(0)
if argv[:2] == ["repo", "delete"] and os.environ.get("GH_STUB_FAIL_DELETE"):
    print("HTTP 403: Must have admin rights to Repository. (delete_repo scope missing)", file=sys.stderr)
    sys.exit(1)
if argv[:1] == ["api"]:
    print("[]")
    sys.exit(0)
sys.exit(0)
