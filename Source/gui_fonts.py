"""Explicitly keep point and pixel font sizes distinct."""
from PySide6 import QtGui

def ensure_point_font(font, logical_dpi=96.0):
    result = QtGui.QFont(font)
    if result.pointSizeF() > 0:
        return result
    pixels = result.pixelSize()
    dpi = logical_dpi if isinstance(logical_dpi, (int, float)) and logical_dpi > 0 else 96.0
    points = pixels * 72.0 / dpi if pixels > 0 else 10.0
    result.setPointSizeF(points)
    return result
