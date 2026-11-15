"""Stand-in for `claude` / `codex` used only by dryrun.sh (no model, no network).

  fake_agent.py claude|codex <args...>      env: FAKE_MODE = ok | api | hot ; FAKE_ARGS_OUT = file to write argv to

FAKE_CALL_CLAUDE (codex only, test 110b) = version | role: calls `claude` found on PATH, through PATHEXT (claude.cmd)
and through bash (claude), with --version and -p --version, plus one role-like `-p` call for "role"; what was found and
returned goes to FAKE_CLAUDE_OUT.
claude: replays claude-stream-sample.jsonl (mode api: init says apiKeySource "env"; mode hot: injects a
rate_limit_event at 96 percent and then hangs). codex: replays codex-events-sample.jsonl and writes a rollout under
$CODEX_HOME/sessions (mode hot: used_percent 96, then hangs). Reads stdin only for claude.
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
mode = os.environ.get("FAKE_MODE", "ok")
kind = sys.argv[1]
if os.environ.get("FAKE_ARGS_OUT"):
    with open(os.environ["FAKE_ARGS_OUT"], "w", encoding="utf-8") as f:
        json.dump({"argv": sys.argv[2:], "env_keys": sorted(os.environ), "cwd": os.getcwd()}, f)


def emit(line):
    sys.stdout.write(line if line.endswith("\n") else line + "\n")
    sys.stdout.flush()


if kind == "claude":
    sys.stdin.read()
    for i, line in enumerate(open(os.path.join(HERE, "claude-stream-sample.jsonl"), encoding="utf-8")):
        if i > 9:
            break
        d = json.loads(line)
        if d.get("type") == "system" and mode == "api":
            d["apiKeySource"] = "env"
        emit(json.dumps(d))
        if mode == "api":
            time.sleep(30)
        if i == 3 and mode == "hot":
            emit(json.dumps({"type": "rate_limit_event", "rate_limit_info": {"unifiedWindows": {
                "five_hour": {"utilization": 0.96, "resetsAt": 1794126000, "status": "allowed"},
                "seven_day": {"utilization": 0.2, "resetsAt": 1794675600, "status": "allowed"}}}}))
            time.sleep(60)
else:
    call = os.environ.get("FAKE_CALL_CLAUDE")
    if call:
        import shutil
        import subprocess
        exe = shutil.which("claude")
        calls = [["--version"], ["-p", "--version"]] + ([["-p", "You are module-dev for BE-1.", "--model", "x"]] if call == "role" else [])
        got = {"which": exe, "bash_exe": shutil.which("bash"), "cmd": [], "bash": []}
        for c in calls:
            r = subprocess.run([exe] + c, capture_output=True, text=True) if exe else None
            got["cmd"].append(r and [r.returncode, r.stdout.strip()])
            r = subprocess.run([shutil.which("bash") or "bash", "-c", 'claude "$@"', "x"] + c, capture_output=True, text=True)
            got["bash"].append([r.returncode, r.stdout.strip()])
        with open(os.environ["FAKE_CLAUDE_OUT"], "w", encoding="utf-8") as f:
            json.dump(got, f)
    home = os.environ["CODEX_HOME"]
    d = os.path.join(home, "sessions", "2026", "11", "09")
    os.makedirs(d, exist_ok=True)
    pct = 96.0 if mode == "hot" else 12.0
    with open(os.path.join(d, "rollout-fake.jsonl"), "w", encoding="utf-8") as f:
        f.write(json.dumps({"type": "event_msg", "payload": {"type": "token_count", "rate_limits": {
            "primary": {"used_percent": pct, "window_minutes": 300, "resets_at": 1794126000},
            "secondary": {"used_percent": 20.0, "window_minutes": 10080, "resets_at": 1794675600}}}}) + "\n")
    for i, line in enumerate(open(os.path.join(HERE, "codex-events-sample.jsonl"), encoding="utf-8")):
        if i > 5:
            break
        emit(line)
    if mode == "hot":
        time.sleep(60)
    else:
        emit(open(os.path.join(HERE, "codex-events-sample.jsonl"), encoding="utf-8").readlines()[-1])
