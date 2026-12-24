#!/usr/bin/env python3
"""Generate README showcase images and animated GIFs for Cursor Studio."""
from __future__ import annotations

import math
from pathlib import Path

import cairo
from PIL import Image

from models import CURSOR_ROLES, MOTIONS, SHAPES, CursorStyle, default_presets
from renderer import hex_to_rgb, render_cursor_to_context

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
THUMBS = ASSETS / "thumbs"


def surface_to_pil(surface: cairo.ImageSurface) -> Image.Image:
    surface.flush()
    w, h = surface.get_width(), surface.get_height()
    # Cairo ARGB32 on little-endian is premultiplied BGRA
    img = Image.frombuffer("RGBA", (w, h), surface.get_data(), "raw", "BGRA", 0, 1).copy()
    return img


def draw_rounded_rect(ctx: cairo.Context, x: float, y: float, w: float, h: float, r: float) -> None:
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def draw_text_centered(ctx: cairo.Context, text: str, cx: float, y: float, size: float, bold: bool = False, rgba=(1, 1, 1, 1)) -> None:
    ctx.set_source_rgba(*rgba)
    ctx.select_font_face(
        "Noto Sans CJK KR",
        cairo.FONT_SLANT_NORMAL,
        cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL,
    )
    ctx.set_font_size(size)
    ext = ctx.text_extents(text)
    ctx.move_to(cx - ext.width / 2 - ext.x_bearing, y)
    ctx.show_text(text)


def draw_text_left(ctx: cairo.Context, text: str, x: float, y: float, size: float, bold: bool = False, rgba=(1, 1, 1, 1)) -> None:
    ctx.set_source_rgba(*rgba)
    ctx.select_font_face(
        "Noto Sans CJK KR",
        cairo.FONT_SLANT_NORMAL,
        cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL,
    )
    ctx.set_font_size(size)
    ctx.move_to(x, y)
    ctx.show_text(text)


def generate_thumbs() -> None:
    THUMBS.mkdir(parents=True, exist_ok=True)
    for st in default_presets():
        sz = 80
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, sz, sz)
        ctx = cairo.Context(surf)
        ctx.set_antialias(cairo.ANTIALIAS_BEST)
        # Rounded dark tile
        draw_rounded_rect(ctx, 2, 2, sz - 4, sz - 4, 16)
        ctx.set_source_rgb(0.09, 0.12, 0.19)
        ctx.fill_preserve()
        ctx.set_source_rgba(1, 1, 1, 0.14)
        ctx.set_line_width(1.5)
        ctx.stroke()

        ctx.save()
        ctx.translate(10, 10)
        render_cursor_to_context(ctx, st, 60, role="default", phase=0.2)
        ctx.restore()
        surf.write_to_png(str(THUMBS / f"{st.id}.png"))


def generate_styles_gallery() -> None:
    presets = default_presets()
    cols = 4
    rows = math.ceil(len(presets) / cols)
    card_w, card_h = 250, 185
    gap = 18
    pad = 28
    header_h = 62

    w = pad * 2 + cols * card_w + (cols - 1) * gap
    h = pad * 2 + header_h + rows * card_h + (rows - 1) * gap

    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(surf)
    ctx.set_antialias(cairo.ANTIALIAS_BEST)

    # Background gradient
    bg = cairo.LinearGradient(0, 0, w, h)
    bg.add_color_stop_rgb(0.0, 0.05, 0.07, 0.12)
    bg.add_color_stop_rgb(1.0, 0.09, 0.11, 0.18)
    ctx.set_source(bg)
    ctx.rectangle(0, 0, w, h)
    ctx.fill()

    draw_text_left(ctx, "Cursor Studio — 기본 제공 프리셋 11종", pad, pad + 26, 22, bold=True, rgba=(0.96, 0.98, 1.0, 1.0))
    draw_text_left(ctx, "모든 스타일의 모양 · 색상 · 크기 · 모션을 자유롭게 커스터마이징하고 즉시 적용할 수 있습니다", pad, pad + 48, 12.5, rgba=(0.68, 0.75, 0.86, 0.9))

    motion_map = {k: v.split(" ")[0] for k, v in MOTIONS}

    for idx, st in enumerate(presets):
        r = idx // cols
        c = idx % cols
        x = pad + c * (card_w + gap)
        y = pad + header_h + r * (card_h + gap)

        # Card surface
        draw_rounded_rect(ctx, x, y, card_w, card_h, 16)
        ctx.set_source_rgba(0.12, 0.15, 0.23, 0.95)
        ctx.fill_preserve()
        ctx.set_source_rgba(1, 1, 1, 0.10)
        ctx.set_line_width(1.2)
        ctx.stroke()

        # Subtle radial accent behind cursor
        ac = hex_to_rgb(st.accent_color)
        rad = cairo.RadialGradient(x + card_w / 2, y + 62, 4, x + card_w / 2, y + 62, 54)
        rad.add_color_stop_rgba(0.0, *ac, 0.24)
        rad.add_color_stop_rgba(1.0, *ac, 0.0)
        ctx.set_source(rad)
        ctx.arc(x + card_w / 2, y + 62, 54, 0, math.tau)
        ctx.fill()

        # Cursor render
        csz = 82
        ctx.save()
        ctx.translate(x + (card_w - csz) / 2, y + 18)
        render_cursor_to_context(ctx, st, csz, role="default", phase=0.22)
        ctx.restore()

        # Name
        short_name = st.name.split(" (")[0]
        draw_text_centered(ctx, short_name, x + card_w / 2, y + 124, 14, bold=True, rgba=(0.95, 0.97, 1.0, 1.0))

        # Meta subtitle
        meta = f"{st.shape} · {st.size}px · {motion_map.get(st.motion, st.motion)}"
        draw_text_centered(ctx, meta, x + card_w / 2, y + 145, 11.5, rgba=(0.64, 0.72, 0.84, 0.92))

        # Color swatches
        swatches = [st.fill_color]
        if st.use_gradient:
            swatches.append(st.gradient_color)
        swatches.extend([st.outline_color, st.accent_color])
        sw_r = 6.5
        sw_gap = 18
        start_x = x + card_w / 2 - ((len(swatches) - 1) * sw_gap) / 2
        for si, hex_c in enumerate(swatches):
            sx = start_x + si * sw_gap
            sy = y + 166
            ctx.new_sub_path()
            ctx.set_source_rgb(*hex_to_rgb(hex_c))
            ctx.arc(sx, sy, sw_r, 0, math.tau)
            ctx.fill_preserve()
            ctx.set_source_rgba(1, 1, 1, 0.45)
            ctx.set_line_width(1.0)
            ctx.stroke()

    # Fill the 12th slot with a "+ Create Your Own" card for a balanced 4x3 grid
    if len(presets) < rows * cols:
        idx = len(presets)
        r = idx // cols
        c = idx % cols
        x = pad + c * (card_w + gap)
        y = pad + header_h + r * (card_h + gap)
        ctx.save()
        draw_rounded_rect(ctx, x, y, card_w, card_h, 16)
        ctx.set_source_rgba(0.10, 0.13, 0.20, 0.65)
        ctx.fill_preserve()
        ctx.set_dash([6, 5])
        ctx.set_source_rgba(0.38, 0.72, 0.98, 0.45)
        ctx.set_line_width(1.6)
        ctx.stroke()
        ctx.restore()

        draw_text_centered(ctx, "+", x + card_w / 2, y + 86, 44, bold=True, rgba=(0.38, 0.72, 0.98, 0.9))
        draw_text_centered(ctx, "나만의 스타일 만들기", x + card_w / 2, y + 124, 14, bold=True, rgba=(0.90, 0.95, 1.0, 0.95))
        draw_text_centered(ctx, "색상 · 크기 · 모양 · 모션 자유 조합", x + card_w / 2, y + 145, 11, rgba=(0.64, 0.72, 0.84, 0.9))

    surf.write_to_png(str(ASSETS / "styles-gallery.png"))


def generate_shapes_showcase() -> None:
    cols = 5
    rows = 2
    cell_w, cell_h = 190, 130
    gap = 14
    pad = 24
    header_h = 46

    w = pad * 2 + cols * cell_w + (cols - 1) * gap
    h = pad * 2 + header_h + rows * cell_h + (rows - 1) * gap

    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(surf)
    ctx.set_antialias(cairo.ANTIALIAS_BEST)

    ctx.set_source_rgb(0.06, 0.08, 0.14)
    ctx.rectangle(0, 0, w, h)
    ctx.fill()

    draw_text_left(ctx, "지원 커서 모양 10종 (Shapes)", pad, pad + 24, 18, bold=True, rgba=(0.95, 0.97, 1.0, 1.0))

    palette = [
        ("#F8FAFC", "#CBD5E1", "#0F172A", "#38BDF8"),
        ("#60A5FA", "#6366F1", "#FFFFFF", "#818CF8"),
        ("#FBCFE8", "#F472B6", "#FFFFFF", "#EC4899"),
        ("#0F172A", "#1E293B", "#22D3EE", "#38BDF8"),
        ("#18181B", "#3F3F46", "#FAFAFA", "#10B981"),
        ("#4ADE80", "#22C55E", "#052E16", "#86EFAC"),
        ("#FDE047", "#F59E0B", "#78350F", "#FEF08A"),
        ("#34D399", "#059669", "#ECFDF5", "#6EE7B7"),
        ("#FB7185", "#E11D48", "#FFF1F2", "#FDA4AF"),
        ("#E2E8F0", "#94A3B8", "#1E293B", "#38BDF8"),
    ]

    for idx, (shape_id, shape_lbl) in enumerate(SHAPES):
        r = idx // cols
        c = idx % cols
        x = pad + c * (cell_w + gap)
        y = pad + header_h + r * (cell_h + gap)

        draw_rounded_rect(ctx, x, y, cell_w, cell_h, 14)
        ctx.set_source_rgba(0.12, 0.16, 0.24, 0.95)
        ctx.fill_preserve()
        ctx.set_source_rgba(1, 1, 1, 0.1)
        ctx.set_line_width(1.2)
        ctx.stroke()

        fc, gc, oc, ac = palette[idx % len(palette)]
        st = CursorStyle(
            shape=shape_id,
            fill_color=fc,
            use_gradient=True,
            gradient_color=gc,
            outline_color=oc,
            accent_color=ac,
            outline_width=1.7,
            glow=0.55,
            shadow=True,
        )
        csz = 72
        ctx.save()
        ctx.translate(x + (cell_w - csz) / 2, y + 12)
        render_cursor_to_context(ctx, st, csz, role="default", phase=0.0)
        ctx.restore()

        label = shape_lbl.split(" (")[0]
        draw_text_centered(ctx, label, x + cell_w / 2, y + 108, 12.5, bold=True, rgba=(0.93, 0.96, 1.0, 1.0))

    surf.write_to_png(str(ASSETS / "shapes-showcase.png"))


def generate_roles_showcase() -> None:
    cell_w, cell_h = 155, 122
    gap = 14
    pad = 22
    header_h = 42
    w = pad * 2 + len(CURSOR_ROLES) * cell_w + (len(CURSOR_ROLES) - 1) * gap
    h = pad * 2 + header_h + cell_h

    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(surf)
    ctx.set_antialias(cairo.ANTIALIAS_BEST)

    ctx.set_source_rgb(0.06, 0.08, 0.14)
    ctx.rectangle(0, 0, w, h)
    ctx.fill()

    draw_text_left(ctx, "상태별 커서 자동 생성 (기본 · 손가락 · 텍스트 · 로딩 · 십자 · 이동)", pad, pad + 22, 16, bold=True, rgba=(0.95, 0.97, 1.0, 1.0))

    st = default_presets()[0]  # Neon Cyber
    for idx, (role_id, role_lbl) in enumerate(CURSOR_ROLES):
        x = pad + idx * (cell_w + gap)
        y = pad + header_h

        draw_rounded_rect(ctx, x, y, cell_w, cell_h, 14)
        ctx.set_source_rgba(0.12, 0.16, 0.24, 0.95)
        ctx.fill_preserve()
        ctx.set_source_rgba(1, 1, 1, 0.1)
        ctx.set_line_width(1.2)
        ctx.stroke()

        csz = 68
        ctx.save()
        ctx.translate(x + (cell_w - csz) / 2, y + 12)
        render_cursor_to_context(ctx, st, csz, role=role_id, phase=0.25)
        ctx.restore()

        draw_text_centered(ctx, f"{role_lbl} ({role_id})", x + cell_w / 2, y + 102, 12, bold=True, rgba=(0.88, 0.93, 1.0, 1.0))

    surf.write_to_png(str(ASSETS / "roles-showcase.png"))


def generate_motions_gif() -> None:
    cell_w, cell_h = 158, 134
    gap = 12
    pad = 20
    header_h = 42
    w = pad * 2 + len(MOTIONS) * cell_w + (len(MOTIONS) - 1) * gap
    h = pad * 2 + header_h + cell_h

    frame_count = 24
    pil_frames = []

    motion_styles = [
        ("none", CursorStyle(shape="modern", fill_color="#F8FAFC", outline_color="#0F172A", accent_color="#38BDF8", glow=0.35, motion="none")),
        ("pulse", CursorStyle(shape="cyber", fill_color="#0F172A", use_gradient=True, gradient_color="#1E293B", outline_color="#22D3EE", accent_color="#38BDF8", glow=0.85, motion="pulse")),
        ("rainbow", CursorStyle(shape="modern", fill_color="#FF5F6D", outline_color="#FFFFFF", accent_color="#A855F7", glow=0.7, motion="rainbow")),
        ("orbit", CursorStyle(shape="rounded", fill_color="#FBCFE8", use_gradient=True, gradient_color="#F472B6", outline_color="#FFFFFF", accent_color="#EC4899", glow=0.55, motion="orbit")),
        ("float", CursorStyle(shape="rounded", fill_color="#06B6D4", use_gradient=True, gradient_color="#2563EB", outline_color="#E0F2FE", accent_color="#22D3EE", glow=0.55, motion="float")),
        ("shimmer", CursorStyle(shape="diamond", fill_color="#34D399", use_gradient=True, gradient_color="#059669", outline_color="#ECFDF5", accent_color="#6EE7B7", glow=0.75, motion="shimmer")),
    ]
    motion_labels = dict(MOTIONS)

    for fi in range(frame_count):
        phase = fi / frame_count
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        ctx = cairo.Context(surf)
        ctx.set_antialias(cairo.ANTIALIAS_BEST)

        ctx.set_source_rgb(0.06, 0.08, 0.14)
        ctx.rectangle(0, 0, w, h)
        ctx.fill()

        draw_text_left(ctx, "실시간 모션 애니메이션 6종 (바탕화면 Xcursor 애니메이션 적용)", pad, pad + 22, 15.5, bold=True, rgba=(0.95, 0.97, 1.0, 1.0))

        for idx, (m_id, st) in enumerate(motion_styles):
            x = pad + idx * (cell_w + gap)
            y = pad + header_h

            draw_rounded_rect(ctx, x, y, cell_w, cell_h, 14)
            ctx.set_source_rgba(0.12, 0.16, 0.24, 0.95)
            ctx.fill_preserve()
            ctx.set_source_rgba(1, 1, 1, 0.1)
            ctx.set_line_width(1.2)
            ctx.stroke()

            csz = 74
            ctx.save()
            ctx.translate(x + (cell_w - csz) / 2, y + 14)
            render_cursor_to_context(ctx, st, csz, role="default", phase=phase)
            ctx.restore()

            lbl = motion_labels[m_id].split(" (")[0]
            draw_text_centered(ctx, lbl, x + cell_w / 2, y + 114, 12.5, bold=True, rgba=(0.92, 0.96, 1.0, 1.0))

        img = surface_to_pil(surf).convert("P", palette=Image.ADAPTIVE, colors=256)
        pil_frames.append(img)

    pil_frames[0].save(
        ASSETS / "motions-demo.gif",
        save_all=True,
        append_images=pil_frames[1:],
        duration=55,
        loop=0,
        optimize=True,
    )


def capture_gtk_app_screenshot() -> None:
    """Launch CursorStudioWindow off-timer, snapshot it with GTK4 GskRenderer, and save PNG."""
    import gi

    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    gi.require_version("Gdk", "4.0")
    gi.require_version("Gsk", "4.0")
    from gi.repository import Adw, Gdk, GLib, Gsk, Gtk  # noqa: E402

    import app as app_mod

    out_path = ASSETS / "app-preview.png"

    class SnapshotApp(Adw.Application):
        def __init__(self):
            super().__init__(application_id="dev.cursorstudio.SnapshotTool")

        def do_activate(self):
            swatch_css = "\n".join(
                f".swatch-{i} {{ background-color: {c}; background-image: none; }}"
                for i, c in enumerate(app_mod.QUICK_SWATCHES)
            )
            css_provider = Gtk.CssProvider()
            css_provider.load_from_data((app_mod.APP_CSS + "\n" + swatch_css).encode("utf-8"))
            Gtk.StyleContext.add_provider_for_display(
                Gdk.Display.get_default(),
                css_provider,
                Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
            )

            win = app_mod.CursorStudioWindow(self)
            win.set_default_size(1040, 720)
            win.present()

            def do_snap():
                try:
                    w = win.get_width()
                    h = win.get_height()
                    paintable = Gtk.WidgetPaintable.new(win)
                    snapshot = Gtk.Snapshot.new()
                    paintable.snapshot(snapshot, w, h)
                    node = snapshot.to_node()
                    renderer = win.get_renderer()
                    if renderer is None:
                        renderer = Gsk.CairoRenderer.new()
                        renderer.realize(win.get_surface())
                    texture = renderer.render_texture(node, None)
                    texture.save_to_png(str(out_path))
                    print(f"Captured real GTK4 screenshot: {out_path} ({w}x{h})")
                except Exception as exc:
                    print(f"Snapshot failed: {exc}")
                finally:
                    win.close()
                    self.quit()
                return False

            GLib.timeout_add(700, do_snap)

    SnapshotApp().run([])


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    generate_thumbs()
    generate_styles_gallery()
    generate_shapes_showcase()
    generate_roles_showcase()
    generate_motions_gif()
    capture_gtk_app_screenshot()
    print("All assets generated successfully in", ASSETS)


if __name__ == "__main__":
    main()
