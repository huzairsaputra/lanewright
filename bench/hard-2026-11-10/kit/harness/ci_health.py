"""GitHub Actions health for the run harness. Added after the pilot of 2026-11-10: a GitHub Actions outage made every
CI run fail with zero jobs, which no agent can fix and which must not be scored as the agent's failure.

  ci_health.py status            JSON {"actions": "<status>"} from the GitHub status page; exit 0 when operational or when
                                 the page cannot be read (unknown), exit 3 otherwise
  ci_health.py repo <owner/name> JSON {"runs": N, "zero_job_failures": K}: workflow runs of a bench-* repo that ended in
                                 failure with zero jobs (GitHub did not start them); exit 0

env: GH_BIN (default gh); CI_HEALTH_FAKE=operational|major_outage (tests only, skips the network for `status`).
Standard library only.
"""
import json
import os
import re
import subprocess
import sys
import urllib.request

STATUS_URL = "https://www.githubstatus.com/api/v2/components.json"
SLUG = re.compile(r"^[A-Za-z0-9-]+/bench-[0-9]{8}-[a-z0-9]+(-[a-z0-9]+)*-[0-9]+$")


def status():
    fake = os.environ.get("CI_HEALTH_FAKE")
    if fake:
        st = fake
    else:
        try:
            with urllib.request.urlopen(STATUS_URL, timeout=15) as r:
                comps = json.load(r).get("components", [])
            st = next((c.get("status") for c in comps if c.get("name") == "Actions"), "unknown")
        except Exception as e:  # network or parse failure: do not block the harness on an unreadable status page
            print(json.dumps({"actions": "unknown", "error": str(e)[:120]}))
            return 0
    print(json.dumps({"actions": st}))
    return 0 if st in ("operational", "unknown") else 3


def gh(*args):
    try:
        p = subprocess.run([os.environ.get("GH_BIN", "gh"), *args], capture_output=True, text=True, timeout=60,
                           stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return None
    return p.stdout if p.returncode == 0 else None


def repo(slug):
    if not SLUG.match(slug):
        print("refusing: not a bench-* repository: " + slug, file=sys.stderr)
        return 2
    out = gh("api", "repos/%s/actions/runs?per_page=100" % slug)
    runs = (json.loads(out).get("workflow_runs", []) if out else [])
    zero = 0
    for r in runs:
        if r.get("status") == "completed" and r.get("conclusion") in ("failure", "startup_failure"):
            j = gh("api", "repos/%s/actions/runs/%s/jobs" % (slug, r["id"]))
            if j is not None and json.loads(j).get("total_count", 1) == 0:
                zero += 1
    print(json.dumps({"runs": len(runs), "zero_job_failures": zero}))
    return 0


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "status":
        sys.exit(status())
    if len(sys.argv) == 3 and sys.argv[1] == "repo":
        sys.exit(repo(sys.argv[2]))
    print(__doc__, file=sys.stderr)
    sys.exit(2)
