"""Gate before starting a dispatch.

  py -I gate.py <profile> <est_5h_pct> <est_7d_pct> [--from stream.jsonl | --current P5,P7[,RESET5,RESET7]]

Estimates are percent of each window (0..100). The current utilization comes from `--from` (last
rate_limit_event of a stream), `--current` (percent values, optional resetsAt epochs), or, by default, one
`quota.py claude --probe` call. Prints `GO`, or `WAIT <epoch>` where <epoch> is the resetsAt (epoch seconds)
to sleep until (the latest reset among the full windows). Exit code 0 for GO, 3 for WAIT.
Profiles live in limits.json: `afk` (no start when 5h >= 80 or 7d >= 70) and `run` (5h+est <= 90 and 7d+est <= 95).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hlib  # noqa: E402
import quota  # noqa: E402


def current(args):
    """-> (p5, p7, reset5, reset7) in percent / epoch seconds."""
    if args and args[0] == "--current":
        v = args[1].split(",")
        p5, p7 = float(v[0]), float(v[1])
        return p5, p7, (int(v[2]) if len(v) > 2 else None), (int(v[3]) if len(v) > 3 else None)
    if args and args[0] == "--from":
        w = hlib.claude_last_windows(args[1])
    else:
        w, _key = quota.claude_probe()
    if not w or not w[0] or not w[1]:
        hlib.die("no utilization information available; cannot decide (treat as WAIT)", 4)
    return w[0]["utilization"] * 100, w[1]["utilization"] * 100, w[0].get("resetsAt"), w[1].get("resetsAt")


def decide(profile, est5, est7, p5, p7, r5, r7):
    """-> ('GO', None) or ('WAIT', epoch_or_None)."""
    lim = hlib.load_json("limits.json")["profiles"][profile]
    if profile == "afk":
        full5, full7 = p5 >= lim["no_start_if_five_hour_gte"], p7 >= lim["no_start_if_seven_day_gte"]
    else:
        cap5, cap7, fresh = lim["start_if_five_hour_plus_est_lte"], lim["start_if_seven_day_plus_est_lte"], lim.get("fresh_window_max_pct", 10)
        # an estimate above the cap can never fit in one window: start only in a fresh window, else wait for the reset
        full5 = (p5 > fresh) if est5 > cap5 else (p5 + est5 > cap5)
        full7 = (p7 > fresh) if est7 > cap7 else (p7 + est7 > cap7)
    if not (full5 or full7):
        return "GO", None
    resets = [r for full, r in ((full5, r5), (full7, r7)) if full and r]
    return "WAIT", (max(resets) if resets else None)


def main(argv):
    if len(argv) < 3:
        hlib.die(__doc__)
    profile = argv[0]
    if profile not in hlib.load_json("limits.json")["profiles"]:
        hlib.die("unknown profile: " + profile)
    est5, est7 = float(argv[1]), float(argv[2])
    p5, p7, r5, r7 = current(argv[3:])
    verdict, epoch = decide(profile, est5, est7, p5, p7, r5, r7)
    print("GO" if verdict == "GO" else "WAIT %s" % (epoch if epoch else "unknown"))
    print(json.dumps({"profile": profile, "now_5h": p5, "now_7d": p7, "est_5h": est5, "est_7d": est7}), file=sys.stderr)
    sys.exit(0 if verdict == "GO" else 3)


if __name__ == "__main__":
    main(sys.argv[1:])
