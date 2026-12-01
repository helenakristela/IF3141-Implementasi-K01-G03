from odoo import api, models


class PosConfig(models.Model):
    _inherit = "pos.config"

    @api.model
    def _imah_siapkan_bahasa(self):
        """Mengaktifkan Bahasa Indonesia beserta terjemahannya lalu menjadikannya bahasa
        utama menu QR kedua cabang."""
        Lang = self.env["res.lang"].with_context(active_test=False)
        indonesia = Lang.search([("code", "=", "id_ID")], limit=1)
        if not indonesia.active:
            self.env["base.language.install"].create(
                {"lang_ids": [(6, 0, indonesia.ids)], "overwrite": False}
            ).lang_install()
        inggris = Lang.search([("code", "=", "en_US")], limit=1)
        for xmlid in (
            "imah_babaturan_data.pos_config_kebon_bibit",
            "imah_babaturan_data.pos_config_tamansari",
        ):
            config = self.env.ref(xmlid, raise_if_not_found=False)
            if config:
                config.write(
                    {
                        "self_ordering_default_language_id": indonesia.id,
                        "self_ordering_available_language_ids": [(6, 0, (indonesia | inggris).ids)],
                    }
                )
                # Tombol utama menu QR: "Pesan Sekarang" dalam Bahasa Indonesia.
                tautan = self.env["pos_self_order.custom_link"].search(
                    [("pos_config_ids", "in", config.ids), ("url", "like", "/products")]
                )
                tautan.with_context(lang="id_ID").write({"name": "Pesan Sekarang"})
