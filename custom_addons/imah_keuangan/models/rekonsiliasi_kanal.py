from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class ImahRekonsiliasiKanal(models.Model):
    """Pencocokan dana pencairan kanal online (GoFood/GrabFood) dengan piutang yang
    tercatat dari penjualan POS (kelas Rekonsiliasi). Selisih akibat komisi platform
    dicatat ke akun beban, dan jurnal rekonsiliasi menyimpan petugas serta waktunya."""

    _name = "imah.rekonsiliasi.kanal"
    _description = "Rekonsiliasi Kanal Online"
    _inherit = ["mail.thread"]
    _order = "tanggal desc, id desc"

    name = fields.Char(
        string="Nomor", required=True, readonly=True, default="/", copy=False
    )
    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company
    )
    currency_id = fields.Many2one(related="company_id.currency_id")
    payment_method_id = fields.Many2one(
        "pos.payment.method",
        string="Kanal",
        required=True,
        tracking=True,
        domain="[('journal_id.type', '=', 'bank'), ('outstanding_account_id.reconcile', '=', True)]",
    )
    journal_id = fields.Many2one(
        related="payment_method_id.journal_id", string="Jurnal Kanal"
    )
    akun_piutang_id = fields.Many2one(
        related="payment_method_id.outstanding_account_id", string="Akun Piutang Kanal"
    )
    tanggal = fields.Date(
        string="Tanggal Dana Masuk",
        required=True,
        default=fields.Date.context_today,
        tracking=True,
    )
    referensi = fields.Char(
        string="Referensi Pencairan", help="mis. Pencairan GoFood 10 Nov 2026"
    )
    dana_masuk = fields.Monetary(string="Dana Masuk", tracking=True)
    move_line_ids = fields.Many2many(
        "account.move.line",
        string="Piutang yang Dicocokkan",
        domain="[('account_id', '=', akun_piutang_id), ('reconciled', '=', False), "
        "('parent_state', '=', 'posted'), ('balance', '>', 0)]",
    )
    jumlah_tercatat = fields.Monetary(
        string="Piutang Tercatat", compute="_compute_jumlah", store=True
    )
    selisih = fields.Monetary(compute="_compute_jumlah", store=True)
    komisi_persen = fields.Float(related="payment_method_id.imah_komisi_persen")
    perkiraan_komisi = fields.Monetary(compute="_compute_jumlah", store=True)
    akun_selisih_id = fields.Many2one(
        "account.account",
        string="Akun Selisih",
        default=lambda self: self.env.ref(
            "imah_keuangan.akun_biaya_komisi", raise_if_not_found=False
        ),
        domain="[('account_type', 'in', ('expense', 'income_other')), ('company_id', '=', company_id)]",
    )
    keterangan_selisih = fields.Char(string="Keterangan Selisih")
    state = fields.Selection(
        [
            ("draft", "Draf"),
            ("reconciled", "Terekonsiliasi"),
            ("cancelled", "Dibatalkan"),
        ],
        default="draft",
        required=True,
        readonly=True,
        tracking=True,
    )
    move_id = fields.Many2one(
        "account.move", string="Jurnal Rekonsiliasi", readonly=True, copy=False
    )
    petugas_id = fields.Many2one(
        "res.users", string="Petugas", readonly=True, copy=False, tracking=True
    )
    waktu_rekonsiliasi = fields.Datetime(readonly=True, copy=False)
    alasan_koreksi = fields.Text(
        string="Alasan Koreksi",
        help="Wajib diisi sebelum rekonsiliasi dibatalkan.",
    )

    @api.depends("move_line_ids", "dana_masuk", "komisi_persen")
    def _compute_jumlah(self):
        for rec in self:
            tercatat = sum(rec.move_line_ids.mapped("amount_residual"))
            if rec.state == "reconciled" and rec.move_id:
                # Setelah rekonsiliasi sisa piutang menjadi nol; nilai awal diambil
                # dari baris kredit jurnal rekonsiliasi.
                tercatat = sum(
                    rec.move_id.line_ids.filtered(
                        lambda l: l.account_id == rec.akun_piutang_id
                    ).mapped("credit")
                )
            rec.jumlah_tercatat = tercatat
            rec.selisih = tercatat - rec.dana_masuk
            rec.perkiraan_komisi = tercatat * rec.komisi_persen / 100.0

    @api.onchange("payment_method_id")
    def _onchange_payment_method_id(self):
        self.move_line_ids = False
        if self.payment_method_id and self.komisi_persen:
            self.keterangan_selisih = _(
                "Komisi %(kanal)s %(persen)s%%",
                kanal=self.payment_method_id.name,
                persen=f"{self.komisi_persen:g}",
            )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "/") == "/":
                vals["name"] = (
                    self.env["ir.sequence"].next_by_code("imah.rekonsiliasi.kanal") or "/"
                )
        return super().create(vals_list)

    @api.constrains("dana_masuk")
    def _check_dana_masuk(self):
        for rec in self:
            if rec.dana_masuk < 0:
                raise ValidationError(_("Dana masuk tidak boleh negatif."))

    def action_ambil_piutang(self):
        """Mengisi daftar piutang kanal yang belum terekonsiliasi."""
        for rec in self:
            if rec.state != "draft":
                continue
            rec.move_line_ids = self.env["account.move.line"].search(
                [
                    ("account_id", "=", rec.akun_piutang_id.id),
                    ("company_id", "=", rec.company_id.id),
                    ("reconciled", "=", False),
                    ("parent_state", "=", "posted"),
                    ("balance", ">", 0),
                    ("date", "<=", rec.tanggal),
                ]
            )
        return True

    def action_rekonsiliasi(self):
        """Membentuk jurnal dana masuk, mencatat selisih, dan mencocokkan piutang
        (Rekonsiliasi.cocokkan, hitungSelisih, catatKoreksi)."""
        for rec in self:
            rec._validasi_rekonsiliasi()
            currency = rec.currency_id
            label = rec.referensi or _("Pencairan %s", rec.payment_method_id.name)
            baris = [
                (
                    0,
                    0,
                    {
                        "name": label,
                        "account_id": rec.journal_id.default_account_id.id,
                        "debit": rec.dana_masuk,
                        "credit": 0.0,
                    },
                )
            ]
            if not currency.is_zero(rec.selisih):
                baris.append(
                    (
                        0,
                        0,
                        {
                            "name": rec.keterangan_selisih,
                            "account_id": rec.akun_selisih_id.id,
                            "debit": max(rec.selisih, 0.0),
                            "credit": max(-rec.selisih, 0.0),
                        },
                    )
                )
            for line in rec.move_line_ids:
                baris.append(
                    (
                        0,
                        0,
                        {
                            "name": _("Pelunasan %s", line.move_id.name),
                            "account_id": line.account_id.id,
                            "partner_id": line.partner_id.id,
                            "debit": 0.0,
                            "credit": line.amount_residual,
                        },
                    )
                )
            move = self.env["account.move"].create(
                {
                    "move_type": "entry",
                    "journal_id": rec.journal_id.id,
                    "date": rec.tanggal,
                    "ref": f"{rec.name} - {label}",
                    "line_ids": baris,
                }
            )
            move.action_post()
            for line in rec.move_line_ids:
                lawan = move.line_ids.filtered(
                    lambda l, line=line: l.account_id == line.account_id
                    and l.name == _("Pelunasan %s", line.move_id.name)
                    and not l.reconciled
                )[:1]
                (line | lawan).reconcile()
            rec.write(
                {
                    "state": "reconciled",
                    "move_id": move.id,
                    "petugas_id": self.env.user.id,
                    "waktu_rekonsiliasi": fields.Datetime.now(),
                }
            )
            rec.message_post(
                body=_(
                    "Dana masuk %(dana)s dicocokkan dengan piutang %(piutang)s. "
                    "Selisih %(selisih)s dicatat pada %(akun)s.",
                    dana=currency.format(rec.dana_masuk),
                    piutang=currency.format(rec.jumlah_tercatat),
                    selisih=currency.format(rec.selisih),
                    akun=rec.akun_selisih_id.display_name or "-",
                )
            )
        return True

    def _validasi_rekonsiliasi(self):
        self.ensure_one()
        if self.state != "draft":
            raise UserError(_("Hanya rekonsiliasi berstatus Draf yang dapat diproses."))
        if not self.move_line_ids:
            raise UserError(_("Pilih piutang kanal yang akan dicocokkan."))
        if self.dana_masuk <= 0:
            raise UserError(_("Dana masuk harus lebih dari nol."))
        if self.move_line_ids.filtered(
            lambda l: l.reconciled or l.account_id != self.akun_piutang_id
        ):
            raise UserError(
                _("Sebagian piutang sudah terekonsiliasi atau bukan milik kanal ini.")
            )
        if not self.currency_id.is_zero(self.selisih):
            if not self.akun_selisih_id:
                raise UserError(_("Pilih akun untuk mencatat selisih."))
            if not self.keterangan_selisih:
                raise UserError(_("Isi keterangan selisih, mis. Komisi GoFood 20%."))

    def action_lihat_jurnal(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "res_model": "account.move",
            "res_id": self.move_id.id,
            "view_mode": "form",
        }

    def action_batalkan(self):
        """Koreksi tanpa menghapus jurnal asli: pencocokan dibuka lalu jurnal dibalik."""
        for rec in self:
            if rec.state != "reconciled":
                raise UserError(_("Hanya rekonsiliasi yang sudah diproses dapat dibatalkan."))
            if not rec.alasan_koreksi:
                raise UserError(_("Isi alasan koreksi sebelum membatalkan rekonsiliasi."))
            rec.move_id.line_ids.remove_move_reconcile()
            rec.move_id._reverse_moves(
                [{"date": fields.Date.context_today(rec), "ref": _("Koreksi %s", rec.name)}],
                cancel=True,
            )
            rec.state = "cancelled"
            rec.message_post(body=_("Rekonsiliasi dibatalkan: %s", rec.alasan_koreksi))
        return True
