# Imah Babaturan - Persediaan

Pelengkap UC-09 (FR-11) untuk Odoo 17 yang belum memiliki alasan scrap.

- Field Scrap Reason pada formulir Scrap (Bahan rusak/lembap, Kedaluwarsa, Tumpah/jatuh,
  Gagal produksi). Daftar alasan diatur di Inventory, Configuration, Scrap Reasons.
- Alasan ikut tercatat pada referensi pergerakan stok, mis. `SP/00002 - Bahan rusak/lembap`,
  sehingga tampil di Moves History.
- Jumlah scrap nol atau negatif ditolak.

## Test

```
docker compose run --rm web odoo -d odoo_test -i imah_persediaan --test-enable --test-tags /imah_persediaan --stop-after-init
```
