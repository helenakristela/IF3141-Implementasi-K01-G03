from odoo import models


class AccountChartTemplate(models.AbstractModel):
    _inherit = "account.chart.template"

    def _post_load_data(self, template_code, company, template_data):
        """Pajak dan akun keuangan baru dapat dibuat setelah bagan akun dimuat."""
        res = super()._post_load_data(template_code, company, template_data)
        self.env["res.company"]._imah_siapkan_keuangan()
        return res
