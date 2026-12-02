from odoo.exceptions import AccessError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestKeuangan(TransactionCase):
    """Skenario uji M4 FR-16 dan FR-17 pada sesi POS Kebon Bibit."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        ref = cls.env.ref
        cls.kb = ref("imah_babaturan_data.pos_config_kebon_bibit")
        cls.ts = ref("imah_babaturan_data.pos_config_tamansari")
        cls.wulan = ref("imah_babaturan_data.user_wulan")
        cls.budi = ref("imah_babaturan_data.user_budi")
        cls.rina = ref("imah_babaturan_data.user_rina")
        cls.gofood = ref("imah_kanal_eksternal.metode_gofood")
        cls.tunai = cls.kb.payment_method_ids.filtered("is_cash_count")[:1]
        cls.kopi_susu = ref("imah_babaturan_data.menu_kopi_susu_babaturan")
        cls.americano = ref("imah_babaturan_data.menu_americano")
        cls.roti = ref("imah_babaturan_data.menu_roti_bakar_mentega")
        cls.cokelat = ref("imah_babaturan_data.menu_cokelat_panas")
        cls.pisang = ref("imah_babaturan_data.menu_pisang_goreng")

        cls.kb.open_ui()
        cls.session = cls.kb.current_session_id or cls.env["pos.session"].create(
            {"config_id": cls.kb.id, "user_id": cls.env.uid}
        )
        cls.session.set_cashbox_pos(0, "Saldo awal uji")

        # Kebon Bibit - 000002 s.d. 000004 beserta refund 000003.
        cls._pesanan([(cls.kopi_susu, 2), (cls.roti, 1), (cls.cokelat, 1)], cls.tunai)
        order3 = cls._pesanan([(cls.americano, 2), (cls.pisang, 1)], cls.tunai)
        baris_pisang = order3.lines.filtered(lambda l: l.product_id == cls.pisang)
        cls._pesanan([(cls.pisang, -1)], cls.tunai, refund_dari=baris_pisang)
        cls.order_gofood = cls._pesanan([(cls.kopi_susu, 3), (cls.roti, 1)], cls.gofood)

        cls.session.post_closing_cash_details(118000)
        hasil = cls.session.close_session_from_ui()
        assert hasil.get("successful"), hasil

    @classmethod
    def _pesanan(cls, item, metode, refund_dari=None, sesi=None):
        lines, total, pajak_total = [], 0.0, 0.0
        for produk, qty in item:
            pajak = produk.taxes_id
            hasil = pajak.compute_all(produk.lst_price, quantity=qty, product=produk)
            lines.append(
                (
                    0,
                    0,
                    {
                        "product_id": produk.id,
                        "full_product_name": produk.name,
                        "qty": qty,
                        "price_unit": produk.lst_price,
                        "tax_ids": [(6, 0, pajak.ids)],
                        "price_subtotal": hasil["total_excluded"],
                        "price_subtotal_incl": hasil["total_included"],
                        "refunded_orderline_id": refund_dari.id if refund_dari else False,
                    },
                )
            )
            total += hasil["total_included"]
            pajak_total += hasil["total_included"] - hasil["total_excluded"]
        order = cls.env["pos.order"].create(
            {
                "session_id": (sesi or cls.session).id,
                "amount_tax": pajak_total,
                "amount_total": total,
                "amount_paid": 0,
                "amount_return": 0,
                "lines": lines,
            }
        )
        order.add_payment(
            {"pos_order_id": order.id, "amount": total, "payment_method_id": metode.id}
        )
        order.action_pos_order_paid()
        return order

    def _rekonsiliasi(self):
        rek = (
            self.env["imah.rekonsiliasi.kanal"]
            .with_user(self.wulan)
            .create(
                {
                    "payment_method_id": self.gofood.id,
                    "referensi": "Pencairan GoFood 10 Nov 2026",
                    "dana_masuk": 67200,
                    "keterangan_selisih": "Komisi GoFood 20%",
                }
            )
        )
        rek.action_ambil_piutang()
        return rek

    def test_jurnal_sesi_seimbang(self):
        move = self.session.move_id
        self.assertEqual(move.state, "posted")
        self.assertAlmostEqual(
            sum(move.line_ids.mapped("debit")), sum(move.line_ids.mapped("credit")), 2
        )
        pendapatan = -sum(
            move.line_ids.filtered(lambda l: l.account_id.account_type == "income").mapped(
                "balance"
            )
        )
        pajak = -sum(move.line_ids.filtered("tax_line_id").mapped("balance"))
        self.assertAlmostEqual(pendapatan + pajak, 202000, 0)
        self.assertAlmostEqual(pendapatan, 181982, delta=1)

    def test_piutang_gofood_terbuka(self):
        piutang = self.env["account.move.line"].search(
            [
                ("account_id", "=", self.gofood.outstanding_account_id.id),
                ("reconciled", "=", False),
                ("parent_state", "=", "posted"),
            ]
        )
        self.assertEqual(sum(piutang.mapped("amount_residual")), 84000)

    def test_tagihan_pemasok(self):
        ref = self.env.ref
        bill = self.env["account.move"].with_user(self.wulan).create(
            {
                "move_type": "in_invoice",
                "partner_id": ref("imah_babaturan_data.partner_agen_lpg").id,
                "invoice_date": "2026-11-10",
                "invoice_line_ids": [
                    (0, 0, {"product_id": ref("imah_keuangan.produk_gas_lpg").id, "quantity": 1, "price_unit": 150000, "tax_ids": False})
                ],
            }
        )
        bill.action_post()
        self.assertEqual(bill.amount_total, 150000)
        self.assertEqual(bill.payment_state, "not_paid")
        self.assertEqual(
            bill.invoice_line_ids.account_id, ref("imah_keuangan.akun_biaya_gas")
        )

    def test_rekonsiliasi_komisi_gofood(self):
        rek = self._rekonsiliasi()
        self.assertEqual(rek.jumlah_tercatat, 84000)
        self.assertEqual(rek.selisih, 16800)
        self.assertEqual(rek.perkiraan_komisi, 16800)
        rek.action_rekonsiliasi()
        self.assertEqual(rek.state, "reconciled")
        self.assertEqual(rek.petugas_id, self.wulan)
        self.assertTrue(rek.waktu_rekonsiliasi)
        self.assertTrue(all(rek.move_line_ids.mapped("reconciled")))
        komisi = rek.move_id.line_ids.filtered(
            lambda l: l.account_id == self.env.ref("imah_keuangan.akun_biaya_komisi")
        )
        self.assertEqual(komisi.debit, 16800)
        self.assertEqual(rek.move_id.line_ids.filtered(
            lambda l: l.account_id == self.gofood.journal_id.default_account_id
        ).debit, 67200)

        # Koreksi: jurnal dibalik dan piutang kembali terbuka.
        rek.alasan_koreksi = "Salah memilih tanggal pencairan"
        rek.action_batalkan()
        self.assertEqual(rek.state, "cancelled")
        self.assertFalse(any(rek.move_line_ids.mapped("reconciled")))

    def test_laporan_laba_rugi(self):
        self._rekonsiliasi().action_rekonsiliasi()
        ref = self.env.ref
        bill = self.env["account.move"].create(
            {
                "move_type": "in_invoice",
                "partner_id": ref("imah_babaturan_data.partner_agen_lpg").id,
                "invoice_date": "2026-11-10",
                "invoice_line_ids": [
                    (0, 0, {"product_id": ref("imah_keuangan.produk_gas_lpg").id, "quantity": 1, "price_unit": 150000, "tax_ids": False})
                ],
            }
        )
        bill.action_post()
        self.env.flush_all()
        Laporan = self.env["imah.laporan.laba.rugi"].with_user(self.budi)
        data = {
            g["kelompok"]: g["nilai"]
            for g in Laporan.read_group([], ["nilai"], ["kelompok"])
        }
        self.assertAlmostEqual(data["1_pendapatan"], 181982, delta=1)
        self.assertAlmostEqual(data["4_beban"], -166800, 2)

    def test_laporan_penjualan(self):
        # Domain yang sama dengan menu Laporan Penjualan dan Performa Menu.
        domain_laporan = self.env.ref("imah_keuangan.imah_performa_menu_action").domain
        self.assertIn("paid", domain_laporan)
        self.assertNotIn("cancel", domain_laporan)
        # Pesanan yang dibatalkan sebelum dibayar (tanpa pembayaran).
        self.env["pos.order"].create(
            {
                "session_id": self.session.id,
                "state": "cancel",
                "amount_tax": 0,
                "amount_total": 18000,
                "amount_paid": 0,
                "amount_return": 0,
                "lines": [(0, 0, {"product_id": self.americano.id, "qty": 1, "price_unit": 18000,
                                  "price_subtotal": 18000, "price_subtotal_incl": 18000})],
            }
        )
        Laporan = self.env["report.pos.order"].with_user(self.budi)
        sah = [("state", "in", ("paid", "done", "invoiced"))]
        total = Laporan.read_group([("config_id", "=", self.kb.id)] + sah, ["price_total"], [])
        self.assertAlmostEqual(total[0]["price_total"], 202000, 0)
        per_menu = {
            g["product_id"][0]: (g["product_qty"], g["price_total"])
            for g in Laporan.read_group(
                [("config_id", "=", self.kb.id)] + sah,
                ["product_qty", "price_total"],
                ["product_id"],
            )
        }
        self.assertEqual(per_menu[self.kopi_susu.id][0], 5)
        self.assertAlmostEqual(per_menu[self.kopi_susu.id][1], 110000, 0)
        self.assertEqual(per_menu[self.pisang.id][0], 0)
        self.assertEqual(per_menu[self.americano.id][0], 2)
        self.assertFalse(Laporan.search_count([("config_id", "=", self.ts.id)]))

        Kanal = self.env["pos.payment"].with_user(self.budi)
        per_kanal = {
            g["payment_method_id"][0]: g["amount"]
            for g in Kanal.read_group(
                [("imah_config_id", "=", self.kb.id)], ["amount"], ["payment_method_id"]
            )
        }
        self.assertEqual(per_kanal[self.tunai.id], 118000)
        self.assertEqual(per_kanal[self.gofood.id], 84000)

    def test_kasir_tidak_dapat_akses_keuangan(self):
        # Kasir tidak melihat menu akuntansi maupun menu Keuangan & Laporan.
        menu_kasir = self.env["ir.ui.menu"].with_user(self.rina)._visible_menu_ids()
        self.assertNotIn(self.env.ref("account.menu_finance").id, menu_kasir)
        self.assertNotIn(self.env.ref("imah_keuangan.menu_keuangan_root").id, menu_kasir)
        menu_keuangan = self.env["ir.ui.menu"].with_user(self.wulan)._visible_menu_ids()
        self.assertIn(self.env.ref("imah_keuangan.menu_rekonsiliasi_kanal").id, menu_keuangan)
        with self.assertRaises(AccessError):
            self.env["imah.rekonsiliasi.kanal"].with_user(self.rina).search([])
        with self.assertRaises(AccessError):
            self.env["imah.laporan.laba.rugi"].with_user(self.rina).search([])

    def test_owner_dapat_ekspor_laporan(self):
        for user in (self.budi, self.wulan):
            self.assertTrue(user.has_group("base.group_allow_export"))
        self.assertFalse(self.rina.has_group("base.group_allow_export"))

    def test_kanal_tunai_digabung_antar_cabang(self):
        # Tamansari memiliki metode Tunai sendiri, tetapi laporan per kanal tetap satu baris Tunai.
        tunai_ts = self.ts.payment_method_ids.filtered("is_cash_count")[:1]
        self.assertNotEqual(tunai_ts, self.tunai)
        self.assertEqual(tunai_ts.name, self.tunai.name)
        sesi_ts = self.env["pos.session"].create({"config_id": self.ts.id, "user_id": self.env.uid})
        self._pesanan([(self.americano, 1)], tunai_ts, sesi=sesi_ts)
        per_kanal = {
            g["imah_kanal"]: g["amount"]
            for g in self.env["pos.payment"].with_user(self.budi).read_group([], ["amount"], ["imah_kanal"])
        }
        self.assertEqual(per_kanal[self.tunai.name], 118000 + 18000)
        self.assertEqual(per_kanal[self.gofood.name], 84000)

    def test_nama_cabang_di_laporan(self):
        self.assertIn("not used", self.ts.display_name)
        self.assertEqual(self.ts.with_context(imah_nama_cabang=True).display_name, "Tamansari")
