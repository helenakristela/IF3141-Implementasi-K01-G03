{
    "name": "Imah Babaturan - Riwayat Aktivitas",
    "summary": "Penelusuran perubahan data menu, penyesuaian stok, koreksi transaksi POS, dan persetujuan pembelian (UC-03, FR-18)",
    "version": "17.0.1.0.0",
    "license": "LGPL-3",
    "author": "IF3141",
    "category": "Productivity",
    "depends": ["imah_pengadaan", "pos_hr", "pos_self_order", "mail"],
    "application": True,
    # Urutan penting: security dulu, lalu view dan menu.
    "data": [
        "security/security.xml",
        "security/ir.model.access.csv",
        "views/mail_tracking_value_views.xml",
        "views/pos_order_views.xml",
        "views/menus.xml",
    ],
}
