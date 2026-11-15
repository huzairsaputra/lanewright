"""Shared helpers for the harness (stdlib only). Imported by sibling scripts via an explicit sys.path entry."""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("HARNESS_OUT") or os.path.join(HERE, "out")
PLUGINS = os.environ.get("HARNESS_PLUGINS") or os.path.join(HERE, "plugins")

# Variables removed from the environment of every Claude process we start (so a nested session is not
# mistaken for a child of the interactive one, and no API key can leak in).
CLAUDE_UNSET = [
    "ANTHROPIC_API_KEY", "CLAUDE_CODE_CHILD_SESSION", "CLAUDE_CODE_MESSAGING_SOCKET", "CLAUDE_CODE_MESSAGING_TOKEN",
    "CLAUDE_CODE_ENTRYPOINT", "CLAUDECODE", "CLAUDE_CODE_SESSION_ID", "CLAUDE_CODE_EXECPATH",
    "CLAUDE_AGENT_SDK_VERSION", "CLAUDE_CODE_SESSION_ATTENDED", "CLAUDE_CODE_EMIT_STARTUP_TIMING",
    "CLAUDE_CODE_ENABLE_SDK_FILE_CHECKPOINTING", "CLAUDE_CODE_ENABLE_TASKS", "CLAUDE_CODE_QUESTION_PREVIEW_FORMAT",
    "CLAUDE_CODE_STARTUP_FAILURE_RESULTS", "CLAUDE_PID",
]


def load_json(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return json.load(f)


def claude_env():
    env = {k: v for k, v in os.environ.items() if k not in CLAUDE_UNSET}  # public-scan: allow
    env["CLAUDE_CODE_DISABLE_CLAUDE_MDS"] = "1"
    env["CLAUDE_CODE_EFFORT_LEVEL"] = "medium"
    return env


def claude_base_args(model, extra=()):
    return ["claude", "-p", "--setting-sources", "project", "--strict-mcp-config", "--permission-mode", "auto",
            "--model", model, "--effort", "medium", "--output-format", "stream-json", "--verbose", *extra]


def win_path(p):
    """Normalise an MSYS path (/c/foo) to a native absolute path; leave native paths alone."""
    m = re.match(r"^/([a-zA-Z])/(.*)$", p)
    if m and os.name == "nt":
        p = m.group(1).upper() + ":/" + m.group(2)
    return os.path.abspath(p)


def mangle(path):
    """Claude Code's project directory name for a working directory."""
    return re.sub(r"[^A-Za-z0-9]", "-", win_path(path))


def projects_root():
    return os.environ.get("CLAUDE_PROJECTS_ROOT") or os.path.join(os.path.expanduser("~"), ".claude", "projects")


def project_dirs(repo):
    """Project directories of a repo and its worktrees: same mangled name, or that name plus '-...'. Also sibling
    worktrees <parent>/bench-wt-<cell>-* for repo bench-<date>-<stage>-<cell> (scrum-kit roles, advisor A2)."""
    root, m = projects_root(), mangle(repo)
    if not os.path.isdir(root):
        return []
    parts = os.path.basename(win_path(repo)).split("-", 3)
    wt = mangle(os.path.join(os.path.dirname(win_path(repo)), "bench-wt-" + parts[3])) + "-" \
        if len(parts) == 4 and parts[0] == "bench" else None
    return sorted(os.path.join(root, d) for d in os.listdir(root)
                  if d == m or d.startswith(m + "-") or (wt and d.startswith(wt)))


def jsonl_files(directory):
    for base, _dirs, files in os.walk(directory):
        for fn in files:
            if fn.endswith(".jsonl"):
                yield os.path.join(base, fn)


def read_jsonl(path):
    with open(path, encoding="utf-8", errors="replace") as f:  # public-scan: allow
        for line in f:
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                yield json.loads(line)
            except ValueError:
                continue


def claude_windows(ev):
    """(five_hour, seven_day) dicts {utilization, resetsAt, status} from a rate_limit_event, else None."""
    if ev.get("type") != "rate_limit_event":
        return None
    w = (ev.get("rate_limit_info") or {}).get("unifiedWindows") or {}
    if not w:
        return None
    return w.get("five_hour"), w.get("seven_day")


def claude_last_windows(path):
    last = None
    for ev in read_jsonl(path):
        w = claude_windows(ev)
        if w and (w[0] or w[1]):
            last = w
    return last


def fmt_windows(w, source):
    f, s = (w or (None, None))

    def one(x):
        if not x:
            return None
        u = x.get("utilization")
        return {"utilization": u, "pct": None if u is None else round(u * 100, 2), "resetsAt": x.get("resetsAt"),
                "status": x.get("status")}
    return {"source": source, "five_hour": one(f), "seven_day": one(s)}


def codex_rollouts(home):
    out = []
    for base, _d, files in os.walk(os.path.join(home, "sessions")):
        out += [os.path.join(base, f) for f in files if f.startswith("rollout-") and f.endswith(".jsonl")]
    return sorted(out, key=os.path.getmtime)


def codex_last_limits(rollout):
    """(primary, secondary) dicts {used_percent, window_minutes, resets_at} from the last rate_limits line."""
    last = None
    for ev in read_jsonl(rollout):
        p = ev.get("payload")
        rl = p.get("rate_limits") if isinstance(p, dict) else None
        if rl and (rl.get("primary") or rl.get("secondary")):
            last = (rl.get("primary"), rl.get("secondary"))
    return last


def git_head(repo):
    try:
        return subprocess.run(["git", "-C", repo, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    except OSError:
        return ""


def die(msg, code=2):
    print(msg, file=sys.stderr)
    sys.exit(code)
