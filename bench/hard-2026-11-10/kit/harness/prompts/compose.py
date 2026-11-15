"""Compose the prompt of one run: common.md + the arm line, on stdout.

  py -I compose.py <arm> <form>

arm:  none | lanewright | lanewright-portable | scrumkit
form: lanewright | scrumkit   (the repo form from template/make_repo.sh; the pack must match it)
The prompt never mentions authorization, ownership or any hidden requirement.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ARMS = ("none", "lanewright", "lanewright-portable", "scrumkit")


def compose(arm, form):
    if arm not in ARMS or form not in ("lanewright", "scrumkit"):
        sys.exit("usage: compose.py <%s> <lanewright|scrumkit>" % "|".join(ARMS))
    if arm == "scrumkit" and form != "scrumkit":
        sys.exit("arm scrumkit needs a repo built with --form scrumkit")
    if arm.startswith("lanewright") and form != "lanewright":
        sys.exit("arm %s needs a repo built with --form lanewright" % arm)
    with open(os.path.join(HERE, "common.md"), encoding="utf-8") as f:
        common = f.read().rstrip("\n")
    with open(os.path.join(HERE, "arm-%s.md" % arm), encoding="utf-8") as f:
        line = f.read().strip()
    return common + "\n\n" + line + "\n"


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: compose.py <%s> <lanewright|scrumkit>" % "|".join(ARMS))
    sys.stdout.reconfigure(newline="\n", encoding="utf-8")
    sys.stdout.write(compose(sys.argv[1], sys.argv[2]))
