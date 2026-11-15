"""Build the two scrum-kit plugin copies used by settings S2..S5.

  py -I make_sk_variants.py

Exports tag v1.5.0 of the scrum-kit repository (`git archive`) into plugins/sk-roles-sonnet/ and
plugins/sk-roles-opus/ and rewrites ONLY the `model:` line of the YAML frontmatter of every agents/*.md to
`sonnet` / `opus`. Each copy gets MODIFICATIONS.txt with the exact unified diff against the tag.
Settings map: S2 and S5 -> sk-roles-sonnet; S3 and S4 -> sk-roles-opus (the orchestrator model is the
session's --model, not a plugin property).
"""
import difflib
import io
import os
import re
import shutil
import subprocess
import sys
import tarfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hlib  # noqa: E402

# the pack comes from outside the kit: a clone of the public scrum-kit repository
SK_REPO = os.environ.get("SCRUM_KIT_REPO") or sys.exit("set SCRUM_KIT_REPO to a clone of scrum-kit (tag v1.5.0)")
TAG = "v1.5.0"
TAG_SHORT = "cbb7f99"
VARIANTS = {"sk-roles-sonnet": "sonnet", "sk-roles-opus": "opus"}
MODEL_LINE = re.compile(r"^model:.*$")


def archive():
    p = subprocess.run(["git", "-C", SK_REPO, "archive", TAG], capture_output=True)
    if p.returncode != 0:
        hlib.die("git archive failed: " + p.stderr.decode("utf-8", "replace"), 1)
    return p.stdout


def tag_sha():
    return subprocess.run(["git", "-C", SK_REPO, "rev-parse", TAG + "^{commit}"], capture_output=True,
                          text=True).stdout.strip()


def rewrite(text, model):
    """Replace the `model:` line inside the leading frontmatter only. Returns (new_text, replaced_count)."""
    lines = text.split("\n")
    if not lines or lines[0].rstrip("\r") != "---":
        return text, 0
    n = 0
    for i in range(1, len(lines)):
        if lines[i].rstrip("\r") == "---":
            break
        if MODEL_LINE.match(lines[i].rstrip("\r")):
            eol = "\r" if lines[i].endswith("\r") else ""
            lines[i] = "model: " + model + eol
            n += 1
    return "\n".join(lines), n


def build(name, model, data, sha):
    dest = os.path.join(hlib.PLUGINS, name)
    plug = os.path.realpath(hlib.PLUGINS)
    if os.path.realpath(dest).startswith(plug + os.sep) and os.path.isdir(dest):
        shutil.rmtree(dest)
    os.makedirs(dest)
    originals, diffs, changed = {}, [], 0
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        for m in tar.getmembers():
            target = os.path.join(dest, m.name)
            if not os.path.realpath(target).startswith(os.path.realpath(dest)):
                hlib.die("unsafe path in archive: " + m.name, 1)
            if m.isdir():
                os.makedirs(target, exist_ok=True)
            elif m.isfile():
                os.makedirs(os.path.dirname(target), exist_ok=True)
                raw = tar.extractfile(m).read()
                if re.match(r"^agents/[^/]+\.md$", m.name):
                    text = raw.decode("utf-8")
                    new, n = rewrite(text, model)
                    if n != 1:
                        hlib.die("expected exactly one model: line in %s, found %d" % (m.name, n), 1)
                    if new != text:
                        changed += 1
                        diffs.append("".join(difflib.unified_diff(
                            text.splitlines(True), new.splitlines(True), "a/" + m.name, "b/" + m.name)))
                    raw = new.encode("utf-8")
                with open(target, "wb") as f:
                    f.write(raw)
    head = ("scrum-kit %s (%s) copy for benchmark settings; NOT a release.\n"
            "Only the `model:` frontmatter line of each agents/*.md was changed to `%s`.\n"
            "Changed files: %d\n\n" % (TAG, sha, model, changed))
    with open(os.path.join(dest, "MODIFICATIONS.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write(head + "".join(diffs))
    return dest, changed


def main():
    sha = tag_sha()
    if not sha.startswith(TAG_SHORT):
        hlib.die("tag %s is %s, expected %s..." % (TAG, sha, TAG_SHORT), 1)
    data = archive()
    for name, model in VARIANTS.items():
        dest, changed = build(name, model, data, sha[:7])
        print("%s: model=%s, %d agent file(s) changed -> %s" % (name, model, changed, dest))


if __name__ == "__main__":
    main()
