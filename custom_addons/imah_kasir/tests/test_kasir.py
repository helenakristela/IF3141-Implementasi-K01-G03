from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestKasir(TransactionCase):
    def test_kewenangan_koreksi(self):
        config = self.env.ref("imah_babaturan_data.pos_config_kebon_bibit")
        Order = self.env["pos.order"]
        self.assertTrue(
            Order._imah_karyawan_berwenang(config, self.env.ref("imah_babaturan_data.employee_dimas"))
        )
        self.assertFalse(
            Order._imah_karyawan_berwenang(config, self.env.ref("imah_babaturan_data.employee_rina"))
        )

    def test_denah_hanya_cabang(self):
        for kode in ("kebon_bibit", "tamansari"):
            config = self.env.ref(f"imah_babaturan_data.pos_config_{kode}")
            self.assertEqual(config.floor_ids, self.env.ref(f"imah_babaturan_data.floor_{kode}"))
