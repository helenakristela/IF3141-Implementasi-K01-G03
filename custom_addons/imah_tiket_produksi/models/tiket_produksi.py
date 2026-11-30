from odoo import _, api, fields, models
from odoo.exceptions import UserError

STATUS = [
    ("baru", "Belum Diproses"),
    ("diproses", "Sedang Diproses"),
    ("selesai", "Selesai"),
]

# Urutan perpindahan status yang diperbolehkan.
TRANSISI = {
    "baru": "diproses",
    "diproses": "selesai",
}


class ImahTiketProduksi(models.Model):
    """Tiket pesanan yang diteruskan ke dapur atau bar (kelas TiketProduksi)."""

    _name = "imah.tiket.produksi"
    _description = "Tiket Produksi"
    _inherit = ["mail.thread"]
    _order = "waktu_masuk, id"

    name = fields.Char(
        string="Nomor Tiket", required=True, readonly=True, default="/", copy=False
    )
    pos_order_id = fields.Many2one(
        "pos.order",
        string="Pesanan",
        required=True,
        readonly=True,
        ondelete="cascade",
        index=True,
    )
    tujuan_id = fields.Many2one(
        "imah.tujuan.produksi",
        required=True,
        readonly=True,
        index=True,
    )
    jenis_tujuan = fields.Selection(
        related="tujuan_id.jenis", store=True, string="Dapur/Bar"
    )
    pos_config_id = fields.Many2one(
        related="tujuan_id.pos_config_id", store=True, string="Cabang (POS)"
    )
    table_info = fields.Char(string="Meja/Pelanggan", readonly=True)
    state = fields.Selection(
        STATUS,
        string="Status",
        default="baru",
        required=True,
        readonly=True,
        tracking=True,
        index=True,
        group_expand="_group_expand_state",
    )
    waktu_masuk = fields.Datetime(default=fields.Datetime.now, readonly=True)
    waktu_mulai = fields.Datetime(string="Mulai Diproses", readonly=True)
    waktu_selesai = fields.Datetime(readonly=True)
    durasi_menit = fields.Float(compute="_compute_durasi", store=True)
    line_ids = fields.One2many(
        "imah.tiket.produksi.line", "tiket_id", string="Item", readonly=True
    )
    riwayat_ids = fields.One2many(
        "imah.tiket.produksi.riwayat",
        "tiket_id",
        string="Riwayat Status",
        readonly=True,
    )
    catatan = fields.Text()

    _sql_constraints = [
        (
            "pesanan_tujuan_unik",
            "unique(pos_order_id, tujuan_id)",
            "Satu pesanan hanya memiliki satu tiket untuk setiap tujuan produksi.",
        )
    ]

    @api.model
    def _group_expand_state(self, states, domain, order):
        # Kolom Belum Diproses, Sedang Diproses, dan Selesai selalu tampil di kanban.
        return [key for key, _label in STATUS]

    @api.depends("waktu_masuk", "waktu_selesai")
    def _compute_durasi(self):
        for tiket in self:
            if tiket.waktu_masuk and tiket.waktu_selesai:
                delta = tiket.waktu_selesai - tiket.waktu_masuk
                tiket.durasi_menit = delta.total_seconds() / 60.0
            else:
                tiket.durasi_menit = 0.0

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "/") == "/":
                vals["name"] = (
                    self.env["ir.sequence"].next_by_code("imah.tiket.produksi") or "/"
                )
        tikets = super().create(vals_list)
        for tiket in tikets:
            tiket._catat_riwayat(False, tiket.state)
        return tikets

    def _catat_riwayat(self, status_lama, status_baru):
        self.env["imah.tiket.produksi.riwayat"].sudo().create(
            {
                # sudo() dipakai agar riwayat selalu tercatat walau petugas tidak
                # punya hak menulis model riwayat. Riwayat tidak dapat diubah dari UI.
                "tiket_id": self.id,
                "status_lama": status_lama,
                "status_baru": status_baru,
                "user_id": self.env.user.id,
            }
        )

    def ubah_status(self, status_baru):
        """Memindahkan status tiket sesuai urutan yang diperbolehkan."""
        for tiket in self:
            if TRANSISI.get(tiket.state) != status_baru:
                raise UserError(
                    _(
                        "Status tiket %(tiket)s tidak dapat diubah dari %(lama)s menjadi %(baru)s.",
                        tiket=tiket.name,
                        lama=dict(STATUS)[tiket.state],
                        baru=dict(STATUS).get(status_baru, status_baru),
                    )
                )
            vals = {"state": status_baru}
            now = fields.Datetime.now()
            if status_baru == "diproses":
                vals["waktu_mulai"] = now
            elif status_baru == "selesai":
                vals["waktu_selesai"] = now
            status_lama = tiket.state
            tiket.write(vals)
            tiket._catat_riwayat(status_lama, status_baru)
        return True

    def action_mulai(self):
        return self.ubah_status("diproses")

    def action_selesai(self):
        return self.ubah_status("selesai")


class ImahTiketProduksiLine(models.Model):
    _name = "imah.tiket.produksi.line"
    _description = "Item Tiket Produksi"

    tiket_id = fields.Many2one(
        "imah.tiket.produksi", required=True, ondelete="cascade", index=True
    )
    product_id = fields.Many2one("product.product", string="Menu", required=True)
    qty = fields.Float(string="Jumlah", digits="Product Unit of Measure")
    catatan = fields.Char()


class ImahTiketProduksiRiwayat(models.Model):
    """Riwayat perubahan status tiket (kelas RiwayatStatusTiket)."""

    _name = "imah.tiket.produksi.riwayat"
    _description = "Riwayat Status Tiket"
    _order = "waktu desc, id desc"

    tiket_id = fields.Many2one(
        "imah.tiket.produksi", required=True, ondelete="cascade", index=True
    )
    status_lama = fields.Selection(STATUS)
    status_baru = fields.Selection(STATUS, required=True)
    user_id = fields.Many2one("res.users", string="Diubah Oleh", required=True)
    waktu = fields.Datetime(default=fields.Datetime.now, required=True)
