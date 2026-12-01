from odoo import fields, models


class PosPaymentMethod(models.Model):
    _inherit = "pos.payment.method"

    imah_komisi_persen = fields.Float(
        string="Komisi Kanal (%)",
        help="Persentase komisi yang dipotong platform sebelum dana dicairkan. "
        "Dipakai sebagai perkiraan selisih saat rekonsiliasi.",
    )
