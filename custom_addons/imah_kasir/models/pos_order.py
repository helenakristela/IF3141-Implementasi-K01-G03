from odoo import _, api, models
from odoo.exceptions import UserError


class PosOrder(models.Model):
    _inherit = "pos.order"

    @api.model
    def _imah_karyawan_berwenang(self, config, employee):
        """Karyawan berkewenangan Advanced (SPV Kasir) atau pengguna POS Administrator."""
        if not config.module_pos_hr or not employee:
            return True
        return employee in config.advanced_employee_ids or (
            employee.user_id and config.group_pos_manager_id in employee.user_id.groups_id
        )

    @api.model
    def _process_order(self, order, draft, existing_order):
        """Pembayaran.otorisasiKoreksi: refund yang dikirim dari kasir tanpa kewenangan
        SPV ditolak, meskipun tombol di layar kasir sudah dibatasi."""
        data = order["data"]
        ada_refund = any(
            line[2].get("refunded_orderline_id") for line in data.get("lines", []) if len(line) > 2
        )
        if ada_refund and not draft:
            session = self.env["pos.session"].browse(data.get("pos_session_id"))
            employee = self.env["hr.employee"].browse(data.get("employee_id") or [])
            if not self._imah_karyawan_berwenang(session.config_id, employee):
                raise UserError(_("Refund hanya dapat dilakukan oleh SPV Kasir."))
        return super()._process_order(order, draft, existing_order)


class PosConfig(models.Model):
    _inherit = "pos.config"

    @api.model
    def _imah_rapikan_denah(self):
        """Odoo membuat denah bawaan bernama perusahaan saat POS restoran dibuat sebelum
        denah cabang ada. Denah itu dilepas agar kasir hanya melihat denah cabang."""
        for kode in ("kebon_bibit", "tamansari"):
            config = self.env.ref(f"imah_babaturan_data.pos_config_{kode}", raise_if_not_found=False)
            denah = self.env.ref(f"imah_babaturan_data.floor_{kode}", raise_if_not_found=False)
            # Odoo menolak perubahan denah selama sesi kasir masih terbuka; denah
            # dirapikan pada pemasangan atau upgrade berikutnya.
            if not config or not denah or config.has_active_session:
                continue
            for floor in config.floor_ids - denah:
                floor.pos_config_ids = [(3, config.id)]
