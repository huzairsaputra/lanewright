"""Write the randomized, interleaved run schedule of one stage.

  py -I plan_order.py --stage 1|2|extra|advisor --seed N --date YYYYMMDD [--inconsistent model,model]

Reads matrix.json and est.json; writes <HARNESS_OUT>/schedule-<stage>.json:
  {stage, seed, date, matrix_sha256, est_sha256, inconsistent, count, cells: [{id, platform, model, arm, setting,
   rep, repo_name, orch_model, roles_model, plugin, form, priority, est_5h_pct, est_7d_pct}, ...]}
Order: blocks = one repetition each (stage 2: one block; extra: one block per repetition). Inside a block the
cells are laid out round robin: every model (or setting) once in a shuffled order with one arm, then the list
reshuffled with the other arm, so neighbours differ in model and arm; which arm goes first is random too.
All randomness comes from random.Random(seed): the same seed and inputs give the same file, another seed another
order. Cells of a `priority` model (gpt-5.6-sol, promo ends 2026-11-30) are moved to the first Codex slots of the
schedule (the positions held by Codex cells do not change, so platforms stay interleaved); repetitions of one cell
keep their order. Stage 2 needs --inconsistent (model ids or short names): both arms get repetition 3.
roles_model is the model the roles use in that setting (scrum-kit: through the plugin variant in `plugin`;
Lanewright Claude Code mode: through models.roles); it is null for the core cells.
Advisor stage: matrix `advisor` (S5A, S2A) x packs x reps; cells carry advisor_model, estimates from est.json
claude_advisor; inside a repetition the packs alternate (settings are the outer loop).
Cell ids: <a|c>-<model>-<no|lw> (core), x-<s2..s5>-<lw|sk> (extra), a-<s5a|s2a>-<lw|sk> (advisor);
repo name bench-<date>-<id>-<rep>.
"""
import argparse
import hashlib
import json
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hlib  # noqa: E402

NAME_RE = re.compile(r"^bench-[0-9]{8}-[a-z0-9]+(-[a-z0-9]+)*-[0-9]+$")


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def core_cell(m, arm, rep, date, estj):
    cid = "%s-%s-%s" % (arm["letter"], m["short"], arm["tag"])
    if m["platform"] == "claude":
        e5 = estj["claude_core"][m["short"]][arm["arm"]]
        plugin = None if arm["arm"] == "none" else "lw"
    else:
        e5 = estj.get("codex_core", {}).get(m["short"], {}).get(arm["arm"], estj["codex_placeholder"][arm["arm"]])
        plugin = None if arm["arm"] == "none" else "lw-portable/pack"
    return {"id": cid, "platform": m["platform"], "model": m["model"], "arm": arm["arm"], "setting": "core", "rep": rep,
            "repo_name": "bench-%s-%s-%d" % (date, cid, rep), "orch_model": m["model"], "roles_model": None,
            "plugin": plugin, "form": "lanewright", "priority": bool(m.get("priority")),
            "est_5h_pct": e5, "est_7d_pct": round(e5 * estj["seven_day_factor"], 2)}


def extra_cell(s, pack, rep, date, estj, letter="x", est_key="claude_extra"):
    cid = "%s-%s-%s" % (letter, s["id"].lower(), pack["tag"])
    e5 = estj[est_key][s["id"]][pack["arm"]]
    sk = pack["arm"] == "scrumkit"
    c = {"id": cid, "platform": "claude", "model": s["orch"], "arm": pack["arm"], "setting": s["id"], "rep": rep,
         "repo_name": "bench-%s-%s-%d" % (date, cid, rep), "orch_model": s["orch"],
         "roles_model": s["roles"], "plugin": s["sk_plugin"] if sk else "lw",
         "form": "scrumkit" if sk else "lanewright", "priority": False,
         "est_5h_pct": e5, "est_7d_pct": round(e5 * estj["seven_day_factor"], 2)}
    if s.get("advisor"):
        c["advisor_model"] = s["advisor"]
    return c


def interleave(groups, arms, rng, make):
    """groups: models or settings; arms: arms or packs. Round robin with seeded shuffles."""
    arms = list(arms)
    rng.shuffle(arms)
    out, last = [], None
    for arm in arms:
        order = list(groups)
        rng.shuffle(order)
        if last is not None and len(order) > 1 and order[0] is last:   # never the same unit twice in a row at the seam
            order.append(order.pop(0))
        last = order[-1]
        out += [make(g, arm) for g in order]
    return out


def prioritise(cells):
    """Priority Codex cells take the first Codex slots; the slots themselves do not move."""
    slots = [i for i, c in enumerate(cells) if c["platform"] == "codex"]
    codex = [cells[i] for i in slots]
    codex = [c for c in codex if c["priority"]] + [c for c in codex if not c["priority"]]
    for i, c in zip(slots, codex):
        cells[i] = c
    return cells


def build(stage, seed, date, inconsistent):
    matrix, estj = hlib.load_json("matrix.json"), hlib.load_json("est.json")
    rng = random.Random(seed)
    cells = []
    if stage in ("1", "2"):
        models, arms = matrix["core"]["models"], matrix["core"]["arms"]
        if stage == "1":
            for rep in range(1, matrix["core"]["reps_stage1"] + 1):
                cells += interleave(models, arms, rng, lambda m, a, rep=rep: core_cell(m, a, rep, date, estj))
        else:
            chosen = []
            for tok in inconsistent:
                hit = [m for m in models if tok in (m["model"], m["short"])]
                if not hit:
                    hlib.die("unknown model in --inconsistent: %s" % tok)
                if hit[0] not in chosen:
                    chosen.append(hit[0])
            rep = matrix["core"]["rep_stage2"]
            cells = interleave(chosen, arms, rng, lambda m, a: core_cell(m, a, rep, date, estj))
        cells = prioritise(cells)
    elif stage == "advisor":
        ad = matrix["advisor"]
        for rep in range(1, ad["reps"] + 1):
            cells += interleave(ad["packs"], ad["settings"], rng,
                                lambda p, s, rep=rep: extra_cell(s, p, rep, date, estj, "a", "claude_advisor"))
    else:
        ex = matrix["extra"]
        for rep in range(1, ex["reps"] + 1):
            cells += interleave(ex["settings"], ex["packs"], rng, lambda s, p, rep=rep: extra_cell(s, p, rep, date, estj))
    names = [c["repo_name"] for c in cells]
    assert all(NAME_RE.match(n) for n in names), names
    assert len(names) == len(set(names)), "duplicate repo names"
    return {"stage": stage, "seed": seed, "date": date,
            "matrix_sha256": sha(os.path.join(hlib.HERE, "matrix.json")),
            "est_sha256": sha(os.path.join(hlib.HERE, "est.json")),
            "inconsistent": inconsistent if stage == "2" else None, "count": len(cells), "cells": cells}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", required=True, choices=["1", "2", "extra", "advisor"])
    ap.add_argument("--seed", required=True, type=int)
    ap.add_argument("--date", required=True)
    ap.add_argument("--inconsistent", default="")
    a = ap.parse_args()
    if not re.fullmatch(r"[0-9]{8}", a.date):
        hlib.die("--date must be YYYYMMDD")
    inc = [x.strip() for x in a.inconsistent.split(",") if x.strip()]
    if a.stage == "2" and not inc:
        hlib.die("stage 2 needs --inconsistent model,model (the models the plan's rule marked inconsistent)")
    if a.stage != "2" and inc:
        hlib.die("--inconsistent only applies to stage 2")
    res = build(a.stage, a.seed, a.date, inc)
    os.makedirs(hlib.OUT, exist_ok=True)
    path = os.path.join(hlib.OUT, "schedule-%s.json" % a.stage)
    with open(path, "w", encoding="utf-8", newline="\n") as f:  # public-scan: allow
        json.dump(res, f, indent=1)
        f.write("\n")
    print("%s: %d cells, seed %d" % (path, len(res["cells"]), a.seed))


if __name__ == "__main__":
    main()
