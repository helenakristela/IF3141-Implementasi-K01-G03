from odoo.exceptions import AccessError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestRiwayatAktivitas(TransactionCase):
    """Skenario uji M4 FR-18: empat aktivitas penting dapat ditelusuri."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        ref = cls.env.ref
        cls.agus = ref("imah_babaturan_data.user_agus")
        cls.sari = ref("imah_babaturan_data.user_sari")
        cls.budi = ref("imah_babaturan_data.user_budi")
        cls.rina = ref("imah_babaturan_data.user_rina")
        cls.dimas = ref("imah_babaturan_data.employee_dimas")
        cls.pisang = ref("imah_babaturan_data.menu_pisang_goreng")
        cls.susu = ref("imah_babaturan_data.bahan_susu_segar")
        cls.Riwayat = cls.env["mail.tracking.value"]

    def _simpan(self):
        """Tracking ditulis ketika transaksi akan di-commit, seperti pada setiap aksi UI."""
        self.env.flush_all()
        self.env.cr.precommit.run()

    def test_perubahan_harga_menu(self):
        self.pisang.product_tmpl_id.with_user(self.agus).list_price = 16000
        self._simpan()
        baris = self.Riwayat.with_user(self.agus).search(
            [
                ("imah_res_model", "=", "product.template"),
                ("imah_res_id", "=", self.pisang.product_tmpl_id.id),
                ("imah_field_key", "=", "list_price"),
            ]
        )
        self.assertEqual(len(baris), 1)
        self.assertEqual(baris.imah_pengguna_id, self.agus)
        self.assertTrue(baris.imah_waktu)
        self.assertEqual(baris.old_value_float, 15000)
        self.assertEqual(baris.new_value_float, 16000)
        self.assertIn("16,000", baris.imah_nilai_baru)
        self.assertIn("Pisang Goreng", baris.imah_record_name)

    def test_penyesuaian_stok_dengan_alasan(self):
        gudang = self.env.ref("stock.warehouse0").lot_stock_id
        quant = self.env["stock.quant"].search(
            [("product_id", "=", self.susu.id), ("location_id", "=", gudang.id)]
        )
        awal = quant.quantity
        quant.with_user(self.sari).inventory_quantity = awal - 50
        quant.with_user(self.sari).with_context(
            inventory_name="Tumpah saat penyimpanan"
        ).action_apply_inventory()
        gerak = self.env["stock.move.line"].search(
            [("product_id", "=", self.susu.id), ("reference", "=", "Tumpah saat penyimpanan")]
        )
        self.assertEqual(len(gerak), 1)
        self.assertEqual(gerak.quantity, 50)
        self.assertEqual(gerak.location_id, gudang)
        self.assertEqual(gerak.create_uid, self.sari)

    def test_refund_dapat_difilter_per_kasir(self):
        config = self.env.ref("imah_babaturan_data.pos_config_kebon_bibit")
        config.open_ui()
        session = config.current_session_id or self.env["pos.session"].create(
            {"config_id": config.id, "user_id": self.env.uid}
        )
        session.set_cashbox_pos(0, "Saldo awal uji")
        refund = self.env["pos.order"].create(
            {
                "session_id": session.id,
                "employee_id": self.dimas.id,
                "amount_tax": 0,
                "amount_total": -15000,
                "amount_paid": 0,
                "amount_return": 0,
                "lines": [
                    (0, 0, {"product_id": self.pisang.id, "qty": -1, "price_unit": 15000,
                            "price_subtotal": -15000, "price_subtotal_incl": -15000})
                ],
            }
        )
        hasil = self.env["pos.order"].search(
            [("employee_id", "=", self.dimas.id), ("amount_total", "<", 0)]
        )
        self.assertEqual(hasil, refund)

    def test_persetujuan_pembelian_tercatat(self):
        po = (
            self.env["purchase.order"]
            .with_user(self.sari)
            .create(
                {
                    "partner_id": self.env.ref("imah_babaturan_data.partner_kopi_priangan").id,
                    "order_line": [
                        (0, 0, {"product_id": self.env.ref("imah_babaturan_data.bahan_kopi_arabika").id,
                                "product_qty": 5000, "price_unit": 250, "taxes_id": False})
                    ],
                }
            )
        )
        self._simpan()
        po.with_user(self.sari).button_confirm()
        self._simpan()
        self.assertEqual(po.state, "to approve")
        po.with_user(self.budi).button_approve()
        self._simpan()
        self.assertEqual(po.state, "purchase")
        status = self.Riwayat.with_user(self.budi).search(
            [
                ("imah_res_model", "=", "purchase.order"),
                ("imah_res_id", "=", po.id),
                ("imah_field_key", "=", "state"),
            ],
            order="id",
        )
        self.assertEqual(
            [(s.imah_pengguna_id, s.old_value_char, s.new_value_char) for s in status],
            [
                (self.sari, "RFQ", "To Approve"),
                (self.budi, "To Approve", "Purchase Order"),
            ],
        )
        # Owner bukan administrator, tetapi kolom daftar riwayat tetap dapat dibaca.
        kolom = status.with_user(self.budi).read(
            ["imah_waktu", "imah_pengguna_id", "imah_model_name", "imah_record_name",
             "imah_field_name", "imah_nilai_lama", "imah_nilai_baru"]
        )
        self.assertEqual(kolom[1]["imah_nilai_baru"], "Purchase Order")

    def test_kasir_tidak_dapat_melihat_riwayat(self):
        menu = self.env["ir.ui.menu"].with_user(self.rina)._visible_menu_ids()
        self.assertNotIn(self.env.ref("imah_riwayat_aktivitas.menu_riwayat_root").id, menu)
        self.assertNotIn(self.env.ref("purchase.menu_purchase_root").id, menu)
        self.assertNotIn(self.env.ref("stock.menu_stock_root").id, menu)
        with self.assertRaises(AccessError):
            self.env["purchase.order"].with_user(self.rina).search([])
        with self.assertRaises(AccessError):
            self.Riwayat.with_user(self.rina).search([])
