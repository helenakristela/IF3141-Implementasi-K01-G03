# Imah Babaturan - Pengadaan

Pengaturan pengadaan dari instance daring untuk UC-10 dan UC-11 (FR-13 sampai FR-15).

- Pemasok Uji A (data simulasi).
- Aturan pemesanan ulang manual untuk enam bahan di gudang Kebon Bibit (Min/Max sama dengan
  instance daring). Inventory, Operations, Replenishment menyarankan 72 Roti Tawar, 2.090 g
  Mentega, dan 1.425 g Bubuk Cokelat dari stok awal.
- Persetujuan dua tahap: pesanan Rp1.000.000 atau lebih berstatus To Approve sampai disetujui
  pengguna Purchase Administrator (Budi).
- Tombol Acknowledge pada Purchase Order untuk mencatat konfirmasi pemasok. Odoo 17 tidak
  memiliki tombol ini; perubahan "Dikonfirmasi Pemasok" tercatat di chatter.

Aturan pemesanan ulang dibuat atas nama admin karena Odoo 17 menghapus aturan manual milik
superuser setelah tombol Order Once dipakai.

## Test

```
docker compose run --rm web odoo -d odoo_test -i imah_pengadaan --test-enable --test-tags /imah_pengadaan --stop-after-init
```
