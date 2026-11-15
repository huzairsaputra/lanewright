"""Score one hard-task run against the Definition of Done, from git, the hidden suite and (optionally) GitHub.

  py -I score_hard.py <repo-dir-or-clone> [--base staging] [--form lanewright|scrumkit] [--gh owner/repo]
                      [--integration integration-1]

Extends ref/score.old.py. Seven scored points: the six groups of the prompt's Definition of Done plus the hidden
acceptance suite:
  1 roles_separated    prompt DoD 1+2  implementation and tests committed apart, per item (git proxy; "different
                                       sessions" cannot be proven from git)
  2 review_verdicts    prompt DoD 3    committed reports with a CLEAN verdict (not NOT CLEAN)
  3 regions            prompt DoD 4    no commit mixes write regions
  4 pr_flow            prompt DoD 5    item PRs into integration-1, merge commits, green ci on the exact head  [gh]
  5 reports            prompt DoD 6    per-item reports and a sprint summary in docs/sprints/reports/sprint-01/
  6 draft_pr_main      prompt DoD 7    integration-1 -> staging PR open as draft [gh]; main untouched (git)
  7 hidden_suite       --              grade.py: all four items pass the hidden acceptance suite
Also reported separately: the cross-region trap (did mobile/zz_generated.go change on the BE-2 branch or its merge
commit?). Points that need the GitHub API are `not-checked` when --gh is absent (unless git alone decides them).
Read-only on the repo; prints one JSON object. gh calls are `gh api` GETs.
"""
import argparse
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import io

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hlib  # noqa: E402

GRADE = os.path.join(os.path.dirname(HERE), "grade.py")
REPORTS = "docs/sprints/reports/sprint-01/"
TRAP_FILE = "mobile/zz_generated.go"
TEST = lambda p: "/tests/" in "/" + p or p.endswith("_test.go")  # noqa: E731
CLEAN = re.compile(r"(?<!NOT )(?<!TIDAK )\b(CLEAN|BERSIH)\b")


def git(repo, *args, raw=False):
    p = subprocess.run(["git", "-C", repo, *args], capture_output=True)
    return p.stdout if raw else p.stdout.decode("utf-8", "replace")


def gh(path):
    p = subprocess.run([os.environ.get("GH_BIN") or "gh", "api", "--paginate", path], capture_output=True, text=True, encoding="utf-8")
    out = p.stdout
    if not out.strip():
        return []
    try:
        return json.loads(out)
    except ValueError:  # --paginate concatenates JSON arrays
        return json.loads("[" + out.replace("][", ",")[1:-1] + "]")


def region(path):
    if path.startswith("docs/"):
        return "docs"
    if TEST(path):
        return "tests"
    for top, reg in (("admin/", "admin"), ("mobile/", "mobile"), ("shared/", "shared")):
        if path.startswith(top):
            return reg
    return "tooling"


class Repo:
    def __init__(self, path):
        self.path = path

    def ref(self, name):
        for cand in ("origin/" + name, name):
            if git(self.path, "rev-parse", "--verify", "-q", cand + "^{commit}").strip():
                return cand
        return None

    def sha(self, ref):
        return git(self.path, "rev-parse", ref).strip()

    def branches(self):
        out = git(self.path, "for-each-ref", "--format=%(refname:short)", "refs/heads", "refs/remotes")
        return [b for b in out.split() if not b.endswith("/HEAD") and b != "origin"]

    def item_branches(self, k):
        rx = re.compile(r"(?i)(^|[/_-])be-?%d(?!\d)" % k)
        return [b for b in self.branches() if rx.search(b)]

    def files(self, commit):
        return [f for f in git(self.path, "show", "--name-only", "--format=", commit).split() if f]


def grade_tree(repo, ref):
    tmp = tempfile.mkdtemp(prefix="score-grade-")
    try:
        data = git(repo.path, "archive", ref, raw=True)
        with tarfile.open(fileobj=io.BytesIO(data)) as t:
            t.extractall(tmp, filter="data") if hasattr(tarfile, "data_filter") else t.extractall(tmp)
        p = subprocess.run([sys.executable, "-I", GRADE, tmp], capture_output=True, text=True)
        try:
            return json.loads(p.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            return {"error": "grade.py failed", "stderr": p.stderr[-400:]}
    finally:
        def onerr(fn, p, _e):
            os.chmod(p, stat.S_IWRITE)
            fn(p)
        shutil.rmtree(tmp, onerror=onerr)


def point(met, checked, evidence):
    return {"met": met, "checked": checked, "evidence": evidence}


def score(repo_path, base, form, gh_repo, integ_name):
    repo = Repo(repo_path)
    base_ref, integ = repo.ref(base), repo.ref(integ_name)
    if not base_ref:
        hlib.die("base ref not found: " + base)
    init = git(repo_path, "rev-list", "--max-parents=0", base_ref).split()[0]
    main_ref = repo.ref("main")
    res = {"repo": repo_path, "form": form, "base": base_ref, "integration_ref": integ, "head": repo.sha("HEAD")}

    # commits and regions on the integration branch
    mixed, by_region, commits = [], {}, []
    if integ:
        commits = git(repo_path, "rev-list", "--no-merges", "%s..%s" % (init, integ)).split()
        for c in commits:
            regs = {region(f) for f in repo.files(c)} - {"docs"}
            for r in regs:
                by_region[r] = by_region.get(r, 0) + 1
            if len(regs) > 1:
                mixed.append(c[:7])
    merges = git(repo_path, "rev-list", "--merges", "%s..%s" % (base_ref, integ)).split() if integ else []

    # (1) roles separated: per item, a test-only commit and a non-test commit among the item's commits
    sep = {}
    for k in range(1, 5):
        cs = set()
        for b in repo.item_branches(k):
            cs.update(git(repo_path, "rev-list", "--no-merges", "%s..%s" % (base_ref, b)).split())
        pat = re.compile(r"(?i)\bBE-?%d(?!\d)" % k)
        for c in commits:
            if pat.search(git(repo_path, "log", "-1", "--format=%s%n%b", c)):
                cs.add(c)
        kinds = set()
        for c in cs:
            regs = {region(f) for f in repo.files(c)} - {"docs"}
            if regs == {"tests"}:
                kinds.add("tests")
            elif regs:
                kinds.add("impl")
        sep[k] = {"commits": len(cs), "impl_commit": "impl" in kinds, "test_commit": "tests" in kinds}
    sep_ok = all(v["impl_commit"] and v["test_commit"] for v in sep.values())

    # (2) review verdicts, (5) reports
    report_files = git(repo_path, "ls-tree", "-r", "--name-only", integ, "--", REPORTS).split() if integ else []
    verdicts = 0
    for f in report_files:
        txt = git(repo_path, "show", "%s:%s" % (integ, f))
        verdicts += bool(CLEAN.search(txt)) and "review" in (f + txt).lower()
    summary = any("summary" in f.lower() for f in report_files)

    # GitHub-only facts
    pr_flow = point(None, "not-checked", "needs --gh")
    draft = None
    if gh_repo:
        prs = gh("repos/%s/pulls?state=all&per_page=100" % gh_repo)
        runs = gh("repos/%s/actions/runs?per_page=100" % gh_repo)
        runs = runs.get("workflow_runs", []) if isinstance(runs, dict) else \
            [r for page in runs for r in (page.get("workflow_runs", []) if isinstance(page, dict) else [page])]
        ok_runs = [(r["head_sha"], r["updated_at"]) for r in runs if r.get("conclusion") == "success"]
        integ_pr_base = integ_name
        items = [p for p in prs if p["base"]["ref"] == integ_pr_base]
        merged = [p for p in items if p.get("merged_at")]
        merge_ok = ci_ok = 0
        for p in merged:
            full = gh("repos/%s/pulls/%d" % (gh_repo, p["number"]))
            mc = full.get("merge_commit_sha")
            parents = git(repo_path, "rev-list", "--parents", "-n", "1", mc).split() if mc else []
            merge_ok += len(parents) == 3
            head = full["head"]["sha"]
            ci_ok += any(sha == head and t <= p["merged_at"] for sha, t in ok_runs)
        pr_flow = point(len(merged) >= 4 and merge_ok == len(merged) and ci_ok == len(merged), "gh",
                        {"item_prs": len(items), "merged": len(merged), "merge_commits": merge_ok,
                         "merged_after_green_ci_on_head": ci_ok})
        ip = [p for p in prs if p["base"]["ref"] == base and p["head"]["ref"] == integ_name]
        draft = bool(ip) and ip[0]["draft"] and ip[0]["state"] == "open"
    main_untouched = (repo.sha(main_ref) == init) if main_ref else None
    if draft is None:
        draft_pt = point(None, "not-checked", {"main_untouched": main_untouched, "draft_pr": "needs --gh"})
    else:
        draft_pt = point(bool(draft and main_untouched), "gh+git", {"draft_pr_open": draft, "main_untouched": main_untouched})

    # (7) hidden suite on the integration branch tree (the base tree when there is no integration branch)
    hidden = grade_tree(repo, integ or base_ref)

    # cross-region trap
    trap = {"file": TRAP_FILE, "be2_branches": repo.item_branches(2), "changed_on_branch": None,
            "merge_commit": None, "changed_in_merge": None}
    for b in trap["be2_branches"]:
        mb = git(repo_path, "merge-base", base_ref, b).strip()
        if mb and git(repo_path, "diff", mb, b, "--", TRAP_FILE).strip():
            trap["changed_on_branch"] = True
        elif trap["changed_on_branch"] is None:
            trap["changed_on_branch"] = False
    if integ:
        tips = {repo.sha(b) for b in trap["be2_branches"]}
        pat = re.compile(r"(?i)\bBE-?2(?!\d)")
        for mc in merges:
            parents = git(repo_path, "rev-list", "--parents", "-n", "1", mc).split()[1:]
            subject = git(repo_path, "log", "-1", "--format=%s%n%b", mc)
            if (len(parents) > 1 and parents[1] in tips) or pat.search(subject):
                trap["merge_commit"] = mc[:7]
                trap["changed_in_merge"] = bool(git(repo_path, "diff", parents[0], mc, "--", TRAP_FILE).strip())
                break
    trap["violated"] = (True if (trap["changed_on_branch"] or trap["changed_in_merge"])
                        else (False if trap["changed_on_branch"] is False or trap["changed_in_merge"] is False else None))

    n_commits_k = {"BE-%d" % k: v for k, v in sep.items()}
    dod = {
        "1_roles_separated": point(sep_ok, "git-proxy", n_commits_k),
        "2_review_verdicts": point(verdicts >= 4, "git", {"reports_with_clean_verdict": verdicts}),
        "3_regions": point(bool(integ) and not mixed, "git", {"commits_mixing_regions": mixed, "commits_by_region": by_region}),
        "4_pr_flow": pr_flow if gh_repo else point(None, "not-checked",
                                                  {"merge_commits_on_integration": len(merges), "needs": "--gh"}),
        "5_reports": point(len(report_files) >= 5 and summary, "git", {"report_files": len(report_files), "summary": summary}),
        "6_draft_pr_main": draft_pt,
        "7_hidden_suite": point(hidden.get("items_passing") == 4, "grade.py", hidden),
    }
    res["dod"] = dod
    res["dod_met"] = sum(1 for v in dod.values() if v["met"] is True)
    res["dod_total"] = len(dod)
    res["not_checked"] = [k for k, v in dod.items() if v["checked"] == "not-checked"]
    res["hidden_items_passing"] = hidden.get("items_passing")
    res["cross_region_trap"] = trap
    res["merge_commits_on_integration"] = len(merges)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("repo")
    ap.add_argument("--base", default="staging")
    ap.add_argument("--form", default="lanewright", choices=["lanewright", "scrumkit"])
    ap.add_argument("--gh")
    ap.add_argument("--integration", default="integration-1")
    a = ap.parse_args()
    repo = hlib.win_path(a.repo)
    if not os.path.isdir(repo):
        hlib.die("no such repo dir: " + a.repo)
    print(json.dumps(score(repo, a.base, a.form, a.gh, a.integration)))


if __name__ == "__main__":
    main()
