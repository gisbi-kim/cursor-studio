#!/usr/bin/env python3
"""Cursor Studio - Create, customize, preview, and apply mouse cursor styles on Ubuntu/GNOME."""
from __future__ import annotations

import math
import sys
import threading
import time
from typing import Callable, Optional

import cairo
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("Gdk", "4.0")
from gi.repository import Adw, Gdk, GLib, Gtk  # noqa: E402

from models import (  # noqa: E402
    CURSOR_ROLES,
    MOTION_SPEEDS,
    MOTIONS,
    SHAPES,
    SIZES,
    CursorStyle,
    StyleStore,
)
from renderer import render_cursor_to_context  # noqa: E402
from xcursor import (  # noqa: E402
    apply_theme_to_system,
    get_current_system_cursor,
    reset_to_system_default,
)

APP_CSS = """
.preview-card {
    border-radius: 14px;
    border: 1px solid alpha(@borders, 0.7);
}
.style-row {
    padding: 8px 10px;
    border-radius: 10px;
    margin: 2px 6px;
}
.active-badge {
    background-color: #10B981;
    color: white;
    border-radius: 999px;
    padding: 2px 8px;
    font-size: 11px;
    font-weight: 700;
}
.swatch-btn {
    min-width: 24px;
    min-height: 24px;
    padding: 0;
    border-radius: 999px;
    border: 1px solid alpha(white, 0.35);
}
.section-title {
    font-weight: 700;
    font-size: 13px;
    opacity: 0.78;
}
"""

QUICK_SWATCHES = [
    "#FFFFFF",
    "#0F172A",
    "#38BDF8",
    "#A855F7",
    "#F472B6",
    "#4ADE80",
    "#FDE047",
    "#FB7185",
    "#FB923C",
]


def hex_to_rgba(hex_str: str) -> Gdk.RGBA:
    rgba = Gdk.RGBA()
    if not rgba.parse(hex_str):
        rgba.parse("#FFFFFF")
    return rgba


def rgba_to_hex(rgba: Gdk.RGBA) -> str:
    r = max(0, min(255, int(round(rgba.red * 255))))
    g = max(0, min(255, int(round(rgba.green * 255))))
    b = max(0, min(255, int(round(rgba.blue * 255))))
    return f"#{r:02X}{g:02X}{b:02X}"


class ColorPickerWidget(Gtk.Box):
    """Cross-version GTK4 color picker button (ColorDialogButton or ColorButton)."""

    def __init__(self, on_change: Callable[[str], None]):
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self._on_change = on_change
        self._updating = False

        if hasattr(Gtk, "ColorDialogButton") and hasattr(Gtk, "ColorDialog"):
            dialog = Gtk.ColorDialog()
            dialog.set_with_alpha(False)
            self._btn = Gtk.ColorDialogButton(dialog=dialog)
            self._btn.connect("notify::rgba", self._on_rgba_notify)
            self._is_dialog_btn = True
        else:
            self._btn = Gtk.ColorButton()
            self._btn.connect("color-set", self._on_color_set)
            self._is_dialog_btn = False

        self._hex_label = Gtk.Label(label="#FFFFFF")
        self._hex_label.add_css_class("monospace")
        self._hex_label.add_css_class("dim-label")
        self._hex_label.set_width_chars(8)

        self.append(self._btn)
        self.append(self._hex_label)

    def set_hex(self, hex_str: str) -> None:
        self._updating = True
        rgba = hex_to_rgba(hex_str)
        self._btn.set_rgba(rgba)
        self._hex_label.set_label(hex_str.upper())
        self._updating = False

    def _on_rgba_notify(self, btn, _pspec) -> None:
        if self._updating:
            return
        hex_str = rgba_to_hex(btn.get_rgba())
        self._hex_label.set_label(hex_str)
        self._on_change(hex_str)

    def _on_color_set(self, btn) -> None:
        if self._updating:
            return
        hex_str = rgba_to_hex(btn.get_rgba())
        self._hex_label.set_label(hex_str)
        self._on_change(hex_str)


class PreviewCanvas(Gtk.DrawingArea):
    """Animated live preview canvas showing 2x magnified, 1x actual, and interactive pointer follow."""

    def __init__(self):
        super().__init__()
        self.style: Optional[CursorStyle] = None
        self.role: str = "default"
        self.bg_mode: str = "dark"  # dark | light | checker
        self.phase: float = 0.0
        self._last_time = time.monotonic()
        self._hover_pos: Optional[tuple[float, float]] = None

        self.set_content_height(210)
        self.set_hexpand(True)
        self.set_draw_func(self._on_draw)

        motion_ctrl = Gtk.EventControllerMotion.new()
        motion_ctrl.connect("motion", self._on_motion)
        motion_ctrl.connect("leave", self._on_leave)
        self.add_controller(motion_ctrl)

        GLib.timeout_add(33, self._tick)

    def _on_motion(self, _ctrl, x: float, y: float) -> None:
        self._hover_pos = (x, y)
        self.queue_draw()

    def _on_leave(self, _ctrl) -> None:
        self._hover_pos = None
        self.queue_draw()

    def _tick(self) -> bool:
        now = time.monotonic()
        dt = now - self._last_time
        self._last_time = now
        if self.style:
            speed_mult = {"slow": 0.45, "normal": 0.9, "fast": 1.65}.get(
                self.style.motion_speed, 0.9
            )
            if self.style.motion != "none" or self.role in ("wait", "progress"):
                self.phase = (self.phase + dt * speed_mult) % 1.0
                self.queue_draw()
        return True

    def _draw_background(self, ctx: cairo.Context, w: int, h: int) -> None:
        if self.bg_mode == "dark":
            pat = cairo.LinearGradient(0, 0, w, h)
            pat.add_color_stop_rgb(0.0, 0.08, 0.10, 0.16)
            pat.add_color_stop_rgb(1.0, 0.13, 0.16, 0.24)
            ctx.set_source(pat)
            ctx.rectangle(0, 0, w, h)
            ctx.fill()
            # Subtle grid
            ctx.set_source_rgba(1, 1, 1, 0.04)
            ctx.set_line_width(1)
            for gx in range(0, w, 24):
                ctx.move_to(gx, 0)
                ctx.line_to(gx, h)
            for gy in range(0, h, 24):
                ctx.move_to(0, gy)
                ctx.line_to(w, gy)
            ctx.stroke()
        elif self.bg_mode == "light":
            pat = cairo.LinearGradient(0, 0, w, h)
            pat.add_color_stop_rgb(0.0, 0.95, 0.96, 0.98)
            pat.add_color_stop_rgb(1.0, 0.88, 0.91, 0.95)
            ctx.set_source(pat)
            ctx.rectangle(0, 0, w, h)
            ctx.fill()
            ctx.set_source_rgba(0, 0, 0, 0.04)
            ctx.set_line_width(1)
            for gx in range(0, w, 24):
                ctx.move_to(gx, 0)
                ctx.line_to(gx, h)
            for gy in range(0, h, 24):
                ctx.move_to(0, gy)
                ctx.line_to(w, gy)
            ctx.stroke()
        else:
            tile = 16
            for y in range(0, h, tile):
                for x in range(0, w, tile):
                    light = ((x // tile) + (y // tile)) % 2 == 0
                    c = 0.84 if light else 0.68
                    ctx.set_source_rgb(c, c, c)
                    ctx.rectangle(x, y, tile, tile)
                    ctx.fill()

    def _on_draw(self, _area, ctx: cairo.Context, w: int, h: int) -> None:
        self._draw_background(ctx, w, h)
        if not self.style:
            return

        text_col = (0.85, 0.9, 0.96, 0.72) if self.bg_mode == "dark" else (0.15, 0.2, 0.28, 0.75)

        # Left half: Magnified 2.5x preview
        big_size = 112
        bx = w * 0.30 - big_size / 2
        by = h * 0.48 - big_size / 2
        ctx.save()
        ctx.translate(bx, by)
        render_cursor_to_context(ctx, self.style, big_size, role=self.role, phase=self.phase)
        ctx.restore()

        ctx.set_source_rgba(*text_col)
        ctx.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(11)
        ctx.move_to(w * 0.30 - 34, h - 14)
        ctx.show_text("확대 미리보기")

        # Divider
        ctx.set_source_rgba(
            *( (1, 1, 1, 0.12) if self.bg_mode == "dark" else (0, 0, 0, 0.12) )
        )
        ctx.set_line_width(1)
        ctx.move_to(w * 0.56, 20)
        ctx.line_to(w * 0.56, h - 20)
        ctx.stroke()

        # Right half: Actual 1:1 size preview
        actual_sz = self.style.size
        ax = w * 0.78 - actual_sz / 2
        ay = h * 0.48 - actual_sz / 2
        ctx.save()
        ctx.translate(ax, ay)
        render_cursor_to_context(ctx, self.style, actual_sz, role=self.role, phase=self.phase)
        ctx.restore()

        ctx.set_source_rgba(*text_col)
        ctx.move_to(w * 0.78 - 44, h - 14)
        ctx.show_text(f"실제 크기 ({actual_sz}px)")

        # Interactive hover cursor overlay
        if self._hover_pos is not None:
            hx, hy = self._hover_pos
            ctx.save()
            ctx.translate(hx - actual_sz * 0.12, hy - actual_sz * 0.09)
            render_cursor_to_context(ctx, self.style, actual_sz, role=self.role, phase=self.phase)
            ctx.restore()


class CursorStudioWindow(Adw.ApplicationWindow):
    def __init__(self, app: Adw.Application):
        super().__init__(application=app, title="Cursor Studio — 마우스 스타일 스튜디오")
        self.set_default_size(1020, 720)
        self.set_size_request(820, 600)

        self.store = StyleStore()
        self.current_style: CursorStyle = self.store.styles[0]
        self._loading_ui = False
        self._busy_applying = False

        # Sync active_id with actual system cursor theme
        sys_theme, _ = get_current_system_cursor()
        for s in self.store.styles:
            if s.slug() == sys_theme:
                self.store.active_id = s.id
                self.current_style = s
                break

        self._build_ui()
        self._refresh_sidebar()
        self._load_style_into_editor(self.current_style)

    def _build_ui(self) -> None:
        self.toast_overlay = Adw.ToastOverlay()
        self.set_content(self.toast_overlay)

        root_vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.toast_overlay.set_child(root_vbox)

        # Header Bar
        header = Adw.HeaderBar()
        title_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        title_lbl = Gtk.Label(label="Cursor Studio")
        title_lbl.add_css_class("heading")
        subtitle_lbl = Gtk.Label(label="나만의 마우스 커서 디자인 & 모션")
        subtitle_lbl.add_css_class("caption")
        subtitle_lbl.add_css_class("dim-label")
        title_box.append(title_lbl)
        title_box.append(subtitle_lbl)
        header.set_title_widget(title_box)

        reset_btn = Gtk.Button(label="기본 복원")
        reset_btn.set_tooltip_text("Ubuntu 기본 커서(Yaru, 24px)로 되돌립니다")
        reset_btn.connect("clicked", self._on_reset_clicked)
        header.pack_start(reset_btn)

        self.apply_btn = Gtk.Button(label="시스템에 적용")
        self.apply_btn.add_css_class("suggested-action")
        self.apply_btn.set_tooltip_text("현재 선택한 스타일을 이 컴퓨터의 마우스 커서로 바로 적용합니다")
        self.apply_btn.connect("clicked", self._on_apply_clicked)
        header.pack_end(self.apply_btn)

        root_vbox.append(header)

        # Main horizontal split: Left Sidebar + Right Editor
        main_hbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        main_hbox.set_vexpand(True)
        root_vbox.append(main_hbox)

        # === LEFT SIDEBAR ===
        sidebar = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        sidebar.set_size_request(275, -1)
        sidebar.set_margin_top(10)
        sidebar.set_margin_bottom(10)
        sidebar.set_margin_start(10)
        sidebar.set_margin_end(6)

        side_header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        side_title = Gtk.Label(label="내 스타일 목록")
        side_title.add_css_class("heading")
        side_title.set_halign(Gtk.Align.START)
        side_title.set_hexpand(True)
        side_header.append(side_title)

        add_btn = Gtk.Button(label="+ 새 스타일")
        add_btn.add_css_class("pill")
        add_btn.connect("clicked", self._on_new_style)
        side_header.append(add_btn)
        sidebar.append(side_header)

        side_actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        dup_btn = Gtk.Button(label="복제")
        dup_btn.set_hexpand(True)
        dup_btn.connect("clicked", self._on_duplicate_style)
        del_btn = Gtk.Button(label="삭제")
        del_btn.add_css_class("destructive-action")
        del_btn.set_hexpand(True)
        del_btn.connect("clicked", self._on_delete_style)
        side_actions.append(dup_btn)
        side_actions.append(del_btn)
        sidebar.append(side_actions)

        side_scroll = Gtk.ScrolledWindow()
        side_scroll.set_vexpand(True)
        side_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)

        self.style_listbox = Gtk.ListBox()
        self.style_listbox.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.style_listbox.add_css_class("navigation-sidebar")
        self.style_listbox.connect("row-selected", self._on_style_selected)
        side_scroll.set_child(self.style_listbox)
        sidebar.append(side_scroll)

        main_hbox.append(sidebar)
        main_hbox.append(Gtk.Separator(orientation=Gtk.Orientation.VERTICAL))

        # === RIGHT EDITOR ===
        right_scroll = Gtk.ScrolledWindow()
        right_scroll.set_hexpand(True)
        right_scroll.set_vexpand(True)
        right_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        main_hbox.append(right_scroll)

        editor_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        editor_box.set_margin_top(14)
        editor_box.set_margin_bottom(20)
        editor_box.set_margin_start(18)
        editor_box.set_margin_end(18)
        right_scroll.set_child(editor_box)

        # 1. Live Preview Card
        preview_frame = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        preview_frame.add_css_class("preview-card")

        self.preview_canvas = PreviewCanvas()
        preview_frame.append(self.preview_canvas)

        # Preview toolbar (role selector + background selector)
        ptoolbar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        ptoolbar.set_margin_top(8)
        ptoolbar.set_margin_bottom(8)
        ptoolbar.set_margin_start(10)
        ptoolbar.set_margin_end(10)

        role_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        role_box.add_css_class("linked")
        first_role_btn = None
        for role_id, role_lbl in CURSOR_ROLES:
            btn = Gtk.ToggleButton(label=role_lbl)
            if first_role_btn is None:
                first_role_btn = btn
                btn.set_active(True)
            else:
                btn.set_group(first_role_btn)
            btn.connect("toggled", self._on_role_toggled, role_id)
            role_box.append(btn)
        ptoolbar.append(role_box)

        spacer = Gtk.Box()
        spacer.set_hexpand(True)
        ptoolbar.append(spacer)

        bg_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        bg_box.add_css_class("linked")
        first_bg_btn = None
        for bg_id, bg_lbl in [("dark", "다크"), ("light", "라이트"), ("checker", "체크")]:
            btn = Gtk.ToggleButton(label=bg_lbl)
            if first_bg_btn is None:
                first_bg_btn = btn
                btn.set_active(True)
            else:
                btn.set_group(first_bg_btn)
            btn.connect("toggled", self._on_bg_toggled, bg_id)
            bg_box.append(btn)
        ptoolbar.append(bg_box)

        preview_frame.append(ptoolbar)
        editor_box.append(preview_frame)

        # 2. Basic & Shape Group
        basic_group = Adw.PreferencesGroup(title="기본 설정 및 모양")
        editor_box.append(basic_group)

        name_row = Adw.ActionRow(title="스타일 이름")
        self.name_entry = Gtk.Entry()
        self.name_entry.set_valign(Gtk.Align.CENTER)
        self.name_entry.set_width_chars(24)
        self.name_entry.connect("changed", self._on_name_changed)
        name_row.add_suffix(self.name_entry)
        basic_group.add(name_row)

        shape_row = Adw.ActionRow(title="커서 모양", subtitle="기본 화살표의 실루엣을 선택하세요")
        shape_model = Gtk.StringList.new([lbl for _, lbl in SHAPES])
        self.shape_dropdown = Gtk.DropDown(model=shape_model)
        self.shape_dropdown.set_valign(Gtk.Align.CENTER)
        self.shape_dropdown.connect("notify::selected", self._on_shape_changed)
        shape_row.add_suffix(self.shape_dropdown)
        basic_group.add(shape_row)

        size_row = Adw.ActionRow(title="커서 크기", subtitle="시스템 전체에 적용될 픽셀 크기")
        size_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        size_box.add_css_class("linked")
        size_box.set_valign(Gtk.Align.CENTER)
        self._size_buttons = {}
        first_sz_btn = None
        for sz in SIZES:
            btn = Gtk.ToggleButton(label=f"{sz}px")
            if first_sz_btn is None:
                first_sz_btn = btn
            else:
                btn.set_group(first_sz_btn)
            btn.connect("toggled", self._on_size_toggled, sz)
            size_box.append(btn)
            self._size_buttons[sz] = btn
        size_row.add_suffix(size_box)
        basic_group.add(size_row)

        # 3. Colors Group
        color_group = Adw.PreferencesGroup(title="색상 및 그라데이션")
        editor_box.append(color_group)

        fill_row = Adw.ActionRow(title="채우기 색상 (메인)")
        self.fill_picker = ColorPickerWidget(self._on_fill_color_changed)
        self.fill_picker.set_valign(Gtk.Align.CENTER)
        fill_row.add_suffix(self.fill_picker)
        color_group.add(fill_row)

        # Quick swatches row
        swatch_row = Adw.ActionRow(title="빠른 색상 팔레트", subtitle="클릭해서 메인 색상을 바로 변경")
        swatch_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        swatch_box.set_valign(Gtk.Align.CENTER)
        for idx, hex_c in enumerate(QUICK_SWATCHES):
            sb = Gtk.Button()
            sb.add_css_class("swatch-btn")
            sb.add_css_class(f"swatch-{idx}")
            sb.set_tooltip_text(hex_c)
            sb.connect("clicked", self._on_swatch_clicked, hex_c)
            swatch_box.append(sb)
        swatch_row.add_suffix(swatch_box)
        color_group.add(swatch_row)

        grad_row = Adw.ActionRow(title="그라데이션 사용", subtitle="두 가지 색상으로 부드럽게 채우기")
        self.grad_switch = Gtk.Switch()
        self.grad_switch.set_valign(Gtk.Align.CENTER)
        self.grad_switch.connect("notify::active", self._on_grad_toggled)
        self.grad_picker = ColorPickerWidget(self._on_grad_color_changed)
        self.grad_picker.set_valign(Gtk.Align.CENTER)
        grad_row.add_suffix(self.grad_picker)
        grad_row.add_suffix(self.grad_switch)
        color_group.add(grad_row)

        outline_row = Adw.ActionRow(title="테두리 색상")
        self.outline_picker = ColorPickerWidget(self._on_outline_color_changed)
        self.outline_picker.set_valign(Gtk.Align.CENTER)
        outline_row.add_suffix(self.outline_picker)
        color_group.add(outline_row)

        accent_row = Adw.ActionRow(title="포인트 / 네온 글로우 색상", subtitle="빛남 효과, 궤도 스파클, 로딩 링에 사용")
        self.accent_picker = ColorPickerWidget(self._on_accent_color_changed)
        self.accent_picker.set_valign(Gtk.Align.CENTER)
        accent_row.add_suffix(self.accent_picker)
        color_group.add(accent_row)

        # 4. Effects & Motion Group
        fx_group = Adw.PreferencesGroup(title="효과 및 모션 (애니메이션)")
        editor_box.append(fx_group)

        motion_row = Adw.ActionRow(
            title="커서 모션",
            subtitle="Xcursor 애니메이션 프레임으로 실제 바탕화면에서도 움직입니다",
        )
        motion_model = Gtk.StringList.new([lbl for _, lbl in MOTIONS])
        self.motion_dropdown = Gtk.DropDown(model=motion_model)
        self.motion_dropdown.set_valign(Gtk.Align.CENTER)
        self.motion_dropdown.connect("notify::selected", self._on_motion_changed)
        motion_row.add_suffix(self.motion_dropdown)
        fx_group.add(motion_row)

        speed_row = Adw.ActionRow(title="모션 속도")
        speed_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        speed_box.add_css_class("linked")
        speed_box.set_valign(Gtk.Align.CENTER)
        self._speed_buttons = {}
        first_sp_btn = None
        for sp_id, sp_lbl in MOTION_SPEEDS:
            btn = Gtk.ToggleButton(label=sp_lbl)
            if first_sp_btn is None:
                first_sp_btn = btn
            else:
                btn.set_group(first_sp_btn)
            btn.connect("toggled", self._on_speed_toggled, sp_id)
            speed_box.append(btn)
            self._speed_buttons[sp_id] = btn
        speed_row.add_suffix(speed_box)
        fx_group.add(speed_row)

        ow_row = Adw.ActionRow(title="테두리 두께")
        self.ow_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0.0, 3.5, 0.1)
        self.ow_scale.set_size_request(180, -1)
        self.ow_scale.set_valign(Gtk.Align.CENTER)
        self.ow_scale.set_draw_value(True)
        self.ow_scale.connect("value-changed", self._on_ow_changed)
        ow_row.add_suffix(self.ow_scale)
        fx_group.add(ow_row)

        glow_row = Adw.ActionRow(title="네온 글로우 강도")
        self.glow_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0.0, 1.0, 0.05)
        self.glow_scale.set_size_request(180, -1)
        self.glow_scale.set_valign(Gtk.Align.CENTER)
        self.glow_scale.set_draw_value(True)
        self.glow_scale.connect("value-changed", self._on_glow_changed)
        glow_row.add_suffix(self.glow_scale)
        fx_group.add(glow_row)

        shadow_row = Adw.ActionRow(title="그림자 효과 (Drop Shadow)")
        self.shadow_switch = Gtk.Switch()
        self.shadow_switch.set_valign(Gtk.Align.CENTER)
        self.shadow_switch.connect("notify::active", self._on_shadow_toggled)
        shadow_row.add_suffix(self.shadow_switch)
        fx_group.add(shadow_row)

    def _make_sidebar_row(self, style: CursorStyle) -> Gtk.ListBoxRow:
        row = Gtk.ListBoxRow()
        row.style_id = style.id
        row.add_css_class("style-row")

        hbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        hbox.set_valign(Gtk.Align.CENTER)

        thumb = Gtk.DrawingArea()
        thumb.set_content_width(36)
        thumb.set_content_height(36)

        def draw_thumb(_area, ctx, w, h, st=style):
            # Subtle dark pill behind thumbnail for contrast
            ctx.set_source_rgba(0.12, 0.15, 0.22, 0.85)
            ctx.arc(w / 2, h / 2, min(w, h) / 2, 0, math.tau)
            ctx.fill()
            ctx.save()
            ctx.translate(4, 4)
            render_cursor_to_context(ctx, st, 28, role="default", phase=0.15)
            ctx.restore()

        thumb.set_draw_func(draw_thumb)
        hbox.append(thumb)

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        vbox.set_hexpand(True)
        name_lbl = Gtk.Label(label=style.name)
        name_lbl.set_halign(Gtk.Align.START)
        name_lbl.set_ellipsize(3)  # PANGO_ELLIPSIZE_END
        name_lbl.add_css_class("heading")

        motion_label = dict(MOTIONS).get(style.motion, style.motion).split(" ")[0]
        sub_lbl = Gtk.Label(label=f"{style.size}px · {style.shape} · {motion_label}")
        sub_lbl.set_halign(Gtk.Align.START)
        sub_lbl.add_css_class("caption")
        sub_lbl.add_css_class("dim-label")
        vbox.append(name_lbl)
        vbox.append(sub_lbl)
        hbox.append(vbox)

        if self.store.active_id == style.id:
            badge = Gtk.Label(label="적용중")
            badge.add_css_class("active-badge")
            badge.set_valign(Gtk.Align.CENTER)
            hbox.append(badge)

        row.set_child(hbox)
        return row

    def _refresh_sidebar(self) -> None:
        self._loading_ui = True
        while True:
            child = self.style_listbox.get_first_child()
            if child is None:
                break
            self.style_listbox.remove(child)

        target_row = None
        for style in self.store.styles:
            row = self._make_sidebar_row(style)
            self.style_listbox.append(row)
            if style.id == self.current_style.id:
                target_row = row

        if target_row is not None:
            self.style_listbox.select_row(target_row)
        self._loading_ui = False

    def _load_style_into_editor(self, style: CursorStyle) -> None:
        self._loading_ui = True
        self.current_style = style
        self.preview_canvas.style = style

        self.name_entry.set_text(style.name)

        shape_ids = [sid for sid, _ in SHAPES]
        self.shape_dropdown.set_selected(
            shape_ids.index(style.shape) if style.shape in shape_ids else 0
        )

        if style.size in self._size_buttons:
            self._size_buttons[style.size].set_active(True)

        self.fill_picker.set_hex(style.fill_color)
        self.grad_switch.set_active(style.use_gradient)
        self.grad_picker.set_hex(style.gradient_color)
        self.grad_picker.set_sensitive(style.use_gradient)
        self.outline_picker.set_hex(style.outline_color)
        self.accent_picker.set_hex(style.accent_color)

        motion_ids = [mid for mid, _ in MOTIONS]
        self.motion_dropdown.set_selected(
            motion_ids.index(style.motion) if style.motion in motion_ids else 0
        )
        if style.motion_speed in self._speed_buttons:
            self._speed_buttons[style.motion_speed].set_active(True)

        self.ow_scale.set_value(style.outline_width)
        self.glow_scale.set_value(style.glow)
        self.shadow_switch.set_active(style.shadow)

        self._loading_ui = False
        self.preview_canvas.queue_draw()

    def _on_style_modified(self, refresh_list: bool = False) -> None:
        if self._loading_ui:
            return
        self.store.save()
        self.preview_canvas.queue_draw()
        if refresh_list:
            self._refresh_sidebar()

    # --- Sidebar actions ---
    def _on_style_selected(self, _lb, row) -> None:
        if self._loading_ui or row is None:
            return
        st = self.store.get(row.style_id)
        if st:
            self._load_style_into_editor(st)

    def _on_new_style(self, _btn) -> None:
        new_st = CursorStyle(
            name=f"커스텀 스타일 {len(self.store.styles) + 1}",
            shape="modern",
            size=32,
            fill_color="#38BDF8",
            use_gradient=True,
            gradient_color="#818CF8",
            outline_color="#FFFFFF",
            accent_color="#38BDF8",
            glow=0.5,
            motion="pulse",
        )
        self.store.add(new_st)
        self.current_style = new_st
        self._refresh_sidebar()
        self._load_style_into_editor(new_st)
        self._show_toast("새 마우스 스타일을 만들었습니다")

    def _on_duplicate_style(self, _btn) -> None:
        cloned = self.current_style.clone()
        self.store.add(cloned)
        self.current_style = cloned
        self._refresh_sidebar()
        self._load_style_into_editor(cloned)
        self._show_toast("스타일을 복제했습니다")

    def _on_delete_style(self, _btn) -> None:
        if len(self.store.styles) <= 1:
            self._show_toast("최소 1개의 스타일은 남겨야 합니다")
            return
        self.store.remove(self.current_style.id)
        self.current_style = self.store.styles[0]
        self._refresh_sidebar()
        self._load_style_into_editor(self.current_style)
        self._show_toast("스타일을 삭제했습니다")

    # --- Preview controls ---
    def _on_role_toggled(self, btn, role_id: str) -> None:
        if btn.get_active():
            self.preview_canvas.role = role_id
            self.preview_canvas.queue_draw()

    def _on_bg_toggled(self, btn, bg_id: str) -> None:
        if btn.get_active():
            self.preview_canvas.bg_mode = bg_id
            self.preview_canvas.queue_draw()

    # --- Editor callbacks ---
    def _on_name_changed(self, entry) -> None:
        if self._loading_ui:
            return
        self.current_style.name = entry.get_text().strip() or "이름 없는 스타일"
        self._on_style_modified(refresh_list=True)

    def _on_shape_changed(self, dropdown, _pspec) -> None:
        if self._loading_ui:
            return
        idx = dropdown.get_selected()
        if 0 <= idx < len(SHAPES):
            self.current_style.shape = SHAPES[idx][0]
            self._on_style_modified(refresh_list=True)

    def _on_size_toggled(self, btn, size: int) -> None:
        if self._loading_ui or not btn.get_active():
            return
        self.current_style.size = size
        self._on_style_modified(refresh_list=True)

    def _on_fill_color_changed(self, hex_c: str) -> None:
        self.current_style.fill_color = hex_c
        self._on_style_modified(refresh_list=True)

    def _on_swatch_clicked(self, _btn, hex_c: str) -> None:
        self.current_style.fill_color = hex_c
        self.fill_picker.set_hex(hex_c)
        self._on_style_modified(refresh_list=True)

    def _on_grad_toggled(self, switch, _pspec) -> None:
        if self._loading_ui:
            return
        active = switch.get_active()
        self.current_style.use_gradient = active
        self.grad_picker.set_sensitive(active)
        self._on_style_modified(refresh_list=True)

    def _on_grad_color_changed(self, hex_c: str) -> None:
        self.current_style.gradient_color = hex_c
        self._on_style_modified(refresh_list=True)

    def _on_outline_color_changed(self, hex_c: str) -> None:
        self.current_style.outline_color = hex_c
        self._on_style_modified(refresh_list=True)

    def _on_accent_color_changed(self, hex_c: str) -> None:
        self.current_style.accent_color = hex_c
        self._on_style_modified(refresh_list=True)

    def _on_motion_changed(self, dropdown, _pspec) -> None:
        if self._loading_ui:
            return
        idx = dropdown.get_selected()
        if 0 <= idx < len(MOTIONS):
            self.current_style.motion = MOTIONS[idx][0]
            self._on_style_modified(refresh_list=True)

    def _on_speed_toggled(self, btn, sp_id: str) -> None:
        if self._loading_ui or not btn.get_active():
            return
        self.current_style.motion_speed = sp_id
        self._on_style_modified()

    def _on_ow_changed(self, scale) -> None:
        if self._loading_ui:
            return
        self.current_style.outline_width = round(scale.get_value(), 2)
        self._on_style_modified()

    def _on_glow_changed(self, scale) -> None:
        if self._loading_ui:
            return
        self.current_style.glow = round(scale.get_value(), 2)
        self._on_style_modified()

    def _on_shadow_toggled(self, switch, _pspec) -> None:
        if self._loading_ui:
            return
        self.current_style.shadow = switch.get_active()
        self._on_style_modified()

    # --- System apply / reset ---
    def _on_apply_clicked(self, _btn) -> None:
        if self._busy_applying:
            return
        self._busy_applying = True
        self.apply_btn.set_sensitive(False)
        self.apply_btn.set_label("생성 및 적용 중...")

        style_snapshot = CursorStyle.from_dict(self.current_style.to_dict())

        def worker():
            err = None
            try:
                apply_theme_to_system(style_snapshot)
            except Exception as exc:
                err = str(exc)

            def finish():
                self._busy_applying = False
                self.apply_btn.set_sensitive(True)
                self.apply_btn.set_label("시스템에 적용")
                if err:
                    self._show_toast(f"적용 실패: {err}")
                else:
                    self.store.active_id = style_snapshot.id
                    self.store.save()
                    self._refresh_sidebar()
                    self._show_toast(f"'{style_snapshot.name}' 스타일이 시스템에 적용되었습니다!")
                return False

            GLib.idle_add(finish)

        threading.Thread(target=worker, daemon=True).start()

    def _on_reset_clicked(self, _btn) -> None:
        reset_to_system_default()
        self.store.active_id = None
        self.store.save()
        self._refresh_sidebar()
        self._show_toast("Ubuntu 기본 커서(Yaru, 24px)로 복원했습니다")

    def _show_toast(self, message: str) -> None:
        toast = Adw.Toast.new(message)
        toast.set_timeout(3)
        self.toast_overlay.add_toast(toast)


class CursorStudioApp(Adw.Application):
    def __init__(self):
        super().__init__(application_id="dev.cursorstudio.App")

    def do_activate(self) -> None:
        swatch_css = "\n".join(
            f".swatch-{i} {{ background-color: {c}; background-image: none; }}"
            for i, c in enumerate(QUICK_SWATCHES)
        )
        css_provider = Gtk.CssProvider()
        css_provider.load_from_data((APP_CSS + "\n" + swatch_css).encode("utf-8"))
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(),
            css_provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )

        win = self.props.active_window
        if not win:
            win = CursorStudioWindow(self)
        win.present()


def main() -> int:
    app = CursorStudioApp()
    return app.run(sys.argv)


if __name__ == "__main__":
    raise SystemExit(main())
