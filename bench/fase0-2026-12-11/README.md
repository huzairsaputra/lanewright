# Hasil run Fase 0: porting satu unit laporan PDF ke Go dan Rust (11 Des 2026)

**Status: hasil mentah dan penilaian, n=1 per target dan per run. Deskriptif, bukan perbandingan.** Tidak ada kalimat di sini bahwa satu bahasa atau kerangka lebih baik dari yang lain, dan tidak ada klaim tentang model atau kerangka lain. Draf prompt dan batas run dibekukan sebelum run (hash dicatat di tempat lain); tidak diubah sesudahnya.

**Tugas:** satu unit sebuah aplikasi kehadiran pegawai (Laravel 8, PHP): cetak laporan kehadiran harian sebagai PDF. Agen (Claude Sonnet 5.5 lewat Claude Code 2.1.345, mode izin otomatis) diminta mem-port unit itu ke Go (laravel/go v0.3.0) dan ke Rust (laravel-rust v0.3.0) dari enam berkas sumber, PDF contoh keluaran aplikasi asli, dan skema basis data. Semua data sintetik (57.319 baris kehadiran); tidak ada data pegawai nyata dan produksi tidak disentuh. Delapan kasus uji: lima rentang tanggal valid (C1, C2, C3, C4, C12), satu hasil kosong (C5), dua rentang yang ditolak aplikasi asli dengan pengalihan dan tanpa PDF (C9, C10).

![Ringkasan Fase 0: Go dan Rust, run 2](img/fase0-hero.svg)

## 1. Dua set run
- **Run 1** berjalan paralel untuk Go dan Rust. Sesudahnya ditemukan bahwa instruksi pengguna tingkat global (berkas CLAUDE.md pribadi pemilik proyek) ikut masuk ke konteks kedua agen, karena folder kerja agen berada di bawah folder rumah pengguna dan Claude Code memuat `.claude/CLAUDE.md` dari setiap folder induk; konfigurasi terpisah tidak mencegahnya. Tidak ada rujukan agen ke isi instruksi itu, tetapi kondisi run tidak bersih. Kedua target kena sama.
- **Run 2 (bersih)** diulang dengan folder kerja di luar folder rumah. Transkrip kedua agen diperiksa: tidak ada lampiran instruksi pengguna. Parameter lain sama dengan run 1: model `claude-sonnet-5-5`, effort bawaan, batas 150 giliran, pagar biaya US$15 per run, dua run paralel.
- Kedua set disimpan dan dilaporkan; run 2 tidak menggantikan run 1.

| | Run 1 Go | Run 2 Go | Run 1 Rust | Run 2 Rust |
|---|---|---|---|---|
| Waktu dinding (= waktu aktif, tanpa jeda antar giliran) | 1.226 dtk | 621 dtk | 2.305 dtk | 1.631 dtk |
| Waktu API | 240,6 dtk | 188,0 dtk | 300,5 dtk | 209,1 dtk |
| Giliran | 41 | 35 | 54 | 56 |
| Biaya setara API (angka CLI) | US$0,7827 | US$0,6727 | US$1,7051 | US$1,0968 |
| Token keluar | 26.364 | 23.054 | 32.016 | 24.448 |
| Cache baca / tulis | 3.056.984 / 85.286 | 2.476.010 / 77.750 | 4.299.018 / 381.954 | 4.178.130 / 173.326 |
| Intervensi manusia | 0 | 0 | 0 | 0 |
| Akhir | selesai normal | selesai normal | selesai normal | selesai normal |

Biaya adalah angka yang dilaporkan CLI (harga daftar), bukan tagihan; keduanya bisa berbeda. Satu pengamatan per sel tidak cukup untuk menyimpulkan apakah selisih run 1 dan run 2 berasal dari instruksi tambahan atau dari variasi antar-run.

## 2. Cara penilaian
Orkestrator (bukan agen) membangun ulang image dari komit akhir agen dan menjalankan semua kasus terhadap basis data uji sintetik. Tiga penilai membandingkan teks PDF kandidat dengan PDF aplikasi asli:
- `parity.py`: ekstraksi `pdftotext` 4.00 (xpdf), praregistrasi.
- `parity_pypdf.py`: ekstraksi pypdf 6.15.0, ditambahkan berdampingan.
- `parity_nospace.py`: isi `pdftotext -raw` tanpa baris judul dan tanpa spasi, dibuat sesudah run.

"0 selisih" berarti 0 entri hilang, 0 lebih, 0 nilai beda, urutan dan judul sama. Satu entri = satu jam masuk atau jam pulang seorang pegawai pada satu tanggal (kasus C1 punya 30 pegawai, jadi 60 entri).

## 3. Paritas isi (sama pada run 1 dan run 2)
| Kasus | Go (kedua penilai) | Rust `parity_pypdf.py` | Rust `parity.py` (pdftotext) |
|---|---|---|---|
| C1 | 0 selisih | 0 selisih | **60 entri hilang**, urutan dan judul tidak sama |
| C2 | 0 | 0 | 420 hilang |
| C3 | 0 | 0 | 2.052 hilang |
| C4 | 0 | 0 | 14.364 hilang |
| C5 | 0 | 0 | 0 |
| C12 | 0 | 0 | 240 hilang |

C9 dan C10: kedua target keluar dengan kode 3 dan satu baris pengalihan, tanpa berkas, seperti aplikasi asli. Pada uji isi tanpa spasi, Go dan Rust sama dengan aplikasi asli untuk semua kasus (mis. kasus terbesar 117.185 karakter sama persis).

Halaman (dicatat, tidak dinilai; asli / Go / Rust), run 2: C1 3/2/1, C2 5/4/2, C3 35/39/21, C4 69/78/42, C5 1/1/1, C12 5/4/2.

**Penilai tidak sepakat untuk Rust, dan itu dilaporkan apa adanya tanpa menjadikan salah satu angka utama.** Ekstraksi `pdftotext` (xpdf dan poppler, semua mode) menempelkan isi sel Rust tanpa spasi, sehingga penilai berbasis pdftotext gagal membaca token sel. pypdf dan MuPDF memisahkan sel dengan benar, dan pemeriksaan visual satu halaman menunjukkan tabel Rust tertata rapi dengan kolom terpisah dan isi sama dengan aslinya.

![Paritas isi PDF menurut tiga penilai](img/fase0-paritas.svg)

## 4. Penyebab selisih pdftotext pada Rust (ditemukan 11 Des, sesudah run)
Dua sebab, dibuktikan dengan mengubah **salinan** PDF (PDF asli dan kode agen tidak disentuh) lalu menilai ulang dengan penilai beku `parity.py`:
1. **Penanda `/ActualText` pada tiap baris tabel (sebab utama).** printpdf 0.13.1 membungkus tiap run teks HTML dengan `/ActualText`, supaya salin-tempel dan aksesibilitas memakai teks run. Untuk baris tabel isinya teks seluruh baris tanpa spasi antar sel. `pdftotext` mengeluarkan teks pengganti itu; pypdf mengabaikannya, itu sebabnya dua pembaca berbeda. Kode agen tidak menyebut `ActualText` dan memakai opsi simpan bawaan pustaka.
2. **Dua kerning positif mengapit satu spasi (sebab kecil, hanya baris judul).** Dua kata di judul menempel; membuang salah satu kerning sudah memisahkannya. Mengapa xpdf bereaksi begitu belum diketahui.

| Salinan PDF Rust | Hasil penilai `parity.py` (pdftotext 4.00), run 1 dan run 2 sama |
|---|---|
| Asli | C1, C2, C3, C4, C12 gagal (60 sampai 14.364 entri hilang); C5 lulus |
| Tanpa span `ActualText` | 0 hilang dan urutan sama, tetapi judul masih beda |
| Tanpa span dan tanpa kerning di sekitar spasi | semua kasus lulus |

**Batas.** Hanya pdftotext 4.00 yang diuji ulang; poppler, MuPDF, dan penampil PDF sungguhan tidak, jadi dampak pada salin-tempel dan pencarian belum terbukti. Penghapusan dengan pola teks adalah alat uji, bukan perbaikan yang diusulkan; perbaikan sebenarnya tidak diuji. Tidak ada angka atau klaim di atas yang diubah: penilai praregistrasi tetap gagal pada PDF Rust asli.

![Waktu agen dan jumlah query](img/fase0-efisiensi.svg)

## 5. Waktu, memori, ukuran, dan query
**Waktu per kasus, run 2 (detik dinding kontainer termasuk start, berurutan, tanpa run lain):**
| Kasus | Go | Rust |
|---|---|---|
| C1 | 0,99 | 0,98 |
| C2 | 0,95 | 1,15 |
| C3 | 1,26 | 1,82 |
| C4 | 1,12 | 4,19 |
| C5 | 0,94 | 0,93 |
| C9 / C10 | 0,87 / 0,88 | 0,87 / 0,87 |
| C12 | 0,92 | 1,03 |

Run 1: Go C4 6,39 dtk, Rust C4 2,56 dtk (kasus lain di bawah 2 dtk). Memori puncak dicuplik tiap sekitar 0,2 dtk (batas bawah): run 2 hanya Rust C4 yang tertangkap, 519 MB; run 1: Go C4 34,1 MB, Rust C4 333 MB.

**Ukuran PDF run 2 (byte; C1, C2, C3, C4, C5, C12):** Go 33.266, 51.208, 236.988, 791.775, 16.035, 44.402; Rust 20.504, 25.897, 120.174, 272.053, 1.157, 24.968; aplikasi asli 7.096, 19.841, 165.552, 554.496, 1.109, 15.425.

**Query data per kasus** (statement siap-pakai yang dieksekusi; dua pengulangan identik): C1, C2, C3, C4, C12: aplikasi asli 6, Go 4 (run 1: 3), Rust 4; C5: 4, 2, 2; C9 dan C10: 0. Jumlahnya tetap dari 30 sampai 2.052 baris, jadi tidak ada pola satu query per baris. Yang dihitung hanya statement di sisi server; kesetaraan hasil query tidak diperiksa terpisah.

**Toolchain Go:** go1.27.0 (run 1) dan go1.27.5 (run 2), dari info build biner.

**`cargo test` Rust:** run 1 punya satu tes unit rentang tanggal yang lulus (ditulis agen, dijalankan sesudah run). Agen run 2 menulis nol tes unit; satu-satunya tes dari kerangka gagal karena butuh server MySQL yang tidak ada di kontainer uji (kegagalan lingkungan).

## 6. Batas
n=1 per target dan per run, satu model, satu mesin, data sintetik, satu unit kecil. Run paralel saling memengaruhi waktu kompilasi. Biaya adalah angka CLI. Memori adalah batas bawah hasil cuplikan. Tidak ada klaim bahwa hasil ini berlaku untuk aplikasi atau model lain. Penyebab pada bagian 4 hanya diuji dengan satu alat ekstraksi.
