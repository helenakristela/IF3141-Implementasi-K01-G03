from datetime import datetime, timedelta

import pytz

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

# Jam layanan pengambilan pesanan Bawa Pulang (waktu cabang).
JAM_BUKA = 8
JAM_TUTUP = 21
ZONA_WAKTU = "Asia/Jakarta"


class PosOrder(models.Model):
    _inherit = "pos.order"

    imah_waktu_ambil = fields.Datetime(string="Waktu Pengambilan", readonly=True)
    imah_nama_pelanggan = fields.Char(string="Nama Pemesan", readonly=True)
    imah_telepon = fields.Char(string="Telepon Pemesan", readonly=True)
    imah_email = fields.Char(string="Email Pemesan", readonly=True)

    def _imah_info_meja(self):
        if self.take_away and self.imah_nama_pelanggan:
            return _("Bawa Pulang: %s", self.imah_nama_pelanggan)
        return super()._imah_info_meja()

    def _imah_kirim_ke_produksi(self):
        """Pesanan dari menu QR langsung diteruskan ke Bar/Dapur (hanya item yang belum
        ditiketkan), tanpa menunggu kasir menekan Order."""
        self.sudo()._buat_tiket_produksi(sumber="bayar")

    @api.model
    def _imah_validasi_pengambilan(self, data):
        """Memvalidasi jadwal dan identitas pesanan Bawa Pulang dari menu QR.
        Mengembalikan nilai field yang siap disimpan."""
        nama = (data.get("nama") or "").strip()
        telepon = (data.get("telepon") or "").strip()
        email = (data.get("email") or "").strip()
        if not nama or not telepon:
            raise ValidationError(_("Nama dan nomor telepon pemesan wajib diisi."))
        if email and "@" not in email:
            raise ValidationError(_("Alamat email tidak valid."))
        try:
            waktu = datetime.strptime(data.get("waktu_utc", "")[:19], "%Y-%m-%dT%H:%M:%S")
        except ValueError as e:
            raise ValidationError(_("Jadwal pengambilan tidak valid.")) from e

        lokal = pytz.utc.localize(waktu).astimezone(pytz.timezone(ZONA_WAKTU))
        sekarang = pytz.utc.localize(fields.Datetime.now()).astimezone(lokal.tzinfo)
        if not JAM_BUKA <= lokal.hour < JAM_TUTUP:
            raise ValidationError(
                _("Pengambilan hanya dapat dijadwalkan pukul %02d.00 sampai %02d.00.", JAM_BUKA, JAM_TUTUP)
            )
        if lokal < sekarang - timedelta(minutes=5) or lokal.date() > sekarang.date() + timedelta(days=1):
            raise ValidationError(_("Pilih jadwal pengambilan hari ini atau besok."))
        return {
            "imah_waktu_ambil": waktu,
            "imah_nama_pelanggan": nama,
            "imah_telepon": telepon,
            "imah_email": email or False,
        }
