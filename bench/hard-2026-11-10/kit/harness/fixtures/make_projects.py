"""Build a synthetic ~/.claude/projects tree for models_check.py / cost.py tests (dryrun only).

  fixtures/make_projects.py <projects-root> <repo-dir> <orchestrator-session-id>

Creates, for the repo (mangled directory name) and a worktree sibling, transcripts with: the orchestrator's own
session (opus), a role session (sonnet, one message repeated on three lines to test the id dedupe), a
subagents/ file (haiku: one message with a 150K prompt -> high tier, one with a 11K prompt -> low tier).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import hlib  # noqa: E402


def line(mid, model, usage):
    return json.dumps({"type": "assistant", "message": {"id": mid, "model": model, "usage": usage}}) + "\n"


def main(root, repo, sid):
    name = hlib.mangle(repo)
    a = os.path.join(root, name)
    b = os.path.join(root, name + "-wt-admin-BE-1")
    other = os.path.join(root, name + "9")  # sibling repo with a longer name: must NOT match
    for d in (a, os.path.join(b, "subagents"), other):
        os.makedirs(d, exist_ok=True)
    with open(os.path.join(a, sid + ".jsonl"), "w", encoding="utf-8") as f:
        f.write(line("m_orch", "claude-opus-5-5", {"input_tokens": 10, "output_tokens": 100}))
        f.write(line("m_syn", "<synthetic>", {"input_tokens": 0, "output_tokens": 0}))
    with open(os.path.join(b, "role-session-1.jsonl"), "w", encoding="utf-8") as f:
        for out in (5, 50, 1000):
            f.write(line("m_role", "claude-sonnet-5-5", {"input_tokens": 1000, "output_tokens": out,
                                                         "cache_read_input_tokens": 10000,
                                                         "cache_creation_input_tokens": 2000,
                                                         "cache_creation": {"ephemeral_1h_input_tokens": 2000}}))
    with open(os.path.join(b, "subagents", "agent-1.jsonl"), "w", encoding="utf-8") as f:
        f.write(line("m_h1", "claude-haiku-5-5", {"input_tokens": 1000, "output_tokens": 1000, "cache_read_input_tokens": 150000}))
        f.write(line("m_h2", "claude-haiku-5-5", {"input_tokens": 1000, "output_tokens": 1000, "cache_read_input_tokens": 10000}))
    with open(os.path.join(other, "x.jsonl"), "w", encoding="utf-8") as f:
        f.write(line("m_other", "claude-fable-5-1", {"input_tokens": 1, "output_tokens": 1}))


if __name__ == "__main__":
    main(*sys.argv[1:4])
