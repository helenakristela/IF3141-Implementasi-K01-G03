# Sistem Informasi Operasional Imah Babaturan

Tugas Besar IF3141 Sistem Informasi, Kelompok **G03**, Kelas **K01**.

| NIM | Nama |
|---|---|
| 13524034 | Jason Edward Salim |
| 13524058 | Muhammad Naufal Romi Annafi |
| 13524064 | Stefani Angeline Oroh |
| 13524076 | Fayyaz Akmal Lauda |
| 13524109 | Helena Kristela Sarhawa |

**Nama sistem:** Sistem Informasi Operasional Imah Babaturan
**Nama perusahaan:** Warung Kopi Imah Babaturan

## Deskripsi sistem

Warung Kopi Imah Babaturan adalah rumah makan bergaya masakan rumahan di Bandung yang berdiri sejak 2015. Usaha ini kini punya dua cabang, Kebon Bibit dan Tamansari. Pesanan datang dari kasir, dari pelanggan yang memesan sendiri di meja, dan dari GoFood serta GrabFood. Sebelum sistem ini dibuat, pesanan ke bar dan dapur, stok bahan, pembelian ke pemasok, dan rekap penjualan per kanal dicatat terpisah. Akibatnya menu yang sudah habis masih bisa dipesan, pembelian besar tidak selalu melewati persetujuan Owner, dan selisih dana dari platform online sulit ditelusuri.

Sistem ini dibangun di atas Odoo 17 Community dan menyatukan alur tersebut. Kasir mencatat pesanan di Point of Sale, lalu pesanan otomatis dipecah menjadi tiket Bar dan Dapur yang diproses Bagian Produksi. Bagian Produksi dapat menandai menu habis sehingga menu itu langsung tidak bisa dipesan di kasir maupun di menu QR. Stok bahan berkurang sesuai resep, pembelian Rp1.000.000 ke atas menunggu persetujuan Owner, dan bagian keuangan merekonsiliasi pencairan GoFood dan GrabFood serta membaca laporan penjualan dan laba rugi. Semua perubahan penting tercatat di Riwayat Aktivitas beserta pengguna dan waktunya.

## Modul

| Modul | Jenis | Fitur |
|---|---|---|
| `imah_tiket_produksi` | **Custom Add-On From Scratch** | F-07, F-08: model baru tiket produksi, baris tiket, riwayat status, dan tujuan Bar/Dapur. Tiket dibuat saat Order ditekan di kasir, lalu bergerak dari To Cook ke Ready ke Completed. Layar Ketersediaan Menu untuk menandai menu habis |
| `imah_babaturan_data` | Data dan konfigurasi | F-01 sampai F-03: cabang, akun peran, kategori, menu, bahan, pemasok, resep, POS, Self-Ordering, stok awal, logo |
| `imah_kasir` | Modifikasi `point_of_sale` | F-04: refund dan pembatalan pesanan hanya oleh SPV Kasir, denah meja per cabang |
| `imah_pemesanan_mandiri` | Modifikasi `pos_self_order` | F-05: menu QR berbahasa Indonesia, jadwal pengambilan Bawa Pulang, tiket langsung ke Bar/Dapur |
| `imah_kanal_eksternal` | Modifikasi dan model baru | F-04, F-06: metode pembayaran kasir, pesanan GoFood/GrabFood, transaksi historis OPaper/ShopeeFood |
| `imah_persediaan` | Modifikasi `stock` | F-09: alasan bahan terbuang (Scrap Reason) |
| `imah_pengadaan` | Modifikasi `purchase` | F-10, F-11: reorder rule, persetujuan pembelian Rp1.000.000, konfirmasi pemasok |
| `imah_keuangan` | Modifikasi dan model baru | F-12, F-13: PPN, rekonsiliasi kanal online, laporan penjualan, performa menu, laba rugi |
| `imah_riwayat_aktivitas` | Modifikasi `mail` | F-14: riwayat perubahan data, stok, POS, dan pembelian |

`imah_tiket_produksi` hanya bergantung pada `point_of_sale` dan `mail`. Seluruh model, view, aturan akses, dan alurnya ditulis sendiri oleh kelompok.

## Cara menjalankan

Prasyarat: Docker Desktop (atau Docker Engine dengan Compose) dan Git. Pastikan Docker sudah menyala dan port 8069 kosong.

### 1. Clone repository

```bash
git clone https://github.com/helenakristela/IF3141-odoo-K01-G03.git
cd IF3141-odoo-K01-G03
```

![Hasil clone](docs/readme/01-clone.png)

### 2. Buat file `.env`

```bash
cp .env.example .env        # Windows Command Prompt: copy .env.example .env
```

Nilai bawaan sudah cukup untuk mencoba. `IMAH_DEMO_PASSWORD` adalah kata sandi semua akun peran.

![Isi .env](docs/readme/02-env.png)

### 3. Nyalakan Odoo dan PostgreSQL

```bash
docker compose up -d
```

Pada start pertama Odoo membuat database `odoo_app`. Tunggu sampai http://localhost:8069 menampilkan halaman login (sekitar satu menit) sebelum lanjut ke langkah 4.

![Hasil docker compose up](docs/readme/03-up.png)

### 4. Pasang semua modul Imah Babaturan

```bash
docker compose run --rm web odoo -d odoo_app -i imah_babaturan_data,imah_kasir,imah_pemesanan_mandiri,imah_kanal_eksternal,imah_persediaan,imah_pengadaan,imah_keuangan,imah_riwayat_aktivitas --stop-after-init
```

`imah_tiket_produksi` ikut terpasang sebagai dependensi. Proses ini memakan waktu satu sampai tiga menit dan selesai dengan baris `Modules loaded` lalu `Initiating shutdown`.

![Hasil instalasi modul](docs/readme/04-install.png)

### 5. Siapkan kata sandi akun peran

```bash
./scripts/siapkan_akun_demo.sh        # Windows Command Prompt: scripts\siapkan_akun_demo.cmd
```

Skrip ini memberi kata sandi dari `IMAH_DEMO_PASSWORD` ke sembilan akun peran dan mengatur zona waktu ke Asia/Jakarta. Hasil yang benar diakhiri `9 akun peran siap dipakai.`

![Hasil skrip akun](docs/readme/05-akun.png)

### 6. Muat ulang server web

```bash
docker compose restart web
```

Langkah ini wajib. Tanpa restart, server yang sudah berjalan sejak langkah 3 belum memuat modul baru dan browser menampilkan galat `Cannot find mail.action_discuss in this registry`.

![Hasil restart web](docs/readme/06-restart.png)

### 7. Buka halaman login

Buka http://localhost:8069. Halaman login menampilkan logo Warung Kopi Imah Babaturan.

![Halaman login](docs/readme/07-login.png)

### 8. Masuk sebagai administrator

Masuk dengan `admin` / `admin`. Klik ikon menu di kiri atas. Daftar aplikasi memuat Tiket Produksi, Point of Sale, Keuangan & Laporan, Riwayat Aktivitas, Purchase, Inventory, dan Manufacturing.

![Menu aplikasi administrator](docs/readme/08-beranda.png)

## Akun untuk mencoba setiap peran

Semua akun peran memakai kata sandi **`imah2026`** (nilai `IMAH_DEMO_PASSWORD` di `.env`).

| Peran | Login | Kata sandi | Yang bisa dicoba |
|---|---|---|---|
| Administrator | `admin` | `admin` | Seluruh aplikasi dan pengaturan |
| Support Manager | `agus@imahbabaturan.test` | `imah2026` | Semua modul operasional, master data, Riwayat Aktivitas |
| Owner | `budi@imahbabaturan.test` | `imah2026` | Menyetujui pembelian, laporan keuangan, Riwayat Aktivitas |
| Operational Staff | `sari@imahbabaturan.test` | `imah2026` | Membuat pesanan pembelian, stok, bahan terbuang |
| Finance | `wulan@imahbabaturan.test` | `imah2026` | Rekonsiliasi kanal online, jurnal, laporan penjualan dan laba rugi |
| SPV Kasir | `dimas@imahbabaturan.test` | `imah2026` | Kasir, refund, dan pembatalan pesanan |
| Kasir | `rina@imahbabaturan.test` | `imah2026` | Kasir tanpa hak refund |
| Bagian Produksi | `dedi@imahbabaturan.test` | `imah2026` | Tiket Bar/Dapur, Ketersediaan Menu |
| Perangkat kasir Kebon Bibit | `pos.kebonbibit@imahbabaturan.test` | `imah2026` | Kasir cabang Kebon Bibit |
| Perangkat kasir Tamansari | `pos.tamansari@imahbabaturan.test` | `imah2026` | Kasir cabang Tamansari |

Akun di atas khusus untuk pengujian lokal. Ganti kata sandi bila sistem dipasang di server lain.

## Skenario uji singkat

Skenario berikut dijalankan berurutan pada database hasil langkah 1 sampai 8.

**Kasir mencatat pesanan (Rina).** Buka Point of Sale, pilih Kebon Bibit, lalu Open Session. Pilih kasir Rina (Kasir), pilih meja 1, tambahkan Americano dan Pisang Goreng, tekan Order, lalu Payment, Tunai, Validate.

![Pembayaran berhasil di kasir](docs/readme/peran-rina-pos.png)

**Tiket Bar dan Dapur (Dedi).** Buka Tiket Produksi. Pesanan tadi terpecah menjadi tiket Bar untuk Americano dan tiket Dapur untuk Pisang Goreng. Tekan Ready untuk memindahkan tiket.

![Tiket produksi](docs/readme/peran-dedi-tiket.png)

**Menu habis (Dedi).** Buka Tiket Produksi, Ketersediaan Menu, lalu tekan Tandai Habis pada Roti Bakar Mentega. Untuk melihat menu QR, masuk sebagai admin, buka Point of Sale, Configuration, Settings, pilih Kebon Bibit, lalu klik Preview Web interface. Menu yang sedang terbuka langsung menampilkan Out of stock, dan menu yang dibuka ulang tidak lagi memuat Roti Bakar Mentega.

![Tandai habis](docs/readme/peran-dedi-habis.png)

<img src="docs/readme/qr-menu-habis.png" alt="Menu QR menampilkan Out of stock" width="300">

**Persetujuan pembelian (Sari lalu Budi).** Sebagai Sari, buka Purchase, New, pilih pemasok CV Kopi Priangan, tambahkan Kopi Arabika Bubuk dengan total Rp1.000.000 atau lebih, lalu Confirm Order. Status berhenti di To Approve dan Sari tidak punya tombol Approve. Masuk sebagai Budi, buka pesanan yang sama, lalu tekan Approve Order.

![Pesanan disetujui Owner](docs/readme/peran-budi-persetujuan.png)

**Riwayat aktivitas (Budi).** Buka Riwayat Aktivitas, Perubahan Data. Setiap langkah di atas tercatat dengan pengguna, waktu, nilai lama, dan nilai baru.

![Riwayat aktivitas](docs/readme/peran-budi-riwayat.png)

**Keuangan (Wulan).** Tutup dulu sesi kasir dari Point of Sale dengan menghitung kas yang diterima, agar jurnal penjualan terposting. Setelah itu buka Keuangan & Laporan untuk Rekonsiliasi Kanal Online, Laporan Penjualan, Performa Menu, dan Laba Rugi.

## Menjalankan test

```bash
docker compose run --rm web odoo -d odoo_test --without-demo=all -i imah_babaturan_data,imah_kasir,imah_pemesanan_mandiri,imah_kanal_eksternal,imah_persediaan,imah_pengadaan,imah_keuangan,imah_riwayat_aktivitas,imah_tiket_produksi --test-enable --test-tags /imah_babaturan_data,/imah_kasir,/imah_pemesanan_mandiri,/imah_kanal_eksternal,/imah_persediaan,/imah_pengadaan,/imah_keuangan,/imah_riwayat_aktivitas,/imah_tiket_produksi --stop-after-init
```

Hasil yang diharapkan: `0 failed, 0 error(s) of 47 tests`. Jalankan pada database baru tanpa data demo, karena beberapa test menghitung stok dan pendapatan dari data awal. Di Git Bash, awali perintah dengan `MSYS_NO_PATHCONV=1` agar `/imah_...` tidak diubah menjadi path Windows.

## Perintah lain

| Keperluan | Perintah |
|---|---|
| Lihat log | `docker compose logs -f web` |
| Berhenti (data tetap) | `docker compose down` |
| Berhenti dan **menghapus data** | `docker compose down -v` |
| Setelah mengubah Python | `docker compose restart web` |
| Upgrade modul | `docker compose run --rm web odoo -d odoo_app -u nama_modul --stop-after-init` lalu `docker compose restart web` |
| Backup database | `./scripts/export_db.sh` (Windows: `scripts\export_db.cmd`) |
| Restore database | `./scripts/import_db.sh` (Windows: `scripts\import_db.cmd`) |

Catatan:

- Gunakan `docker compose run --rm web odoo ...`, bukan `exec`. Hanya `run` yang melewati entrypoint yang memasang koneksi database dari `.env`.
- Perubahan file XML dan Python dimuat ulang otomatis (`--dev=reload,xml`). Perubahan model (field baru) tetap perlu upgrade modul.
- Backup menyimpan dump database dan filestore ke `dump/` (tidak di-commit). Restore **menimpa** database `ODOO_DB_NAME`. Jika restore gagal, skrip berhenti dengan kode error dan `web` dibiarkan mati. Dump harus dipulihkan ke nama database yang sama dengan saat di-export, karena filestore Odoo disimpan per nama database.

## Struktur folder

| Path | Isi |
|---|---|
| `custom_addons/` | Modul Imah Babaturan dan modul contoh `starter_cats` (di-mount ke `/mnt/extras-addons`) |
| `config/odoo.conf` | Konfigurasi Odoo untuk development |
| `config/odoo.prod.conf.example` | Contoh konfigurasi deployment (tidak dipakai compose) |
| `docs/readme/` | Tangkapan layar untuk README ini |
| `dump/` | Hasil backup (di-ignore git) |
| `scripts/` | Skrip akun peran, backup, dan restore (`.sh` dan `.cmd`) |
| `DATA.md` | Pemetaan data pribadi |
| `.env.example` | Contoh variabel lingkungan, salin ke `.env` |

## IDE dan lint

Salin source Odoo agar editor bisa autocomplete (sekitar 70 MB, folder di-ignore git):

```bash
mkdir .odoo-src
docker compose run --rm -T --no-deps --entrypoint tar web cf - -C /usr/lib/python3/dist-packages --exclude=static --exclude=i18n --exclude=i18n_extra --exclude='l10n_*' --exclude='*.po' --exclude='*.pot' --exclude=demo --exclude=__pycache__ odoo | tar xf - -C .odoo-src
```

Lalu tambahkan `{ "python.analysis.extraPaths": ["./.odoo-src"] }` di pengaturan VS Code. Lint memakai Python 3.11:

```bash
python3.11 -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pylint --rcfile=.pylintrc custom_addons/imah_tiket_produksi
```

## Troubleshooting

- **`Cannot find mail.action_discuss in this registry`**: modul dipasang saat web berjalan. Jalankan `docker compose restart web`.
- **Port 8069 terpakai**: ubah `ODOO_PORT` di `.env`, lalu `docker compose up -d`.
- **Docker belum menyala**: jalankan Docker Desktop dulu.
- **`variable is missing a value`**: `.env` belum dibuat.
- **Akun peran tidak bisa masuk**: jalankan ulang langkah 5.
- **Skrip `.sh` error `Permission denied` atau `\r`**: jalankan `chmod +x scripts/*.sh` dan pastikan file memakai LF (`.gitattributes` sudah mengaturnya, clone ulang bila perlu).
- **Windows**: gunakan skrip `.cmd` dari Command Prompt, atau jalankan `.sh` di Git Bash atau WSL.

## Keamanan

Konfigurasi di repository ini untuk development lokal. Kredensial dibaca dari `.env`, database tidak membuka port ke host, dan `admin_passwd` (master password database manager) sengaja tidak diset. Untuk deployment, mulai dari `config/odoo.prod.conf.example` (set `admin_passwd`, `list_db = False`, `proxy_mode`, worker, batas memori), jangan memakai `--dev`, dan ganti kata sandi `admin` serta semua akun peran.

## Kesimpulan dan saran

Sistem ini memenuhi kebutuhan utama Imah Babaturan dalam satu tempat. Pesanan dari kasir, meja, dan platform online sampai ke Bar dan Dapur sebagai tiket, menu habis langsung tertutup di kasir dan menu QR, pembelian besar melewati persetujuan Owner, dan bagian keuangan bisa merekonsiliasi dana kanal online serta membaca laba rugi tanpa rekap manual. Pemisahan hak akses per peran juga membatasi kasir dan staf hanya pada pekerjaannya, sementara Owner dapat menelusuri setiap perubahan lewat Riwayat Aktivitas.

Untuk pengembangan berikutnya, kami menyarankan integrasi langsung dengan API GoFood dan GrabFood agar pesanan online tidak perlu dicatat ulang, notifikasi stok minimum lewat WhatsApp ke Operational Staff, dan dasbor perbandingan kinerja antar cabang. Sebelum dipakai di operasional nyata, sistem perlu dipasang di server dengan konfigurasi deployment dan kata sandi baru untuk setiap akun.
