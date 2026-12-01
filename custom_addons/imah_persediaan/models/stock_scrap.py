from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class ImahAlasanScrap(models.Model):
    _name = "imah.alasan.scrap"
    _description = "Alasan Bahan Terbuang"
    _order = "sequence, name"

    name = fields.Char(string="Alasan", required=True, translate=False)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)

    _sql_constraints = [("name_unik", "unique(name)", "Alasan sudah ada.")]


class StockScrap(models.Model):
    _inherit = "stock.scrap"

    imah_alasan_id = fields.Many2one(
        "imah.alasan.scrap",
        string="Scrap Reason",
        tracking=True,
        help="Alasan bahan terbuang; ikut tercatat pada referensi pergerakan stok.",
    )

    @api.constrains("scrap_qty")
    def _check_imah_jumlah_positif(self):
        for scrap in self:
            if scrap.scrap_qty <= 0:
                raise ValidationError(_("Jumlah bahan terbuang harus lebih dari nol."))

    def _prepare_move_values(self):
        vals = super()._prepare_move_values()
        if self.imah_alasan_id:
            # Referensi di Moves History menjadi "SP/00002 - Bahan rusak/lembap".
            vals["name"] = f"{self.name} - {self.imah_alasan_id.name}"
        return vals
