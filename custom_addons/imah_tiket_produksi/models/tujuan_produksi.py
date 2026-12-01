from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class ImahTujuanProduksi(models.Model):
    """Tempat pengerjaan pesanan (Dapur atau Bar) pada satu cabang."""

    _name = "imah.tujuan.produksi"
    _description = "Tujuan Produksi"
    _order = "pos_config_id, sequence, name"

    name = fields.Char(string="Nama", required=True)
    sequence = fields.Integer(default=10)
    jenis = fields.Selection(
        [("dapur", "Dapur"), ("bar", "Bar")],
        required=True,
        default="dapur",
    )
    pos_config_id = fields.Many2one(
        "pos.config", string="Cabang (POS)", required=True, ondelete="cascade"
    )
    pos_categ_ids = fields.Many2many(
        "pos.category",
        "imah_tujuan_produksi_pos_category_rel",
        "tujuan_id",
        "categ_id",
        string="Kategori Menu",
        help="Menu dengan kategori POS ini diteruskan ke tujuan produksi ini.",
    )
    user_ids = fields.Many2many(
        "res.users",
        "imah_tujuan_produksi_res_users_rel",
        "tujuan_id",
        "user_id",
        string="Petugas",
        help="Bagian Produksi yang dapat melihat tiket untuk tujuan ini.",
    )
    active = fields.Boolean(default=True)
    tiket_count = fields.Integer(compute="_compute_tiket_count", string="Tiket Aktif")
    rata_rata_menit = fields.Float(
        string="Rata-rata Pengerjaan (menit)",
        compute="_compute_rata_rata",
        help="Rata-rata waktu dari tiket masuk sampai Completed.",
    )

    def _compute_tiket_count(self):
        data = self.env["imah.tiket.produksi"]._read_group(
            [("tujuan_id", "in", self.ids), ("state", "!=", "selesai")],
            ["tujuan_id"],
            ["__count"],
        )
        counts = {tujuan.id: count for tujuan, count in data}
        for tujuan in self:
            tujuan.tiket_count = counts.get(tujuan.id, 0)

    def _compute_rata_rata(self):
        data = self.env["imah.tiket.produksi"]._read_group(
            [("tujuan_id", "in", self.ids), ("state", "=", "selesai")],
            ["tujuan_id"],
            ["durasi_menit:avg"],
        )
        rata = {tujuan.id: nilai for tujuan, nilai in data}
        for tujuan in self:
            tujuan.rata_rata_menit = rata.get(tujuan.id, 0.0)

    @api.constrains("pos_config_id", "pos_categ_ids")
    def _check_kategori_unik_per_cabang(self):
        """Satu kategori hanya boleh diarahkan ke satu tujuan pada cabang yang sama."""
        for tujuan in self:
            others = self.search(
                [
                    ("id", "!=", tujuan.id),
                    ("pos_config_id", "=", tujuan.pos_config_id.id),
                    ("pos_categ_ids", "in", tujuan.pos_categ_ids.ids),
                ]
            )
            if others:
                raise ValidationError(
                    _(
                        "Kategori %(kategori)s sudah diarahkan ke %(tujuan)s pada cabang yang sama.",
                        kategori=", ".join(
                            (tujuan.pos_categ_ids & others.pos_categ_ids).mapped("name")
                        ),
                        tujuan=", ".join(others.mapped("name")),
                    )
                )

    def action_lihat_tiket(self):
        self.ensure_one()
        action = self.env["ir.actions.actions"]._for_xml_id(
            "imah_tiket_produksi.imah_tiket_produksi_action"
        )
        action["domain"] = [("tujuan_id", "=", self.id)]
        action["context"] = {
            "default_tujuan_id": self.id,
            "search_default_filter_aktif": 1,
        }
        return action
