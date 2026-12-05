from odoo.exceptions import ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestKanalEksternal(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.kb = cls.env.ref("imah_babaturan_data.pos_config_kebon_bibit")
        cls.ts = cls.env.ref("imah_babaturan_data.pos_config_tamansari")
        cls.gofood = cls.env.ref("imah_kanal_eksternal.metode_gofood")
        # Sama seperti kasir membuka sesi dan mengisi saldo awal kas.
        cls.kb.open_ui()
        session = cls.kb.current_session_id or cls.env["pos.session"].create(
            {"config_id": cls.kb.id, "user_id": cls.env.uid}
        )
        session.set_cashbox_pos(0, "Saldo awal uji")
        cls.Penerimaan = cls.env["imah.penerimaan.transaksi"]
        cls.Historis = cls.env["imah.transaksi.historis"]

    def _terima(self, **vals):
        data = {
            "name": "TEST-POS-001",
            "channel": "gofood",
            "external_id": "GF-TEST-001",
            "branch_code": "KB",
            "product_code": "AMERICANO",
            "quantity": 1,
            "total": 18000,
            "confirmed": True,
        }
        data.update(vals)
        return self.Penerimaan.create(data)

    def test_setup_kanal(self):
        self.assertEqual(self.gofood.journal_id.code, "GOF")
        self.assertTrue(self.gofood.outstanding_account_id.reconcile)
        self.assertIn(self.gofood, self.kb.payment_method_ids)
        self.assertIn(self.gofood, self.ts.payment_method_ids)
        self.assertEqual(self.kb.imah_kode_cabang, "KB")

    def test_pesanan_valid_menjadi_pos_order(self):
        rec = self._terima()
        self.assertEqual(rec.processing_status, "done", rec.processing_message)
        order = rec.pos_order_id
        self.assertEqual(order.state, "paid")
        self.assertTrue(order.pos_reference.startswith("F06-GOFOOD-GF-TEST-001 "))
        # Layar Orders di kasir harus dapat memuat pesanan kanal (uid POS terbaca).
        self.assertTrue(order._export_for_ui(order)["uid"])
        self.assertEqual(order.payment_ids.payment_method_id, self.gofood)
        self.assertEqual(order.amount_total, 18000)
        # Americano diarahkan ke Bar Kebon Bibit.
        self.assertEqual(
            order.tiket_produksi_ids.tujuan_id,
            self.env.ref("imah_babaturan_data.tujuan_bar_kebon_bibit"),
        )
        # Bahan berkurang sesuai BoM melalui picking POS.
        kopi = self.env.ref("imah_babaturan_data.bahan_kopi_arabika")
        moves = order.picking_ids.move_ids.filtered(lambda m: m.product_id == kopi)
        self.assertEqual(sum(moves.mapped("quantity")), 18)

    def test_kasir_mencatat_pesanan_kanal(self):
        # Kasir tidak punya hak baca tiket produksi, tetapi tetap dapat mencatat
        # pesanan GoFood dan tiketnya tetap dibuat.
        rina = self.env.ref("imah_babaturan_data.user_rina")
        rec = self.Penerimaan.with_user(rina).create(
            {
                "name": "TEST-POS-KASIR",
                "channel": "gofood",
                "external_id": "GF-TEST-KASIR",
                "branch_code": "KB",
                "product_code": "AMERICANO",
                "quantity": 1,
                "total": 18000,
                "confirmed": True,
            }
        )
        self.assertEqual(rec.processing_status, "done", rec.processing_message)
        self.assertTrue(rec.sudo().pos_order_id.tiket_produksi_ids)

    def test_duplikat_ditolak(self):
        self._terima(external_id="GF-TEST-002", product_code="KOPI_SUSU", total=22000)
        dup = self._terima(
            name="TEST-DUPLIKAT", external_id="GF-TEST-002", product_code="KOPI_SUSU", total=22000
        )
        self.assertEqual(dup.processing_status, "duplicate")
        self.assertEqual(
            self.env["pos.order"].search_count(
                [("pos_reference", "=like", "F06-GOFOOD-GF-TEST-002 %")]
            ),
            1,
        )

    def test_validasi_masukan(self):
        self.assertEqual(
            self._terima(external_id="X1", product_code="PRODUK_INVALID").processing_message,
            "Kode produk tidak dikenali.",
        )
        self.assertEqual(
            self._terima(external_id="X2", branch_code="XX").processing_message,
            "Kode cabang tidak dikenali.",
        )
        self.assertEqual(
            self._terima(external_id="X3", total=20000).processing_status, "rejected"
        )
        self.assertEqual(
            self._terima(external_id="X4", branch_code="TS").processing_message,
            "Tidak ada sesi POS aktif.",
        )
        ditolak = self._terima(external_id="X5", confirmed=False)
        self.assertEqual(ditolak.processing_status, "rejected")
        # Setelah pembayaran dikonfirmasi, transaksi diproses ulang otomatis.
        ditolak.confirmed = True
        self.assertEqual(ditolak.processing_status, "done")

    def test_transaksi_historis(self):
        pindah_sebelum = self.env["stock.move"].search_count([])
        tx = self.Historis.create(
            {
                "name": "ShopeeFood uji",
                "kanal_penjualan": "shopeefood",
                "id_transaksi_eksternal": " sf-uji-001 ",
                "kode_cabang_pos": "kb",
                "kode_produk": "KOPI-SUSU-BABATURAN",
                "kuantitas": 1,
                "value": 22000,
            }
        )
        self.assertEqual(tx.id_transaksi_eksternal, "SF-UJI-001")
        self.assertEqual(tx.pos_config_id, self.kb)
        self.assertEqual(
            tx.product_id, self.env.ref("imah_babaturan_data.menu_kopi_susu_babaturan")
        )
        self.assertEqual(tx.status_historis, "selesai")
        # Transaksi historis tidak membuat perpindahan persediaan.
        self.assertEqual(self.env["stock.move"].search_count([]), pindah_sebelum)

        with self.assertRaises(ValidationError):
            self.Historis.create(
                {
                    "name": "Duplikat",
                    "kanal_penjualan": "shopeefood",
                    "id_transaksi_eksternal": "SF-UJI-001",
                    "kode_cabang_pos": "KB",
                    "kode_produk": "AMERICANO",
                    "kuantitas": 1,
                    "value": 18000,
                }
            )
        with self.assertRaises(ValidationError):
            self.Historis.create(
                {
                    "name": "Produk salah",
                    "kanal_penjualan": "opaper",
                    "id_transaksi_eksternal": "OP-UJI-009",
                    "kode_cabang_pos": "KB",
                    "kode_produk": "TIDAK_ADA",
                    "kuantitas": 1,
                    "value": 18000,
                }
            )
