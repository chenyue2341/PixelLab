"""Display-only zoom and pan for the editor canvas."""

from PySide6.QtCore import Qt, Signal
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
        self.has_alpha = False
        tile = QPixmap(24, 24)
        tile.fill(QColor("#3b414b"))
        with QPainter(tile) as painter:
            for origin in (0, 12):
                painter.fillRect(origin, origin, 12, 12, QColor("#2c313b"))
        self.transparency = QBrush(tile)

    def drawBackground(self, painter, rect):
        super().drawBackground(painter, rect)
        if self.has_alpha:
            # Keep checks at a readable scale regardless of image zoom.
            bounds = painter.worldTransform().mapRect(self.sceneRect())
            painter.save()
            painter.resetTransform()
            painter.fillRect(bounds, self.transparency)
            painter.restore()

    def display(self, pixels):
        height, width, channels = pixels.shape
        self.has_alpha = channels == 4
        fmt = QImage.Format_RGBA8888 if channels == 4 else QImage.Format_RGB888
        view = QImage(pixels.data, width, height, pixels.strides[0], fmt)
        self.photo.setPixmap(QPixmap.fromImage(view.copy()))
        self.setSceneRect(self.photo.boundingRect())
        if self.fitting:
            self.fit()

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
