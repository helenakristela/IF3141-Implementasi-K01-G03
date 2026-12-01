from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestPengadaan(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.sari = cls.env.ref("imah_babaturan_data.user_sari")
        cls.budi = cls.env.ref("imah_babaturan_data.user_budi")
        cls.pemasok = cls.env.ref("imah_pengadaan.partner_pemasok_uji_a")
        cls.tepung = cls.env.ref("imah_babaturan_data.bahan_tepung_terigu")

    def _buat_po(self, harga):
        return (
            self.env["purchase.order"]
            .with_user(self.sari)
            .create(
                {
                    "partner_id": self.pemasok.id,
                    "order_line": [
                        (0, 0, {"product_id": self.tepung.id, "product_qty": 1, "price_unit": harga, "taxes_id": False})
                    ],
                }
            )
        )

    def test_batas_stok_kebon_bibit(self):
        """Replenishment menyarankan pembelian sampai batas maksimum."""
        saran = {}
        for kode in ("bahan_roti_tawar", "bahan_mentega", "bahan_bubuk_cokelat", "bahan_kopi_arabika"):
            op = self.env.ref(f"imah_pengadaan.orderpoint_kb_{kode}")
            self.assertEqual(op.trigger, "manual")
            self.assertNotEqual(op.create_uid, self.env.ref("base.user_root"))
            saran[kode] = op.qty_to_order
        self.assertEqual(saran["bahan_roti_tawar"], 72)
        self.assertEqual(saran["bahan_mentega"], 2090)
        self.assertEqual(saran["bahan_bubuk_cokelat"], 1425)
        self.assertEqual(saran["bahan_kopi_arabika"], 0)

    def test_persetujuan_di_atas_batas(self):
        po = self._buat_po(1200000)
        po.with_user(self.sari).button_confirm()
        self.assertEqual(po.state, "to approve")
        po.with_user(self.budi).button_approve()
        self.assertEqual(po.state, "purchase")

    def test_di_bawah_batas_langsung_po(self):
        po = self._buat_po(400000)
        po.with_user(self.sari).button_confirm()
        self.assertEqual(po.state, "purchase")

    def test_acknowledge_tercatat(self):
        po = self._buat_po(200000)
        po.button_confirm()
        # Pada UI, pembuatan PO dan Acknowledge terjadi pada transaksi terpisah.
        self.env.flush_all()
        self.env.cr.precommit.run()
        po.with_user(self.sari).action_acknowledge()
        self.assertTrue(po.mail_reception_confirmed)
        # Nilai tracking ditulis saat transaksi akan di-commit.
        self.env.flush_all()
        self.env.cr.precommit.run()
        tracking = self.env["mail.tracking.value"].search(
            [
                ("mail_message_id.model", "=", "purchase.order"),
                ("mail_message_id.res_id", "=", po.id),
                ("field_id.name", "=", "mail_reception_confirmed"),
            ]
        )
        self.assertEqual(tracking.mapped("new_value_integer"), [1])
