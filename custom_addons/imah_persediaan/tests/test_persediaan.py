from odoo.exceptions import ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestPersediaan(TransactionCase):
    def test_scrap_dengan_alasan(self):
        tepung = self.env.ref("imah_babaturan_data.bahan_tepung_terigu")
        ts = self.env.ref("imah_babaturan_data.warehouse_tamansari").lot_stock_id
        awal = tepung.with_context(location=ts.id).qty_available
        scrap = self.env["stock.scrap"].create(
            {
                "product_id": tepung.id,
                "product_uom_id": tepung.uom_id.id,
                "scrap_qty": 2000,
                "location_id": ts.id,
                "imah_alasan_id": self.env.ref("imah_persediaan.alasan_rusak_lembap").id,
            }
        )
        scrap.action_validate()
        self.assertEqual(scrap.state, "done")
        self.assertEqual(tepung.with_context(location=ts.id).qty_available, awal - 2000)
        self.assertIn("Bahan rusak/lembap", scrap.move_ids.move_line_ids.reference)

    def test_scrap_jumlah_negatif_ditolak(self):
        tepung = self.env.ref("imah_babaturan_data.bahan_tepung_terigu")
        with self.assertRaises(ValidationError):
            self.env["stock.scrap"].create(
                {"product_id": tepung.id, "product_uom_id": tepung.uom_id.id, "scrap_qty": -5}
            )
