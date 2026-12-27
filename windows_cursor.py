"""Windows cursor files and reversible per-user theme installation."""
from __future__ import annotations

import ctypes
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import winreg

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage

from models import CursorStyle, animation_params
from renderer import get_hotspot, render_cursor_surface

DATA_DIR = Path(os.environ["LOCALAPPDATA"]) / "CursorStudio"
CURSOR_KEY = r"Control Panel\Cursors"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_NAME = "CursorStudio"
LOGIN_FLAG = "--restore-size"
ROLES = {
    "default": "Arrow", "pointer": "Hand", "text": "IBeam", "wait": "Wait",
    "progress": "AppStarting", "crosshair": "Crosshair", "move": "SizeAll",
    "not-allowed": "No",
}
# Win32 OCR_* identifiers, keyed by the corresponding registry value.
SYSTEM_IDS = {
    "Arrow": 32512, "Hand": 32649, "IBeam": 32513, "Wait": 32514,
    "AppStarting": 32650, "Crosshair": 32515, "SizeAll": 32646, "No": 32648,
}
IMAGE_CURSOR = 2
LR_LOADFROMFILE = 0x0010

user32 = ctypes.WinDLL("user32", use_last_error=True)
user32.LoadImageW.argtypes = [
    ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_int, ctypes.c_int, ctypes.c_uint
]
user32.LoadImageW.restype = ctypes.c_void_p
user32.SetSystemCursor.argtypes = [ctypes.c_void_p, ctypes.c_uint]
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


def _load_cursor(path: Path) -> int:
    # Zero dimensions without LR_DEFAULTSIZE preserve the CUR/ANI frame size.
    handle = user32.LoadImageW(None, str(path), IMAGE_CURSOR, 0, 0, LR_LOADFROMFILE)
    if not handle:
        raise OSError(f"Windows에서 커서를 열 수 없습니다. {path.name}")
    return handle


def build_theme(style: CursorStyle, folder: Path) -> dict[str, Path]:
    folder.mkdir(parents=True, exist_ok=True)
    paths = {}
    for role, name in ROLES.items():
        ext, data = cursor_file(style, role)
        path = folder / (name + ext)
        path.write_bytes(data)
        user32.DestroyCursor(_load_cursor(path))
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


def _studio_paths(values, root):
    paths = {}
    for name, item in values.items():
        if not item:
            continue
        path = Path(item[0])
        folder = path.parent
        if (folder.parent == root and folder.name.startswith("theme-")
                and folder.name[6:].isdigit() and path.stem == name
                and path.suffix in (".cur", ".ani")):
            paths[name] = path
    return paths


def _install_native(paths):
    # Validate the whole set before changing any live pointer.
    handles = {}
    try:
        for name, path in paths.items():
            handles[name] = _load_cursor(path)
        for name in paths:
            # SetSystemCursor takes ownership of the non-shared handle.
            if not user32.SetSystemCursor(handles.pop(name), SYSTEM_IDS[name]):
                raise ctypes.WinError(ctypes.get_last_error())
    finally:
        for handle in handles.values():
            user32.DestroyCursor(handle)


def _write(key, values, root: Path):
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

    # The scheme reload can normalize every pointer to the Windows default.
    # Reinstall only our own files at native size, including during rollback.
    _install_native(_studio_paths(values, root))


def _login_command():
    exe = Path(sys.executable)
    if getattr(sys, "frozen", False):
        args = [exe]
    else:
        args = [exe.with_name("pythonw.exe"), Path(__file__).with_name("windows_app.py").absolute()]
    return subprocess.list2cmdline([*args, LOGIN_FLAG])


def login_enabled():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            command, kind = winreg.QueryValueEx(key, RUN_NAME)
    except FileNotFoundError:
        return False
    return kind == winreg.REG_SZ and command.endswith(" " + LOGIN_FLAG)


def set_login_enabled(enabled):
    if not enabled and not login_enabled():
        return
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, RUN_KEY, 0,
                            winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE) as key:
        if enabled:
            try:
                winreg.QueryValueEx(key, RUN_NAME)
            except FileNotFoundError:
                pass
            else:
                if not login_enabled():
                    raise ValueError("같은 이름의 다른 시작 프로그램이 있습니다.")
            command = _login_command()
            if len(command) > 260:
                raise ValueError("실행 파일을 경로가 더 짧은 폴더로 이동해 주세요.")
            winreg.SetValueEx(key, RUN_NAME, 0, winreg.REG_SZ, command)
        else:
            winreg.DeleteValue(key, RUN_NAME)


def restore_login_size(root: Path = DATA_DIR):
    """Reuse only the applied files. Never write the scheme, backup or draft styles."""
    if not login_enabled() or not (root / "previous.json").is_file():
        return False
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CURSOR_KEY) as key:
        paths = _studio_paths(_read(key), root)
    if set(paths) != set(SYSTEM_IDS) or len({p.parent for p in paths.values()}) != 1:
        return False
    if not all(path.is_file() for path in paths.values()):
        return False
    _install_native(paths)
    return True


def _switch(key, current, target, root: Path):
    try:
        _write(key, target, root)
    except Exception:
        _write(key, current, root)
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
        _switch(key, current, target, root)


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
        _switch(key, _read(key), previous, root)
    backup.unlink()
