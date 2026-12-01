{
    "name": "Imah Babaturan - Otorisasi Kasir",
    "summary": "Refund dan pembatalan pesanan POS hanya oleh SPV Kasir, denah meja per cabang (UC-04, FR-03, FR-04)",
    "version": "17.0.1.0.0",
    "license": "LGPL-3",
    "author": "IF3141",
    "category": "Sales/Point of Sale",
    "depends": ["imah_babaturan_data", "pos_hr", "pos_restaurant"],
    "data": ["data/denah.xml"],
    "assets": {
        "point_of_sale._assets_pos": [
            "imah_kasir/static/src/**/*",
        ],
    },
}
