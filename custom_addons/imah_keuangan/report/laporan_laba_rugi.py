from odoo import fields, models, tools

KELOMPOK = [
    ("1_pendapatan", "Pendapatan Penjualan"),
    ("2_pendapatan_lain", "Pendapatan Lain-lain"),
    ("3_hpp", "Harga Pokok Penjualan"),
    ("4_beban", "Beban Operasional"),
    ("5_penyusutan", "Beban Penyusutan"),
]


class ImahLaporanLabaRugi(models.Model):
    """Laporan laba rugi dari jurnal yang telah diposting (Laporan.buatLaporanLabaRugi).
    Pendapatan bernilai positif dan beban bernilai negatif, sehingga total seluruh
    baris sama dengan laba (rugi) bersih periode yang difilter."""

    _name = "imah.laporan.laba.rugi"
    _description = "Laporan Laba Rugi"
    _auto = False
    _order = "date desc, kelompok, account_id"
    _rec_name = "account_id"

    date = fields.Date(string="Tanggal", readonly=True)
    company_id = fields.Many2one("res.company", readonly=True)
    currency_id = fields.Many2one("res.currency", readonly=True)
    journal_id = fields.Many2one("account.journal", string="Jurnal", readonly=True)
    move_id = fields.Many2one("account.move", string="Entri Jurnal", readonly=True)
    account_id = fields.Many2one("account.account", string="Akun", readonly=True)
    kelompok = fields.Selection(KELOMPOK, readonly=True)
    nilai = fields.Monetary(string="Nilai", readonly=True)

    def init(self):
        tools.drop_view_if_exists(self.env.cr, self._table)
        self.env.cr.execute(
            f"""
            CREATE OR REPLACE VIEW {self._table} AS (
                SELECT aml.id AS id,
                       aml.date AS date,
                       aml.company_id AS company_id,
                       aml.company_currency_id AS currency_id,
                       aml.journal_id AS journal_id,
                       aml.move_id AS move_id,
                       aml.account_id AS account_id,
                       CASE acc.account_type
                           WHEN 'income' THEN '1_pendapatan'
                           WHEN 'income_other' THEN '2_pendapatan_lain'
                           WHEN 'expense_direct_cost' THEN '3_hpp'
                           WHEN 'expense' THEN '4_beban'
                           ELSE '5_penyusutan'
                       END AS kelompok,
                       -aml.balance AS nilai
                  FROM account_move_line aml
                  JOIN account_account acc ON acc.id = aml.account_id
                 WHERE aml.parent_state = 'posted'
                   AND acc.account_type IN ('income', 'income_other', 'expense',
                                            'expense_direct_cost', 'expense_depreciation')
            )
            """
        )
