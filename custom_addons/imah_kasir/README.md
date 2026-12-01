# Imah Babaturan - Otorisasi Kasir

Pada Odoo 17 Community, kasir berkewenangan Basic tetap dapat melakukan refund dan menghapus
pesanan. Modul ini membatasi keduanya untuk karyawan berkewenangan Advanced (SPV Kasir)
atau pengguna POS Administrator, sesuai FR-04 dan `Pembayaran.otorisasiKoreksi()`.

- Layar kasir: tombol Refund dan hapus pesanan menampilkan pesan *Perlu SPV Kasir* jika kasir
  aktif bukan SPV. Kasir berganti petugas dengan mengklik namanya di kanan atas.
- Server: pesanan refund dari kasir tanpa kewenangan ditolak.
- Denah bawaan bernama perusahaan dilepas dari POS Kebon Bibit dan Tamansari sehingga kasir hanya melihat denah cabang.
