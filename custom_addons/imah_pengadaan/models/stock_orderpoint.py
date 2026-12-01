from odoo import api, models

# Batas minimum dan maksimum bahan di gudang Kebon Bibit, sama dengan instance daring.
BATAS_STOK = [
    ("bahan_kopi_arabika", 1000, 3000),
    ("bahan_susu_segar", 3000, 10000),
    ("bahan_gula_aren", 1000, 3000),
    ("bahan_roti_tawar", 50, 100),
    ("bahan_mentega", 1500, 3000),
    ("bahan_bubuk_cokelat", 1000, 2000),
]


class StockWarehouseOrderpoint(models.Model):
    _inherit = "stock.warehouse.orderpoint"

    @api.model
    def _imah_siapkan_batas_stok(self):
        """Membuat aturan pemesanan ulang bertipe manual. Aturan dibuat atas nama
        admin, karena Odoo menghapus aturan manual milik superuser setelah Order Once
        sehingga batas minimum dan maksimum akan hilang."""
        admin = self.env.ref("base.user_admin")
        warehouse = self.env.ref("stock.warehouse0")
        for kode, minimum, maksimum in BATAS_STOK:
            xmlid = f"imah_pengadaan.orderpoint_kb_{kode}"
            if self.env.ref(xmlid, raise_if_not_found=False):
                continue
            product = self.env.ref(f"imah_babaturan_data.{kode}")
            orderpoint = self.search(
                [
                    ("product_id", "=", product.id),
                    ("location_id", "=", warehouse.lot_stock_id.id),
                ],
                limit=1,
            )
            vals = {
                "product_id": product.id,
                "warehouse_id": warehouse.id,
                "location_id": warehouse.lot_stock_id.id,
                "product_min_qty": minimum,
                "product_max_qty": maksimum,
                "trigger": "manual",
            }
            if orderpoint:
                orderpoint.write(vals)
            else:
                orderpoint = self.with_user(admin).create(vals)
            self.env["ir.model.data"]._update_xmlids(
                [{"xml_id": xmlid, "record": orderpoint, "noupdate": True}]
            )
