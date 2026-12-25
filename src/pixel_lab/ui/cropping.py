"""Crop gestures in committed image coordinates, overlay in logical screen pixels."""

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen

from pixel_lab.algorithms.geometry import fit_ratio


def clamp(value, low, high):
    return min(high, max(low, value))


def centered(size, ratio):
    w, h = size
    a, b = fit_ratio(w, h, ratio) if ratio else size
    x, y = (w - a) // 2, (h - b) // 2
    return x, y, x + a, y + b


def drag_box(size, box, handle, start, point, ratio):
    w, h = size
    l, t, r, b = box
    x, y = point
    if handle == "move":
        dx = clamp(x - start[0], -l, w - r)
        dy = clamp(y - start[1], -t, h - b)
        return l + dx, t + dy, r + dx, b + dy
    if handle == "new":
        l = r = start[0]
        t = b = start[1]
        if x == l or y == t:
            return box
        handle = ("l" if x < l else "r") + ("t" if y < t else "b")
    # Anchor the opposite edge/corner. A side drag expands around the other axis' center.
    ax, ay = (r if "l" in handle else l), (b if "t" in handle else t)
    sx, sy = (-1 if "l" in handle else 1), (-1 if "t" in handle else 1)
    max_w = (ax if sx < 0 else w - ax) if handle not in ("t", "b") else w
    max_h = (ay if sy < 0 else h - ay) if handle not in ("l", "r") else h
    a = clamp((x - ax) * sx, 1, max_w) if handle not in ("t", "b") else r - l
    d = clamp((y - ay) * sy, 1, max_h) if handle not in ("l", "r") else b - t
    if ratio:
        if handle in ("l", "r"):
            a, d = fit_ratio(a, max_h, ratio)
        elif handle in ("t", "b"):
            a, d = fit_ratio(max_w, d, ratio)
        else:
            a, d = fit_ratio(a, d, ratio)
    left = clamp((l + r - a) // 2, 0, w - a) if handle in ("t", "b") else min(ax, ax + sx*a)
    top = clamp((t + b - d) // 2, 0, h - d) if handle in ("l", "r") else min(ay, ay + sy*d)
    return left, top, left + a, top + d


def hit(rect, pos):
    def edge(p, low, high, names):
        if min(abs(p-low), abs(p-high)) <= 7:
            return names[int(abs(p-high) < abs(p-low))]
        return ""
    if rect.adjusted(-7, -7, 7, 7).contains(pos):
        return (edge(pos.x(), rect.left(), rect.right(), "lr") +
                edge(pos.y(), rect.top(), rect.bottom(), "tb")) or "move"
    return "new"


def overlay(painter, image, rect):
    painter.save()
    painter.resetTransform()
    mask = QPainterPath()
    mask.addRect(image)
    mask.addRect(rect)
    painter.fillPath(mask, QColor(0, 0, 0, 145))
    painter.setPen(QPen(QColor(255, 255, 255, 165), 1))
    for f in (1/3, 2/3):
        x = rect.left() + rect.width()*f
        y = rect.top() + rect.height()*f
        painter.drawLine(QPointF(x, rect.top()), QPointF(x, rect.bottom()))
        painter.drawLine(QPointF(rect.left(), y), QPointF(rect.right(), y))
    painter.setPen(QPen(QColor("#ffffff"), 1))
    painter.setBrush(Qt.NoBrush)
    painter.drawRect(rect)
    for x in (rect.left(), rect.center().x(), rect.right()):
        for y in (rect.top(), rect.center().y(), rect.bottom()):
            if QPointF(x, y) != rect.center():
                painter.fillRect(QRectF(x-3, y-3, 6, 6), QColor("#7ee0c1"))
    painter.restore()
