{
    "name": "Imah Babaturan - Kanal Eksternal",
    "summary": "Penerimaan pesanan GoFood/GrabFood serta transaksi historis OPaper dan ShopeeFood (UC-06, FR-06, FR-07)",
    "version": "17.0.1.0.0",
    "license": "LGPL-3",
    "author": "IF3141",
    "category": "Sales/Point of Sale",
    "depends": ["imah_babaturan_data", "imah_tiket_produksi"],
    # Urutan penting: security dulu, lalu view dan menu, baru data.
    "data": [
        "security/ir.model.access.csv",
        "views/penerimaan_transaksi_views.xml",
        "views/transaksi_historis_views.xml",
        "views/pos_config_views.xml",
        "views/menus.xml",
        "data/kode_kanal.xml",
    ],
}
