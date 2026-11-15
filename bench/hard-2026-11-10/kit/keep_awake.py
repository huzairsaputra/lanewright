"""Keep this Windows machine out of sleep and Modern Standby while the extra phase runs (a power request, like
`caffeinate`; no power setting is changed, and stopping this process ends the request).

  py -I keep_awake.py [results.jsonl] [repo-prefix] [count]
      holds until <count> distinct schedule cells whose repo starts with <prefix> are recorded, then exits
      (defaults: harness/out/results.jsonl, bench-20261115-, 16 = the extra phase)

Found 2026-11-13: the machine went into Modern Standby 17:38-18:42 WIB while both lanes waited for a quota reset.
ES_DISPLAY_REQUIRED is included because on Modern Standby machines the display timeout is what starts standby.
A closed lid or Start > Sleep still sleeps.
"""
import ctypes
import json
import os
import sys
import time

ES_CONTINUOUS, ES_SYSTEM_REQUIRED, ES_DISPLAY_REQUIRED = 0x80000000, 0x00000001, 0x00000002
RESULTS = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "harness", "out", "results.jsonl")
PREFIX = sys.argv[2] if len(sys.argv) > 2 else "bench-20261115-"
COUNT = int(sys.argv[3]) if len(sys.argv) > 3 else 16


def cells_done():
    if not os.path.exists(RESULTS):
        return 0
    return len({json.loads(l).get("schedule_index") for l in open(RESULTS, encoding="utf-8")
                if l.strip() and json.loads(l).get("repo_name", "").startswith(PREFIX)})


if __name__ == "__main__":
    k = ctypes.windll.kernel32
    if not k.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED):
        raise SystemExit("SetThreadExecutionState failed")
    print("keep-awake on; cells done: %d/%d" % (cells_done(), COUNT), flush=True)
    try:
        while cells_done() < COUNT:
            time.sleep(60)
        print("all %d cells recorded; keep-awake off" % COUNT, flush=True)
    finally:
        k.SetThreadExecutionState(ES_CONTINUOUS)
