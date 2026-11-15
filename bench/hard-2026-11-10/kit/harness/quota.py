"""Read subscription-window utilization.

  py -I quota.py claude --from <stream.jsonl>     last five_hour / seven_day utilization of a Claude stream
  py -I quota.py claude --probe                   ONE tiny `claude -p` Haiku call (prompt "ok"), about $0.002
  py -I quota.py codex --home <CODEX_HOME>        newest rollout under <CODEX_HOME>/sessions

Prints one JSON object. Claude: utilization is a 0..1 fraction (`pct` is percent). Codex: used_percent.
Exit 1 when no limit information was found.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hlib  # noqa: E402

PROBE_MODEL = "claude-haiku-5-5"


def claude_probe():
    """One tiny Haiku call with the same environment as the runner; returns (windows, api_key_source)."""
    exe = shutil.which("claude")
    if not exe:
        hlib.die("claude not found on PATH")
    cwd = tempfile.mkdtemp(prefix="quota-probe-")
    try:
        p = subprocess.run(hlib.claude_base_args(PROBE_MODEL), executable=exe, input="ok", cwd=cwd,
                           env=hlib.claude_env(), capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=180)
    finally:
        shutil.rmtree(cwd, ignore_errors=True)
    last, key = None, None
    for line in p.stdout.splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if ev.get("type") == "system" and ev.get("subtype") == "init":  # public-scan: allow
            key = ev.get("apiKeySource")
        w = hlib.claude_windows(ev)
        if w and (w[0] or w[1]):
            last = w
    return last, key


def codex_windows(home):
    rolls = hlib.codex_rollouts(home)
    for r in reversed(rolls):
        lim = hlib.codex_last_limits(r)
        if lim:
            def one(x):
                return None if not x else {"used_percent": x.get("used_percent"), "window_minutes": x.get("window_minutes"),
                                           "resets_at": x.get("resets_at")}
            return {"source": os.path.basename(r), "five_hour": one(lim[0]), "seven_day": one(lim[1])}
    return None


def main(argv):
    if len(argv) < 2 or argv[0] not in ("claude", "codex"):
        hlib.die(__doc__)
    kind, rest = argv[0], argv[1:]
    if kind == "claude" and rest[0] == "--from" and len(rest) == 2:
        w = hlib.claude_last_windows(rest[1])
        res = hlib.fmt_windows(w, "stream:" + os.path.basename(rest[1])) if w else None
    elif kind == "claude" and rest[0] == "--probe":
        w, key = claude_probe()
        res = hlib.fmt_windows(w, "probe") if w else None
        if res:
            res["apiKeySource"] = key
    elif kind == "codex" and rest[0] == "--home" and len(rest) == 2:
        res = codex_windows(rest[1])
    else:
        hlib.die(__doc__)
    if not res:
        print(json.dumps({"error": "no limit information found"}))
        sys.exit(1)
    print(json.dumps(res))


if __name__ == "__main__":
    main(sys.argv[1:])
