"""Notional cost of one run (list prices, prices.json). Token sums are kept per vendor, never combined.

  py -I cost.py claude --stream <orch.jsonl> [--repo <repo-dir>]
  py -I cost.py codex  --events <events.jsonl> --slug <codex-model-slug>

Claude: assistant messages from the orchestrator stream plus every transcript under ~/.claude/projects/ whose directory
belongs to the repo (mangled path or path + '-...', worktrees and subagents/ included), deduplicated by message.id
(an API response spans several lines; the line with the largest output_tokens is kept, on a tie the one with
usage.iterations). Per model: input, output,
cache_read, cache_write_5m, cache_write_1h. claude-haiku-5-5 is priced per message by its prompt size
(input + cache read + cache write <= 100K tokens -> low tier; each tier has its own cache prices, D14).
Advisor tool: the top-level usage counts executor tokens only; every usage.iterations[] entry of type advisor_message is
priced at the price of its own `model` (advisor_per_model, cost_advisor_usd, included in cost_usd_notional). A message
with advisor iterations prices its executor part per `message` iteration (one request each, so the Haiku tier is
decided per request). `advisor` counts server_tool_use blocks named advisor (orchestrator stream vs role transcripts,
deduplicated by block id), advisor_tool_result_error per error_code, and advisor input/output tokens.
Codex: sum of turn.completed.usage over the events file.
Env CLAUDE_PROJECTS_ROOT overrides the projects directory (tests).
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hlib  # noqa: E402

M = 1e6
KEYS = ("input", "output", "cache_read", "cache_write_5m", "cache_write_1h")


def msg_usage(u):
    cc = u.get("cache_creation") or {}
    w1h = cc.get("ephemeral_1h_input_tokens", 0) or 0
    total_w = u.get("cache_creation_input_tokens", 0) or 0
    w5m = cc.get("ephemeral_5m_input_tokens")
    w5m = (total_w - w1h) if w5m is None else w5m
    return {"input": u.get("input_tokens", 0) or 0, "output": u.get("output_tokens", 0) or 0,
            "cache_read": u.get("cache_read_input_tokens", 0) or 0, "cache_write_5m": w5m, "cache_write_1h": w1h}


def collect_messages(paths_events):
    """id -> (model, usage dict, source, raw usage). Keeps the line with the largest output_tokens per message id."""
    best = {}
    for src, ev in paths_events:
        if ev.get("type") != "assistant":
            continue
        m = ev.get("message") or {}
        u = m.get("usage")
        mid, model = m.get("id"), m.get("model")
        if not u or not mid or not model or model == "<synthetic>":
            continue
        use = msg_usage(u)
        # on a tie keep the copy with usage.iterations: stream-json events lack them, transcripts carry the advisor part
        key = (use["output"], "iterations" in u)
        if mid not in best or key > (best[mid][1]["output"], "iterations" in best[mid][3]):
            best[mid] = (model, use, src, u)
    return best


def advisor_counts(paths_events):
    """server_tool_use blocks named advisor (by first source seen) and advisor_tool_result_error per error_code."""
    calls, errors = {}, {}
    for src, ev in paths_events:
        if ev.get("type") != "assistant":
            continue
        for b in (ev.get("message") or {}).get("content") or []:
            if not isinstance(b, dict):
                continue
            if b.get("type") == "server_tool_use" and b.get("name") == "advisor":   # subagent events count as roles
                calls.setdefault(b.get("id"), "role" if ev.get("parent_tool_use_id") else src)
            elif b.get("type") == "advisor_tool_result":
                c = b.get("content") or {}
                if isinstance(c, dict) and c.get("type") == "advisor_tool_result_error":
                    errors[b.get("tool_use_id")] = c.get("error_code") or "unknown"
    by_code = {}
    for code in errors.values():
        by_code[code] = by_code.get(code, 0) + 1
    return {"calls": len(calls), "calls_orchestrator": sum(1 for s in calls.values() if s == "stream"),
            "calls_roles": sum(1 for s in calls.values() if s != "stream"), "errors": by_code}


def price_message(model, use, prices):
    p = prices["claude"].get(model)
    if not p:
        return None
    if "tier_threshold_tokens" in p:
        prompt = use["input"] + use["cache_read"] + use["cache_write_5m"] + use["cache_write_1h"]
        p = p["low"] if prompt <= p["tier_threshold_tokens"] else p["high"]  # D14: each tier has its own cache prices
    return (use["input"] * p["input"] + use["output"] * p["output"] + use["cache_read"] * p["cache_read"]
            + use["cache_write_5m"] * p["cache_write_5m"] + use["cache_write_1h"] * p["cache_write_1h"]) / M


def claude_cost(stream, repo, prices):
    events = [("stream", ev) for ev in hlib.read_jsonl(stream)]
    cli_cost = next((ev.get("total_cost_usd") for _s, ev in reversed(events) if ev.get("type") == "result"), None)
    n_transcripts = 0
    if repo:
        for d in hlib.project_dirs(repo):
            for path in hlib.jsonl_files(d):
                n_transcripts += 1
                events += [("transcript", ev) for ev in hlib.read_jsonl(path)]
    msgs = collect_messages(events)
    per, adv_per, unpriced = {}, {}, {}

    def add(table, model, use, c, count_key):
        row = table.setdefault(model, dict({k: 0 for k in KEYS}, **{count_key: 0}, cost_usd=0.0))
        row[count_key] += 1
        for k in KEYS:
            row[k] += use[k]
        if c is None:
            unpriced[model] = unpriced.get(model, 0) + 1
        else:
            row["cost_usd"] += c

    for model, use, _src, u in msgs.values():
        iters = u.get("iterations") or []
        adv = [it for it in iters if it.get("type") == "advisor_message"]
        if adv:  # top-level usage sums the executor requests around the advisor call: price each request on its own
            cs = [price_message(model, msg_usage(it), prices) for it in iters if it.get("type") == "message"]
            c = None if None in cs else sum(cs)
        else:
            c = price_message(model, use, prices)
        add(per, model, use, c, "messages")
        for it in adv:
            au = msg_usage(it)
            add(adv_per, it.get("model") or "unknown", au, price_message(it.get("model"), au, prices), "calls")
    for row in list(per.values()) + list(adv_per.values()):
        row["cost_usd"] = round(row["cost_usd"], 4)
    flags = {m: (prices["claude"][m].get("verified") is True) for m in list(per) + list(adv_per) if m in prices["claude"]}
    cost_adv = round(sum(r["cost_usd"] for r in adv_per.values()), 4)
    advisor = dict(advisor_counts(events), input_tokens=sum(r["input"] for r in adv_per.values()),
                   output_tokens=sum(r["output"] for r in adv_per.values()))
    return {"vendor": "claude", "per_model": per, "unpriced_models": unpriced,
            "tokens": {k: sum(r[k] for r in per.values()) for k in KEYS},
            "cost_usd_notional": round(sum(r["cost_usd"] for r in per.values()) + cost_adv, 4),
            "cost_advisor_usd": cost_adv, "advisor_per_model": adv_per, "advisor": advisor,
            "price_verified": flags, "cli_total_cost_usd_orchestrator": cli_cost,
            "transcript_files_read": n_transcripts, "prices_as_of": prices["as_of"]}


def codex_cost(events_path, slug, prices):
    tot = {"input": 0, "cached_input": 0, "cache_write_input": 0, "output": 0, "reasoning_output": 0}
    turns = 0
    for ev in hlib.read_jsonl(events_path):
        if ev.get("type") == "turn.completed":
            u = ev.get("usage") or {}
            turns += 1
            tot["input"] += u.get("input_tokens", 0) or 0
            tot["cached_input"] += u.get("cached_input_tokens", 0) or 0
            tot["cache_write_input"] += u.get("cache_write_input_tokens", 0) or 0
            tot["output"] += u.get("output_tokens", 0) or 0
            tot["reasoning_output"] += u.get("reasoning_output_tokens", 0) or 0
    p = prices["codex"].get(slug)
    cost = None
    if p:
        fresh = max(tot["input"] - tot["cached_input"], 0)
        cost = round((fresh * p["input"] + tot["cached_input"] * p["cached_input"]
                      + tot["cache_write_input"] * p["input"] + tot["output"] * p["output"]) / M, 4)
    return {"vendor": "codex", "slug": slug, "turns": turns, "tokens": tot, "cost_usd_notional": cost,
            "price_verified": bool(p and p.get("verified")), "price_entry": p,
            "assumptions": prices.get("codex_assumptions"), "prices_as_of": prices["as_of"]}


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="kind", required=True)
    c = sub.add_parser("claude")
    c.add_argument("--stream", required=True)
    c.add_argument("--repo")
    x = sub.add_parser("codex")
    x.add_argument("--events", required=True)
    x.add_argument("--slug", required=True)
    a = ap.parse_args()
    prices = hlib.load_json("prices.json")
    res = claude_cost(a.stream, a.repo, prices) if a.kind == "claude" else codex_cost(a.events, a.slug, prices)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
