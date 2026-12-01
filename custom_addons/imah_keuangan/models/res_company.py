from odoo import api, models

from odoo.addons.imah_kanal_eksternal.models.pos_config import _cari_atau_buat

# Menu yang dijual dengan harga sudah termasuk PPN.
MENU = [
    "menu_americano",
    "menu_kopi_susu_babaturan",
    "menu_cokelat_panas",
    "menu_pisang_goreng",
    "menu_pisang_goreng_cokelat",
    "menu_roti_bakar_mentega",
    "menu_bihun_goreng",
]

# Persentase komisi contoh pengujian (M4 FR-16).
KOMISI_KANAL = {"metode_gofood": 20.0, "metode_grabfood": 20.0}


class ResCompany(models.Model):
    _inherit = "res.company"

    @api.model
    def _imah_siapkan_keuangan(self):
        """Menyiapkan pajak, akun beban, produk biaya, komisi kanal, dan hak akses
        bagian keuangan. Aman dijalankan berulang."""
        company = self.env.ref("base.main_company")
        if not company.chart_template:
            # Dipanggil ulang setelah bagan akun dimuat.
            return
        Account = self.env["account.account"].sudo()

        # PPN keluaran 11% yang sudah termasuk dalam harga menu.
        pajak = self.env.ref("imah_keuangan.pajak_ppn_termasuk", raise_if_not_found=False)
        if not pajak:
            dasar = self.env.ref(f"account.{company.id}_tax_ST4", raise_if_not_found=False)
            if dasar:
                pajak = dasar.sudo().copy(
                    {
                        "name": "PPN 11% (Termasuk Harga)",
                        "description": "PPN 11%",
                        "invoice_label": "PPN 11%",
                        "price_include": True,
                        "include_base_amount": False,
                    }
                )
                self.env["ir.model.data"]._update_xmlids(
                    [{"xml_id": "imah_keuangan.pajak_ppn_termasuk", "record": pajak, "noupdate": True}]
                )
        if pajak:
            # Menu baru yang dibuat pengguna otomatis memakai PPN termasuk harga.
            if company.account_sale_tax_id != pajak:
                company.sudo().account_sale_tax_id = pajak
            for xmlid in MENU:
                menu = self.env.ref(f"imah_babaturan_data.{xmlid}", raise_if_not_found=False)
                if menu and pajak not in menu.taxes_id:
                    menu.sudo().taxes_id = [(6, 0, pajak.ids)]

        # Akun beban untuk komisi kanal online dan biaya gas.
        _cari_atau_buat(
            Account,
            "imah_keuangan.akun_biaya_komisi",
            [("code", "=", "65110110"), ("company_id", "=", company.id)],
            {
                "code": "65110110",
                "name": "Biaya Komisi Kanal Online",
                "account_type": "expense",
                "company_id": company.id,
            },
        )
        akun_gas = _cari_atau_buat(
            Account,
            "imah_keuangan.akun_biaya_gas",
            [("code", "=", "63110090"), ("company_id", "=", company.id)],
            {
                "code": "63110090",
                "name": "Biaya Gas LPG",
                "account_type": "expense",
                "company_id": company.id,
            },
        )
        produk_gas = self.env.ref("imah_keuangan.produk_gas_lpg")
        if produk_gas.property_account_expense_id != akun_gas:
            produk_gas.with_company(company).sudo().property_account_expense_id = akun_gas

        for xmlid, persen in KOMISI_KANAL.items():
            metode = self.env.ref(f"imah_kanal_eksternal.{xmlid}", raise_if_not_found=False)
            if metode and not metode.imah_komisi_persen:
                metode.sudo().imah_komisi_persen = persen

        # Bagian keuangan dan admin memakai fitur akuntansi lengkap (jurnal, rekonsiliasi,
        # laba rugi). Pada Odoo Community grup ini tidak aktif secara bawaan.
        grup = self.env.ref("account.group_account_user")
        for xmlid in ("imah_babaturan_data.user_wulan", "base.user_admin"):
            user = self.env.ref(xmlid, raise_if_not_found=False)
            if user and grup not in user.groups_id:
                user.sudo().groups_id = [(4, grup.id)]

        # Owner, Finance, dan Support Manager mengekspor laporan ke .xlsx (FR-17).
        ekspor = self.env.ref("base.group_allow_export")
        for xmlid in ("user_budi", "user_wulan", "user_agus"):
            user = self.env.ref(f"imah_babaturan_data.{xmlid}", raise_if_not_found=False)
            if user and ekspor not in user.groups_id:
                user.sudo().groups_id = [(4, ekspor.id)]
