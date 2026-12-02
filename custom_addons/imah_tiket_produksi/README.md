# Imah Babaturan - Tiket Produksi

Modul kustom yang dibuat dari awal (*custom add-on from scratch*) untuk UC-07
Mengelola Tiket dan Status Pesanan Produksi (FR-08, FR-09). Fitur *Preparation Display*
hanya tersedia di Odoo Enterprise, sehingga modul ini menggantikannya pada Odoo 17 Community.

## Alur

1. Manager mengatur **Tujuan Produksi** (Dapur atau Bar) per cabang beserta kategori menu dan petugasnya.
2. Saat kasir menekan Order di layar POS, item yang dikirim menjadi tiket per tujuan sesuai
   kategori POS menu, sebelum pelanggan membayar. Item yang belum pernah dikirim (mis. pesanan
   kanal eksternal) dibuatkan tiket saat pesanan dibayar. Hanya selisih jumlah yang dibuat,
   sehingga memuat ulang atau mengirim ulang tidak menggandakan tiket.
3. Bagian Produksi membuka **Tiket Produksi** (kanban per tahap, kartu memuat item dan menit
   sejak masuk) lalu menekan Ready, kemudian Completed. Reset mengembalikan tiket
   satu tahap jika salah klik.
4. Tahap hanya boleh berpindah To Cook, Ready, Completed. Lompatan tahap ditolak.
5. Setiap perubahan status tercatat di tab **Riwayat Status** beserta pengguna dan waktunya.
   Rata-rata waktu pengerjaan tampil pada daftar Tujuan Produksi.
6. Saat bahan habis atau menu belum diproduksi, Bagian Produksi membuka **Ketersediaan Menu**
   lalu menekan Tandai Habis. Menu tidak dapat dipesan di kasir maupun pemesanan mandiri (QR)
   sampai Bagian Produksi menekan Tersedia Kembali. Harga dan data menu lain tetap hanya
   diubah Support Manager.

## Pemetaan ke rancangan (MS4)

| Rancangan | Implementasi |
|---|---|
| Kelas TiketProduksi | `imah.tiket.produksi` |
| `buatTiket()`, `teruskanKeTujuan()` | `pos.order._buat_tiket_produksi()`, dipanggil dari `_process_order()` (tombol Order) dan `action_pos_order_paid()` |
| `ubahStatus()` | `imah.tiket.produksi.ubah_status()` |
| Kelas RiwayatStatusTiket | `imah.tiket.produksi.riwayat` |
| `KategoriMenu.aturTujuanProduksi()` | `imah.tujuan.produksi.pos_categ_ids` |
| `PorsiSiapJual.tandaiHabis()`, `MenuCabang.ubahStatusJual()` (F-08) | `product.template.action_imah_tandai_habis()`, `action_imah_tersedia_kembali()` |

## Hak akses

| Group | Hak |
|---|---|
| Tiket Produksi / Bagian Produksi | Melihat dan memperbarui status tiket untuk tujuan yang ditugaskan kepadanya (record rule); menandai menu habis atau tersedia kembali dan membaca kategori POS, tanpa hak ubah data menu lainnya |
| Tiket Produksi / Manager | Mengatur tujuan produksi, melihat semua tiket, membuat tiket manual dari pesanan |

## Test

```
docker compose run --rm web odoo -d odoo_test -i imah_tiket_produksi --test-enable --test-tags /imah_tiket_produksi --stop-after-init
```

Test mencakup pemecahan tiket per tujuan, pencegahan tiket ganda, urutan status dan riwayat,
record rule per petugas, perubahan ketersediaan menu oleh Bagian Produksi, serta validasi
satu kategori untuk satu tujuan per cabang.
