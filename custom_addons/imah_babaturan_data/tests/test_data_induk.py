import base64

from odoo.tests import tagged
from odoo.tests.common import TransactionCase
from odoo.tools import file_open

from ..models.res_company import LOGO


@tagged("post_install", "-at_install")
class TestDataInduk(TransactionCase):
    def test_menu_dan_kategori(self):
        kopi_susu = self.env.ref("imah_babaturan_data.menu_kopi_susu_babaturan")
        self.assertEqual(kopi_susu.list_price, 22000)
        self.assertEqual(
            kopi_susu.pos_categ_ids, self.env.ref("imah_babaturan_data.pos_categ_kopi")
        )
        self.assertTrue(kopi_susu.available_in_pos)

    def test_resep_kit(self):
        bom = self.env.ref("imah_babaturan_data.bom_kopi_susu_babaturan")
        self.assertEqual(bom.type, "phantom")
        komponen = {l.product_id.name: l.product_qty for l in bom.bom_line_ids}
        self.assertEqual(
            komponen, {"Kopi Arabika Bubuk": 18, "Susu Segar": 150, "Gula Aren": 20}
        )

    def test_pemasok_susu_segar(self):
        susu = self.env.ref("imah_babaturan_data.bahan_susu_segar")
        seller = susu.seller_ids
        self.assertEqual(
            seller.partner_id, self.env.ref("imah_babaturan_data.partner_susu_lembang")
        )
        self.assertEqual((seller.min_qty, seller.price, seller.delay), (1, 20, 1))
        self.assertEqual(seller.currency_id, self.env.ref("base.IDR"))
        self.assertIn(
            self.env.ref("imah_babaturan_data.partner_pak_asep"),
            seller.partner_id.child_ids,
        )

    def test_stok_awal(self):
        kopi = self.env.ref("imah_babaturan_data.bahan_kopi_arabika")
        kb = self.env.ref("stock.warehouse0")
        self.assertEqual(kopi.with_context(warehouse=kb.id).qty_available, 1694)

    def test_kewenangan_kasir(self):
        for kode in ("kebon_bibit", "tamansari"):
            config = self.env.ref("imah_babaturan_data.pos_config_%s" % kode)
            self.assertIn(
                self.env.ref("imah_babaturan_data.employee_dimas"),
                config.advanced_employee_ids,
            )
            self.assertIn(
                self.env.ref("imah_babaturan_data.employee_rina"), config.basic_employee_ids
            )
        rina = self.env.ref("imah_babaturan_data.user_rina")
        self.assertTrue(rina.has_group("point_of_sale.group_pos_user"))
        self.assertFalse(rina.has_group("point_of_sale.group_pos_manager"))

    def test_tiket_dari_pesanan_kasir(self):
        """Pesanan Kopi Susu dan Pisang Goreng menghasilkan tiket Bar dan Dapur."""
        config = self.env.ref("imah_babaturan_data.pos_config_kebon_bibit")
        config.open_ui()
        kopi = self.env.ref("imah_babaturan_data.menu_kopi_susu_babaturan")
        pisang = self.env.ref("imah_babaturan_data.menu_pisang_goreng")
        order = self.env["pos.order"].create(
            {
                "session_id": config.current_session_id.id,
                "amount_tax": 0,
                "amount_total": 37000,
                "amount_paid": 0,
                "amount_return": 0,
                "lines": [
                    (
                        0,
                        0,
                        {
                            "product_id": kopi.id,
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
                            "product_id": pisang.id,
                            "qty": 1,
                            "price_unit": 15000,
                            "price_subtotal": 15000,
                            "price_subtotal_incl": 15000,
                        },
                    ),
                ],
            }
        )
        order.add_payment(
            {
                "pos_order_id": order.id,
                "amount": 37000,
                "payment_method_id": config.payment_method_ids[0].id,
            }
        )
        order.action_pos_order_paid()
        self.assertEqual(
            set(order.tiket_produksi_ids.tujuan_id.mapped("name")),
            {"Bar Kebon Bibit", "Dapur Kebon Bibit"},
        )

    def test_logo_perusahaan(self):
        with file_open(LOGO, "rb") as berkas:
            isi = base64.b64encode(berkas.read())
        self.assertEqual(self.env.ref("base.main_company").logo, isi)

    def test_hanya_rupiah(self):
        aktif = self.env["res.currency"].search([]).mapped("name")
        self.assertEqual(aktif, ["IDR"])
        self.assertEqual(self.env.ref("base.main_company").currency_id.name, "IDR")
