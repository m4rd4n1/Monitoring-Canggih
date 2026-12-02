<div align="center">

# 🖥️ Monitoring Canggih

**Aplikasi monitoring jaringan & perangkat real-time berbasis Python + Tkinter**

![Python](https://img.shields.io/badge/Python-3.8%2B-blue.svg)
![Version](https://img.shields.io/badge/Version-5.0-0ea5e9.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-0078D6.svg)

</div>

Monitoring Canggih memantau status **UP/DOWN**, latency, TTL, dan ketersediaan host/perangkat jaringan secara real-time. Dilengkapi alarm suara, notifikasi desktop, grafik latency, rekap gangguan harian, ekspor PDF/CSV, jadwal sholat, cuaca, doa harian, hingga pemutar media.

> Versi 5.0 adalah upgrade besar: tampilan dashboard modern, arsitektur modular, monitoring lebih akurat, statistik uptime, dan banyak fitur baru.

---

## ✨ Fitur Utama

### Monitoring & Diagnostik
- **Ping real-time** dengan interval, timeout, dan retry yang dapat diatur.
- Status **UP / DOWN / CEK**, latency (ms), TTL, serta deteksi *packet loss*.
- **Uptime 24 jam** per host dan rata-rata seluruh jaringan.
- **Grafik latency** 60 pemeriksaan terakhir, statistik min/rata-rata/maks, dan packet loss.
- Riwayat aktivitas **DOWN/UP** pada panel Aktivitas.
- Pencarian host, filter group, filter status, dan **sorting** dengan klik header kolom.
- Checkbox multi-host untuk aksi massal (hapus, RDP, buka web, timer).
- Menu konteks klik kanan, double-click untuk detail, dan shortcut keyboard.

### Alarm & Notifikasi
- Alarm **suara ("Mati")**, beep, keduanya, atau mode diam.
- **Toast notification** saat host DOWN maupun kembali ONLINE.
- Durasi alarm yang dapat diatur dan tombol **Stop Alarm**.
- Notifikasi pemulihan (recovery) dapat dimatikan.

### Rekap & Laporan
- Rekap harian host yang sedang offline + riwayat host yang sudah pulih.
- Pencarian dan filter berdasarkan **tanggal** dan **group/kategori**.
- Detail host offline real-time pada panel samping.
- Ekspor **PDF** (rapi, siap cetak) dan **CSV** (UTF-8 BOM untuk Excel).
- Opsi membuka file hasil ekspor langsung setelah disimpan.

### Akses Cepat
- **Remote Desktop (RDP)**, buka folder jaringan (`\\\\IP`), dan buka web perangkat (`http://IP`).
- Salin IP ke clipboard.
- Impor daftar host dari CSV dan ekspor daftar host.

### Dashboard & Widget
- Jam digital, tanggal, dan kartu ringkasan jaringan (Total/UP/DOWN/CEK).
- **Cuaca** (wttr.in) dengan animasi sesuai kondisi.
- **Jadwal sholat** (API Aladhan) dengan metode hisab yang dapat dipilih.
- Panel **Doa Harian** yang bisa ditulis sendiri.
- **Foto / video** dan **teks berjalan (marquee)**.
- **Tema terang & gelap** modern, skala font, tinggi baris, dan mode *always on top*.

### Keamanan & Keandalan
- Konfigurasi tersimpan otomatis dan ditulis secara **atomik** (tidak mudah corrupt).
- Kompatibel dengan file `monitoring_canggih.json` versi lama.
- Backup & restore konfigurasi, reset pengaturan default.
- Logging aplikasi dengan rotasi di `~/monitoring_canggih.log`.
- Thread monitoring terpisah dari UI sehingga antarmuka tetap responsif.

---

## 🚀 Cara Menjalankan

### Persyaratan
- Python **3.8+** (disarankan 3.10/3.11)
- Tkinter (biasanya sudah termasuk di installer Windows python.org)
- Opsional: `Pillow`, `opencv-python`, `reportlab`

### Instalasi dependensi
```bash
pip install -r requirements.txt
```

### Menjalankan aplikasi
```bash
python monitoring_canggih.py
```
Di Windows cukup klik dua kali **`run.bat`**.

Opsi diagnostik:
```bash
python monitoring_canggih.py --version   # tampilkan versi
python monitoring_canggih.py --check     # cek lokasi config/log & dependensi
```

---

## 📦 Build Menjadi EXE

```bat
build.bat
```

Hasil: `MonitoringCanggih.exe` (standalone, tanpa perlu Python di komputer tujuan).

---

## ⌨️ Pintasan Keyboard

| Tombol | Fungsi |
|---|---|
| `F5` | Periksa semua host sekarang |
| `Ctrl + F` | Fokus ke pencarian |
| `Ctrl + N` | Tambah host |
| `Ctrl + E` | Edit host terpilih |
| `Ctrl + R` | Buka rekap offline |
| `Ctrl + S` | Simpan konfigurasi |
| `Delete` | Hapus host terpilih |
| `Spasi` | Centang / hapus centang host |
| `Enter` | Buka detail host |
| `Esc` | Bersihkan pencarian |
| `F1` | Tentang aplikasi |

---

## 🧪 Testing

Logika inti dan integrasi konfigurasi dapat diuji tanpa GUI:

```bash
python -m unittest test_monitor_core test_gui_logic test_gui_smoke -v
```

---

## 📁 Struktur Proyek

```text
├── monitoring_canggih.py   # Launcher aplikasi
├── monitor_core.py         # Logika monitoring, ping, API, ekspor (tanpa GUI)
├── gui_app.py              # Antarmuka Tkinter modern
├── test_monitor_core.py    # Unit test core
├── test_gui_logic.py       # Test logika GUI dengan stub Tkinter
├── test_gui_smoke.py       # Smoke test alur aplikasi headless
├── requirements.txt        # Dependensi opsional
├── run.bat                 # Menjalankan aplikasi di Windows
├── build.bat               # Build EXE via PyInstaller
└── README.md               # Dokumentasi
```

Data pengguna disimpan di `~/monitoring_canggih.json` (atau di samping EXE jika file tersebut sudah ada). Log aplikasi berada di `~/monitoring_canggih.log`.

---

## 👨‍💻 Penulis & Dukungan

**Monitoring Canggih** — Developed by **Entong Betawi**

WhatsApp / Gopay / OVO: **0898 33 78 733**

📄 Lisensi MIT — silakan gunakan, modifikasi, dan kembangkan sesuai kebutuhan.