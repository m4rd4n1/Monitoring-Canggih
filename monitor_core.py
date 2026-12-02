# -*- coding: utf-8 -*-
"""Monitoring Canggih - modul inti (tanpa dependensi GUI).

Berisi logika monitoring, parsing ping lintas-platform, persistensi konfigurasi,
pengambilan data cuaca/jadwal sholat, serta helper ekspor laporan.
Dipisahkan dari lapisan Tkinter agar mudah diuji dan dirawat.
"""
from __future__ import annotations

import json
import logging
import os
import re
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
from collections import deque
from datetime import datetime
from logging.handlers import RotatingFileHandler

APP_NAME = "Monitoring Canggih"
APP_VERSION = "5.0"
APP_AUTHOR = "By. Entong Betawi"
CONFIG_FILENAME = "monitoring_canggih.json"
LOG_FILENAME = "monitoring_canggih.log"

IS_WINDOWS = sys.platform.startswith("win")
IS_MACOS = sys.platform == "darwin"
CREATE_NO_WINDOW = 0x08000000 if IS_WINDOWS else 0

try:  # winsound hanya tersedia di Windows
    import winsound  # type: ignore
    HAS_WINSOUND = True
except ImportError:  # pragma: no cover - tergantung platform
    winsound = None
    HAS_WINSOUND = False

try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    HAS_REPORTLAB = True
except ImportError:  # pragma: no cover - dependensi opsional
    HAS_REPORTLAB = False

log = logging.getLogger("monitoring_canggih")


# ---------------------------------------------------------------------------
# Path & logging
# ---------------------------------------------------------------------------
def app_dir() -> str:
    """Folder tempat executable/script berada."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def home_dir() -> str:
    return os.path.expanduser("~")


def cfg_path() -> str:
    """Lokasi file konfigurasi.

    Prioritas:
    1. Environment variable MONITORING_CANGGIH_CONFIG (berguna untuk testing).
    2. File di samping aplikasi (mode portable) jika sudah ada.
    3. File di home user (perilaku versi sebelumnya).
    """
    env_path = os.environ.get("MONITORING_CANGGIH_CONFIG")
    if env_path:
        return env_path
    portable = os.path.join(app_dir(), CONFIG_FILENAME)
    if os.path.exists(portable):
        return portable
    return os.path.join(home_dir(), CONFIG_FILENAME)


def log_path() -> str:
    return os.path.join(home_dir(), LOG_FILENAME)


def setup_logging() -> None:
    """Aktifkan logging ke file dengan rotasi. Gagal logging tidak fatal."""
    if log.handlers:
        return
    log.setLevel(logging.INFO)
    try:
        handler = RotatingFileHandler(
            log_path(), maxBytes=512_000, backupCount=2, encoding="utf-8"
        )
        handler.setFormatter(
            logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
        )
        log.addHandler(handler)
    except Exception:
        log.addHandler(logging.NullHandler())


# ---------------------------------------------------------------------------
# Utilitas umum
# ---------------------------------------------------------------------------
def xor(text: str, key: str = "entong") -> str:
    """Obfuscation ringan untuk password tersimpan (kompatibel versi lama)."""
    if not text:
        return ""
    raw, kb = text.encode("utf-8"), key.encode("utf-8")
    return bytes(b ^ kb[i % len(kb)] for i, b in enumerate(raw)).hex()


def unx(text: str, key: str = "entong") -> str:
    if not text:
        return ""
    try:
        kb = key.encode("utf-8")
        raw = bytes.fromhex(text)
        return bytes(b ^ kb[i % len(kb)] for i, b in enumerate(raw)).decode("utf-8")
    except Exception:
        return ""


def fmt_secs(total) -> str:
    """Format detik menjadi HH:MM:SS."""
    try:
        seconds = int(float(total))
    except (TypeError, ValueError):
        seconds = 0
    seconds = max(0, seconds)
    h, rem = divmod(seconds, 3600)
    m, sec = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{sec:02d}"


def fmt_human(total) -> str:
    """Format durasi ringkas: '2j 5m', '45d', '3h 12m'."""
    try:
        seconds = int(float(total))
    except (TypeError, ValueError):
        seconds = 0
    if seconds < 60:
        return f"{seconds}d"
    minutes, sec = divmod(seconds, 60)
    if minutes < 60:
        return f"{minutes}m {sec}d"
    hours, minutes = divmod(minutes, 60)
    if hours < 24:
        return f"{hours}j {minutes}m"
    days, hours = divmod(hours, 24)
    return f"{days}h {hours}j"


def parse_clock(value: str) -> int:
    """Ubah 'HH:MM' menjadi detik sejak tengah malam; -1 jika invalid."""
    try:
        parts = str(value).strip().split(":")
        return int(parts[0]) * 3600 + int(parts[1]) * 60
    except (ValueError, IndexError, AttributeError):
        return -1


def validate_host_address(address: str) -> bool:
    """Validasi longgar untuk IPv4/IPv6/hostname."""
    address = (address or "").strip()
    if not address or len(address) > 253 or any(c.isspace() for c in address):
        return False
    return re.match(r"^[A-Za-z0-9._:%-]+$", address) is not None


def atomic_write_text(path: str, content: str, encoding: str = "utf-8") -> None:
    """Tulis file secara atomik agar konfigurasi tidak corrupt saat crash."""
    directory = os.path.dirname(os.path.abspath(path)) or "."
    os.makedirs(directory, exist_ok=True)
    tmp = f"{path}.tmp"
    with open(tmp, "w", encoding=encoding, newline="\n") as handle:
        handle.write(content)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, path)


def load_json_file(path: str):
    with open(path, "r", encoding="utf-8-sig") as handle:
        return json.load(handle)


# ---------------------------------------------------------------------------
# Ping lintas-platform
# ---------------------------------------------------------------------------
def ping_command(ip: str, timeout_ms: int = 1500) -> list:
    timeout_ms = max(200, int(timeout_ms))
    if IS_WINDOWS:
        return ["ping", "-n", "1", "-w", str(timeout_ms), ip]
    if IS_MACOS:
        # -W pada macOS adalah timeout dalam milidetik
        return ["ping", "-c", "1", "-W", str(timeout_ms), ip]
    # Linux/iputils: -W adalah timeout dalam detik
    seconds = max(1, int(round(timeout_ms / 1000.0)))
    return ["ping", "-c", "1", "-W", str(seconds), ip]


def parse_ping_output(output: str) -> dict:
    """Parse output ping Windows (EN/ID) dan Linux/macOS.

    Mengembalikan dict status dengan kunci: up, time, ttl, latency, ket.
    """
    down = {
        "up": False,
        "time": "-",
        "ttl": "-",
        "latency": None,
        "ket": "DOWN - Host tidak merespon",
    }
    if not output:
        return down

    text = output.replace("\r", " ")
    ttl_match = re.search(r"TTL[=: ]\s*(\d+)", text, re.IGNORECASE)
    time_match = re.search(
        r"(?:time|waktu)\s*([=<])\s*(\d+(?:[.,]\d+)?)\s*(?:ms|md)?",
        text,
        re.IGNORECASE,
    )

    # Balasan sukses: Windows selalu menyertakan TTL, Unix menyertakan
    # "bytes from". Pesan error seperti "Destination Host Unreachable"
    # juga memuat "icmp_seq" sehingga wajib disaring lebih dulu.
    lowered = text.lower()
    if "unreachable" in lowered or "100% packet loss" in lowered or "100.0% packet loss" in lowered:
        return down
    unix_reply = re.search(r"bytes from", text, re.IGNORECASE)
    received = re.search(r"received\s*=\s*([1-9]\d*)|,\s*([1-9]\d*) received",
                         text, re.IGNORECASE)
    if not ttl_match and not unix_reply and not received:
        return down

    ttl = ttl_match.group(1) if ttl_match else "-"
    latency = None
    display_time = "<1"
    if time_match:
        operator = time_match.group(1)
        raw = time_match.group(2).replace(",", ".")
        try:
            latency = float(raw)
        except ValueError:
            latency = None
        if latency is not None:
            if operator == "<" or latency < 1:
                display_time = "<1"
                latency = min(latency, 0.5)
            else:
                display_time = str(int(round(latency)))
    elif not ttl_match:
        display_time = "-"

    return {
        "up": True,
        "time": display_time,
        "ttl": ttl,
        "latency": latency if latency is not None else 0.5,
        "ket": "OK - Host aktif",
    }


def ping_host(ip: str, timeout_ms: int = 1500, retries: int = 1) -> dict:
    """Ping satu host. Retry hanya saat gagal agar cepat saat host UP."""
    attempts = max(1, int(retries))
    last = None
    for attempt in range(attempts):
        try:
            kwargs = {
                "capture_output": True,
                "text": True,
                "errors": "replace",
                "timeout": max(2.0, timeout_ms / 1000.0 + 1.5),
            }
            if IS_WINDOWS:
                kwargs["creationflags"] = CREATE_NO_WINDOW
            proc = subprocess.run(ping_command(ip, timeout_ms), **kwargs)
            last = parse_ping_output(proc.stdout or "")
            if last["up"]:
                return last
        except Exception as exc:
            log.debug("Ping %s gagal: %s", ip, exc)
            last = {
                "up": False,
                "time": "-",
                "ttl": "-",
                "latency": None,
                "ket": "DOWN - Host tidak merespon",
            }
        if attempt < attempts - 1:
            time.sleep(0.15)
    return last or {
        "up": False,
        "time": "-",
        "ttl": "-",
        "latency": None,
        "ket": "DOWN - Host tidak merespon",
    }


# ---------------------------------------------------------------------------
# State monitoring (murni Python, mudah diuji)
# ---------------------------------------------------------------------------
class MonitorState:
    """Menyimpan status host, timer down, riwayat latency, dan log offline."""

    HISTORY_LEN = 60

    def __init__(self):
        self.lock = threading.RLock()
        self.status = {}
        self.down_since = {}
        self.down_accum = {}
        self.down_paused = set()
        self.history = {}
        self.offline_log = []
        self.events = deque(maxlen=300)

    # -- timer -------------------------------------------------------------
    def reset_timer(self, ip: str) -> None:
        self.down_since.pop(ip, None)
        self.down_accum.pop(ip, None)
        self.down_paused.discard(ip)

    def down_seconds(self, ip: str, now=None) -> float:
        now = time.time() if now is None else now
        total = float(self.down_accum.get(ip, 0) or 0)
        if ip in self.down_since:
            total += max(0.0, now - self.down_since[ip])
        return max(0.0, total)

    def fmt_down(self, ip: str, now=None) -> str:
        total = self.down_seconds(ip, now)
        if total <= 0:
            return "-"
        return fmt_secs(total)

    def set_timer_paused(self, ip: str, paused: bool, now=None) -> None:
        now = time.time() if now is None else now
        if paused:
            if ip in self.down_since:
                self.down_accum[ip] = self.down_seconds(ip, now)
                self.down_since.pop(ip, None)
            self.down_paused.add(ip)
        else:
            self.down_paused.discard(ip)
            if self.status.get(ip, {}).get("up") is False:
                self.down_since[ip] = now

    # -- hasil ping --------------------------------------------------------
    def apply(self, ip: str, host: dict, result: dict, now=None, max_log: int = 2000) -> list:
        """Terapkan hasil ping dan kembalikan daftar event (down/up)."""
        now = time.time() if now is None else now
        events = []
        result = dict(result)
        result["checked_at"] = now

        with self.lock:
            previous = self.status.get(ip, {}).get("up", result.get("up"))
            is_up = result.get("up")

            history = self.history.setdefault(ip, deque(maxlen=self.HISTORY_LEN))
            history.append((now, result.get("latency") if is_up else None))

            base_event = {
                "ip": ip,
                "name": host.get("name", ip),
                "group": host.get("group", "-") or "-",
                "date": datetime.fromtimestamp(now).strftime("%d/%m/%Y"),
                "time": datetime.fromtimestamp(now).strftime("%H:%M:%S"),
                "ts": now,
            }

            if previous is True and is_up is False:
                # Transisi UP -> DOWN
                self.down_accum.pop(ip, None)
                self.down_paused.discard(ip)
                self.down_since[ip] = now
                event = dict(base_event, type="down")
                events.append(event)
                self.events.append(event)
            elif previous is False and is_up is True:
                # Transisi DOWN -> UP: catat sesi offline
                duration_s = self.down_seconds(ip, now)
                duration_str = fmt_secs(duration_s)
                down_ts = self.down_since.get(ip)
                if down_ts is None:
                    down_ts = now - float(self.down_accum.get(ip, 0) or 0)
                down_dt = datetime.fromtimestamp(down_ts)
                host["last_down_dur"] = (
                    f"{base_event['date']}, {base_event['time']}, {duration_str}"
                )
                entry = {
                    "date": base_event["date"],
                    "time": base_event["time"],
                    "down_date": down_dt.strftime("%d/%m/%Y"),
                    "down_time": down_dt.strftime("%H:%M:%S"),
                    "name": host.get("name", ip),
                    "ip": ip,
                    "group": host.get("group", "-") or "-",
                    "duration": duration_str,
                    "duration_s": int(duration_s),
                    "down_at": down_ts,
                    "up_at": now,
                    "note": host.get("ket_manual", ""),
                }
                self.offline_log.append(entry)
                if max_log and len(self.offline_log) > max_log:
                    del self.offline_log[: len(self.offline_log) - max_log]
                event = dict(
                    base_event,
                    type="up",
                    duration=duration_str,
                    duration_s=int(duration_s),
                )
                events.append(event)
                self.events.append(event)
                self.reset_timer(ip)
            elif is_up is False:
                if (
                    ip not in self.down_since
                    and ip not in self.down_paused
                    and ip not in self.down_accum
                ):
                    self.down_since[ip] = now
            else:
                # UP pertama kali atau tetap UP: timer tidak berjalan
                if ip in self.down_since or ip in self.down_accum or ip in self.down_paused:
                    self.reset_timer(ip)

            self.status[ip] = result

        return events

    def history_snapshot(self, ip: str) -> list:
        with self.lock:
            return list(self.history.get(ip, ()))

    def downtime_between(self, ip: str, start: float, end: float = None) -> float:
        """Perkirakan total detik offline sebuah host dalam rentang waktu.

        Memakai offline_log (host yang sudah pulih) dan timer down yang sedang
        berjalan. Dipakai untuk menghitung persentase uptime.
        """
        end = time.time() if end is None else end
        if end <= start:
            return 0.0
        total = 0.0
        with self.lock:
            log_entries = list(self.offline_log)
            down_since = dict(self.down_since)
            down_accum = dict(self.down_accum)
            status = dict(self.status)
            for entry in log_entries:
                if entry.get("ip") != ip:
                    continue
                try:
                    down_at = float(entry.get("down_at") or 0)
                    up_at = float(entry.get("up_at") or 0)
                except (TypeError, ValueError):
                    continue
                if down_at <= 0 or up_at <= 0:
                    continue
                overlap = min(up_at, end) - max(down_at, start)
                if overlap > 0:
                    total += overlap
            if status.get(ip, {}).get("up") is False:
                since = down_since.get(ip)
                if since is not None:
                    overlap = min(end, end) - max(since, start)
                    if overlap > 0:
                        total += overlap
                elif ip in down_accum:
                    total += min(float(down_accum.get(ip, 0) or 0),
                                 max(0.0, end - start))
        return min(total, max(0.0, end - start))

    def uptime_percent(self, ip: str, window_seconds: int = 86400,
                       now: float = None) -> float:
        now = time.time() if now is None else now
        start = now - max(60, int(window_seconds))
        down = self.downtime_between(ip, start, now)
        return max(0.0, min(100.0, 100.0 - (down / (now - start) * 100.0)))

    # -- persistensi timer -------------------------------------------------
    def sync_to_hosts(self, hosts: list) -> None:
        with self.lock:
            for host in hosts:
                ip = host.get("ip")
                if ip in self.down_paused:
                    host["timer_paused"] = True
                    host["down_accum"] = self.down_accum.get(ip, 0)
                    host.pop("down_since", None)
                elif ip in self.down_since:
                    host["timer_paused"] = False
                    host["down_accum"] = self.down_accum.get(ip, 0)
                    host["down_since"] = self.down_since[ip]
                else:
                    host.pop("timer_paused", None)
                    host.pop("down_accum", None)
                    host.pop("down_since", None)

    def sync_from_hosts(self, hosts: list) -> None:
        with self.lock:
            # Mutasi in-place agar referensi eksternal tetap valid.
            self.down_since.clear()
            self.down_accum.clear()
            self.down_paused.clear()
            for host in hosts:
                ip = host.get("ip")
                try:
                    accum = float(host.get("down_accum", 0) or 0)
                except (TypeError, ValueError):
                    accum = 0.0
                since = host.get("down_since")
                if host.get("timer_paused"):
                    self.down_paused.add(ip)
                    if accum > 0:
                        self.down_accum[ip] = accum
                elif since:
                    try:
                        since = float(since)
                    except (TypeError, ValueError):
                        continue
                    self.down_accum[ip] = accum
                    self.down_since[ip] = since

    def remove_host(self, ip: str) -> None:
        with self.lock:
            self.status.pop(ip, None)
            self.history.pop(ip, None)
            self.reset_timer(ip)


# ---------------------------------------------------------------------------
# Normalisasi data
# ---------------------------------------------------------------------------
def normalize_offline_log(entries: list) -> list:
    """Rapikan entri log offline dan lengkapi timestamp untuk log versi lama.

    Versi lama hanya menyimpan tanggal/jam pulih dan durasi HH:MM:SS. Dengan
    melengkapi down_at/up_at, perhitungan uptime 24 jam tetap akurat setelah
    upgrade tanpa kehilangan riwayat pengguna.
    """
    normalized = []
    for item in entries:
        if not isinstance(item, dict):
            continue
        entry = dict(item)
        duration = entry.get("duration", "")
        duration_s = entry.get("duration_s")
        if not isinstance(duration_s, (int, float)):
            parts = str(duration).split(":")
            try:
                duration_s = int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
            except (ValueError, IndexError):
                duration_s = 0
            entry["duration_s"] = int(duration_s)
        if not entry.get("duration"):
            entry["duration"] = fmt_secs(duration_s)

        up_at = entry.get("up_at")
        if not isinstance(up_at, (int, float)):
            up_at = None
            date_text = str(entry.get("date", ""))
            time_text = str(entry.get("time", ""))
            for fmt in ("%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M"):
                try:
                    up_at = datetime.strptime(
                        f"{date_text} {time_text}", fmt
                    ).timestamp()
                    break
                except ValueError:
                    continue
        if up_at is not None:
            entry["up_at"] = up_at
            entry.setdefault("down_at", up_at - float(duration_s))
        entry.setdefault("group", "-")
        entry.setdefault("note", "")
        normalized.append(entry)
    return normalized


# ---------------------------------------------------------------------------
# Cuaca & jadwal sholat
# ---------------------------------------------------------------------------
WEATHER_MAP = {
    "patchy light rain with thunder": "Hujan Ringan & Petir",
    "thundery outbreaks possible": "Berpotensi Badai Petir",
    "moderate or heavy rain with thunder": "Hujan Petir",
    "light drizzle": "Gerimis",
    "patchy light drizzle": "Gerimis Ringan",
    "light rain": "Hujan Ringan",
    "moderate rain": "Hujan Sedang",
    "heavy rain": "Hujan Lebat",
    "torrential rain shower": "Hujan Sangat Lebat",
    "light rain shower": "Hujan Ringan",
    "moderate or heavy rain shower": "Hujan Sedang-Lebat",
    "patchy rain possible": "Berpotensi Hujan",
    "partly cloudy": "Berawan Sebagian",
    "cloudy": "Berawan",
    "overcast": "Mendung",
    "mist": "Berkabut",
    "fog": "Kabut",
    "sunny": "Cerah",
    "clear": "Cerah",
}

PRAYER_METHODS = [
    ("Kemenag Indonesia", 20),
    ("Muslim World League", 3),
    ("Umm al-Qura (Mekkah)", 4),
    ("ISNA (Amerika Utara)", 2),
    ("Egyptian General Authority", 5),
    ("University of Karachi", 1),
    ("MUIS Singapura", 11),
    ("JAKIM Malaysia", 17),
    ("Diyanet Turki", 13),
]


def translate_weather(text: str) -> str:
    result = (text or "").strip()
    lowered = result.lower()
    for english in sorted(WEATHER_MAP, key=len, reverse=True):
        if english in lowered:
            lowered = lowered.replace(english, WEATHER_MAP[english])
    return lowered[:1].upper() + lowered[1:] if lowered else result


def _http_get(url: str, timeout: int = 8) -> str:
    """Ambil konten teks dari URL dengan retry ringan untuk gangguan sesaat."""
    last_error = None
    for attempt in range(2):
        try:
            request = urllib.request.Request(
                url,
                headers={
                    "User-Agent": "Mozilla/5.0 (MonitoringCanggih/5.0)",
                    "Accept": "application/json, text/plain, */*",
                },
            )
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return response.read().decode("utf-8", errors="replace").strip()
        except Exception as exc:
            last_error = exc
            if attempt == 0:
                time.sleep(0.6)
    raise last_error


def fetch_weather(city: str = "Jakarta", timeout: int = 8) -> dict:
    """Ambil cuaca dari wttr.in. Selalu mengembalikan dict (ok True/False)."""
    city = (city or "Jakarta").strip() or "Jakarta"
    try:
        url = "https://wttr.in/{}?format={}&lang=id".format(
            urllib.parse.quote(city), urllib.parse.quote("%C|%t|%h|%w")
        )
        raw = _http_get(url, timeout)
        if "<" in raw and "html" in raw.lower():
            raise ValueError("Respons bukan data cuaca")
        parts = [part.strip() for part in raw.split("|")]
        while len(parts) < 4:
            parts.append("")
        condition = translate_weather(parts[0])
        return {
            "ok": True,
            "condition": condition or "Tidak diketahui",
            "temperature": parts[1].replace("+", "").strip(),
            "humidity": parts[2].strip(),
            "wind": parts[3].strip(),
            "raw": raw,
        }
    except Exception as exc:
        log.info("Gagal mengambil cuaca: %s", exc)
        return {"ok": False, "condition": "Gagal memuat cuaca", "error": str(exc)}


def fetch_prayer_times(city: str = "Jakarta", country: str = "Indonesia",
                       method: int = 20, timeout: int = 8) -> dict:
    """Ambil jadwal sholat dari API Aladhan. Mengembalikan dict timings."""
    city = (city or "Jakarta").strip() or "Jakarta"
    country = (country or "Indonesia").strip() or "Indonesia"
    try:
        query = urllib.parse.urlencode(
            {"city": city, "country": country, "method": int(method)}
        )
        url = f"https://api.aladhan.com/v1/timingsByCity?{query}"
        payload = json.loads(_http_get(url, timeout))
        timings = payload["data"]["timings"]
        result = {}
        for key, name in (
            ("Fajr", "Subuh"),
            ("Dhuhr", "Dzuhur"),
            ("Asr", "Ashar"),
            ("Maghrib", "Maghrib"),
            ("Isha", "Isya"),
        ):
            value = str(timings.get(key, "--:")).split(" ")[0]
            result[name] = value[:5]
        return {"ok": True, "timings": result}
    except Exception as exc:
        log.info("Gagal mengambil jadwal sholat: %s", exc)
        return {"ok": False, "timings": {}, "error": str(exc)}


# ---------------------------------------------------------------------------
# Ekspor laporan
# ---------------------------------------------------------------------------
def write_csv(path: str, headers: list, rows: list) -> None:
    import csv

    # utf-8-sig agar Excel di Windows langsung mengenali karakter Indonesia.
    with open(path, "w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(handle)
        writer.writerow(headers)
        for row in rows:
            writer.writerow(row)


def write_pdf(path: str, title: str, subtitle: str, headers: list, rows: list,
              col_widths: list = None) -> None:
    if not HAS_REPORTLAB:
        raise ImportError("Modul 'reportlab' belum terinstal.")
    doc = SimpleDocTemplate(
        path, pagesize=A4, rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Heading1"],
        fontSize=16,
        leading=20,
        textColor=colors.HexColor("#1e3a5f"),
        spaceAfter=6,
    )
    subtitle_style = ParagraphStyle(
        "ReportSubtitle",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.gray,
        spaceAfter=14,
    )
    cell_style = ParagraphStyle(
        "ReportCell", parent=styles["Normal"], fontSize=8, leading=10
    )
    story = [Paragraph(title, title_style), Paragraph(subtitle, subtitle_style)]

    table_data = [list(headers)]
    for row in rows:
        table_data.append([Paragraph(str(value), cell_style) for value in row])

    table = Table(table_data, colWidths=col_widths, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a5f")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 9),
                ("TOPPADDING", (0, 0), (-1, 0), 7),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 7),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                (
                    "ROWBACKGROUNDS",
                    (0, 1),
                    (-1, -1),
                    [colors.white, colors.HexColor("#f1f5f9")],
                ),
            ]
        )
    )
    story.append(table)
    story.append(Spacer(1, 10))
    doc.build(story)


def read_hosts_csv(path: str) -> list:
    """Impor host dari CSV secara fleksibel.

    Header (opsional) dikenali berdasarkan nama kolom: nama/name, group/grup,
    ip/host/address/alamat, username/user. Tanpa header, urutan kolom yang
    dipakai adalah: Nama, Group, IP, Username. File satu kolom dianggap
    berisi daftar IP/hostname.
    """
    import csv

    hosts = []
    with open(path, "r", encoding="utf-8-sig", newline="") as handle:
        rows = [row for row in csv.reader(handle)]
    if not rows:
        return hosts

    header = [cell.strip().lower() for cell in rows[0]]
    has_header = any(
        any(key in cell for key in ("ip", "host", "nama", "name", "address",
                                    "alamat", "group", "grup", "user"))
        for cell in header
    )

    def find_index(*keys, default):
        best_index, best_score = default, 99
        for index, cell in enumerate(header):
            for key in keys:
                if cell == key:
                    score = 0
                elif cell.startswith(key):
                    score = 1
                elif key in cell:
                    score = 2
                else:
                    continue
                if score < best_score:
                    best_index, best_score = index, score
        return best_index

    if has_header:
        idx_name = find_index("nama", "name", default=0)
        idx_group = find_index("group", "grup", "kategori", default=1)
        idx_ip = find_index("ip", "host", "address", "alamat", default=2)
        idx_user = find_index("username", "user", default=3)
        data_rows = rows[1:]
    else:
        idx_name, idx_group, idx_ip, idx_user = 0, 1, 2, 3
        data_rows = rows

    def cell(row, index):
        return row[index].strip() if 0 <= index < len(row) else ""

    for row in data_rows:
        if not row or not any(value.strip() for value in row):
            continue
        name, group = cell(row, idx_name), cell(row, idx_group)
        ip, user = cell(row, idx_ip), cell(row, idx_user)
        if not ip and len(row) == 1:
            ip = row[0].strip()
            name = ""
        if not ip:
            continue
        hosts.append(
            {
                "name": name or ip,
                "group": group,
                "ip": ip,
                "user": user,
                "pwd": xor(""),
            }
        )
    return hosts
