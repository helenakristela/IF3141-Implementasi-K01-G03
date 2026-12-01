from odoo import api, models


class PosConfig(models.Model):
    _inherit = "pos.config"

    @api.depends_context("imah_nama_cabang")
    def _compute_display_name(self):
        # Laporan memakai nama cabang saja, tanpa status sesi "(not used)" / "(nama kasir)".
        if self.env.context.get("imah_nama_cabang"):
            for config in self:
                config.display_name = config.name
            return
        super()._compute_display_name()
