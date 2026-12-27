"""Windows cursor files and reversible per-user theme installation."""
from __future__ import annotations

import ctypes
import json
import os
from pathlib import Path
import struct
import winreg

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage

from models import CursorStyle, animation_params
from renderer import get_hotspot, render_cursor_surface

DATA_DIR = Path(os.environ["LOCALAPPDATA"]) / "CursorStudio"
CURSOR_KEY = r"Control Panel\Cursors"
ROLES = {
    "default": "Arrow", "pointer": "Hand", "text": "IBeam", "wait": "Wait",
    "progress": "AppStarting", "crosshair": "Crosshair", "move": "SizeAll",
    "not-allowed": "No",
}

user32 = ctypes.WinDLL("user32", use_last_error=True)
user32.LoadCursorFromFileW.argtypes = [ctypes.c_wchar_p]
user32.LoadCursorFromFileW.restype = ctypes.c_void_p
user32.DestroyCursor.argtypes = [ctypes.c_void_p]
user32.SystemParametersInfoW.argtypes = [
    ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p, ctypes.c_uint
]


def frame(style: CursorStyle, size: int, role="default", phase=0.0) -> QImage:
    surface = render_cursor_surface(style, size, role, phase)
    return QImage(surface.get_data(), size, size, surface.get_stride(),
                  QImage.Format.Format_ARGB32_Premultiplied).copy()


def _cur(image: QImage, hotspot: tuple[int, int]) -> bytes:
    """Encode a single 32-bit DIB with straight BGRA and a padded 1-bit AND mask."""
    size = image.width()
    pixels = image.convertToFormat(QImage.Format.Format_ARGB32).flipped(Qt.Orientation.Vertical)
    bgra = bytes(pixels.constBits())
    stride = ((size + 31) // 32) * 4
    mask = bytearray(stride * size)
    for i, alpha in enumerate(bgra[3::4]):
        if alpha == 0:
            y, x = divmod(i, size)
            mask[y * stride + x // 8] |= 128 >> (x % 8)
    dib = struct.pack("<IiiHHIIiiII", 40, size, 2 * size, 1, 32, 0,
                      len(bgra), 0, 0, 0, 0) + bgra + mask
    return struct.pack("<HHHBBBBHHII", 0, 2, 1, size, size, 0, 0,
                       *hotspot, len(dib), 22) + dib


def _chunk(tag: bytes, data: bytes) -> bytes:
    return tag + struct.pack("<I", len(data)) + data + b"\0" * (len(data) % 2)


def cursor_file(style: CursorStyle, role: str) -> tuple[str, bytes]:
    count, delay = animation_params(style, role)
    hotspot = get_hotspot(role, style.size)
    frames = [_cur(frame(style, style.size, role, i / count), hotspot) for i in range(count)]
    if count == 1:
        return ".cur", frames[0]
    # ANI timing uses 1/60 second ticks. AF_ICON embeds complete CUR files.
    ticks = max(1, round(delay * 60 / 1000))
    header = struct.pack("<9I", 36, count, count, 0, 0, 0, 0, ticks, 1)
    icons = b"".join(_chunk(b"icon", data) for data in frames)
    return ".ani", _chunk(b"RIFF", b"ACON" + _chunk(b"anih", header)
                           + _chunk(b"LIST", b"fram" + icons))


def build_theme(style: CursorStyle, folder: Path) -> dict[str, Path]:
    folder.mkdir(parents=True, exist_ok=True)
    paths = {}
    for role, name in ROLES.items():
        ext, data = cursor_file(style, role)
        path = folder / (name + ext)
        path.write_bytes(data)
        handle = user32.LoadCursorFromFileW(str(path))
        if not handle:
            raise OSError(f"Windows에서 커서를 열 수 없습니다. {path.name}")
        user32.DestroyCursor(handle)
        paths[name] = path
    return paths


def _read(key):
    values = {}
    for name in ROLES.values():
        try:
            value, kind = winreg.QueryValueEx(key, name)
        except FileNotFoundError:
            values[name] = None
        else:
            if kind not in (winreg.REG_SZ, winreg.REG_EXPAND_SZ):
                raise ValueError(f"지원하지 않는 커서 설정입니다. {name}")
            values[name] = [value, kind]
    return values


def _write(key, values):
    for name in ROLES.values():
        item = values[name]
        if item is None:
            try:
                winreg.DeleteValue(key, name)
            except FileNotFoundError:
                pass
        else:
            winreg.SetValueEx(key, name, 0, item[1], item[0])
    # SPI_SETCURSORS, SPIF_SENDCHANGE
    if not user32.SystemParametersInfoW(0x0057, 0, None, 2):
        raise ctypes.WinError(ctypes.get_last_error())


def _switch(key, current, target):
    try:
        _write(key, target)
    except Exception:
        _write(key, current)
        raise


def _open_key():
    return winreg.OpenKey(winreg.HKEY_CURRENT_USER, CURSOR_KEY, 0,
                          winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE)


def apply_theme(style: CursorStyle, root: Path = DATA_DIR):
    with _open_key() as key:
        current = _read(key)
        # Never overwrite a file that the current scheme needs for rollback.
        used = {Path(os.path.expandvars(v[0])).parent for v in current.values() if v}
        folder = next(root / f"theme-{n}" for n in range(len(used) + 1)
                      if root / f"theme-{n}" not in used)
        paths = build_theme(style, folder)
        backup = root / "previous.json"
        if not backup.exists():
            tmp = backup.with_suffix(".tmp")
            tmp.write_text(json.dumps(current, ensure_ascii=False), encoding="utf-8")
            tmp.replace(backup)
        target = {name: [str(path), winreg.REG_SZ] for name, path in paths.items()}
        _switch(key, current, target)


def restore_theme(root: Path = DATA_DIR):
    backup = root / "previous.json"
    previous = json.loads(backup.read_text(encoding="utf-8"))
    if set(previous) != set(ROLES.values()) or any(
        v is not None and not (isinstance(v, list) and len(v) == 2
                               and isinstance(v[0], str)
                               and v[1] in (winreg.REG_SZ, winreg.REG_EXPAND_SZ))
        for v in previous.values()
    ):
        raise ValueError("기존 커서 백업을 확인해 주세요.")
    with _open_key() as key:
        _switch(key, _read(key), previous)
    backup.unlink()
