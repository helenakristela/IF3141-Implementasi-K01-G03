#!/usr/bin/env bash
# Memberi kata sandi uji yang sama untuk semua akun peran (*@imahbabaturan.test) dan
# zona waktu Asia/Jakarta. Kata sandi dibaca dari IMAH_DEMO_PASSWORD di .env (tidak di-commit).
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_DIR"

if [ ! -f .env ]; then
	echo "Error: .env belum ada. Salin dari .env.example terlebih dahulu."
	exit 1
fi
set -a
# shellcheck disable=SC1091
. ./.env
set +a
if [ -z "${IMAH_DEMO_PASSWORD:-}" ]; then
	echo "Error: isi IMAH_DEMO_PASSWORD di .env (kata sandi uji akun peran)."
	exit 1
fi

DB="${ODOO_DB_NAME:-odoo_app}"
docker compose run --rm -T -e IMAH_DEMO_PASSWORD web odoo shell -d "$DB" --no-http < scripts/siapkan_akun_demo.py
