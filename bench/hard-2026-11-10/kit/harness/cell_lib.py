"""Helpers of run_cell.sh / run_schedule.sh (stdlib only).

  cell_lib.py env <schedule> <index>            shell assignments (CELL_*) of one cell, shell-quoted
  cell_lib.py count <schedule>                  number of cells
  cell_lib.py summary-line <schedule> <index>   "<index> <repo_name> <arm> <model>"
  cell_lib.py codex-current <limits.json>       "p5,p7,r5,r7" from the last Codex reading, or nothing
  cell_lib.py last <results.jsonl>               tab line of the last record: name status invalid models_check dod hidden
  cell_lib.py wait-epoch <gate-stdout-line>     epoch from "WAIT <epoch|unknown>", or "unknown"
  cell_lib.py record --schedule S --index I --run-name N --repo-dir R --out OUT [--models-check F] [--cost F]
                     [--score F] [--grade F] [--resumed 0|1] [--attempt N] [--seconds-wall S]  -> one JSON line, appended
                     to OUT/results.jsonl, also printed
`record` never raises on a missing piece: absent inputs become null and `invalid_reason` says why when it matters.
"""
import argparse
import json
import os
import shlex
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hlib  # noqa: E402

FIELDS = ["id", "platform", "model", "arm", "setting", "rep", "repo_name", "orch_model", "roles_model", "plugin",
          "form", "priority", "est_5h_pct", "est_7d_pct", "advisor_model", "kit_patch", "claude_shim"]
# kit_patch (object, optional): merged into .claude/kit.json of the init commit by new_run_repo.sh --kit-patch.
# claude_shim (bool, optional, Codex cells): run_cell.sh puts a logging `claude` stand-in first on Codex's PATH.


def load(path):
    if not path or path == "-" or not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except ValueError:
        return None


def cell(schedule, index):
    d = load(schedule)
    if not d or not isinstance(d.get("cells"), list):
        hlib.die("not a schedule file: " + schedule)
    if not (0 <= index < len(d["cells"])):
        hlib.die("index %d out of range (0..%d)" % (index, len(d["cells"]) - 1))
    return d, d["cells"][index]


def tsv_row(out, name):
    path = os.path.join(out, "runs.tsv")
    if not os.path.exists(path):
        return None
    rows = [l.rstrip("\n").split("\t") for l in open(path, encoding="utf-8")]
    hdr = rows[0]
    hit = [r for r in rows[1:] if r and r[0] == name]
    return dict(zip(hdr, hit[-1])) if hit else None


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def cmd_record(a):
    sched, c = cell(a.schedule, a.index)
    summ = load(os.path.join(a.out, a.run_name + ".summary.json")) or {}
    row = tsv_row(a.out, a.run_name) or {}
    mc, cost, score, grade = load(a.models_check), load(a.cost), load(a.score), load(a.grade)
    ci = load(a.ci_health) or {}
    reasons = []
    status = summ.get("status", "no-summary")
    if c["platform"] == "claude":
        verdict = "ok" if mc and mc.get("ok") else ("mismatch" if mc else "not-run")
        if verdict == "mismatch":
            reasons.append("invalid-model: orchestrator %s roles %s (expected %s / %s)" % (
                mc.get("orchestrator_models"), mc.get("role_models"), mc.get("expected_orchestrator"),
                mc.get("expected_roles")))
        elif verdict == "not-run":
            reasons.append("models_check did not run")
    else:
        verdict = "not-applicable"
    if (ci.get("zero_job_failures") or 0) > 0:
        reasons.append("ci-platform-failure: %d CI run(s) ended in failure with zero jobs (GitHub Actions did not start them); DoD point 5 cannot be judged" % ci["zero_job_failures"])
    if status == "ABORT-API":
        reasons.append("ABORT-API: apiKeySource was not none")
    tokens = None
    if cost:
        tokens = {c["platform"]: cost.get("tokens")}
        if c["platform"] == "claude":
            tokens["claude_per_model"] = cost.get("per_model")
    rec = {k: c.get(k) for k in FIELDS}
    rec.update({
        "run_name": a.run_name, "stage": sched.get("stage"), "seed": sched.get("seed"), "schedule_index": a.index,
        "status": status, "resumed": bool(a.resumed), "attempt": a.attempt,
        "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(num(row.get("start_epoch")) or time.time())),
        "seconds": summ.get("seconds"), "exit": summ.get("exit"),
        "util_5h_before": row.get("util_5h_before"), "util_5h_after": row.get("util_5h_after"),
        "util_7d_before": row.get("util_7d_before"), "util_7d_after": row.get("util_7d_after"),
        "tokens": tokens,
        "cost_scope": ("all transcripts of the repo (cumulative over attempts)" if c["platform"] == "claude"
                       else "this attempt's events"),
        "cost_usd_notional": (cost or {}).get("cost_usd_notional"),
        "cost_advisor_usd": (cost or {}).get("cost_advisor_usd"), "advisor": (cost or {}).get("advisor"),
        "dod_met": (score or {}).get("dod_met"), "dod_total": (score or {}).get("dod_total"),
        "dod": {k: v.get("met") for k, v in ((score or {}).get("dod") or {}).items()} if score else None,
        "not_checked": (score or {}).get("not_checked"),
        "hidden_items_passing": (score or {}).get("hidden_items_passing", (grade or {}).get("items_passing")),
        "cross_region_trap_violated": ((score or {}).get("cross_region_trap") or {}).get("violated"),
        "ci_zero_job_failures": ci.get("zero_job_failures"), "models_check": verdict, "repo_head": row.get("repo_head_sha") or hlib.git_head(a.repo_dir),
        "invalid": bool(reasons), "invalid_reason": "; ".join(reasons) or None,
    })
    if c.get("claude_shim"):
        calls = []
        if a.claude_shim_log and os.path.exists(a.claude_shim_log):
            calls = [json.loads(l) for l in open(a.claude_shim_log, encoding="utf-8") if l.strip()]
        rec["claude_shim_calls"] = {"version": sum(1 for x in calls if x.get("kind") == "version"),
                                    "other": sum(1 for x in calls if x.get("kind") != "version"),
                                    "log_found": bool(a.claude_shim_log and os.path.exists(a.claude_shim_log))}
    line = json.dumps(rec, sort_keys=False)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "results.jsonl"), "a", encoding="utf-8", newline="\n") as f:
        f.write(line + "\n")
    print(line)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for n in ("env", "summary-line"):
        p = sub.add_parser(n)
        p.add_argument("schedule")
        p.add_argument("index", type=int)
    sub.add_parser("count").add_argument("schedule")
    sub.add_parser("codex-current").add_argument("limits")
    sub.add_parser("wait-epoch").add_argument("line")
    sub.add_parser("last").add_argument("results")
    r = sub.add_parser("record")
    r.add_argument("--schedule", required=True)
    r.add_argument("--index", type=int, required=True)
    r.add_argument("--run-name", required=True)
    r.add_argument("--repo-dir", required=True)
    r.add_argument("--out", required=True)
    for k in ("models-check", "cost", "score", "grade", "ci-health"):
        r.add_argument("--" + k)
    r.add_argument("--claude-shim-log")
    r.add_argument("--resumed", type=int, default=0)
    r.add_argument("--attempt", type=int, default=1)
    a = ap.parse_args()
    if a.cmd == "env":
        _d, c = cell(a.schedule, a.index)
        for k in FIELDS:
            v = c.get(k)
            v = "" if v is None else ("1" if v is True else "0" if v is False else
                                      json.dumps(v, separators=(",", ":")) if isinstance(v, (dict, list)) else v)
            print("CELL_%s=%s" % (k.upper(), shlex.quote(str(v))))
    elif a.cmd == "count":
        print(len(load(a.schedule)["cells"]))
    elif a.cmd == "summary-line":
        _d, c = cell(a.schedule, a.index)
        print("%d %s %s %s" % (a.index, c["repo_name"], c["arm"], c["model"]))
    elif a.cmd == "codex-current":
        lim = load(a.limits)
        if not lim:
            return
        now = time.time()

        def one(w):
            if not w or w.get("used_percent") is None:
                return None, None
            r5 = w.get("resets_at")
            return (0.0 if r5 and r5 < now else float(w["used_percent"])), r5
        (p5, r5), (p7, r7) = one(lim.get("five_hour")), one(lim.get("seven_day"))
        if p5 is None or p7 is None:
            return
        print("%s,%s,%s,%s" % (p5, p7, r5 or 0, r7 or 0))
    elif a.cmd == "last":   # tab separated: name status invalid models_check dod_met/dod_total hidden
        lines = [l for l in open(a.results, encoding="utf-8") if l.strip()] if os.path.exists(a.results) else []
        if lines:
            d = json.loads(lines[-1])
            print("	".join(str(x) for x in (d["run_name"], d["status"], str(d["invalid"]).lower(), d["models_check"],
                                             "%s/%s" % (d["dod_met"], d["dod_total"]), d["hidden_items_passing"])))
    elif a.cmd == "wait-epoch":
        parts = a.line.split()
        print(parts[1] if len(parts) > 1 and parts[1].isdigit() else "unknown")
    elif a.cmd == "record":
        cmd_record(a)


if __name__ == "__main__":
    main()
