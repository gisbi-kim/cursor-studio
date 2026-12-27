"""Portable cape checks and mocked macOS state transitions."""
from pathlib import Path
import plistlib
import struct
import tempfile
import unittest
from unittest.mock import patch

import macos_cursor as mac
from models import default_presets, animation_params
from renderer import get_hotspot


class MacTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.enterContext(patch.object(mac, "LOGIN_FILE", self.root / "login.plist"))

    def test_export(self):
        for style in default_presets():
            path = self.root / "테마.cape"
            mac.export_cape(style, path)
            entries = plistlib.loads(path.read_bytes())["Cursors"]
            self.assertNotIn("com.apple.coregraphics.Wait", entries)
            self.assertEqual(len(mac.NAMES), 7)
            for role, names in mac.NAMES.items():
                count, delay = animation_params(style, role)
                item = entries[names[0]]
                self.assertEqual(item, entries[names[-1]])
                self.assertEqual((item["HotSpotX"], item["HotSpotY"]), get_hotspot(role, style.size))
                self.assertEqual((item["FrameCount"], item["FrameDuration"]), (count, delay / 1000))
                self.assertEqual(len(item["Representations"]), 2)
                for scale, png in enumerate(item["Representations"], 1):
                    self.assertEqual(png[:4], b"\x89PNG")
                    size = style.size * scale
                    self.assertEqual(struct.unpack_from(">2I", png, 16), (size, size * count))

    def test_apply_and_restore(self):
        for arrow in mac.NAMES["default"]:
            state = {arrow: {"original": True}}
            def native(action, entries):
                if action == "snapshot":
                    return state.copy()
                state.update(entries)
                return dict.fromkeys(entries, True)
            with patch.object(mac, "_native", native):
                self.assertEqual(mac.apply_theme(default_presets()[0], self.root), 1)
                self.assertEqual(mac.apply_theme(default_presets()[3], self.root), 1)
                self.assertEqual(state[arrow]["PointsWide"], 40)
                mac.set_login_enabled(True)
                self.assertIn(mac.LOGIN_FLAG, plistlib.loads(mac.LOGIN_FILE.read_bytes())["ProgramArguments"])
                mac.restore_login_size(self.root)
                mac.set_login_enabled(False)
                self.assertFalse(mac.login_enabled())
                mac.restore_theme(self.root)
                self.assertEqual(state, {arrow: {"original": True}})

    def test_missing_arrow_stops_before_install(self):
        with patch.object(mac, "_native", return_value={}) as native:
            with self.assertRaises(OSError):
                mac.apply_theme(default_presets()[0], self.root)
            self.assertEqual(native.call_count, 1)

    def test_failed_verification_rolls_back(self):
        initial = {mac.NAMES["default"][0]: {"original": True}}
        with patch.object(mac, "_native", side_effect=[initial, {}, initial]) as native:
            with self.assertRaises(OSError):
                mac.apply_theme(default_presets()[0], self.root)
            native.assert_called_with("install", initial)


if __name__ == "__main__":
    unittest.main()
