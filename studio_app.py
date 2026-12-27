"""Shared Qt editor for macOS and Windows."""
from __future__ import annotations

import sys

from PySide6.QtCore import QLockFile, QPointF, QRect, QSignalBlocker, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPen, QPixmap, QRadialGradient
from PySide6.QtWidgets import (
    QFileDialog, QApplication, QButtonGroup, QCheckBox, QColorDialog, QComboBox, QFrame,
    QGridLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,
    QMessageBox, QPushButton, QScrollArea, QSlider, QVBoxLayout, QWidget,
)

from models import (
    CURSOR_ROLES, MOTIONS, MOTION_SPEEDS, QUICK_SWATCHES, SHAPES, SIZES,
    CursorStyle, StyleStore, animation_params, default_presets,
)
from renderer import get_hotspot
from qt_frame import frame

MAC = sys.platform == "darwin"
if MAC:
    import macos_cursor as backend
else:
    import windows_cursor as backend

DATA_DIR = backend.DATA_DIR
UNIT = "pt" if MAC else "px"
PLATFORM = "macOS" if MAC else "Windows"


CENTER = Qt.AlignmentFlag.AlignCenter
ROLES = [(key, title) for key, title in CURSOR_ROLES if not MAC or key in backend.NAMES]
ROLES += [("progress", "진행 중"), ("not-allowed", "금지")]
COLORS = {
    "fill_color": "메인", "gradient_color": "그라데이션",
    "outline_color": "테두리", "accent_color": "글로우",
}

CSS = """
QWidget { color: #e8eef8; font-size: 13px; }
#window, QScrollArea, #body { background: #0c1019; border: none; }
#panel, QListWidget { background: #151c29; border: 1px solid #273143; border-radius: 12px; }
QLabel#brand { font: bold 22px 'Segoe UI'; }
QLabel#title { font-size: 15px; font-weight: bold; }
QLabel#muted { color: #a3b2c9; font-size: 12px; }
QLabel#count { color: #61def2; font-weight: bold; }
QPushButton, QComboBox, QLineEdit {
    background: #212c3e; border: 1px solid #334259; border-radius: 7px;
    padding: 6px 10px; min-height: 19px;
}
QComboBox { padding-right: 22px; }
QComboBox QAbstractItemView { background: #212c3e; selection-background-color: #15566b; }
QPushButton:hover, QComboBox:hover, QLineEdit:focus { border-color: #54cde4; }
QPushButton:checked { background: #154052; color: #81edff; border-color: #25839b; }
QPushButton#primary { color: #072535; background: #61e1f4; font-weight: bold; padding: 9px 20px; }
QPushButton#primary:hover { background: #9af1fc; }
QPushButton:disabled { color: #8190a6; background: #192130; border-color: #263144; }
QListWidget { padding: 6px; outline: none; }
QListWidget::item { padding: 5px; border: 1px solid transparent; border-radius: 7px; }
QListWidget::item:hover { background: #202e41; }
QListWidget::item:selected { background: #153848; border: 1px solid #247789; color: #91f0ff; }
QCheckBox { spacing: 7px; }
QSlider::groove:horizontal { height: 5px; border-radius: 2px; background: #344159; }
QSlider::sub-page:horizontal { background: #47cfe5; border-radius: 2px; }
QSlider::handle:horizontal { background: #9beffe; width: 14px; margin: -5px 0; border-radius: 7px; }
QScrollBar:vertical { width: 9px; background: transparent; }
QScrollBar::handle:vertical { background: #39475b; border-radius: 4px; min-height: 25px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
"""


def label(text, kind=""):
    widget = QLabel(text)
    widget.setObjectName(kind)
    return widget


def button(text, action, kind=""):
    widget = QPushButton(text)
    widget.setObjectName(kind)
    widget.setCursor(Qt.CursorShape.PointingHandCursor)
    widget.clicked.connect(action)
    return widget


def row(*items, gap=8):
    layout = QHBoxLayout()
    layout.setSpacing(gap)
    for item in items:
        if item is None:
            layout.addStretch()
        else:
            layout.addWidget(item)
    return layout


def panel(parent):
    box = QFrame()
    box.setObjectName("panel")
    parent.addWidget(box, 1)
    layout = QVBoxLayout(box)
    layout.setContentsMargins(18, 15, 18, 16)
    layout.setSpacing(12)
    return layout


def segments(options, callback):
    group = QButtonGroup()
    layout = row(gap=4)
    for i, (value, caption) in enumerate(options):
        btn = button(caption, lambda checked, v=value: callback(v))
        btn.setCheckable(True)
        group.addButton(btn, i)
        layout.addWidget(btn, 1)
    group.button(0).setChecked(True)
    return layout, group


class Preview(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumHeight(216)
        self.setMouseTracking(True)
        self.role = "default"
        self.background = 0
        self.pointer = None
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.advance)

    def refresh(self, style):
        self.style = style
        self.index = 0
        self.count, delay = animation_params(style, self.role)
        self.timer.stop()
        if self.count > 1:
            self.timer.start(round(round(delay * 60 / 1000) * 1000 / 60))
        self.update()

    def advance(self):
        self.index = (self.index + 1) % self.count
        self.update()

    def test_area(self):
        return QRect(self.width() * 3 // 5, 17, self.width() * 2 // 5 - 18, self.height() - 34)

    def mouseMoveEvent(self, event):
        pos = event.position().toPoint()
        self.pointer = pos if self.test_area().contains(pos) else None
        self.setCursor(Qt.CursorShape.BlankCursor if self.pointer else Qt.CursorShape.ArrowCursor)
        self.update()

    def leaveEvent(self, event):
        self.pointer = None
        self.unsetCursor()
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        w, h = self.width(), self.height()
        dark = self.background != 1
        p.fillRect(self.rect(), QColor("#0b1220" if dark else "#edf2fa"))
        if self.background == 2:
            for y in range(0, h, 16):
                for x in range((y // 16 % 2) * 16, w, 32):
                    p.fillRect(x, y, 16, 16, QColor("#1c283a"))
        elif dark:
            halo = QRadialGradient(w * .18, h * .46, h)
            tint = QColor(self.style.accent_color)
            tint.setAlpha(42)
            halo.setColorAt(0, tint)
            tint.setAlpha(0)
            halo.setColorAt(1, tint)
            p.fillRect(self.rect(), halo)
            p.setPen(QColor("#29374c"))
            for y in range(10, h, 20):
                for x in range(10, w, 20):
                    p.drawPoint(x, y)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        size = self.style.size
        phase = self.index / self.count
        # macOS uses points and Retina artwork. Windows uses physical pixels.
        ratio = self.devicePixelRatioF()
        pixels = round(size * ratio) if MAC else size
        small = frame(self.style, pixels, self.role, phase)
        small.setDevicePixelRatio(ratio)
        caption = QColor("#afc0da" if dark else "#42536a")
        p.setPen(caption)
        for x, scale, text in [(w * 17 // 100, 2.5, "2.5× 확대"),
                               (w * 45 // 100, 1, f"1:1   ·   {size} {UNIT}")]:
            side = round(pixels * scale)
            image = small if scale == 1 else frame(self.style, side, self.role, phase)
            image.setDevicePixelRatio(ratio)
            half = side / (2 * ratio)
            p.drawImage(QPointF(x - half, (h - 28) / 2 - half), image)
            p.drawText(QRect(x - 72, h - 37, 144, 25), CENTER, text)
        area = self.test_area()
        p.setPen(QPen(QColor("#536682" if dark else "#92a1b8"), 1, Qt.PenStyle.DashLine))
        p.drawRoundedRect(area, 10, 10)
        if self.pointer:
            offset = QPointF(*get_hotspot(self.role, size)) / (1 if MAC else ratio)
            p.drawImage(QPointF(self.pointer) - offset, small)
        else:
            p.setPen(caption)
            p.drawText(area, CENTER, "여기로 마우스를 옮겨\n커서를 테스트해 보세요")
        p.end()


class Studio(QWidget):
    def __init__(self, root=DATA_DIR):
        super().__init__()
        self.root = root
        self.store = StyleStore(root / "styles.json")
        self.loading = False
        self.setObjectName("window")
        self.setMinimumSize(840, 540)
        self.setWindowTitle("Cursor Studio v1.1.0")
        self.setWindowIcon(QIcon(QPixmap.fromImage(frame(default_presets()[0], 64))))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(21, 16, 21, 20)
        layout.setSpacing(16)
        logo = QLabel()
        logo.setPixmap(self.windowIcon().pixmap(36, 36))
        self.status = label("편집 내용은 자동 저장됩니다", "muted")
        self.restore = button("이전 설정 복원", lambda: self.switch(True))
        layout.addLayout(row(logo, label("Cursor Studio", "brand"), None, self.status,
                             self.restore, button("시스템에 적용", lambda: self.switch(False), "primary"),
                             gap=12))
        content = row(gap=18)
        layout.addLayout(content, 1)
        sidebar = QVBoxLayout()
        sidebar.setSpacing(10)
        content.addLayout(sidebar)
        self.count = label("", "count")
        sidebar.addLayout(row(label("내 스타일", "title"), self.count, None))
        self.items = QListWidget()
        self.items.setFixedWidth(263)
        self.items.setIconSize(QSize(32, 32))
        self.items.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.items.currentRowChanged.connect(self.select)
        sidebar.addWidget(self.items)
        self.delete = button("삭제", self.remove)
        sidebar.addLayout(row(button("＋ 새 스타일", self.create),
                              button("복제", lambda: self.create(True)), self.delete))
        self.keep_size = QCheckBox("로그인할 때 커서 크기 유지")
        self.keep_size.setToolTip("로그인 시 마지막으로 적용한 커서를 복원합니다.")
        self.keep_size.setChecked(backend.login_enabled())
        self.keep_size.toggled.connect(self.change_login)
        sidebar.addWidget(self.keep_size)
        if MAC:
            sidebar.addWidget(button("테마 내보내기 (.cape)", self.export_cape))
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content.addWidget(scroll, 1)
        body = QWidget()
        body.setObjectName("body")
        scroll.setWidget(body)
        editor = QVBoxLayout(body)
        editor.setContentsMargins(0, 0, 0, 0)
        editor.setSpacing(14)
        self.preview = Preview()
        self.bg = QComboBox()
        self.bg.addItems(["다크 배경", "라이트 배경", "체크 배경"])
        self.bg.currentIndexChanged.connect(self.background)
        editor.addLayout(row(label("라이브 미리보기", "title"), None, self.bg))
        editor.addWidget(self.preview, 2)
        roles, self.role_group = segments(ROLES, self.role)
        editor.addLayout(roles)
        self.name = QLineEdit()
        self.name.setMaxLength(80)
        self.name.textEdited.connect(lambda value: self.edit("name", value))
        name_row = row(label("스타일 이름"), self.name, gap=15)
        editor.addLayout(name_row)
        columns = row(gap=14)
        editor.addLayout(columns, 3)
        left, right = panel(columns), panel(columns)
        self.build_shape(left)
        self.build_colors(right)
        selected = self.store.get(self.store.active_id) or self.store.styles[0]
        self.populate(selected)
        screen = self.screen().availableGeometry()
        self.resize(min(1150, screen.width() - 20), min(800, screen.height() - 55))

    def build_shape(self, layout):
        layout.addWidget(label("모양과 모션", "title"))
        self.combos = {}
        for field, caption, options in [("shape", "모양", SHAPES), ("motion", "모션", MOTIONS)]:
            combo = QComboBox()
            for value, text in options:
                combo.addItem(text, value)
            combo.currentIndexChanged.connect(
                lambda i, key=field, box=combo: self.edit(key, box.itemData(i)))
            self.combos[field] = combo
            choice = row(label(caption), combo, gap=16)
            choice.itemAt(0).widget().setFixedWidth(46)
            choice.setStretch(1, 1)
            layout.addLayout(choice)
            if field == "shape":
                sizes, self.sizes = segments([(s, f"{s}") for s in SIZES],
                                             lambda v: self.edit("size", v))
                layout.addWidget(label(f"크기 ({UNIT})", "muted"))
                layout.addLayout(sizes)
            else:
                speed, self.speed = segments(MOTION_SPEEDS, lambda v: self.edit("motion_speed", v))
                layout.addWidget(label("속도", "muted"))
                layout.addLayout(speed)
        layout.addStretch()
        self.checks = {}
        for key, title in [("use_gradient", "그라데이션"), ("shadow", "그림자")]:
            check = QCheckBox(title)
            check.toggled.connect(lambda value, k=key: self.edit(k, value))
            self.checks[key] = check
        layout.addLayout(row(*self.checks.values()))

    def build_colors(self, layout):
        layout.addWidget(label("색상과 효과", "title"))
        grid = QGridLayout()
        self.colors = {}
        for i, (key, text) in enumerate(COLORS.items()):
            btn = button("", lambda checked, k=key: self.choose_color(k))
            self.colors[key] = btn
            grid.addWidget(label(text, "muted"), 2 * (i // 2), i % 2)
            grid.addWidget(btn, 2 * (i // 2) + 1, i % 2)
        layout.addLayout(grid)
        layout.addWidget(label("빠른 팔레트  ·  메인 색상", "muted"))
        palette = row(gap=4)
        for color in QUICK_SWATCHES:
            swatch = button("", lambda checked, c=color: self.edit("fill_color", c))
            swatch.setToolTip(color)
            swatch.setFixedSize(24, 24)
            swatch.setStyleSheet("QPushButton { background:" + color +
                                 "; min-height:0; padding:0; border-radius:12px; }")
            palette.addWidget(swatch)
        layout.addLayout(palette)
        layout.addStretch()
        self.sliders = {}
        for key, title, limit in [("outline_width", "테두리 두께", 35), ("glow", "글로우 강도", 20)]:
            slider = QSlider(Qt.Orientation.Horizontal)
            slider.setRange(0, limit)
            divisor = 10 if key == "outline_width" else 20
            slider.valueChanged.connect(lambda v, k=key, d=divisor: self.edit(k, v / d))
            number = label("", "count")
            number.setFixedWidth(46)
            self.sliders[key] = slider, divisor, number
            layout.addLayout(row(label(title), slider, number, gap=12))

    def populate(self, selected):
        self.items.clear()
        for style in self.store.styles:
            item = QListWidgetItem()
            item.setSizeHint(QSize(0, 49))
            self.update_item(item, style)
            self.items.addItem(item)
        self.count.setText(str(len(self.store.styles)))
        self.items.setCurrentRow(self.store.styles.index(selected))
        self.restore.setEnabled((self.root / ("previous.cape" if MAC else "previous.json")).exists())

    def update_item(self, item, style):
        active = self.store.active_id == style.id
        item.setText(("●  " if active else "") + (style.name.strip() or "이름 없음"))
        item.setToolTip(("마지막으로 적용한 스타일\n" if active else "") + style.name)
        item.setIcon(QIcon(QPixmap.fromImage(frame(style, 32))))

    def select(self, index):
        if index < 0:
            return
        self.loading = True
        style = self.style = self.store.styles[index]
        self.name.setText(style.name)
        self.sizes.button(SIZES.index(style.size)).setChecked(True)
        self.speed.button([v for v, _ in MOTION_SPEEDS].index(style.motion_speed)).setChecked(True)
        for key, box in self.combos.items():
            box.setCurrentIndex(box.findData(getattr(style, key)))
        for key, check in self.checks.items():
            check.setChecked(getattr(style, key))
        for key, (slider, divisor, _) in self.sliders.items():
            slider.setValue(round(getattr(style, key) * divisor))
        self.delete.setEnabled(style.id != self.store.active_id)
        self.loading = False
        self.refresh()

    def refresh(self):
        for key, btn in self.colors.items():
            color = getattr(self.style, key)
            r, g, b, _ = QColor(color).getRgb()
            ink = "#0c1019" if .299 * r + .587 * g + .114 * b > 140 else "white"
            btn.setText(color)
            btn.setStyleSheet(f"background: {color}; color: {ink}; font-weight: bold;")
        self.sliders["glow"][2].setText(f"{self.style.glow:.0%}")
        self.sliders["outline_width"][2].setText(f"{self.style.outline_width:.1f} px")
        self.preview.refresh(self.style)

    def edit(self, key, value):
        if self.loading:
            return
        setattr(self.style, key, value)
        self.refresh()
        self.update_item(self.items.currentItem(), self.style)
        self.store.save()
        self.status.setText("저장됨  ·  변경 사항은 적용 후 반영됩니다")

    def role(self, value):
        self.preview.role = value
        self.preview.refresh(self.style)

    def background(self, index):
        self.preview.background = index
        self.preview.update()

    def choose_color(self, key):
        color = QColorDialog.getColor(QColor(getattr(self.style, key)), self, COLORS[key])
        if color.isValid():
            self.edit(key, color.name().upper())
            if key == "gradient_color":
                self.checks["use_gradient"].setChecked(True)

    def create(self, duplicate=False):
        style = self.style.clone() if duplicate else CursorStyle()
        self.store.add(style)
        self.populate(style)
        self.name.setFocus()
        self.name.selectAll()

    def remove(self):
        if QMessageBox.question(self, "스타일 삭제", "선택한 스타일을 삭제할까요?") == QMessageBox.StandardButton.Yes:
            self.store.remove(self.style.id)
            self.populate(self.store.styles[0])

    def export_cape(self):
        filename, _ = QFileDialog.getSaveFileName(
            self, "테마 내보내기", self.style.slug() + ".cape", "Mousecape (*.cape)")
        if filename:
            try:
                backend.export_cape(self.style, filename)
                self.status.setText("테마 파일을 저장했습니다")
            except (OSError, ValueError) as exc:
                QMessageBox.critical(self, "내보내기 오류", str(exc))

    def change_login(self, enabled):
        try:
            backend.set_login_enabled(enabled)
            self.status.setText("로그인 시 크기 복원 켜짐" if enabled else "로그인 시 크기 복원 꺼짐")
        except (OSError, ValueError) as exc:
            with QSignalBlocker(self.keep_size):
                self.keep_size.setChecked(not enabled)
            QMessageBox.critical(self, "로그인 설정 오류", str(exc))

    def switch(self, restore):
        try:
            if restore:
                backend.restore_theme(self.root)
                self.store.active_id = None
                self.status.setText(f"이전 {PLATFORM} 커서를 복원했습니다")
            else:
                count = backend.apply_theme(self.style, self.root)
                self.store.active_id = self.style.id
                self.status.setText(f"{PLATFORM} 커서 {count}/{len(ROLES)}종 · {self.style.size}{UNIT} 적용")
            self.store.save()
            if restore and self.keep_size.isChecked():
                backend.set_login_enabled(False)
                with QSignalBlocker(self.keep_size):
                    self.keep_size.setChecked(False)
        except (OSError, ValueError) as exc:
            QMessageBox.critical(self, "커서 설정 오류", str(exc))
        self.populate(self.style)


def main():
    if sys.argv[1:] == [backend.LOGIN_FLAG]:
        try:
            backend.restore_login_size()
        except (OSError, ValueError):
            return 1
        return 0
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.styleHints().setColorScheme(Qt.ColorScheme.Dark)
    app.setFont(QFont("Apple SD Gothic Neo" if MAC else "Malgun Gothic", 10))
    app.setStyleSheet(CSS.replace("Segoe UI", "Helvetica Neue") if MAC else CSS)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(DATA_DIR / "studio.lock"))
    lock.setStaleLockTime(0)
    if not lock.tryLock(0):
        QMessageBox.information(None, "Cursor Studio", "Cursor Studio가 이미 실행 중입니다.")
        return
    window = Studio()
    window.show()
    if sys.argv[1:] == ["--smoke-test"]:
        window.grab()
        QTimer.singleShot(200, app.quit)
    app.exec()


if __name__ == "__main__":
    sys.exit(main())
