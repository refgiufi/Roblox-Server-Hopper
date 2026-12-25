<div align="center">

# 🚀 Roblox Server Hopper

**A fast, modern Windows desktop utility to server-hop any Roblox experience automatically or on demand — 100% external and safe, with zero exploits or client injection.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/Platform-Windows-0078D6?style=for-the-badge&logo=windows&logoColor=white)](#)
[![GUI](https://img.shields.io/badge/UI-CustomTkinter-1F6AA5?style=for-the-badge)](#)
[![License: MIT](https://img.shields.io/badge/License-MIT-22C55E?style=for-the-badge)](LICENSE)
[![Instagram](https://img.shields.io/badge/Instagram-@Refgiufi-E4405F?style=for-the-badge&logo=instagram&logoColor=white)](https://www.instagram.com/refgiufi/)

<br />

<img src="assets/screenshot.png" alt="Roblox Server Hopper Screenshot" width="460" />

</div>

---

## ✨ Features

- **⚡ Pre-Loaded Server List (Instant Hop & Anti Rate-Limit 429)**  
  Automatically fetches public servers on startup in a **single lightweight API request** (`10 / 25 / 50 / 100` servers). Both manual and auto hops launch **instantly** from the local cache without spamming the Roblox API.
- **🎯 Flexible Server Selection Strategies**  
  - **Lowest Players** — Prioritizes the emptiest servers with the lowest ping.
  - **Random** — Picks a random non-full server.
  - **Player Range** — Filters servers within your custom `Min Players` and `Max Players` bounds.
- **🔁 1-by-1 Auto-Hop with Live Counters**  
  Automatically cycles through servers on a configurable interval (**Seconds** or **Minutes**) with a real-time dashboard displaying **Countdown (`MM:SS`)**, **Hopped Progress**, and **Session Hops**.
- **✅ Hopped Server Tracking (`[✓ HOPPED]`)**  
  Every server you join is marked `[✓ HOPPED]` so you never land in the same server twice. Clicking **`↻ Refresh Server List`** fetches a fresh batch and resets all markers.
- **⭐ Favorite Game Presets**  
  Save multiple Roblox games (by Place ID or direct `roblox.com/games/...` URL) into a preset dropdown for 1-click switching.
- **⌨️ Global Hotkeys (Works In-Game)**  
  Trigger hops or toggle Auto-Hop anytime without Alt-Tabbing out of Roblox.
- **🔄 Auto-Close Existing Roblox Client**  
  Optional toggle (enabled by default) to cleanly close `RobloxPlayerBeta.exe` before joining the next server to prevent session conflicts.

---

## ⌨️ Global Hotkeys

| Key | Action |
| :---: | :--- |
| **`F8`** | **Hop Now** — Instantly join the next unvisited server in the loaded list |
| **`F9`** | **Start / Stop Auto-Hop** — Toggle the automatic interval server hopper |

---

## 🛠️ Quick Start (From Source)

### 1. Clone the Repository
```bash
git clone https://github.com/refgiufi/Roblox-Server-Hopper.git
cd Roblox-Server-Hopper
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Run the App
```bash
python hopper_app.py
```

---

## 📦 Build Standalone `.exe` (Windows)

Prefer a single executable you can double-click without opening a terminal?

Double-click **`build_exe.bat`**, or run it from PowerShell / Command Prompt:
```powershell
.\build_exe.bat
```
Once PyInstaller finishes, your standalone executable will be located at:
```text
dist\RobloxServerHopper.exe
```

---

## 📂 Project Structure

```text
Roblox-Server-Hopper/
├── assets/
│   └── screenshot.png     # Application UI preview
├── hopper_app.py          # CustomTkinter desktop GUI & global hotkeys
├── roblox_api.py          # Roblox Public Games API client & roblox:// launcher
├── storage.py             # Persistent settings & game presets (hopper_config.json)
├── build_exe.bat          # One-click PyInstaller build script
├── requirements.txt       # Python dependencies
├── LICENSE                # MIT License
└── README.md              # Documentation
```

---

## 🛡️ Safety & Disclaimer

- This tool is **100% external** and only uses the official **Roblox Public Games API** (`games.roblox.com/v1/games/{placeId}/servers/Public`) together with the official **`roblox://`** URI protocol.
- It does **not** inject scripts, modify Roblox memory/files, or collect/store any Roblox login credentials or cookies.
- This project is not affiliated with or endorsed by Roblox Corporation.

---

<div align="center">

Created with ❤️ by **[@Refgiufi](https://www.instagram.com/refgiufi/)**

If you find this tool useful, consider giving this repository a ⭐!

</div>
