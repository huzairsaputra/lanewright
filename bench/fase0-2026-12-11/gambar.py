"""Infografis ringkasan publik Fase 0 -> fase0/publik/img/*.svg. Stdlib only.

Pakai: py -I bench/fase0-2026-12-11/gambar.py
Gaya mengikuti gambar bench/ di repo publik (satu SVG, tema terang atau gelap lewat prefers-color-scheme).
Dua seri (Go biru, Rust jingga) memakai slot 1 dan 2 palet referensi dataviz; divalidasi
(scripts/validate_palette.js): terang dan gelap lulus semua cek; kontras jingga terang 2,88:1 sehingga
semua batang dan angka punya label langsung. Status memakai ikon + teks, tidak warna saja.
Angka berasal dari README.md (run 2 bersih; run 1 dicatat sebagai pembanding).
"""
import os
from html import escape

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "img")

STYLE = """<style>
  .bg{fill:#FFFFFF} .fg{fill:#111111} .mu{fill:#6B6B6B} .ln{stroke:#E3E3E3}
  .mk{stroke:#111111} .tile{fill:#F5F5F5} .ref{fill:#9A9A9A}
  .go{fill:#257de0} .rs{fill:#f47230} .goa{fill:#257de0} .rsa{fill:#f47230}
  .good{fill:#0a8a1f} .crit{fill:#dc3c3d} .wh{fill:#FFFFFF;stroke:#FFFFFF}
  text{font-family:Inter,'Helvetica Neue',Arial,sans-serif}
  @media (prefers-color-scheme: dark){
    .bg{fill:#111111} .fg{fill:#F2F2F2} .mu{fill:#9A9A9A} .ln{stroke:#2C2C2C}
    .mk{stroke:#F2F2F2} .tile{fill:#1C1C1C} .ref{fill:#6B6B6B}
    .go{fill:#338ced} .rs{fill:#e76624} .goa{fill:#338ced} .rsa{fill:#e76624}
    .good{fill:#0aac23} .crit{fill:#eb6263} .wh{fill:#111111;stroke:#111111}
  }
</style>"""


def svg(w, h, body, label):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'role="img" aria-label="{escape(label)}">\n{STYLE}\n<rect class="bg" width="{w}" height="{h}" rx="12"/>\n'
            + body + "\n</svg>\n")


def text(x, y, s, cls="fg", size=14, weight=400, anchor="start"):
    return (f'<text x="{x}" y="{y}" class="{cls}" font-size="{size}" font-weight="{weight}" '
            f'text-anchor="{anchor}">{escape(str(s))}</text>')


def mark(x, y, s=0.5):
    """Lane-L Lanewright (brand/LOGO.md)."""
    lines = ((19, 13, 19, 49, 9), (19, 49, 47, 49, 9), (33, 13, 33, 37, 3), (47, 13, 47, 37, 3))
    return "".join(f'<line class="mk" x1="{x + a * s:g}" y1="{y + b * s:g}" x2="{x + c * s:g}" y2="{y + d * s:g}" '
                   f'stroke-width="{w * s:g}" stroke-linecap="round"/>' for a, b, c, d, w in lines)


def head(title, sub):
    return mark(28, 24) + text(76, 52, title, size=24, weight=700) + text(76, 76, sub, "mu", 14)


def ok(cx, cy):
    return (f'<circle class="good" cx="{cx}" cy="{cy}" r="10"/>'
            f'<path class="wh" d="M{cx-5} {cy} L{cx-1.5} {cy+4} L{cx+5} {cy-4}" fill="none" stroke-width="2.2" '
            f'stroke-linecap="round" stroke-linejoin="round"/>')


def bad(cx, cy):
    return (f'<circle class="crit" cx="{cx}" cy="{cy}" r="10"/>'
            f'<path class="wh" d="M{cx-4} {cy-4} L{cx+4} {cy+4} M{cx+4} {cy-4} L{cx-4} {cy+4}" fill="none" '
            f'stroke-width="2.2" stroke-linecap="round"/>')


def hero():
    b = [head("Fase 0: agen mem-port satu laporan PDF ke Go dan Rust",
              "Claude Sonnet 5.5 di Claude Code, data sintetik, 8 kasus uji. Run bersih, n=1 per target.")]
    cards = [("Go", "go", 28, "laravel/go v0.3.0, maroto v2.4.4", ("10,4", "$0,67", "35"), "run 1: 20,4 mnt, $0,78, 41 giliran"),
             ("Rust", "rs", 452, "laravel-rust v0.3.0, printpdf 0.13.1", ("27,2", "$1,10", "56"), "run 1: 38,4 mnt, $1,71, 54 giliran")]
    for name, k, x, lib, vals, r1 in cards:
        b.append(f'<rect class="tile" x="{x}" y="104" width="400" height="236" rx="10"/>')
        b.append(f'<rect class="{k}" x="{x}" y="104" width="8" height="236" rx="4"/>')
        b.append(text(x + 28, 142, name, size=24, weight=700))
        b.append(text(x + 28, 164, lib, "mu", 13))
        for i, (v, lab) in enumerate(zip(vals, ("menit (waktu aktif)", "biaya menurut CLI", "giliran agen"))):
            xx = x + 28 + i * 124
            b.append(text(xx, 222, v, size=32, weight=700))
            b.append(text(xx, 244, lab, "mu", 12))
        b.append(f'<line class="ln" x1="{x+28}" y1="262" x2="{x+372}" y2="262" stroke-width="1"/>')
        b.append(text(x + 28, 286, "0 intervensi manusia, selesai normal", size=13))
        b.append(text(x + 28, 308, r1 + " (tercemar, lihat catatan)", "mu", 12))
    b.append('<rect class="tile" x="28" y="356" width="824" height="48" rx="10"/>')
    b.append(ok(54, 380))
    b.append(text(76, 385, "Isi PDF sama dengan aslinya (Go: kedua penilai; Rust: tidak di pdftotext, lihat gambar 2). 2 rentang ditolak benar.", size=14))
    b.append(text(28, 432, "Angka biaya dari CLI (harga daftar), bukan tagihan. Run 1 kemasukan instruksi pengguna global; run 2 bersih. Deskriptif, bukan perbandingan.", "mu", 12))
    return svg(880, 448, "\n".join(b), "Fase 0: Go 10,4 menit, 0,67 dolar, 35 giliran; Rust 27,2 menit, 1,10 dolar, 56 giliran; keduanya selesai tanpa intervensi; isi PDF sama dengan aslinya menurut pypdf untuk Go dan Rust, sedangkan penilai pdftotext tidak setuju untuk Rust")


def paritas():
    b = [head("Isi PDF sama dengan aslinya, tetapi satu penilai tidak setuju",
              "Tiga cara membaca teks PDF, delapan kasus uji. Dilaporkan berdampingan, tanpa memilih satu angka utama.")]
    cols = [(212, "Go", "go", "kedua penilai"), (432, "Rust", "rs", "penilai pypdf"), (652, "Rust", "rs", "penilai pdftotext")]
    for x, name, k, sub in cols:
        b.append(f'<circle class="{k}" cx="{x+10}" cy="116" r="7"/>')
        b.append(text(x + 26, 121, name, size=15, weight=700))
        b.append(text(x + 26, 139, sub, "mu", 12))
    rows = [("C1", "asli 3 halaman", "0 selisih", "0 selisih", "60 entri hilang"),
            ("C2", "asli 5 halaman", "0 selisih", "0 selisih", "420 entri hilang"),
            ("C3", "asli 35 halaman", "0 selisih", "0 selisih", "2.052 entri hilang"),
            ("C4", "asli 69 halaman", "0 selisih", "0 selisih", "14.364 entri hilang"),
            ("C5", "hasil kosong", "0 selisih", "0 selisih", "0 selisih"),
            ("C12", "asli 5 halaman", "0 selisih", "0 selisih", "240 entri hilang"),
            ("C9", "rentang ditolak", "ditolak benar", "ditolak benar", "ditolak benar"),
            ("C10", "rentang ditolak", "ditolak benar", "ditolak benar", "ditolak benar")]
    y0 = 152
    for i, (c, desc, a, p, d) in enumerate(rows):
        y = y0 + i * 40
        if i % 2 == 0:
            b.append(f'<rect class="tile" x="20" y="{y}" width="840" height="40" rx="6"/>')
        b.append(text(36, y + 25, c, size=14, weight=700))
        b.append(text(76, y + 25, desc, "mu", 13))
        for (x, *_), v in zip(cols, (a, p, d)):
            good = not v.endswith("hilang")
            b.append((ok if good else bad)(x + 10, y + 20))
            b.append(text(x + 30, y + 25, v, "fg" if good else "fg", 13, 400 if good else 700))
    yb = y0 + len(rows) * 40 + 16
    b.append(f'<rect class="tile" x="28" y="{yb}" width="824" height="84" rx="10"/>')
    b.append(text(46, yb + 26, "pdftotext memakai teks pengganti /ActualText dari printpdf (tanpa spasi antar sel) dan terganggu kerning di sekitar spasi.", size=13))
    b.append(text(46, yb + 46, "Pada salinan tanpa keduanya pdftotext lulus 6 dari 6 kasus PDF; pypdf, MuPDF, dan mata melihat tabel yang sama.", size=13))
    b.append(text(46, yb + 68, "Satu entri = satu jam masuk atau pulang seorang pegawai pada satu tanggal. Jumlah halaman dicatat, tidak dinilai.", "mu", 12))
    return svg(880, yb + 100, "\n".join(b), "Paritas isi PDF: Go lulus semua kasus di kedua penilai; Rust lulus semua di penilai pypdf tetapi gagal lima kasus di penilai pdftotext karena sel tabel menempel (penanda ActualText printpdf); dua rentang ditolak dengan benar di semua")


def bars(x, y, vals, scale, kcls, fmt, bh=22, gap=14, lab_w=0):
    out = []
    for i, (lab, v, cls, op) in enumerate(vals):
        yy = y + i * (bh + gap)
        out.append(text(x, yy + 16, lab, "fg", 13))
        w = max(2, v * scale)
        out.append(f'<rect class="{cls}" x="{x+lab_w}" y="{yy}" width="{w:g}" height="{bh}" rx="4" opacity="{op}"/>')
        out.append(text(x + lab_w + w + 8, yy + 16, fmt(v), "fg", 13, 700))
    return out


def efisiensi():
    b = [head("Waktu agen dan jumlah query per laporan",
              "Waktu: tiap run agen, menit aktif. Query: statement data yang dijalankan server per kasus.")]
    b.append(text(28, 118, "Waktu agen (menit)", size=15, weight=700))
    tm = [("Go, run 2", 10.4, "go", 1), ("Go, run 1*", 20.4, "go", 0.4), ("Rust, run 2", 27.2, "rs", 1), ("Rust, run 1*", 38.4, "rs", 0.4)]
    b += bars(28, 134, tm, 6.2, None, lambda v: f"{v:g}".replace(".", ","), lab_w=112)
    b.append(f'<line class="ln" x1="460" y1="106" x2="460" y2="340" stroke-width="1"/>')
    b.append(text(488, 118, "Query data per laporan", size=15, weight=700))
    b.append(text(488, 146, "C1 sampai C4 dan C12 (30 sampai 2.052 baris)", "mu", 12))
    q1 = [("Asli", 6, "ref", 1), ("Go", 4, "go", 1), ("Rust", 4, "rs", 1)]
    b += bars(488, 156, q1, 28, None, lambda v: str(v), bh=20, gap=10, lab_w=56)
    b.append(text(488, 262, "C5 (hasil kosong)", "mu", 12))
    q2 = [("Asli", 4, "ref", 1), ("Go", 2, "go", 1), ("Rust", 2, "rs", 1)]
    b += bars(488, 272, q2, 28, None, lambda v: str(v), bh=20, gap=10, lab_w=56)
    b.append('<rect class="tile" x="28" y="372" width="824" height="52" rx="10"/>')
    b.append(text(46, 396, "Jumlah query tetap dari 30 sampai 2.052 baris: tidak ada satu query per baris (N+1).", size=13))
    b.append(text(46, 414, "Dua pengulangan ukur identik. Yang dihitung hanya statement di server; kesetaraan hasilnya dinilai terpisah.", "mu", 12))
    b.append(text(28, 448, "* Run 1 kemasukan instruksi pengguna global (kondisi tidak bersih); run 2 bersih. n=1 per sel, tidak cukup untuk menyimpulkan penyebab selisih.", "mu", 12))
    return svg(880, 464, "\n".join(b), "Waktu agen: Go 10,4 menit di run 2 dan 20,4 di run 1; Rust 27,2 dan 38,4. Query data per laporan: aplikasi asli 6, Go 4, Rust 4; untuk hasil kosong 4, 2, 2")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, fn in (("fase0-hero", hero), ("fase0-paritas", paritas), ("fase0-efisiensi", efisiensi)):
        with open(os.path.join(OUT, name + ".svg"), "w", encoding="utf-8", newline="\n") as f:
            f.write(fn())
        print(name + ".svg")
