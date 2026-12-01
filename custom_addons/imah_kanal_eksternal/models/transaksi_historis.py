from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

from .penerimaan_transaksi import _cari_produk

KANAL_HISTORIS = [("opaper", "OPaper"), ("shopeefood", "ShopeeFood")]


class ImahTransaksiHistoris(models.Model):
    """Transaksi historis OPaper (impor CSV) dan ShopeeFood (input manual).
    Hanya dicatat sebagai data penjualan; tidak membuat POS Order, tiket, atau
    perpindahan persediaan (Pesanan.imporTransaksi)."""

    _name = "imah.transaksi.historis"
    _description = "Transaksi Historis"
    _inherit = ["mail.thread"]
    _order = "date desc, id desc"

    name = fields.Char(string="Description", required=True)
    date = fields.Date(string="Tanggal", default=fields.Date.context_today, required=True)
    kanal_penjualan = fields.Selection(
        KANAL_HISTORIS, string="Kanal Penjualan", required=True
    )
    id_transaksi_eksternal = fields.Char(string="ID Transaksi Eksternal", required=True)
    kode_cabang_pos = fields.Char(string="Kode Cabang POS", required=True)
    pos_config_id = fields.Many2one(
        "pos.config", string="Cabang", compute="_compute_pos_config", store=True
    )
    kode_produk = fields.Char(string="Kode Produk", required=True)
    product_id = fields.Many2one(
        "product.product", string="Menu", compute="_compute_product", store=True
    )
    kuantitas = fields.Integer(string="Kuantitas", required=True, default=1)
    currency_id = fields.Many2one(
        "res.currency", default=lambda self: self.env.company.currency_id
    )
    value = fields.Monetary(string="Value", required=True)
    status_historis = fields.Selection(
        [("selesai", "Selesai")], default="selesai", readonly=True
    )
    active = fields.Boolean(default=True)

    _sql_constraints = [
        (
            "kanal_id_unik",
            "unique(kanal_penjualan, id_transaksi_eksternal)",
            "Duplikat: kanal dan ID transaksi eksternal sudah tercatat.",
        )
    ]

    @api.depends("kode_cabang_pos")
    def _compute_pos_config(self):
        for tx in self:
            tx.pos_config_id = self.env["pos.config"]._imah_cari_cabang(
                tx.kode_cabang_pos
            )

    @api.depends("kode_produk")
    def _compute_product(self):
        for tx in self:
            tx.product_id = _cari_produk(self.env, tx.kode_produk)

    @api.model_create_multi
    def create(self, vals_list):
        vals_list = [self._normalisasi(vals) for vals in vals_list]
        for vals in vals_list:
            # Diperiksa sebelum disimpan agar formulir dan impor CSV menampilkan pesan
            # validasi yang jelas, bukan galat basis data.
            if self.with_context(active_test=False).search_count(
                [
                    ("kanal_penjualan", "=", vals.get("kanal_penjualan")),
                    ("id_transaksi_eksternal", "=", vals.get("id_transaksi_eksternal")),
                ]
            ):
                raise ValidationError(
                    _("Duplikat: kanal dan ID transaksi eksternal sudah tercatat.")
                )
        return super().create(vals_list)

    def write(self, vals):
        return super().write(self._normalisasi(vals))

    @api.model
    def _normalisasi(self, vals):
        vals = dict(vals)
        for field in ("id_transaksi_eksternal", "kode_cabang_pos", "kode_produk"):
            if vals.get(field):
                vals[field] = vals[field].strip().upper()
        return vals

    @api.constrains(
        "kanal_penjualan",
        "id_transaksi_eksternal",
        "kode_cabang_pos",
        "kode_produk",
        "kuantitas",
        "value",
    )
    def _check_transaksi(self):
        for tx in self:
            if not tx.pos_config_id:
                raise ValidationError(_("Kode cabang POS tidak terdaftar atau tidak unik."))
            if not tx.product_id:
                raise ValidationError(_("Kode produk tidak terdaftar atau tidak unik."))
            if tx.kuantitas <= 0 or tx.value <= 0:
                raise ValidationError(_("Kuantitas dan nilai transaksi harus lebih dari nol."))
            if self.with_context(active_test=False).search_count(
                [
                    ("id", "!=", tx.id),
                    ("kanal_penjualan", "=", tx.kanal_penjualan),
                    ("id_transaksi_eksternal", "=", tx.id_transaksi_eksternal),
                ]
            ):
                raise ValidationError(
                    _("Duplikat: kanal dan ID transaksi eksternal sudah tercatat.")
                )
