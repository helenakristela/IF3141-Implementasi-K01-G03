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
        if nilai:
            pos_config = self._verify_pos_config(access_token)
            pos_config.env["pos.order"].browse(hasil["id"]).write(nilai)
        return hasil
