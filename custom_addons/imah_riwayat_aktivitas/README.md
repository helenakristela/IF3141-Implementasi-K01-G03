# Imah Babaturan - Riwayat Aktivitas

Modul untuk UC-03 (FR-18). Menu Riwayat Aktivitas hanya tampil untuk grup
*Riwayat Aktivitas / Pemeriksa* (Agus, Budi, admin).

| Menu | Isi |
|---|---|
| Perubahan Data | Setiap perubahan field yang dilacak: waktu, pengguna, jenis data, data, field, nilai lama, dan nilai baru. Filter Data Menu, Pesanan Pembelian, Transaksi POS, Keuangan; kelompokkan per pengguna atau tanggal. |
| Pergerakan Stok | Riwayat pergerakan stok selesai; kolom Reference memuat alasan penyesuaian. |
| Pesanan POS | Daftar pesanan dengan filter dan kolom Kasir serta filter Refund. |
| Pesanan Pembelian | Daftar PO; chatter memuat perubahan status RFQ, To Approve, dan Purchase Order. |

Harga jual, *Available in POS*, dan *Available in Self Order* pada menu kini dilacak sehingga
perubahan harga dan penandaan menu habis tercatat.

## Test

```
docker compose run --rm web odoo -d odoo_test -i imah_riwayat_aktivitas --test-enable --test-tags /imah_riwayat_aktivitas --stop-after-init
```
