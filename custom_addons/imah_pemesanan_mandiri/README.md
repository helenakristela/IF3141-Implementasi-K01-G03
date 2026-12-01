# Imah Babaturan - Pemesanan Mandiri

Melengkapi menu QR Odoo 17 (UC-05, FR-05) agar sama dengan alur di instance daring.

- Menu QR tampil dalam Bahasa Indonesia (Pesan Sekarang, Bawa Pulang); Bahasa Inggris tetap
  dapat dipilih.
- Pesanan Bawa Pulang meminta jadwal pengambilan (Hari ini/Besok, slot 30 menit pukul
  08.00-21.00, paling cepat 15 menit dari sekarang) serta nama, email, dan telepon pemesan
  sebelum dikirim. Data tampil di formulir dan daftar Orders pada backend POS.
- Server memvalidasi ulang jadwal dan identitas sebelum pesanan dibuat.

## Test

```
docker compose run --rm web odoo -d odoo_test -i imah_pemesanan_mandiri --test-enable --test-tags /imah_pemesanan_mandiri --stop-after-init
```
