"""Display-only zoom and pan for the editor canvas."""

import math

from PySide6.QtCore import Qt, Signal, QRectF
from PySide6.QtGui import QBrush, QColor, QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QGraphicsScene, QGraphicsView


from pixel_lab.ui.cropping import clamp, drag_box, hit, overlay


class Canvas(QGraphicsView):
    text_moved = Signal(int, int)
    crop_changed = Signal(object)
    zoom_changed = Signal(int)

    def __init__(self):
        super().__init__()
        self.setScene(QGraphicsScene(self))
        self.photo = self.scene().addPixmap(QPixmap())
        self.photo.setTransformationMode(Qt.SmoothTransformation)
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.box = self.gesture = self.ratio = None
        self.text_box = None
        self.setMouseTracking(True)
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

    def display(self, pixels, *, refit=False):
        """Install one committed frame; angle changes do not enter this path."""
        if pixels is self._source:
            return
        same_size = self._source is not None and self._source.shape[:2] == pixels.shape[:2]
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
        if self.fitting and (not same_size or refit):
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

    def set_box(self, box):
        self.box = box
        if box is None:
            self.gesture = None
            self.viewport().unsetCursor()
        self.viewport().update()

    def screen_box(self):
        l, t, r, b = self.box
        return self.photo.deviceTransform(self.viewportTransform()).mapRect(QRectF(l, t, r-l, b-t))

    def set_text_box(self, box):
        self.text_box = box
        if box is None:
            self.gesture = None
            self.viewport().unsetCursor()
        self.viewport().update()

    def image_point(self, pos):
        inverse, _ = self.photo.deviceTransform(self.viewportTransform()).inverted()
        return inverse.map(pos)

    def drawForeground(self, painter, rect):
        if self.text_box is not None:
            painter.save()
            painter.setWorldTransform(self.photo.deviceTransform(self.viewportTransform()))
            bounds = QRectF(*self.text_box)
            for color, width, style in (("#152124", 3, Qt.SolidLine), ("#89e8c9", 1, Qt.DashLine)):
                pen = QPen(QColor(color), width, style)
                pen.setCosmetic(True)
                painter.setPen(pen)
                painter.drawRect(bounds)
            painter.restore()
        if self.box is not None:
            transform = self.photo.deviceTransform(self.viewportTransform())
            overlay(painter, transform.mapRect(self.photo.boundingRect()), self.screen_box())

    def pixel_point(self, pos):
        local = self.image_point(pos)
        h, w = self._source.shape[:2]
        return clamp(round(local.x()), 0, w), clamp(round(local.y()), 0, h)

    def handle_at(self, event):
        handle = hit(self.screen_box(), event.position())
        if event.modifiers() & Qt.ShiftModifier:
            return "new"
        if handle == "move" and self.box == (0, 0, *self._source.shape[1::-1]):
            return "new"
        return handle

    def mousePressEvent(self, event):
        if (self.text_box and event.button() == Qt.LeftButton
                and not event.modifiers() & Qt.ControlModifier):
            point = self.image_point(event.position())
            box = QRectF(*self.text_box)
            if box.contains(point):
                self.gesture = ("text", point, box.topLeft())
                self.viewport().setCursor(Qt.ClosedHandCursor)
                return
            if self.photo.boundingRect().contains(point):
                origin = point - box.center() + box.topLeft()
                self.gesture = ("text", point, origin)
                self.mouseMoveEvent(event)
                return
        if self.box is not None and event.button() == Qt.LeftButton:
            pos = event.position()
            if event.modifiers() & Qt.ControlModifier:
                self.gesture = ("pan", pos, None)
                self.viewport().setCursor(Qt.ClosedHandCursor)
            else:
                self.gesture = (self.handle_at(event), self.pixel_point(pos), self.box)
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.text_box:
            point = self.image_point(event.position())
            if self.gesture and self.gesture[0] == "text":
                _, start, origin = self.gesture
                pos = origin + (point - start)
                x, y, w, h = self.text_box
                height, width = self._source.shape[:2]
                new_x = clamp(round(pos.x()), 1 - w, width - 1)
                new_y = clamp(round(pos.y()), 1 - h, height - 1)
                if (x, y) != (new_x, new_y):
                    self.text_moved.emit(new_x, new_y)
                return
            if not event.buttons():
                inside = QRectF(*self.text_box).contains(point)
                self.viewport().setCursor(Qt.OpenHandCursor if inside else Qt.CrossCursor)
            return super().mouseMoveEvent(event)
        if self.box is None:
            return super().mouseMoveEvent(event)
        if self.gesture:
            handle, start, box = self.gesture
            if handle == "pan":
                delta = event.position() - start
                for bar, shift in ((self.horizontalScrollBar(), delta.x()),
                                   (self.verticalScrollBar(), delta.y())):
                    bar.setValue(bar.value() - round(shift))
                self.gesture = ("pan", event.position(), None)
            else:
                new = drag_box(self._source.shape[1::-1], box, handle, start,
                               self.pixel_point(event.position()), self.ratio)
                if new != self.box:
                    self.crop_changed.emit(new)
        else:
            handle = self.handle_at(event)
            cursor = {"move": Qt.SizeAllCursor, "new": Qt.CrossCursor,
                      "lt": Qt.SizeFDiagCursor, "rb": Qt.SizeFDiagCursor,
                      "rt": Qt.SizeBDiagCursor, "lb": Qt.SizeBDiagCursor,
                      "l": Qt.SizeHorCursor, "r": Qt.SizeHorCursor,
                      "t": Qt.SizeVerCursor, "b": Qt.SizeVerCursor}
            self.viewport().setCursor(cursor[handle])

    def mouseReleaseEvent(self, event):
        if self.gesture and event.button() == Qt.LeftButton:
            self.mouseMoveEvent(event)
            self.gesture = None
            self.viewport().unsetCursor()
            return
        super().mouseReleaseEvent(event)
