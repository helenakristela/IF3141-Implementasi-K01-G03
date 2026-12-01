{
    "name": "Imah Babaturan - Persediaan",
    "summary": "Alasan bahan terbuang dan validasi jumlah scrap (UC-09, FR-11)",
    "version": "17.0.1.0.0",
    "license": "LGPL-3",
    "author": "IF3141",
    "category": "Inventory/Inventory",
    "depends": ["imah_babaturan_data", "stock"],
    "data": [
        "security/ir.model.access.csv",
        "views/stock_scrap_views.xml",
        "data/alasan_scrap.xml",
    ],
}
