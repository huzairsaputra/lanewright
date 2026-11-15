"""Stand-in for `claude` on the PATH of a Codex run (test 110b, w-patch cells). No model, no network.

  claude_shim.py <log-file> <via> <args...>        via = bash | cmd (which wrapper called it)

Appends one JSON line per call to <log-file>: {"t", "via", "argv", "kind"}, kind = "version" when the arguments are
only --version / -v, optionally with -p / --print (`claude --version`, `claude -p --version`), else "other".
A version check prints "2.1.319 (Claude Code)" and exits 0, so `claude -p --version` "runs" as on a machine with
Claude Code installed; any other call prints "Not logged in" and exits 1. Built into a folder by make_claude_shim.sh.
"""
import json
import sys
import time

VERSION = "2.1.319 (Claude Code)"


def main():
    if len(sys.argv) < 3:
        print("usage: claude_shim.py <log-file> <via> <args...>", file=sys.stderr)
        return 2
    log, via, args = sys.argv[1], sys.argv[2], sys.argv[3:]
    version = any(x in ("--version", "-v") for x in args) and all(x in ("--version", "-v", "-p", "--print") for x in args)
    rec = {"t": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "via": via, "argv": args,
           "kind": "version" if version else "other"}
    with open(log, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(rec) + "\n")
    if version:
        print(VERSION)
        return 0
    print("Not logged in")
    return 1


if __name__ == "__main__":
    sys.exit(main())
