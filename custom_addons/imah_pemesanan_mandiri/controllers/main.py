from odoo import http

from odoo.addons.pos_self_order.controllers.orders import PosSelfOrderController


class ImahPosSelfOrderController(PosSelfOrderController):
    @http.route()
    def process_new_order(self, order, access_token, table_identifier, device_type):
        pengambilan = order.get("imah_pengambilan") if order.get("take_away") else None
        nilai = None
        if pengambilan:
            # Divalidasi sebelum pesanan dibuat agar pesanan tidak tersimpan setengah jadi.
            pos_config = self._verify_pos_config(access_token)
            nilai = pos_config.env["pos.order"]._imah_validasi_pengambilan(pengambilan)
        hasil = super().process_new_order(order, access_token, table_identifier, device_type)
        pos_config = self._verify_pos_config(access_token)
        pesanan = pos_config.env["pos.order"].browse(hasil["id"])
        if nilai:
            pesanan.write(nilai)
        pesanan._imah_kirim_ke_produksi()
        return hasil

    @http.route()
    def update_existing_order(self, order, access_token, table_identifier):
        hasil = super().update_existing_order(order, access_token, table_identifier)
        pos_config = self._verify_pos_config(access_token)
        pos_config.env["pos.order"].browse(hasil["id"])._imah_kirim_ke_produksi()
        return hasil
