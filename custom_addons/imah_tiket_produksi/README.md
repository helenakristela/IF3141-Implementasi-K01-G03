# Imah Babaturan - Tiket Produksi

Modul kustom yang dibuat dari awal (*custom add-on from scratch*) untuk UC-07
Mengelola Tiket dan Status Pesanan Produksi (FR-08, FR-09). Fitur *Preparation Display*
hanya tersedia di Odoo Enterprise, sehingga modul ini menggantikannya pada Odoo 17 Community.

## Alur

1. Manager mengatur **Tujuan Produksi** (Dapur atau Bar) per cabang beserta kategori menu dan petugasnya.
2. Saat pesanan POS dibayar, sistem memecah item pesanan menjadi tiket per tujuan sesuai kategori POS menu.
3. Bagian Produksi membuka **Tiket Produksi** (tampilan kanban per status) dan menekan **Mulai**, lalu **Selesai**.
4. Status hanya boleh berpindah Belum Diproses, Sedang Diproses, Selesai. Lompatan status ditolak.
5. Setiap perubahan status tercatat di tab **Riwayat Status** beserta pengguna dan waktunya.

## Pemetaan ke rancangan (MS4)

| Rancangan | Implementasi |
|---|---|
| Kelas TiketProduksi | `imah.tiket.produksi` |
| `buatTiket()`, `teruskanKeTujuan()` | `pos.order._buat_tiket_produksi()`, dipanggil dari `action_pos_order_paid()` |
| `ubahStatus()` | `imah.tiket.produksi.ubah_status()` |
| Kelas RiwayatStatusTiket | `imah.tiket.produksi.riwayat` |
| `KategoriMenu.aturTujuanProduksi()` | `imah.tujuan.produksi.pos_categ_ids` |

## Hak akses

| Group | Hak |
|---|---|
| Tiket Produksi / Bagian Produksi | Melihat dan memperbarui status tiket untuk tujuan yang ditugaskan kepadanya (record rule) |
| Tiket Produksi / Manager | Mengatur tujuan produksi, melihat semua tiket, membuat tiket manual dari pesanan |

## Test

```
docker compose run --rm web odoo -d odoo_test -i imah_tiket_produksi --test-enable --test-tags /imah_tiket_produksi --stop-after-init
```

Test mencakup pemecahan tiket per tujuan, pencegahan tiket ganda, urutan status dan riwayat,
record rule per petugas, serta validasi satu kategori untuk satu tujuan per cabang.
