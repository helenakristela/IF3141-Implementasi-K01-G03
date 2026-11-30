# Imah Babaturan - Data Induk

Modul data yang memuat konfigurasi Imah Babaturan ke Odoo 17 Community, mengikuti
anjuran tutorial: data bersama tim ditulis sebagai XML di dalam modul, bukan dump database.

## Isi

| File | Isi |
|---|---|
| `data/company.xml` | Nama perusahaan Imah Babaturan, Bandung, Indonesia |
| `data/uom.xml` | Satuan ml (belum tersedia di Odoo 17) |
| `data/pos_category.xml` | Kategori POS Kopi, Non-Kopi, Makanan serta kategori produk Bahan Baku dan Menu |
| `data/warehouse.xml` | Gudang Kebon Bibit (WH) dan Tamansari (TS) |
| `data/partner.xml` | Pemasok CV Kopi Priangan, Toko Susu Lembang (narahubung Pak Asep), Agen LPG Kebon Bibit |
| `data/product.xml` | 8 bahan baku dengan harga acuan pemasok, 7 menu dengan harga jual |
| `data/bom.xml` | Resep Kit Kopi Susu Babaturan, Americano, Cokelat Panas, Roti Bakar Mentega, dan BoM produksi Pisang Goreng Cokelat |
| `data/users.xml` | Akun peran Agus, Budi, Sari, Wulan, Dimas, Rina, Dedi, POS Kebon Bibit, POS Tamansari serta karyawan kasir |
| `data/pos_config.xml` | POS Kebon Bibit dan Tamansari (mode restoran, login karyawan), denah meja, kewenangan Dimas (manager) dan Rina (dasar) |
| `data/tujuan_produksi.xml` | Bar dan Dapur per cabang untuk modul Tiket Produksi |
| `data/stock.xml` | Stok awal bahan per cabang |
| `data/penyesuaian.xml` | Menyamakan mata uang pemasok dan daftar harga ke Rupiah, serta mengaktifkan Units of Measure |

Modul ini bergantung pada `l10n_id` sehingga bagan akun Indonesia dipakai dan mata uang perusahaan menjadi Rupiah.

## Cara memasang

1. Jalankan Odoo sesuai README repository (`docker compose up -d`), lalu login sebagai admin.
2. Aktifkan Developer Mode, buka **Apps**, klik **Update Apps List**.
3. Hapus filter *Apps*, cari **Imah Babaturan - Data Induk**, lalu klik **Activate**.
   Modul Tiket Produksi dan semua modul bawaan yang diperlukan ikut terpasang.

Atau lewat terminal:

```
docker compose run --rm web odoo -d odoo_app -i imah_babaturan_data --stop-after-init
docker compose restart web
```

Pasang modul ini **sebelum** memasang aplikasi akuntansi atau POS secara terpisah. Jika
POS sudah terpasang lebih dulu, bagan akun generik (USD) sudah dimuat dan mata uang tidak
dapat diganti otomatis.

## Kata sandi akun peran

Kata sandi sengaja tidak di-commit. Setelah modul terpasang, admin mengatur kata sandi lewat
**Settings, Users & Companies, Users**, pilih akun, **Action, Change Password**.

## Test

```
docker compose run --rm web odoo -d odoo_test -i imah_babaturan_data --test-enable --test-tags /imah_babaturan_data --stop-after-init
```
