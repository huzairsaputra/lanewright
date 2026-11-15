"""Extra phase: find role transcripts a run wrote outside its repo path (an orchestrator that puts worktrees at
out/repos/wt/... instead of next to the repo), copy them under names that start with the repo path, and recompute
cost.py and models_check.py for that run. The harness reads only `<mangled repo>` and `<mangled repo>-*`, so without
this such a run shows 0 role sessions and the orchestrator's cost only (found on x-s4-sk-1, 2026-11-13).

  py -I stray_transcripts.py once        every recorded extra-phase run not yet in out/extra-koreksi.tsv
  py -I stray_transcripts.py watch       `once` every 60 s, until stopped
  py -I stray_transcripts.py --self-test

Stray files are picked by modification time inside the run's own window (start .. start + seconds + 120 s), so two
runs that used the same `wt` path never mix. The account of a run comes from out/extra-accounts.tsv (akun2: the second
account's projects folder). Other phases: env STRAY_PREFIX (repo name prefix, default bench-20261115-) and
STRAY_ACCOUNTS (accounts file, default out/extra-accounts.tsv; advisor phase: out/advisor-accounts.tsv).
results.jsonl is never changed: the correction goes to <run>.{cost,models_check}.koreksi.json
and one line in out/extra-koreksi.tsv.
"""
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
H = os.path.join(HERE, "harness")
OUT = os.path.join(H, "out")
sys.path.insert(0, H)
import hlib  # noqa: E402

ROOTS = {"akun2": os.path.join(os.environ.get("LANE2_CONFIG_DIR", ""), "projects"),
         "akun1": os.path.join(os.path.expanduser("~"), ".claude", "projects")}
TSV = os.path.join(OUT, "extra-koreksi.tsv")   # one file for all phases: run names are unique
PREFIX = os.environ.get("STRAY_PREFIX") or "bench-20261115-"
ACCOUNTS = os.environ.get("STRAY_ACCOUNTS") or os.path.join(OUT, "extra-accounts.tsv")


def stray_dirs(names, base, repo_m, cell=""):
    """Project dirs under harness/out that belong to no bench repo (out/repos/wt/..., out/worktrees/...): base-*, not the
    run's own, no 'bench-' after base. Found locations: out/repos/wt (x-s4-sk-1), out/worktrees (x-s5-sk-2).
    Also out/repos/bench-wt-<cell>-* (a-s2a-sk-1, advisor phase): taken only for the same cell id."""
    own = "-repos-bench-wt-" + cell + "-"
    return [d for d in names if d.startswith(base + "-") and not (d == repo_m or d.startswith(repo_m + "-"))
            and ("bench-" not in d[len(base):] or (cell and d[len(base):].startswith(own)))]


def cell_id(repo_name):
    """bench-20261116-a-s2a-sk-1 -> s2a-sk-1"""
    return repo_name.split("-", 3)[3]


def accounts():
    acc = {}
    if os.path.exists(ACCOUNTS):
        for line in open(ACCOUNTS, encoding="utf-8"):
            f = line.rstrip("\n").split("\t")
            if len(f) >= 3:
                acc[f[0]] = f[2]
    return acc


def done():
    if not os.path.exists(TSV):
        return set()
    return {l.split("\t")[0] for l in open(TSV, encoding="utf-8").read().splitlines()[1:]}


def process(row, account):
    run, repo_name = row["run_name"], row["repo_name"]
    root = ROOTS[account]
    repo = os.path.join(OUT, "repos", repo_name)
    repo_m, base = hlib.mangle(repo), hlib.mangle(OUT)
    start = datetime.strptime(row["started_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
    end = start + float(row.get("seconds") or 0) + 120
    tmp = os.path.join(OUT, "koreksi-%s-projects" % repo_name)
    found = 0
    for d in stray_dirs(sorted(os.listdir(root)), base, repo_m, cell_id(repo_name)):
        for f in hlib.jsonl_files(os.path.join(root, d)):
            if start - 60 <= os.path.getmtime(f) <= end:
                dest = os.path.join(tmp, repo_m + "-" + d[len(base) + 1:], os.path.relpath(f, os.path.join(root, d)))
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                shutil.copy2(f, dest)
                found += 1
    if not found:
        return [run, account, "0", "", "", "", ""]
    for x in os.listdir(root):   # the run's own orchestrator and role dirs, so the recount is complete
        if x == repo_m or x.startswith(repo_m + "-"):
            shutil.copytree(os.path.join(root, x), os.path.join(tmp, x), dirs_exist_ok=True)
    env = dict(os.environ, CLAUDE_PROJECTS_ROOT=tmp)
    native = os.path.normpath(repo)   # py on Windows already gives a Windows path; no cygpath in PowerShell
    stream = os.path.join(OUT, run + ".jsonl")
    mc = subprocess.run([sys.executable, "-I", os.path.join(H, "models_check.py"), stream, native,
                         row.get("orch_model") or row["model"], row.get("roles_model") or "any"],
                        capture_output=True, text=True, env=env).stdout
    cost = subprocess.run([sys.executable, "-I", os.path.join(H, "cost.py"), "claude", "--stream", stream, "--repo", native],
                          capture_output=True, text=True, env=env).stdout
    open(os.path.join(OUT, run + ".models_check.koreksi.json"), "w", encoding="utf-8").write(mc)
    open(os.path.join(OUT, run + ".cost.koreksi.json"), "w", encoding="utf-8").write(cost)
    m, c = json.loads(mc), json.loads(cost)
    return [run, account, str(found), "%.4f" % (row.get("cost_usd_notional") or 0), "%.4f" % c["cost_usd_notional"],
            str(m.get("role_sessions")), str(m.get("ok"))]


def once():
    acc, seen = accounts(), done()
    rows = [json.loads(l) for l in open(os.path.join(OUT, "results.jsonl"), encoding="utf-8") if l.strip()] \
        if os.path.exists(os.path.join(OUT, "results.jsonl")) else []
    for row in rows:
        if not row["repo_name"].startswith(PREFIX) or row["run_name"] in seen:
            continue
        if row["run_name"] not in acc:   # the lane tags the run right after run_cell returns; try again next round
            continue
        line = process(row, acc[row["run_name"]])
        if not os.path.exists(TSV):
            open(TSV, "w", encoding="utf-8").write(
                "run\taccount\tstray_files\tcost_recorded\tcost_corrected\trole_sessions_corrected\tmodels_ok\n")
        open(TSV, "a", encoding="utf-8").write("\t".join(line) + "\n")
        print("\t".join(line), flush=True)


def self_test():
    base, m = "C--x-out", "C--x-out-repos-bench-20261115-x-s4-sk-1"
    names = [m, m + "-wt-admin-BE-2", base + "-repos-wt-BE-1", base + "-repos-wt-BE-1-tests",
             base + "-repos-bench-20261115-x-s2-sk-1", base + "-worktrees-mobile-BE-3", "C--other"]
    assert stray_dirs(names, base, m) == [base + "-repos-wt-BE-1", base + "-repos-wt-BE-1-tests",
                                          base + "-worktrees-mobile-BE-3"], stray_dirs(names, base, m)
    m2 = base + "-repos-bench-20261116-a-s2a-sk-1"
    wt = [base + "-repos-bench-wt-s2a-sk-1-BE-1-impl", base + "-repos-bench-wt-s2a-sk-10-BE-1-impl",
          base + "-repos-bench-wt-s5a-sk-1-BE-1-tests", base + "-repos-bench-20261116-a-s2a-lw-1"]
    assert cell_id("bench-20261116-a-s2a-sk-1") == "s2a-sk-1"
    assert stray_dirs(wt, base, m2, "s2a-sk-1") == wt[:1], stray_dirs(wt, base, m2, "s2a-sk-1")
    print("self-test OK")


if __name__ == "__main__":
    cmd = sys.argv[1:2] or ["once"]
    if cmd == ["--self-test"]:
        self_test()
    elif cmd == ["watch"]:
        while True:
            once()
            time.sleep(60)
    else:
        once()
