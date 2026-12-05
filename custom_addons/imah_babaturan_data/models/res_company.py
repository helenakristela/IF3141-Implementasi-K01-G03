import base64

from odoo import api, models
from odoo.tools import file_open

LOGO = "imah_babaturan_data/static/description/logo.png"


class ResCompany(models.Model):
    _inherit = "res.company"

    @api.model
    def _imah_pasang_logo(self):
        """Pasang logo Warung Kopi Imah Babaturan. Dipanggil lewat function agar logo
        ikut diperbarui saat modul di-upgrade, karena base.main_company bersifat noupdate."""
        with file_open(LOGO, "rb") as berkas:
            logo = base64.b64encode(berkas.read())
        self.env.ref("base.main_company").logo = logo

    @api.model
    def _imah_hanya_rupiah(self):
        """Nonaktifkan USD agar Purchase dan Invoicing hanya menampilkan Rupiah.
        Saat modul baru dipasang, mata uang perusahaan masih USD sampai bagan akun
        Indonesia dimuat, sehingga fungsi ini juga dipanggil setelah bagan akun selesai."""
        usd = self.env.ref("base.USD", raise_if_not_found=False)
        if not usd or not usd.active:
            return
        if self.env["res.company"].sudo().search_count([("currency_id", "=", usd.id)]):
            return
        usd.sudo().active = False
