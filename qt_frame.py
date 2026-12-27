"""Convert Cairo images to independently owned Qt pixels."""
from PySide6.QtGui import QImage

from renderer import render_cursor_surface


def frame(style, size, role="default", phase=0.0):
    surface = render_cursor_surface(style, size, role, phase)
    return QImage(surface.get_data(), size, size, surface.get_stride(),
                  QImage.Format.Format_ARGB32_Premultiplied).copy()
