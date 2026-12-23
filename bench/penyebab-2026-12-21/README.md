# Percobaan penyebab model peran menyimpang: scrum-kit S5, instruksi model eksplisit per peran (21 Des 2026)

**Status: hasil mentah dan hitungan, n=4 per kondisi, satu tugas, satu orkestrator. Deskriptif, tanpa uji hipotesis.** Tidak ada kalimat di sini bahwa instruksi model eksplisit membuat sprint lebih baik, lebih murah, atau lebih cepat. Yang diukur hanya satu hal: berapa sesi peran yang berjalan di model lain dari yang diminta.

## 1. Pertanyaan
Pada pembanding D2 (18 sampai 23 Nov 2026), enam dari delapan run scrum-kit S3 dan S5 tidak sah karena satu sesi peran berjalan di model lain dari yang diminta; pada Lanewright 0 dari 9. Dugaan (A13): scrum-kit tidak mematok model per peran saat orkestrator memulai sesi peran. Percobaan ini menguji dugaan itu.

Hipotesis, ditetapkan sebelum data (A15): **HP1**, bila orkestrator diberi instruksi eksplisit model dan effort per peran (kondisi B), jumlah sesi peran dengan model menyimpang per run turun ke 0. **HP2**, tanpa instruksi itu (kondisi A) penyimpangan muncul seperti pada D2. Aturan tafsir dibekukan sebelum data: HP1 didukung bila B menyimpang 0 di 4 dari 4 run dan A menyimpang di sedikitnya 2 dari 4. Bila A tidak menyimpang, percobaan tidak membedakan kondisi; bila B tetap menyimpang, dugaan A13 tidak cukup.

## 2. Desain
- **Tugas:** setelan S5 dari D2 (satu sprint empat item pada repo Go, uji tersembunyi dan grader yang sama).
- **Orkestrator** Claude Haiku 5.5, **peran** Claude Sonnet 5.5, Claude Code 2.1.345, mode izin otomatis.
- **Kondisi A:** scrum-kit v1.5.0 (`cbb7f99`) varian `sk-roles-sonnet`, tanpa perubahan. **Kondisi B:** salinan A dengan `--model <model> --effort medium` pada tiga tempat perintah dispatch ditambah satu kalimat yang mewajibkan keduanya (empat berkas berubah; selisihnya ada di `MODIFICATIONS.txt`). Itu satu-satunya perbedaan.
- **Jadwal:** 8 sel, empat blok ulangan, urutan A dan B diacak di tiap blok dengan benih 229090928, dibekukan sebelum run. Satu jalur, mesin sepi, harness beku.
- **Tagihan:** kredit API (bukan langganan), dengan mode API opt-in di harness (A17). `apiKeySource` tercatat `ANTHROPIC_API_KEY` di semua sel.
- **Ukuran:** jumlah sesi peran dengan model menyimpang per run, dari transkrip sesi peran dan pemeriksa model harness.

## 3. Hasil
Sebelas sel: delapan sel jadwal dan tiga sel ulang (bagian 5). Waktu mulai dalam UTC (WIB dikurangi tujuh jam).

| Sel | Kondisi | Mulai | Menit | Biaya nominal | Sesi peran | Sesi menyimpang | Model menyimpang | Hitungan akhir |
|---|---|---|---|---|---|---|---|---|
| pc-a-1 | A | 04:24 | 19,9 | US$2,12 | 14 | 5 | Haiku 1, Opus 4 | ya |
| pc-b-1 | B | 04:44 | 24,2 | US$1,46 | 13 | 0 | | ya |
| pc-b-2 | B | 05:09 | 25,2 | US$1,39 | 13 | 0 | | ya |
| pc-a-2 | A | 05:35 | 15,4 | US$1,96 | 12 | 4 | Opus 4 | ya |
| pc-b-3 | B | 05:51 | 10,7 | US$0,38 | 3 | 0 | | diganti pcu-b-3 |
| pc-a-3 | A | 06:02 | 6,6 | US$0,42* | 3 | 1 | Opus 1 | diganti pcu-a-3 |
| pc-a-4 | A | 06:10 | 48,1 | US$2,09 | 12 | 4 | Opus 4 | ya |
| pc-b-4 | B | 06:59 | 7,5 | US$0,29 | 3 | 0 | | diganti pcu-b-4 |
| pcu-a-3 | A | 07:56 | 5,5 | US$0,43 | 3 | 1 | Opus 1 | ya |
| pcu-b-4 | B | 08:02 | 7,6 | US$0,40 | 3 | 0 | | ya |
| pcu-b-3 | B | 08:11 | 7,5 | US$0,35* | 3 | 0 | | ya |

Biaya adalah angka nominal harness (harga daftar), bukan tagihan. \*Biaya dua sel ini dikoreksi (bagian 5, A19).

![Sesi peran per run menurut model](img/penyebab-sesi.svg)

**Hitungan akhir (empat sel per kondisi):**
- **Kondisi A:** model menyimpang di **4 dari 4** run (pc-a-1, pc-a-2, pcu-a-3, pc-a-4). Sesi menyimpang 14 dari 41 sesi peran. Model yang menyimpang: Opus 5.5 (13 sesi) dan Haiku 5.5 (1 sesi).
- **Kondisi B:** **0 dari 4** run menyimpang, dengan 13, 13, 3, dan 3 sesi peran (32 sesi, tidak ada yang menyimpang). Semua sesi peran B berjalan di Sonnet 5.5.
- Menurut aturan tafsir yang dibekukan, **HP1 didukung secara formal** (B 0 dari 4, A 4 dari 4 dengan syarat sedikitnya 2).

## 4. Cara membaca, dan batasnya
- **Sisi B tipis.** Hanya dua run B (pc-b-1 dan pc-b-2) berjalan penuh sampai sprint (13 sesi peran). Dua sel B lain berhenti setelah 3 sesi peran. Nol penyimpangan dari 3 sesi lebih lemah daripada nol dari 13.
- **CI tidak berjalan di semua sel.** Job CI tidak pernah mulai, sehingga tidak ada item yang bisa di-merge. Akibatnya: kriteria Definition of Done dan uji tersembunyi (0 di semua sel) **bukan temuan** percobaan ini dan tidak dilaporkan sebagai hasil; dan sel yang orkestratornya berhenti di merge pertama hanya sempat membuka sekitar 3 sesi peran, bukan 12 sampai 14. Kami tidak mencoba mengakali CI.
- **Penyimpangan dari model yang diminta bukan ukuran mutu.** Kami tidak memeriksa apakah sesi yang berjalan di Opus menghasilkan kode yang lebih baik atau lebih buruk, dan tidak menghitung biaya sebagai klaim penghematan.
- **Satu tugas, satu orkestrator (Haiku 5.5), satu model peran (Sonnet 5.5), effort `medium`, n=4.** Percobaan menunjukkan arah untuk dugaan A13; ia tidak menjelaskan mekanisme, tidak menguji model atau tugas lain, dan tidak membuktikan bahwa instruksi eksplisit mencegah penyimpangan pada run yang berjalan penuh.
- Sesi pada satu run tidak independen; jumlah sesi (14 dari 41 lawan 0 dari 32) dilaporkan untuk dibaca, bukan diuji.

## 5. Penyimpangan dari rencana (semua dicatat bertanggal di praregistrasi)
- **A16:** nama sel diganti huruf kecil karena harness menolak huruf besar; jadwal diundi ulang dengan benih dan urutan sama. Mulai 21 Des, bukan 23 sampai 28 Des.
- **A17:** run memakai kredit API, bukan langganan. Mode API opt-in ditambahkan ke harness (pohon harness berganti hash); mode bawaan tetap langganan.
- **A18:** tiga sel yang terpotong CI (pc-a-3, pc-b-3, pc-b-4) diulang sekali, tanpa menunggu CI dibereskan, dengan aturan yang ditetapkan sebelum data: sel ulang menggantikan sel asli dalam hitungan, sel asli tetap dilaporkan, ulang sekali saja. Ketiganya terpotong lagi karena sebab sama.
- **A19 (post hoc):** pemeriksa model harness menghitung sesi peran hanya dari transkrip di folder yang berawalan jalur repo sel. Worktree yang dibuat orkestrator di luar jalur itu tidak terhitung, sehingga `pc-a-3` dan `pcu-b-3` tercatat 0 sesi padahal masing-masing punya 3 (pc-a-3: Sonnet, Sonnet, Opus; pcu-b-3: tiga Sonnet). Seluruh transkrip di jendela kedua lane disisir; sel lain tidak terpengaruh. Harness dan berkas keluarannya tidak diubah; hitungan dibaca ulang dari transkrip dan dilaporkan berdampingan. Skrip biaya memakai jalur yang sama, jadi biaya dua sel itu dikoreksi dengan menambahkan biaya sesi peran dari transkrip.
- **A20 (23 Des 2026):** celah pemeriksa itu ditutup di harness untuk run mendatang: pemeriksa model dan biaya kini ikut membaca transkrip worktree di luar jalur repo, dipilih dari cwd dan jendela waktu sel, dan berhenti dengan galat bila satu transkrip jatuh di jendela dua sel. Diuji pada transkrip nyata kedua sel itu (3 dan 3 sesi). Tidak berlaku surut: angka di tabel tetap angka A19.
- Total biaya nominal setelah koreksi: sekitar US$10,11 untuk delapan sel jadwal dan sekitar US$1,18 untuk tiga sel ulang.

## 6. Lampiran
- `results.tsv`: tabel sebelas sel. `gambar.py` membuat `img/penyebab-sesi.svg` dari berkas itu.
- `lampiran/MODIFICATIONS.txt`: selisih tepat antara kondisi A dan B (turunan scrum-kit v1.5.0, lisensi MIT).
- `lampiran/schedule-penyebab.json`, `schedule-penyebab-ulang.json`, `buat_jadwal_penyebab.py`: jadwal acak yang dibekukan sebelum data dan jadwal ulang A18.
- `lampiran/models_check/<sel>.json`: keluaran mentah pemeriksa model per sel. Untuk `pc-a-3` dan `pcu-b-3` nilainya `role_sessions: 0`, dan itu yang dikoreksi di A19 (bagian 5).

## 7. Yang masih privat
Transkrip mentah dan data mentah run (privat, cadangan terverifikasi). Repo sel di GitHub sudah dihapus setelah dibuktikan ada salinan lain. Percobaan ini tidak mengubah isi rilis scrum-kit atau Lanewright apa pun, dan tidak dipakai sebagai klaim penghematan.
