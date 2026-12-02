# -*- coding: utf-8 -*-
"""Test integrasi ringan untuk gui_app tanpa runtime Tkinter.

Tkinter tidak selalu tersedia di CI headless. Modul ini memasang stub
'tkinter' minimal lalu menguji logika murni GUI: load/dump konfigurasi,
filter/sort host, dan rendering baris tabel.
"""
import json
import sys
import types
import unittest


def install_tkinter_stub():
    if "tkinter" in sys.modules and getattr(sys.modules["tkinter"], "_stub", False):
        return

    tk = types.ModuleType("tkinter")
    tk._stub = True
    tk.END = "end"
    tk.TclError = type("TclError", (Exception,), {})
    tk.BooleanVar = type("BooleanVar", (), {})
    tk.IntVar = type("IntVar", (), {})
    tk.StringVar = type("StringVar", (), {})
    tk.DoubleVar = type("DoubleVar", (), {})
    tk.PhotoImage = type("PhotoImage", (), {})

    class Widget:
        def __init__(self, *args, **kwargs):
            pass

    for name in (
        "Frame", "Label", "Button", "Entry", "Text", "Canvas", "Listbox",
        "Menu", "Radiobutton", "Checkbutton", "Scrollbar", "Toplevel",
        "Spinbox", "Scale", "LabelFrame",
    ):
        setattr(tk, name, type(name, (Widget,), {}))
    tk.Tk = type("Tk", (Widget,), {})

    ttk = types.ModuleType("tkinter.ttk")
    for name in ("Treeview", "Scrollbar", "Combobox", "Notebook", "Style",
                 "Separator", "Progressbar"):
        setattr(ttk, name, type(name, (Widget,), {}))
    tk.ttk = ttk

    filedialog = types.ModuleType("tkinter.filedialog")
    messagebox = types.ModuleType("tkinter.messagebox")
    filedialog.askopenfilename = lambda *a, **k: ""
    filedialog.asksaveasfilename = lambda *a, **k: ""
    messagebox.showinfo = lambda *a, **k: None
    messagebox.showerror = lambda *a, **k: None
    messagebox.askyesno = lambda *a, **k: False

    sys.modules["tkinter"] = tk
    sys.modules["tkinter.ttk"] = ttk
    sys.modules["tkinter.filedialog"] = filedialog
    sys.modules["tkinter.messagebox"] = messagebox


install_tkinter_stub()

import monitor_core as core  # noqa: E402
import gui_app  # noqa: E402


class FakeVar:
    def __init__(self, value=None):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value


class FakeTree:
    """Treeview minimal untuk menguji refresh_rows."""

    def __init__(self):
        self.rows = {}
        self.displaycolumns = ["status"]
        self.selection_ids = ()
        self.headings = {}
        self.tags = {}

    def get_children(self):
        return tuple(self.rows)

    def item(self, iid, option=None, **kwargs):
        if "values" in kwargs:
            self.rows[iid]["values"] = tuple(kwargs["values"])
        if "tags" in kwargs:
            self.rows[iid]["tags"] = tuple(kwargs["tags"])
        if option == "values":
            return self.rows[iid]["values"]
        return self.rows[iid]

    def insert(self, _parent, _index, iid=None, values=(), tags=()):
        self.rows[iid] = {"values": tuple(values), "tags": tuple(tags)}

    def delete(self, *iids):
        for iid in iids:
            self.rows.pop(iid, None)

    def selection(self):
        return self.selection_ids

    def selection_set(self, items):
        self.selection_ids = tuple(items)

    def heading(self, cid, text=None, **_kwargs):
        self.headings[cid] = text

    def tag_configure(self, name, **kwargs):
        self.tags[name] = kwargs

    def __setitem__(self, key, value):
        if key == "displaycolumns":
            self.displaycolumns = list(value)

    def __getitem__(self, key):
        if key == "displaycolumns":
            return self.displaycolumns
        raise KeyError(key)


class FakeLabel:
    def __init__(self):
        self.options = {}

    def configure(self, **kwargs):
        self.options.update(kwargs)

    def winfo_exists(self):
        return True


class FakeButton(FakeLabel):
    pass


class FakeCombo(FakeLabel):
    def __init__(self):
        super().__init__()
        self.values = []
        self.current = ""

    def __setitem__(self, key, value):
        if key == "values":
            self.values = list(value)

    def __getitem__(self, key):
        if key == "values":
            return self.values
        raise KeyError(key)

    def set(self, value):
        self.current = value

    def get(self):
        return self.current


def make_app():
    app = object.__new__(gui_app.App)
    app.hosts = []
    app.state = core.MonitorState()
    app.status = app.state.status
    app.down_since = app.state.down_since
    app.down_accum = app.state.down_accum
    app.down_paused = app.state.down_paused
    app.offline_log = app.state.offline_log
    app.delay = FakeVar(3)
    app.ping_timeout = FakeVar(1500)
    app.ping_retries = FakeVar(1)
    app.max_log = FakeVar(2000)
    app.alarm_on = FakeVar(True)
    app.alarm_dur = FakeVar(3)
    app.alarm_sound = FakeVar("keduanya")
    app.notify_recovery = FakeVar(True)
    app.dark_mode = FakeVar(False)
    app.show_mode = FakeVar("all")
    app.group_filter = FakeVar("")
    app.search_var = FakeVar("")
    app.always_on_top = FakeVar(False)
    app.font_scale = FakeVar(1.0)
    app.row_height = FakeVar(26)
    app.weather_city = FakeVar("Jakarta")
    app.prayer_city = FakeVar("Jakarta")
    app.prayer_country = FakeVar("Indonesia")
    app.prayer_method = FakeVar(20)
    app.marquee_speed = FakeVar(2)
    app.col_show = {
        cid: FakeVar(default) for cid, _w, _label, default in gui_app.COLUMNS
    }
    app.checked = set()
    app.sort_column = "nama"
    app.sort_reverse = False
    app.img_path = ""
    app.vid_path = ""
    app.img_caption = ""
    app.offline_log = []
    app.state.offline_log = app.offline_log
    app.tv = FakeTree()
    app.lbl_status_selection = FakeLabel()
    app.lbl_total = FakeLabel()
    app.lbl_up = FakeLabel()
    app.lbl_down = FakeLabel()
    app.lbl_unknown = FakeLabel()
    app.lbl_uptime_avg = FakeLabel()
    app.lbl_last_incident = FakeLabel()
    app.lbl_status_counts = FakeLabel()
    app.lbl_status_update = FakeLabel()
    app.lbl_status_interval = FakeLabel()
    app.lbl_monitor_state = FakeLabel()
    app.btn_pause = FakeButton()
    app.btn_theme = FakeButton()
    app.uptime_frame = None
    app._closing = False
    app.monitor_paused = False
    app.last_update = None
    app.cfg_path_used = "/tmp/test-monitoring.json"
    app._last_save = 0.0
    app._dirty = False
    app.runtime_cfg = {}
    app.api_cfg = {}
    app.doa_judul = gui_app.DOA_DEFAULT["judul"]
    app.doa_arab = gui_app.DOA_DEFAULT["arab"]
    app.doa_latin = gui_app.DOA_DEFAULT["latin"]
    app.doa_indo = gui_app.DOA_DEFAULT["indo"]
    app.cmb_group = FakeCombo()
    app.sync_runtime_config()
    app.update_filter_button_states = lambda: None
    app.render_uptime_bars = lambda: None
    app.update_heading_arrows = lambda: None
    app.set_status = lambda *a, **k: None
    return app


class TestGuiConfig(unittest.TestCase):
    def test_old_config_loads(self):
        app = make_app()
        old = {
            "hosts": [
                {"name": "Server", "ip": "192.168.1.1", "group": "Server",
                 "user": "admin", "pwd": core.xor("secret")},
                {"name": "Duplicate", "ip": "192.168.1.1"},
                {"name": "No IP"},
                "invalid",
            ],
            "delay": 5,
            "adur": 7,
            "dark": True,
            "cols": {"status": True, "ttl": False},
            "offline_log": [{"date": "01/01/2026", "time": "10:00:00",
                             "name": "Server", "ip": "192.168.1.1",
                             "group": "Server", "duration": "00:01:00"}],
        }
        app.load_from(json.dumps(old))
        self.assertEqual(len(app.hosts), 1)
        self.assertEqual(app.hosts[0]["name"], "Server")
        self.assertEqual(app.delay.get(), 5)
        self.assertEqual(app.alarm_dur.get(), 7)
        self.assertTrue(app.dark_mode.get())
        self.assertFalse(app.col_show["ttl"].get())
        self.assertEqual(app.runtime_cfg["delay"], 5)

    def test_dump_roundtrip(self):
        app = make_app()
        app.hosts = [{"name": "Cam", "ip": "10.0.0.2", "group": "CCTV",
                      "user": "", "pwd": core.xor("pw")}]
        app.state.down_since["10.0.0.2"] = 1234
        app.state.down_accum["10.0.0.2"] = 60
        app.offline_log = [{"date": "01/01/2026", "time": "10:00:00",
                            "name": "Cam", "ip": "10.0.0.2", "group": "CCTV",
                            "duration": "00:02:00"}]
        app.state.offline_log = app.offline_log
        text = app.dump()
        data = json.loads(text)
        self.assertEqual(data["version"], gui_app.APP_VERSION)
        self.assertFalse(data["hosts"][0]["timer_paused"])
        self.assertEqual(data["hosts"][0]["down_accum"], 60)

        app2 = make_app()
        app2.load_from(text)
        self.assertEqual(app2.hosts[0]["ip"], "10.0.0.2")
        self.assertIn("10.0.0.2", app2.state.down_since)
        self.assertIs(app2.status, app2.state.status)
        self.assertIs(app2.down_since, app2.state.down_since)


class TestGuiTable(unittest.TestCase):
    def setUp(self):
        self.app = make_app()
        self.app.hosts = [
            {"name": "Server B", "ip": "192.168.1.10", "group": "Server"},
            {"name": "Server A", "ip": "192.168.1.2", "group": "Server"},
            {"name": "Cam Lobby", "ip": "192.168.1.20", "group": "CCTV"},
        ]
        self.app.status.update({
            "192.168.1.10": {"up": True, "latency": 5, "time": "5", "ttl": "64", "ket": "OK - Host aktif"},
            "192.168.1.2": {"up": False, "latency": None, "time": "-", "ttl": "-", "ket": "DOWN - Host tidak merespon"},
            "192.168.1.20": {"up": True, "latency": 20, "time": "20", "ttl": "64", "ket": "OK - Host aktif"},
        })
        self.app.state.down_since["192.168.1.2"] = 1000
        self.app.state.down_accum["192.168.1.2"] = 0

    def test_visible_filter_and_sort(self):
        app = self.app
        names = [h["name"] for h in app.visible_hosts()]
        self.assertEqual(names, ["Cam Lobby", "Server A", "Server B"])
        app.sort_column = "ip"
        ips = [h["ip"] for h in app.visible_hosts()]
        self.assertEqual(ips, ["192.168.1.2", "192.168.1.10", "192.168.1.20"])
        app.show_mode.set("down")
        self.assertEqual([h["name"] for h in app.visible_hosts()], ["Server A"])
        app.show_mode.set("all")
        app.search_var.set("cam")
        self.assertEqual([h["name"] for h in app.visible_hosts()], ["Cam Lobby"])

    def test_refresh_rows_values(self):
        app = self.app
        app.refresh_rows()
        self.assertEqual(set(app.tv.get_children()),
                         {"192.168.1.10", "192.168.1.2", "192.168.1.20"})
        values = app.tv.item("192.168.1.2", "values")
        mapping = dict(zip(gui_app.COLUMN_IDS, values))
        self.assertIn("DOWN", mapping["status"])
        self.assertEqual(mapping["time"], "-")
        self.assertIn("Host tidak merespon", mapping["ket"])

        app.show_mode.set("down")
        app.refresh_rows()
        self.assertEqual(set(app.tv.get_children()), {"192.168.1.2"})
        app.show_mode.set("all")
        app.checked.add("192.168.1.10")
        app.refresh_rows()
        self.assertIn("sel", app.tv.item("192.168.1.10")["tags"])

    def test_recap_rows_filter(self):
        app = self.app
        app.offline_log = [
            {"date": "01/12/2026", "time": "08:00:00", "name": "Server B",
             "ip": "192.168.1.10", "group": "Server", "duration": "00:05:00",
             "duration_s": 300, "note": "listrik"},
            {"date": "02/12/2026", "time": "09:00:00", "name": "Cam Lobby",
             "ip": "192.168.1.20", "group": "CCTV", "duration": "00:01:00",
             "duration_s": 60, "note": ""},
        ]
        app.state.offline_log = app.offline_log
        app.recap_date_var = FakeVar("Semua Tanggal")
        app.recap_group_var = FakeVar("Semua Group")
        app.recap_search_var = FakeVar("")
        rows = app.recap_rows()
        self.assertEqual(len(rows), 3)  # 2 log + 1 sedang offline
        self.assertTrue(any(row["live"] for row in rows))
        app.recap_group_var.set("CCTV")
        rows = app.recap_rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["values"][2], "Cam Lobby")
        app.recap_group_var.set("Semua Group")
        app.recap_search_var.set("listrik")
        rows = app.recap_rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["values"][2], "Server B")


if __name__ == "__main__":
    unittest.main()
