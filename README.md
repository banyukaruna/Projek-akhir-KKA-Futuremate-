# FutureMate

FutureMate membantu siswa mengelola kegiatan belajar dan merencanakan masa depan.
Migrasi antarmuka web dilakukan bertahap pada branch `streamlit-migration`;
aplikasi CustomTkinter di `gui/` tetap tersedia dan tidak diganti.

## Aplikasi desktop

Persyaratan: Python 3.9 atau lebih baru.

```powershell
python -m pip install -r requirements.txt
python -m gui.app
```

Versi CLI tetap dapat dijalankan dengan `python main.py`. Data desktop di
`data/data.json` dan katalog lama tidak dihapus atau dimigrasikan otomatis.

## Aplikasi web (Tahap 2–3)

Aplikasi Streamlit menampilkan halaman masuk dan pendaftaran secara terpisah;
navigasi aplikasi baru tersedia setelah autentikasi. Lima halaman utamanya
adalah dashboard, tugas dan jadwal, nilai akademik, eksplorasi RIASEC beserta
katalog/favorit, serta portofolio akademik. Models dan services domain dipakai
bersama; akses data siswa berada di repository SQLAlchemy dan setiap operasi
memverifikasi principal serta membatasi query pada student yang terikat ke akun.
Antarmuka CustomTkinter di `gui/` tetap dipertahankan sebagai jalur lama.
Layout web menyesuaikan laptop/desktop, tablet, dan ponsel; navigasi memakai
sidebar yang dapat dilipat, kolom beradaptasi dengan lebar layar, dan ringkasan
data menggunakan kartu agar tidak memerlukan tabel lebar.
Dashboard merangkum tiga prestasi berpenghargaan terbaik, rata-rata nilai,
progres aktivitas, dan hingga lima agenda terdekat yang dapat ditandai selesai.
Pemilih tema Streamlit memakai tujuh palet bersama GUI: Gelap Elegan, Cerah
Sejuk, Laut Dalam, Matahari Terbenam, Hutan Hijau, Malam Kosmik, dan Cyberpunk
Neon.
Tema Cerah Sejuk memakai warna teks sekunder, status, peringatan, batas
komponen, dan isi tabel dengan kontras lebih tinggi untuk meningkatkan keterbacaan.
Tombol lima halaman memenuhi lebar sidebar dan melipat sidebar setelah dipilih;
caret pada pemilih tema disembunyikan tanpa menghilangkan fungsi dropdown.

### Audit penyimpanan

- `data/jurusan_minat.json` dan `data/jurusan.json` adalah katalog referensi
  statis yang dibundel bersama kode. Katalog tidak menyimpan data pribadi dan
  dapat tetap berupa JSON pada Community Cloud.
- `data/data.json` adalah penyimpanan desktop lama. Audit lokal menemukan lima
  profil murid dengan nilai, tugas/target, portofolio, riwayat/jawaban RIASEC,
  favorit, serta preferensi jadwal. File tetap dipertahankan untuk GUI desktop;
  aplikasi web tidak membacanya sebagai penyimpanan dan tidak mengimpornya
  otomatis. Profil lama tidak memiliki pengenal akun web, jadi pemindahan
  memerlukan pencocokan dan persetujuan manual.
- Data aktif web berada di PostgreSQL: akun dan hash password di `users`,
  profil di `students`, nilai di `nilai`, tugas di `items`, jadwal di
  `schedule_entries`, hasil/jawaban RIASEC di tabel masing-masing, favorit di
  `favorite_majors`, dan prestasi di `portofolio`. Preferensi jadwal dan
  snapshot hasil tes boleh berbentuk JSON di kolom database; itu bukan file
  lokal dan tetap terkait dengan `student_id`.
- URL database harus diberikan melalui `DATABASE_URL` atau Streamlit Secrets.
  Aplikasi sekarang gagal saat mulai jika URL tidak tersedia, alih-alih diam-
  diam membuat SQLite lokal. File SQLite hanya boleh dipilih secara eksplisit
  untuk pengembangan lokal.

### Menjalankan secara lokal

```powershell
python -m pip install -r requirements.txt
$env:DATABASE_URL = "sqlite:///futuremate_local.db"
# Jalankan satu kali saja untuk database baru dan kosong:
python -m web.db.init_schema --confirm-empty-database
```

Atur URL di terminal yang sama sebelum inisialisasi dan menjalankan aplikasi.
Ganti URL SQLite dengan URL database yang dituju jika memakai backend lain.
Setelah schema berhasil dibuat, jangan jalankan perintah inisialisasi lagi.
Jalankan aplikasi dengan:

```powershell
python -m streamlit run web/app.py --server.port 8502
```

Port `8502` dapat diganti jika sedang digunakan. Setelah perubahan kode,
hentikan server lama dengan `Ctrl+C` lalu jalankan ulang agar semua modul
Python dimuat dari versi terbaru. Jangan menyalin prompt PowerShell `>>` sebagai
bagian perintah.

Perintah pembuatan schema hanya bekerja jika database kosong dan tidak
dijalankan otomatis oleh aplikasi. Untuk memakai PostgreSQL secara lokal,
atur URL PostgreSQL dan `FUTUREMATE_ENV=production` sebelum setup agar
perlindungan konfigurasi produksi ikut aktif.

Jika sudah memiliki database PostgreSQL Fase 1, buat backup terlebih dahulu
lalu tinjau dan jalankan secara manual
[`001_student_feature_support.postgresql.sql`](web/db/migrations/001_student_feature_support.postgresql.sql).
Skrip itu hanya menambah schema untuk target nilai, preferensi/jadwal, dan
riwayat tes; skrip tidak memigrasikan data JSON atau mengubah rekaman siswa.
Pembuatan schema kosong dan SQL tersebut tidak dijalankan otomatis. Untuk
SQLite lama belum disediakan skrip upgrade otomatis; gunakan database kosong
baru atau siapkan perubahan schema secara manual setelah backup.

Jalankan tes dengan:

```powershell
python -m unittest discover -s tests
```

### PostgreSQL dan Streamlit Community Cloud

PostgreSQL adalah target produksi. Aplikasi membaca URL dari environment
`DATABASE_URL` atau Streamlit secrets berikut:

```toml
[database]
url = "postgresql://<user>:<password>@<host>:<port>/<database>"

[app]
environment = "production"
```

Jangan commit `secrets.toml` atau kredensial. Pada Streamlit Community Cloud,
masukkan nilai tersebut melalui pengaturan Secrets deployment, pilih
`web/app.py` sebagai entry point, lalu siapkan database/schema kosong sebelum
akun pertama dibuat. Untuk setup manual dari PowerShell, atur `DATABASE_URL`
dan `FUTUREMATE_ENV=production`, lalu jalankan perintah `init_schema` di atas
hanya pada database kosong. Perintah ini menolak database yang sudah berisi
tabel dan tidak memigrasikan data JSON.

Supabase layak dievaluasi sebagai penyedia PostgreSQL: koneksinya kompatibel
dengan SQLAlchemy/psycopg2 dan aplikasi meminta SSL. Sebelum produksi, pemilik
proyek masih perlu memilih jenis koneksi/pooler yang sesuai untuk Streamlit
Cloud, menguji batas koneksi dan ketersediaan jaringan, meninjau kebijakan
backup, serta menentukan kebijakan Row Level Security. Tidak ada akun
Supabase yang dibuat dan tidak ada data atau kredensial online yang diubah
oleh implementasi ini.

### Batas keamanan dan migrasi

- Password disimpan sebagai bcrypt hash; password minimal 8 karakter dan
  maksimal 72 byte UTF-8 sesuai batas bcrypt.
- Streamlit menyimpan token sesi opak; database menyimpan hash token, masa
  berlaku, dan status pencabutan. Token diverifikasi dari database.
- Repository menurunkan `student_id` dari sesi terverifikasi dan memfilter
  semua akses data siswa menurut pemiliknya.
- Database app belum memiliki kebijakan PostgreSQL RLS. Jangan memberi
  database app akses administratif yang tidak diperlukan; siapkan dan uji RLS
  sebelum membuka akses produksi di luar jalur repository aplikasi.
- Belum ada sinkronisasi atau migrasi `data/data.json`; data desktop tetap
  lokal dan terpisah.

## Struktur kode

- `gui/`: aplikasi CustomTkinter yang dipertahankan.
- `models/`, `services/`, `data/`: model, aturan bisnis, dan katalog/data lama.
- `web/app.py`, `web/views/`, `web/components/`: entry point, halaman fitur,
  navigasi, dan presentasi Streamlit.
- `web/auth/`, `web/config.py`: autentikasi database-backed dan konfigurasi.
- `web/db/`: model persistence, repository terisolasi, setup schema kosong,
  serta skrip perubahan schema PostgreSQL manual.
- `web/use_cases/`: orkestrasi use-case web di atas domain models/services.
- `services/progres_belajar.py`: helper framework-independent untuk sinkronisasi
  status tugas/jadwal dan ringkasan aktivitas.
- `tests/`: tes autentikasi, isolasi repository/use-case, serialisasi, serta
  layanan domain.

### Cakupan dan batas yang masih ada

- Database produksi tetap PostgreSQL; belum ada koneksi langsung ke Supabase
  atau database online yang dilakukan dalam implementasi ini.
- PostgreSQL Row Level Security, rate limiting login, verifikasi email, dan
  pemulihan password belum disiapkan. Repository tetap menjadi batas isolasi
  aplikasi, bukan pengganti kebijakan database.
- Data desktop di `data/data.json` tidak diimpor. Akun web menyimpan data baru
  secara terpisah.
- Tes legacy `test_penjadwalan.py` masih gagal di tahap import karena meminta
  `Ujian` dari `models.item`; model yang tersedia adalah `PersiapanUjian`.
