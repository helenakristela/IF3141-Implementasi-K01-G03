import json

from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestTiketProduksi(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        grp_user = cls.env.ref("imah_tiket_produksi.group_produksi_user")
        cls.petugas_bar = cls.env["res.users"].create(
            {
                "name": "Petugas Bar",
                "login": "petugas_bar",
                "groups_id": [(6, 0, [grp_user.id])],
            }
        )
        cls.petugas_dapur = cls.env["res.users"].create(
            {
                "name": "Petugas Dapur",
                "login": "petugas_dapur",
                "groups_id": [(6, 0, [grp_user.id])],
            }
        )
        cls.config = cls.env["pos.config"].create({"name": "POS Uji Tiket"})
        cls.kat_kopi = cls.env["pos.category"].create({"name": "Kopi Uji"})
        cls.kat_makanan = cls.env["pos.category"].create({"name": "Makanan Uji"})
        cls.bar = cls.env["imah.tujuan.produksi"].create(
            {
                "name": "Bar Uji",
                "jenis": "bar",
                "pos_config_id": cls.config.id,
                "pos_categ_ids": [(6, 0, cls.kat_kopi.ids)],
                "user_ids": [(6, 0, cls.petugas_bar.ids)],
            }
        )
        cls.dapur = cls.env["imah.tujuan.produksi"].create(
            {
                "name": "Dapur Uji",
                "jenis": "dapur",
                "pos_config_id": cls.config.id,
                "pos_categ_ids": [(6, 0, cls.kat_makanan.ids)],
                "user_ids": [(6, 0, cls.petugas_dapur.ids)],
            }
        )
        cls.kopi = cls.env["product.product"].create(
            {
                "name": "Kopi Uji",
                "list_price": 22000,
                "available_in_pos": True,
                "pos_categ_ids": [(6, 0, cls.kat_kopi.ids)],
            }
        )
        cls.pisang = cls.env["product.product"].create(
            {
                "name": "Pisang Uji",
                "list_price": 15000,
                "available_in_pos": True,
                "pos_categ_ids": [(6, 0, cls.kat_makanan.ids)],
            }
        )
        cls.config.open_ui()
        cls.session = cls.config.current_session_id
        cls.order = cls.env["pos.order"].create(
            {
                "session_id": cls.session.id,
                "amount_tax": 0,
                "amount_total": 37000,
                "amount_paid": 0,
                "amount_return": 0,
                "lines": [
                    (
                        0,
                        0,
                        {
                            "product_id": cls.kopi.id,
                            "qty": 1,
                            "price_unit": 22000,
                            "price_subtotal": 22000,
                            "price_subtotal_incl": 22000,
                        },
                    ),
                    (
                        0,
                        0,
                        {
                            "product_id": cls.pisang.id,
                            "qty": 2,
                            "price_unit": 7500,
                            "price_subtotal": 15000,
                            "price_subtotal_incl": 15000,
                        },
                    ),
                ],
            }
        )

    def _bayar(self, order):
        order.add_payment(
            {
                "pos_order_id": order.id,
                "amount": order.amount_total,
                "payment_method_id": self.config.payment_method_ids[0].id,
            }
        )
        order.action_pos_order_paid()

    def test_tiket_dipecah_per_tujuan(self):
        self._bayar(self.order)
        tikets = self.order.tiket_produksi_ids
        self.assertEqual(len(tikets), 2)
        bar = tikets.filtered(lambda t: t.tujuan_id == self.bar)
        dapur = tikets.filtered(lambda t: t.tujuan_id == self.dapur)
        self.assertEqual(bar.line_ids.product_id, self.kopi)
        self.assertEqual(dapur.line_ids.product_id, self.pisang)
        self.assertEqual(dapur.line_ids.qty, 2)
        self.assertTrue(all(t.state == "baru" for t in tikets))

    def test_tiket_tidak_dobel(self):
        self._bayar(self.order)
        self.order._buat_tiket_produksi()
        self.assertEqual(len(self.order.tiket_produksi_ids), 2)

    def test_urutan_status_dan_riwayat(self):
        self._bayar(self.order)
        tiket = self.order.tiket_produksi_ids.filtered(
            lambda t: t.tujuan_id == self.bar
        )
        with self.assertRaises(UserError):
            tiket.action_selesai()  # baru tidak boleh langsung selesai
        tiket.with_user(self.petugas_bar).action_mulai()
        self.assertEqual(tiket.state, "diproses")
        self.assertTrue(tiket.waktu_mulai)
        tiket.with_user(self.petugas_bar).action_selesai()
        self.assertEqual(tiket.state, "selesai")
        with self.assertRaises(UserError):
            tiket.action_mulai()  # tiket selesai tidak dapat diproses ulang
        riwayat = tiket.riwayat_ids.sorted("id")
        self.assertEqual(riwayat.mapped("status_baru"), ["baru", "diproses", "selesai"])
        self.assertEqual(riwayat[-1].user_id, self.petugas_bar)

    def test_petugas_hanya_melihat_tiket_tujuannya(self):
        self._bayar(self.order)
        tiket_bar = self.order.tiket_produksi_ids.filtered(
            lambda t: t.tujuan_id == self.bar
        )
        terlihat = (
            self.env["imah.tiket.produksi"]
            .with_user(self.petugas_dapur)
            .search([("pos_order_id", "=", self.order.id)])
        )
        self.assertEqual(terlihat.tujuan_id, self.dapur)
        with self.assertRaises(AccessError):
            tiket_bar.with_user(self.petugas_dapur).read(["name"])

    def test_kategori_tidak_boleh_ganda_per_cabang(self):
        with self.assertRaises(ValidationError):
            self.dapur.pos_categ_ids = [(4, self.kat_kopi.id)]

    def _kirim(self, order, items):
        """Meniru tombol Order di layar kasir: item yang dikirim disimpan pada
        last_order_preparation_change lalu pesanan draf disinkronkan."""
        perubahan = {
            f"uuid-{i} - ": {"product_id": produk.id, "name": produk.name, "note": "", "quantity": qty}
            for i, (produk, qty) in enumerate(items)
        }
        order.last_order_preparation_change = json.dumps(perubahan)
        return order._buat_tiket_produksi(sumber="kirim")

    def test_tiket_dibuat_saat_kirim_sebelum_bayar(self):
        self._kirim(self.order, [(self.kopi, 1)])
        self.assertEqual(self.order.state, "draft")
        self.assertEqual(self.order.tiket_produksi_ids.tujuan_id, self.bar)
        # Kirim ulang tanpa perubahan (mis. layar dimuat ulang) tidak menggandakan tiket.
        self._kirim(self.order, [(self.kopi, 1)])
        self.assertEqual(len(self.order.tiket_produksi_ids), 1)
        # Tambahan item hanya membuat tiket untuk selisihnya.
        baru = self._kirim(self.order, [(self.kopi, 1), (self.pisang, 2)])
        self.assertEqual(baru.tujuan_id, self.dapur)
        self.assertEqual(baru.line_ids.qty, 2)
        # Saat dibayar tidak ada tiket tambahan karena semua item sudah dikirim.
        self._bayar(self.order)
        self.assertEqual(len(self.order.tiket_produksi_ids), 2)

    def test_reset_dan_ringkasan(self):
        self._bayar(self.order)
        tiket = self.order.tiket_produksi_ids.filtered(lambda t: t.tujuan_id == self.dapur)
        self.assertEqual(tiket.ringkasan_item, "2x Pisang Uji")
        with self.assertRaises(UserError):
            tiket.action_reset()
        tiket.action_mulai()
        tiket.action_selesai()
        self.assertTrue(tiket.waktu_selesai)
        tiket.action_reset()
        self.assertEqual(tiket.state, "diproses")
        self.assertFalse(tiket.waktu_selesai)
        self.assertEqual(
            tiket.riwayat_ids.sorted("id").mapped("status_baru"),
            ["baru", "diproses", "selesai", "diproses"],
        )
        self.assertEqual(dict(tiket._fields["state"].selection)["baru"], "To Cook")

    def test_ketersediaan_menu_oleh_bagian_produksi(self):
        menu = self.pisang.product_tmpl_id
        kasir = self.env["res.users"].create(
            {
                "name": "Kasir Uji",
                "login": "kasir_uji_ketersediaan",
                "groups_id": [(6, 0, self.env.ref("point_of_sale.group_pos_user").ids)],
            }
        )
        # Bagian Produksi tidak memiliki hak ubah produk secara umum.
        with self.assertRaises(AccessError):
            menu.with_user(self.petugas_dapur).write({"list_price": 1})
        # Namun dapat menandai menu habis lalu tersedia kembali.
        menu.with_user(self.petugas_dapur).action_imah_tandai_habis()
        self.assertFalse(menu.available_in_pos)
        if "self_order_available" in menu._fields:
            self.assertFalse(menu.self_order_available)
        menu.with_user(self.petugas_dapur).action_imah_tersedia_kembali()
        self.assertTrue(menu.available_in_pos)
        self.assertEqual(menu.list_price, 15000)
        # Pengguna di luar Bagian Produksi ditolak.
        with self.assertRaises(AccessError):
            menu.with_user(kasir).action_imah_tandai_habis()
        self.assertTrue(menu.available_in_pos)
        # Daftar Ketersediaan Menu dapat dibaca petugas.
        daftar = self.env["product.template"].with_user(self.petugas_dapur).search(
            [("pos_categ_ids", "!=", False)]
        )
        self.assertIn(menu, daftar)
        # Dibaca seperti oleh tampilan daftar, termasuk nama kategori POS.
        daftar.web_read(
            {
                "name": {},
                "pos_categ_ids": {"fields": {"display_name": {}}},
                "available_in_pos": {},
            }
        )
