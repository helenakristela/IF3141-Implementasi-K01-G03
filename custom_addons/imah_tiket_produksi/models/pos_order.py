import json
from collections import defaultdict

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class PosOrder(models.Model):
    _inherit = "pos.order"

    tiket_produksi_ids = fields.One2many("imah.tiket.produksi", "pos_order_id")
    tiket_produksi_count = fields.Integer(compute="_compute_tiket_produksi_count")

    def _compute_tiket_produksi_count(self):
        for order in self:
            order.tiket_produksi_count = len(order.tiket_produksi_ids)

    @api.model
    def _process_order(self, order, draft, existing_order):
        """Tombol Order di layar kasir menyimpan pesanan draf beserta daftar item yang
        sudah dikirim (last_order_preparation_change). Item tersebut langsung menjadi
        tiket, sehingga produksi dapat dimulai sebelum pelanggan membayar."""
        order_id = super()._process_order(order, draft, existing_order)
        pos_order = self.browse(order_id)
        if pos_order.exists() and pos_order.state == "draft":
            pos_order._buat_tiket_produksi(sumber="kirim")
        return order_id

    def action_pos_order_paid(self):
        res = super().action_pos_order_paid()
        # Item yang belum pernah dikirim (mis. pesanan kanal eksternal) dibuatkan tiket
        # saat pesanan dibayar.
        self._buat_tiket_produksi(sumber="bayar")
        return res

    def _jumlah_dikirim(self, sumber):
        """Jumlah per (produk, catatan) yang harus sudah menjadi tiket."""
        self.ensure_one()
        jumlah = defaultdict(float)
        if sumber == "kirim":
            try:
                perubahan = json.loads(self.last_order_preparation_change or "{}")
            except ValueError:
                perubahan = {}
            for item in perubahan.values():
                if item.get("product_id"):
                    kunci = (item["product_id"], item.get("note") or "")
                    jumlah[kunci] += item.get("quantity", 0)
        else:
            for line in self.lines:
                kunci = (line.product_id.id, line.customer_note or "")
                jumlah[kunci] += line.qty
        return jumlah

    def _buat_tiket_produksi(self, sumber="bayar"):
        """Membuat tiket per tujuan produksi untuk item yang belum ditiketkan
        (TiketProduksi.buatTiket dan teruskanKeTujuan). Dijalankan ulang berapa kali pun
        tidak menggandakan tiket karena hanya selisih jumlah yang dibuat."""
        Tujuan = self.env["imah.tujuan.produksi"].sudo()
        Tiket = self.env["imah.tiket.produksi"].sudo()
        Product = self.env["product.product"]
        tikets = Tiket.browse()
        for order in self:
            tujuan_list = Tujuan.search([("pos_config_id", "=", order.config_id.id)])
            if not tujuan_list:
                continue
            sudah = defaultdict(float)
            for line in order.sudo().tiket_produksi_ids.line_ids:
                sudah[(line.product_id.id, line.catatan or "")] += line.qty

            item_per_tujuan = defaultdict(list)
            for (product_id, catatan), qty in order._jumlah_dikirim(sumber).items():
                selisih = qty - sudah.get((product_id, catatan), 0.0)
                if selisih <= 0:
                    continue
                produk = Product.browse(product_id)
                tujuan = tujuan_list.filtered(
                    lambda t, p=produk: t.pos_categ_ids & p.pos_categ_ids
                )[:1]
                if tujuan:
                    item_per_tujuan[tujuan].append((produk, selisih, catatan))

            info_meja = order._imah_info_meja()
            for tujuan, items in item_per_tujuan.items():
                tikets |= Tiket.create(
                    {
                        "pos_order_id": order.id,
                        "tujuan_id": tujuan.id,
                        "table_info": info_meja,
                        "line_ids": [
                            (0, 0, {"product_id": p.id, "qty": q, "catatan": c or False})
                            for p, q, c in items
                        ],
                    }
                )
        return tikets

    def _imah_info_meja(self):
        """Keterangan tujuan antar pada tiket: nomor meja, pelanggan, atau nomor pesanan."""
        self.ensure_one()
        meja = (
            self.table_id.display_name
            if "table_id" in self._fields and self.table_id
            else False
        )
        return meja or self.partner_id.name or self.pos_reference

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
