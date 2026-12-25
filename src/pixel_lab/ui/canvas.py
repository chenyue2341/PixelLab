"""Display-only zoom and pan for the editor canvas."""

import math

from PySide6.QtCore import Qt, Signal, QRectF
from PySide6.QtGui import QBrush, QColor, QImage, QPainter, QPixmap
from PySide6.QtWidgets import QGraphicsScene, QGraphicsView


class Canvas(QGraphicsView):
    zoom_changed = Signal(int)

    def __init__(self):
        super().__init__()
        self.setScene(QGraphicsScene(self))
        self.photo = self.scene().addPixmap(QPixmap())
        self.photo.setTransformationMode(Qt.SmoothTransformation)
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.fitting = True
        self._source = None
        tile = QPixmap(24, 24)
        tile.fill(QColor("#34373b"))
        with QPainter(tile) as painter:
            for origin in (0, 12):
                painter.fillRect(origin, origin, 12, 12, QColor("#292c30"))
        self.transparency = QBrush(tile)

    def drawBackground(self, painter, rect):
        super().drawBackground(painter, rect)
        if self._source is not None:
            # Keep checks at a readable scale regardless of image zoom.
            bounds = painter.worldTransform().mapRect(self.sceneRect())
            painter.save()
            painter.resetTransform()
            painter.fillRect(bounds, self.transparency)
            painter.restore()

    def display(self, pixels):
        """Install one committed frame; angle changes do not enter this path."""
        if pixels is self._source:
            return
        height, width, channels = pixels.shape
        fmt = QImage.Format_RGBA8888 if channels == 4 else QImage.Format_RGB888
        view = QImage(pixels.data, width, height, pixels.strides[0], fmt)
        self.photo.setPixmap(QPixmap.fromImage(view.copy()))
        self.photo.setPos(-width / 2, -height / 2)
        self.photo.setTransformOriginPoint(width / 2, height / 2)
        self.photo.setRotation(0)
        self._source = pixels
        # The diameter encloses the whole pixel rectangle at every angle.
        side = math.ceil(math.hypot(width, height))
        self.scene().setSceneRect(QRectF(-side / 2, -side / 2, side, side))
        if self.fitting:
            self.fit()

    def preview_rotation(self, degrees):
        # Positive rotation in Qt's downward-y coordinate system is clockwise.
        self.photo.setRotation(degrees)

    def fit(self):
        self.fitting = True
        # The pixmap item's shape may omit fully transparent margins.
        self.fitInView(self.sceneRect(), Qt.KeepAspectRatio)
        self.zoom_changed.emit(round(self.transform().m11() * 100))

    def zoom(self, factor):
        self.fitting = False
        current = self.transform().m11()
        target = min(max(16, current), max(min(0.01, current), current * factor))
        self.scale(target / current, target / current)
        self.zoom_changed.emit(round(target * 100))

    def wheelEvent(self, event):
        if event.angleDelta().y():
            self.zoom(1.25 if event.angleDelta().y() > 0 else 0.8)
        event.accept()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.fitting and not self.photo.pixmap().isNull():
            self.fit()
