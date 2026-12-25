"""Original PixelLab vector strokes, painted at the active screen density."""

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QApplication


def draw(painter, name):
    def line(*points):
        path = QPainterPath()
        path.moveTo(*points[0])
        for point in points[1:]:
            path.lineTo(*point)
        painter.drawPath(path)

    def circle(x, y, radius):
        painter.drawEllipse(QRectF(x - radius, y - radius, radius * 2, radius * 2))

    def mirror():
        painter.translate(24, 0)
        painter.scale(-1, 1)

    if name == "brand":
        painter.setPen(Qt.NoPen)
        for i, tone in enumerate(("#368875", "#58c3a2", "#89f2cb")):
            painter.setBrush(QColor(tone))
            painter.drawRoundedRect(QRectF(1 + 4*i, 9 - 4*i, 14, 14), 3, 3)
        painter.setBrush(QColor("#1a2826"))
        painter.drawRoundedRect(QRectF(13, 5, 6, 6), 1.5, 1.5)
    elif name in ("undo", "redo", "restore"):
        if name == "redo":
            mirror()
        line((8, 3), (3, 8), (8, 13))
        path = QPainterPath()
        path.moveTo(3, 8)
        path.lineTo(14, 8)
        path.cubicTo(23, 8, 23, 20, 14, 20)
        path.lineTo(11, 20)
        painter.drawPath(path)
    elif name == "open":
        line((3, 18), (3, 5), (10, 5), (12, 8), (20, 8), (20, 11))
        line((3, 19), (6, 11), (22, 11), (19, 19), (3, 19))
    elif name == "export":
        line((5, 15), (5, 20), (19, 20), (19, 15))
        line((12, 15), (12, 3))
        line((7, 8), (12, 3), (17, 8))
    elif name == "crop":
        line((6, 2), (6, 18), (22, 18))
        line((2, 6), (18, 6), (18, 22))
    elif name == "light":
        circle(12, 12, 4)
        for _ in range(8):
            line((12, 2), (12, 4))
            painter.translate(12, 12)
            painter.rotate(45)
            painter.translate(-12, -12)
    elif name == "color":
        for x, y in ((12, 8), (7.5, 15), (16.5, 15)):
            circle(x, y, 5.3)
    elif name == "curve":
        line((3, 3), (3, 21), (21, 21))
        path = QPainterPath()
        path.moveTo(3, 17)
        path.cubicTo(16, 17, 8, 5, 21, 4)
        painter.drawPath(path)
        circle(12, 11, 1.6)
    elif name == "detail":
        line((12, 2), (21, 12), (12, 22), (3, 12), (12, 2))
        line((12, 7), (16, 12), (12, 17), (8, 12), (12, 7))
    elif name == "face":
        circle(12, 8, 4.5)
        path = QPainterPath()
        path.moveTo(4, 21)
        path.cubicTo(4, 12, 20, 12, 20, 21)
        painter.drawPath(path)
    elif name == "type":
        line((4, 7), (4, 4), (20, 4), (20, 7))
        line((12, 4), (12, 20))
        line((8, 20), (16, 20))
    elif name == "fit":
        for _ in range(4):
            line((3, 9), (3, 3), (9, 3))
            painter.translate(24, 0)
            painter.rotate(90)
    elif name in ("plus", "minus"):
        line((5, 12), (19, 12))
        if name == "plus":
            line((12, 5), (12, 19))
    elif name in ("cw", "ccw", "reset", "half"):
        if name in ("ccw", "reset"):
            mirror()
        path = QPainterPath()
        path.arcMoveTo(QRectF(4, 4, 16, 16), 0)
        path.arcTo(QRectF(4, 4, 16, 16), 0, 180 if name == "half" else 270)
        painter.drawPath(path)
        if name == "half":
            line((1, 9), (4, 12), (7, 9))
        else:
            line((16, 8), (20, 12), (23, 8))
    elif name == "photo":
        painter.drawRoundedRect(QRectF(2, 4, 20, 16), 3, 3)
        line((3, 17), (9, 11), (14, 16), (18, 12), (22, 16))
        circle(15, 9, 1.4)
    else:
        raise ValueError(name)


def icon(name, side=20, tint="#dae0e5"):
    result = QIcon()
    for mode, color in [(QIcon.Normal, tint), (QIcon.Active, "#9ef2d4"),
                        (QIcon.Disabled, "#72797e")]:
        for ratio in {1, 2, QApplication.primaryScreen().devicePixelRatio()}:
            extent = round(side * ratio)
            bitmap = QPixmap(extent, extent)
            bitmap.fill(Qt.transparent)
            with QPainter(bitmap) as painter:
                painter.setRenderHint(QPainter.Antialiasing)
                painter.scale(extent / 24, extent / 24)
                painter.setPen(QPen(QColor(color), 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                draw(painter, name)
            bitmap.setDevicePixelRatio(ratio)
            result.addPixmap(bitmap, mode)
    return result
