import re

from odoo import _, api, fields, models
from odoo.exceptions import UserError

# Layar Orders di kasir membaca uid pesanan dari pos_reference dengan pola ini
# (point_of_sale/models/pos_order.py, _export_for_ui). Referensi tanpa pola ini
# membuat daftar pesanan Paid gagal dimuat.
POLA_UID_POS = re.compile(r"([0-9-]){14,}")

# Kode produk dari platform yang dipetakan ke nama menu (selain kode internal produk).
PRODUK_ALIAS = {
    "AMERICANO": "Americano",
    "KOPI_SUSU": "Kopi Susu Babaturan",
    "KOPI_SUSU_BABATURAN": "Kopi Susu Babaturan",
}

KANAL = [("gofood", "GoFood"), ("grabfood", "GrabFood")]

STATUS = [
    ("pending", "Menunggu"),
    ("done", "Berhasil"),
    ("rejected", "Ditolak"),
    ("duplicate", "Duplikat"),
]

# Perubahan field ini memicu pemrosesan ulang transaksi yang belum berhasil.
FIELD_MASUKAN = {
    "channel",
    "external_id",
    "branch_code",
    "product_code",
    "quantity",
    "total",
    "confirmed",
}


def _referensi_pos(referensi, session, penerimaan):
    """Referensi kanal diikuti uid bergaya POS: <sesi>-900-<id penerimaan>. Nomor
    login 900 tidak dipakai kasir sehingga uid tidak bentrok dengan pesanan POS."""
    return "%s %05d-900-%04d" % (referensi, session.id, penerimaan.id)


def _domain_referensi(referensi):
    """Pesanan POS untuk referensi kanal, baik format lama maupun yang ber-uid."""
    pola = referensi.replace("\\", "\\\\").replace("%", r"\%").replace("_", r"\_")
    return ["|", ("pos_reference", "=", referensi), ("pos_reference", "=like", pola + " %")]


def _cari_produk(env, kode):
    """Mencari menu POS berdasarkan kode produk internal atau alias kode platform."""
    kode = (kode or "").strip().upper().replace("-", "_")
    if not kode:
        return env["product.product"]
    Product = env["product.product"]
    produk = Product.search(
        [("default_code", "=ilike", kode), ("available_in_pos", "=", True)], limit=2
    )
    if not produk and kode in PRODUK_ALIAS:
        produk = Product.search(
            [("name", "=", PRODUK_ALIAS[kode]), ("available_in_pos", "=", True)],
            limit=2,
        )
    return produk if len(produk) == 1 else Product


class ImahPenerimaanTransaksi(models.Model):
    """Simulasi penerimaan pesanan GoFood/GrabFood (Pesanan.terimaPesananEksternal)."""

    _name = "imah.penerimaan.transaksi"
    _description = "Penerimaan Transaksi Eksternal"
    _inherit = ["mail.thread"]
    _order = "create_date desc, id desc"

    name = fields.Char(string="Referensi Transaksi", required=True, tracking=True)
    channel = fields.Selection(KANAL, string="Kanal Penjualan", required=True)
    external_id = fields.Char(string="ID Transaksi Eksternal", required=True)
    branch_code = fields.Char(string="Kode Cabang", required=True)
    product_code = fields.Char(string="Kode Produk", required=True)
    quantity = fields.Integer(string="Kuantitas", required=True, default=1)
    currency_id = fields.Many2one(
        "res.currency", default=lambda self: self.env.company.currency_id
    )
    total = fields.Monetary(string="Total Transaksi", required=True)
    confirmed = fields.Boolean(string="Pembayaran Terkonfirmasi")
    processing_status = fields.Selection(
        STATUS,
        string="Status Pemrosesan",
        default="pending",
        readonly=True,
        tracking=True,
        index=True,
    )
    processing_message = fields.Text(string="Catatan Pemrosesan", readonly=True)
    pos_order_id = fields.Many2one(
        "pos.order", string="Referensi POS Order", readonly=True, index=True
    )
    active = fields.Boolean(default=True)

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        records._proses()
        return records

    def write(self, vals):
        res = super().write(vals)
        if not self.env.context.get("imah_sedang_proses") and FIELD_MASUKAN & set(vals):
            self._proses()
        return res

    @api.model
    def _imah_perbaiki_referensi_pos(self):
        """Pesanan kanal yang dibuat sebelum referensi memuat uid POS dilengkapi
        uid-nya agar layar Orders di kasir dapat memuat pesanan tersebut."""
        for rec in self.search([("pos_order_id", "!=", False)]):
            order = rec.pos_order_id
            if order.pos_reference and not POLA_UID_POS.search(order.pos_reference):
                order.pos_reference = _referensi_pos(order.pos_reference, order.session_id, rec)

    def action_proses_ulang(self):
        self._proses()

    def _proses(self):
        for rec in self:
            # Transaksi yang sudah berhasil tidak diproses ulang.
            if rec.processing_status == "done" and rec.pos_order_id:
                continue
            status, message, order = rec._proses_satu()
            rec.with_context(imah_sedang_proses=True).write(
                {
                    "external_id": (rec.external_id or "").strip(),
                    "branch_code": (rec.branch_code or "").strip().upper(),
                    "product_code": (rec.product_code or "").strip().upper(),
                    "processing_status": status,
                    "processing_message": message,
                    "pos_order_id": order.id if order else False,
                }
            )

    def _proses_satu(self):
        """Memvalidasi transaksi lalu membuat POS Order, pembayaran, tiket produksi,
        dan perpindahan bahan. Mengembalikan (status, pesan, pos.order)."""
        self.ensure_one()
        external_id = (self.external_id or "").strip()
        config = self.env["pos.config"]._imah_cari_cabang(self.branch_code)
        produk = _cari_produk(self.env, self.product_code)

        # Validasi masukan
        if self.channel not in dict(KANAL):
            return "rejected", _("Kanal penjualan tidak valid."), None
        if not external_id:
            return "rejected", _("ID transaksi eksternal wajib diisi."), None
        if not config:
            return "rejected", _("Kode cabang tidak dikenali."), None
        if not produk:
            return "rejected", _("Kode produk tidak dikenali."), None
        if self.quantity <= 0:
            return "rejected", _("Kuantitas harus lebih dari nol."), None
        if self.total <= 0:
            return "rejected", _("Total transaksi harus lebih dari nol."), None
        if not self.confirmed:
            return "rejected", _("Pembayaran belum terkonfirmasi."), None

        # Deteksi duplikat: pesanan POS dengan referensi yang sama atau penerimaan lain
        # dengan kanal dan ID eksternal yang sama.
        referensi = "F06-%s-%s" % (self.channel.upper(), external_id)
        order_lama = self.env["pos.order"].search(_domain_referensi(referensi), limit=1)
        if order_lama:
            return "duplicate", _("Transaksi sudah tercatat pada POS."), order_lama
        penerimaan_lama = self.with_context(active_test=False).search(
            [
                ("id", "!=", self.id),
                ("channel", "=", self.channel),
                ("external_id", "=ilike", external_id),
                ("processing_status", "in", ["pending", "done"]),
            ],
            limit=1,
        )
        if penerimaan_lama:
            return (
                "duplicate",
                _("Transaksi eksternal sudah diterima."),
                penerimaan_lama.pos_order_id,
            )

        # Pemetaan sesi dan metode pembayaran
        session = self.env["pos.session"].search(
            [("config_id", "=", config.id), ("state", "=", "opened")], limit=1
        )
        nama_kanal = dict(KANAL)[self.channel]
        metode = config.payment_method_ids.filtered(lambda p: p.name == nama_kanal)
        if not session:
            return "rejected", _("Tidak ada sesi POS aktif."), None
        if len(metode) != 1:
            return (
                "rejected",
                _("Metode pembayaran tidak tersedia atau tidak unik."),
                None,
            )

        # Perhitungan harga dan pajak
        harga = produk.lst_price
        pajak = produk.taxes_id.filtered(lambda t: t.company_id == config.company_id)
        hasil = pajak.compute_all(
            harga, currency=config.currency_id, quantity=self.quantity, product=produk
        )
        subtotal = hasil["total_excluded"]
        subtotal_incl = hasil["total_included"]
        if config.currency_id.compare_amounts(subtotal_incl, self.total) != 0:
            return (
                "rejected",
                _("Total transaksi tidak sesuai. Total POS: %s.", subtotal_incl),
                None,
            )

        # Pembuatan POS Order, pembayaran, dan finalisasi
        order = self.env["pos.order"].create(
            {
                "session_id": session.id,
                "company_id": config.company_id.id,
                "pos_reference": _referensi_pos(referensi, session, self),
                "amount_tax": subtotal_incl - subtotal,
                "amount_total": subtotal_incl,
                "amount_paid": 0,
                "amount_return": 0,
                "lines": [
                    (
                        0,
                        0,
                        {
                            "product_id": produk.id,
                            "full_product_name": produk.display_name,
                            "qty": self.quantity,
                            "price_unit": harga,
                            "discount": 0,
                            "tax_ids": [(6, 0, pajak.ids)],
                            "price_subtotal": subtotal,
                            "price_subtotal_incl": subtotal_incl,
                        },
                    )
                ],
            }
        )
        order.add_payment(
            {
                "pos_order_id": order.id,
                "amount": self.total,
                "payment_method_id": metode.id,
                "payment_date": fields.Datetime.now(),
            }
        )
        # Modul Tiket Produksi membuat tiket Bar/Dapur saat pesanan dibayar.
        order.action_pos_order_paid()
        if order.state != "paid":
            raise UserError(_("POS Order belum berhasil difinalisasi."))
        # Perpindahan bahan baku mengikuti BoM melalui picking POS.
        order._create_order_picking()
        return (
            "done",
            _(
                "Transaksi berhasil diproses. POS Order: %(order)s. Pembayaran: %(metode)s. "
                "Tiket produksi: %(tiket)s.",
                order=order.name,
                metode=metode.name,
                # Kasir tidak punya hak baca tiket produksi, jadi nama tiket dibaca
                # dengan sudo.
                tiket=", ".join(order.sudo().tiket_produksi_ids.mapped("name")) or "-",
            ),
            order,
        )
