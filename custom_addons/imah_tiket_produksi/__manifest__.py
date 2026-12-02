{
    "name": "Imah Babaturan - Tiket Produksi",
    "summary": "Tiket pesanan untuk dapur dan bar beserta status pengerjaannya (UC-07, FR-08, FR-09)",
    "version": "17.0.1.3.0",
    "license": "LGPL-3",
    "author": "IF3141",
    "category": "Sales/Point of Sale",
    "depends": ["point_of_sale", "mail"],
    "application": True,
    # Urutan penting: security dulu, lalu view dan menu, baru data awal.
    "data": [
        "security/security.xml",
        "security/ir.model.access.csv",
        "views/tujuan_produksi_views.xml",
        "views/tiket_produksi_views.xml",
        "views/pos_order_views.xml",
        "views/ketersediaan_menu_views.xml",
        "views/menus.xml",
        "data/sequence.xml",
    ],
}
