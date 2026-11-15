"""Build the Lanewright pack copies from the released zip.

  py -I make_lw_pack.py

Aborts unless the SHA-256 of the zip named by LW_ZIP (the Lanewright 1.0.1 benchmark build, a paid product,
not part of this kit) equals the pinned value. Creates
  plugins/lw/.claude-plugin/plugin.json + plugins/lw/skills/lanewright/   (Claude Code mode, via --plugin-dir)
  plugins/lw-portable/pack/                                              (plain directory: Codex and portable arm)
"""
import hashlib
import json
import os
import shutil
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hlib  # noqa: E402

# the pack comes from outside the kit
ZIP = os.environ.get("LW_ZIP", "")  # the tested build, SHA-256 below
SHA256 = "209fd3ee30bc2ebb0401a445c48891c8199f9687c1b3fd2c4f0f6ffbdcac3fd4"


def extract(z, dest):
    base = os.path.realpath(dest)
    for n in z.namelist():
        t = os.path.realpath(os.path.join(dest, n))
        if t != base and not t.startswith(base + os.sep):
            hlib.die("unsafe path in zip: " + n, 1)
    z.extractall(dest)


def fresh(path):
    plug = os.path.realpath(hlib.PLUGINS)
    if not os.path.realpath(path).startswith(plug + os.sep):
        hlib.die("refusing to touch a path outside plugins/: " + path, 1)
    if os.path.isdir(path):
        shutil.rmtree(path)
    os.makedirs(path)


def main(zip_path=ZIP, expected=SHA256):
    if not os.path.isfile(zip_path):
        hlib.die("zip not found: " + zip_path, 1)
    with open(zip_path, "rb") as f:
        got = hashlib.sha256(f.read()).hexdigest()
    if got != expected:
        hlib.die("ABORT: SHA-256 mismatch for %s\n  got      %s\n  expected %s" % (zip_path, got, expected), 1)
    with zipfile.ZipFile(zip_path) as z:
        if "SKILL.md" not in z.namelist():
            hlib.die("ABORT: zip has no SKILL.md at its root", 1)
        lw = os.path.join(hlib.PLUGINS, "lw")
        fresh(lw)
        skill = os.path.join(lw, "skills", "lanewright")
        os.makedirs(skill)
        extract(z, skill)
        os.makedirs(os.path.join(lw, ".claude-plugin"))
        with open(os.path.join(lw, ".claude-plugin", "plugin.json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump({"name": "lw", "version": "1.0.1",
                       "description": "Wrapper that loads the Lanewright 1.0.1 skill for a benchmark run (not a release)."},
                      f, indent=2)
            f.write("\n")
        port = os.path.join(hlib.PLUGINS, "lw-portable")
        fresh(port)
        pack = os.path.join(port, "pack")
        os.makedirs(pack)
        extract(z, pack)
    print("lanewright 1.0.1 sha256 ok -> %s ; %s" % (lw, pack))


if __name__ == "__main__":
    main()
