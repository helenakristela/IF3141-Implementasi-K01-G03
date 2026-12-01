# Imah Babaturan - Keuangan dan Laporan

Modul untuk UC-12 (FR-16) dan UC-13 (FR-17). Odoo 17 Community tidak memiliki widget
rekonsiliasi bank maupun laporan laba rugi (keduanya fitur Enterprise), sehingga keduanya
dibuat di modul ini. Menu: Keuangan & Laporan.

## F-12 Keuangan dan Rekonsiliasi

- Menu dijual dengan PPN 11% termasuk harga (salinan pajak l10n_id 12% Non-Luxury Good,
  tarif efektif 11%). Total pesanan tidak berubah; jurnal sesi POS memisahkan pendapatan dan
  PPN keluaran.
- Jurnal sesi POS, refund, dan tagihan pemasok memakai alur standar Odoo. Produk biaya
  Gas LPG dicatat ke akun Biaya Gas LPG (63110090).
- Rekonsiliasi Kanal Online: pilih kanal (GoFood/GrabFood), isi dana masuk, klik
  *Ambil Piutang Terbuka*, lalu *Reconcile*. Modul membentuk jurnal di jurnal kanal
  (debit bank, debit Biaya Komisi Kanal Online 65110110 untuk selisih, kredit piutang),
  mencocokkan piutang, serta mencatat petugas dan waktu. *Batalkan (Koreksi)* membalik jurnal
  tanpa menghapusnya dan wajib disertai alasan.
- Komisi kanal (%) diatur di metode pembayaran POS; nilai contoh 20%.
- Wulan (Finance) diberi hak *Show Full Accounting Features*.

## F-13 Laporan

| Menu | Sumber | Keterangan |
|---|---|---|
| Penjualan | `report.pos.order` | Per cabang dan tanggal, sudah termasuk PPN dan refund |
| Penjualan per Kanal | `pos.payment` | Per metode pembayaran dan cabang |
| Performa Menu | `report.pos.order` | Porsi dan nilai per menu |
| Laba Rugi | `imah.laporan.laba.rugi` (view SQL) | Pendapatan positif, beban negatif; total = laba bersih |

Semua laporan dapat diunduh ke .xlsx melalui tombol unduh pada tampilan pivot atau Export
pada tampilan daftar.

## Test

Test mengulang skenario M4 FR-16 dan FR-17: empat transaksi sesi Kebon Bibit (termasuk refund
dan GoFood), penutupan sesi, tagihan gas, rekonsiliasi GoFood Rp67.200 terhadap Rp84.000,
laporan penjualan Rp202.000, dan laba rugi.

```
docker compose run --rm web odoo -d odoo_test -i imah_keuangan --test-enable --test-tags /imah_keuangan --stop-after-init
```
