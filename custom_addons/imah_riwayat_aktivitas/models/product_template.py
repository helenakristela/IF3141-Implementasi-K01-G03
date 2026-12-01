from odoo import fields, models


class ProductTemplate(models.Model):
    _inherit = "product.template"

    # Perubahan harga jual dan status jual menu dicatat beserta pengguna dan waktunya.
    list_price = fields.Float(tracking=True)
    available_in_pos = fields.Boolean(tracking=True)
    self_order_available = fields.Boolean(tracking=True)
