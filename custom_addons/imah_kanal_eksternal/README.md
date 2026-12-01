# Imah Babaturan - Kanal Eksternal

Pindahan model Studio dari instance daring (`x_penerimaan_transaksi`, `x_transaksi_historis`)
menjadi modul Odoo 17 Community untuk UC-06 (FR-06, FR-07).

## Fitur

| Menu (Point of Sale, Kanal Eksternal) | Isi |
|---|---|
| Pesanan Eksternal | Simulasi pesanan GoFood/GrabFood. Pesanan valid langsung menjadi POS Order berstatus Paid dengan metode pembayaran kanal, tiket Bar/Dapur (modul Tiket Produksi), dan picking bahan sesuai BoM. Pesanan tidak valid berstatus Ditolak, pesanan berulang berstatus Duplikat. |
| Transaksi Historis | Pencatatan manual ShopeeFood dan impor CSV OPaper. Hanya dicatat sebagai data penjualan, tanpa POS Order, tiket, atau perpindahan stok. Duplikat, kode cabang, dan kode produk yang salah ditolak. |

Kode cabang: `KB` (Kebon Bibit), `TS` (Tamansari). Kode produk: `AMERICANO`, `KOPI_SUSU`,
`COKELAT_PANAS`, `PISANG_GORENG`, `PISANG_GORENG_COKELAT`, `ROTI_BAKAR_MENTEGA`.
`KOPI-SUSU-BABATURAN` diterima sebagai alias untuk berkas OPaper.

Modul juga membuat jurnal GoFood (`GOF`) dan GrabFood (`GRF`), akun bank 11120007/11120008,
akun piutang 11230001/11230002, serta metode pembayaran GoFood dan GrabFood pada kedua POS.
Pembayaran kanal dicatat sebagai piutang sampai dana pencairan direkonsiliasi (lihat modul
Keuangan).

Pesanan eksternal memerlukan sesi POS cabang yang sudah dibuka.

## Test

```
docker compose run --rm web odoo -d odoo_test -i imah_kanal_eksternal --test-enable --test-tags /imah_kanal_eksternal --stop-after-init
```
