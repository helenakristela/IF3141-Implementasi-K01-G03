from odoo import _, api, fields, models
from odoo.exceptions import UserError


class MailTrackingValue(models.Model):
    """Setiap perubahan field yang dilacak (chatter) ditampilkan sebagai satu baris
    riwayat aktivitas (LogAktivitas.catatAktivitas dan tampilkanRiwayat)."""

    _inherit = "mail.tracking.value"

    imah_waktu = fields.Datetime(
        string="Waktu", related="mail_message_id.date", store=True, index=True
    )
    imah_pengguna_id = fields.Many2one(
        "res.users",
        string="Pengguna",
        related="mail_message_id.create_uid",
        store=True,
        index=True,
    )
    # Nama model dan field disalin sebagai teks agar pemeriksa yang bukan administrator
    # dapat mencari dan mengelompokkan tanpa hak membaca ir.model.fields.
    imah_model_name = fields.Char(
        string="Jenis Data", compute="_compute_imah_field", store=True, compute_sudo=True
    )
    imah_field_key = fields.Char(related="field_id.name", store=True, index=True)
    imah_field_name = fields.Char(
        string="Nama Field", compute="_compute_imah_field", store=True, compute_sudo=True
    )
    imah_res_model = fields.Char(related="mail_message_id.model", store=True)
    imah_res_id = fields.Many2oneReference(
        related="mail_message_id.res_id", model_field="imah_res_model", store=True
    )
    imah_record_name = fields.Char(
        string="Data", compute="_compute_imah_record_name", store=True
    )
    # Jenis field dibaca dari ir.model.fields, jadi dihitung dengan sudo agar Owner
    # yang bukan administrator tetap bisa membuka daftar riwayat.
    imah_nilai_lama = fields.Char(
        string="Nilai Lama", compute="_compute_imah_nilai", compute_sudo=True
    )
    imah_nilai_baru = fields.Char(
        string="Nilai Baru", compute="_compute_imah_nilai", compute_sudo=True
    )

    @api.depends("field_id")
    def _compute_imah_field(self):
        for track in self:
            track.imah_model_name = track.field_id.model_id.name
            track.imah_field_name = track.field_id.field_description

    @api.depends("mail_message_id")
    def _compute_imah_record_name(self):
        # Nama data saat perubahan terjadi; pesan tracking Odoo 17 tidak selalu
        # menyimpan record_name.
        for track in self:
            message = track.mail_message_id.sudo()
            nama = message.record_name
            if not nama and message.model in self.env and message.res_id:
                record = self.env[message.model].sudo().browse(message.res_id).exists()
                nama = record.display_name if record else False
            track.imah_record_name = nama

    @api.depends("field_id")
    def _compute_imah_nilai(self):
        for track in self:
            track.imah_nilai_lama = track._imah_format("old")
            track.imah_nilai_baru = track._imah_format("new")

    def _imah_format(self, prefix):
        self.ensure_one()
        jenis = self.field_id.ttype
        if jenis == "boolean":
            return _("Ya") if self[f"{prefix}_value_integer"] else _("Tidak")
        if jenis == "integer":
            return str(self[f"{prefix}_value_integer"])
        if jenis in ("float", "monetary"):
            nilai = self[f"{prefix}_value_float"]
            if self.currency_id:
                return self.currency_id.format(nilai)
            return f"{nilai:,.2f}"
        if jenis in ("date", "datetime"):
            nilai = self[f"{prefix}_value_datetime"]
            return fields.Datetime.to_string(nilai) if nilai else ""
        if jenis == "text":
            return self[f"{prefix}_value_text"] or ""
        return self[f"{prefix}_value_char"] or ""

    def action_buka_data(self):
        self.ensure_one()
        if not self.imah_res_model or not self.imah_res_id:
            raise UserError(_("Data asal tidak tersedia."))
        return {
            "type": "ir.actions.act_window",
            "res_model": self.imah_res_model,
            "res_id": self.imah_res_id,
            "view_mode": "form",
        }
