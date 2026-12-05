from odoo import models


class AccountChartTemplate(models.AbstractModel):
    _inherit = "account.chart.template"

    def _post_load_data(self, template_code, company, template_data):
        """Setelah bagan akun Indonesia dimuat, perusahaan sudah memakai Rupiah."""
        res = super()._post_load_data(template_code, company, template_data)
        self.env["res.company"]._imah_hanya_rupiah()
        return res
