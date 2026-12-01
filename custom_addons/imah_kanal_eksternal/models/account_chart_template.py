from odoo import models


class AccountChartTemplate(models.AbstractModel):
    _inherit = "account.chart.template"

    def _post_load_data(self, template_code, company, template_data):
        """Saat modul dipasang pada database baru, bagan akun dimuat setelah semua
        file data selesai. Akun dan jurnal kanal baru dapat dibuat pada titik ini."""
        res = super()._post_load_data(template_code, company, template_data)
        self.env["pos.config"]._imah_siapkan_kanal()
        return res
