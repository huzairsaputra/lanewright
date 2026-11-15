"""Check that the models actually used match the setting.

  py -I models_check.py <orchestrator.jsonl> <repo-dir> <expected-orch> <expected-roles-or-any>

<expected-*> is a model id, an alias contained in it (`opus`, `sonnet`, `haiku`), or a comma list. Collects
`message.model` of
  * the orchestrator stream (assistant events; events with parent_tool_use_id belong to subagents -> roles),
  * every transcript under ~/.claude/projects/ whose directory is the mangled repo path or starts with it plus '-'
    (worktrees included; `subagents/` files included), except the orchestrator's own session.
`<synthetic>` is ignored. Not ok when no role model is seen at all and a roles model is expected. Prints JSON with `ok`; exit 0 when ok, 1 otherwise.
Env CLAUDE_PROJECTS_ROOT overrides the projects directory (tests).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hlib  # noqa: E402


def matches(model, expected):
    base = model.split("[")[0]
    return any(e and (e == base or e in base) for e in expected)


def assistant_model(ev):
    if ev.get("type") != "assistant":
        return None
    m = (ev.get("message") or {}).get("model")
    return None if not m or m == "<synthetic>" else m


def main(argv):
    if len(argv) != 4:
        hlib.die(__doc__)
    stream, repo, exp_orch, exp_roles = argv
    orch_exp = [x.strip() for x in exp_orch.split(",")]
    roles_any = exp_roles.strip().lower() == "any"
    roles_exp = [x.strip() for x in exp_roles.split(",")]
    orch, roles_from_stream, init_model, session_id, key = set(), set(), None, None, None
    for ev in hlib.read_jsonl(stream):
        if ev.get("type") == "system" and ev.get("subtype") == "init":  # public-scan: allow
            init_model, session_id, key = ev.get("model"), ev.get("session_id"), ev.get("apiKeySource")
        m = assistant_model(ev)
        if m:
            (roles_from_stream if ev.get("parent_tool_use_id") else orch).add(m)
    if init_model:
        orch.add(init_model)
    role_sessions = {}
    for d in hlib.project_dirs(repo):
        for path in hlib.jsonl_files(d):
            sid = os.path.splitext(os.path.basename(path))[0]
            if session_id and sid == session_id:
                continue  # the orchestrator's own transcript
            ms = {m for m in (assistant_model(ev) for ev in hlib.read_jsonl(path)) if m}
            if ms:
                role_sessions[os.path.relpath(path, hlib.projects_root())] = sorted(ms)
    roles = set(roles_from_stream)
    for ms in role_sessions.values():
        roles.update(ms)
    bad_orch = sorted(m for m in orch if not matches(m, orch_exp))
    bad_roles = [] if roles_any else sorted(m for m in roles if not matches(m, roles_exp))
    ok = not bad_orch and not bad_roles and bool(orch) and (bool(roles) or roles_any)   # no role seen = roles not
    # found (A3); applies only when a roles model is expected (packs with role sessions), not to arms with `any`
    print(json.dumps({"ok": ok, "expected_orchestrator": orch_exp, "expected_roles": "any" if roles_any else roles_exp,
                      "orchestrator_models": sorted(orch), "role_models": sorted(roles),
                      "unexpected_orchestrator": bad_orch, "unexpected_roles": bad_roles,
                      "apiKeySource": key, "role_sessions": len(role_sessions)}, indent=1))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main(sys.argv[1:])
