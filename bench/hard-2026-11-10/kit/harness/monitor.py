"""Run one agent process, tee its event stream to a file, and enforce the run limits live.

  py -I monitor.py --kind claude|codex --out FILE --summary FILE --kill-at PCT --timeout-min N
                   [--stdin FILE] [--append-prompt FILE] [--cwd DIR] [--codex-home DIR] -- <command...>

* claude: environment is hlib.claude_env() (unset list, no CLAUDE.md, effort medium). The first system/init event's
  apiKeySource must be "none"; anything else kills the process tree (status ABORT-API). A rate_limit_event with
  five_hour or seven_day utilization >= --kill-at percent kills the tree (status terputus-batas).
* codex: CODEX_HOME is polled every few seconds; the newest rollout's last rate_limits used_percent >= --kill-at on
  either window kills the tree (terputus-batas). The prompt (--append-prompt) is passed as the last ARGUMENT and
  stdin is /dev/null (codex exec hangs on an open stdin).
* wall-clock timeout kills the tree (status timeout).

A non-ok status is also appended to the event file as {"type":"harness_status","status":...}. The summary file
holds status, exit code, seconds, apiKeySource, model and the last limit readings.
Nothing is written except --out, --out + ".stderr" and --summary.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hlib  # noqa: E402


def kill_tree(proc):
    if proc.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
    else:
        import signal
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except OSError:
            proc.kill()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kind", required=True, choices=["claude", "codex"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--summary", required=True)
    ap.add_argument("--kill-at", type=float, required=True)
    ap.add_argument("--timeout-min", type=float, required=True)
    ap.add_argument("--stdin")
    ap.add_argument("--append-prompt")
    ap.add_argument("--cwd")
    ap.add_argument("--codex-home")
    ap.add_argument("--poll-sec", type=float, default=5.0)
    ap.add_argument("cmd", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    cmd = a.cmd[1:] if a.cmd and a.cmd[0] == "--" else a.cmd
    if not cmd:
        hlib.die("no command given")
    if a.append_prompt:
        with open(a.append_prompt, encoding="utf-8") as f:
            cmd = cmd + [f.read()]
    exe = shutil.which(cmd[0])
    if not exe:
        hlib.die("not found on PATH: " + cmd[0])
    if os.name == "nt" and exe.lower().endswith((".cmd", ".bat")):
        # An npm .cmd shim runs through cmd.exe, which truncates a multi-line argument (the codex prompt).
        # Run the shim's node script directly when it can be found; otherwise keep the shim and say so.
        js = os.path.join(os.path.dirname(exe), "node_modules", "@openai", cmd[0], "bin", cmd[0] + ".js")
        node = shutil.which("node")
        if os.path.isfile(js) and node:
            exe, cmd = node, [cmd[0], js] + cmd[1:]
        elif a.append_prompt:
            print("warning: %s is a .cmd shim; a multi-line prompt argument may be truncated" % exe, file=sys.stderr)
    env = hlib.claude_env() if a.kind == "claude" else dict(os.environ)
    if a.kind == "codex":
        if not a.codex_home:
            hlib.die("--codex-home required for codex")
        env["CODEX_HOME"] = hlib.win_path(a.codex_home)
    stdin = open(a.stdin, "rb") if a.stdin else subprocess.DEVNULL
    err = open(a.out + ".stderr", "wb")
    state = {"status": "ok", "api_key_source": None, "model": None, "last": None}
    t0 = time.time()
    kw = {"start_new_session": True} if os.name != "nt" else {}
    proc = subprocess.Popen([exe] + cmd[1:], cwd=a.cwd, env=env, stdin=stdin, stdout=subprocess.PIPE, stderr=err, **kw)

    def stop(status):
        if state["status"] == "ok":
            state["status"] = status
        kill_tree(proc)

    timer = threading.Timer(a.timeout_min * 60, stop, args=("timeout",))
    timer.daemon = True
    timer.start()
    done = threading.Event()

    def poll_codex():
        seen = None
        while not done.wait(a.poll_sec):
            for r in reversed(hlib.codex_rollouts(a.codex_home)):
                lim = hlib.codex_last_limits(r)
                if lim:
                    seen = lim
                    state["last"] = lim
                    break
            if seen and any(x and x.get("used_percent") is not None and x["used_percent"] >= a.kill_at for x in seen):
                stop("terputus-batas")
                return

    if a.kind == "codex":
        threading.Thread(target=poll_codex, daemon=True).start()

    with open(a.out, "wb") as out:
        for raw in proc.stdout:
            out.write(raw)
            out.flush()
            if a.kind != "claude":
                continue
            try:
                ev = json.loads(raw.decode("utf-8", "replace"))
            except ValueError:
                continue
            if ev.get("type") == "system" and ev.get("subtype") == "init":  # public-scan: allow
                state["api_key_source"] = ev.get("apiKeySource")
                state["model"] = ev.get("model")
                if ev.get("apiKeySource") != "none":
                    stop("ABORT-API")
            w = hlib.claude_windows(ev)
            if w and (w[0] or w[1]):
                state["last"] = w
                if any(x and x.get("utilization") is not None and x["utilization"] * 100 >= a.kill_at for x in w):
                    stop("terputus-batas")
    code = proc.wait()
    done.set()
    timer.cancel()
    if a.kind == "codex":  # one last read after the process ended
        for r in reversed(hlib.codex_rollouts(a.codex_home)):
            lim = hlib.codex_last_limits(r)
            if lim:
                state["last"] = lim
                break
    if state["status"] == "ok" and code != 0:
        state["status"] = "error-exit"
    if state["status"] != "ok":
        with open(a.out, "ab") as out:
            out.write((json.dumps({"type": "harness_status", "status": state["status"]}) + "\n").encode())
    err.close()
    if stdin is not subprocess.DEVNULL:
        stdin.close()
    last = state["last"]
    if a.kind == "claude":
        limits = hlib.fmt_windows(last, "stream") if last else None
    else:
        limits = {"five_hour": last[0], "seven_day": last[1]} if last else None
    with open(a.summary, "w", encoding="utf-8") as f:
        json.dump({"status": state["status"], "exit": code, "seconds": round(time.time() - t0, 1),
                   "apiKeySource": state["api_key_source"], "model": state["model"], "limits": limits}, f)
    sys.exit(0)


if __name__ == "__main__":
    main()
