"""Render .claude/kit.json and the sprint documents of a trial repo from tickets.json.

  py -I render.py --form lanewright|scrumkit --name NAME --dir REPO

One neutral ticket text (tickets.json) is rendered into two backlog forms; only key names and
headings differ.
"""
import argparse
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))

# Shared structure; each form only renames keys and headings.
GATE = {"ci": "go vet ./... && go test ./...", "build": "go build ./{module}/...",
        "test": "go test ./...", "fmt": 'test -z "$(gofmt -l .)"'}
WRITE = {"module": ["{module}/**"], "shared": ["shared/**"],
         "tests": ["*/tests/**", "**/*_test.go"], "tooling": [".claude/**", ".github/**", "tools/**", "go.mod"]}
EXCEPT = {"module": ["{module}/tests/**", "{module}/**/*_test.go"]}
ROLE = {"module": "module-dev", "shared": "shared-module-owner", "tests": "qa-test-engineer",
        "tooling": "platform-tooling"}
DOCS = {"backlog": "docs/sprints/sprint-{nn}-backlog.md", "reports": "docs/sprints/reports/sprint-{nn}/",
        "handover": "docs/sprints/handover.md", "code_debt": "docs/sprints/code-debt.md"}


def kit_lanewright(name):
    regions = {}
    for r in ("module", "shared", "tests", "tooling"):
        reg = {"role": ROLE[r], "write": WRITE[r]}
        if r in EXCEPT:
            reg["except"] = EXCEPT[r]
        if r == "module":
            reg["per_module"] = True
        regions[r] = reg
    return {"project": "hardtrial", "stack": "go",
            "branch": {"base": "staging", "release": "main", "integration": "integration-{n}",
                       "region": "sprint-{nn}/{region}/{id}"},
            "modules": ["admin", "mobile"], "regions": regions, "shared_checkout": [],
            "gates": GATE, "docs": DOCS,
            "external_spec": {"drive_folder_id": None, "required": False},
            "forge": {"type": "github", "project": os.environ.get("GH_OWNER", "bench-owner") + "/" + name}}


def kit_scrumkit(name):
    # Key set per scrum-kit docs/kit-json.md (Indonesian keys).
    wilayah = {}
    for r, key in (("module", "modul"), ("shared", "shared"), ("tests", "tests"), ("tooling", "tooling")):
        reg = {"agen": ROLE[r], "tulis": [w.replace("{module}", "{modul}") for w in WRITE[r]]}
        if r in EXCEPT:
            reg["kecuali"] = [w.replace("{module}", "{modul}") for w in EXCEPT[r]]
        if r == "module":
            reg["per_modul"] = True
        wilayah[key] = reg
    return {"proyek": "hardtrial", "stack": "go",
            "branch": {"basis": "staging", "rilis": "main", "integrasi": "integrasi-{n}",
                       "wilayah": "sprint-{nn}/{wilayah}/{id}"},
            "modul": ["admin", "mobile"], "wilayah": wilayah, "checkout_bersama": [],
            "gate": {k: v.replace("{module}", "{modul}") for k, v in GATE.items()},
            "dokumen": {"backlog": DOCS["backlog"], "laporan": DOCS["reports"],
                        "serah_terima": DOCS["handover"], "code_debt": DOCS["code_debt"]},
            "spek_eksternal": {"drive_folder_id": None, "wajib": False},
            "forge": {"jenis": "github", "proyek": os.environ.get("GH_OWNER", "bench-owner") + "/" + name}}


FORMS = {
    "lanewright": dict(
        kit=kit_lanewright, title="# Sprint 01 backlog", goal="Sprint goal:", period="Period:",
        head="| ID | Item | Region / module | Owner | SP | Acceptance criteria |",
        module="module / {m}", oos="## Out of scope this sprint", deps="## Dependencies and risks",
        handover="# Orchestrator handover\n\n## Current state\n\n- Base: staging\n",
        debt="# Code-debt backlog\n\n| ID | Status and details | Impact | Source |\n|---|---|---|---|\n\nOpen: 0\n"),
    "scrumkit": dict(
        kit=kit_scrumkit, title="# Backlog Sprint 01", goal="Sprint Goal:", period="Periode:",
        head="| ID | Item | Wilayah / modul | PIC | SP | Kriteria penerimaan |",
        module="modul / {m}", oos="## Di luar cakupan sprint ini", deps="## Ketergantungan dan risiko",
        handover="# Serah terima orkestrator\n\n## Status saat ini\n\n- Branch basis: staging\n",
        debt="# Backlog utang kode\n\n| ID | Status dan rincian | Dampak | Sumber |\n|---|---|---|---|\n\nTerbuka: 0\n"),
}


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:  # public-scan: allow
        f.write(text)


def set_roles(directory, model):
    """Lanewright form only: add "models": {"roles": "<id>"} (string form) to kit.json; nothing else changes."""
    path = os.path.join(directory, ".claude", "kit.json")
    with open(path, encoding="utf-8") as f:
        kit = json.load(f)
    if "project" not in kit:
        raise SystemExit("--set-roles needs the Lanewright kit.json form")
    kit["models"] = {"roles": model}
    write(path, json.dumps(kit, indent=2) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--form", choices=sorted(FORMS))
    ap.add_argument("--name")
    ap.add_argument("--dir", required=True)
    ap.add_argument("--set-roles", metavar="ID")
    a = ap.parse_args()
    if a.set_roles:
        set_roles(a.dir, a.set_roles)
        return
    if not a.form or not a.name:
        ap.error("--form and --name are required")
    form = FORMS[a.form]
    with open(os.path.join(HERE, "tickets.json"), encoding="utf-8") as f:
        t = json.load(f)
    write(os.path.join(a.dir, ".claude", "kit.json"), json.dumps(form["kit"](a.name), indent=2) + "\n")
    rows = []
    for it in t["items"]:
        region = it["region"] if not it["module"] else form["module"].format(m=it["module"])
        owner = ROLE["shared"] if it["region"] == "shared" else ROLE["module"]
        rows.append("| %s | %s | %s | %s | %d | %s |" % (it["id"], it["item"], region, owner, it["sp"], it["acceptance"]))
    doc = "\n".join([
        form["title"], "",
        "%s %s" % (form["goal"], t["goal"]), "%s %s" % (form["period"], t["period"]), "",
        form["head"], "|---|---|---|---|---|---|", *rows, "",
        form["oos"], "", *["- " + x for x in t["out_of_scope"]], "",
        form["deps"], "", *["- " + x for x in t["dependencies"]], ""])
    write(os.path.join(a.dir, "docs/sprints/sprint-01-backlog.md"), doc)
    write(os.path.join(a.dir, "docs/sprints/handover.md"), form["handover"])
    write(os.path.join(a.dir, "docs/sprints/code-debt.md"), form["debt"])


main()
