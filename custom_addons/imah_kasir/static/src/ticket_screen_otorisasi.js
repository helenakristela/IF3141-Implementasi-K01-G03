/** @odoo-module */

import { patch } from "@web/core/utils/patch";
import { _t } from "@web/core/l10n/translation";
import { TicketScreen } from "@point_of_sale/app/screens/ticket_screen/ticket_screen";
import { ErrorPopup } from "@point_of_sale/app/errors/popups/error_popup";

// Pembatalan pesanan dan refund hanya boleh dilakukan karyawan berkewenangan
// Advanced (SPV Kasir). Kasir dengan kewenangan Basic diminta berganti petugas.
patch(TicketScreen.prototype, {
    _imahBolehKoreksi() {
        if (!this.pos.config.module_pos_hr) {
            return true;
        }
        const cashier = this.pos.get_cashier();
        if (cashier && cashier.role === "manager") {
            return true;
        }
        this.popup.add(ErrorPopup, {
            title: _t("Perlu SPV Kasir"),
            body: _t(
                "Pembatalan dan refund hanya dapat dilakukan oleh SPV Kasir. Klik nama kasir di kanan atas lalu pilih SPV Kasir."
            ),
        });
        return false;
    },
    async onDoRefund() {
        if (!this._imahBolehKoreksi()) {
            return;
        }
        return super.onDoRefund(...arguments);
    },
    async onDeleteOrder(order) {
        if (order && order.get_orderlines().length > 0 && !this._imahBolehKoreksi()) {
            return false;
        }
        return super.onDeleteOrder(...arguments);
    },
});
