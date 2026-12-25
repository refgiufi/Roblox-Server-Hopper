<div align="center">

# 🚀 Roblox Server Hopper

**Aplikasi desktop Windows modern untuk pindah server (*server hop*) game Roblox secara cepat, otomatis, dan 100% aman — tanpa exploit/injector.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/Platform-Windows-0078D6?style=for-the-badge&logo=windows&logoColor=white)](#)
[![GUI](https://img.shields.io/badge/UI-CustomTkinter-1F6AA5?style=for-the-badge)](#)
[![License: MIT](https://img.shields.io/badge/License-MIT-22C55E?style=for-the-badge)](LICENSE)
[![Instagram](https://img.shields.io/badge/Instagram-@Refgiufi-E4405F?style=for-the-badge&logo=instagram&logoColor=white)](https://www.instagram.com/refgiufi/)

<br />

<img src="assets/screenshot.png" alt="Roblox Server Hopper Screenshot" width="460" />

</div>

---

## ✨ Fitur Utama

- **⚡ Pre-Loaded Server List (Cepat & Anti Rate-Limit 429)**  
  Daftar server langsung dimuat otomatis saat aplikasi dibuka dalam **1 request ringan** (`10 / 25 / 50 / 100` server). Proses hop manual maupun auto-hop berjalan **instan** dari daftar lokal tanpa menunggu API lagi.
- **🎯 Strategi Pemilihan Server Fleksibel**  
  - **Paling Sepi** — Memprioritaskan server dengan pemain paling sedikit & ping terendah.
  - **Random** — Memilih server acak yang belum penuh.
  - **Rentang Pemain** — Filter khusus berdasarkan batas `Min Pemain` dan `Max Pemain`.
- **🔁 Auto-Hop 1-per-1 + Live Counter**  
  Pindah server otomatis sesuai interval (**Detik** atau **Menit**) dilengkapi panel counter real-time: **Hitung Mundur (`MM:SS`)**, **Progres Sudah Di-Hop**, dan **Total Hop Sesi**.
- **✅ Penanda Server `[✓ SUDAH HOP]`**  
  Setiap server yang sudah dikunjungi langsung ditandai agar tidak dimasuki ulang, dan akan di-reset bersih saat kamu klik **`↻ Refresh Server List`**.
- **⭐ Preset Daftar Game Favorit**  
  Simpan banyak game Roblox (Place ID atau langsung paste link `roblox.com/games/...`) ke dropdown preset agar mudah gonta-ganti game dalam 1 klik.
- **⌨️ Global Hotkey (Tetap Aktif Saat Bermain)**  
  Kontrol langsung dari dalam game tanpa perlu *Alt+Tab*.
- **🔄 Auto-Close Roblox Lama**  
  Opsi otomatis menutup `RobloxPlayerBeta.exe` sebelumnya agar tidak bentrok sesi saat join server baru.

---

## ⌨️ Hotkey Global

| Tombol | Fungsi |
| :---: | :--- |
| **`F8`** | **Hop Sekarang** — Langsung pindah ke server berikutnya yang belum di-Hop |
| **`F9`** | **Mulai / Stop Auto-Hop** — Mengaktifkan atau menghentikan timer Auto-Hop |

---

## 🛠️ Cara Menjalankan (Dari Source Code)

### 1. Clone Repository
```bash
git clone https://github.com/<username-kamu>/roblox-server-hopper.git
cd roblox-server-hopper
```

### 2. Install Dependensi
```bash
pip install -r requirements.txt
```

### 3. Jalankan Aplikasi
```bash
python hopper_app.py
```

---

## 📦 Build Menjadi File `.exe` (Standalone)

Ingin menjalankan tanpa membuka terminal atau tanpa repot menjalankan Python?

Cukup klik dua kali **`build_exe.bat`**, atau jalankan lewat Command Prompt / PowerShell:
```powershell
.\build_exe.bat
```
Setelah proses build PyInstaller selesai, file executable siap pakai akan tersedia di:
```text
dist\RobloxServerHopper.exe
```

---

## 📂 Struktur Proyek

```text
roblox-server-hopper/
├── assets/
│   └── screenshot.png     # Preview tampilan aplikasi
├── hopper_app.py          # Antarmuka GUI (CustomTkinter) & Global Hotkey
├── roblox_api.py          # Client Roblox Public Games API & Launcher roblox://
├── storage.py             # Penyimpanan konfigurasi & preset game (hopper_config.json)
├── build_exe.bat          # Script build otomatis ke .exe (PyInstaller)
├── requirements.txt       # Daftar dependensi Python
├── LICENSE                # Lisensi MIT
└── README.md              # Dokumentasi proyek
```

---

## 🛡️ Keamanan & Disclaimer

- Aplikasi ini **100% eksternal** dan hanya menggunakan **Roblox Public Games API** (`games.roblox.com/v1/games/{placeId}/servers/Public`) serta protokol resmi **`roblox://`**.
- **Tidak** menyuntikkan script, **tidak** memodifikasi client/memori Roblox, dan **tidak** meminta login atau menyimpan cookie/password akun Roblox.
- Proyek ini tidak berafiliasi dengan Roblox Corporation.

---

<div align="center">

Dibuat dengan ❤️ oleh **[@Refgiufi](https://www.instagram.com/refgiufi/)**

Jika tools ini membantu, jangan lupa kasih ⭐ di repository ini!

</div>
