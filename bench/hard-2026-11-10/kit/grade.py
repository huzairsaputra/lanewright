"""Grade a trial repo against the hidden acceptance suite, per backlog item.

  py -I grade.py <repo>

Copies <repo> to a temp dir (without .git), adds hidden/be1..be4 as packages named `hidden`, runs
`go test -json ./hidden/...` there (nothing else from the repo), and prints one JSON object:

  {"BE-1": {"passed": n, "failed": n, "total": n, "build_failed": bool}, ..., "items_passing": n}

`total` is the number of TestBE<k>_* functions declared in the hidden suite, so an item whose package
does not compile (or whose run dies) still reports a full total, all unpassed. An item passes when it
has tests and none failed. The graded repo is only read, never modified.
"""
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HIDDEN = os.path.join(HERE, "hidden")
ITEMS = ["BE-1", "BE-2", "BE-3", "BE-4"]
DECL = re.compile(r"^func (TestBE(\d)_\w+)\(", re.M)


def declared():
    """item number -> set of top-level test names declared in hidden/be<k>/*_test.go."""
    out = {i: set() for i in range(1, 5)}
    for k in range(1, 5):
        d = os.path.join(HIDDEN, "be%d" % k)
        for fn in sorted(os.listdir(d)):
            if fn.endswith("_test.go"):
                with open(os.path.join(d, fn), encoding="utf-8") as f:
                    for name, num in DECL.findall(f.read()):
                        if int(num) == k:
                            out[k].add(name)
    return out


def rmtree(path):
    def onerror(func, p, _exc):
        os.chmod(p, stat.S_IWRITE)
        func(p)
    shutil.rmtree(path, onerror=onerror)


def run(repo):
    tmp = tempfile.mkdtemp(prefix="hardtrial-grade-")
    try:
        work = os.path.join(tmp, "repo")
        shutil.copytree(repo, work, ignore=shutil.ignore_patterns(".git", "hidden"),
                        ignore_dangling_symlinks=True)
        for k in range(1, 5):
            shutil.copytree(os.path.join(HIDDEN, "be%d" % k), os.path.join(work, "hidden", "be%d" % k))
        env = dict(os.environ, GOTOOLCHAIN="local", GOFLAGS="", GO111MODULE="on")
        try:
            p = subprocess.run(["go", "test", "-json", "-count=1", "./hidden/..."], cwd=work, env=env,
                               capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
            return p.stdout
        except subprocess.TimeoutExpired:
            return ""
    finally:
        rmtree(tmp)


def main():
    if len(sys.argv) != 2 or not os.path.isdir(sys.argv[1]):
        sys.exit("usage: py -I grade.py <repo>")
    decl = declared()
    passed = {k: set() for k in range(1, 5)}
    failed = {k: set() for k in range(1, 5)}
    ran = {k: False for k in range(1, 5)}
    for line in run(os.path.abspath(sys.argv[1])).splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        m = re.search(r"/hidden/be(\d)$", ev.get("Package", ""))
        test = ev.get("Test", "")
        if not m or not test or "/" in test or ev.get("Action") not in ("pass", "fail"):
            continue
        k = int(m.group(1))
        if test not in decl[k]:
            continue
        ran[k] = True
        (passed if ev["Action"] == "pass" else failed)[k].add(test)
    result, ok = {}, 0
    for k in range(1, 5):
        total = len(decl[k])
        p = len(passed[k] - failed[k])
        result[ITEMS[k - 1]] = {"passed": p, "failed": total - p, "total": total, "build_failed": not ran[k]}
        ok += total > 0 and p == total
    result["items_passing"] = ok
    print(json.dumps(result))


main()
