"""Windows integration tests. Never change the desktop's cursor scheme."""
from pathlib import Path
import ctypes as ct
import struct
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import uuid

if sys.platform != "win32":
    raise unittest.SkipTest("Windows only")

import winreg

from PySide6.QtWidgets import QApplication

from models import CursorStyle, SIZES, StyleStore, default_presets
from renderer import get_hotspot
from windows_app import Studio
import windows_cursor as wc


class IconInfo(ct.Structure):
    _fields_ = [
        ("icon", ct.c_int), ("x", ct.c_uint), ("y", ct.c_uint),
        ("mask", ct.c_void_p), ("color", ct.c_void_p),
    ]


def cursor_geometry(handle):
    """Inspect the actual Windows bitmap and hotspot, not just file headers."""
    info = IconInfo()
    if not wc.user32.GetIconInfo(ct.c_void_p(handle), ct.byref(info)):
        raise ct.WinError(ct.get_last_error())
    gdi = ct.WinDLL("gdi32", use_last_error=True)
    try:
        # BITMAP starts with bmType, bmWidth and bmHeight.
        bitmap = (ct.c_long * 8)()
        if not gdi.GetObjectW(ct.c_void_p(info.color), ct.sizeof(bitmap), bitmap):
            raise ct.WinError(ct.get_last_error())
        return bitmap[1], bitmap[2], info.x, info.y
    finally:
        for obj in (info.color, info.mask):
            if obj:
                gdi.DeleteObject(ct.c_void_p(obj))


class CursorFiles(unittest.TestCase):
    def test_windows_loads_all_presets(self):
        with TemporaryDirectory() as folder:
            for style in default_presets():
                with self.subTest(style=style.name):
                    paths = wc.build_theme(style, Path(folder))
                    self.assertEqual(set(paths), set(wc.ROLES.values()))

    def test_static_layout(self):
        for size in SIZES:
            ext, data = wc.cursor_file(CursorStyle(size=size), "pointer")
            self.assertEqual(ext, ".cur")
            self.assertEqual(struct.unpack_from("<3H", data), (0, 2, 1))
            self.assertEqual(struct.unpack_from("<2H", data, 10), get_hotspot("pointer", size))
            self.assertEqual(struct.unpack_from("<2i", data, 26), (size, size * 2))
            self.assertEqual(len(data), 62 + size * (size * 4 + 4 * ((size + 31) // 32)))
            self.assertTrue(data[62 + size * size * 4] & 128)

    def test_animation(self):
        for role, motion, count in [("wait", "none", 16), ("default", "pulse", 18)]:
            ext, data = wc.cursor_file(CursorStyle(motion=motion), role)
            self.assertEqual(ext, ".ani")
            self.assertEqual(struct.unpack_from("<4sI4s", data), (b"RIFF", len(data) - 8, b"ACON"))
            self.assertEqual(struct.unpack_from("<9I", data, 20), (36, count, count, 0, 0, 0, 0, 3, 1))
            self.assertEqual(data[64:68], b"fram")
            offset = 68
            frames = []
            for _ in range(count):
                tag, length = struct.unpack_from("<4sI", data, offset)
                self.assertEqual(tag, b"icon")
                frames.append(data[offset + 8:offset + 8 + length])
                offset += 8 + length + length % 2
            self.assertEqual(offset, len(data))
            self.assertNotEqual(frames[0], frames[1])


class Installation(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "테스트 폴더"
        # Exercise real Windows registry I/O in an isolated disposable key.
        path = "Software\\CursorStudioTest-" + uuid.uuid4().hex
        self.addCleanup(winreg.DeleteKey, winreg.HKEY_CURRENT_USER, path)
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, path) as key:
            winreg.SetValueEx(key, "Arrow", 0, winreg.REG_EXPAND_SZ, r"%SystemRoot%\Cursors\aero_arrow.cur")
            winreg.SetValueEx(key, "Hand", 0, winreg.REG_SZ, "")
            winreg.SetValueEx(key, "Other", 0, winreg.REG_DWORD, 7)
            self.initial = wc._read(key)
        self.enterContext(patch.object(wc, "CURSOR_KEY", path))
        self.enterContext(patch.object(wc, "RUN_KEY", path))
        self.reload = self.enterContext(patch.object(wc.user32, "SystemParametersInfoW", return_value=1))
        self.installed = {}
        self.install = self.enterContext(patch.object(
            wc.user32, "SetSystemCursor", side_effect=self.capture_cursor
        ))

    def capture_cursor(self, handle, cursor_id):
        try:
            self.installed[cursor_id] = cursor_geometry(handle)
            return 1
        finally:
            wc.user32.DestroyCursor(handle)

    def test_live_sizes_and_hotspots(self):
        for size in SIZES:
            for motion in ("none", "orbit"):
                with self.subTest(size=size, motion=motion):
                    self.installed.clear()
                    wc.apply_theme(CursorStyle(size=size, motion=motion), self.root)
                    expected = {wc.SYSTEM_IDS[name]: (size, size, *get_hotspot(role, size))
                                for role, name in wc.ROLES.items()}
                    self.assertEqual(self.installed, expected)
        self.install.reset_mock()
        wc.restore_theme(self.root)
        self.install.assert_not_called()

    def test_partial_install_rolls_back_size(self):
        wc.apply_theme(CursorStyle(size=24), self.root)
        original = self.installed.copy()

        def fail_second(handle, cursor_id):
            self.capture_cursor(handle, cursor_id)
            return int(self.install.call_count != 2)

        self.install.reset_mock()
        self.install.side_effect = fail_second
        with self.assertRaises(OSError):
            wc.apply_theme(CursorStyle(size=64), self.root)
        self.assertEqual(self.installed, original)

    def test_reapply_and_restore(self):
        with wc._open_key() as key:
            wc.apply_theme(default_presets()[0], self.root)
            first = wc._read(key)
            wc.apply_theme(CursorStyle(), self.root)
            second = wc._read(key)
            self.assertNotEqual(first["Wait"], second["Wait"])
            self.assertTrue(Path(second["Arrow"][0]).is_file())
            wc.restore_theme(self.root)
            self.assertEqual(wc._read(key), self.initial)
            self.assertEqual(winreg.QueryValueEx(key, "Other")[0], 7)
            self.assertFalse((self.root / "previous.json").exists())
            self.assertEqual(self.reload.call_count, 3)

    def test_failed_reload_rolls_back(self):
        self.reload.side_effect = [0, 1]
        with self.assertRaises(OSError):
            wc.apply_theme(CursorStyle(), self.root)
        with wc._open_key() as key:
            self.assertEqual(wc._read(key), self.initial)

    def test_login_reuses_applied_files_and_leaves_settings_alone(self):
        wc.apply_theme(CursorStyle(size=24, motion="orbit"), self.root)
        applied = self.installed.copy()
        self.installed.clear()
        backup = (self.root / "previous.json").read_bytes()
        self.assertFalse(wc.restore_login_size(self.root))
        wc.set_login_enabled(True)
        with wc._open_key() as key:
            self.assertEqual(winreg.QueryValueEx(key, wc.RUN_NAME)[0], wc._login_command())
            before = wc._read(key)
            self.assertTrue(wc.restore_login_size(self.root))
            self.assertEqual(wc._read(key), before)
        self.assertEqual(self.installed, applied)
        self.assertEqual((self.root / "previous.json").read_bytes(), backup)
        self.assertFalse((self.root / "styles.json").exists())
        self.assertEqual(self.reload.call_count, 1)
        wc.set_login_enabled(False)
        self.assertFalse(wc.login_enabled())

    def test_login_skips_external_scheme_or_missing_file(self):
        wc.set_login_enabled(True)
        self.assertFalse(wc.restore_login_size(self.root))
        wc.apply_theme(CursorStyle(), self.root)
        self.install.reset_mock()
        with wc._open_key() as key:
            arrow, kind = winreg.QueryValueEx(key, "Arrow")
            winreg.SetValueEx(key, "Arrow", 0, kind, "custom.cur")
            self.assertFalse(wc.restore_login_size(self.root))
            winreg.SetValueEx(key, "Arrow", 0, kind, arrow)
            Path(arrow).unlink()
            self.assertFalse(wc.restore_login_size(self.root))
        self.install.assert_not_called()

    def test_login_leaves_unrelated_startup_entry_alone(self):
        with wc._open_key() as key:
            winreg.SetValueEx(key, wc.RUN_NAME, 0, winreg.REG_SZ, "other.exe")
            with self.assertRaises(ValueError):
                wc.set_login_enabled(True)
            wc.set_login_enabled(False)
            self.assertEqual(winreg.QueryValueEx(key, wc.RUN_NAME)[0], "other.exe")

    def test_editor(self):
        app = QApplication.instance() or QApplication([])
        window = Studio(self.root)
        self.assertEqual(window.items.count(), 11)
        self.assertFalse(window.restore.isEnabled())
        self.assertEqual(self.reload.call_count, 0)
        window.create(True)
        window.sizes.button(4).click()
        window.role_group.button(3).click()
        window.combos["shape"].setCurrentIndex(7)
        window.checks["shadow"].click()
        app.processEvents()
        self.assertEqual(window.preview.role, "wait")
        saved = StyleStore(self.root / "styles.json").styles[-1]
        self.assertEqual((saved.size, saved.shape, saved.shadow), (64, "diamond", False))
        window.switch(False)
        self.assertTrue(window.restore.isEnabled())
        window.keep_size.toggle()
        self.assertTrue(wc.login_enabled())
        window.keep_size.click()
        self.assertFalse(wc.login_enabled())
        window.keep_size.click()
        self.assertTrue(wc.login_enabled())
        window.restore.click()
        self.assertFalse(wc.login_enabled())
        self.assertFalse(window.restore.isEnabled())
        window.close()


if __name__ == "__main__":
    unittest.main()
