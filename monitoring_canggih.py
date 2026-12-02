# -*- coding: utf-8 -*-
"""Monitoring Canggih v5 - entry point aplikasi.

Kode telah dipecah menjadi:
  - monitor_core.py : logika monitoring, ping, API, dan ekspor (tanpa GUI)
  - gui_app.py      : antarmuka Tkinter
  - monitoring_canggih.py : launcher (file ini)

Menjalankan aplikasi tetap sama: python monitoring_canggih.py
"""
import os
import sys

# Pastikan modul di folder aplikasi dapat diimpor saat dijalankan dari folder lain.
APP_DIR = os.path.dirname(os.path.abspath(__file__))
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)


def show_startup_error(title, message):
    """Tampilkan error startup secara grafis jika memungkinkan."""
    sys.stderr.write(f"{title}\n{message}\n")
    try:
        import tkinter as tk
        from tkinter import messagebox

        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(title, message)
        root.destroy()
    except Exception:
        pass


def _has_module(name):
    try:
        __import__(name)
        return True
    except ImportError:
        return False


def main():
    args = [arg.lower() for arg in sys.argv[1:]]
    if "--version" in args or "-v" in args:
        import monitor_core
        print(f"{monitor_core.APP_NAME} v{monitor_core.APP_VERSION}")
        return 0
    if "--check" in args:
        import monitor_core
        print(f"Folder aplikasi : {monitor_core.app_dir()}")
        print(f"File konfigurasi: {monitor_core.cfg_path()}")
        print(f"File log        : {monitor_core.log_path()}")
        print(f"Pillow          : {'tersedia' if _has_module('PIL') else 'tidak ada'}")
        print(f"OpenCV          : {'tersedia' if _has_module('cv2') else 'tidak ada'}")
        print(f"ReportLab       : {'tersedia' if monitor_core.HAS_REPORTLAB else 'tidak ada'}")
        return 0

    try:
        import tkinter
        tkinter.TclError
    except ImportError:
        show_startup_error(
            "Monitoring Canggih - Tkinter Tidak Tersedia",
            "Python tidak memiliki modul Tkinter.\n\n"
            "Windows: instal ulang Python dari python.org dan centang "
            "'tcl/tk and IDLE'.\n"
            "Linux: sudo apt install python3-tk",
        )
        return 1

    try:
        import monitor_core
        import gui_app
    except ImportError as exc:
        show_startup_error(
            "Monitoring Canggih - Modul Tidak Lengkap",
            f"Gagal memuat modul aplikasi: {exc}\n\n"
            "Pastikan monitoring_canggih.py, monitor_core.py, dan gui_app.py "
            "berada dalam satu folder.",
        )
        return 1

    monitor_core.setup_logging()
    try:
        gui_app.main()
    except Exception as exc:
        monitor_core.log.exception("Aplikasi berhenti karena error")
        show_startup_error(
            "Monitoring Canggih - Error",
            f"Terjadi kesalahan tak terduga:\n{exc}\n\n"
            f"Detail tersimpan di: {monitor_core.log_path()}",
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
