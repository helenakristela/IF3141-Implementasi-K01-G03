from odoo import _, fields, models
from odoo.exceptions import UserError


class PosOrder(models.Model):
    _inherit = "pos.order"

    tiket_produksi_ids = fields.One2many("imah.tiket.produksi", "pos_order_id")
    tiket_produksi_count = fields.Integer(compute="_compute_tiket_produksi_count")

    def _compute_tiket_produksi_count(self):
        for order in self:
            order.tiket_produksi_count = len(order.tiket_produksi_ids)

    def action_pos_order_paid(self):
        res = super().action_pos_order_paid()
        self._buat_tiket_produksi()
        return res

    def _buat_tiket_produksi(self):
        """Memecah baris pesanan menjadi tiket per tujuan produksi (buatTiket + teruskanKeTujuan)."""
        Tujuan = self.env["imah.tujuan.produksi"].sudo()
        Tiket = self.env["imah.tiket.produksi"].sudo()
        tikets = Tiket.browse()
        for order in self:
            tujuan_list = Tujuan.search([("pos_config_id", "=", order.config_id.id)])
            if not tujuan_list:
                continue
            item_per_tujuan = {}
            for line in order.lines:
                if line.qty <= 0:
                    continue
                tujuan = tujuan_list.filtered(
                    lambda t: t.pos_categ_ids & line.product_id.pos_categ_ids
                )[:1]
                if tujuan:
                    item_per_tujuan.setdefault(tujuan, []).append(line)
            sudah_ada = order.tiket_produksi_ids.tujuan_id
            meja = (
                order.table_id.display_name
                if "table_id" in order._fields and order.table_id
                else False
            )
            for tujuan, lines in item_per_tujuan.items():
                if tujuan in sudah_ada:
                    continue
                tikets |= Tiket.create(
                    {
                        "pos_order_id": order.id,
                        "tujuan_id": tujuan.id,
                        "table_info": meja
                        or order.partner_id.name
                        or order.pos_reference,
                        "line_ids": [
                            (
                                0,
                                0,
                                {
                                    "product_id": line.product_id.id,
                                    "qty": line.qty,
                                    "catatan": line.customer_note or False,
                                },
                            )
                            for line in lines
                        ],
                    }
                )
        return tikets

    def action_buat_tiket_produksi(self):
        """Tombol manual untuk pesanan yang dibayar sebelum tujuan produksi disiapkan."""
        for order in self:
            if order.state not in ("paid", "done", "invoiced"):
                raise UserError(
                    _("Tiket hanya dibuat untuk pesanan yang sudah dibayar.")
                )
        self._buat_tiket_produksi()
        return self.action_lihat_tiket_produksi()

    def action_lihat_tiket_produksi(self):
        self.ensure_one()
        action = self.env["ir.actions.actions"]._for_xml_id(
            "imah_tiket_produksi.imah_tiket_produksi_action"
        )
        action["domain"] = [("pos_order_id", "=", self.id)]
        action["context"] = {}
        return action
