from odoo import api, models

# Konfigurasi POS milik Imah Babaturan beserta jurnal kas masing-masing cabang.
KASIR_CABANG = [
    ("imah_babaturan_data.pos_config_kebon_bibit", "CSKB", "Cash Kebon Bibit"),
    ("imah_babaturan_data.pos_config_tamansari", "CSTS", "Cash Tamansari"),
]


class PosConfig(models.Model):
    _inherit = "pos.config"

    @api.depends_context("imah_nama_cabang")
    def _compute_display_name(self):
        # Laporan dan riwayat memakai nama cabang saja, tanpa status sesi "(not used)" / "(nama kasir)".
        if self.env.context.get("imah_nama_cabang"):
            for config in self:
                config.display_name = config.name
            return
        super()._compute_display_name()

    @api.model
    def post_install_pos_localisation(self, companies=False):
        """Dipanggil Odoo setelah bagan akun dimuat. Pada saat itu jurnal sudah ada,
        sehingga metode pembayaran tunai per cabang baru dapat dibuat."""
        res = super().post_install_pos_localisation(companies=companies)
        self._imah_siapkan_kasir()
        return res

    @api.model
    def _imah_siapkan_kasir(self):
        milik_imah = self.browse()
        for xmlid, kode_jurnal, nama in KASIR_CABANG:
            config = self.env.ref(xmlid, raise_if_not_found=False)
            if not config or not config.company_id.chart_template:
                continue
            config.sudo()._ensure_cash_payment_method(kode_jurnal, nama)
            milik_imah |= config
        if not milik_imah:
            return
        # Odoo membuat POS contoh "Shop" dan "Restaurant" secara otomatis.
        # Keduanya diarsipkan agar yang tampil hanya kasir Kebon Bibit dan Tamansari.
        bawaan = (
            self.sudo()
            .search(
                [
                    ("company_id", "in", milik_imah.company_id.ids),
                    ("id", "not in", milik_imah.ids),
                ]
            )
            .filtered(lambda c: not c.has_active_session and not c.session_ids)
        )
        bawaan.active = False
