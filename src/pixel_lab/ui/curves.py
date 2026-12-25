"""Interactive RGB transfer curve and measured luma distributions."""

from PySide6.QtCore import QPointF, QRectF, Qt, Signal, QSignalBlocker
from PySide6.QtGui import QColor, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QLabel, QPushButton, QWidget

from pixel_lab.algorithms.histogram import distribution, equalize
from pixel_lab.algorithms.tone import curve_lut, map_rgb
from pixel_lab.ui.tonal import TonePage

MINT = "#7ee0c1"
ENDPOINTS = ((0, 0), (255, 255))


class Curve(QWidget):
    changed = Signal()

    def __init__(self):
        super().__init__()
        self.setFixedHeight(186)
        self.setAccessibleName("RGB 输入输出曲线")
        self.points = list(ENDPOINTS)
        self.drag = None

    def area(self):
        return QRectF(11, 10, self.width()-22, self.height()-20)

    def screen(self, x, y):
        r = self.area()
        return QPointF(r.left()+r.width()*x/255, r.bottom()-r.height()*y/255)

    def values(self, pos):
        r = self.area()
        x = round((pos.x()-r.left())*255/r.width())
        y = round((r.bottom()-pos.y())*255/r.height())
        return max(1, min(254, x)), max(0, min(255, y))

    def paintEvent(self, event):
        with QPainter(self) as p:
            p.fillRect(self.rect(), QColor("#181a1d"))
            r = self.area()
            p.setPen(QColor("#393d42"))
            for k in range(5):
                x = r.left()+k*r.width()/4
                y = r.top()+k*r.height()/4
                p.drawLine(QPointF(x, r.top()), QPointF(x, r.bottom()))
                p.drawLine(QPointF(r.left(), y), QPointF(r.right(), y))
            p.setRenderHint(QPainter.Antialiasing)
            p.setPen(QPen(QColor("#777e82"), 1, Qt.DashLine))
            p.drawLine(r.bottomLeft(), r.topRight())
            p.setPen(QPen(QColor(MINT), 2))
            nodes = [self.screen(*pt) for pt in self.points]
            p.drawPolyline(QPolygonF(nodes))
            p.setBrush(QColor("#202225"))
            for node in nodes:
                p.drawEllipse(node, 4, 4)

    def mousePressEvent(self, event):
        pos = event.position()
        i = min(range(len(self.points)), key=lambda j: (self.screen(*self.points[j])-pos).manhattanLength())
        near = (self.screen(*self.points[i])-pos).manhattanLength() <= 10
        if near and i in (0, len(self.points)-1):
            return
        if event.button() == Qt.RightButton:
            if near:
                self.drag = None
                self.points.pop(i)
                self.changed.emit()
                self.update()
        elif event.button() == Qt.LeftButton:
            if not near:
                x, y = self.values(pos)
                i = next(j for j, pt in enumerate(self.points) if pt[0] >= x)
                if self.points[i][0] != x:
                    self.points.insert(i, (x, y))
                else:
                    self.points[i] = (x, y)
            self.drag = i
            self.changed.emit()
            self.update()

    def mouseMoveEvent(self, event):
        if self.drag is None:
            return
        i = self.drag
        x, y = self.values(event.position())
        x = max(self.points[i-1][0]+1, min(x, self.points[i+1][0]-1))
        if (x, y) != self.points[i]:
            self.points[i] = x, y
            self.changed.emit()
            self.update()

    def mouseReleaseEvent(self, event):
        self.drag = None


class Histogram(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(100)
        self.data = []

    def paintEvent(self, event):
        with QPainter(self) as p:
            p.fillRect(self.rect(), QColor("#181a1d"))
            peak = max((counts.max() for counts, _ in self.data), default=0) or 1
            for (counts, cdf), color in zip(self.data, ("#929baa", MINT)):
                path = QPolygonF()
                bar = QColor(color)
                bar.setAlpha(155)
                p.setPen(bar)
                for i in range(256):
                    x = i*(self.width()-1)/255
                    h = self.height()-2
                    if counts[i]:
                        p.drawLine(QPointF(x, h), QPointF(x, h-h*counts[i]/peak))
                    path.append(QPointF(x, h-h*cdf[i]))
                p.setPen(QColor(color))
                p.drawPolyline(path)


class CurvePage(TonePage):
    def __init__(self, editor):
        super().__init__(editor, "曲线")
        self.readout = QLabel("输入 → 输出   0–255", objectName="muted")
        self.col.addWidget(self.readout)
        self.graph = Curve()
        self.graph.changed.connect(self.preview)
        self.col.addWidget(self.graph)
        self.col.addWidget(QLabel("左键添加或拖动 · 右键删除", objectName="muted"))
        self.toggle = QPushButton("亮度直方图均衡化")
        self.toggle.setCheckable(True)
        self.toggle.toggled.connect(self.preview)
        self.col.addWidget(self.toggle)
        self.col.addWidget(QLabel("灰：当前   绿：预览   折线：CDF", objectName="muted"))
        self.chart = Histogram()
        self.col.addWidget(self.chart)
        self.actions()

    def clear(self):
        self.graph.points = list(ENDPOINTS)
        self.graph.drag = None
        self.graph.update()
        self.readout.setText("输入 → 输出   0–255")
        with QSignalBlocker(self.toggle):
            self.toggle.setChecked(False)
        if self.editor.document:
            self.chart.data = [distribution(self.editor.document.current)]
            self.chart.update()
            self.status(False)

    def preview(self):
        points = tuple(self.graph.points)
        enabled = self.toggle.isChecked()
        if self.graph.drag is not None:
            x, y = points[self.graph.drag]
            self.readout.setText(f"输入 {x}   →   输出 {y}")
        else:
            self.readout.setText("输入 → 输出   0–255")

        def transform(image):
            if points != ENDPOINTS:
                image = map_rgb(image, curve_lut(points))
            return equalize(image) if enabled else image

        pixels = self.editor.preview_pixels("curve", (points, enabled), transform)
        if pixels is None:
            return
        self.chart.data[1:] = [distribution(pixels)]
        self.chart.update()
        self.status(enabled or points != ENDPOINTS)
