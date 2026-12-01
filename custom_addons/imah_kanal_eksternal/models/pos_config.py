from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

# Kanal pesan antar beserta kode jurnal, akun bank, dan akun piutangnya.
KANAL = [
    # (kunci, nama, kode jurnal, kode akun bank, kode akun piutang)
    ("gofood", "GoFood", "GOF", "11120007", "11230001"),
    ("grabfood", "GrabFood", "GRF", "11120008", "11230002"),
]


class PosConfig(models.Model):
    _inherit = "pos.config"

    imah_kode_cabang = fields.Char(
        string="Kode Cabang",
        index=True,
        help="Kode cabang yang dikirim kanal eksternal, mis. KB untuk Kebon Bibit.",
    )

    @api.constrains("imah_kode_cabang", "company_id")
    def _check_kode_cabang_unik(self):
        for config in self.filtered("imah_kode_cabang"):
            if self.search_count(
                [
                    ("id", "!=", config.id),
                    ("company_id", "=", config.company_id.id),
                    ("imah_kode_cabang", "=ilike", config.imah_kode_cabang),
                ]
            ):
                raise ValidationError(
                    _("Kode cabang %s sudah dipakai POS lain.", config.imah_kode_cabang)
                )

    @api.model
    def post_install_pos_localisation(self, companies=False):
        """Metode Tunai per cabang dibuat modul data pada titik ini, sehingga penyesuaian
        metode pembayaran kasir dijalankan ulang setelahnya."""
        res = super().post_install_pos_localisation(companies=companies)
        self._imah_siapkan_kanal()
        return res

    @api.model
    def _imah_cari_cabang(self, kode):
        """Mencari POS berdasarkan kode cabang (KB/TS) atau nama cabang."""
        kode = (kode or "").strip()
        if not kode:
            return self.browse()
        domain = [("company_id", "=", self.env.company.id)]
        config = self.search(domain + [("imah_kode_cabang", "=ilike", kode)])
        if not config:
            config = self.search(domain + [("name", "=ilike", kode)])
        return config if len(config) == 1 else self.browse()

    @api.model
    def _imah_siapkan_kanal(self):
        """Membuat akun, jurnal, dan metode pembayaran GoFood/GrabFood lalu
        memasangnya pada POS Kebon Bibit dan Tamansari. Aman dijalankan berulang."""
        company = self.env.ref("base.main_company")
        if not company.chart_template:
            # Bagan akun belum dimuat; dipanggil ulang setelah bagan akun selesai dimuat.
            return
        Account = self.env["account.account"].sudo()
        Journal = self.env["account.journal"].sudo()
        Method = self.env["pos.payment.method"].sudo()
        configs = self.browse()
        for xmlid in (
            "imah_babaturan_data.pos_config_kebon_bibit",
            "imah_babaturan_data.pos_config_tamansari",
        ):
            config = self.env.ref(xmlid, raise_if_not_found=False)
            if config:
                configs |= config
        for kunci, nama, kode_jurnal, kode_bank, kode_piutang in KANAL:
            akun_bank = _cari_atau_buat(
                Account,
                f"imah_kanal_eksternal.akun_bank_{kunci}",
                [("code", "=", kode_bank), ("company_id", "=", company.id)],
                {
                    "code": kode_bank,
                    "name": f"Bank {nama}",
                    "account_type": "asset_cash",
                    "company_id": company.id,
                },
            )
            akun_piutang = _cari_atau_buat(
                Account,
                f"imah_kanal_eksternal.akun_piutang_{kunci}",
                [("code", "=", kode_piutang), ("company_id", "=", company.id)],
                {
                    "code": kode_piutang,
                    "name": f"Piutang {nama}",
                    "account_type": "asset_current",
                    "reconcile": True,
                    "company_id": company.id,
                },
            )
            jurnal = _cari_atau_buat(
                Journal,
                f"imah_kanal_eksternal.jurnal_{kunci}",
                [("code", "=", kode_jurnal), ("company_id", "=", company.id)],
                {
                    "name": nama,
                    "code": kode_jurnal,
                    "type": "bank",
                    "default_account_id": akun_bank.id,
                    "company_id": company.id,
                },
            )
            metode = _cari_atau_buat(
                Method,
                f"imah_kanal_eksternal.metode_{kunci}",
                [("name", "=", nama), ("company_id", "=", company.id)],
                {
                    "name": nama,
                    "journal_id": jurnal.id,
                    # Dana dari platform baru masuk saat pencairan, sehingga pembayaran
                    # dicatat sebagai piutang kanal sampai direkonsiliasi (FR-16).
                    "outstanding_account_id": akun_piutang.id,
                    "company_id": company.id,
                },
            )
            for config in configs:
                if metode not in config.payment_method_ids and not config.has_active_session:
                    config.sudo().payment_method_ids = [(4, metode.id)]
        self._imah_siapkan_metode_kasir(company, configs)

    @api.model
    def _imah_siapkan_metode_kasir(self, company, configs):
        """Menyamakan metode pembayaran kasir dengan instance daring: Tunai, Kartu,
        dan Akun Pelanggan, selain GoFood dan GrabFood."""
        Method = self.env["pos.payment.method"].sudo()
        for config in configs:
            for tunai in config.payment_method_ids.filtered("is_cash_count"):
                if tunai.name != "Tunai":
                    tunai.name = "Tunai"
        bank = self.env["account.journal"].sudo().search(
            [("type", "=", "bank"), ("code", "=", "BNK1"), ("company_id", "=", company.id)],
            limit=1,
        )
        kartu = _cari_atau_buat(
            Method,
            "imah_kanal_eksternal.metode_kartu",
            [("name", "=", "Kartu"), ("company_id", "=", company.id)],
            {"name": "Kartu", "journal_id": bank.id, "company_id": company.id},
        )
        akun_pelanggan = _cari_atau_buat(
            Method,
            "imah_kanal_eksternal.metode_akun_pelanggan",
            [("name", "=", "Akun Pelanggan"), ("company_id", "=", company.id)],
            {
                "name": "Akun Pelanggan",
                "split_transactions": True,
                "company_id": company.id,
            },
        )
        kanal = Method.browse(
            [
                m.id
                for m in (
                    self.env.ref("imah_kanal_eksternal.metode_gofood", raise_if_not_found=False),
                    self.env.ref("imah_kanal_eksternal.metode_grabfood", raise_if_not_found=False),
                )
                if m
            ]
        )
        for config in configs:
            if config.has_active_session:
                continue
            tunai = config.payment_method_ids.filtered("is_cash_count")[:1]
            config.sudo().payment_method_ids = [(6, 0, (tunai | kartu | akun_pelanggan | kanal).ids)]


def _cari_atau_buat(model, xmlid, domain, vals):
    """Mengembalikan record ber-xmlid; jika belum ada, cari dengan domain atau buat baru
    lalu daftarkan xmlid-nya agar dapat dirujuk modul lain dan test."""
    record = model.env.ref(xmlid, raise_if_not_found=False)
    if record:
        return record
    record = model.search(domain, limit=1) or model.create(vals)
    model.env["ir.model.data"]._update_xmlids(
        [{"xml_id": xmlid, "record": record, "noupdate": True}]
    )
    return record
