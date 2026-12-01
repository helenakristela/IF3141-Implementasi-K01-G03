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
