from odoo import fields, models


class PosPayment(models.Model):
    _inherit = "pos.payment"

    # Disimpan agar laporan penjualan per kanal dapat difilter dan dikelompokkan per cabang.
    imah_config_id = fields.Many2one(
        "pos.config",
        string="Cabang",
        related="session_id.config_id",
        store=True,
        index=True,
    )
