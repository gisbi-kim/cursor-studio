"""macOS cursor themes, native registration and optional per-user login restore."""
from __future__ import annotations

from io import BytesIO
from pathlib import Path
import plistlib
import subprocess
import sys
import tempfile

import cairo

from models import CursorStyle, animation_params
from renderer import get_hotspot, render_cursor_surface

DATA_DIR = Path.home() / "Library/Application Support/Cursor Studio"
LOGIN_FLAG = "--restore-size"
LABEL = "dev.gskim.cursorstudio.restore"
LOGIN_FILE = Path.home() / "Library/LaunchAgents" / (LABEL + ".plist")
HELPER = (Path(sys.executable).parent if getattr(sys, "frozen", False)
          else Path(__file__).parent / "build") / "cursor-helper"

# Newer macOS versions draw the arrow and I-beam under the S names.
NAMES = {
    "default": ("com.apple.coregraphics.ArrowS", "com.apple.coregraphics.Arrow"),
    "pointer": ("com.apple.cursor.13",),
    "text": ("com.apple.coregraphics.IBeamS", "com.apple.coregraphics.IBeam"),
    # macOS 15 accepts replacement of Wait but rejects re-registering its
    # original 30-frame beachball. Keep it system-owned, even in exports.
    "progress": ("com.apple.cursor.4",),
    "crosshair": ("com.apple.cursor.7",),
    "move": ("com.apple.coregraphics.Move",),
    "not-allowed": ("com.apple.cursor.3",),
}


def _strip(style, role, count, scale):
    size = style.size * scale
    image = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size * count)
    ctx = cairo.Context(image)
    for n in range(count):
        ctx.set_source_surface(render_cursor_surface(style, size, role, n / count), 0, n * size)
        ctx.paint()
    data = BytesIO()
    image.write_to_png(data)
    return data.getvalue()


def cape(style: CursorStyle):
    cursors = {}
    for role, names in NAMES.items():
        count, delay = animation_params(style, role)
        x, y = get_hotspot(role, style.size)
        entry = dict(FrameCount=count, FrameDuration=delay / 1000,
                     PointsWide=style.size, PointsHigh=style.size, HotSpotX=x, HotSpotY=y,
                     Representations=[_strip(style, role, count, scale) for scale in (1, 2)])
        for name in names:
            cursors[name] = entry
    return dict(Version=2.0, MinimumVersion=2.0, CapeVersion=1.0, Cloud=False, HiDPI=True,
                Author="Cursor Studio", CapeName=style.name,
                Identifier="dev.gskim." + style.slug(), Cursors=cursors)


def _save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = plistlib.dumps(data, fmt=plistlib.FMT_BINARY)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        temp.write(payload)
    Path(temp.name).replace(path)


def export_cape(style, filename):
    _save(Path(filename), cape(style))


def _native(action, entries):
    try:
        result = subprocess.run([str(HELPER), action], input=plistlib.dumps(entries),
                                capture_output=True, check=True, timeout=20)
        return plistlib.loads(result.stdout)
    except (subprocess.SubprocessError, OSError, plistlib.InvalidFileException) as exc:
        raise OSError("이 macOS에서 시스템 커서에 접근하지 못했습니다. "
                      "테마 내보내기(.cape)를 사용할 수 있습니다.") from exc


def apply_theme(style, root=DATA_DIR):
    theme = cape(style)
    requested = theme["Cursors"]
    current = _native("snapshot", list(requested))
    # Never change a role we cannot back up. Prefer the new alias where available.
    chosen = {}
    for names in NAMES.values():
        for name in names:
            if name in current:
                chosen[name] = requested[name]
                break
    if not set(chosen).intersection(NAMES["default"]):
        raise OSError("기본 화살표를 백업할 수 없어 적용을 중단했습니다. .cape로 내보낼 수 있습니다.")
    backup = root / "previous.cape"
    previous = plistlib.loads(backup.read_bytes()) if backup.exists() else {}
    for name in chosen:
        previous.setdefault(name, current[name])
    _save(backup, previous)
    try:
        verified = _native("install", chosen)
        if not set(verified).intersection(NAMES["default"]):
            raise OSError("macOS가 기본 화살표 변경을 허용하지 않았습니다. .cape로 내보낼 수 있습니다.")
        # Only reapply roles that the system accepted at login.
        _save(root / "active.cape", {name: chosen[name] for name in verified})
    except OSError:
        _native("install", {name: current[name] for name in chosen})
        raise
    return len(verified)


def restore_theme(root=DATA_DIR):
    backup = root / "previous.cape"
    previous = plistlib.loads(backup.read_bytes())
    if set(_native("install", previous)) != set(previous):
        raise OSError("일부 포인터를 복원하지 못했습니다. 백업을 유지했습니다.")
    (root / "active.cape").unlink(missing_ok=True)
    backup.unlink()


def login_enabled():
    return LOGIN_FILE.is_file()


def set_login_enabled(enabled):
    if enabled:
        args = [sys.executable]
        if not getattr(sys, "frozen", False):
            args.append(str(Path(__file__).with_name("studio_app.py").resolve()))
        _save(LOGIN_FILE, dict(Label=LABEL, ProgramArguments=args + [LOGIN_FLAG],
                              RunAtLoad=True, LimitLoadToSessionType="Aqua"))
    else:
        LOGIN_FILE.unlink(missing_ok=True)


def restore_login_size(root=DATA_DIR):
    active = root / "active.cape"
    if login_enabled() and active.is_file() and (root / "previous.cape").is_file():
        _native("install", plistlib.loads(active.read_bytes()))
