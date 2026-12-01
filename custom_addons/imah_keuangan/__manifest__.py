{
    "name": "Imah Babaturan - Keuangan dan Laporan",
    "summary": "Jurnal penjualan berpajak, rekonsiliasi pencairan kanal online, laporan penjualan, performa menu, dan laba rugi (UC-12, UC-13, FR-16, FR-17)",
    "version": "17.0.1.0.0",
    "license": "LGPL-3",
    "author": "IF3141",
    "category": "Accounting",
    "depends": ["imah_kanal_eksternal", "purchase"],
    "application": True,
    # Urutan penting: security dulu, lalu view dan menu, baru data.
    "data": [
        "security/ir.model.access.csv",
        "views/rekonsiliasi_kanal_views.xml",
        "views/pos_payment_method_views.xml",
        "views/laporan_views.xml",
        "views/menus.xml",
        "data/sequence.xml",
        "data/keuangan.xml",
    ],
}
