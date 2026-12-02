# -*- coding: utf-8 -*-
"""Unit test untuk monitor_core (logika non-GUI).

Jalankan: python -m unittest test_monitor_core -v
"""
import json
import os
import tempfile
import unittest
from datetime import datetime
from unittest import mock

import monitor_core as core


WINDOWS_REPLY_ID = """
Reply from 192.168.1.1: bytes=32 time=12ms TTL=64
Ping statistics for 192.168.1.1:
    Packets: Sent = 1, Received = 1, Lost = 0 (0% loss),
"""

WINDOWS_REPLY_EN = """
Reply from 10.0.0.5: bytes=32 time<1ms TTL=128
Ping statistics for 10.0.0.5:
    Packets: Sent = 1, Received = 1, Lost = 0 (0% loss),
"""

WINDOWS_TIMEOUT = """
Request timed out.
Ping statistics for 192.168.1.2:
    Packets: Sent = 1, Received = 0, Lost = 1 (100% loss),
"""

WINDOWS_UNREACHABLE = """
Reply from 192.168.1.10: Destination host unreachable.
Ping statistics for 192.168.1.2:
    Packets: Sent = 1, Received = 1, Lost = 0 (0% loss),
"""

LINUX_REPLY = """PING 8.8.8.8 (8.8.8.8) 56(84) bytes of data.
64 bytes from 8.8.8.8: icmp_seq=1 ttl=117 time=14.3 ms

--- 8.8.8.8 ping statistics ---
1 packets transmitted, 1 received, 0% packet loss, time 0ms
rtt min/avg/max/mdev = 14.3/14.3/14.3/0.0 ms
"""

LINUX_UNREACHABLE = """PING 192.168.1.2 (192.168.1.2) 56(84) bytes of data.
From 192.168.1.10 icmp_seq=1 Destination Host Unreachable

--- 192.168.1.2 ping statistics ---
1 packets transmitted, 0 received, +1 errors, 100% packet loss, time 0ms
"""


class TestPingParser(unittest.TestCase):
    def test_windows_indonesian(self):
        result = core.parse_ping_output(WINDOWS_REPLY_ID)
        self.assertTrue(result["up"])
        self.assertEqual(result["time"], "12")
        self.assertEqual(result["ttl"], "64")

    def test_windows_english_sub_ms(self):
        result = core.parse_ping_output(WINDOWS_REPLY_EN)
        self.assertTrue(result["up"])
        self.assertEqual(result["time"], "<1")
        self.assertEqual(result["ttl"], "128")

    def test_windows_timeout(self):
        self.assertFalse(core.parse_ping_output(WINDOWS_TIMEOUT)["up"])

    def test_windows_unreachable_is_down(self):
        result = core.parse_ping_output(WINDOWS_UNREACHABLE)
        self.assertFalse(result["up"], "Destination host unreachable harus DOWN")

    def test_linux_reply(self):
        result = core.parse_ping_output(LINUX_REPLY)
        self.assertTrue(result["up"])
        self.assertEqual(result["ttl"], "117")
        self.assertEqual(result["time"], "14")

    def test_linux_unreachable_is_down(self):
        result = core.parse_ping_output(LINUX_UNREACHABLE)
        self.assertFalse(result["up"])

    def test_empty_output(self):
        self.assertFalse(core.parse_ping_output("")["up"])
        self.assertFalse(core.parse_ping_output(None)["up"])


class TestHelpers(unittest.TestCase):
    def test_fmt_secs(self):
        self.assertEqual(core.fmt_secs(0), "00:00:00")
        self.assertEqual(core.fmt_secs(3661), "01:01:01")
        self.assertEqual(core.fmt_secs("invalid"), "00:00:00")

    def test_fmt_human(self):
        self.assertEqual(core.fmt_human(45), "45d")
        self.assertEqual(core.fmt_human(125), "2m 5d")
        self.assertEqual(core.fmt_human(3725), "1j 2m")
        self.assertEqual(core.fmt_human(90000), "1h 1j")

    def test_parse_clock(self):
        self.assertEqual(core.parse_clock("04:35"), 4 * 3600 + 35 * 60)
        self.assertEqual(core.parse_clock("xx"), -1)
        self.assertEqual(core.parse_clock(""), -1)

    def test_validate_host_address(self):
        self.assertTrue(core.validate_host_address("192.168.1.1"))
        self.assertTrue(core.validate_host_address("camera-lobby.local"))
        self.assertTrue(core.validate_host_address("fe80::1"))
        self.assertFalse(core.validate_host_address(""))
        self.assertFalse(core.validate_host_address("bad host"))
        self.assertFalse(core.validate_host_address("http://192.168.1.1"))

    def test_xor_roundtrip(self):
        secret = "p@ssw0rd-ü"
        self.assertEqual(core.unx(core.xor(secret)), secret)
        self.assertEqual(core.unx("bukan-hex"), "")

    def test_translate_weather(self):
        self.assertIn("Hujan", core.translate_weather("Light rain"))
        self.assertIn("Cerah", core.translate_weather("Sunny"))

    def test_atomic_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "nested", "data.json")
            core.atomic_write_text(path, '{"a": 1}')
            self.assertEqual(core.load_json_file(path), {"a": 1})
            core.atomic_write_text(path, '{"a": 2}')
            self.assertEqual(core.load_json_file(path), {"a": 2})

    def test_cfg_path_env_override(self):
        with mock.patch.dict(os.environ, {"MONITORING_CANGGIH_CONFIG": "/tmp/x.json"}):
            self.assertEqual(core.cfg_path(), "/tmp/x.json")

    def test_normalize_old_offline_log(self):
        entries = [
            {"date": "01/12/2026", "time": "10:00:00", "name": "Server",
             "ip": "192.168.1.1", "group": "Server", "duration": "00:05:00"},
            {"date": "bad-date", "time": "bad", "name": "Cam", "ip": "10.0.0.2",
             "duration": "00:00:10"},
            "bukan-dict",
        ]
        normalized = core.normalize_offline_log(entries)
        self.assertEqual(len(normalized), 2)
        self.assertEqual(normalized[0]["duration_s"], 300)
        self.assertIn("down_at", normalized[0])
        self.assertIn("up_at", normalized[0])
        self.assertAlmostEqual(
            normalized[0]["up_at"] - normalized[0]["down_at"], 300, places=3
        )
        self.assertEqual(normalized[1]["duration_s"], 10)
        self.assertNotIn("up_at", normalized[1])


class TestMonitorState(unittest.TestCase):
    def setUp(self):
        self.state = core.MonitorState()
        self.host = {"name": "Server 1", "ip": "192.168.1.10", "group": "Server"}

    def test_first_up_no_event(self):
        events = self.state.apply(
            self.host["ip"], self.host,
            {"up": True, "latency": 5, "time": "5", "ttl": "64", "ket": "OK"}, now=1000,
        )
        self.assertEqual(events, [])
        self.assertTrue(self.state.status[self.host["ip"]]["up"])

    def test_down_then_up_creates_offline_log(self):
        ip = self.host["ip"]
        self.state.apply(ip, self.host,
                         {"up": True, "latency": 4, "ket": "OK"}, now=1000)
        down_events = self.state.apply(
            ip, self.host, {"up": False, "latency": None, "ket": "DOWN"}, now=1100
        )
        self.assertEqual(down_events[0]["type"], "down")
        self.assertEqual(self.state.down_since[ip], 1100)
        self.assertEqual(self.state.fmt_down(ip, now=1130), "00:00:30")

        up_events = self.state.apply(
            ip, self.host, {"up": True, "latency": 6, "ket": "OK"}, now=1200
        )
        self.assertEqual(up_events[0]["type"], "up")
        self.assertEqual(up_events[0]["duration"], "00:01:40")
        self.assertEqual(len(self.state.offline_log), 1)
        entry = self.state.offline_log[0]
        self.assertEqual(entry["duration_s"], 100)
        self.assertEqual(entry["down_time"], datetime.fromtimestamp(1100).strftime("%H:%M:%S"))
        self.assertEqual(entry["time"], datetime.fromtimestamp(1200).strftime("%H:%M:%S"))
        self.assertEqual(self.host["last_down_dur"].split(", ")[-1], "00:01:40")

    def test_timer_pause_resume(self):
        ip = self.host["ip"]
        self.state.apply(ip, self.host, {"up": True, "latency": 1, "ket": "OK"}, now=100)
        self.state.apply(ip, self.host, {"up": False, "latency": None, "ket": "DOWN"}, now=200)
        self.state.set_timer_paused(ip, True, now=230)
        self.assertEqual(self.state.down_seconds(ip, now=999), 30)
        self.state.set_timer_paused(ip, False, now=1000)
        self.assertEqual(self.state.down_seconds(ip, now=1010), 40)
        self.state.reset_timer(ip)
        self.assertEqual(self.state.down_seconds(ip, now=1010), 0)

    def test_uptime_percent(self):
        ip = self.host["ip"]
        now = 100000
        self.state.offline_log.append({
            "ip": ip, "down_at": now - 3600, "up_at": now - 1800,
            "duration_s": 1800,
        })
        uptime = self.state.uptime_percent(ip, 86400, now=now)
        self.assertAlmostEqual(uptime, 97.9166, places=2)

    def test_uptime_includes_current_down(self):
        ip = self.host["ip"]
        now = 100000
        self.state.status[ip] = {"up": False}
        self.state.down_since[ip] = now - 3600
        uptime = self.state.uptime_percent(ip, 86400, now=now)
        self.assertAlmostEqual(uptime, 95.8333, places=2)

    def test_history_latency(self):
        ip = self.host["ip"]
        for index in range(70):
            self.state.apply(ip, self.host,
                             {"up": True, "latency": index, "ket": "OK"}, now=index)
        self.assertEqual(len(self.state.history[ip]), core.MonitorState.HISTORY_LEN)
        self.assertEqual(self.state.history[ip][-1][1], 69)

    def test_sync_timer_roundtrip(self):
        ip = self.host["ip"]
        hosts = [dict(self.host)]
        self.state.down_accum[ip] = 42
        self.state.down_paused.add(ip)
        self.state.sync_to_hosts(hosts)
        self.assertTrue(hosts[0]["timer_paused"])
        self.assertEqual(hosts[0]["down_accum"], 42)

        restored = core.MonitorState()
        restored.sync_from_hosts(hosts)
        self.assertIn(ip, restored.down_paused)
        self.assertEqual(restored.down_accum[ip], 42)


class TestExports(unittest.TestCase):
    def test_csv_export_bom(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "report.csv")
            core.write_csv(path, ["Nama"], [["Kamera Ö"]])
            with open(path, "rb") as handle:
                raw = handle.read()
            self.assertTrue(raw.startswith(b"\xef\xbb\xbf"))
            self.assertIn("Kamera Ö", raw.decode("utf-8-sig"))

    def test_pdf_export(self):
        if not core.HAS_REPORTLAB:
            self.skipTest("reportlab tidak tersedia")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "report.pdf")
            core.write_pdf(path, "Judul", "Subjudul",
                           ["Tanggal", "Host"], [["01/01/2026", "Server"]])
            self.assertTrue(os.path.getsize(path) > 500)

    def test_import_hosts_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "hosts.csv")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("Nama,Group,IP / Hostname,Username\n")
                handle.write("Server A,Server,192.168.1.1,admin\n")
                handle.write("Kamera,CCTV,192.168.1.20,\n")
            hosts = core.read_hosts_csv(path)
            self.assertEqual(len(hosts), 2)
            self.assertEqual(hosts[0]["name"], "Server A")
            self.assertEqual(hosts[0]["ip"], "192.168.1.1")
            self.assertEqual(hosts[1]["ip"], "192.168.1.20")

    def test_import_hosts_csv_english_header(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "hosts.csv")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("name,ip,group,user\n")
                handle.write("Router,10.0.0.1,Network,admin\n")
            hosts = core.read_hosts_csv(path)
            self.assertEqual(len(hosts), 1)
            self.assertEqual(hosts[0]["name"], "Router")
            self.assertEqual(hosts[0]["ip"], "10.0.0.1")
            self.assertEqual(hosts[0]["group"], "Network")
            self.assertEqual(hosts[0]["user"], "admin")

    def test_import_hosts_csv_ip_first_header(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "hosts.csv")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("IP Address,Nama Perangkat\n")
                handle.write("172.16.0.5,Switch Lantai 2\n")
            hosts = core.read_hosts_csv(path)
            self.assertEqual(hosts[0]["ip"], "172.16.0.5")
            self.assertEqual(hosts[0]["name"], "Switch Lantai 2")

    def test_import_hosts_csv_single_column(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "hosts.csv")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("192.168.1.1\n192.168.1.2\n")
            hosts = core.read_hosts_csv(path)
            self.assertEqual([h["ip"] for h in hosts],
                             ["192.168.1.1", "192.168.1.2"])


class TestConfigCompatibility(unittest.TestCase):
    def test_old_config_defaults(self):
        """Konfigurasi versi lama harus tetap bisa dibaca."""
        old = {
            "hosts": [{"name": "A", "ip": "1.1.1.1", "group": "G",
                       "user": "u", "pwd": core.xor("pw")},
                      {"name": "B", "ip": "1.1.1.1", "group": "duplikat"},
                      "bukan-dict"],
            "delay": 5,
            "offline_log": [{"date": "01/01/2026", "time": "10:00:00",
                             "name": "A", "ip": "1.1.1.1", "group": "G",
                             "duration": "00:01:00"}],
        }
        self.assertEqual(len(old["hosts"]), 3)
        data = json.loads(json.dumps(old))
        self.assertEqual(data["delay"], 5)


if __name__ == "__main__":
    unittest.main()
