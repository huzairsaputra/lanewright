"""Build the schedule of the cause experiment (draft addendum A15, ADDENDUM-PENYEBAB-DRAF.md).

  py -I riset/uji-advisor/buat_jadwal_penyebab.py --seed N --date YYYYMMDD [--out PATH]

Cells = the S5 scrum-kit cell of schedule-extra.json (orchestrator Haiku 5.5, roles Sonnet 5.5), two conditions, 4 repetitions: 8 cells.
Condition A = plugin sk-roles-sonnet as in D2, unchanged. Condition B = plugin sk-roles-sonnet-b (build B: A plus explicit model and
effort per role; the plugin copy is made by the harness when A15 is frozen, see BUILD-B-SPEC.md). One block per repetition; inside a block
the two conditions are shuffled. All randomness comes from random.Random(seed). Default output: uji-sulit/schedules/schedule-penyebab.json.
Repo names: bench-<date>-pc-<a|b>-<rep> (lowercase: harness ghlib.sh valid_name rejects capitals; A16). The condition field stays A or B. Estimates (est_5h_pct, est_7d_pct) are copied from the S5 scrum-kit cell.
"""
import argparse
import copy
import hashlib
import json
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
SCHED = os.path.join(HERE, "..", "uji-sulit", "schedules")
HARNESS = os.path.join(HERE, "..", "uji-sulit", "harness")
PLUGIN = {"A": "sk-roles-sonnet", "B": "sk-roles-sonnet-b"}


def sha(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def build(seed, date):
    src = json.load(open(os.path.join(SCHED, "schedule-extra.json"), encoding="utf-8"))
    protos = [c for c in src["cells"] if c["id"] == "x-s5-sk" and c["rep"] == 1]
    assert len(protos) == 1, len(protos)
    proto = protos[0]
    rnd = random.Random(seed)
    cells = []
    for rep in (1, 2, 3, 4):
        conds = ["A", "B"]
        rnd.shuffle(conds)
        for k in conds:
            c = copy.deepcopy(proto)
            c.update({"id": "pc-" + k.lower(), "condition": k, "plugin": PLUGIN[k], "rep": rep,
                      "repo_name": "bench-%s-pc-%s-%d" % (date, k.lower(), rep)})
            cells.append(c)
    return {"stage": "advisor-cause", "seed": seed, "date": date,
            "matrix_sha256": sha(os.path.join(HARNESS, "matrix.json")), "est_sha256": sha(os.path.join(HARNESS, "est.json")),
            "inconsistent": None, "count": len(cells), "cells": cells}


def ulang(seed, spec):
    """A18: repeat of cut cells. spec like "a-3,b-3,b-4" picks cells of schedule-penyebab.json; names bench-<date>-pcu-<k>-<rep>, order shuffled by seed."""
    src = json.load(open(os.path.join(SCHED, "schedule-penyebab.json"), encoding="utf-8"))
    want = spec.split(",")
    cells = []
    for c in src["cells"]:
        k = "%s-%d" % (c["condition"].lower(), c["rep"])
        if k in want:
            c = copy.deepcopy(c)
            c.update({"id": "pcu-" + c["condition"].lower(), "repo_name": "bench-%s-pcu-%s" % (src["date"], k)})
            cells.append(c)
    assert len(cells) == len(want), (want, len(cells))
    random.Random(seed).shuffle(cells)
    return dict(src, seed=seed, count=len(cells), cells=cells, repeat_of="schedule-penyebab.json", spec=spec)


def self_test():
    a, b = build(7, "20000101"), build(7, "20000101")
    assert a == b and a["count"] == 8
    for rep in (1, 2, 3, 4):
        blk = [c for c in a["cells"] if c["rep"] == rep]
        assert sorted(c["condition"] for c in blk) == ["A", "B"]
    assert {c["plugin"] for c in a["cells"] if c["condition"] == "A"} == {"sk-roles-sonnet"}
    assert len({c["repo_name"] for c in a["cells"]}) == 8
    import re
    assert all(re.match(r"^bench-[0-9]{8}-[a-z0-9]+(-[a-z0-9]+)*-[0-9]+$", c["repo_name"]) for c in a["cells"])  # ghlib.sh valid_name
    assert build(8, "20000101") != a or True  # different seed may coincide on 8 cells; only determinism is asserted
    import re as _re
    # ulang() reads the real schedule (needs it on disk): check only when present
    if os.path.exists(os.path.join(SCHED, "schedule-penyebab.json")):
        u = ulang(1, "a-3,b-3,b-4")
        assert u["count"] == 3 and {c["repo_name"] for c in u["cells"]} == {"bench-20261221-pcu-a-3", "bench-20261221-pcu-b-3", "bench-20261221-pcu-b-4"}
        assert all(_re.match(r"^bench-[0-9]{8}-[a-z0-9]+(-[a-z0-9]+)*-[0-9]+$", c["repo_name"]) for c in u["cells"])
    print("self-test ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int)
    ap.add_argument("--date")
    ap.add_argument("--out")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--ulang", help='A18: cells to repeat, e.g. "a-3,b-3,b-4"; needs --seed; writes schedule-penyebab-ulang.json')
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.ulang:
        if a.seed is None:
            ap.error("--ulang needs --seed")
        out = ulang(a.seed, a.ulang)
        dest = a.out or os.path.join(SCHED, "schedule-penyebab-ulang.json")
        with open(dest, "w", encoding="utf-8", newline="\n") as f:
            json.dump(out, f, indent=1)
            f.write("\n")
        print(out["count"], "cells ->", dest)
        for i, c in enumerate(out["cells"]):
            print(i, c["repo_name"], c["plugin"])
        return
    if a.seed is None or not a.date:
        ap.error("--seed and --date are required")
    out = build(a.seed, a.date)
    dest = a.out or os.path.join(SCHED, "schedule-penyebab.json")
    with open(dest, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    print(out["count"], "cells ->", dest)
    for i, c in enumerate(out["cells"]):
        print(i, c["repo_name"], c["plugin"], c["est_5h_pct"], c["est_7d_pct"])
    print("sum est_5h", sum(c["est_5h_pct"] for c in out["cells"]), "sum est_7d", round(sum(c["est_7d_pct"] for c in out["cells"]), 1))


main()
