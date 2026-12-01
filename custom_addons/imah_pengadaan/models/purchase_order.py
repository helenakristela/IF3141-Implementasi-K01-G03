from odoo import _, fields, models
from odoo.exceptions import UserError


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    # Perubahan konfirmasi pemasok dicatat pada chatter (riwayat aktivitas).
    mail_reception_confirmed = fields.Boolean(
        string="Dikonfirmasi Pemasok", tracking=True
    )

    def action_acknowledge(self):
        """Mencatat konfirmasi pemasok atas pesanan pembelian yang telah dikirim
        (PesananPembelian.catatKonfirmasiPemasok)."""
        for order in self:
            if order.state not in ("purchase", "done"):
                raise UserError(
                    _("Konfirmasi pemasok hanya dapat dicatat pada Purchase Order.")
                )
        self._confirm_reception_mail()
        return True
