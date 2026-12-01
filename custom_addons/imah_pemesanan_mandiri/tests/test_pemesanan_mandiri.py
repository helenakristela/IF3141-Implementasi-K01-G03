from datetime import datetime, timedelta

import pytz

from odoo import fields
from odoo.exceptions import ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestPemesananMandiri(TransactionCase):
    def _slot(self, jam, hari=1):
        """Waktu slot (UTC, format ISO dari browser) pada jam lokal cabang."""
        zona = pytz.timezone("Asia/Jakarta")
        sekarang = pytz.utc.localize(fields.Datetime.now()).astimezone(zona)
        lokal = zona.localize(
            datetime.combine(sekarang.date() + timedelta(days=hari), datetime.min.time())
            + timedelta(hours=jam)
        )
        return lokal.astimezone(pytz.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")

    def test_validasi_pengambilan(self):
        Order = self.env["pos.order"]
        nilai = Order._imah_validasi_pengambilan(
            {"waktu_utc": self._slot(10), "nama": "Pelanggan Uji", "telepon": "0812000000", "email": "uji@contoh.test"}
        )
        self.assertEqual(nilai["imah_nama_pelanggan"], "Pelanggan Uji")
        self.assertEqual(nilai["imah_waktu_ambil"].hour, 3)  # 10.00 WIB = 03.00 UTC
        with self.assertRaises(ValidationError):
            Order._imah_validasi_pengambilan({"waktu_utc": self._slot(22), "nama": "A", "telepon": "1"})
        with self.assertRaises(ValidationError):
            Order._imah_validasi_pengambilan({"waktu_utc": self._slot(10, hari=3), "nama": "A", "telepon": "1"})
        with self.assertRaises(ValidationError):
            Order._imah_validasi_pengambilan({"waktu_utc": self._slot(10), "nama": "", "telepon": "1"})

    def test_bahasa_menu_qr(self):
        config = self.env.ref("imah_babaturan_data.pos_config_kebon_bibit")
        self.assertEqual(config.self_ordering_default_language_id.code, "id_ID")
        self.assertTrue(config.self_ordering_takeaway)
        self.assertEqual(config.self_ordering_mode, "mobile")

    def test_pesanan_qr_langsung_jadi_tiket(self):
        config = self.env.ref("imah_babaturan_data.pos_config_kebon_bibit")
        config.open_ui()
        session = config.current_session_id or self.env["pos.session"].create(
            {"config_id": config.id, "user_id": self.env.uid}
        )
        kopi = self.env.ref("imah_babaturan_data.menu_kopi_susu_babaturan")
        order = self.env["pos.order"].create(
            {
                "session_id": session.id,
                "amount_tax": 0, "amount_total": 22000, "amount_paid": 0, "amount_return": 0,
                "lines": [(0, 0, {"product_id": kopi.id, "qty": 1, "price_unit": 22000,
                                  "price_subtotal": 22000, "price_subtotal_incl": 22000})],
            }
        )
        order._imah_kirim_ke_produksi()
        self.assertEqual(order.state, "draft")
        self.assertEqual(
            order.tiket_produksi_ids.tujuan_id,
            self.env.ref("imah_babaturan_data.tujuan_bar_kebon_bibit"),
        )
        order._imah_kirim_ke_produksi()
        self.assertEqual(len(order.tiket_produksi_ids), 1)

    def test_tombol_pesan_sekarang(self):
        config = self.env.ref("imah_babaturan_data.pos_config_kebon_bibit")
        tautan = self.env["pos_self_order.custom_link"].search([("pos_config_ids", "in", config.ids)])
        self.assertIn("Pesan Sekarang", tautan.with_context(lang="id_ID").mapped("name"))
