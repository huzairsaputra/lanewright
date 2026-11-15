"""Append one TSV line to out/runs.tsv.

  py -I report.py --kind claude|codex --name N --model M --start EPOCH --summary FILE --before FILE|- --repo DIR [--tsv FILE]

Columns: name, model, start_epoch, seconds, exit_code, status, util_5h_before, util_5h_after, util_7d_before,
util_7d_after, repo_head_sha. Utilization is percent (claude: utilization*100; codex: used_percent), `unknown` when
not readable. --before is a JSON file with the quota reading taken before the run (`-` or a missing file = unknown).
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hlib  # noqa: E402

HEADER = ["name", "model", "start_epoch", "seconds", "exit_code", "status", "util_5h_before", "util_5h_after",
          "util_7d_before", "util_7d_after", "repo_head_sha"]


def pcts(obj, kind, start=None):
    """-> (five_hour_pct, seven_day_pct) from a quota/limits object, 'unknown' when absent. A codex reading whose
    window had already reset before `start` (resets_at < start) counts as 0."""
    def get(w):
        if not w:
            return "unknown"
        v = w.get("pct") if kind == "claude" else w.get("used_percent")
        if kind == "codex" and start and w.get("resets_at") and v is not None and w["resets_at"] < start:
            return 0.0
        return "unknown" if v is None else v
    if not obj:
        return "unknown", "unknown"
    return get(obj.get("five_hour")), get(obj.get("seven_day"))


def load(path):
    if not path or path == "-" or not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except ValueError:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kind", required=True, choices=["claude", "codex"])
    ap.add_argument("--name", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--start", required=True)
    ap.add_argument("--summary", required=True)
    ap.add_argument("--before", default="-")
    ap.add_argument("--repo", required=True)
    ap.add_argument("--tsv", default=os.path.join(hlib.OUT, "runs.tsv"))
    a = ap.parse_args()
    s = load(a.summary) or {"status": "no-summary", "exit": "", "seconds": "", "limits": None}
    b5, b7 = pcts(load(a.before), a.kind, int(a.start) if a.start.isdigit() else None)
    a5, a7 = pcts(s.get("limits"), a.kind)
    row = [a.name, a.model, a.start, s.get("seconds", ""), s.get("exit", ""), s.get("status", ""), b5, a5, b7, a7,
           hlib.git_head(a.repo)]
    os.makedirs(os.path.dirname(os.path.abspath(a.tsv)), exist_ok=True)
    new = not os.path.exists(a.tsv)
    with open(a.tsv, "a", encoding="utf-8", newline="\n") as f:
        if new:
            f.write("\t".join(HEADER) + "\n")
        f.write("\t".join(str(x) for x in row) + "\n")
    print("\t".join(str(x) for x in row))


if __name__ == "__main__":
    main()
