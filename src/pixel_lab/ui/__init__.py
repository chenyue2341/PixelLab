"""PixelLab single-document desktop editor."""

from pathlib import Path

from PIL import Image
import cv2
from PySide6.QtCore import Qt, QSignalBlocker, QTimer
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import (
    QDoubleSpinBox, QSlider, QFileDialog, QFrame, QHBoxLayout, QLabel, QMainWindow,
    QMessageBox, QPushButton, QStackedWidget, QVBoxLayout, QWidget,
)

from pixel_lab.image_io import export_image, load_image
from pixel_lab.state import Document
from pixel_lab.ui.canvas import Canvas

FILTERS = "图片 (*.png *.jpg *.jpeg)"
STYLE = """
QWidget { background: #191c23; color: #edf0f6; font: 14px "Microsoft YaHei UI"; }
QFrame#bar, QFrame#tools, QLabel { background: transparent; }
QFrame#bar { border-bottom: 1px solid #383d47; }
QFrame#tools { border-left: 1px solid #383d47; }
QLabel#brand { font: bold 22px "Segoe UI"; color: #84e5c4; }
QLabel#heading { font-size: 19px; font-weight: bold; }
QLabel#muted { color: #a8afbd; font-size: 13px; }
QPushButton, QDoubleSpinBox { background: #2b303b; border: 1px solid #414754;
    border-radius: 6px; padding: 8px 13px; }
QPushButton:hover, QDoubleSpinBox:hover { background: #404856; }
QPushButton#primary { background: #84e5c4; color: #112e28; font-weight: bold; border: none; }
QPushButton#primary:hover { background: #a6f0d7; }
QPushButton:disabled, QPushButton#primary:disabled, QDoubleSpinBox:disabled {
    color: #828898; background: #232731; border: 1px solid #323844; }
QDoubleSpinBox { padding: 6px 8px; font-size: 17px; }
QDoubleSpinBox:focus { border-color: #84e5c4; }
QSlider::groove:horizontal { height: 5px; background: #414754; border-radius: 2px; }
QSlider::sub-page:horizontal { background: #84e5c4; border-radius: 2px; }
QSlider::handle:horizontal { background: #edf0f6; width: 15px; margin: -5px 0; border-radius: 7px; }
QSlider::handle:horizontal:disabled { background: #525864; }
QPushButton[quick="true"] { padding: 7px 3px; }
QGraphicsView, QWidget#empty { background: #101218; border: none; }
"""


def button(title, callback, shortcut=None, primary=False):
    control = QPushButton(title)
    control.clicked.connect(callback)
    if primary:
        control.setObjectName("primary")
    if shortcut:
        control.setShortcut(QKeySequence(shortcut))
        control.setToolTip(shortcut)
    return control


def label(text, style="muted"):
    control = QLabel(text)
    control.setObjectName(style)
    return control


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.document = None
        self.setWindowTitle("PixelLab")
        self.resize(1120, 740)
        self.setMinimumSize(780, 500)
        self.setStyleSheet(STYLE)
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        bar = QFrame(objectName="bar")
        row = QHBoxLayout(bar)
        row.setContentsMargins(20, 14, 20, 14)
        row.addWidget(label("PixelLab", "brand"))
        row.addSpacing(18)
        self.open_button = button("打开图片", self.open_image, "Ctrl+O")
        self.undo = button("撤销", self.undo_edit, "Ctrl+Z")
        self.redo = button("重做", self.redo_edit, "Ctrl+Y")
        self.export = button("导出图片", self.export_image, "Ctrl+Shift+S", True)
        row.addWidget(self.open_button)
        row.addStretch()
        row.addWidget(self.undo)
        row.addWidget(self.redo)
        row.addSpacing(12)
        row.addWidget(self.export)
        layout.addWidget(bar)

        body = QHBoxLayout()
        body.setSpacing(0)
        layout.addLayout(body, 1)
        self.pages = QStackedWidget()
        body.addWidget(self.pages, 1)
        empty = QWidget(objectName="empty")
        intro = QVBoxLayout(empty)
        intro.addStretch()
        intro.addWidget(label("打开一张图片开始编辑", "heading"), alignment=Qt.AlignCenter)
        intro.addWidget(label("PNG   /   JPEG"), alignment=Qt.AlignCenter)
        intro.addStretch()
        self.canvas = Canvas()
        self.pages.addWidget(empty)
        self.pages.addWidget(self.canvas)

        tools = QFrame(objectName="tools")
        tools.setFixedWidth(280)
        panel = QVBoxLayout(tools)
        panel.setContentsMargins(18, 18, 18, 16)
        panel.setSpacing(9)
        title = QHBoxLayout()
        title.addWidget(label("旋转", "heading"))
        title.addStretch()
        self.reset = button("重置", self.cancel_edit)
        self.reset.setToolTip("将本次角度归零，保留已应用的编辑")
        title.addWidget(self.reset)
        panel.addLayout(title)
        inputs = QHBoxLayout()
        inputs.addWidget(label("顺时针角度"))
        self.angle = QDoubleSpinBox()
        self.angle.setRange(0, 360)
        self.angle.setDecimals(1)
        self.angle.setSingleStep(0.1)
        self.angle.setSuffix("°")
        self.angle.setAlignment(Qt.AlignCenter)
        self.angle.setAccessibleName("顺时针旋转角度")
        inputs.addWidget(self.angle, 1)
        panel.addLayout(inputs)
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(0, 3600)
        self.slider.setPageStep(100)
        self.slider.setMinimumHeight(20)
        self.slider.setAccessibleName("旋转角度滑块")
        panel.addWidget(self.slider)
        ticks = QHBoxLayout()
        ticks.addWidget(label("0°"))
        ticks.addStretch()
        ticks.addWidget(label("180°"))
        ticks.addStretch()
        ticks.addWidget(label("360°"))
        panel.addLayout(ticks)
        shortcuts = QHBoxLayout()
        self.counterclockwise = button("逆 90°", lambda: self.angle.setValue(270))
        self.half_turn = button("180°", lambda: self.angle.setValue(180))
        self.clockwise = button("顺 90°", lambda: self.angle.setValue(90))
        self.quick_buttons = (self.counterclockwise, self.half_turn, self.clockwise)
        for control in self.quick_buttons:
            control.setProperty("quick", True)
            shortcuts.addWidget(control)
        panel.addLayout(shortcuts)
        self.result_size = label("旋转后  —")
        panel.addWidget(self.result_size)
        self.angle.valueChanged.connect(self.change_angle)
        self.slider.valueChanged.connect(lambda value: self.angle.setValue(value / 10))
        self.preview_timer = QTimer(self, singleShot=True, interval=32)
        self.preview_timer.timeout.connect(self.preview)
        self.slider.sliderReleased.connect(self.finish_drag)
        actions = QHBoxLayout()
        self.cancel = button("取消", self.cancel_edit, "Esc")
        self.apply = button("应用", self.apply_edit, "Return", True)
        actions.addWidget(self.cancel)
        actions.addWidget(self.apply)
        panel.addLayout(actions)
        self.info = label("")
        self.info.setWordWrap(True)
        panel.addWidget(self.info)
        panel.addStretch()
        self.restore = button("恢复原图", self.restore_original)
        panel.addWidget(self.restore)
        body.addWidget(tools)

        footer = QHBoxLayout()
        footer.setContentsMargins(18, 8, 18, 8)
        self.size_label = label("")
        footer.addWidget(self.size_label)
        footer.addStretch()
        self.zoom_label = label("—")
        self.zoom_label.setMinimumWidth(56)
        self.zoom_label.setAlignment(Qt.AlignCenter)
        self.canvas.zoom_changed.connect(lambda value: self.zoom_label.setText(f"{value}%"))
        self.minus = button("−", lambda: self.canvas.zoom(0.8))
        self.plus = button("+", lambda: self.canvas.zoom(1.25))
        self.fit = button("适应窗口", self.canvas.fit)
        for control in (self.minus, self.zoom_label, self.plus, self.fit):
            footer.addWidget(control)
        layout.addLayout(footer)
        self.refresh()

    def refresh(self):
        doc = self.document
        active = doc is not None
        previewing = active and doc.preview is not None
        for control in (self.minus, self.plus, self.fit, self.angle, self.slider, *self.quick_buttons):
            control.setEnabled(active)
        self.reset.setEnabled(active and self.angle.value() != 0)
        self.apply.setEnabled(previewing)
        self.cancel.setEnabled(previewing)
        self.export.setEnabled(active and not previewing)
        self.undo.setEnabled(active and not previewing and doc.can_undo)
        self.redo.setEnabled(active and not previewing and doc.can_redo)
        self.restore.setEnabled(active and not previewing and doc.current is not doc.original)
        if not active:
            self.size_label.setText("尚未打开图片")
            return
        pixels = doc.preview if previewing else doc.current
        self.pages.setCurrentWidget(self.canvas)
        self.canvas.display(pixels)
        h, w, channels = pixels.shape
        self.result_size.setText(f"旋转后  {w} × {h} px")
        mode = "RGBA" if channels == 4 else "RGB"
        status = "预览中" if previewing else "未导出" if doc.dirty else "已同步"
        self.size_label.setText(f"{w} × {h} px    ·    {mode}    ·    {status}")
        self.setWindowTitle(f"{doc.source.name}  {'*' if doc.dirty else ''} — PixelLab")
        hint = "预览中，应用后可导出。" if previewing else "拖动滑块或输入角度预览。"
        if channels == 4:
            hint += "\n棋盘格表示透明区域。"
        self.info.setText(hint)

    def confirm_discard(self):
        self.finish_drag()
        if not self.document or not self.document.dirty:
            return True
        answer = QMessageBox.question(
            self, "放弃更改？", "当前图片有未导出的编辑或预览，确定放弃吗？",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        return answer == QMessageBox.Yes

    def closeEvent(self, event):
        if self.confirm_discard():
            event.accept()
        else:
            event.ignore()

    def open_image(self):
        name, _ = QFileDialog.getOpenFileName(self, "打开图片", "", FILTERS)
        if not name or not self.confirm_discard():
            return
        try:
            path = Path(name)
            image = load_image(path)
            self.document = Document(path, image)
        except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as error:
            QMessageBox.warning(self, "打开失败", f"请选择有效的 PNG 或 JPEG 图片。\n{error}")
            return
        self.reset_angle()
        self.canvas.fitting = True
        self.refresh()

    def export_image(self):
        doc = self.document
        suggested = doc.source.with_name(doc.source.stem + "_edited.png")
        name, selected_filter = QFileDialog.getSaveFileName(
            self, "导出图片", str(suggested), "PNG (*.png);;JPEG (*.jpg *.jpeg)",
            options=QFileDialog.DontConfirmOverwrite)
        if not name:
            return
        target = Path(name)
        try:
            if not target.suffix:
                extension = ".jpg" if selected_filter.startswith("JPEG") else ".png"
                target = target.with_suffix(extension)
            if target.resolve() == doc.source:
                raise ValueError("请另选导出路径，避免覆盖原图")
            overwrite = target.exists()
            if overwrite and QMessageBox.question(
                    self, "确认覆盖", f"替换已有文件 {target.name}？",
                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
                return
            export_image(doc.current, doc.source, target, overwrite=overwrite)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "导出失败", str(error))
            return
        doc.mark_exported()
        self.refresh()
        self.info.setText(f"已导出到 {target}")

    def reset_angle(self):
        self.preview_timer.stop()
        with QSignalBlocker(self.angle), QSignalBlocker(self.slider):
            self.angle.setValue(0)
            self.slider.setValue(0)

    def change_angle(self, degrees):
        with QSignalBlocker(self.slider):
            self.slider.setValue(round(degrees * 10))
        if self.slider.isSliderDown() and degrees % 90:
            # At most one outstanding preview. Do not restart on every move.
            if not self.preview_timer.isActive():
                self.preview_timer.start()
            for control in (self.export, self.undo, self.redo, self.restore):
                control.setEnabled(False)
            for control in (self.reset, self.cancel, self.apply):
                control.setEnabled(True)
        else:
            self.preview()

    def finish_drag(self):
        if self.preview_timer.isActive():
            self.preview()

    def preview(self):
        self.preview_timer.stop()
        if self.document is None:
            return
        try:
            self.document.preview_rotation(self.angle.value())
        except (ValueError, MemoryError, cv2.error) as error:
            self.cancel_edit()
            QMessageBox.warning(self, "旋转失败", str(error) or "内存不足，请缩小图片后重试")
            return
        self.refresh()

    def apply_edit(self):
        self.finish_drag()
        self.document.apply()
        self.reset_angle()
        self.refresh()

    def cancel_edit(self):
        self.reset_angle()
        self.document.cancel()
        self.refresh()

    def undo_edit(self):
        self.document.undo()
        self.refresh()

    def redo_edit(self):
        self.document.redo()
        self.refresh()

    def restore_original(self):
        self.document.restore()
        self.refresh()
