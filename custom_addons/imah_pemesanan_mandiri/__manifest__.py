{
    "name": "Imah Babaturan - Pemesanan Mandiri",
    "summary": "Jadwal pengambilan dan identitas pelanggan untuk pesanan Bawa Pulang melalui menu QR (UC-05, FR-05)",
    "version": "17.0.1.1.0",
    "license": "LGPL-3",
    "author": "IF3141",
    "category": "Sales/Point of Sale",
    "depends": ["imah_babaturan_data", "imah_tiket_produksi", "pos_self_order"],
    "data": [
        "views/pos_order_views.xml",
        "data/bahasa.xml",
    ],
    "assets": {
        "pos_self_order.assets": [
            "imah_pemesanan_mandiri/static/src/**/*",
        ],
    },
}
