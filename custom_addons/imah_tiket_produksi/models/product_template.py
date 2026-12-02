from odoo import _, models
from odoo.exceptions import AccessError


class ProductTemplate(models.Model):
    _inherit = "product.template"

    def _imah_atur_ketersediaan(self, tersedia):
        """Bagian Produksi menandai menu habis atau tersedia kembali. Hak tulis produk
        tidak diberikan agar harga dan data menu lain tetap hanya diubah Support Manager,
        sehingga yang diubah di sini hanya status jual di POS dan pemesanan mandiri."""
        if not self.env.user.has_group("imah_tiket_produksi.group_produksi_user"):
            raise AccessError(_("Hanya Bagian Produksi yang dapat mengubah ketersediaan menu."))
        vals = {"available_in_pos": tersedia}
        if "self_order_available" in self._fields:
            vals["self_order_available"] = tersedia
        # sudo() tidak mengganti pengguna, sehingga riwayat perubahan tetap atas nama petugas.
        self.sudo().write(vals)

    def action_imah_tandai_habis(self):
        self._imah_atur_ketersediaan(False)

    def action_imah_tersedia_kembali(self):
        self._imah_atur_ketersediaan(True)
