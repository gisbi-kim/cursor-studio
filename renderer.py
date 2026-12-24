"""Cairo-based vector renderer for customizable & animated cursors."""
from __future__ import annotations

import colorsys
import math
from typing import Tuple

import cairo

from models import CursorStyle


def hex_to_rgb(hex_color: str) -> Tuple[float, float, float]:
    h = hex_color.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) != 6:
        return (1.0, 1.0, 1.0)
    try:
        return (
            int(h[0:2], 16) / 255.0,
            int(h[2:4], 16) / 255.0,
            int(h[4:6], 16) / 255.0,
        )
    except ValueError:
        return (1.0, 1.0, 1.0)


def shift_hue(rgb: Tuple[float, float, float], delta_h: float) -> Tuple[float, float, float]:
    h, s, v = colorsys.rgb_to_hsv(*rgb)
    if s < 0.25:
        s = 0.85
    if v < 0.45:
        v = 0.95
    return colorsys.hsv_to_rgb((h + delta_h) % 1.0, s, v)


def _draw_arrow_path(ctx: cairo.Context, shape: str) -> None:
    """Draw normalized arrow path in a 32x32 coordinate space with tip at (4, 3)."""
    if shape == "classic":
        pts = [
            (4.0, 3.0),
            (4.0, 25.0),
            (9.8, 19.8),
            (13.8, 28.2),
            (17.2, 26.6),
            (13.2, 18.2),
            (20.5, 18.2),
        ]
        ctx.move_to(*pts[0])
        for p in pts[1:]:
            ctx.line_to(*p)
        ctx.close_path()

    elif shape == "modern":
        ctx.move_to(4.0, 3.0)
        ctx.line_to(7.8, 25.5)
        ctx.curve_to(8.0, 26.5, 9.2, 26.8, 9.9, 26.0)
        ctx.line_to(13.8, 20.6)
        ctx.line_to(18.2, 27.6)
        ctx.curve_to(18.8, 28.5, 20.0, 28.4, 20.6, 27.5)
        ctx.line_to(21.2, 26.5)
        ctx.curve_to(21.6, 25.8, 21.4, 25.0, 20.9, 24.3)
        ctx.line_to(16.6, 17.9)
        ctx.line_to(23.0, 16.4)
        ctx.curve_to(24.1, 16.1, 24.3, 14.7, 23.3, 14.0)
        ctx.close_path()

    elif shape == "rounded":
        ctx.move_to(4.6, 4.2)
        ctx.curve_to(3.8, 3.2, 4.8, 2.2, 6.0, 2.9)
        ctx.line_to(23.8, 13.6)
        ctx.curve_to(25.2, 14.5, 24.9, 16.6, 23.2, 17.0)
        ctx.line_to(15.6, 18.8)
        ctx.line_to(11.6, 25.4)
        ctx.curve_to(10.6, 27.0, 8.2, 26.5, 8.0, 24.6)
        ctx.close_path()

    elif shape == "cyber":
        # Sleek angular sci-fi chevron dart
        ctx.move_to(4.0, 3.0)
        ctx.line_to(25.5, 13.5)
        ctx.line_to(16.2, 16.2)
        ctx.line_to(22.5, 24.8)
        ctx.line_to(18.5, 27.2)
        ctx.line_to(12.8, 18.8)
        ctx.line_to(9.5, 26.5)
        ctx.close_path()

    elif shape == "minimal":
        # Pointer tip at (4, 3) leading into a crisp sleek ring/circle
        ctx.move_to(4.0, 3.0)
        ctx.line_to(14.5, 9.2)
        ctx.curve_to(19.5, 12.2, 21.0, 18.5, 17.5, 22.8)
        ctx.curve_to(14.0, 27.0, 7.6, 25.5, 6.0, 20.0)
        ctx.close_path()

    elif shape == "pixel":
        # Crisp 8-bit blocky pointer
        pixels = [
            (4, 3), (6, 3), (6, 5), (8, 5), (8, 7), (10, 7), (10, 9), (12, 9),
            (12, 11), (14, 11), (14, 13), (16, 13), (16, 15), (18, 15), (18, 17),
            (20, 17), (20, 19), (14, 19), (14, 21), (16, 21), (16, 25), (18, 25),
            (18, 27), (14, 27), (14, 25), (12, 25), (12, 21), (10, 21), (10, 19),
            (8, 19), (8, 21), (6, 21), (6, 23), (4, 23),
        ]
        ctx.move_to(*pixels[0])
        for px, py in pixels[1:]:
            ctx.line_to(px, py)
        ctx.close_path()

    elif shape == "star":
        # Stylized comet-star pointer with sharp top-left tip at (4, 3)
        ctx.move_to(4.0, 3.0)
        ctx.line_to(14.8, 10.2)
        ctx.line_to(24.0, 9.2)
        ctx.line_to(18.0, 16.5)
        ctx.line_to(22.5, 25.2)
        ctx.line_to(13.6, 21.4)
        ctx.line_to(7.5, 26.8)
        ctx.line_to(8.8, 17.2)
        ctx.close_path()

    elif shape == "diamond":
        # Faceted crystal shard pointing to (4, 3)
        ctx.move_to(4.0, 3.0)
        ctx.line_to(19.5, 9.5)
        ctx.line_to(25.5, 23.5)
        ctx.line_to(11.5, 19.5)
        ctx.close_path()

    elif shape == "heart":
        # Tilted heart pointer with sharp top-left tip at (4, 3)
        ctx.move_to(4.0, 3.0)
        ctx.curve_to(12.5, 3.5, 21.0, 6.5, 23.2, 12.2)
        ctx.curve_to(24.8, 16.4, 21.5, 20.8, 17.4, 19.8)
        ctx.curve_to(19.8, 23.5, 15.8, 27.2, 11.6, 25.6)
        ctx.curve_to(6.2, 23.4, 4.2, 13.5, 4.0, 3.0)
        ctx.close_path()

    elif shape == "sword":
        # Diagonal fantasy sword pointing top-left at (4, 3)
        ctx.move_to(4.0, 3.0)
        ctx.line_to(11.2, 5.2)
        ctx.line_to(21.0, 15.0)
        ctx.line_to(24.2, 12.6)
        ctx.line_to(26.0, 14.4)
        ctx.line_to(22.6, 17.8)
        ctx.line_to(27.5, 22.8)
        ctx.line_to(24.5, 25.8)
        ctx.line_to(19.6, 20.8)
        ctx.line_to(16.2, 24.2)
        ctx.line_to(14.4, 22.4)
        ctx.line_to(16.8, 19.2)
        ctx.line_to(6.8, 9.2)
        ctx.close_path()

    else:
        _draw_arrow_path(ctx, "modern")


def _draw_hand_path(ctx: cairo.Context) -> None:
    """Pointer/hand cursor with fingertip hotspot at (11, 3)."""
    ctx.move_to(9.5, 4.5)
    ctx.curve_to(9.5, 2.6, 12.8, 2.6, 12.8, 4.5)
    ctx.line_to(12.8, 12.0)
    # Middle finger
    ctx.curve_to(12.8, 10.4, 16.0, 10.4, 16.0, 12.0)
    ctx.line_to(16.0, 13.0)
    # Ring finger
    ctx.curve_to(16.0, 11.4, 19.2, 11.4, 19.2, 13.0)
    ctx.line_to(19.2, 14.2)
    # Pinky
    ctx.curve_to(19.2, 12.8, 22.2, 12.8, 22.2, 14.5)
    ctx.line_to(22.2, 20.5)
    ctx.curve_to(22.2, 25.2, 18.8, 28.0, 14.2, 28.0)
    ctx.curve_to(10.2, 28.0, 7.8, 25.5, 6.2, 22.0)
    ctx.line_to(4.2, 17.5)
    ctx.curve_to(3.5, 15.8, 5.5, 14.4, 7.0, 15.8)
    ctx.line_to(9.5, 18.0)
    ctx.close_path()


def _draw_text_path(ctx: cairo.Context) -> None:
    """I-beam cursor centered at (16, 16)."""
    ctx.move_to(11.0, 5.0)
    ctx.line_to(21.0, 5.0)
    ctx.line_to(21.0, 7.6)
    ctx.line_to(17.4, 7.6)
    ctx.line_to(17.4, 24.4)
    ctx.line_to(21.0, 24.4)
    ctx.line_to(21.0, 27.0)
    ctx.line_to(11.0, 27.0)
    ctx.line_to(11.0, 24.4)
    ctx.line_to(14.6, 24.4)
    ctx.line_to(14.6, 7.6)
    ctx.line_to(11.0, 7.6)
    ctx.close_path()


def _draw_crosshair_path(ctx: cairo.Context) -> None:
    """Crosshair centered at (16, 16)."""
    for x, y, w, h in [
        (14.6, 4.0, 2.8, 8.5),
        (14.6, 19.5, 2.8, 8.5),
        (4.0, 14.6, 8.5, 2.8),
        (19.5, 14.6, 8.5, 2.8),
    ]:
        ctx.rectangle(x, y, w, h)


def _draw_move_path(ctx: cairo.Context) -> None:
    """4-way move arrows centered at (16, 16)."""
    pts = [
        (16, 3), (20.5, 8.5), (17.6, 8.5), (17.6, 14.4),
        (23.5, 14.4), (23.5, 11.5), (29, 16), (23.5, 20.5),
        (23.5, 17.6), (17.6, 17.6), (17.6, 23.5), (20.5, 23.5),
        (16, 29), (11.5, 23.5), (14.4, 23.5), (14.4, 17.6),
        (8.5, 17.6), (8.5, 20.5), (3, 16), (8.5, 11.5),
        (8.5, 14.4), (14.4, 14.4), (14.4, 8.5), (11.5, 8.5),
    ]
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    ctx.close_path()


def _draw_not_allowed_path(ctx: cairo.Context) -> None:
    ctx.arc(16.0, 16.0, 10.5, 0, math.tau)


def _apply_fill_and_stroke(
    ctx: cairo.Context,
    style: CursorStyle,
    fill_rgb: Tuple[float, float, float],
    grad_rgb: Tuple[float, float, float],
    outline_rgb: Tuple[float, float, float],
    accent_rgb: Tuple[float, float, float],
    glow_boost: float,
    shimmer_phase: float,
    draw_path_fn,
) -> None:
    # 1. Drop shadow
    if style.shadow:
        ctx.save()
        ctx.translate(1.3, 1.8)
        draw_path_fn(ctx)
        ctx.set_source_rgba(0.0, 0.0, 0.0, 0.32)
        ctx.fill()
        ctx.restore()

    # 2. Outer Glow (layered soft strokes)
    glow_strength = max(0.0, min(1.5, style.glow * glow_boost))
    if glow_strength > 0.02:
        ctx.save()
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for radius, alpha in [(5.2, 0.14), (3.4, 0.24), (2.0, 0.36)]:
            draw_path_fn(ctx)
            ctx.set_source_rgba(*accent_rgb, min(1.0, alpha * glow_strength))
            ctx.set_line_width(style.outline_width + radius)
            ctx.stroke()
        ctx.restore()

    # 3. Fill
    ctx.save()
    draw_path_fn(ctx)
    if style.use_gradient or shimmer_phase >= 0.0:
        pat = cairo.LinearGradient(4.0, 3.0, 24.0, 27.0)
        if shimmer_phase >= 0.0:
            # Animated glossy highlight sweep
            pos = (shimmer_phase % 1.0)
            pat.add_color_stop_rgba(0.0, *fill_rgb, 1.0)
            pat.add_color_stop_rgba(max(0.0, pos - 0.18), *fill_rgb, 1.0)
            pat.add_color_stop_rgba(pos, 1.0, 1.0, 1.0, 0.98)
            pat.add_color_stop_rgba(min(1.0, pos + 0.18), *(grad_rgb if style.use_gradient else fill_rgb), 1.0)
            pat.add_color_stop_rgba(1.0, *(grad_rgb if style.use_gradient else fill_rgb), 1.0)
        else:
            pat.add_color_stop_rgba(0.0, *fill_rgb, 1.0)
            pat.add_color_stop_rgba(1.0, *grad_rgb, 1.0)
        ctx.set_source(pat)
    else:
        ctx.set_source_rgba(*fill_rgb, 1.0)
    ctx.fill_preserve()

    # 4. Outline
    if style.outline_width > 0.05:
        ctx.set_source_rgba(*outline_rgb, 1.0)
        ctx.set_line_width(style.outline_width)
        ctx.set_line_join(cairo.LINE_JOIN_MITER if style.shape in ("cyber", "pixel") else cairo.LINE_JOIN_ROUND)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.stroke()
    else:
        ctx.new_path()
    ctx.restore()


def get_hotspot(role: str, size: int) -> Tuple[int, int]:
    """Return pixel hotspot (xhot, yhot) for a given cursor role and pixel size."""
    s = size / 32.0
    if role in ("default", "progress"):
        return (max(0, int(round(4.0 * s))), max(0, int(round(3.0 * s))))
    if role == "pointer":
        return (max(0, int(round(11.0 * s))), max(0, int(round(3.5 * s))))
    # Centered roles: text, wait, crosshair, move, not-allowed
    c = size // 2
    return (c, c)


def render_cursor_to_context(
    ctx: cairo.Context,
    style: CursorStyle,
    size: int,
    role: str = "default",
    phase: float = 0.0,
) -> None:
    """Render a cursor onto a Cairo context in [0..size, 0..size].
    `phase` is in [0.0, 1.0) representing one full animation loop.
    """
    ctx.save()
    scale_factor = size / 32.0
    ctx.scale(scale_factor, scale_factor)

    fill_rgb = hex_to_rgb(style.fill_color)
    grad_rgb = hex_to_rgb(style.gradient_color)
    outline_rgb = hex_to_rgb(style.outline_color)
    accent_rgb = hex_to_rgb(style.accent_color)

    glow_boost = 1.0
    shimmer_phase = -1.0
    offset_y = 0.0
    pulse_scale = 1.0

    motion = style.motion
    if motion == "rainbow":
        fill_rgb = shift_hue(fill_rgb, phase)
        grad_rgb = shift_hue(grad_rgb, (phase + 0.18) % 1.0)
        accent_rgb = shift_hue(accent_rgb, (phase + 0.10) % 1.0)
    elif motion == "pulse":
        wave = 0.5 + 0.5 * math.sin(phase * math.tau)
        glow_boost = 0.55 + 0.95 * wave
        pulse_scale = 0.96 + 0.06 * wave
    elif motion == "float":
        offset_y = math.sin(phase * math.tau) * 1.4
    elif motion == "shimmer":
        shimmer_phase = phase
        glow_boost = 0.75 + 0.55 * (0.5 + 0.5 * math.sin(phase * math.tau * 2))

    # Apply subtle motion transform anchored around hotspot/center
    if role in ("default", "progress"):
        anchor_x, anchor_y = 4.0, 3.0
    elif role == "pointer":
        anchor_x, anchor_y = 11.0, 3.5
    else:
        anchor_x, anchor_y = 16.0, 16.0

    ctx.save()
    ctx.translate(anchor_x, anchor_y + offset_y)
    ctx.scale(pulse_scale, pulse_scale)
    ctx.translate(-anchor_x, -anchor_y)

    if role == "wait":
        # Animated dual-ring spinner
        cx, cy = 16.0, 16.0
        # Soft glow ring
        if style.glow > 0.05:
            ctx.set_source_rgba(*accent_rgb, 0.25 * style.glow)
            ctx.set_line_width(6.0)
            ctx.arc(cx, cy, 9.5, 0, math.tau)
            ctx.stroke()
        # Base track
        ctx.set_source_rgba(*outline_rgb, 0.35)
        ctx.set_line_width(3.2)
        ctx.arc(cx, cy, 9.5, 0, math.tau)
        ctx.stroke()
        # Spinning arc
        start_a = phase * math.tau
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_source_rgba(*accent_rgb, 1.0)
        ctx.set_line_width(3.2)
        ctx.arc(cx, cy, 9.5, start_a, start_a + math.pi * 1.15)
        ctx.stroke()
        # Inner core dot
        ctx.set_source_rgba(*fill_rgb, 1.0)
        ctx.arc(cx, cy, 2.8, 0, math.tau)
        ctx.fill()

    elif role == "not-allowed":
        _apply_fill_and_stroke(
            ctx, style, (0.94, 0.27, 0.27), (0.72, 0.11, 0.11),
            outline_rgb, (0.94, 0.27, 0.27), glow_boost, shimmer_phase,
            _draw_not_allowed_path,
        )
        ctx.set_source_rgba(1.0, 1.0, 1.0, 0.95)
        ctx.set_line_width(2.8)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(10.5, 10.5)
        ctx.line_to(21.5, 21.5)
        ctx.stroke()

    else:
        if role == "pointer":
            fn = _draw_hand_path
        elif role == "text":
            fn = _draw_text_path
        elif role == "crosshair":
            fn = _draw_crosshair_path
        elif role == "move":
            fn = _draw_move_path
        else:
            fn = lambda c: _draw_arrow_path(c, style.shape)

        _apply_fill_and_stroke(
            ctx, style, fill_rgb, grad_rgb, outline_rgb, accent_rgb,
            glow_boost, shimmer_phase, fn,
        )

        # Extra accent detail for cyber / minimal / crosshair
        if role in ("default", "progress") and style.shape == "minimal":
            ctx.set_source_rgba(*accent_rgb, 0.95)
            ctx.arc(12.2, 16.4, 3.2, 0, math.tau)
            ctx.fill()
        elif role in ("default", "progress") and style.shape == "cyber":
            ctx.set_source_rgba(*accent_rgb, 0.95)
            ctx.set_line_width(1.3)
            ctx.move_to(7.5, 7.5)
            ctx.line_to(15.2, 14.8)
            ctx.stroke()
        elif role in ("default", "progress") and style.shape == "diamond":
            # Inner crystal facet lines
            ctx.set_source_rgba(1.0, 1.0, 1.0, 0.55)
            ctx.set_line_width(1.1)
            ctx.move_to(4.0, 3.0)
            ctx.line_to(25.5, 23.5)
            ctx.move_to(19.5, 9.5)
            ctx.line_to(11.5, 19.5)
            ctx.stroke()
        elif role in ("default", "progress") and style.shape == "sword":
            # Glowing fuller line down the blade
            ctx.set_source_rgba(*accent_rgb, 0.95)
            ctx.set_line_width(1.5)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.move_to(8.0, 7.0)
            ctx.line_to(18.2, 17.2)
            ctx.stroke()
        elif role == "crosshair":
            ctx.set_source_rgba(*accent_rgb, 1.0)
            ctx.arc(16.0, 16.0, 2.0, 0, math.tau)
            ctx.fill()

        # Progress role adds a tiny animated spinner in bottom-right
        if role == "progress":
            scx, scy, sr = 23.0, 24.0, 5.2
            ctx.set_source_rgba(*outline_rgb, 0.5)
            ctx.set_line_width(2.0)
            ctx.arc(scx, scy, sr, 0, math.tau)
            ctx.stroke()
            a0 = phase * math.tau
            ctx.set_source_rgba(*accent_rgb, 1.0)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.arc(scx, scy, sr, a0, a0 + math.pi * 1.2)
            ctx.stroke()

    ctx.restore()

    # Orbiting sparkle effect (drawn on top, around the cursor body)
    if motion == "orbit":
        ocx = 14.5 if role in ("default", "progress", "pointer") else 16.0
        ocy = 15.5 if role in ("default", "progress", "pointer") else 16.0
        radius = 11.2
        for i in range(2):
            ang = phase * math.tau + i * math.pi
            sx = ocx + math.cos(ang) * radius
            sy = ocy + math.sin(ang) * radius
            # Soft halo
            ctx.set_source_rgba(*accent_rgb, 0.35)
            ctx.arc(sx, sy, 3.2, 0, math.tau)
            ctx.fill()
            # Bright core
            ctx.set_source_rgba(1.0, 1.0, 1.0, 0.95)
            ctx.arc(sx, sy, 1.5, 0, math.tau)
            ctx.fill()

    ctx.restore()


def render_cursor_surface(
    style: CursorStyle,
    size: int,
    role: str = "default",
    phase: float = 0.0,
) -> cairo.ImageSurface:
    """Render a cursor into a new premultiplied ARGB32 Cairo ImageSurface."""
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    ctx = cairo.Context(surface)
    ctx.set_antialias(cairo.ANTIALIAS_BEST)
    render_cursor_to_context(ctx, style, size, role=role, phase=phase)
    surface.flush()
    return surface
