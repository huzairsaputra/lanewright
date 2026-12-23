"""Gambar ringkasan percobaan penyebab -> img/penyebab-sesi.svg. Stdlib only.

Pakai: py -I gambar.py
Gaya dan dua warna (biru = sesuai model yang diminta, jingga = menyimpang) sama dengan gambar Fase 0
(slot 1 dan 2 palet referensi dataviz, sudah divalidasi). Kontras jingga di tema terang 2,88:1, jadi semua
segmen punya angka langsung dan tabel di README memuat angka yang sama. Data: results.tsv, hanya sel
berstatus "ya" (delapan sel yang masuk hitungan akhir).
"""
import csv
import os
from html import escape

HERE = os.path.dirname(os.path.abspath(__file__))
STYLE = """<style>
  .bg{fill:#FFFFFF} .fg{fill:#111111} .mu{fill:#6B6B6B} .ln{stroke:#E3E3E3} .mk{stroke:#111111}
  .ok{fill:#257de0} .dev{fill:#f47230}
  text{font-family:Inter,'Helvetica Neue',Arial,sans-serif}
  @media (prefers-color-scheme: dark){
    .bg{fill:#111111} .fg{fill:#F2F2F2} .mu{fill:#9A9A9A} .ln{stroke:#2C2C2C} .mk{stroke:#F2F2F2}
    .ok{fill:#338ced} .dev{fill:#e76624}
  }
</style>"""


def t(x, y, s, cls="fg", size=14, weight=400, anchor="start"):
    return (f'<text x="{x}" y="{y}" class="{cls}" font-size="{size}" font-weight="{weight}" '
            f'text-anchor="{anchor}">{escape(str(s))}</text>')


def mark(x, y, s=0.5):
    lines = ((19, 13, 19, 49, 9), (19, 49, 47, 49, 9), (33, 13, 33, 37, 3), (47, 13, 47, 37, 3))
    return "".join(f'<line class="mk" x1="{x + a * s:g}" y1="{y + b * s:g}" x2="{x + c * s:g}" y2="{y + d * s:g}" '
                   f'stroke-width="{w * s:g}" stroke-linecap="round"/>' for a, b, c, d, w in lines)


def main():
    rows = [r for r in csv.DictReader(open(os.path.join(HERE, "results.tsv"), encoding="utf-8"), delimiter="\t")
            if r["hitungan_akhir"] == "ya"]
    rows.sort(key=lambda r: (r["kondisi"], r["sel"]))
    W, left, unit, bh, gap = 840, 130, 36, 26, 14
    y0 = 150
    body = [mark(28, 24), t(76, 52, "Sesi peran menurut model, delapan sel yang dihitung", size=22, weight=700),
            t(76, 76, "Percobaan penyebab, 21 Des 2026. Satu batang = satu run; satu satuan = satu sesi peran.", "mu", 13)]
    body.append(f'<rect class="ok" x="{left}" y="100" width="14" height="14" rx="3"/>' + t(left + 22, 112, "Sesuai (Sonnet 5.5)", size=13)
                + f'<rect class="dev" x="{left + 190}" y="100" width="14" height="14" rx="3"/>' + t(left + 212, 112, "Menyimpang (Opus 5.5, Haiku 5.5)", size=13))
    y = y0
    last = None
    for r in rows:
        if last and r["kondisi"] != last:
            y += 18
        last = r["kondisi"]
        total, dev = int(r["sesi_peran"]), int(r["sesi_menyimpang"])
        ok = total - dev
        body.append(t(left - 12, y + 18, f'{r["sel"]}  ({r["kondisi"]})', size=13, anchor="end"))
        x = left
        if ok:
            body.append(f'<rect class="ok" x="{x}" y="{y}" width="{ok * unit - 2}" height="{bh}" rx="4"/>')
            body.append(t(x + (ok * unit - 2) / 2, y + 18, ok, "fg", 12, 600, "middle") if ok * unit > 30 else "")
            x += ok * unit
        if dev:
            body.append(f'<rect class="dev" x="{x}" y="{y}" width="{dev * unit - 2}" height="{bh}" rx="4"/>')
            body.append(t(x + (dev * unit - 2) / 2, y + 18, dev, "fg", 12, 600, "middle"))
            x += dev * unit
        body.append(t(x + 8, y + 18, f"{total} sesi, {dev} menyimpang", "mu", 12))
        y += bh + gap
    body.append(t(left, y + 22, "A: 4 dari 4 run menyimpang (14 dari 41 sesi).  B: 0 dari 4 run (0 dari 32 sesi).", size=13, weight=600))
    body.append(t(left, y + 44, "Dua sel B berhenti setelah 3 sesi dan CI tidak berjalan; hitungan B tipis. n=4 per kondisi, deskriptif.", "mu", 12))
    H = y + 64
    os.makedirs(os.path.join(HERE, "img"), exist_ok=True)
    label = "Sesi peran per run menurut model: kondisi A menyimpang di 4 dari 4 run, kondisi B di 0 dari 4"
    with open(os.path.join(HERE, "img", "penyebab-sesi.svg"), "w", encoding="utf-8") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
                f'aria-label="{escape(label)}">\n{STYLE}\n<rect class="bg" width="{W}" height="{H}" rx="12"/>\n'
                + "\n".join(b for b in body if b) + "\n</svg>\n")


if __name__ == "__main__":
    main()
