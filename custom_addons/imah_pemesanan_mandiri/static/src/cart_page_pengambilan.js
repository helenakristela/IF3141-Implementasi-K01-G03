/** @odoo-module */

import { useState } from "@odoo/owl";
import { patch } from "@web/core/utils/patch";
import { CartPage } from "@pos_self_order/app/pages/cart_page/cart_page";

// Jam layanan pengambilan (waktu cabang) dan jarak antarslot dalam menit.
const JAM_BUKA = 8;
const JAM_TUTUP = 21;
const JARAK_SLOT = 30;
// Slot paling cepat yang dapat dipilih sejak pesanan dibuat (menit).
const WAKTU_PERSIAPAN = 15;

function duaDigit(angka) {
    return String(angka).padStart(2, "0");
}

patch(CartPage.prototype, {
    setup() {
        super.setup(...arguments);
        this.pengambilan = useState({
            tampil: false,
            hari: "0",
            slot: "",
            nama: "",
            email: "",
            telepon: "",
            galat: "",
        });
    },

    get perluJadwalPengambilan() {
        const order = this.selfOrder.currentOrder;
        return (
            this.selfOrder.config.self_ordering_mode === "mobile" &&
            order.take_away &&
            !order.isAlreadySent &&
            !order.imah_pengambilan
        );
    },

    get daftarHari() {
        return [
            { value: "0", label: "Hari ini" },
            { value: "1", label: "Besok" },
        ];
    },

    get daftarSlot() {
        const sekarang = new Date();
        const tanggal = new Date();
        tanggal.setDate(tanggal.getDate() + parseInt(this.pengambilan.hari));
        const slot = [];
        for (let menit = JAM_BUKA * 60; menit < JAM_TUTUP * 60; menit += JARAK_SLOT) {
            const waktu = new Date(tanggal);
            waktu.setHours(Math.floor(menit / 60), menit % 60, 0, 0);
            if (waktu - sekarang >= WAKTU_PERSIAPAN * 60000) {
                slot.push({
                    value: waktu.toISOString(),
                    label: `${duaDigit(waktu.getHours())}.${duaDigit(waktu.getMinutes())}`,
                });
            }
        }
        return slot;
    },

    pilihHari(hari) {
        this.pengambilan.hari = hari;
        this.pengambilan.slot = "";
    },

    async pay() {
        if (this.perluJadwalPengambilan && !this.selfOrder.rpcLoading) {
            this.pengambilan.galat = "";
            this.pengambilan.tampil = true;
            return;
        }
        return super.pay(...arguments);
    },

    batalPengambilan() {
        this.pengambilan.tampil = false;
    },

    async konfirmasiPengambilan() {
        const data = this.pengambilan;
        if (!data.slot) {
            data.galat = "Pilih slot waktu pengambilan.";
            return;
        }
        if (!data.nama.trim() || !data.telepon.trim()) {
            data.galat = "Nama dan nomor telepon wajib diisi.";
            return;
        }
        if (data.email.trim() && !data.email.includes("@")) {
            data.galat = "Alamat email tidak valid.";
            return;
        }
        this.selfOrder.currentOrder.imah_pengambilan = {
            waktu_utc: data.slot,
            nama: data.nama.trim(),
            telepon: data.telepon.trim(),
            email: data.email.trim(),
        };
        data.tampil = false;
        await this.pay();
    },
});
