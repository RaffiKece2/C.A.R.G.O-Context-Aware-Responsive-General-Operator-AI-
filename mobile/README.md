# C.A.R.G.O Mobile

Mobile adalah client Android berbasis Kivy yang mengirim pesan teks ke laptop.
Server laptop memakai `core.agent_mobile.AgentMobile` dan `core.memory_mobile.MemoryMobile`.
Tidak menggunakan AgentDesktop atau MemoryDesktop.

## Menjalankan server di laptop (PowerShell)

```powershell
$env:CARGO_MOBILE_API_TOKEN = "buat-token-rahasia-yang-panjang"
py mobile/server.py
```

Server berjalan pada `0.0.0.0:8001`. Pastikan Ollama aktif dan model yang
dikonfigurasi di `OLLAMA_MODEL` tersedia. Berikan izin Windows Firewall untuk
port TCP 8001 pada jaringan privat tepercaya. Jangan membuka port langsung
ke internet.

## Menjalankan UI untuk uji desktop

```powershell
py -m pip install kivy requests
py mobile/cargo.py
```

Atur URL, misalnya `http://192.168.1.10:8001`, dan token yang sama dengan
`CARGO_MOBILE_API_TOKEN`.

## Build APK (WSL2 / Ubuntu)

```bash
cd mobile
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip buildozer
buildozer android debug
```

APK akan berada di `mobile/bin/`. Build pertama mengunduh Android SDK/NDK.

## Pemisahan data

`MemoryMobile` menyimpan data ke folder `dataset_mobile/` agar percakapan
mobile tidak bercampur dengan data Desktop.
