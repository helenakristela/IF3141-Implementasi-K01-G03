@echo off
setlocal
rem Memberi kata sandi uji untuk semua akun peran (*@imahbabaturan.test).
rem Kata sandi dibaca dari IMAH_DEMO_PASSWORD di .env (tidak di-commit).

set "SCRIPT_DIR=%~dp0"
for %%I in ("%SCRIPT_DIR%..") do set "PROJECT_DIR=%%~fI"
cd /d "%PROJECT_DIR%"

if not exist .env (
	echo Error: .env belum ada. Salin dari .env.example terlebih dahulu.
	exit /b 1
)
for /f "usebackq tokens=1,* delims==" %%A in (".env") do (
	if "%%A"=="IMAH_DEMO_PASSWORD" set "IMAH_DEMO_PASSWORD=%%B"
	if "%%A"=="ODOO_DB_NAME" set "ODOO_DB_NAME=%%B"
)
if "%IMAH_DEMO_PASSWORD%"=="" (
	echo Error: isi IMAH_DEMO_PASSWORD di .env.
	exit /b 1
)
if "%ODOO_DB_NAME%"=="" set "ODOO_DB_NAME=odoo_app"

docker compose run --rm -T -e IMAH_DEMO_PASSWORD web odoo shell -d %ODOO_DB_NAME% --no-http < scripts\siapkan_akun_demo.py
