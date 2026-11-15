"""Split a committed schedule into one lane per platform for the cross-vendor parallel run (pre-registration 8b).

  py -I split_schedule.py <schedule.json> <out-dir>

Writes <out-dir>/<name>-claude.json and <name>-codex.json. Each lane keeps the ORDER of its cells exactly as in the parent
schedule (no re-randomization), records the parent file's SHA-256, and tags every cell with its index in the parent.
Standard library only.
"""
import hashlib
import json
import os
import sys


def main(src, out_dir):
    raw = open(src, "rb").read()
    d = json.loads(raw)
    name = os.path.basename(src)[:-5]
    parent_sha = hashlib.sha256(raw).hexdigest()
    os.makedirs(out_dir, exist_ok=True)
    for platform in ("claude", "codex"):
        cells = [dict(c, parent_index=i) for i, c in enumerate(d["cells"]) if c["platform"] == platform]
        lane = dict(d, stage="%s-%s" % (d["stage"], platform), count=len(cells), cells=cells,
                    parent_schedule=os.path.basename(src), parent_schedule_sha256=parent_sha,
                    note="lane of a cross-vendor parallel run; order within the lane is the parent's order")
        path = os.path.join(out_dir, "%s-%s.json" % (name, platform))
        with open(path, "w", encoding="utf-8", newline="\n") as f:  # public-scan: allow
            json.dump(lane, f, indent=1)
        print("%s: %d cells" % (path, len(cells)))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
