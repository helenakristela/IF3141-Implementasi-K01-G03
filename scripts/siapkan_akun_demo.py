# Dijalankan lewat "odoo shell" oleh siapkan_akun_demo.sh / .cmd (variabel env tersedia).
import os

users = env["res.users"].search([("login", "=like", "%@imahbabaturan.test")])
for user in users:
    user.password = os.environ["IMAH_DEMO_PASSWORD"]
(users | env.ref("base.user_admin")).write({"tz": "Asia/Jakarta"})
env.cr.commit()
print("%d akun peran siap dipakai." % len(users))
