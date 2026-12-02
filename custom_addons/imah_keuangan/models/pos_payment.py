from odoo import api, fields, models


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

    # Kas setiap cabang memakai metode "Tunai" sendiri; laporan per kanal menggabungkannya
    # menurut nama metode agar satu kanal tampil sebagai satu baris.
    imah_kanal = fields.Char(string="Kanal", compute="_compute_imah_kanal", store=True, index=True)

    @api.depends("payment_method_id.name")
    def _compute_imah_kanal(self):
        for payment in self:
            payment.imah_kanal = payment.payment_method_id.name
