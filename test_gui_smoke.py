# -*- coding: utf-8 -*-
"""Smoke test GUI: jalankan App dengan stub Tkinter headless.

Tujuannya menangkap error runtime yang tidak terlihat oleh static analysis:
atribut yang belum dibuat, callback yang salah tanda tangan, dan alur
inisialisasi/monitor/timer.
"""
import os
import sys
import tempfile
import time
import unittest


class FakeVar:
    def __init__(self, master=None, value=None, **kwargs):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value

    def trace_add(self, *_args):
        return "trace-id"


class FakeWidget:
    _registry = []

    def __init__(self, master=None, *args, **kwargs):
        self.master = master
        self.options = {}
        self.children = []
        self.bindings = {}
        self._text = kwargs.get("text", "")
        self._bg = kwargs.get("bg", "#ffffff")
        self._fg = kwargs.get("fg", "#000000")
        self._exists = True
        self._state = "normal"
        self._tags = {}
        self._items = {}
        self.configure(**kwargs)
        if master is not None and hasattr(master, "children"):
            master.children.append(self)

    def configure(self, **kwargs):
        self.options.update(kwargs)
        if "text" in kwargs:
            self._text = kwargs["text"]
        if "bg" in kwargs:
            self._bg = kwargs["bg"]
        if "fg" in kwargs:
            self._fg = kwargs["fg"]
        return None

    config = configure

    def cget(self, key):
        if key == "bg":
            return self._bg
        if key == "fg":
            return self._fg
        if key == "text":
            return self._text
        return self.options.get(key, "")

    def __setitem__(self, key, value):
        self.options[key] = value
        if key == "text":
            self._text = value
        if key == "bg":
            self._bg = value
        if key == "fg":
            self._fg = value
        if key == "displaycolumns":
            self.options[key] = list(value)

    def __getitem__(self, key):
        return self.options.get(key, "")

    def pack(self, *args, **kwargs):
        self.options["pack"] = (args, kwargs)

    def pack_forget(self):
        pass

    def pack_propagate(self, value):
        pass

    def grid(self, *args, **kwargs):
        self.options["grid"] = (args, kwargs)

    def grid_columnconfigure(self, *args, **kwargs):
        pass

    def grid_rowconfigure(self, *args, **kwargs):
        pass

    def grid_propagate(self, value):
        pass

    def place(self, *args, **kwargs):
        pass

    def bind(self, sequence, callback=None, *args):
        self.bindings[sequence] = callback
        return "bind-id"

    def unbind(self, sequence):
        self.bindings.pop(sequence, None)

    def after(self, _delay, callback=None, *args):
        if callback:
            self._scheduled = callback
        return "after-id"

    def after_cancel(self, _job):
        pass

    def winfo_children(self):
        return list(self.children)

    def winfo_class(self):
        return type(self).__name__

    def winfo_exists(self):
        return self._exists

    def winfo_width(self):
        return 1000

    def winfo_height(self):
        return 700

    def winfo_reqheight(self):
        return 100

    def winfo_screenwidth(self):
        return 1920

    def winfo_screenheight(self):
        return 1080

    def winfo_rootx(self):
        return 100

    def winfo_rooty(self):
        return 100

    def focus_set(self):
        pass

    def focus_force(self):
        pass

    def selection_range(self, *args):
        pass

    def destroy(self):
        self._exists = False
        for child in list(self.children):
            child.destroy()

    def update_idletasks(self):
        pass

    def title(self, *args):
        pass

    def geometry(self, *args):
        pass

    def minsize(self, *args):
        pass

    def transient(self, *args):
        pass

    def grab_set(self):
        pass

    def grab_release(self):
        pass

    def protocol(self, *args):
        pass

    def attributes(self, *args):
        pass

    def iconphoto(self, *args):
        pass

    def report_callback_exception(self, *args):
        pass

    def resizable(self, *args):
        pass

    def withdraw(self):
        pass

    def deiconify(self):
        pass

    def clipboard_clear(self):
        pass

    def clipboard_append(self, text):
        pass

    def mainloop(self):
        pass


class FakeTk(FakeWidget):
    pass


class FakeToplevel(FakeWidget):
    pass


class FakeFrame(FakeWidget):
    pass


class FakeLabel(FakeWidget):
    pass


class FakeButton(FakeWidget):
    pass


class FakeEntry(FakeWidget):
    def __init__(self, master=None, *args, **kwargs):
        super().__init__(master, *args, **kwargs)
        self._value = ""

    def insert(self, index, value):
        self._value = value

    def get(self):
        return self._value

    def delete(self, *args):
        self._value = ""


class FakeText(FakeWidget):
    def __init__(self, master=None, *args, **kwargs):
        super().__init__(master, *args, **kwargs)
        self._value = ""
        self._state = "normal"

    def insert(self, index, value):
        self._value = value

    def get(self, *args):
        return self._value

    def delete(self, *args):
        self._value = ""

    def configure(self, **kwargs):
        if "state" in kwargs:
            self._state = kwargs["state"]
        return super().configure(**kwargs)

    config = configure


class FakePhotoImage:
    def __init__(self, width=64, height=64, **kwargs):
        self.width = width
        self.height = height
        self.pixels = {}

    def put(self, color, position):
        self.pixels[position] = color


class FakeCanvas(FakeWidget):
    def __init__(self, master=None, *args, **kwargs):
        super().__init__(master, *args, **kwargs)
        self.items = {}
        self._counter = 0

    def delete(self, *args):
        self.items.clear()

    def create_text(self, *args, **kwargs):
        self._counter += 1
        self.items[self._counter] = ("text", args, kwargs)
        return self._counter

    def create_line(self, *args, **kwargs):
        self._counter += 1
        self.items[self._counter] = ("line", args, kwargs)
        return self._counter

    def create_oval(self, *args, **kwargs):
        self._counter += 1
        self.items[self._counter] = ("oval", args, kwargs)
        return self._counter

    def create_polygon(self, *args, **kwargs):
        self._counter += 1
        self.items[self._counter] = ("polygon", args, kwargs)
        return self._counter

    def create_image(self, *args, **kwargs):
        self._counter += 1
        self.items[self._counter] = ("image", args, kwargs)
        return self._counter

    def bbox(self, item):
        if item in self.items:
            return (0, 0, 200, 20)
        return None


class FakeListbox(FakeWidget):
    def __init__(self, master=None, *args, **kwargs):
        super().__init__(master, *args, **kwargs)
        self._items = []

    def insert(self, index, value):
        if index == "end":
            self._items.append(value)
        else:
            self._items.insert(int(index), value)

    def delete(self, first, last=None):
        if first == 0 and (last == "end" or last is None):
            self._items = []
        else:
            self._items = self._items[: int(first)]

    def size(self):
        return len(self._items)

    def itemconfig(self, index, **kwargs):
        pass

    def yview(self, *args):
        pass

    def yview_moveto(self, *args):
        pass

    def set(self, *args):
        pass

    def curselection(self):
        return ()


class FakeMenu(FakeWidget):
    def __init__(self, master=None, *args, **kwargs):
        super().__init__(master, *args, **kwargs)
        self.entries = []

    def add_command(self, **kwargs):
        self.entries.append(("command", kwargs))

    def add_separator(self, **kwargs):
        self.entries.append(("separator", kwargs))

    def add_checkbutton(self, **kwargs):
        self.entries.append(("checkbutton", kwargs))

    def tk_popup(self, *args):
        pass

    def grab_release(self):
        pass


class FakeTreeview(FakeWidget):
    def __init__(self, master=None, *args, **kwargs):
        super().__init__(master, *args, **kwargs)
        self.rows = {}
        self._selection = ()
        self.headings = {}
        self.columns = kwargs.get("columns", ())
        self.displaycolumns = kwargs.get("displaycolumns", ())
        self.tags = {}

    def heading(self, cid, text=None, **kwargs):
        self.headings[cid] = text

    def column(self, *args, **kwargs):
        pass

    def insert(self, _parent, _index, iid=None, values=(), tags=()):
        self.rows[iid] = {"values": tuple(values), "tags": tuple(tags)}
        return iid

    def item(self, iid, option=None, **kwargs):
        if iid not in self.rows:
            self.rows[iid] = {"values": (), "tags": ()}
        if "values" in kwargs:
            self.rows[iid]["values"] = tuple(kwargs["values"])
        if "tags" in kwargs:
            self.rows[iid]["tags"] = tuple(kwargs["tags"])
        if option == "values":
            return self.rows[iid]["values"]
        if option == "tags":
            return self.rows[iid]["tags"]
        return self.rows[iid]

    def delete(self, *iids):
        for iid in iids:
            self.rows.pop(iid, None)

    def get_children(self):
        return tuple(self.rows)

    def selection(self):
        return self._selection

    def selection_set(self, items):
        self._selection = tuple(items)

    def identify_row(self, _y):
        return next(iter(self.rows), "")

    def identify_column(self, _x):
        return "#1"

    def identify(self, _region, _x, _y):
        return "cell"

    def tag_configure(self, name, **kwargs):
        self.tags[name] = kwargs

    def yview(self, *args):
        pass

    def xview(self, *args):
        pass

    def set(self, *args):
        pass


class FakeScrollbar(FakeWidget):
    def set(self, *args):
        pass

    def get(self):
        return (0.0, 1.0)


class FakeCombobox(FakeTreeview):
    def __init__(self, master=None, *args, **kwargs):
        super().__init__(master, *args, **kwargs)
        self.values = []
        self.current = ""

    def __setitem__(self, key, value):
        if key == "values":
            self.values = list(value)
        else:
            super().__setitem__(key, value)

    def __getitem__(self, key):
        if key == "values":
            return self.values
        return super().__getitem__(key)

    def set(self, value):
        self.current = value

    def get(self):
        return self.current


class FakeNotebook(FakeWidget):
    def add(self, child, **kwargs):
        self.children.append(child)


class FakeStyle:
    def __init__(self, master=None):
        self.configured = {}

    def theme_use(self, name):
        self.theme = name

    def configure(self, name, **kwargs):
        self.configured.setdefault(name, {}).update(kwargs)

    def map(self, name, **kwargs):
        self.configured.setdefault(name + ".map", {}).update(kwargs)


def install():
    import types

    tk = types.ModuleType("tkinter")
    tk.END = "end"
    tk.TclError = type("TclError", (Exception,), {})
    tk.BooleanVar = FakeVar
    tk.IntVar = FakeVar
    tk.StringVar = FakeVar
    tk.DoubleVar = FakeVar
    tk.Tk = FakeTk
    tk.Toplevel = FakeToplevel
    tk.Frame = FakeFrame
    tk.Label = FakeLabel
    tk.Button = FakeButton
    tk.Entry = FakeEntry
    tk.Text = FakeText
    tk.Canvas = FakeCanvas
    tk.Listbox = FakeListbox
    tk.Menu = FakeMenu
    tk.Radiobutton = FakeButton
    tk.Checkbutton = FakeButton
    tk.Spinbox = FakeEntry
    tk.Scale = FakeWidget
    tk.PhotoImage = FakePhotoImage
    tk.report_callback_exception = lambda *args: None

    ttk = types.ModuleType("tkinter.ttk")
    ttk.Treeview = FakeTreeview
    ttk.Scrollbar = FakeScrollbar
    ttk.Combobox = FakeCombobox
    ttk.Notebook = FakeNotebook
    ttk.Style = FakeStyle
    ttk.Separator = FakeFrame
    ttk.Progressbar = FakeWidget
    tk.ttk = ttk

    filedialog = types.ModuleType("tkinter.filedialog")
    filedialog.askopenfilename = lambda *a, **k: ""
    filedialog.asksaveasfilename = lambda *a, **k: ""
    messagebox = types.ModuleType("tkinter.messagebox")
    messagebox.showinfo = lambda *a, **k: None
    messagebox.showerror = lambda *a, **k: None
    messagebox.askyesno = lambda *a, **k: True

    sys.modules["tkinter"] = tk
    sys.modules["tkinter.ttk"] = ttk
    sys.modules["tkinter.filedialog"] = filedialog
    sys.modules["tkinter.messagebox"] = messagebox
    return tk


class TestGuiSmoke(unittest.TestCase):
    def setUp(self):
        install()
        for module in ("monitor_core", "gui_app"):
            sys.modules.pop(module, None)
        import monitor_core
        import gui_app
        self.core = monitor_core
        self.gui = gui_app
        self.tmp = tempfile.TemporaryDirectory()
        self.cfg = os.path.join(self.tmp.name, "cfg.json")
        os.environ["MONITORING_CANGGIH_CONFIG"] = self.cfg

    def tearDown(self):
        self.tmp.cleanup()
        os.environ.pop("MONITORING_CANGGIH_CONFIG", None)

    def test_app_initializes_and_builds(self):
        root = self.gui.tk.Tk()
        app = self.gui.App(root)
        self.assertEqual(app.root, root)
        self.assertTrue(hasattr(app, "tv"))
        self.assertTrue(app.monitor_paused is False)
        self.assertEqual(app.runtime_cfg["delay"], 3)
        self.assertTrue(app.running)
        # Tampilan awal
        self.assertEqual(app.lbl_total.cget("text"), "0")
        self.assertTrue(app.card_summary.winfo_exists())
        self.assertEqual(app.lbl_total.cget("text"), "0")
        self.assertEqual(app.lbl_up.cget("text"), "0")
        self.assertEqual(app.lbl_down.cget("text"), "0")
        app.quit()
        self.assertFalse(app.running)

    def test_hosts_render_and_interactions(self):
        root = self.gui.tk.Tk()
        app = self.gui.App(root)
        app.hosts = [
            {"name": "Server A", "ip": "192.168.1.1", "group": "Server"},
            {"name": "Cam A", "ip": "192.168.1.2", "group": "CCTV"},
        ]
        app.refresh_rows()
        self.assertEqual(len(app.tv.get_children()), 2)
        app.status["192.168.1.1"] = {
            "up": False, "latency": None, "time": "-", "ttl": "-",
            "ket": "DOWN - Host tidak merespon",
        }
        app.state.down_since["192.168.1.1"] = time.time() - 65
        app.refresh_rows()
        values = dict(zip(self.gui.COLUMN_IDS, app.tv.item("192.168.1.1", "values")))
        self.assertIn("DOWN", values["status"])
        self.assertTrue(values["down"].startswith("00:01:"))
        # Filter, search, sorting
        app.show_mode.set("down")
        app.refresh_rows()
        self.assertEqual(app.tv.get_children(), ("192.168.1.1",))
        app.show_mode.set("all")
        app.search_var.set("cam")
        app.refresh_rows()
        self.assertEqual(app.tv.get_children(), ("192.168.1.2",))
        app.search_var.set("")
        app.sort_by("ip")
        self.assertEqual(app.sort_column, "ip")
        app.quit()

    def test_dialogs_open(self):
        root = self.gui.tk.Tk()
        app = self.gui.App(root)
        app.hosts = [{"name": "Server A", "ip": "192.168.1.1", "group": "Server"}]
        app.status["192.168.1.1"] = {"up": True, "latency": 4,
                                      "time": "4", "ttl": "64", "ket": "OK"}
        for method in (app.show_recap, app.settings, app.about,
                       lambda: app.host_dialog(), lambda: app.host_dialog("192.168.1.1"),
                       lambda: app.show_host_detail("192.168.1.1"),
                       app.edit_doa, app.edit_caption,
                       lambda: app.edit_note("192.168.1.1")):
            method()
        self.assertIsNotNone(app.recap_dialog)
        self.assertEqual(len(app.recap_rows()), 0)
        app.quit()

    def test_offline_flow_and_recap(self):
        root = self.gui.tk.Tk()
        app = self.gui.App(root)
        host = {"name": "Server A", "ip": "192.168.1.1", "group": "Server"}
        app.hosts = [host]
        now = time.time()
        app.state.apply(host["ip"], host,
                        {"up": True, "latency": 3, "ket": "OK"}, now=now - 200)
        app.state.apply(host["ip"], host,
                        {"up": False, "latency": None, "ket": "DOWN"}, now=now - 100)
        events = app.state.apply(host["ip"], host,
                                 {"up": True, "latency": 3, "ket": "OK"}, now=now)
        self.assertEqual(events[0]["type"], "up")
        self.assertEqual(len(app.offline_log), 1)
        app.recap_date_var = FakeVar(value="Semua Tanggal")
        app.recap_group_var = FakeVar(value="Semua Group")
        app.recap_search_var = FakeVar(value="")
        rows = app.recap_rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["values"][2], "Server A")
        self.assertIn("last_down_dur", host)
        app.quit()

    def test_save_load_roundtrip(self):
        root = self.gui.tk.Tk()
        app = self.gui.App(root)
        app.hosts = [{"name": "Server A", "ip": "192.168.1.1", "group": "Server",
                      "user": "admin", "pwd": self.core.xor("pw")}]
        app.dark_mode.set(True)
        app.delay.set(7)
        self.assertTrue(app.save())
        app2 = self.gui.App(self.gui.tk.Tk())
        self.assertEqual(len(app2.hosts), 1)
        self.assertEqual(app2.delay.get(), 7)
        self.assertTrue(app2.dark_mode.get())
        app.quit()
        app2.quit()

    def test_theme_toggle_and_columns(self):
        root = self.gui.tk.Tk()
        app = self.gui.App(root)
        app.hosts = [{"name": "Server A", "ip": "192.168.1.1", "group": "Server"}]
        app.refresh_rows()
        app.toggle_theme()
        self.assertTrue(app.dark_mode.get())
        app.col_show["ttl"].set(False)
        app.apply_columns()
        self.assertNotIn("ttl", app.tv["displaycolumns"])
        app.toggle_theme()
        self.assertFalse(app.dark_mode.get())
        app.quit()


if __name__ == "__main__":
    unittest.main()
