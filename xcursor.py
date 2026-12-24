"""Pure-Python Xcursor binary writer and GNOME cursor theme installer."""
from __future__ import annotations

import os
import shutil
import struct
import subprocess
from pathlib import Path
from typing import Dict, List, Tuple

from models import CursorStyle
from renderer import get_hotspot, render_cursor_surface

XCURSOR_MAGIC = b"Xcur"
XCURSOR_HEADER_SIZE = 16
XCURSOR_VERSION = 0x00010000
XCURSOR_IMAGE_TYPE = 0xFFFD0002
XCURSOR_IMAGE_VERSION = 1

ICONS_DIR = Path.home() / ".local" / "share" / "icons"
LEGACY_ICONS_DIR = Path.home() / ".icons"

# Mapping from our logical roles to standard X11/Wayland/GNOME cursor filenames
ROLE_ALIASES: Dict[str, List[str]] = {
    "default": [
        "default",
        "left_ptr",
        "arrow",
        "top_left_arrow",
    ],
    "pointer": [
        "pointer",
        "hand",
        "hand1",
        "hand2",
        "pointing_hand",
        "openhand",
        "9d800788f1b08800ae810202380a0822",
        "e29285e634086352946a0e7090d73106",
    ],
    "text": [
        "text",
        "xterm",
        "ibeam",
    ],
    "wait": [
        "wait",
        "watch",
    ],
    "progress": [
        "progress",
        "left_ptr_watch",
        "half-busy",
        "00000000000000020006000e7e9ffc3f",
        "08e8e1c95fe2fc01f976f1e063a24ccd",
        "3ecb610c1bf2410f44200f48c40d3599",
    ],
    "crosshair": [
        "crosshair",
        "cross",
        "tcross",
        "plus",
    ],
    "move": [
        "move",
        "fleur",
        "all-scroll",
        "grab",
        "grabbing",
        "grabbed",
        "closedhand",
        "4498f0e0c1937ffe01fd06f973665830",
        "9081237383d90e509aa00f00170e968f",
    ],
    "not-allowed": [
        "not-allowed",
        "no-drop",
        "crossed_circle",
        "forbidden",
        "03b6e0fcb3499374a867c041f52298f0",
    ],
}


def write_xcursor(
    path: Path,
    frames: List[Tuple[int, int, int, int, int, bytes]],
) -> None:
    """Write a valid Xcursor binary file.

    Each item in `frames` is:
        (nominal_size, width, height, xhot, yhot, delay_ms, argb32_bytes)
    Note: `argb32_bytes` is little-endian premultiplied ARGB32 (identical to
    Cairo's FORMAT_ARGB32 memory layout on little-endian CPUs).
    """
    ntoc = len(frames)
    header = struct.pack(
        "<4sIII",
        XCURSOR_MAGIC,
        XCURSOR_HEADER_SIZE,
        XCURSOR_VERSION,
        ntoc,
    )

    toc_size = ntoc * 12
    offset = XCURSOR_HEADER_SIZE + toc_size
    toc_entries = []
    chunks = []

    for nominal_size, width, height, xhot, yhot, delay_ms, pixels in frames:
        toc_entries.append(
            struct.pack("<III", XCURSOR_IMAGE_TYPE, nominal_size, offset)
        )
        chunk_header = struct.pack(
            "<IIIIIIIII",
            36,  # image chunk header size
            XCURSOR_IMAGE_TYPE,
            nominal_size,
            XCURSOR_IMAGE_VERSION,
            width,
            height,
            xhot,
            yhot,
            delay_ms,
        )
        chunk = chunk_header + pixels
        chunks.append(chunk)
        offset += len(chunk)

    with open(path, "wb") as f:
        f.write(header)
        for entry in toc_entries:
            f.write(entry)
        for chunk in chunks:
            f.write(chunk)


def _animation_params(style: CursorStyle, role: str) -> Tuple[int, int]:
    """Return (frame_count, delay_ms) for a cursor role and style."""
    speed_delay = {
        "slow": 75,
        "normal": 48,
        "fast": 28,
    }.get(style.motion_speed, 48)

    if role in ("wait", "progress"):
        return (16, max(28, speed_delay))

    if style.motion == "none":
        return (1, 50)

    return (18, speed_delay)


def build_and_install_theme(style: CursorStyle) -> str:
    """Generate a full Xcursor theme for `style` and install it in ~/.local/share/icons/.
    Returns the installed theme directory name.
    """
    theme_name = style.slug()
    theme_dir = ICONS_DIR / theme_name
    cursors_dir = theme_dir / "cursors"

    if theme_dir.exists():
        shutil.rmtree(theme_dir)
    cursors_dir.mkdir(parents=True, exist_ok=True)

    # Generate multiple nominal sizes so HiDPI scaling (1x/2x) stays crisp!
    base_size = style.size
    sizes_to_build = sorted(set([24, 32, 48, 64, base_size, min(96, base_size * 2)]))

    for role, aliases in ROLE_ALIASES.items():
        frame_count, delay_ms = _animation_params(style, role)
        frames = []
        for sz in sizes_to_build:
            xhot, yhot = get_hotspot(role, sz)
            for i in range(frame_count):
                phase = i / frame_count
                surf = render_cursor_surface(style, sz, role=role, phase=phase)
                raw_bytes = bytes(surf.get_data())
                frames.append((sz, sz, sz, xhot, yhot, delay_ms, raw_bytes))

        primary = aliases[0]
        primary_path = cursors_dir / primary
        write_xcursor(primary_path, frames)

        for alias in aliases[1:]:
            link_path = cursors_dir / alias
            if link_path.exists() or link_path.is_symlink():
                link_path.unlink()
            os.symlink(primary, link_path)

    index_content = (
        "[Icon Theme]\n"
        f"Name={style.name}\n"
        "Comment=Generated by Cursor Studio\n"
        "Inherits=Yaru\n"
    )
    (theme_dir / "index.theme").write_text(index_content, encoding="utf-8")
    (theme_dir / "cursor.theme").write_text(
        f"[Icon Theme]\nName={style.name}\nInherits=Yaru\n",
        encoding="utf-8",
    )

    return theme_name


def apply_theme_to_system(style: CursorStyle) -> str:
    """Build, install, and activate `style` on GNOME/Ubuntu immediately."""
    theme_name = build_and_install_theme(style)

    # Force GNOME to reload even if re-applying the same theme name after editing
    subprocess.run(
        ["gsettings", "set", "org.gnome.desktop.interface", "cursor-theme", "Yaru"],
        check=False,
    )
    subprocess.run(
        ["gsettings", "set", "org.gnome.desktop.interface", "cursor-theme", theme_name],
        check=True,
    )
    subprocess.run(
        ["gsettings", "set", "org.gnome.desktop.interface", "cursor-size", str(style.size)],
        check=True,
    )

    # Also update ~/.icons/default/index.theme so XWayland apps pick it up nicely
    default_dir = LEGACY_ICONS_DIR / "default"
    default_dir.mkdir(parents=True, exist_ok=True)
    (default_dir / "index.theme").write_text(
        f"[Icon Theme]\nInherits={theme_name}\n",
        encoding="utf-8",
    )
    return theme_name


def reset_to_system_default() -> None:
    """Restore Ubuntu's default Yaru cursor theme (size 24)."""
    subprocess.run(
        ["gsettings", "set", "org.gnome.desktop.interface", "cursor-theme", "Yaru"],
        check=False,
    )
    subprocess.run(
        ["gsettings", "set", "org.gnome.desktop.interface", "cursor-size", "24"],
        check=False,
    )
    default_file = LEGACY_ICONS_DIR / "default" / "index.theme"
    if default_file.exists():
        default_file.write_text("[Icon Theme]\nInherits=Yaru\n", encoding="utf-8")


def get_current_system_cursor() -> Tuple[str, int]:
    """Read current GNOME cursor-theme and cursor-size."""
    try:
        theme = (
            subprocess.check_output(
                ["gsettings", "get", "org.gnome.desktop.interface", "cursor-theme"],
                text=True,
            )
            .strip()
            .strip("'\"")
        )
    except Exception:
        theme = "Yaru"
    try:
        size = int(
            subprocess.check_output(
                ["gsettings", "get", "org.gnome.desktop.interface", "cursor-size"],
                text=True,
            ).strip()
        )
    except Exception:
        size = 24
    return theme, size
