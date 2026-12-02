# -*- coding: utf-8 -*-
"""Monitoring Canggih - antarmuka Tkinter modern.

Seluruh logika non-visual berada di monitor_core.py. File ini fokus pada
tampilan, interaksi pengguna, dan sinkronisasi thread worker dengan Tkinter.
"""
from __future__ import annotations

import json
import math
import os
import queue
import subprocess
import sys
import threading
import time
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox, ttk

import monitor_core as core
from monitor_core import (
    APP_AUTHOR,
    APP_NAME,
    APP_VERSION,
    HAS_REPORTLAB,
    HAS_WINSOUND,
    IS_MACOS,
    IS_WINDOWS,
    PRAYER_METHODS,
    MonitorState,
    atomic_write_text,
    parse_clock,
    ping_host,
    read_hosts_csv,
    unx,
    validate_host_address,
    write_csv,
    write_pdf,
    xor,
)

if HAS_WINSOUND:
    import winsound

try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

try:
    import cv2
    HAS_CV2 = True
except ImportError:
    HAS_CV2 = False


# ---------------------------------------------------------------------------
# Konstanta tampilan
# ---------------------------------------------------------------------------
COLUMNS = [
    ("status", 74, "Status", True),
    ("group", 105, "Group", True),
    ("nama", 165, "Nama", True),
    ("ip", 135, "IP / Host", True),
    ("time", 82, "Time (ms)", True),
    ("ttl", 55, "TTL", True),
    ("uptime", 82, "Uptime 24j", False),
    ("down", 165, "Durasi / Offline Terakhir", True),
    ("ctl", 80, "Timer", True),
    ("ket", 280, "Keterangan", True),
]
COLUMN_IDS = [c[0] for c in COLUMNS]
PRAYER_NAMES = ["Subuh", "Dzuhur", "Ashar", "Maghrib", "Isya"]
IMG_W, IMG_H = 278, 156

DOA_DEFAULT = {
    "judul": "Doa Lancar Rezeki, Sehat & Terbaik",
    "arab": "رَبِّ إِنِّي لِمَا أَنْزَلْتَ إِلَيَّ مِنْ خَيْرٍ فَقِيرٌ ۝ رَبِّ اشْرَحْ لِي صَدْرِي وَيَسِّرْ لِي أَمْرِي ۝ رَبَّنَا آتِنَا فِي الدُّنْيَا حَسَنَةً وَفِي الْآخِرَةِ حَسَنَةً وَقِنَا عَذَابَ النَّارِ",
    "latin": "Rabbi inni limaa anzalta ilayya min khairin faqir. Rabbi isyrah li sadri wa yassir li amri. Rabbanaa aatinaa fid-dunyaa hasanah, wafil-aakhirati hasanah, wa qinaa 'adzaaban-naar.",
    "indo": "Ya Tuhanku, sungguh aku membutuhkan segala kebaikan yang Engkau turunkan kepadaku (lancarkanlah rezekiku). Ya Tuhanku, lapangkanlah dadaku dan mudahkanlah urusanku. Ya Tuhan kami, berilah kami kebaikan di dunia dan kebaikan di akhirat, serta lindungilah kami dari azab neraka.",
}

THEMES = {
    "terang": {
        "bg": "#eef2f7",
        "surface": "#ffffff",
        "surface_alt": "#f8fafc",
        "fg": "#0f172a",
        "muted": "#64748b",
        "border": "#dbe3ee",
        "primary": "#2563eb",
        "primary_fg": "#ffffff",
        "success": "#15803d",
        "success_soft": "#dcfce7",
        "danger": "#b91c1c",
        "danger_soft": "#fee2e2",
        "warning": "#b45309",
        "warning_soft": "#fef3c7",
        "tree_bg": "#ffffff",
        "tree_fg": "#0f172a",
        "tree_alt": "#f8fafc",
        "heading_bg": "#e2e8f0",
        "heading_fg": "#1e293b",
        "btn_bg": "#e2e8f0",
        "btn_fg": "#0f172a",
        "entry_bg": "#ffffff",
        "entry_fg": "#0f172a",
        "select_bg": "#dbeafe",
        "select_fg": "#1e3a8a",
        "clock": "#0369a1",
        "accent": "#7c3aed",
        "sholat_bg": "#f1f5f9",
        "sholat_fg": "#1f2937",
        "marquee": "#1d4ed8",
        "shadow": "#cbd5e1",
    },
    "gelap": {
        "bg": "#0b1220",
        "surface": "#111c2e",
        "surface_alt": "#16233a",
        "fg": "#e5edf7",
        "muted": "#8fa3bd",
        "border": "#263750",
        "primary": "#3b82f6",
        "primary_fg": "#ffffff",
        "success": "#4ade80",
        "success_soft": "#123326",
        "danger": "#f87171",
        "danger_soft": "#3b1620",
        "warning": "#fbbf24",
        "warning_soft": "#3a2b10",
        "tree_bg": "#0f1a2b",
        "tree_fg": "#e5edf7",
        "tree_alt": "#142239",
        "heading_bg": "#1b2b45",
        "heading_fg": "#dbe7f5",
        "btn_bg": "#1e2c44",
        "btn_fg": "#e5edf7",
        "entry_bg": "#0f1a2b",
        "entry_fg": "#e5edf7",
        "select_bg": "#1d3a5f",
        "select_fg": "#dbeafe",
        "clock": "#38bdf8",
        "accent": "#a78bfa",
        "sholat_bg": "#1b2b45",
        "sholat_fg": "#f1f5f9",
        "marquee": "#7dd3fc",
        "shadow": "#050a13",
    },
}


def make_icon(size=64, primary="#2563eb", accent="#4ade80"):
    """Buat ikon monitor sederhana tanpa dependensi eksternal."""
    img = tk.PhotoImage(width=size, height=size)
    f = size / 64.0

    def rect(x1, y1, x2, y2, color):
        for x in range(max(0, int(x1 * f)), min(size, int(x2 * f) + 1)):
            for y in range(max(0, int(y1 * f)), min(size, int(y2 * f) + 1)):
                img.put(color, (x, y))

    rect(5, 6, 58, 40, "#0f172a")
    rect(8, 9, 55, 37, primary)
    rect(11, 12, 52, 34, "#0b1220")
    rect(47, 11, 52, 15, accent)
    rect(27, 41, 37, 49, "#334155")
    rect(16, 49, 48, 54, "#334155")
    # garis sinyal
    rect(15, 27, 20, 29, accent)
    rect(23, 23, 28, 29, accent)
    rect(31, 18, 36, 29, accent)
    return img


def set_window_icon(window, icon):
    try:
        window.iconphoto(True, icon)
    except Exception:
        pass


def center_window(window, width=None, height=None):
    try:
        window.update_idletasks()
        width = width or window.winfo_width()
        height = height or window.winfo_height()
        screen_w = window.winfo_screenwidth()
        screen_h = window.winfo_screenheight()
        x = max(0, (screen_w - width) // 2)
        y = max(0, (screen_h - height) // 2)
        window.geometry(f"{width}x{height}+{x}+{y}")
    except Exception:
        pass


def to_int(value, default, minimum=None, maximum=None):
    """Konversi nilai konfigurasi ke integer secara aman."""
    try:
        number = int(float(value))
    except (TypeError, ValueError):
        number = int(default)
    if minimum is not None:
        number = max(minimum, number)
    if maximum is not None:
        number = min(maximum, number)
    return number


def open_path(path):
    """Buka file/folder dengan aplikasi default OS."""
    try:
        if IS_WINDOWS:
            os.startfile(path)  # type: ignore[attr-defined]
        elif IS_MACOS:
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])
    except Exception:
        pass


def open_in_browser(target):
    import webbrowser

    try:
        webbrowser.open(target)
    except Exception:
        pass


class App:
    def __init__(self, root):
        self.root = root
        self.running = True
        self.core = core
        self.state = MonitorState()

        # Variabel pengaturan
        self.delay = tk.IntVar(value=3)
        self.ping_timeout = tk.IntVar(value=1500)
        self.ping_retries = tk.IntVar(value=1)
        self.alarm_on = tk.BooleanVar(value=True)
        self.alarm_dur = tk.IntVar(value=3)
        self.notify_recovery = tk.BooleanVar(value=True)
        self.alarm_sound = tk.StringVar(value="keduanya")
        self.dark_mode = tk.BooleanVar(value=False)
        self.show_mode = tk.StringVar(value="all")
        self.group_filter = tk.StringVar(value="")
        self.search_var = tk.StringVar(value="")
        self.always_on_top = tk.BooleanVar(value=False)
        self.weather_city = tk.StringVar(value="Jakarta")
        self.prayer_city = tk.StringVar(value="Jakarta")
        self.prayer_country = tk.StringVar(value="Indonesia")
        self.prayer_method = tk.IntVar(value=20)
        self.max_log = tk.IntVar(value=2000)
        self.font_scale = tk.DoubleVar(value=1.0)
        self.row_height = tk.IntVar(value=26)
        self.marquee_speed = tk.IntVar(value=2)

        # Data runtime
        self.hosts = []
        self.status = self.state.status
        self.down_since = self.state.down_since
        self.down_accum = self.state.down_accum
        self.down_paused = self.state.down_paused
        self.offline_log = self.state.offline_log
        self.col_show = {cid: tk.BooleanVar(value=default) for cid, _, _, default in COLUMNS}
        self.checked = set()
        self.sort_column = "nama"
        self.sort_reverse = False
        self.events = []
        self.ui_queue = queue.Queue()
        self.alarm_muted = False
        self.monitor_paused = False
        self.last_update = None
        self.runtime_cfg = {}
        self.api_cfg = {}
        self.sync_runtime_config()
        self.weather = {"ok": False, "condition": "Memuat..."}
        self.sholat_times = {}
        self.cfg_path_used = core.cfg_path()

        self.doa_judul = DOA_DEFAULT["judul"]
        self.doa_arab = DOA_DEFAULT["arab"]
        self.doa_latin = DOA_DEFAULT["latin"]
        self.doa_indo = DOA_DEFAULT["indo"]

        self.img_path = ""
        self.img_tk = None
        self.vid_path = ""
        self.vid_playing = False
        self.vid_cap = None
        self.vid_after_id = None
        self.img_caption = ""
        self._marquee_pos = 0
        self._marquee_item = None
        self.colon_visible = True
        self.weather_anim_step = 0
        self._last_save = 0.0
        self._dirty = False
        self._closing = False

        self.load()
        self.root.title(f"{APP_NAME} v{APP_VERSION}  -  {APP_AUTHOR}")
        self.root.geometry("1280x800")
        self.root.minsize(1080, 700)
        self.root.protocol("WM_DELETE_WINDOW", self.quit)
        tk.report_callback_exception = self.on_tk_exception

        self._icon = make_icon(64)
        set_window_icon(self.root, self._icon)

        self.style = ttk.Style()
        try:
            self.style.theme_use("clam")
        except Exception:
            pass

        self.build()
        if self.always_on_top.get():
            try:
                self.root.attributes("-topmost", True)
            except tk.TclError:
                pass
        self.apply_theme()
        self.apply_columns()
        self.update_group_combo()
        self.update_doa_ui()
        self.show_image()
        self.refresh_rows()
        self.update_clock()
        self.animate_weather()
        self.tick_durations()
        self.start_marquee()
        self.process_ui_queue()
        self.autosave_tick()

        threading.Thread(target=self.monitor_loop, daemon=True,
                         name="ping-loop").start()
        threading.Thread(target=self.api_loop, daemon=True,
                         name="api-loop").start()
        self.root.after(400, self.check_now)

    # ------------------------------------------------------------------
    # Utilitas UI & thread-safety
    # ------------------------------------------------------------------
    def sync_runtime_config(self):
        """Ambil snapshot pengaturan untuk dipakai worker thread.

        Variabel Tkinter tidak aman diakses dari thread selain main thread,
        sehingga worker selalu membaca snapshot ini.
        """
        self.runtime_cfg = {
            "delay": to_int(self.delay.get(), 3, 1, 3600),
            "timeout": to_int(self.ping_timeout.get(), 1500, 300, 10000),
            "retries": to_int(self.ping_retries.get(), 1, 1, 5),
            "max_log": to_int(self.max_log.get(), 2000, 100, 50000),
            "alarm_dur": to_int(self.alarm_dur.get(), 3, 1, 60),
        }
        self.api_cfg = {
            "weather_city": str(self.weather_city.get() or "Jakarta").strip(),
            "prayer_city": str(self.prayer_city.get() or "Jakarta").strip(),
            "prayer_country": str(self.prayer_country.get() or "Indonesia").strip(),
            "prayer_method": to_int(self.prayer_method.get(), 20, 0, 99),
        }

    def on_tk_exception(self, exc_type, exc_value, exc_tb):
        core.log.exception("Kesalahan UI", exc_info=(exc_type, exc_value, exc_tb))

    def post(self, callback, *args, **kwargs):
        """Kirim callback dari worker thread ke main thread."""
        self.ui_queue.put((callback, args, kwargs))

    def process_ui_queue(self):
        if self._closing:
            return
        try:
            while True:
                callback, args, kwargs = self.ui_queue.get_nowait()
                try:
                    callback(*args, **kwargs)
                except tk.TclError:
                    pass
                except Exception:
                    core.log.exception("Callback UI gagal")
        except queue.Empty:
            pass
        self.root.after(100, self.process_ui_queue)

    def theme(self):
        return THEMES["gelap" if self.dark_mode.get() else "terang"]

    def fs(self, size, weight=None, family="Segoe UI"):
        scaled = max(7, int(round(size * float(self.font_scale.get() or 1.0))))
        if weight:
            return (family, scaled, weight)
        return (family, scaled)

    def make_button(self, parent, text, command, kind="normal", width=None, **kwargs):
        t = self.theme()
        palette = {
            "normal": (t["btn_bg"], t["btn_fg"]),
            "primary": (t["primary"], t["primary_fg"]),
            "danger": (t["danger_soft"], t["danger"]),
            "success": (t["success_soft"], t["success"]),
        }
        bg, fg = palette.get(kind, palette["normal"])
        options = dict(
            text=text,
            command=command,
            bg=bg,
            fg=fg,
            activebackground=t["select_bg"],
            activeforeground=fg,
            relief="flat",
            bd=0,
            padx=10,
            pady=5,
            font=self.fs(9, "bold" if kind == "primary" else None),
            cursor="hand2",
        )
        if width:
            options["width"] = width
        options.update(kwargs)
        btn = tk.Button(parent, **options)
        btn._theme_kind = kind
        btn._base_bg = bg
        return btn

    def make_card(self, parent, title=""):
        t = self.theme()
        outer = tk.Frame(parent, bg=t["border"], bd=0)
        inner = tk.Frame(outer, bg=t["surface"], bd=0)
        inner.pack(fill="both", expand=True, padx=1, pady=1)
        if title:
            title_label = tk.Label(
                inner,
                text=title.upper(),
                font=self.fs(8, "bold"),
                bg=t["surface"],
                fg=t["muted"],
                anchor="w",
            )
            title_label._theme_role = "card_title"
            title_label.pack(fill="x", padx=12, pady=(10, 0))
        return outer, inner

    def separator(self, parent, vertical=False):
        t = self.theme()
        return tk.Frame(parent, bg=t["border"], width=1 if vertical else 0,
                        height=0 if vertical else 1)

    # ------------------------------------------------------------------
    # Konstruksi layout
    # ------------------------------------------------------------------
    def build(self):
        t = self.theme()
        self.root.configure(bg=t["bg"])

        self.build_header()
        self.build_dashboard()
        self.build_toolbar()
        self.build_statusbar()
        self.build_body()
        self.build_context_menu()
        self.bind_shortcuts()

    def build_header(self):
        t = self.theme()
        header = tk.Frame(self.root, bg=t["bg"])
        header.pack(fill="x", padx=14, pady=(12, 6))
        self.header = header

        left = tk.Frame(header, bg=t["bg"])
        left.pack(side="left", fill="x", expand=True)
        self.lbl_app_title = tk.Label(
            left,
            text=APP_NAME.upper(),
            font=self.fs(17, "bold"),
            bg=t["bg"],
            fg=t["primary"],
        )
        self.lbl_app_title.pack(anchor="w")
        self.lbl_app_subtitle = tk.Label(
            left,
            text=f"Network Monitoring & Reporting  •  v{APP_VERSION}  •  {APP_AUTHOR}",
            font=self.fs(9),
            bg=t["bg"],
            fg=t["muted"],
        )
        self.lbl_app_subtitle.pack(anchor="w")

        right = tk.Frame(header, bg=t["bg"])
        right.pack(side="right")
        self.btn_theme = self.make_button(right, "Tema: Gelap", self.toggle_theme)
        self.btn_theme.pack(side="left", padx=3)
        self.btn_settings = self.make_button(right, "Pengaturan", self.settings)
        self.btn_settings.pack(side="left", padx=3)
        self.make_button(right, "Tentang", self.about).pack(side="left", padx=3)
        self.make_button(right, "Keluar", self.quit, "danger").pack(side="left", padx=3)

    def build_dashboard(self):
        t = self.theme()
        dash = tk.Frame(self.root, bg=t["bg"])
        dash.pack(fill="x", padx=14, pady=(0, 8))
        self.dashboard = dash
        for col in range(4):
            dash.grid_columnconfigure(col, weight=1, uniform="dash")

        # Kartu jam
        self.card_clock, clock = self.make_card(dash, "Waktu Lokal")
        self.card_clock.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        clock_row = tk.Frame(clock, bg=t["surface"])
        clock_row.pack(fill="x", padx=12, pady=(4, 2))
        self.lbl_time1 = tk.Label(clock_row, text="12", font=self.fs(28, "bold", "Consolas"),
                                  bg=t["surface"], fg=t["clock"])
        self.lbl_time1.pack(side="left")
        self.lbl_colon = tk.Label(clock_row, text=":", font=self.fs(28, "bold", "Consolas"),
                                  bg=t["surface"], fg=t["clock"])
        self.lbl_colon.pack(side="left")
        self.lbl_time2 = tk.Label(clock_row, text="00", font=self.fs(28, "bold", "Consolas"),
                                  bg=t["surface"], fg=t["clock"])
        self.lbl_time2.pack(side="left")
        sub = tk.Frame(clock_row, bg=t["surface"])
        sub.pack(side="left", anchor="n", padx=(6, 0), pady=(4, 0))
        self.lbl_sec = tk.Label(sub, text="00", font=self.fs(11, "bold", "Consolas"),
                                bg=t["surface"], fg=t["warning"])
        self.lbl_sec.pack(anchor="w")
        self.lbl_ampm = tk.Label(sub, text="AM", font=self.fs(8, "bold"),
                                 bg=t["surface"], fg=t["success"])
        self.lbl_ampm.pack(anchor="w")
        self.lbl_date = tk.Label(clock, text="-", font=self.fs(9),
                                 bg=t["surface"], fg=t["muted"])
        self.lbl_date.pack(anchor="w", padx=12, pady=(0, 10))

        # Kartu cuaca
        self.card_weather, weather = self.make_card(dash, "Cuaca")
        self.card_weather.grid(row=0, column=1, sticky="nsew", padx=6)
        wrow = tk.Frame(weather, bg=t["surface"])
        wrow.pack(fill="both", expand=True, padx=12, pady=(4, 10))
        self.cv_weather = tk.Canvas(wrow, width=58, height=52, highlightthickness=0,
                                    bg=t["surface"])
        self.cv_weather.pack(side="left", anchor="n")
        wtext = tk.Frame(wrow, bg=t["surface"])
        wtext.pack(side="left", fill="both", expand=True, padx=(8, 0))
        self.lbl_weather = tk.Label(wtext, text="Memuat...", font=self.fs(11, "bold"),
                                    bg=t["surface"], fg=t["fg"], anchor="w",
                                    justify="left", wraplength=190)
        self.lbl_weather.pack(anchor="w")
        self.lbl_weather_detail = tk.Label(wtext, text="-", font=self.fs(8),
                                           bg=t["surface"], fg=t["muted"],
                                           anchor="w", justify="left", wraplength=190)
        self.lbl_weather_detail.pack(anchor="w", pady=(2, 0))
        self.lbl_weather_city = tk.Label(wtext, text="Jakarta", font=self.fs(8),
                                         bg=t["surface"], fg=t["primary"], anchor="w")
        self.lbl_weather_city.pack(anchor="w", pady=(2, 0))

        # Kartu jadwal sholat
        self.card_prayer, prayer = self.make_card(dash, "Jadwal Sholat")
        self.card_prayer.grid(row=0, column=2, sticky="nsew", padx=6)
        self.lbl_prayer_info = tk.Label(prayer, text="Jakarta • Kemenag Indonesia",
                                        font=self.fs(8), bg=t["surface"], fg=t["muted"])
        self.lbl_prayer_info.pack(anchor="w", padx=12, pady=(2, 4))
        prayer_grid = tk.Frame(prayer, bg=t["surface"])
        prayer_grid.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.sholat_cards = {}
        self.sholat_labels = {}
        for index, name in enumerate(PRAYER_NAMES):
            card = tk.Frame(prayer_grid, bg=t["sholat_bg"], bd=0,
                            highlightthickness=1, highlightbackground=t["border"])
            card.grid(row=index // 3, column=index % 3, sticky="nsew", padx=2, pady=2)
            prayer_grid.grid_columnconfigure(index % 3, weight=1)
            lbl = tk.Label(card, text=f"{name}\n--:--", font=self.fs(8, "bold", "Consolas"),
                           bg=t["sholat_bg"], fg=t["sholat_fg"], pady=3)
            lbl.pack(fill="both", expand=True)
            self.sholat_cards[name] = card
            self.sholat_labels[name] = lbl

        # Kartu ringkasan jaringan
        self.card_summary, summary = self.make_card(dash, "Ringkasan Jaringan")
        self.card_summary.grid(row=0, column=3, sticky="nsew", padx=(6, 0))
        counts = tk.Frame(summary, bg=t["surface"])
        counts.pack(fill="x", padx=12, pady=(6, 4))
        self.lbl_total = self.summary_number(counts, "0", "TOTAL", t["fg"])
        self.lbl_up = self.summary_number(counts, "0", "UP", t["success"])
        self.lbl_down = self.summary_number(counts, "0", "DOWN", t["danger"])
        self.lbl_unknown = self.summary_number(counts, "0", "CEK", t["muted"])
        self.lbl_uptime_avg = tk.Label(
            summary, text="Uptime 24 jam: -", font=self.fs(9, "bold"),
            bg=t["surface"], fg=t["primary"]
        )
        self.lbl_uptime_avg.pack(anchor="w", padx=12, pady=(2, 0))
        self.lbl_last_incident = tk.Label(
            summary, text="Belum ada gangguan tercatat", font=self.fs(8),
            bg=t["surface"], fg=t["muted"], wraplength=240, justify="left", anchor="w"
        )
        self.lbl_last_incident.pack(anchor="w", padx=12, pady=(2, 4), fill="x")
        self.cv_latency = tk.Canvas(summary, height=34, bg=t["surface"],
                                    highlightthickness=0)
        self.cv_latency.pack(fill="x", padx=12, pady=(0, 10))
        self.cv_latency.bind("<Configure>", lambda _e: self.draw_latency_sparkline())

    def summary_number(self, parent, value, label, color):
        t = self.theme()
        box = tk.Frame(parent, bg=t["surface"])
        box.pack(side="left", expand=True, fill="x")
        number = tk.Label(box, text=value, font=self.fs(19, "bold"), bg=t["surface"], fg=color)
        number.pack()
        tk.Label(box, text=label, font=self.fs(7, "bold"), bg=t["surface"], fg=t["muted"]).pack()
        return number

    def build_toolbar(self):
        t = self.theme()
        wrapper = tk.Frame(self.root, bg=t["bg"])
        wrapper.pack(fill="x", padx=14, pady=(0, 6))
        self.toolbar = wrapper

        row1 = tk.Frame(wrapper, bg=t["bg"])
        row1.pack(fill="x", pady=(0, 5))
        self.make_button(row1, "+ Tambah Host", lambda: self.host_dialog(), "primary").pack(side="left", padx=(0, 4))
        self.make_button(row1, "Edit", self.edit_host).pack(side="left", padx=3)
        self.make_button(row1, "Hapus", self.del_host, "danger").pack(side="left", padx=3)
        self.make_button(row1, "Detail", self.show_host_detail).pack(side="left", padx=3)
        self.separator(row1, vertical=True).pack(side="left", fill="y", padx=8, pady=2)
        self.make_button(row1, "Impor CSV", self.import_hosts).pack(side="left", padx=3)
        self.make_button(row1, "Ekspor Host", self.export_hosts).pack(side="left", padx=3)
        self.separator(row1, vertical=True).pack(side="left", fill="y", padx=8, pady=2)
        self.btn_check_now = self.make_button(row1, "Periksa Sekarang", self.check_now, "success")
        self.btn_check_now.pack(side="left", padx=3)
        self.btn_pause = self.make_button(row1, "Jeda Monitor", self.toggle_monitor_pause)
        self.btn_pause.pack(side="left", padx=3)
        self.make_button(row1, "Rekap Offline", self.show_recap, "primary").pack(side="right", padx=3)

        row2 = tk.Frame(wrapper, bg=t["bg"])
        row2.pack(fill="x")
        tk.Label(row2, text="Cari:", font=self.fs(9), bg=t["bg"], fg=t["muted"]).pack(side="left")
        self.ent_search = tk.Entry(
            row2, textvariable=self.search_var, width=24, font=self.fs(9),
            bg=t["entry_bg"], fg=t["entry_fg"], insertbackground=t["entry_fg"],
            relief="flat", highlightthickness=1, highlightbackground=t["border"],
            highlightcolor=t["primary"]
        )
        self.ent_search.pack(side="left", padx=(4, 10), ipady=3)
        self.search_var.trace_add("write", lambda *_: self.refresh_rows())

        tk.Label(row2, text="Group:", font=self.fs(9), bg=t["bg"], fg=t["muted"]).pack(side="left")
        self.cmb_group = ttk.Combobox(row2, state="readonly", width=20)
        self.cmb_group.pack(side="left", padx=(4, 10))
        self.cmb_group.bind("<<ComboboxSelected>>", self.on_group_selected)

        tk.Label(row2, text="Status:", font=self.fs(9), bg=t["bg"], fg=t["muted"]).pack(side="left")
        self.filter_buttons = {}
        for value, label in (("all", "Semua"), ("up", "UP"), ("down", "DOWN")):
            btn = tk.Radiobutton(
                row2, text=label, value=value, variable=self.show_mode,
                command=self.refresh_rows, indicatoron=False, width=7,
                font=self.fs(8, "bold"), relief="flat", bd=0, padx=6, pady=4,
                selectcolor=t["primary"], bg=t["btn_bg"], fg=t["btn_fg"],
                activebackground=t["select_bg"], activeforeground=t["fg"],
                cursor="hand2"
            )
            btn.pack(side="left", padx=2)
            self.filter_buttons[value] = btn
        self.btn_columns = self.make_button(row2, "Kolom", self.show_columns_menu)
        self.btn_columns.pack(side="left", padx=(10, 3))
        self.make_button(row2, "Stop Alarm", self.stop_alarm, "danger").pack(side="left", padx=3)
        self.separator(row2, vertical=True).pack(side="left", fill="y", padx=8, pady=2)
        self.make_button(row2, "RDP", self.do_rdp).pack(side="left", padx=3)
        self.make_button(row2, "Folder IP", self.do_map).pack(side="left", padx=3)
        self.make_button(row2, "Buka Web", self.do_open).pack(side="left", padx=3)
        self.lbl_monitor_state = tk.Label(row2, text="● Monitoring aktif", font=self.fs(9, "bold"),
                                          bg=t["bg"], fg=t["success"])
        self.lbl_monitor_state.pack(side="right", padx=4)

    def build_body(self):
        t = self.theme()
        self.body = tk.Frame(self.root, bg=t["bg"])
        self.body.pack(fill="both", expand=True, padx=14, pady=(0, 6))

        self.body.grid_columnconfigure(0, weight=1)
        self.body.grid_columnconfigure(1, weight=0)
        self.body.grid_rowconfigure(0, weight=1)

        table_card = tk.Frame(self.body, bg=t["border"])
        table_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        table_inner = tk.Frame(table_card, bg=t["surface"])
        table_inner.pack(fill="both", expand=True, padx=1, pady=1)

        self.tv = ttk.Treeview(
            table_inner,
            columns=COLUMN_IDS,
            show="headings",
            selectmode="extended",
        )
        for cid, width, label, _default in COLUMNS:
            self.tv.heading(cid, text=label, command=lambda c=cid: self.sort_by(c))
            anchor = "w" if cid in ("nama", "ket") else "center"
            self.tv.column(cid, width=width, minwidth=45, anchor=anchor, stretch=(cid == "ket"))

        vsb = ttk.Scrollbar(table_inner, orient="vertical", command=self.tv.yview)
        hsb = ttk.Scrollbar(table_inner, orient="horizontal", command=self.tv.xview)
        self.tv.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.tv.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        table_inner.grid_rowconfigure(0, weight=1)
        table_inner.grid_columnconfigure(0, weight=1)

        self.tv.bind("<Button-1>", self.on_tree_click)
        self.tv.bind("<Double-1>", self.on_tree_double_click)
        self.tv.bind("<Button-3>", self.on_tree_right_click)
        self.tv.bind("<space>", self.on_tree_space)
        self.tv.bind("<Return>", lambda _e: self.show_host_detail())
        self.tv.bind("<Delete>", lambda _e: self.del_host())
        self.tv.bind("<Control-a>", self.select_all_rows)

        # Sidebar
        sidebar = tk.Frame(self.body, bg=t["bg"], width=330)
        sidebar.grid(row=0, column=1, sticky="nsew")
        sidebar.grid_propagate(False)
        self.sidebar = sidebar
        self.notebook = ttk.Notebook(sidebar)
        self.notebook.pack(fill="both", expand=True)

        self.tab_doa = tk.Frame(self.notebook, bg=t["surface"])
        self.tab_media = tk.Frame(self.notebook, bg=t["surface"])
        self.tab_activity = tk.Frame(self.notebook, bg=t["surface"])
        self.notebook.add(self.tab_doa, text="  Doa Harian  ")
        self.notebook.add(self.tab_media, text="  Foto & Video  ")
        self.notebook.add(self.tab_activity, text="  Aktivitas  ")
        self.build_doa_tab()
        self.build_media_tab()
        self.build_activity_tab()

    def build_doa_tab(self):
        t = self.theme()
        parent = self.tab_doa
        header = tk.Frame(parent, bg=t["surface"])
        header.pack(fill="x", padx=10, pady=(10, 4))
        tk.Label(header, text="Doa & Renungan", font=self.fs(10, "bold"),
                 bg=t["surface"], fg=t["accent"]).pack(side="left")
        self.make_button(header, "Tulis", self.edit_doa).pack(side="right")

        body = tk.Frame(parent, bg=t["surface"])
        body.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.lbl_doa_judul = tk.Label(body, text="-", font=self.fs(10, "bold italic"),
                                      bg=t["surface"], fg=t["fg"], anchor="w",
                                      justify="left", wraplength=290)
        self.lbl_doa_judul.pack(fill="x", pady=(0, 8))
        self.lbl_doa_arab = tk.Label(body, text="", font=("Traditional Arabic", 17, "bold"),
                                     bg=t["surface"], fg=t["warning"], anchor="e",
                                     justify="right", wraplength=290)
        self.lbl_doa_arab.pack(fill="x", pady=(0, 8))
        self.lbl_doa_latin = tk.Label(body, text="", font=self.fs(9, "italic"),
                                      bg=t["surface"], fg=t["primary"], anchor="w",
                                      justify="left", wraplength=290)
        self.lbl_doa_latin.pack(fill="x", pady=(0, 8))
        self.lbl_doa_indo = tk.Label(body, text="", font=self.fs(9),
                                     bg=t["surface"], fg=t["fg"], anchor="w",
                                     justify="left", wraplength=290)
        self.lbl_doa_indo.pack(fill="x")
        body.bind("<Configure>", lambda event: self.wrap_doa(event.width))

    def wrap_doa(self, width):
        wrap = max(230, width - 8)
        for label in (self.lbl_doa_judul, self.lbl_doa_arab,
                      self.lbl_doa_latin, self.lbl_doa_indo):
            label.configure(wraplength=wrap)

    def build_media_tab(self):
        t = self.theme()
        parent = self.tab_media
        self.cv_img = tk.Canvas(parent, width=IMG_W, height=IMG_H, bg="#050a13",
                                highlightthickness=1, highlightbackground=t["border"])
        self.cv_img.pack(padx=10, pady=(12, 8))

        buttons = tk.Frame(parent, bg=t["surface"])
        buttons.pack(fill="x", padx=10)
        self.make_button(buttons, "Pilih Foto", self.upload_image).pack(side="left", padx=2, pady=2)
        self.make_button(buttons, "Pilih Video", self.upload_video).pack(side="left", padx=2, pady=2)
        self.make_button(buttons, "Hapus", self.remove_image, "danger").pack(side="left", padx=2, pady=2)
        self.btn_play = self.make_button(parent, "Putar Video", self.toggle_video)
        self.btn_play.pack(fill="x", padx=12, pady=(4, 6))
        self.btn_play.configure(state="disabled")

        tk.Label(parent, text="Teks berjalan (marquee)", font=self.fs(8, "bold"),
                 bg=t["surface"], fg=t["muted"]).pack(anchor="w", padx=12, pady=(6, 2))
        self.cv_marquee = tk.Canvas(parent, height=28, bg=t["surface_alt"],
                                    highlightthickness=1, highlightbackground=t["border"])
        self.cv_marquee.pack(fill="x", padx=12, pady=(0, 6))
        self.make_button(parent, "Tulis Kata Hari Ini", self.edit_caption).pack(
            fill="x", padx=12, pady=(0, 12)
        )

    def build_activity_tab(self):
        t = self.theme()
        parent = self.tab_activity
        top = tk.Frame(parent, bg=t["surface"])
        top.pack(fill="x", padx=10, pady=(10, 4))
        tk.Label(top, text="Peristiwa Terbaru", font=self.fs(10, "bold"),
                 bg=t["surface"], fg=t["primary"]).pack(side="left")
        self.make_button(top, "Bersihkan", self.clear_events).pack(side="right")

        list_frame = tk.Frame(parent, bg=t["surface"])
        list_frame.pack(fill="both", expand=True, padx=10, pady=(0, 6))
        self.lst_events = tk.Listbox(
            list_frame, font=self.fs(9), bg=t["tree_bg"], fg=t["tree_fg"],
            relief="flat", highlightthickness=1, highlightbackground=t["border"],
            selectbackground=t["select_bg"], selectforeground=t["select_fg"],
            activestyle="none"
        )
        scroll = ttk.Scrollbar(list_frame, orient="vertical", command=self.lst_events.yview)
        self.lst_events.configure(yscrollcommand=scroll.set)
        self.lst_events.pack(side="left", fill="both", expand=True)
        scroll.pack(side="left", fill="y")

        tk.Label(parent, text="Uptime host (24 jam terakhir)", font=self.fs(8, "bold"),
                 bg=t["surface"], fg=t["muted"]).pack(anchor="w", padx=12, pady=(4, 2))
        self.uptime_frame = tk.Frame(parent, bg=t["surface"])
        self.uptime_frame.pack(fill="x", padx=10, pady=(0, 10))

    def build_statusbar(self):
        t = self.theme()
        bar = tk.Frame(self.root, bg=t["surface"], highlightthickness=1,
                       highlightbackground=t["border"])
        bar.pack(fill="x", side="bottom")
        self.statusbar = bar
        self.lbl_status_counts = tk.Label(bar, text="Total: 0  |  UP: 0  |  DOWN: 0",
                                          font=self.fs(8, "bold"), bg=t["surface"], fg=t["fg"])
        self.lbl_status_counts.pack(side="left", padx=10, pady=4)
        self.lbl_status_update = tk.Label(bar, text="Belum ada pemeriksaan",
                                          font=self.fs(8), bg=t["surface"], fg=t["muted"])
        self.lbl_status_update.pack(side="left", padx=10)
        tk.Label(bar, text=f"{APP_NAME} v{APP_VERSION} • {APP_AUTHOR}",
                 font=self.fs(8), bg=t["surface"], fg=t["muted"]).pack(side="right", padx=10)
        self.lbl_status_interval = tk.Label(bar, text="Interval: 3 dtk",
                                            font=self.fs(8), bg=t["surface"], fg=t["muted"])
        self.lbl_status_interval.pack(side="right", padx=10)
        self.lbl_status_selection = tk.Label(bar, text="",
                                             font=self.fs(8), bg=t["surface"], fg=t["primary"])
        self.lbl_status_selection.pack(side="right", padx=10)

    def build_context_menu(self):
        self.context_menu = tk.Menu(self.root, tearoff=0)
        self.context_menu.add_command(label="Detail & Grafik Latency", command=self.show_host_detail)
        self.context_menu.add_command(label="Edit Host", command=self.edit_host)
        self.context_menu.add_command(label="Periksa Host Ini", command=self.check_selected_hosts)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Remote Desktop (RDP)", command=self.do_rdp)
        self.context_menu.add_command(label="Buka Folder IP", command=self.do_map)
        self.context_menu.add_command(label="Buka Web (HTTP)", command=self.do_open)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Keterangan Offline", command=self.edit_selected_note)
        self.context_menu.add_command(label="Start / Stop Timer", command=self.toggle_selected_timer)
        self.context_menu.add_command(label="Reset Timer", command=self.reset_selected_timer)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Salin IP", command=self.copy_selected_ips)
        self.context_menu.add_command(label="Hapus Host", command=self.del_host)

    def bind_shortcuts(self):
        self.root.bind("<F5>", lambda _e: self.check_now())
        self.root.bind("<Control-f>", lambda _e: self.focus_search())
        self.root.bind("<Control-F>", lambda _e: self.focus_search())
        self.root.bind("<Escape>", lambda _e: self.clear_search())
        self.root.bind("<Control-n>", lambda _e: self.host_dialog())
        self.root.bind("<Control-N>", lambda _e: self.host_dialog())
        self.root.bind("<Control-e>", lambda _e: self.edit_host())
        self.root.bind("<Control-r>", lambda _e: self.show_recap())
        self.root.bind("<Control-s>", lambda _e: self.save(show_message=True))
        self.root.bind("<F1>", lambda _e: self.about())

    def focus_search(self):
        self.ent_search.focus_set()
        self.ent_search.selection_range(0, "end")
        return "break"

    def clear_search(self):
        self.search_var.set("")
        self.tv.focus_set()
        return "break"

    def select_all_rows(self, _event=None):
        children = self.tv.get_children()
        if children:
            self.tv.selection_set(children)
        return "break"
    # ------------------------------------------------------------------
    # Tema
    # ------------------------------------------------------------------
    def toggle_theme(self):
        self.dark_mode.set(not self.dark_mode.get())
        self.apply_theme()
        self.refresh_rows()
        self.save()

    def style_treeview(self):
        t = self.theme()
        self.style.configure(
            "Treeview",
            background=t["tree_bg"],
            fieldbackground=t["tree_bg"],
            foreground=t["tree_fg"],
            rowheight=int(self.row_height.get()),
            borderwidth=0,
            font=self.fs(9),
        )
        self.style.map(
            "Treeview",
            background=[("selected", t["select_bg"])],
            foreground=[("selected", t["select_fg"])],
        )
        self.style.configure(
            "Treeview.Heading",
            background=t["heading_bg"],
            foreground=t["heading_fg"],
            font=self.fs(9, "bold"),
            relief="flat",
            padding=(4, 6),
        )
        self.style.map("Treeview.Heading", background=[("active", t["border"])])
        self.style.configure(
            "TCombobox",
            fieldbackground=t["entry_bg"],
            background=t["entry_bg"],
            foreground=t["entry_fg"],
            arrowcolor=t["fg"],
        )
        self.style.map(
            "TCombobox",
            fieldbackground=[("readonly", t["entry_bg"])],
            foreground=[("readonly", t["entry_fg"])],
            selectbackground=[("readonly", t["entry_bg"])],
            selectforeground=[("readonly", t["entry_fg"])],
        )
        self.style.configure(
            "TNotebook",
            background=t["bg"],
            borderwidth=0,
            tabmargins=(2, 4, 2, 0),
        )
        self.style.configure(
            "TNotebook.Tab",
            background=t["btn_bg"],
            foreground=t["btn_fg"],
            padding=(10, 6),
            font=self.fs(9, "bold"),
        )
        self.style.map(
            "TNotebook.Tab",
            background=[("selected", t["surface"])],
            foreground=[("selected", t["primary"])],
        )
        self.style.configure(
            "Vertical.TScrollbar",
            background=t["btn_bg"],
            troughcolor=t["surface_alt"],
            bordercolor=t["surface_alt"],
            arrowcolor=t["fg"],
        )
        self.style.configure(
            "Horizontal.TScrollbar",
            background=t["btn_bg"],
            troughcolor=t["surface_alt"],
            bordercolor=t["surface_alt"],
            arrowcolor=t["fg"],
        )

    def apply_theme(self):
        t = self.theme()
        self.root.configure(bg=t["bg"])
        self.style_treeview()
        self.theme_widget_tree(self.root, t)
        # Dialog yang sedang terbuka ikut menyesuaikan tema.
        for child in self.root.winfo_children():
            if isinstance(child, tk.Toplevel):
                self.theme_widget_tree(child, t)
        self.apply_surface_colors(t)
        self.update_filter_button_states()
        if hasattr(self, "btn_theme"):
            self.btn_theme.configure(text="Tema: Terang" if self.dark_mode.get() else "Tema: Gelap")
        if hasattr(self, "context_menu"):
            self.context_menu.configure(
                bg=t["surface"], fg=t["fg"],
                activebackground=t["primary"], activeforeground=t["primary_fg"],
            )
        self.check_prayer_highlight()
        self.show_image()
        self.render_uptime_bars()
        self.draw_latency_sparkline()

    def theme_widget_tree(self, widget, t):
        """Terapkan warna tema ke widget tk standar secara rekursif."""
        for child in widget.winfo_children():
            cls = child.winfo_class()
            try:
                if isinstance(child, tk.Frame):
                    current = child.cget("bg")
                    roles = {}
                    for theme_value in THEMES.values():
                        for role in ("bg", "surface", "surface_alt", "border",
                                     "sholat_bg", "tree_bg", "tree_alt", "btn_bg",
                                     "select_bg", "heading_bg"):
                            roles.setdefault(theme_value[role], role)
                    role = roles.get(current)
                    if role:
                        child.configure(bg=t[role])
                elif isinstance(child, tk.Label):
                    try:
                        parent_bg = child.master.cget("bg")
                    except tk.TclError:
                        parent_bg = t["surface"]
                    bg = parent_bg if parent_bg in (
                        t["bg"], t["surface"], t["surface_alt"], t["sholat_bg"]
                    ) else t["surface"]
                    fg = child.cget("fg")
                    remap = {
                        "#0f172a": t["fg"], "#e5edf7": t["fg"],
                        "#64748b": t["muted"], "#8fa3bd": t["muted"],
                        "#2563eb": t["primary"], "#3b82f6": t["primary"],
                        "#15803d": t["success"], "#4ade80": t["success"],
                        "#b91c1c": t["danger"], "#f87171": t["danger"],
                        "#b45309": t["warning"], "#fbbf24": t["warning"],
                        "#7c3aed": t["accent"], "#a78bfa": t["accent"],
                        "#0369a1": t["clock"], "#38bdf8": t["clock"],
                        "#1d4ed8": t["marquee"], "#7dd3fc": t["marquee"],
                        "#1f2937": t["sholat_fg"], "#f1f5f9": t["sholat_fg"],
                    }
                    child.configure(bg=bg, fg=remap.get(fg, fg))
                elif isinstance(child, tk.Button):
                    kind = getattr(child, "_theme_kind", "normal")
                    palette = {
                        "normal": (t["btn_bg"], t["btn_fg"]),
                        "primary": (t["primary"], t["primary_fg"]),
                        "danger": (t["danger_soft"], t["danger"]),
                        "success": (t["success_soft"], t["success"]),
                    }
                    bg, fg = palette.get(kind, palette["normal"])
                    child.configure(bg=bg, fg=fg, activebackground=t["select_bg"],
                                    activeforeground=fg)
                elif isinstance(child, tk.Entry):
                    child.configure(bg=t["entry_bg"], fg=t["entry_fg"],
                                    insertbackground=t["entry_fg"],
                                    highlightbackground=t["border"])
                elif isinstance(child, tk.Text):
                    child.configure(bg=t["entry_bg"], fg=t["entry_fg"],
                                    insertbackground=t["entry_fg"])
                elif isinstance(child, tk.Listbox):
                    child.configure(bg=t["tree_bg"], fg=t["tree_fg"],
                                    selectbackground=t["select_bg"],
                                    selectforeground=t["select_fg"],
                                    highlightbackground=t["border"])
                elif isinstance(child, tk.Canvas):
                    if child in (getattr(self, "cv_weather", None),
                                 getattr(self, "cv_img", None)):
                        child.configure(highlightbackground=t["border"])
                    else:
                        child.configure(bg=t["surface_alt"])
                elif isinstance(child, tk.Radiobutton):
                    child.configure(bg=t["btn_bg"], fg=t["btn_fg"],
                                    selectcolor=t["primary"],
                                    activebackground=t["select_bg"],
                                    activeforeground=t["fg"])
                elif isinstance(child, tk.Checkbutton):
                    child.configure(bg=t["surface"], fg=t["fg"],
                                    selectcolor=t["primary"],
                                    activebackground=t["surface"],
                                    activeforeground=t["fg"])
                elif cls == "TCombobox":
                    pass
            except tk.TclError:
                pass
            self.theme_widget_tree(child, t)

        self.apply_accent_colors(t)

    def apply_accent_colors(self, t):
        """Warna aksen eksplisit untuk widget yang tidak memakai warna default."""
        def set_fg(name, color):
            widget = getattr(self, name, None)
            if widget is not None:
                try:
                    widget.configure(fg=color)
                except tk.TclError:
                    pass

        set_fg("lbl_app_title", t["primary"])
        set_fg("lbl_app_subtitle", t["muted"])
        set_fg("lbl_date", t["muted"])
        set_fg("lbl_sec", t["warning"])
        set_fg("lbl_ampm", t["success"])
        set_fg("lbl_weather", t["fg"])
        set_fg("lbl_weather_detail", t["muted"])
        set_fg("lbl_weather_city", t["primary"])
        set_fg("lbl_uptime_avg", t["primary"])
        set_fg("lbl_last_incident", t["muted"])
        set_fg("lbl_doa_judul", t["fg"])
        set_fg("lbl_doa_arab", t["warning"])
        set_fg("lbl_doa_latin", t["primary"])
        set_fg("lbl_doa_indo", t["fg"])
        set_fg("lbl_status_selection", t["primary"])
        set_fg("lbl_monitor_state",
               t["danger"] if self.monitor_paused else t["success"])

        if hasattr(self, "lbl_time1"):
            for name in ("lbl_time1", "lbl_time2", "lbl_colon"):
                widget = getattr(self, name)
                widget.configure(fg=t["clock"], bg=t["surface"])
            for name in ("lbl_sec", "lbl_ampm"):
                getattr(self, name).configure(bg=t["surface"])
        if hasattr(self, "lbl_doa_judul"):
            for name in ("lbl_doa_judul", "lbl_doa_arab",
                         "lbl_doa_latin", "lbl_doa_indo"):
                getattr(self, name).configure(bg=t["surface"])
        if hasattr(self, "sholat_cards"):
            self.check_prayer_highlight()
        if hasattr(self, "tv"):
            self.tv.tag_configure("down", background=t["danger_soft"],
                                  foreground=t["danger"],
                                  font=self.fs(9, "bold"))
            self.tv.tag_configure("up", foreground=t["success"])
            self.tv.tag_configure("chk", foreground=t["muted"])
            self.tv.tag_configure("sel", background=t["select_bg"],
                                  foreground=t["select_fg"])
            self.tv.tag_configure("even", background=t["tree_bg"])
            self.tv.tag_configure("odd", background=t["tree_alt"])

    def apply_surface_colors(self, t):
        """Pastikan kartu dan panel memakai warna permukaan yang benar."""
        if not hasattr(self, "card_clock"):
            return
        for name in ("card_clock", "card_weather", "card_prayer", "card_summary"):
            card = getattr(self, name, None)
            if card is not None:
                card.configure(bg=t["border"])
                for inner in card.winfo_children():
                    inner.configure(bg=t["surface"])
        for name in ("dashboard", "toolbar", "body", "header", "sidebar"):
            widget = getattr(self, name, None)
            if widget is not None:
                widget.configure(bg=t["bg"])
        for name in ("tab_doa", "tab_media", "tab_activity"):
            widget = getattr(self, name, None)
            if widget is not None:
                widget.configure(bg=t["surface"])
        if hasattr(self, "statusbar"):
            self.statusbar.configure(bg=t["surface"],
                                     highlightbackground=t["border"])
        if hasattr(self, "cv_weather"):
            self.cv_weather.configure(bg=t["surface"],
                                      highlightbackground=t["border"])
        if hasattr(self, "cv_marquee"):
            self.cv_marquee.configure(bg=t["surface_alt"],
                                      highlightbackground=t["border"])
        if hasattr(self, "cv_latency"):
            self.cv_latency.configure(bg=t["surface"])
            self.draw_latency_sparkline()
        # Label judul kartu memakai warna muted
        for card_name in ("card_clock", "card_weather", "card_prayer", "card_summary"):
            card = getattr(self, card_name, None)
            if card is None:
                continue
            for inner in card.winfo_children():
                for child in inner.winfo_children():
                    if getattr(child, "_theme_role", "") == "card_title":
                        child.configure(bg=t["surface"], fg=t["muted"])

    def update_filter_button_states(self):
        t = self.theme()
        current = self.show_mode.get()
        for value, btn in getattr(self, "filter_buttons", {}).items():
            if value == current:
                btn.configure(bg=t["primary"], fg=t["primary_fg"])
            else:
                btn.configure(bg=t["btn_bg"], fg=t["btn_fg"])

    # ------------------------------------------------------------------
    # Kolom, filter, sorting
    # ------------------------------------------------------------------
    def apply_columns(self):
        shown = [cid for cid in COLUMN_IDS if self.col_show[cid].get()] or ["status"]
        self.tv["displaycolumns"] = shown
        self.refresh_rows()

    def show_columns_menu(self):
        t = self.theme()
        menu = tk.Menu(self.root, tearoff=0, bg=t["surface"], fg=t["fg"],
                       activebackground=t["primary"], activeforeground=t["primary_fg"])
        for cid, _width, label, _default in COLUMNS:
            menu.add_checkbutton(label=label, variable=self.col_show[cid],
                                 command=self.apply_columns)
        try:
            x = self.btn_columns.winfo_rootx()
            y = self.btn_columns.winfo_rooty() + self.btn_columns.winfo_height()
            menu.tk_popup(x, y)
        finally:
            menu.grab_release()

    def sort_by(self, column):
        if self.sort_column == column:
            self.sort_reverse = not self.sort_reverse
        else:
            self.sort_column = column
            self.sort_reverse = False
        self.refresh_rows()

    def visible_hosts(self):
        group = self.group_filter.get().strip()
        query = self.search_var.get().strip().lower()
        mode = self.show_mode.get()
        result = []
        for host in self.hosts:
            if group and host.get("group", "").strip() != group:
                continue
            if query:
                haystack = " ".join(
                    str(host.get(key, "")) for key in ("name", "ip", "group", "user")
                ).lower()
                if query not in haystack:
                    continue
            up = self.status.get(host["ip"], {}).get("up")
            if mode == "down" and up is not False:
                continue
            if mode == "up" and up is not True:
                continue
            result.append(host)

        reverse = self.sort_reverse
        column = self.sort_column

        def sort_key(host):
            status = self.status.get(host["ip"], {})
            if column == "status":
                order = {True: 0, False: 2, None: 1}
                return (order.get(status.get("up"), 1), host["name"].lower())
            if column == "group":
                return (host.get("group", "").lower(), host["name"].lower())
            if column == "ip":
                return tuple((0, int(part)) if part.isdigit() else (1, part.lower())
                             for part in host["ip"].split("."))
            if column == "time":
                value = status.get("latency")
                return (value if isinstance(value, (int, float)) else 99999,
                        host["name"].lower())
            if column == "down":
                return (self.state.down_seconds(host["ip"]), host["name"].lower())
            if column == "uptime":
                return (self.state.uptime_percent(host["ip"]), host["name"].lower())
            return host.get("name", "").lower()

        result.sort(key=sort_key, reverse=reverse)
        return result

    def refresh_rows(self):
        if not hasattr(self, "tv") or self._closing:
            return
        selected = set(self.tv.selection())
        existing = set(self.tv.get_children())
        visible = self.visible_hosts()
        visible_ips = set()
        counts = {"total": len(self.hosts), "up": 0, "down": 0, "unknown": 0}
        for host in self.hosts:
            up = self.status.get(host["ip"], {}).get("up")
            if up is True:
                counts["up"] += 1
            elif up is False:
                counts["down"] += 1
            else:
                counts["unknown"] += 1

        uptime_cache = {}
        for index, host in enumerate(visible):
            ip = host["ip"]
            visible_ips.add(ip)
            status = self.status.get(ip, {})
            up = status.get("up")
            if up is True:
                status_text = "● UP"
            elif up is False:
                status_text = "● DOWN"
            else:
                status_text = "◌ CEK"

            if up is False:
                duration = self.state.fmt_down(ip)
                timer_text = "▶ Lanjut" if ip in self.down_paused else "❚❚ Jeda"
                note = status.get("ket", "")
                manual = host.get("ket_manual", "")
                if manual:
                    note = "✎ " + manual
                else:
                    note = "⚠ " + note
            else:
                duration = host.get("last_down_dur", "-")
                timer_text = "-"
                note = status.get("ket", "Memeriksa...")

            if ip not in uptime_cache:
                uptime_cache[ip] = self.state.uptime_percent(ip)
            uptime = uptime_cache[ip]
            values = {
                "status": status_text,
                "group": host.get("group", "") or "-",
                "nama": host.get("name", ip),
                "ip": ip,
                "time": status.get("time", "-"),
                "ttl": status.get("ttl", "-"),
                "uptime": f"{uptime:.1f}%",
                "down": duration,
                "ctl": timer_text,
                "ket": note,
            }
            row_values = tuple(values[cid] for cid in COLUMN_IDS)

            if ip in self.checked:
                tags = ["down"] if up is False else ["sel"]
            elif up is False:
                tags = ["down"]
            else:
                tags = ["up" if up else "chk", "odd" if index % 2 else "even"]
            tags = tuple(tags)

            if ip in existing:
                self.tv.item(ip, values=row_values, tags=tags)
                existing.discard(ip)
            else:
                self.tv.insert("", "end", iid=ip, values=row_values, tags=tags)

        for old in existing:
            self.tv.delete(old)

        keep = selected & visible_ips
        if keep:
            self.tv.selection_set(tuple(keep))
        self.update_heading_arrows()
        self.update_summary(counts)
        self.update_filter_button_states()
        self.lbl_status_selection.configure(
            text=f"{len(self.checked)} dicentang" if self.checked else ""
        )
        self.render_uptime_bars()
        self.draw_latency_sparkline()

    def tick_durations(self):
        """Perbarui kolom durasi setiap detik tanpa me-render ulang tabel."""
        if self._closing:
            return
        try:
            if "down" in self.display_columns():
                # item("values") selalu memuat semua kolom, bukan hanya yang
                # ditampilkan, sehingga indeks harus dari COLUMN_IDS.
                index = COLUMN_IDS.index("down")
                for iid in self.tv.get_children():
                    if self.status.get(iid, {}).get("up") is False:
                        values = list(self.tv.item(iid, "values"))
                        if index < len(values):
                            new_value = self.state.fmt_down(iid)
                            if values[index] != new_value:
                                values[index] = new_value
                                self.tv.item(iid, values=values)
            # Durasi pada rekap offline yang sedang terbuka
            recap = getattr(self, "recap_dialog", None)
            if recap and recap.winfo_exists() and hasattr(self, "tv_log"):
                children = self.tv_log.get_children()
                for iid in children:
                    values = list(self.tv_log.item(iid, "values"))
                    if len(values) > 1 and values[1] == "[SEDANG OFFLINE]":
                        host = next((h for h in self.hosts
                                     if h.get("name") == values[2]
                                     and h["ip"] == values[3]), None)
                        if host:
                            values[5] = self.state.fmt_down(host["ip"])
                            self.tv_log.item(iid, values=values)
        except tk.TclError:
            pass
        except Exception:
            core.log.exception("Tick durasi gagal")
        self.root.after(1000, self.tick_durations)

    def update_heading_arrows(self):
        for cid, _width, label, _default in COLUMNS:
            arrow = ""
            if self.sort_column == cid:
                arrow = "  ▼" if self.sort_reverse else "  ▲"
            self.tv.heading(cid, text=label + arrow)

    def update_summary(self, counts=None):
        if counts is None:
            counts = {"total": len(self.hosts), "up": 0, "down": 0, "unknown": 0}
            for host in self.hosts:
                up = self.status.get(host["ip"], {}).get("up")
                if up is True:
                    counts["up"] += 1
                elif up is False:
                    counts["down"] += 1
                else:
                    counts["unknown"] += 1
        self.lbl_total.configure(text=str(counts["total"]))
        self.lbl_up.configure(text=str(counts["up"]))
        self.lbl_down.configure(text=str(counts["down"]))
        self.lbl_unknown.configure(text=str(counts["unknown"]))
        self.lbl_status_counts.configure(
            text=f"Total: {counts['total']}  |  UP: {counts['up']}  |  DOWN: {counts['down']}"
        )
        if self.hosts:
            uptime_values = [self.state.uptime_percent(h["ip"]) for h in self.hosts]
            avg = sum(uptime_values) / len(uptime_values)
            self.lbl_uptime_avg.configure(text=f"Uptime 24 jam: {avg:.1f}%")
        else:
            self.lbl_uptime_avg.configure(text="Uptime 24 jam: -")
        if self.offline_log:
            last = self.offline_log[-1]
            self.lbl_last_incident.configure(
                text=f"Terakhir: {last.get('name', '-')} ({last.get('ip', '-')}) "
                     f"offline {last.get('duration', '-')} • {last.get('date', '')}"
            )
        else:
            self.lbl_last_incident.configure(text="Belum ada gangguan tercatat")
        self.lbl_status_update.configure(
            text=("Pemeriksaan terakhir: " + self.last_update)
            if self.last_update else "Belum ada pemeriksaan"
        )
        self.lbl_status_interval.configure(
            text=f"Interval: {self.delay.get()} dtk | Timeout: {self.ping_timeout.get()} ms"
        )
        self.lbl_monitor_state.configure(
            text="❚❚ Monitoring dijeda" if self.monitor_paused else "● Monitoring aktif",
            fg=self.theme()["danger"] if self.monitor_paused else self.theme()["success"],
        )
        self.draw_latency_sparkline()

    def draw_latency_sparkline(self):
        """Grafik latency rata-rata semua host pada kartu ringkasan."""
        if not hasattr(self, "cv_latency"):
            return
        t = self.theme()
        canvas = self.cv_latency
        canvas.delete("all")
        width = max(canvas.winfo_width(), 200)
        height = 34
        samples = []
        for host in self.hosts:
            history = self.state.history_snapshot(host["ip"])[-30:]
            values = [value for _ts, value in history
                      if isinstance(value, (int, float))]
            if values:
                samples.append(sum(values) / len(values))
        if len(samples) < 2:
            canvas.create_text(width // 2, height // 2,
                               text="Latency jaringan",
                               fill=t["muted"], font=self.fs(7))
            return
        max_value = max(5.0, max(samples) * 1.1)
        step = width / max(1, len(samples) - 1)
        points = []
        for index, value in enumerate(samples):
            x = index * step
            y = height - 3 - (value / max_value) * (height - 8)
            points.append((x, y))
        for start, end in zip(points, points[1:]):
            canvas.create_line(start[0], start[1], end[0], end[1],
                               fill=t["primary"], width=2)
        canvas.create_text(width - 2, 2,
                           text=f"avg {samples[-1]:.0f} ms",
                           anchor="ne", fill=t["muted"], font=self.fs(7))

    def render_uptime_bars(self):
        if not hasattr(self, "uptime_frame"):
            return
        t = self.theme()
        hosts = sorted(self.hosts, key=lambda h: h.get("name", "").lower())[:5]
        signature = (
            self.dark_mode.get(),
            tuple((h["ip"], h.get("name", ""),
                   round(self.state.uptime_percent(h["ip"]), 1)) for h in hosts),
        )
        if signature == getattr(self, "_uptime_signature", None):
            return
        self._uptime_signature = signature
        for child in self.uptime_frame.winfo_children():
            child.destroy()
        if not hosts:
            tk.Label(self.uptime_frame, text="Belum ada host.",
                     font=self.fs(8), bg=t["surface"], fg=t["muted"]).pack(anchor="w")
            return
        for host in hosts:
            percent = self.state.uptime_percent(host["ip"])
            row = tk.Frame(self.uptime_frame, bg=t["surface"])
            row.pack(fill="x", pady=2)
            tk.Label(row, text=host.get("name", host["ip"])[:18],
                     font=self.fs(8), bg=t["surface"], fg=t["fg"],
                     width=18, anchor="w").pack(side="left")
            bar_bg = tk.Frame(row, bg=t["border"], height=8)
            bar_bg.pack(side="left", fill="x", expand=True, padx=6)
            bar_bg.pack_propagate(False)
            color = t["success"] if percent >= 99 else (t["warning"] if percent >= 90 else t["danger"])
            tk.Frame(bar_bg, bg=color).place(relwidth=max(0.02, percent / 100.0),
                                             relheight=1.0)
            tk.Label(row, text=f"{percent:.0f}%", font=self.fs(8, "bold"),
                     bg=t["surface"], fg=color, width=5).pack(side="right")

    def update_group_combo(self):
        groups = sorted({h.get("group", "").strip() for h in self.hosts
                         if h.get("group", "").strip()}, key=str.lower)
        self.cmb_group["values"] = ["(Semua Grup)"] + groups
        current = self.group_filter.get()
        if current and current in groups:
            self.cmb_group.set(current)
        else:
            self.group_filter.set("")
            self.cmb_group.set("(Semua Grup)")

    def on_group_selected(self, _event=None):
        value = self.cmb_group.get()
        self.group_filter.set("" if value == "(Semua Grup)" else value)
        self.save()
        self.refresh_rows()

    def set_group_all(self):
        self.group_filter.set("")
        self.cmb_group.set("(Semua Grup)")
        self.save()
        self.refresh_rows()

    # ------------------------------------------------------------------
    # Interaksi tabel
    # ------------------------------------------------------------------
    def display_columns(self):
        columns = list(self.tv["displaycolumns"])
        return columns or COLUMN_IDS

    def on_tree_click(self, event):
        region = self.tv.identify("region", event.x, event.y)
        if region != "cell":
            return
        column = self.tv.identify_column(event.x)
        item = self.tv.identify_row(event.y)
        if not item:
            return
        columns = self.display_columns()
        try:
            index = int(column.replace("#", "")) - 1
        except ValueError:
            return
        if index < 0 or index >= len(columns):
            return
        cid = columns[index]
        if cid == "ctl":
            if self.status.get(item, {}).get("up") is False:
                self.toggle_timer(item)
            return "break"
        if cid == "ket":
            if self.status.get(item, {}).get("up") is False:
                self.edit_note(item)
            else:
                self.set_status("Keterangan manual hanya untuk host DOWN.")
            return "break"

    def on_tree_double_click(self, event):
        item = self.tv.identify_row(event.y)
        if item and self.tv.identify("region", event.x, event.y) == "cell":
            self.show_host_detail(item)

    def on_tree_right_click(self, event):
        item = self.tv.identify_row(event.y)
        if item:
            if item not in self.tv.selection():
                self.tv.selection_set(item)
            try:
                self.context_menu.tk_popup(event.x_root, event.y_root)
            finally:
                self.context_menu.grab_release()

    def on_tree_space(self, _event):
        for item in self.tv.selection():
            self.toggle_check(item)
        return "break"

    def toggle_check(self, ip):
        if ip in self.checked:
            self.checked.discard(ip)
        else:
            self.checked.add(ip)
        self.refresh_rows()

    def target_ips(self):
        ips = [ip for ip in self.checked if any(h["ip"] == ip for h in self.hosts)]
        if ips:
            return ips
        return list(self.tv.selection())

    def toggle_timer(self, ip):
        paused = ip not in self.down_paused
        self.state.set_timer_paused(ip, paused)
        self.save()
        self.refresh_rows()
        self.set_status(f"Timer {ip} {'dijeda' if paused else 'dilanjutkan'}.")

    def toggle_selected_timer(self):
        for ip in self.target_ips():
            if self.status.get(ip, {}).get("up") is False:
                self.state.set_timer_paused(ip, ip not in self.down_paused)
        self.save()
        self.refresh_rows()

    def reset_selected_timer(self):
        for ip in self.target_ips():
            self.state.reset_timer(ip)
        self.save()
        self.refresh_rows()

    def copy_selected_ips(self):
        ips = self.target_ips()
        if not ips:
            return
        self.root.clipboard_clear()
        self.root.clipboard_append("\n".join(ips))
        self.set_status(f"{len(ips)} alamat disalin ke clipboard.")

    def set_status(self, text, timeout_ms=5000):
        self.lbl_status_update.configure(text=text)
        if timeout_ms:
            self.root.after(
                timeout_ms,
                lambda: self.lbl_status_update.configure(
                    text=("Pemeriksaan terakhir: " + self.last_update)
                    if self.last_update else "Belum ada pemeriksaan"
                ) if not self._closing else None,
            )

    def edit_selected_note(self):
        ips = self.target_ips()
        if ips:
            self.edit_note(ips[0])

    def edit_note(self, ip):
        host = next((h for h in self.hosts if h["ip"] == ip), None)
        if not host:
            return
        dialog = self.make_dialog("Keterangan Offline", 440, 260)
        body = tk.Frame(dialog, bg=self.theme()["surface"])
        body.pack(fill="both", expand=True, padx=16, pady=16)
        tk.Label(body, text=f"Catatan untuk {host['name']} ({ip})",
                 font=self.fs(10, "bold"), bg=self.theme()["surface"],
                 fg=self.theme()["fg"]).pack(anchor="w")
        tk.Label(body, text="Contoh: kabel putus, listrik mati, sedang maintenance",
                 font=self.fs(8), bg=self.theme()["surface"],
                 fg=self.theme()["muted"]).pack(anchor="w", pady=(2, 8))
        text = tk.Text(body, height=5, font=self.fs(10), wrap="word",
                       bg=self.theme()["entry_bg"], fg=self.theme()["entry_fg"],
                       insertbackground=self.theme()["entry_fg"], relief="flat",
                       highlightthickness=1, highlightbackground=self.theme()["border"])
        text.pack(fill="both", expand=True)
        text.insert("1.0", host.get("ket_manual", ""))
        text.focus_set()

        def save_note():
            host["ket_manual"] = text.get("1.0", "end").strip()
            self.save()
            self.refresh_rows()
            dialog.destroy()

        actions = tk.Frame(body, bg=self.theme()["surface"])
        actions.pack(fill="x", pady=(10, 0))
        self.make_button(actions, "Simpan", save_note, "primary", width=12).pack(side="right")
        self.make_button(actions, "Batal", dialog.destroy, width=10).pack(side="right", padx=6)

    # ------------------------------------------------------------------
    # Dialog helper
    # ------------------------------------------------------------------
    def make_dialog(self, title, width=480, height=360):
        t = self.theme()
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.configure(bg=t["bg"])
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.minsize(360, 240)
        center_window(dialog, width, height)
        set_window_icon(dialog, self._icon)
        return dialog

    def dialog_frame(self, dialog):
        t = self.theme()
        frame = tk.Frame(dialog, bg=t["surface"], highlightthickness=1,
                         highlightbackground=t["border"])
        frame.pack(fill="both", expand=True, padx=10, pady=10)
        return frame

    # ------------------------------------------------------------------
    # Monitoring worker
    # ------------------------------------------------------------------
    def monitor_loop(self):
        while self.running:
            if self.monitor_paused:
                time.sleep(0.4)
                continue
            hosts = list(self.hosts)
            cfg = dict(self.runtime_cfg)
            interval = cfg.get("delay", 3)
            if hosts:
                timeout_ms = cfg.get("timeout", 1500)
                retries = cfg.get("retries", 1)
                max_log = cfg.get("max_log", 2000)
                workers = min(32, max(4, len(hosts)))
                results = {}
                threads = []
                lock = threading.Lock()

                def worker(chunk):
                    for host in chunk:
                        if not self.running:
                            return
                        result = ping_host(host["ip"], timeout_ms, retries)
                        with lock:
                            results[host["ip"]] = result

                chunk_size = max(1, (len(hosts) + workers - 1) // workers)
                chunks = [hosts[i:i + chunk_size] for i in range(0, len(hosts), chunk_size)]
                for chunk in chunks:
                    thread = threading.Thread(target=worker, args=(chunk,), daemon=True)
                    thread.start()
                    threads.append(thread)
                for thread in threads:
                    thread.join()

                if not self.running:
                    return
                now = time.time()
                all_events = []
                for host in hosts:
                    result = results.get(host["ip"])
                    if result is None:
                        continue
                    previous = self.status.get(host["ip"], {}).get("up")
                    events = self.state.apply(
                        host["ip"], host, result, now=now, max_log=max_log
                    )
                    for event in events:
                        event["previous"] = previous
                    all_events.extend(events)
                self.last_update = datetime.fromtimestamp(now).strftime("%H:%M:%S")
                self.post(self.handle_monitor_results, all_events)
            # Tidur dalam potongan kecil agar berhenti dengan cepat
            for _ in range(interval * 10):
                if not self.running:
                    return
                if self.monitor_paused:
                    break
                time.sleep(0.1)

    def handle_monitor_results(self, events):
        if self._closing:
            return
        for event in events:
            if event["type"] == "down":
                self.add_event(
                    f"▼ DOWN  {event['name']} ({event['ip']})  {event['time']}",
                    self.theme()["danger"],
                )
                self.show_toast(
                    "Host DOWN", f"{event['name']}\n{event['ip']} tidak merespon",
                    self.theme()["danger"]
                )
                if self.alarm_on.get():
                    self.alarm_muted = False
                    self.play_alarm(event)
            else:
                self.add_event(
                    f"▲ UP    {event['name']} ({event['ip']})  "
                    f"offline {event.get('duration', '-')}  {event['time']}",
                    self.theme()["success"],
                )
                if self.notify_recovery.get():
                    self.show_toast(
                        "Host Pulih",
                        f"{event['name']} kembali online\nDurasi offline {event.get('duration', '-')}",
                        self.theme()["success"],
                    )
                if self.alarm_sound.get() == "keduanya" and self.alarm_on.get():
                    self.play_recovery_tone()
                self.mark_dirty()
        self.refresh_rows()
        self.update_summary()

    def add_event(self, text, color=None):
        self.events.insert(0, (datetime.now().strftime("%H:%M:%S"), text, color))
        del self.events[300:]
        if hasattr(self, "lst_events"):
            self.lst_events.delete(0, "end")
            for _stamp, message, item_color in self.events:
                self.lst_events.insert("end", message)
                index = self.lst_events.size() - 1
                if item_color:
                    self.lst_events.itemconfig(index, fg=item_color)
            self.lst_events.yview_moveto(0)

    def clear_events(self):
        self.events.clear()
        self.lst_events.delete(0, "end")

    def mark_dirty(self):
        self._dirty = True

    def autosave_tick(self):
        if self._closing:
            return
        now = time.time()
        if self._dirty and now - self._last_save > 20:
            self.save()
        self.root.after(5000, self.autosave_tick)

    def check_now(self):
        self.monitor_paused = False
        self.sync_runtime_config()
        self.btn_pause.configure(text="Jeda Monitor")
        self._wake_monitor()
        self.set_status("Memeriksa semua host...")
        self.update_summary()

    def _wake_monitor(self):
        # Trigger satu siklus cepat dengan thread terpisah
        if getattr(self, "_manual_check_running", False):
            return
        hosts = list(self.hosts)
        if not hosts:
            return
        self._manual_check_running = True

        def run():
            try:
                cfg = dict(self.runtime_cfg)
                timeout_ms = cfg.get("timeout", 1500)
                retries = cfg.get("retries", 1)
                max_log = cfg.get("max_log", 2000)
                results = {}
                lock = threading.Lock()

                def worker(host):
                    result = ping_host(host["ip"], timeout_ms, retries)
                    with lock:
                        results[host["ip"]] = result

                threads = [threading.Thread(target=worker, args=(h,), daemon=True)
                           for h in hosts[:64]]
                for thread in threads:
                    thread.start()
                for thread in threads:
                    thread.join()
                if not self.running:
                    return
                now = time.time()
                events = []
                for host in hosts:
                    result = results.get(host["ip"])
                    if result is not None:
                        events.extend(self.state.apply(
                            host["ip"], host, result, now=now, max_log=max_log
                        ))
                self.last_update = datetime.now().strftime("%H:%M:%S")
                self.post(self.handle_monitor_results, events)
            finally:
                self._manual_check_running = False

        threading.Thread(target=run, daemon=True, name="manual-check").start()

    def ping_single_host(self, ip):
        host = next((h for h in self.hosts if h["ip"] == ip), None)
        if not host:
            return

        def run():
            cfg = dict(self.runtime_cfg)
            result = ping_host(ip, cfg.get("timeout", 1500), cfg.get("retries", 1))
            events = self.state.apply(
                ip, host, result, now=time.time(), max_log=cfg.get("max_log", 2000)
            )
            self.last_update = datetime.now().strftime("%H:%M:%S")
            self.post(self.handle_monitor_results, events)
            self.post(self.refresh_host_detail)

        threading.Thread(target=run, daemon=True).start()
        self.set_status(f"Memeriksa {host.get('name', ip)}...")

    def check_selected_hosts(self):
        ips = self.target_ips()
        if not ips:
            self.set_status("Pilih host terlebih dahulu.")
            return
        hosts = [h for h in self.hosts if h["ip"] in ips]

        def run():
            cfg = dict(self.runtime_cfg)
            timeout_ms = cfg.get("timeout", 1500)
            retries = cfg.get("retries", 1)
            max_log = cfg.get("max_log", 2000)
            events = []
            now = time.time()
            for host in hosts:
                result = ping_host(host["ip"], timeout_ms, retries)
                events.extend(self.state.apply(
                    host["ip"], host, result, now=now, max_log=max_log
                ))
            self.last_update = datetime.now().strftime("%H:%M:%S")
            self.post(self.handle_monitor_results, events)

        threading.Thread(target=run, daemon=True).start()
        self.set_status(f"Memeriksa {len(hosts)} host terpilih...")

    def toggle_monitor_pause(self):
        self.monitor_paused = not self.monitor_paused
        self.sync_runtime_config()
        self.btn_pause.configure(
            text="Lanjutkan Monitor" if self.monitor_paused else "Jeda Monitor"
        )
        self.update_summary()
        self.set_status("Monitoring dijeda." if self.monitor_paused else "Monitoring dilanjutkan.")
        if not self.monitor_paused:
            self._wake_monitor()

    # ------------------------------------------------------------------
    # Alarm & suara (tidak memblokir UI)
    # ------------------------------------------------------------------
    def play_alarm(self, event):
        mode = self.alarm_sound.get()
        if mode in ("keduanya", "suara"):
            self.speak("Mati")
        if mode in ("keduanya", "beep"):
            threading.Thread(target=self.beep_loop, daemon=True).start()

    def beep_loop(self):
        duration = max(1, int(self.runtime_cfg.get("alarm_dur", 3)))
        for _ in range(duration * 2):
            if self.alarm_muted or not self.running or self._closing:
                return
            self.beep_once(1200, 300)
            time.sleep(0.2)

    def play_recovery_tone(self):
        def run():
            for frequency in (880, 1175):
                if self.alarm_muted or not self.running:
                    return
                self.beep_once(frequency, 160)
                time.sleep(0.05)
        threading.Thread(target=run, daemon=True).start()

    def beep_once(self, frequency, duration_ms):
        try:
            if HAS_WINSOUND:
                winsound.Beep(int(frequency), int(duration_ms))  # noqa: F821
            else:
                # Linux/macOS: bell terminal sebagai fallback non-fatal
                sys.stdout.write("\a")
                sys.stdout.flush()
                time.sleep(max(0.05, duration_ms / 1000.0))
        except Exception:
            pass

    def speak(self, text):
        def run():
            try:
                if IS_WINDOWS:
                    safe = text.replace("'", "''")
                    subprocess.Popen(
                        ["powershell", "-NoProfile", "-Command",
                         "Add-Type -AssemblyName System.Speech; "
                         f"(New-Object System.Speech.Synthesis.SpeechSynthesizer).Speak('{safe}')"],
                        creationflags=core.CREATE_NO_WINDOW,
                    )
                elif IS_MACOS:
                    subprocess.Popen(["say", text])
                else:
                    for command in (["spd-say", text], ["espeak", text]):
                        try:
                            subprocess.Popen(command,
                                             stdout=subprocess.DEVNULL,
                                             stderr=subprocess.DEVNULL)
                            break
                        except FileNotFoundError:
                            continue
            except Exception as exc:
                core.log.debug("Text-to-speech gagal: %s", exc)
        threading.Thread(target=run, daemon=True).start()

    def stop_alarm(self):
        self.alarm_muted = True
        self.set_status("Alarm dihentikan untuk kejadian saat ini.")

    # ------------------------------------------------------------------
    # Toast notification
    # ------------------------------------------------------------------
    def show_toast(self, title, message, color=None, duration=5500):
        if self._closing:
            return
        t = self.theme()
        color = color or t["primary"]
        toast = tk.Toplevel(self.root)
        toast.overrideredirect(True)
        toast.attributes("-topmost", True)
        try:
            toast.attributes("-alpha", 0.96)
        except tk.TclError:
            pass
        frame = tk.Frame(toast, bg=t["surface"], highlightthickness=1,
                         highlightbackground=color)
        frame.pack(fill="both", expand=True)
        tk.Frame(frame, bg=color, width=5).pack(side="left", fill="y")
        body = tk.Frame(frame, bg=t["surface"])
        body.pack(side="left", fill="both", expand=True, padx=12, pady=10)
        tk.Label(body, text=title, font=self.fs(10, "bold"),
                 bg=t["surface"], fg=color, anchor="w").pack(fill="x")
        tk.Label(body, text=message, font=self.fs(9), bg=t["surface"],
                 fg=t["fg"], justify="left", anchor="w").pack(fill="x", pady=(2, 0))
        toast.update_idletasks()
        width, height = 310, max(90, toast.winfo_reqheight())
        screen_w = toast.winfo_screenwidth()
        screen_h = toast.winfo_screenheight()
        index = len(getattr(self, "_toasts", []))
        x = screen_w - width - 24
        y = screen_h - height - 70 - index * (height + 10)
        toast.geometry(f"{width}x{height}+{x}+{y}")
        self._toasts = getattr(self, "_toasts", []) + [toast]

        def close():
            try:
                if toast in self._toasts:
                    self._toasts.remove(toast)
                toast.destroy()
            except tk.TclError:
                pass

        toast.bind("<Button-1>", lambda _e: close())
        toast.after(duration, close)

    # ------------------------------------------------------------------
    # Jam, cuaca, sholat
    # ------------------------------------------------------------------
    def update_clock(self):
        if self._closing:
            return
        now = datetime.now()
        hour = now.strftime("%I")
        minute = now.strftime("%M")
        second = now.strftime("%S")
        ampm = now.strftime("%p")
        t = self.theme()
        self.lbl_time1.configure(text=hour, fg=t["clock"], bg=t["surface"])
        self.lbl_time2.configure(text=minute, fg=t["clock"], bg=t["surface"])
        self.lbl_sec.configure(text=second, fg=t["warning"], bg=t["surface"])
        self.lbl_ampm.configure(text=ampm, fg=t["success"], bg=t["surface"])
        self.colon_visible = not self.colon_visible
        self.lbl_colon.configure(text=":" if self.colon_visible else " ",
                                 fg=t["clock"], bg=t["surface"])
        days = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
        months = ["Januari", "Februari", "Maret", "April", "Mei", "Juni",
                  "Juli", "Agustus", "September", "Oktober", "November", "Desember"]
        self.lbl_date.configure(
            text=f"{days[now.weekday()]}, {now.day} {months[now.month - 1]} {now.year}",
            bg=t["surface"], fg=t["muted"]
        )
        self.check_prayer_highlight()
        self.root.after(1000, self.update_clock)

    def check_prayer_highlight(self):
        if not hasattr(self, "sholat_cards"):
            return
        t = self.theme()
        now = datetime.now()
        seconds = now.hour * 3600 + now.minute * 60 + now.second
        active = None
        if self.sholat_times:
            ordered = [(name, parse_clock(self.sholat_times.get(name, ""))) for name in PRAYER_NAMES]
            valid = [(name, value) for name, value in ordered if value >= 0]
            if valid:
                active = valid[-1][0]
                for name, value in valid:
                    if seconds < value:
                        index = valid.index((name, value))
                        active = valid[index - 1][0] if index > 0 else valid[-1][0]
                        break
        for name, card in self.sholat_cards.items():
            label = self.sholat_labels[name]
            if name == active:
                card.configure(bg=t["primary"], highlightbackground=t["primary"])
                label.configure(bg=t["primary"], fg=t["primary_fg"])
            else:
                card.configure(bg=t["sholat_bg"], highlightbackground=t["border"])
                label.configure(bg=t["sholat_bg"], fg=t["sholat_fg"])

    def animate_weather(self):
        if self._closing:
            return
        try:
            t = self.theme()
            self.cv_weather.delete("all")
            self.cv_weather.configure(bg=t["surface"])
            self.weather_anim_step += 1
            condition = str(self.weather.get("condition", "")).lower()
            if any(key in condition for key in ("hujan", "gerimis", "badai", "petir")):
                self.cv_weather.create_oval(6, 5, 40, 22, fill="#94a3b8", outline="")
                self.cv_weather.create_oval(16, 12, 50, 30, fill="#cbd5e1", outline="")
                offset = (self.weather_anim_step * 3) % 14
                for x in range(12, 44, 10):
                    self.cv_weather.create_line(
                        x, 32 + offset, x - 3, 42 + offset,
                        fill="#38bdf8", width=2, capstyle="round"
                    )
            elif any(key in condition for key in ("awan", "mendung", "berawan")):
                self.cv_weather.create_oval(6, 8, 40, 26, fill="#94a3b8", outline="")
                self.cv_weather.create_oval(18, 14, 50, 32, fill="#cbd5e1", outline="")
            elif "kabut" in condition:
                for y in (14, 24, 34):
                    self.cv_weather.create_line(6, y, 50, y, fill="#94a3b8",
                                                width=3, capstyle="round")
            else:
                cx, cy = 28, 25
                pulse = math.sin(self.weather_anim_step * 0.09) * 2
                for angle in range(0, 360, 45):
                    rad = math.radians(angle)
                    self.cv_weather.create_line(
                        cx + math.cos(rad) * 18, cy + math.sin(rad) * 18,
                        cx + math.cos(rad) * 24, cy + math.sin(rad) * 24,
                        fill="#fbbf24", width=2, capstyle="round"
                    )
                self.cv_weather.create_oval(
                    cx - 12 - pulse, cy - 12 - pulse,
                    cx + 12 + pulse, cy + 12 + pulse,
                    fill="#facc15", outline=""
                )
        except Exception:
            pass
        self.root.after(90, self.animate_weather)

    def api_loop(self):
        while self.running:
            self.refresh_api_data()
            for _ in range(30 * 60):
                if not self.running:
                    return
                time.sleep(1)

    def refresh_api_data(self):
        cfg = dict(self.api_cfg)
        weather = core.fetch_weather(cfg.get("weather_city", "Jakarta"))
        prayers = core.fetch_prayer_times(
            cfg.get("prayer_city", "Jakarta"),
            cfg.get("prayer_country", "Indonesia"),
            cfg.get("prayer_method", 20),
        )
        self.post(self.apply_api_data, weather, prayers)

    def apply_api_data(self, weather, prayers):
        if self._closing:
            return
        self.weather = weather
        if weather.get("ok"):
            self.lbl_weather.configure(text=weather.get("condition", "-"))
            details = []
            if weather.get("temperature"):
                details.append(f"Suhu {weather['temperature']}")
            if weather.get("humidity"):
                details.append(f"Lembap {weather['humidity']}")
            if weather.get("wind"):
                details.append(f"Angin {weather['wind']}")
            self.lbl_weather_detail.configure(text=" • ".join(details) or "-")
        else:
            self.lbl_weather.configure(text="Gagal memuat cuaca")
            self.lbl_weather_detail.configure(text="Periksa koneksi internet")
        self.lbl_weather_city.configure(text=self.api_cfg.get("weather_city", "Jakarta"))

        if prayers.get("ok"):
            self.sholat_times = prayers.get("timings", {})
            for name in PRAYER_NAMES:
                value = self.sholat_times.get(name, "--:--")
                self.sholat_labels[name].configure(text=f"{name}\n{value}")
            method_value = self.api_cfg.get("prayer_method", 20)
            method_name = next((label for label, value in PRAYER_METHODS
                                if value == method_value),
                               f"Metode {method_value}")
            self.lbl_prayer_info.configure(
                text=f"{self.api_cfg.get('prayer_city', 'Jakarta')} • {method_name}"
            )
        else:
            self.lbl_prayer_info.configure(text="Jadwal sholat gagal dimuat")
        self.check_prayer_highlight()

    # ------------------------------------------------------------------
    # Dialog host
    # ------------------------------------------------------------------
    def host_dialog(self, old_ip=None):
        host = next((h for h in self.hosts if h["ip"] == old_ip), None) if old_ip else None
        dialog = self.make_dialog("Edit Host" if host else "Tambah Host", 480, 400)
        t = self.theme()
        frame = self.dialog_frame(dialog)

        tk.Label(frame, text="Edit Host" if host else "Tambah Host Baru",
                 font=self.fs(12, "bold"), bg=t["surface"], fg=t["primary"]).pack(
            anchor="w", padx=16, pady=(14, 2))
        tk.Label(frame, text="Pantau server, CCTV, access point, atau perangkat jaringan lain.",
                 font=self.fs(8), bg=t["surface"], fg=t["muted"]).pack(
            anchor="w", padx=16, pady=(0, 10))

        form = tk.Frame(frame, bg=t["surface"])
        form.pack(fill="both", expand=True, padx=16)
        fields = [
            ("Nama perangkat", "name", ""),
            ("Group", "group", ""),
            ("IP / Hostname", "ip", ""),
            ("Username", "user", ""),
            ("Password", "pwd", "•"),
        ]
        entries = {}
        for row, (label, key, show) in enumerate(fields):
            tk.Label(form, text=label, font=self.fs(9), bg=t["surface"],
                     fg=t["fg"]).grid(row=row, column=0, sticky="w", pady=5)
            entry = tk.Entry(form, font=self.fs(10), show=show,
                             bg=t["entry_bg"], fg=t["entry_fg"],
                             insertbackground=t["entry_fg"], relief="flat",
                             highlightthickness=1, highlightbackground=t["border"],
                             highlightcolor=t["primary"])
            entry.grid(row=row, column=1, sticky="ew", padx=(12, 0), pady=5, ipady=4)
            entries[key] = entry
        form.grid_columnconfigure(1, weight=1)

        if host:
            entries["name"].insert(0, host.get("name", ""))
            entries["group"].insert(0, host.get("group", ""))
            entries["ip"].insert(0, host.get("ip", ""))
            entries["user"].insert(0, host.get("user", ""))
            entries["pwd"].insert(0, unx(host.get("pwd", "")))
        entries["name"].focus_set()

        error = tk.Label(frame, text="", font=self.fs(8), bg=t["surface"], fg=t["danger"])
        error.pack(anchor="w", padx=16)

        def save_host(event=None):
            name = entries["name"].get().strip()
            ip = entries["ip"].get().strip()
            group = entries["group"].get().strip()
            if not ip:
                error.configure(text="IP / Hostname tidak boleh kosong.")
                return
            if not validate_host_address(ip):
                error.configure(text="Format IP / Hostname tidak valid.")
                return
            if any(h["ip"].lower() == ip.lower() for h in self.hosts if h["ip"] != old_ip):
                error.configure(text="IP / Hostname sudah terdaftar.")
                return
            new_host = {
                "name": name or ip,
                "ip": ip,
                "group": group,
                "user": entries["user"].get().strip(),
                "pwd": xor(entries["pwd"].get()),
            }
            if host:
                for key in ("ket_manual", "timer_paused", "down_accum",
                            "down_since", "last_down_dur"):
                    if key in host:
                        new_host[key] = host[key]
                self.hosts[self.hosts.index(host)] = new_host
                if old_ip != new_host["ip"]:
                    self.state.remove_host(old_ip)
                    self.checked.discard(old_ip)
                    self.status.pop(old_ip, None)
            else:
                self.hosts.append(new_host)
            self.state.sync_from_hosts(self.hosts)
            self.save()
            self.update_group_combo()
            self.refresh_rows()
            self.set_status(f"Host {new_host['name']} disimpan.")
            dialog.destroy()

        actions = tk.Frame(frame, bg=t["surface"])
        actions.pack(fill="x", padx=16, pady=14)
        self.make_button(actions, "Simpan", save_host, "primary", width=12).pack(side="right")
        self.make_button(actions, "Batal", dialog.destroy, width=10).pack(side="right", padx=6)
        dialog.bind("<Return>", save_host)
        dialog.bind("<Escape>", lambda _e: dialog.destroy())

    def edit_host(self):
        ips = self.target_ips()
        if not ips:
            self.set_status("Pilih host terlebih dahulu.")
            return
        self.host_dialog(old_ip=ips[0])

    def del_host(self):
        ips = self.target_ips()
        if not ips:
            self.set_status("Centang atau pilih baris host terlebih dahulu.")
            return
        if not messagebox.askyesno(
            "Konfirmasi Hapus", f"Hapus {len(ips)} host dari monitoring?",
            parent=self.root
        ):
            return
        self.hosts = [host for host in self.hosts if host["ip"] not in ips]
        for ip in ips:
            self.state.remove_host(ip)
            self.checked.discard(ip)
        self.save()
        self.update_group_combo()
        self.refresh_rows()
        self.set_status(f"{len(ips)} host dihapus.")

    # ------------------------------------------------------------------
    # Aksi remote
    # ------------------------------------------------------------------
    def do_rdp(self):
        ips = self.target_ips()
        if not ips:
            return self.set_status("Pilih host terlebih dahulu.")
        for ip in ips:
            try:
                if IS_WINDOWS:
                    subprocess.Popen(["mstsc", "/v:" + ip])
                elif IS_MACOS:
                    open_in_browser(f"rdp://full%20address=s:{ip}")
                else:
                    self.set_status("RDP hanya tersedia di Windows. Gunakan Remmina/FreeRDP.")
                    return
            except Exception as exc:
                messagebox.showerror("RDP Gagal", str(exc), parent=self.root)

    def do_map(self):
        ips = self.target_ips()
        if not ips:
            return self.set_status("Pilih host terlebih dahulu.")
        for ip in ips:
            if IS_WINDOWS:
                subprocess.Popen(["explorer", f"\\\\{ip}"])
            else:
                open_in_browser(f"smb://{ip}")

    def do_open(self):
        ips = self.target_ips()
        if not ips:
            return self.set_status("Pilih host terlebih dahulu.")
        for ip in ips:
            open_in_browser(f"http://{ip}")

    # ------------------------------------------------------------------
    # Impor / ekspor host
    # ------------------------------------------------------------------
    def import_hosts(self):
        path = filedialog.askopenfilename(
            title="Impor Host dari CSV",
            filetypes=[("CSV", "*.csv"), ("Semua file", "*.*")],
            parent=self.root,
        )
        if not path:
            return
        try:
            imported = read_hosts_csv(path)
        except Exception as exc:
            messagebox.showerror("Impor Gagal", f"File tidak dapat dibaca:\n{exc}",
                                 parent=self.root)
            return
        if not imported:
            messagebox.showinfo("Impor CSV", "Tidak ada data host yang valid.",
                                parent=self.root)
            return
        existing = {h["ip"].lower() for h in self.hosts}
        added = 0
        skipped = 0
        for host in imported:
            ip = str(host.get("ip", "")).strip()
            if not validate_host_address(ip):
                skipped += 1
                continue
            if ip.lower() in existing:
                skipped += 1
                continue
            host["ip"] = ip
            host["name"] = str(host.get("name") or ip)
            host["group"] = str(host.get("group") or "")
            self.hosts.append(host)
            existing.add(ip.lower())
            added += 1
        self.save()
        self.update_group_combo()
        self.refresh_rows()
        messagebox.showinfo(
            "Impor Selesai",
            f"{added} host ditambahkan, {skipped} dilewati (duplikat/tidak valid).",
            parent=self.root,
        )

    def export_hosts(self):
        if not self.hosts:
            return self.set_status("Belum ada host untuk diekspor.")
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            initialfile="daftar_host_monitoring.csv",
            filetypes=[("CSV", "*.csv")],
            title="Ekspor Daftar Host",
            parent=self.root,
        )
        if not path:
            return
        try:
            rows = [
                [host.get("name", ""), host.get("group", ""),
                 host.get("ip", ""), host.get("user", "")]
                for host in self.hosts
            ]
            write_csv(path, ["Nama", "Group", "IP / Hostname", "Username"], rows)
            self.set_status(f"Daftar host diekspor ke {os.path.basename(path)}.")
        except Exception as exc:
            messagebox.showerror("Ekspor Gagal", str(exc), parent=self.root)

    # ------------------------------------------------------------------
    # Doa & media
    # ------------------------------------------------------------------
    def update_doa_ui(self):
        self.lbl_doa_judul.configure(text=self.doa_judul or "-")
        self.lbl_doa_arab.configure(text=self.doa_arab)
        self.lbl_doa_latin.configure(text=self.doa_latin)
        self.lbl_doa_indo.configure(text=self.doa_indo)

    def edit_doa(self):
        t = self.theme()
        dialog = self.make_dialog("Tulis Doa", 560, 520)
        frame = self.dialog_frame(dialog)
        tk.Label(frame, text="Tulis Doa / Renungan",
                 font=self.fs(12, "bold"), bg=t["surface"], fg=t["accent"]).pack(
            anchor="w", padx=16, pady=(14, 2))
        tk.Label(frame, text="Kosongkan isi selain judul untuk kembali ke doa bawaan.",
                 font=self.fs(8), bg=t["surface"], fg=t["muted"]).pack(
            anchor="w", padx=16, pady=(0, 8))

        form = tk.Frame(frame, bg=t["surface"])
        form.pack(fill="both", expand=True, padx=16)
        rows = [
            ("Judul", "judul", self.doa_judul, 2),
            ("Arab", "arab", self.doa_arab, 4),
            ("Latin", "latin", self.doa_latin, 4),
            ("Indonesia", "indo", self.doa_indo, 4),
        ]
        widgets = {}
        for index, (label, key, value, height) in enumerate(rows):
            tk.Label(form, text=label, font=self.fs(9), bg=t["surface"],
                     fg=t["fg"]).grid(row=index, column=0, sticky="ne", pady=5)
            text = tk.Text(form, width=44, height=height, font=self.fs(9), wrap="word",
                           bg=t["entry_bg"], fg=t["entry_fg"],
                           insertbackground=t["entry_fg"], relief="flat",
                           highlightthickness=1, highlightbackground=t["border"])
            text.grid(row=index, column=1, sticky="ew", padx=(10, 0), pady=5)
            text.insert("1.0", value)
            widgets[key] = text
        form.grid_columnconfigure(1, weight=1)

        def save_doa():
            judul = widgets["judul"].get("1.0", "end").strip()
            arab = widgets["arab"].get("1.0", "end").strip()
            latin = widgets["latin"].get("1.0", "end").strip()
            indo = widgets["indo"].get("1.0", "end").strip()
            if judul and (arab or latin or indo):
                self.doa_judul, self.doa_arab = judul, arab
                self.doa_latin, self.doa_indo = latin, indo
            else:
                self.doa_judul = DOA_DEFAULT["judul"]
                self.doa_arab = DOA_DEFAULT["arab"]
                self.doa_latin = DOA_DEFAULT["latin"]
                self.doa_indo = DOA_DEFAULT["indo"]
            self.update_doa_ui()
            self.save()
            dialog.destroy()

        actions = tk.Frame(frame, bg=t["surface"])
        actions.pack(fill="x", padx=16, pady=12)
        self.make_button(actions, "Simpan", save_doa, "primary", width=12).pack(side="right")
        self.make_button(actions, "Batal", dialog.destroy, width=10).pack(side="right", padx=6)

    def edit_caption(self):
        t = self.theme()
        dialog = self.make_dialog("Kata Hari Ini", 500, 280)
        frame = self.dialog_frame(dialog)
        tk.Label(frame, text="Teks Berjalan",
                 font=self.fs(12, "bold"), bg=t["surface"], fg=t["primary"]).pack(
            anchor="w", padx=16, pady=(14, 2))
        tk.Label(frame, text="Tampil sebagai marquee pada panel Foto & Video.",
                 font=self.fs(8), bg=t["surface"], fg=t["muted"]).pack(
            anchor="w", padx=16, pady=(0, 8))
        text = tk.Text(frame, height=4, font=self.fs(10), wrap="word",
                       bg=t["entry_bg"], fg=t["entry_fg"],
                       insertbackground=t["entry_fg"], relief="flat",
                       highlightthickness=1, highlightbackground=t["border"])
        text.pack(fill="both", expand=True, padx=16)
        text.insert("1.0", self.img_caption)

        def save_caption():
            self.img_caption = text.get("1.0", "end").strip()
            self._marquee_pos = 0
            self._marquee_item = None
            self.save()
            dialog.destroy()

        actions = tk.Frame(frame, bg=t["surface"])
        actions.pack(fill="x", padx=16, pady=12)
        self.make_button(actions, "Simpan", save_caption, "primary", width=12).pack(side="right")
        self.make_button(actions, "Batal", dialog.destroy, width=10).pack(side="right", padx=6)

    def start_marquee(self):
        if self._closing:
            return
        try:
            t = self.theme()
            self.cv_marquee.configure(bg=t["surface_alt"])
            self.cv_marquee.delete("all")
            width = max(self.cv_marquee.winfo_width(), 120)
            if self.img_caption:
                speed = max(1, int(self.marquee_speed.get() or 2))
                self._marquee_pos -= speed
                item_width = 0
                if self._marquee_item is not None:
                    bbox = self.cv_marquee.bbox(self._marquee_item)
                    item_width = (bbox[2] - bbox[0]) if bbox else 0
                if self._marquee_pos < -(item_width or 320):
                    self._marquee_pos = width
                self._marquee_item = self.cv_marquee.create_text(
                    self._marquee_pos, 14, text=self.img_caption, anchor="w",
                    font=self.fs(9, "bold italic"), fill=t["marquee"]
                )
        except Exception:
            pass
        self.root.after(50, self.start_marquee)

    def upload_image(self):
        path = filedialog.askopenfilename(
            title="Pilih Gambar",
            filetypes=[("Gambar", "*.jpg *.jpeg *.png *.bmp *.gif *.webp")],
            parent=self.root,
        )
        if path:
            self.stop_video()
            self.vid_path = ""
            self.img_path = path
            self.show_image()
            self.save()
            self.update_media_buttons()

    def upload_video(self):
        if not HAS_CV2:
            messagebox.showinfo(
                "Video Tidak Tersedia",
                "Pemutaran video membutuhkan modul 'opencv-python'.\n"
                "Jalankan: pip install opencv-python",
                parent=self.root,
            )
            return
        path = filedialog.askopenfilename(
            title="Pilih Video",
            filetypes=[("Video", "*.mp4 *.avi *.mkv *.mov")],
            parent=self.root,
        )
        if path:
            self.stop_video()
            self.vid_path = path
            self.img_path = ""
            self.show_image()
            self.save()
            self.update_media_buttons()

    def update_media_buttons(self):
        if hasattr(self, "btn_play"):
            self.btn_play.configure(
                state="normal" if self.vid_path else "disabled",
                text="Stop Video" if self.vid_playing else "Putar Video",
            )

    def remove_image(self):
        if not (self.img_path or self.vid_path):
            return
        if messagebox.askyesno("Konfirmasi", "Hapus foto/video dari tampilan?",
                               parent=self.root):
            self.stop_video()
            self.img_path = ""
            self.vid_path = ""
            self.img_tk = None
            self.show_image()
            self.save()
            self.update_media_buttons()

    def show_image(self):
        if not hasattr(self, "cv_img") or self.vid_playing:
            return
        self.cv_img.delete("all")
        if not self.img_path or not os.path.exists(self.img_path):
            self.cv_img.create_text(
                IMG_W // 2, IMG_H // 2,
                text="Belum ada foto / video",
                fill="#64748b", font=self.fs(9),
            )
            return
        try:
            if HAS_PIL:
                image = Image.open(self.img_path).convert("RGB")
                ratio = min((IMG_W - 4) / image.width, (IMG_H - 4) / image.height)
                image = image.resize(
                    (max(1, int(image.width * ratio)), max(1, int(image.height * ratio))),
                    Image.LANCZOS,
                )
                self.img_tk = ImageTk.PhotoImage(image)
            else:
                self.img_tk = tk.PhotoImage(file=self.img_path)
            self.cv_img.create_image(IMG_W // 2, IMG_H // 2, image=self.img_tk,
                                     anchor="center")
        except Exception as exc:
            core.log.info("Gagal memuat gambar: %s", exc)
            self.cv_img.create_text(IMG_W // 2, IMG_H // 2, text="Gagal memuat file",
                                    fill="#f87171", font=self.fs(9))

    def toggle_video(self):
        if self.vid_playing:
            self.stop_video()
            self.show_image()
        else:
            self.play_video()
        self.update_media_buttons()

    def stop_video(self):
        self.vid_playing = False
        if self.vid_after_id:
            try:
                self.root.after_cancel(self.vid_after_id)
            except Exception:
                pass
            self.vid_after_id = None
        if self.vid_cap:
            try:
                self.vid_cap.release()
            except Exception:
                pass
            self.vid_cap = None
        if hasattr(self, "btn_play"):
            self.btn_play.configure(text="Putar Video")

    def play_video(self):
        if not self.vid_path or not HAS_CV2 or not HAS_PIL:
            return
        self.vid_cap = cv2.VideoCapture(self.vid_path)
        if not self.vid_cap.isOpened():
            self.vid_cap = None
            return
        self.vid_playing = True
        self.btn_play.configure(text="Stop Video")
        self._video_frame()

    def _video_frame(self):
        if not self.vid_playing or not self.vid_cap:
            return
        ok, frame = self.vid_cap.read()
        if not ok:
            self.vid_cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ok, frame = self.vid_cap.read()
            if not ok:
                self.stop_video()
                return
        try:
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            height, width = frame.shape[:2]
            ratio = min((IMG_W - 4) / width, (IMG_H - 4) / height)
            frame = cv2.resize(
                frame,
                (max(1, int(width * ratio)), max(1, int(height * ratio))),
                interpolation=cv2.INTER_LINEAR,
            )
            self.img_tk = ImageTk.PhotoImage(Image.fromarray(frame))
            self.cv_img.delete("all")
            self.cv_img.create_image(IMG_W // 2, IMG_H // 2, image=self.img_tk,
                                     anchor="center")
        except Exception:
            self.stop_video()
            return
        fps = self.vid_cap.get(cv2.CAP_PROP_FPS)
        delay = int(1000 / fps) if fps and fps > 0 else 33
        self.vid_after_id = self.root.after(max(15, delay), self._video_frame)

    # ------------------------------------------------------------------
    # Rekap offline
    # ------------------------------------------------------------------
    def show_recap(self):
        existing = getattr(self, "recap_dialog", None)
        if existing is not None and existing.winfo_exists():
            existing.lift()
            existing.focus_force()
            self.populate_recap()
            return
        t = self.theme()
        dialog = self.make_dialog("Rekap Data Offline", 1180, 680)
        dialog.configure(bg=t["bg"])

        header = tk.Frame(dialog, bg=t["bg"])
        header.pack(fill="x", padx=16, pady=(14, 8))
        tk.Label(header, text="Rekap Gangguan & Offline",
                 font=self.fs(14, "bold"), bg=t["bg"], fg=t["primary"]).pack(side="left")
        self.lbl_recap_info = tk.Label(header, text="",
                                       font=self.fs(9), bg=t["bg"], fg=t["muted"])
        self.lbl_recap_info.pack(side="left", padx=14)

        filters = tk.Frame(dialog, bg=t["bg"])
        filters.pack(fill="x", padx=16, pady=(0, 8))
        tk.Label(filters, text="Tanggal:", font=self.fs(9), bg=t["bg"],
                 fg=t["muted"]).pack(side="left")
        self.recap_date_var = tk.StringVar(value="Semua Tanggal")
        self.cmb_recap_date = ttk.Combobox(filters, textvariable=self.recap_date_var,
                                           state="readonly", width=15)
        self.cmb_recap_date.pack(side="left", padx=(4, 12))

        tk.Label(filters, text="Group:", font=self.fs(9), bg=t["bg"],
                 fg=t["muted"]).pack(side="left")
        self.recap_group_var = tk.StringVar(value="Semua Group")
        self.cmb_recap_group = ttk.Combobox(filters, textvariable=self.recap_group_var,
                                            state="readonly", width=18)
        self.cmb_recap_group.pack(side="left", padx=(4, 12))

        tk.Label(filters, text="Cari:", font=self.fs(9), bg=t["bg"],
                 fg=t["muted"]).pack(side="left")
        self.recap_search_var = tk.StringVar(value="")
        entry = tk.Entry(filters, textvariable=self.recap_search_var, width=22,
                         font=self.fs(9), bg=t["entry_bg"], fg=t["entry_fg"],
                         insertbackground=t["entry_fg"], relief="flat",
                         highlightthickness=1, highlightbackground=t["border"])
        entry.pack(side="left", padx=(4, 12), ipady=3)
        self.recap_search_var.trace_add("write", lambda *_: self.populate_recap())

        self.make_button(filters, "Muat Ulang", self.populate_recap).pack(side="left")
        self.make_button(filters, "Unduh PDF", lambda: self.export_recap("pdf"),
                         "primary").pack(side="right", padx=3)
        self.make_button(filters, "Unduh CSV", lambda: self.export_recap("csv")).pack(
            side="right", padx=3)
        self.make_button(filters, "Buka Log", self.open_log_file).pack(side="right", padx=3)

        container = tk.Frame(dialog, bg=t["bg"])
        container.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        container.grid_columnconfigure(0, weight=1)
        container.grid_rowconfigure(0, weight=1)

        left = tk.Frame(container, bg=t["surface"], highlightthickness=1,
                        highlightbackground=t["border"])
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        columns = ("date", "time", "name", "ip", "group", "duration", "note")
        self.tv_log = ttk.Treeview(left, columns=columns, show="headings",
                                   selectmode="browse")
        headings = [
            ("date", "Tanggal", 88, "center"),
            ("time", "Pulih", 90, "center"),
            ("name", "Nama Perangkat", 155, "w"),
            ("ip", "IP Address", 120, "center"),
            ("group", "Group", 100, "center"),
            ("duration", "Lama Offline", 100, "center"),
            ("note", "Keterangan", 200, "w"),
        ]
        for cid, label, width, anchor in headings:
            self.tv_log.heading(cid, text=label)
            self.tv_log.column(cid, width=width, anchor=anchor, stretch=(cid == "note"))
        scroll = ttk.Scrollbar(left, orient="vertical", command=self.tv_log.yview)
        self.tv_log.configure(yscrollcommand=scroll.set)
        self.tv_log.pack(side="left", fill="both", expand=True)
        scroll.pack(side="left", fill="y")
        self.tv_log.tag_configure("live", background=t["danger_soft"],
                                  foreground=t["danger"],
                                  font=self.fs(9, "bold"))
        self.tv_log.tag_configure("even", background=t["tree_bg"], foreground=t["tree_fg"])
        self.tv_log.tag_configure("odd", background=t["tree_alt"], foreground=t["tree_fg"])

        right = tk.Frame(container, bg=t["surface"], width=300,
                         highlightthickness=1, highlightbackground=t["border"])
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_propagate(False)
        tk.Label(right, text="HOST SEDANG OFFLINE",
                 font=self.fs(9, "bold"), bg=t["surface"],
                 fg=t["danger"]).pack(anchor="w", padx=12, pady=(12, 2))
        self.lbl_live_count = tk.Label(right, text="-", font=self.fs(8),
                                       bg=t["surface"], fg=t["muted"])
        self.lbl_live_count.pack(anchor="w", padx=12, pady=(0, 6))
        self.txt_detail = tk.Text(right, bg=t["tree_bg"], fg=t["tree_fg"],
                                  font=self.fs(9, family="Consolas"),
                                  relief="flat", wrap="word",
                                  highlightthickness=1,
                                  highlightbackground=t["border"])
        self.txt_detail.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.txt_detail.configure(state="disabled")

        self.recap_dialog = dialog
        self.recap_date_var.trace_add("write", lambda *_: self.populate_recap())
        self.recap_group_var.trace_add("write", lambda *_: self.populate_recap())
        self.refresh_recap_filters()
        self.populate_recap()
        self.recap_auto_job = self.root.after(2000, self.auto_refresh_recap)
        dialog.bind("<Destroy>", lambda event: self.on_recap_destroy(event))

    def on_recap_destroy(self, event):
        if event.widget is getattr(self, "recap_dialog", None):
            job = getattr(self, "recap_auto_job", None)
            if job:
                try:
                    self.root.after_cancel(job)
                except Exception:
                    pass
            self.recap_dialog = None

    def auto_refresh_recap(self):
        dialog = getattr(self, "recap_dialog", None)
        if not dialog or not dialog.winfo_exists():
            return
        self.populate_recap()
        self.recap_auto_job = self.root.after(3000, self.auto_refresh_recap)

    def refresh_recap_filters(self):
        dates = sorted({log.get("date", "") for log in self.offline_log
                        if log.get("date")}, reverse=True)
        today = datetime.now().strftime("%d/%m/%Y")
        if today not in dates:
            dates.insert(0, today)
        self.cmb_recap_date["values"] = ["Semua Tanggal"] + dates
        groups = sorted({(log.get("group") or "-") for log in self.offline_log}
                        | {(h.get("group") or "-") for h in self.hosts})
        self.cmb_recap_group["values"] = ["Semua Group"] + groups

    def recap_rows(self):
        """Kembalikan baris rekap sesuai filter (dipakai tabel & ekspor)."""
        selected_date = self.recap_date_var.get()
        selected_group = self.recap_group_var.get()
        query = self.recap_search_var.get().strip().lower()
        today = datetime.now().strftime("%d/%m/%Y")
        rows = []
        for host in self.hosts:
            ip = host["ip"]
            if self.status.get(ip, {}).get("up") is not False:
                continue
            if selected_date not in ("Semua Tanggal", today):
                continue
            if selected_group != "Semua Group" and (host.get("group") or "-") != selected_group:
                continue
            values = (
                today,
                "[SEDANG OFFLINE]",
                host.get("name", ip),
                ip,
                host.get("group", "") or "-",
                self.state.fmt_down(ip),
                host.get("ket_manual", "") or "Host tidak merespon",
            )
            if query and query not in " ".join(str(v) for v in values).lower():
                continue
            rows.append({"values": values, "live": True})
        for entry in reversed(self.offline_log):
            if selected_date != "Semua Tanggal" and entry.get("date") != selected_date:
                continue
            if selected_group != "Semua Group" and (entry.get("group") or "-") != selected_group:
                continue
            values = (
                entry.get("date", ""),
                entry.get("time", ""),
                entry.get("name", ""),
                entry.get("ip", ""),
                entry.get("group", "-") or "-",
                entry.get("duration", "-"),
                entry.get("note", "") or "-",
            )
            if query and query not in " ".join(str(v) for v in values).lower():
                continue
            rows.append({"values": values, "live": False})
        return rows

    def populate_recap(self):
        if not hasattr(self, "tv_log") or not self.tv_log.winfo_exists():
            return
        rows = self.recap_rows()
        self.tv_log.delete(*self.tv_log.get_children())
        for index, row in enumerate(rows):
            tags = ("live",) if row["live"] else ("even" if index % 2 == 0 else "odd",)
            self.tv_log.insert("", "end", values=row["values"], tags=tags)
        total = len(rows)
        live = sum(1 for row in rows if row["live"])
        self.lbl_recap_info.configure(
            text=f"{total} catatan • {live} sedang offline"
        )
        self.lbl_live_count.configure(
            text=f"{live} perangkat terputus saat ini"
        )
        detail = []
        for host in self.hosts:
            ip = host["ip"]
            if self.status.get(ip, {}).get("up") is not False:
                continue
            if self.recap_group_var.get() != "Semua Group" and \
                    (host.get("group") or "-") != self.recap_group_var.get():
                continue
            detail.append(host)
        self.txt_detail.configure(state="normal")
        self.txt_detail.delete("1.0", "end")
        if not detail:
            self.txt_detail.insert("end", "Tidak ada host offline\npada group ini.")
        else:
            self.txt_detail.insert("end", f"Total Down: {len(detail)} perangkat\n")
            self.txt_detail.insert("end", "=" * 30 + "\n\n")
            for index, host in enumerate(detail, 1):
                ip = host["ip"]
                self.txt_detail.insert("end", f"{index}. {host.get('name', ip)}\n")
                self.txt_detail.insert("end", f"   IP      : {ip}\n")
                self.txt_detail.insert("end", f"   Group   : {host.get('group', '-') or '-'}\n")
                self.txt_detail.insert("end", f"   Durasi  : {self.state.fmt_down(ip)}\n")
                self.txt_detail.insert(
                    "end", f"   Catatan : {host.get('ket_manual', '') or 'Host tidak merespon'}\n"
                )
                self.txt_detail.insert("end", "-" * 30 + "\n")
        self.txt_detail.configure(state="disabled")

    def export_recap(self, kind):
        rows = self.recap_rows()
        if not rows:
            messagebox.showinfo("Ekspor", "Tidak ada data sesuai filter.",
                                parent=self.root)
            return
        headers = ["Tanggal", "Waktu Pulih", "Nama Perangkat", "IP Address",
                   "Group", "Lama Offline", "Keterangan"]
        data = [list(row["values"]) for row in rows]
        timestamp = datetime.now().strftime("%Y%m%d_%H%M")
        if kind == "csv":
            path = filedialog.asksaveasfilename(
                defaultextension=".csv",
                initialfile=f"rekap_offline_{timestamp}.csv",
                filetypes=[("CSV", "*.csv")],
                title="Simpan Rekap Offline",
                parent=self.root,
            )
            if not path:
                return
            try:
                write_csv(path, headers, data)
                self.set_status(f"Rekap CSV disimpan: {os.path.basename(path)}")
                if messagebox.askyesno("Ekspor Berhasil", "Buka file sekarang?",
                                       parent=self.root):
                    open_path(path)
            except Exception as exc:
                messagebox.showerror("Ekspor Gagal", str(exc), parent=self.root)
            return

        if not HAS_REPORTLAB:
            messagebox.showerror(
                "Modul Tidak Ditemukan",
                "Ekspor PDF membutuhkan reportlab.\nJalankan: pip install reportlab",
                parent=self.root,
            )
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            initialfile=f"rekap_offline_{timestamp}.pdf",
            filetypes=[("PDF", "*.pdf")],
            title="Simpan Rekap Offline",
            parent=self.root,
        )
        if not path:
            return
        try:
            subtitle = (
                f"Dicetak {datetime.now():%d/%m/%Y %H:%M:%S} • {APP_AUTHOR} • "
                f"Filter: {self.recap_date_var.get()} / {self.recap_group_var.get()}"
            )
            write_pdf(
                path,
                f"LAPORAN REKAP OFFLINE - {APP_NAME}",
                subtitle,
                headers,
                data,
                col_widths=[58, 66, 95, 76, 58, 64, 105],
            )
            self.set_status(f"Rekap PDF disimpan: {os.path.basename(path)}")
            if messagebox.askyesno("Ekspor Berhasil", "Buka file sekarang?",
                                   parent=self.root):
                open_path(path)
        except Exception as exc:
            messagebox.showerror("Ekspor Gagal", str(exc), parent=self.root)

    def open_log_file(self):
        path = core.log_path()
        if os.path.exists(path):
            open_path(path)
        else:
            messagebox.showinfo("Log", "File log belum dibuat.", parent=self.root)

    # ------------------------------------------------------------------
    # Detail host & grafik latency
    # ------------------------------------------------------------------
    def show_host_detail(self, ip=None):
        ips = [ip] if ip else self.target_ips()
        if not ips:
            self.set_status("Pilih host terlebih dahulu.")
            return
        ip = ips[0]
        host = next((h for h in self.hosts if h["ip"] == ip), None)
        if not host:
            return
        t = self.theme()
        dialog = self.make_dialog(f"Detail Host - {host.get('name', ip)}", 720, 620)
        frame = self.dialog_frame(dialog)

        status = self.status.get(ip, {})
        up = status.get("up")
        status_text = "ONLINE" if up is True else ("OFFLINE" if up is False else "MEMERIKSA")
        status_color = t["success"] if up is True else (
            t["danger"] if up is False else t["muted"])

        header = tk.Frame(frame, bg=t["surface"])
        header.pack(fill="x", padx=16, pady=(14, 6))
        tk.Label(header, text=host.get("name", ip), font=self.fs(15, "bold"),
                 bg=t["surface"], fg=t["fg"]).pack(side="left")
        tk.Label(header, text=status_text, font=self.fs(10, "bold"),
                 bg=t["surface"], fg=status_color).pack(side="right")

        info = tk.Frame(frame, bg=t["surface"])
        info.pack(fill="x", padx=16, pady=(0, 8))
        details = [
            ("IP / Host", ip),
            ("Group", host.get("group", "") or "-"),
            ("Latency", f"{status.get('time', '-')} ms"),
            ("TTL", status.get("ttl", "-")),
            ("Uptime 24 jam", f"{self.state.uptime_percent(ip):.2f}%"),
            ("Durasi offline", self.state.fmt_down(ip) if up is False else "-"),
        ]
        for index, (label, value) in enumerate(details):
            box = tk.Frame(info, bg=t["surface_alt"], highlightthickness=1,
                           highlightbackground=t["border"])
            box.grid(row=index // 3, column=index % 3, sticky="nsew", padx=3, pady=3)
            info.grid_columnconfigure(index % 3, weight=1)
            tk.Label(box, text=label.upper(), font=self.fs(7, "bold"),
                     bg=t["surface_alt"], fg=t["muted"]).pack(anchor="w", padx=8, pady=(6, 0))
            tk.Label(box, text=value, font=self.fs(10, "bold"),
                     bg=t["surface_alt"], fg=t["fg"]).pack(anchor="w", padx=8, pady=(0, 6))

        graph_card = tk.Frame(frame, bg=t["surface_alt"], highlightthickness=1,
                              highlightbackground=t["border"])
        graph_card.pack(fill="both", expand=True, padx=16, pady=6)
        tk.Label(graph_card, text="RIWAYAT LATENCY (60 PEMERIKSAAN TERAKHIR)",
                 font=self.fs(8, "bold"), bg=t["surface_alt"],
                 fg=t["muted"]).pack(anchor="w", padx=10, pady=(8, 0))
        canvas = tk.Canvas(graph_card, height=180, bg=t["tree_bg"],
                           highlightthickness=0)
        canvas.pack(fill="both", expand=True, padx=10, pady=10)
        canvas.bind("<Configure>", lambda _e: self.draw_latency_graph(canvas, ip))

        self.lbl_detail_stats = tk.Label(
            frame, text="", font=self.fs(9), bg=t["surface"], fg=t["muted"]
        )
        self.lbl_detail_stats.pack(anchor="w", padx=16, pady=(0, 6))
        self.update_detail_stats(ip)

        if host.get("ket_manual"):
            note = tk.Frame(frame, bg=t["warning_soft"], highlightthickness=1,
                            highlightbackground=t["border"])
            note.pack(fill="x", padx=16, pady=(0, 8))
            tk.Label(note, text="Catatan: " + host["ket_manual"],
                     font=self.fs(9), bg=t["warning_soft"], fg=t["warning"],
                     wraplength=620, justify="left").pack(anchor="w", padx=10, pady=8)

        actions = tk.Frame(frame, bg=t["surface"])
        actions.pack(fill="x", padx=16, pady=(0, 14))
        self.make_button(actions, "Keterangan", lambda: self.edit_note(ip)).pack(side="left")
        self.make_button(actions, "Ping Sekarang", lambda: self.ping_single_host(ip)).pack(
            side="left", padx=6)
        self.make_button(actions, "Salin IP", lambda: self.copy_ip(ip)).pack(side="left")
        self.make_button(actions, "Tutup", dialog.destroy, "primary", width=12).pack(
            side="right")

        self.detail_dialog = dialog
        self.detail_ip = ip
        self.detail_canvas = canvas
        self.detail_job = self.root.after(1500, self.refresh_host_detail)
        dialog.bind("<Destroy>", lambda event: self.on_detail_destroy(event))

    def copy_ip(self, ip):
        self.root.clipboard_clear()
        self.root.clipboard_append(ip)
        self.set_status(f"IP {ip} disalin.")

    def on_detail_destroy(self, event):
        if event.widget is getattr(self, "detail_dialog", None):
            job = getattr(self, "detail_job", None)
            if job:
                try:
                    self.root.after_cancel(job)
                except Exception:
                    pass
            self.detail_dialog = None

    def refresh_host_detail(self):
        dialog = getattr(self, "detail_dialog", None)
        if not dialog or not dialog.winfo_exists():
            return
        ip = getattr(self, "detail_ip", None)
        if ip:
            self.draw_latency_graph(self.detail_canvas, ip)
            self.update_detail_stats(ip)
        self.detail_job = self.root.after(1500, self.refresh_host_detail)

    def update_detail_stats(self, ip):
        history = [value for _ts, value in self.state.history_snapshot(ip)]
        values = [value for value in history if isinstance(value, (int, float))]
        if values:
            avg = sum(values) / len(values)
            loss = (len(history) - len(values)) / len(history) * 100 if history else 0
            text = (
                f"Sampel: {len(history)}  •  Rata-rata: {avg:.1f} ms  •  "
                f"Min: {min(values):.0f} ms  •  Maks: {max(values):.0f} ms  •  "
                f"Packet loss: {loss:.0f}%"
            )
        else:
            text = "Belum ada data latency untuk host ini."
        try:
            if hasattr(self, "lbl_detail_stats") and self.lbl_detail_stats.winfo_exists():
                self.lbl_detail_stats.configure(text=text)
        except tk.TclError:
            pass

    def draw_latency_graph(self, canvas, ip):
        t = self.theme()
        canvas.delete("all")
        width = max(canvas.winfo_width(), 320)
        height = max(canvas.winfo_height(), 140)
        canvas.configure(bg=t["tree_bg"])
        pad_left, pad_right, pad_top, pad_bottom = 46, 14, 14, 26
        plot_w = max(10, width - pad_left - pad_right)
        plot_h = max(10, height - pad_top - pad_bottom)

        history = self.state.history_snapshot(ip)
        latencies = [value for _ts, value in history]
        valid = [value for value in latencies if isinstance(value, (int, float))]
        if not valid:
            canvas.create_text(width // 2, height // 2,
                               text="Menunggu data ping...",
                               fill=t["muted"], font=self.fs(9))
            return
        max_value = max(10.0, max(valid) * 1.15)
        # Garis grid dan label sumbu Y
        for index in range(5):
            y = pad_top + plot_h * index / 4
            value = max_value * (1 - index / 4)
            canvas.create_line(pad_left, y, width - pad_right, y,
                               fill=t["border"], dash=(2, 3))
            canvas.create_text(pad_left - 6, y, text=f"{value:.0f}",
                               anchor="e", fill=t["muted"], font=self.fs(7))
        canvas.create_text(pad_left - 6, pad_top - 6, text="ms",
                           anchor="e", fill=t["muted"], font=self.fs(7))

        count = max(1, len(latencies) - 1)
        step = plot_w / count
        points = []
        for index, value in enumerate(latencies):
            x = pad_left + index * step
            if isinstance(value, (int, float)):
                y = pad_top + plot_h - (value / max_value) * plot_h
                points.append((x, y))
            else:
                points.append((x, None))

        # Area di bawah garis
        drawable = [(x, y) for x, y in points if y is not None]
        if len(drawable) >= 2:
            area = [(drawable[0][0], pad_top + plot_h)]
            area += drawable
            area.append((drawable[-1][0], pad_top + plot_h))
            canvas.create_polygon(
                *[coord for point in area for coord in point],
                fill=t["select_bg"], outline="",
            )
            for start, end in zip(drawable, drawable[1:]):
                canvas.create_line(start[0], start[1], end[0], end[1],
                                   fill=t["primary"], width=2)
        for x, y in drawable:
            canvas.create_oval(x - 2, y - 2, x + 2, y + 2,
                               fill=t["primary"], outline="")
        # Titik packet loss
        for index, (x, y) in enumerate(points):
            if y is None:
                base = pad_top + plot_h
                canvas.create_line(x, base - 8, x, base, fill=t["danger"], width=2)
        canvas.create_text(
            pad_left, height - 10,
            text=f"-{(len(latencies) - 1) * max(1, int(self.delay.get()))} dtk",
            anchor="w", fill=t["muted"], font=self.fs(7),
        )
        canvas.create_text(width - pad_right, height - 10, text="sekarang",
                           anchor="e", fill=t["muted"], font=self.fs(7))

    # ------------------------------------------------------------------
    # Pengaturan
    # ------------------------------------------------------------------
    def settings(self):
        t = self.theme()
        dialog = self.make_dialog("Pengaturan", 620, 680)
        frame = self.dialog_frame(dialog)
        tk.Label(frame, text="Pengaturan Aplikasi",
                 font=self.fs(14, "bold"), bg=t["surface"], fg=t["primary"]).pack(
            anchor="w", padx=18, pady=(16, 2))
        tk.Label(frame, text="Perubahan disimpan otomatis saat Anda menekan Simpan.",
                 font=self.fs(8), bg=t["surface"], fg=t["muted"]).pack(
            anchor="w", padx=18, pady=(0, 8))

        body = tk.Frame(frame, bg=t["surface"])
        body.pack(fill="both", expand=True, padx=18)
        body.grid_columnconfigure(1, weight=1)

        def section(row, text):
            tk.Label(body, text=text.upper(), font=self.fs(8, "bold"),
                     bg=t["surface"], fg=t["primary"]).grid(
                row=row, column=0, columnspan=3, sticky="w", pady=(12, 4))

        def label(row, text):
            tk.Label(body, text=text, font=self.fs(9), bg=t["surface"],
                     fg=t["fg"]).grid(row=row, column=0, sticky="w", pady=5)

        def spin(row, variable, start, end, step=1, suffix=""):
            box = tk.Frame(body, bg=t["surface"])
            box.grid(row=row, column=1, columnspan=2, sticky="w")
            widget = tk.Spinbox(
                box, from_=start, to=end, increment=step,
                textvariable=variable, width=8, font=self.fs(9),
                bg=t["entry_bg"], fg=t["entry_fg"],
                buttonbackground=t["btn_bg"], relief="flat",
                highlightthickness=1, highlightbackground=t["border"],
            )
            widget.pack(side="left")
            if suffix:
                tk.Label(box, text=suffix, font=self.fs(8), bg=t["surface"],
                         fg=t["muted"]).pack(side="left", padx=6)
            return widget

        row = 0
        section(row, "Monitoring")
        row += 1
        label(row, "Interval ping")
        spin(row, self.delay, 1, 60, suffix="detik")
        row += 1
        label(row, "Timeout ping")
        spin(row, self.ping_timeout, 300, 5000, 100, "milidetik")
        row += 1
        label(row, "Percobaan ulang saat DOWN")
        spin(row, self.ping_retries, 1, 4, suffix="kali")
        row += 1
        label(row, "Maksimum log offline")
        spin(row, self.max_log, 100, 10000, 100, "entri")

        row += 1
        section(row, "Alarm & Notifikasi")
        row += 1
        label(row, "Alarm saat host DOWN")
        tk.Checkbutton(body, text="Aktif", variable=self.alarm_on,
                       font=self.fs(9), bg=t["surface"], fg=t["fg"],
                       selectcolor=t["primary"], activebackground=t["surface"],
                       activeforeground=t["fg"]).grid(row=row, column=1, sticky="w")
        row += 1
        label(row, "Jenis alarm")
        alarm_box = tk.Frame(body, bg=t["surface"])
        alarm_box.grid(row=row, column=1, columnspan=2, sticky="w")
        for value, text in (("keduanya", "Suara + Beep"),
                            ("suara", "Suara saja"),
                            ("beep", "Beep saja"),
                            ("diam", "Diam")):
            tk.Radiobutton(alarm_box, text=text, value=value,
                           variable=self.alarm_sound, font=self.fs(9),
                           bg=t["surface"], fg=t["fg"],
                           selectcolor=t["primary"],
                           activebackground=t["surface"],
                           activeforeground=t["fg"]).pack(side="left", padx=(0, 8))
        row += 1
        label(row, "Durasi beep")
        spin(row, self.alarm_dur, 1, 30, suffix="detik")
        row += 1
        label(row, "Notifikasi host pulih")
        tk.Checkbutton(body, text="Tampilkan toast saat host kembali online",
                       variable=self.notify_recovery, font=self.fs(9),
                       bg=t["surface"], fg=t["fg"], selectcolor=t["primary"],
                       activebackground=t["surface"],
                       activeforeground=t["fg"]).grid(row=row, column=1,
                                                     columnspan=2, sticky="w")

        row += 1
        section(row, "Data Cuaca & Jadwal Sholat")
        row += 1
        label(row, "Kota cuaca")
        self.entry_weather_city = self.setting_entry(body, row, self.weather_city)
        row += 1
        label(row, "Kota jadwal sholat")
        self.entry_prayer_city = self.setting_entry(body, row, self.prayer_city)
        row += 1
        label(row, "Negara")
        self.entry_prayer_country = self.setting_entry(body, row, self.prayer_country)
        row += 1
        label(row, "Metode hisab")
        method_names = [name for name, _value in PRAYER_METHODS]
        self.cmb_method = ttk.Combobox(body, state="readonly", values=method_names,
                                       width=30)
        current_method = next((name for name, value in PRAYER_METHODS
                               if value == int(self.prayer_method.get())), method_names[0])
        self.cmb_method.set(current_method)
        self.cmb_method.grid(row=row, column=1, columnspan=2, sticky="w", pady=4)

        row += 1
        section(row, "Tampilan")
        row += 1
        label(row, "Tema")
        theme_box = tk.Frame(body, bg=t["surface"])
        theme_box.grid(row=row, column=1, columnspan=2, sticky="w")
        for value, text in ((False, "Terang"), (True, "Gelap")):
            tk.Radiobutton(theme_box, text=text, value=value,
                           variable=self.dark_mode,
                           command=self.apply_theme, font=self.fs(9),
                           bg=t["surface"], fg=t["fg"],
                           selectcolor=t["primary"],
                           activebackground=t["surface"],
                           activeforeground=t["fg"]).pack(side="left", padx=(0, 8))
        row += 1
        label(row, "Skala font")
        scale = tk.Scale(
            body, from_=0.85, to=1.3, resolution=0.05,
            orient="horizontal", variable=self.font_scale, length=220,
            showvalue=True, font=self.fs(8), bg=t["surface"], fg=t["fg"],
            troughcolor=t["entry_bg"], highlightthickness=0,
            activebackground=t["primary"],
        )
        scale.grid(row=row, column=1, columnspan=2, sticky="w")
        row += 1
        label(row, "Tinggi baris tabel")
        spin(row, self.row_height, 22, 44, suffix="piksel")
        row += 1
        label(row, "Selalu di atas")
        tk.Checkbutton(body, text="Jendela tetap di atas aplikasi lain",
                       variable=self.always_on_top, font=self.fs(9),
                       bg=t["surface"], fg=t["fg"], selectcolor=t["primary"],
                       activebackground=t["surface"],
                       activeforeground=t["fg"]).grid(row=row, column=1,
                                                     columnspan=2, sticky="w")

        actions = tk.Frame(frame, bg=t["surface"])
        actions.pack(fill="x", padx=18, pady=14)
        self.make_button(actions, "Backup", self.backup_data).pack(side="left")
        self.make_button(actions, "Restore", self.restore_data).pack(side="left", padx=6)
        self.make_button(actions, "Reset Default", self.reset_defaults,
                         "danger").pack(side="left", padx=6)
        self.make_button(actions, "Simpan", lambda: save_settings(),
                         "primary", width=12).pack(side="right")
        self.make_button(actions, "Batal", dialog.destroy, width=10).pack(
            side="right", padx=6)

        def save_settings():
            self.prayer_method.set(dict(PRAYER_METHODS).get(
                self.cmb_method.get(), self.prayer_method.get()))
            self.root.attributes("-topmost", bool(self.always_on_top.get()))
            self.sync_runtime_config()
            self.apply_theme()
            self.save()
            self.refresh_rows()
            self.set_status("Pengaturan disimpan.")
            threading.Thread(target=self.refresh_api_data, daemon=True).start()
            dialog.destroy()

    def setting_entry(self, parent, row, variable):
        t = self.theme()
        entry = tk.Entry(parent, textvariable=variable, font=self.fs(9), width=28,
                         bg=t["entry_bg"], fg=t["entry_fg"],
                         insertbackground=t["entry_fg"], relief="flat",
                         highlightthickness=1, highlightbackground=t["border"])
        entry.grid(row=row, column=1, columnspan=2, sticky="w", pady=4, ipady=3)
        return entry

    def backup_data(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".json",
            initialfile=f"backup_monitoring_{datetime.now():%Y%m%d_%H%M}.json",
            filetypes=[("JSON", "*.json")],
            title="Simpan Backup",
            parent=self.root,
        )
        if not path:
            return
        try:
            atomic_write_text(path, self.dump())
            messagebox.showinfo("Backup Berhasil", f"Data disimpan ke:\n{path}",
                                parent=self.root)
        except Exception as exc:
            messagebox.showerror("Backup Gagal", str(exc), parent=self.root)

    def restore_data(self):
        path = filedialog.askopenfilename(
            filetypes=[("JSON", "*.json")],
            title="Pilih File Backup",
            parent=self.root,
        )
        if not path:
            return
        if not messagebox.askyesno(
            "Konfirmasi Restore",
            "Data saat ini akan ditimpa oleh isi backup.\nLanjutkan?",
            parent=self.root,
        ):
            return
        try:
            with open(path, "r", encoding="utf-8-sig") as handle:
                self.load_from(handle.read())
            self.save()
            self.root.attributes("-topmost", bool(self.always_on_top.get()))
            self.apply_theme()
            self.refresh_rows()
            self.update_group_combo()
            self.update_doa_ui()
            self.show_image()
            self.update_media_buttons()
            messagebox.showinfo("Restore Berhasil", "Data berhasil dipulihkan.",
                                parent=self.root)
        except Exception as exc:
            messagebox.showerror("Restore Gagal", f"File tidak valid:\n{exc}",
                                 parent=self.root)

    def reset_defaults(self):
        if not messagebox.askyesno(
            "Reset Pengaturan",
            "Kembalikan pengaturan tampilan, alarm, dan API ke nilai awal?\n"
            "Daftar host tidak dihapus.",
            parent=self.root,
        ):
            return
        self.delay.set(3)
        self.ping_timeout.set(1500)
        self.ping_retries.set(1)
        self.alarm_on.set(True)
        self.alarm_dur.set(3)
        self.alarm_sound.set("keduanya")
        self.notify_recovery.set(True)
        self.dark_mode.set(False)
        self.font_scale.set(1.0)
        self.row_height.set(26)
        self.weather_city.set("Jakarta")
        self.prayer_city.set("Jakarta")
        self.prayer_country.set("Indonesia")
        self.prayer_method.set(20)
        self.max_log.set(2000)
        self.always_on_top.set(False)
        self.root.attributes("-topmost", False)
        self.sync_runtime_config()
        self.apply_theme()
        self.save()
        self.set_status("Pengaturan dikembalikan ke nilai awal.")

    # ------------------------------------------------------------------
    # Tentang
    # ------------------------------------------------------------------
    def about(self):
        t = self.theme()
        dialog = self.make_dialog(f"Tentang {APP_NAME}", 560, 560)
        frame = self.dialog_frame(dialog)
        tk.Label(frame, text=APP_NAME.upper(), font=self.fs(18, "bold"),
                 bg=t["surface"], fg=t["primary"]).pack(pady=(20, 2))
        tk.Label(frame, text=f"Versi {APP_VERSION} • {APP_AUTHOR}",
                 font=self.fs(9), bg=t["surface"], fg=t["muted"]).pack()
        tk.Label(frame,
                 text="Monitoring host/jaringan real-time dengan alarm, "
                      "rekap offline, dan laporan siap cetak.",
                 font=self.fs(9), bg=t["surface"], fg=t["fg"],
                 wraplength=460, justify="center").pack(pady=(10, 12))

        info = (
            "FITUR UTAMA\n"
            "• Monitoring UP/DOWN, latency, TTL, dan uptime 24 jam\n"
            "• Alarm suara & beep, toast notification, dan notifikasi pemulihan\n"
            "• Rekap gangguan harian dengan filter tanggal, group, dan pencarian\n"
            "• Ekspor laporan PDF/CSV, impor/ekspor daftar host\n"
            "• Grafik latency dan statistik packet loss per host\n"
            "• Akses cepat RDP, folder jaringan, dan web perangkat\n"
            "• Cuaca, jadwal sholat, doa harian, foto/video, dan teks berjalan\n"
            "• Tema terang/gelap, backup & restore konfigurasi\n\n"
            "PINTASAN KEYBOARD\n"
            "F5: periksa sekarang  •  Ctrl+F: cari  •  Ctrl+N: tambah host\n"
            "Ctrl+E: edit  •  Ctrl+R: rekap  •  Ctrl+S: simpan  •  Del: hapus\n\n"
            "KONTAK & DUKUNGAN\n"
            "WhatsApp / Gopay / OVO: 0898 33 78 733"
        )
        tk.Label(frame, text=info, justify="left", font=self.fs(9),
                 bg=t["surface"], fg=t["fg"]).pack(padx=24, anchor="w")
        self.make_button(frame, "Tutup", dialog.destroy, "primary", width=12).pack(
            pady=16)

    # ------------------------------------------------------------------
    # Persistensi konfigurasi
    # ------------------------------------------------------------------
    def dump(self):
        try:
            self.state.sync_to_hosts(self.hosts)
        except Exception:
            core.log.exception("Sinkronisasi timer gagal")
        data = {
            "version": APP_VERSION,
            "hosts": self.hosts,
            "delay": self.delay.get(),
            "ping_timeout": self.ping_timeout.get(),
            "ping_retries": self.ping_retries.get(),
            "max_log": self.max_log.get(),
            "alarm": self.alarm_on.get(),
            "adur": self.alarm_dur.get(),
            "alarm_sound": self.alarm_sound.get(),
            "notify_recovery": self.notify_recovery.get(),
            "cols": {key: var.get() for key, var in self.col_show.items()},
            "gfilter": self.group_filter.get(),
            "show": self.show_mode.get(),
            "dark": self.dark_mode.get(),
            "always_on_top": self.always_on_top.get(),
            "font_scale": self.font_scale.get(),
            "row_height": self.row_height.get(),
            "weather_city": self.weather_city.get(),
            "prayer_city": self.prayer_city.get(),
            "prayer_country": self.prayer_country.get(),
            "prayer_method": self.prayer_method.get(),
            "imgpath": self.img_path,
            "vidpath": self.vid_path,
            "imgcaption": self.img_caption,
            "offline_log": self.offline_log,
            "doa_judul": self.doa_judul,
            "doa_arab": self.doa_arab,
            "doa_latin": self.doa_latin,
            "doa_indo": self.doa_indo,
        }
        return json.dumps(data, ensure_ascii=False, indent=2)

    def load_from(self, text):
        data = json.loads(text)
        if not isinstance(data, dict):
            raise ValueError("Format backup tidak dikenali")
        self.state.status.clear()
        self.state.history.clear()
        self.state.events.clear()
        hosts = data.get("hosts", [])
        if not isinstance(hosts, list):
            hosts = []
        # Normalisasi dan buang data tidak valid
        self.hosts = []
        seen = set()
        for item in hosts:
            if not isinstance(item, dict):
                continue
            ip = str(item.get("ip", "")).strip()
            if not ip or ip.lower() in seen:
                continue
            seen.add(ip.lower())
            item["ip"] = ip
            item["name"] = str(item.get("name") or ip)
            item["group"] = str(item.get("group") or "")
            self.hosts.append(item)

        self.delay.set(to_int(data.get("delay", 3), 3, 1, 3600))
        self.ping_timeout.set(to_int(data.get("ping_timeout", 1500), 1500, 300, 10000))
        self.ping_retries.set(to_int(data.get("ping_retries", 1), 1, 1, 5))
        self.max_log.set(to_int(data.get("max_log", 2000), 2000, 100, 50000))
        self.alarm_on.set(bool(data.get("alarm", True)))
        self.alarm_dur.set(to_int(data.get("adur", 3), 3, 1, 60))
        alarm_sound = data.get("alarm_sound", "keduanya")
        if alarm_sound not in ("keduanya", "suara", "beep", "diam"):
            alarm_sound = "keduanya"
        self.alarm_sound.set(alarm_sound)
        self.notify_recovery.set(bool(data.get("notify_recovery", True)))
        show_mode = data.get("show", "all")
        self.show_mode.set(show_mode if show_mode in ("all", "up", "down") else "all")
        self.dark_mode.set(bool(data.get("dark", False)))
        self.always_on_top.set(bool(data.get("always_on_top", False)))
        try:
            self.font_scale.set(float(data.get("font_scale", 1.0) or 1.0))
        except (TypeError, ValueError):
            self.font_scale.set(1.0)
        self.row_height.set(to_int(data.get("row_height", 26), 26, 20, 48))
        self.weather_city.set(str(data.get("weather_city", "Jakarta") or "Jakarta"))
        self.prayer_city.set(str(data.get("prayer_city", "Jakarta") or "Jakarta"))
        self.prayer_country.set(str(data.get("prayer_country", "Indonesia") or "Indonesia"))
        self.prayer_method.set(to_int(data.get("prayer_method", 20), 20, 0, 99))

        saved_cols = data.get("cols", {})
        if not isinstance(saved_cols, dict):
            saved_cols = {}
        for key, var in self.col_show.items():
            if key in saved_cols:
                var.set(bool(saved_cols[key]))
        self.group_filter.set(data.get("gfilter", "") or "")
        self.img_path = data.get("imgpath", "") or ""
        self.vid_path = data.get("vidpath", "") or ""
        self.img_caption = data.get("imgcaption", "") or ""

        offline = data.get("offline_log", [])
        if not isinstance(offline, list):
            offline = []
        self.offline_log = core.normalize_offline_log(offline)
        self.state.offline_log = self.offline_log
        # Alias state harus selalu menunjuk ke objek milik MonitorState.
        self.status = self.state.status
        self.down_since = self.state.down_since
        self.down_accum = self.state.down_accum
        self.down_paused = self.state.down_paused
        self.doa_judul = data.get("doa_judul", "") or DOA_DEFAULT["judul"]
        self.doa_arab = data.get("doa_arab", "") or DOA_DEFAULT["arab"]
        self.doa_latin = data.get("doa_latin", "") or DOA_DEFAULT["latin"]
        self.doa_indo = data.get("doa_indo", "") or DOA_DEFAULT["indo"]

        self.state.sync_from_hosts(self.hosts)
        if hasattr(self, "btn_play"):
            self.update_media_buttons()
        if hasattr(self, "tv"):
            self.apply_columns()
            self.update_group_combo()
        self.sync_runtime_config()

    def save(self, show_message=False):
        try:
            self.sync_runtime_config()
            atomic_write_text(self.cfg_path_used, self.dump())
            self._last_save = time.time()
            self._dirty = False
            if show_message:
                self.set_status(f"Konfigurasi disimpan ke {self.cfg_path_used}")
            return True
        except Exception as exc:
            core.log.exception("Gagal menyimpan konfigurasi")
            if show_message:
                messagebox.showerror("Simpan Gagal", str(exc), parent=self.root)
            return False

    def load(self):
        try:
            if os.path.exists(self.cfg_path_used):
                with open(self.cfg_path_used, "r", encoding="utf-8-sig") as handle:
                    self.load_from(handle.read())
        except Exception:
            core.log.exception("Gagal memuat konfigurasi")

    def quit(self):
        if self._closing:
            return
        self._closing = True
        self.running = False
        try:
            self.stop_video()
        except Exception:
            pass
        self.save()
        for toast in list(getattr(self, "_toasts", [])):
            try:
                toast.destroy()
            except Exception:
                pass
        try:
            self.root.destroy()
        except Exception:
            pass


def main():
    core.setup_logging()
    core.log.info("Memulai %s v%s", APP_NAME, APP_VERSION)
    root = tk.Tk()
    app = App(root)
    try:
        root.mainloop()
    except KeyboardInterrupt:
        app.quit()


if __name__ == "__main__":
    main()
