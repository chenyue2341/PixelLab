"""PixelLab single-document desktop editor."""

from pathlib import Path

from PIL import Image
import cv2
from PySide6.QtCore import QEvent, QSignalBlocker, QSize, Qt
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import (
    QGridLayout, QButtonGroup, QDoubleSpinBox, QFileDialog, QFrame, QHBoxLayout, QLabel, QMainWindow,
    QMessageBox, QPushButton, QScrollArea, QSizePolicy, QSlider, QStackedWidget,
    QToolButton, QVBoxLayout, QWidget,
)

from pixel_lab.image_io import export_image, load_image
from pixel_lab.state import Document
from pixel_lab.ui.canvas import Canvas
from pixel_lab.ui.cropping import centered
from pixel_lab.ui.icons import icon
from pixel_lab.ui.curves import CurvePage
from pixel_lab.ui.tonal import AdjustmentPage, ColorPage, DetailPage, LightPage, TonePage
from pixel_lab.ui.theme import STYLE
from pixel_lab.ui.text import TextPage

# Only registered panel factories create enabled navigation entries.
TOOLS = (
    ("crop", "构图", "composition_panel"),
    ("light", "光照", "light_panel"),
    ("color", "色彩", "color_panel"),
    ("curve", "曲线", "curve_panel"),
    ("detail", "细节", "detail_panel"),
    ("face", "人像", None),
    ("type", "文字", "text_panel"),
)


class FileLabel(QLabel):
    """Elide long document titles without imposing a minimum editor width."""

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.setText(self.fontMetrics().elidedText(self.toolTip(), Qt.ElideMiddle, self.width()))

    def set_name(self, name):
        self.setToolTip(name)
        self.setText(self.fontMetrics().elidedText(name, Qt.ElideMiddle, self.width()))


FILTERS = "图片 (*.png *.jpg *.jpeg)"


def button(title, callback, shortcut=None, primary=False):
    control = QPushButton(title)
    control.clicked.connect(callback)
    if primary:
        control.setObjectName("primary")
    if shortcut:
        control.setShortcut(QKeySequence(shortcut))
        control.setToolTip(f"{title}  {shortcut}")
    return control


def label(text, style="muted"):
    control = QLabel(text)
    control.setObjectName(style)
    return control


def glyph(name, title, action, shortcut=None):
    control = button("", action, shortcut)
    control.setObjectName("icon")
    control.setFixedSize(34, 34)
    control.setIcon(icon(name))
    control.setIconSize(QSize(20, 20))
    control.setAccessibleName(title)
    control.setToolTip(f"{title}  {shortcut}" if shortcut else title)
    return control


def divider(vertical=False):
    rule = QFrame(objectName="line")
    if vertical:
        rule.setFixedSize(1, 23)
    else:
        rule.setFixedHeight(1)
    return rule


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.document = None
        self.setWindowTitle("PixelLab")
        self.resize(1120, 740)
        self.setMinimumSize(780, 500)
        self.setStyleSheet(STYLE)
        root = QWidget(objectName="root")
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.header())

        body = QHBoxLayout()
        body.setSpacing(0)
        layout.addLayout(body, 1)
        self.inspector = QStackedWidget(objectName="inspector")
        self.inspector.setFixedWidth(284)
        body.addWidget(self.navigation())
        self.pages = QStackedWidget()
        self.pages.setMinimumWidth(200)
        body.addWidget(self.pages, 1)
        body.addWidget(self.inspector)
        self.canvas = Canvas()
        self.canvas.text_moved.connect(self.text_page.move_text)
        self.canvas.crop_changed.connect(self.select_box)
        self.pages.addWidget(self.welcome())
        self.pages.addWidget(self.canvas)
        layout.addWidget(self.footer())
        self.refresh()

    def header(self):
        bar = QFrame(objectName="bar")
        row = QHBoxLayout(bar)
        row.setContentsMargins(18, 11, 18, 11)
        row.setSpacing(8)
        logo = QLabel()
        logo.setPixmap(icon("brand", 28).pixmap(QSize(28, 28), self.devicePixelRatioF()))
        row.addWidget(logo)
        row.addWidget(label("PixelLab", "brand"))
        row.addSpacing(14)
        row.addWidget(divider(True))
        row.addSpacing(8)
        self.open_button = button("打开图片", self.open_image, "Ctrl+O")
        self.open_button.setIcon(icon("open", 18))
        self.open_button.setIconSize(QSize(18, 18))
        row.addWidget(self.open_button)
        self.undo = glyph("undo", "撤销", self.undo_edit, "Ctrl+Z")
        self.redo = glyph("redo", "重做", self.redo_edit, "Ctrl+Y")
        row.addWidget(self.undo)
        row.addWidget(self.redo)
        self.filename = FileLabel()
        self.filename.setAlignment(Qt.AlignCenter)
        self.filename.setTextFormat(Qt.PlainText)
        self.filename.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        row.addWidget(self.filename, 1)
        self.indicator = label("", "state")
        row.addWidget(self.indicator)
        row.addSpacing(6)
        self.export = button("导出图片", self.export_image, "Ctrl+Shift+S", True)
        self.export.setIcon(icon("export", 18, "#112e28"))
        self.export.setIconSize(QSize(18, 18))
        row.addWidget(self.export)
        return bar

    def navigation(self):
        rail = QFrame(objectName="rail")
        rail.setFixedWidth(76)
        col = QVBoxLayout(rail)
        col.setContentsMargins(8, 12, 8, 8)
        col.setSpacing(4)
        self.nav = {}
        group = QButtonGroup(rail)
        for name, title, factory in TOOLS:
            control = QToolButton(objectName="tool")
            control.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
            control.setText(title)
            control.setIcon(icon(name, 22, "#89e8c9"))
            control.setIconSize(QSize(22, 22))
            control.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
            control.setMinimumHeight(47)
            control.setMaximumHeight(61)
            control.setEnabled(factory is not None)
            control.setToolTip(title if factory else f"{title} · 尚未开放")
            if factory:
                page = getattr(self, factory)()
                self.inspector.addWidget(page)
                control.setCheckable(True)
                group.addButton(control)
                control.clicked.connect(lambda checked, target=page: self.select_page(target))
                control.setChecked(self.inspector.currentWidget() is page)
            col.addWidget(control)
            self.nav[name] = control
        col.addStretch()
        return rail

    def text_panel(self):
        self.text_page = TextPage(self)
        return self.text_page

    def detail_panel(self):
        self.detail = DetailPage(self)
        return self.detail

    def color_panel(self):
        self.color = ColorPage(self)
        return self.color

    def curve_panel(self):
        self.curve = CurvePage(self)
        return self.curve

    def light_panel(self):
        self.light = LightPage(self)
        return self.light

    def select_page(self, page):
        previous = self.inspector.currentWidget()
        if previous is page:
            return
        if isinstance(previous, (AdjustmentPage, TextPage)):
            previous.clear()
        if self.document:
            self.switch_mode(False)
        self.inspector.setCurrentWidget(page)
        if isinstance(page, TonePage):
            page.clear()

    def preview_pixels(self, tool, params, transform):
        try:
            pixels = self.document.preview_pixels(tool, params, transform)
            self.canvas.display(pixels)
        except (MemoryError, ValueError, cv2.error) as error:
            self.cancel_edit()
            QMessageBox.warning(self, "预览失败", str(error) or "内存不足")
            return None
        self.refresh_preview()
        return pixels

    def welcome(self):
        page = QWidget(objectName="empty")
        intro = QVBoxLayout(page)
        intro.setSpacing(14)
        intro.addStretch()
        mark = QLabel()
        mark.setPixmap(icon("photo", 48, "#7ee0c1").pixmap(QSize(48, 48), self.devicePixelRatioF()))
        intro.addWidget(mark, alignment=Qt.AlignCenter)
        intro.addWidget(label("选择图片开始编辑", "heading"), alignment=Qt.AlignCenter)
        intro.addWidget(label("PNG  /  JPEG     ·     Ctrl+O"), alignment=Qt.AlignCenter)
        intro.addStretch()
        return page

    def composition_panel(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        tools = QFrame(objectName="tools")
        scroll.setWidget(tools)
        panel = QVBoxLayout(tools)
        panel.setContentsMargins(18, 16, 18, 16)
        panel.setSpacing(10)
        panel.addWidget(label("构图", "heading"))
        panel.addWidget(divider())
        title = QHBoxLayout()
        self.rotate_tab = button("旋转", lambda: self.switch_mode(False))
        self.crop_tab = button("裁剪", lambda: self.switch_mode(True))
        for tab in (self.rotate_tab, self.crop_tab):
            tab.setCheckable(True)
            title.addWidget(tab)
        self.rotate_tab.setChecked(True)
        title.addStretch()
        self.reset = glyph("reset", "重置本次旋转", self.reset_edit)
        title.addWidget(self.reset)
        panel.addLayout(title)
        inputs = QHBoxLayout()
        caption = label("顺时针角度")
        inputs.addWidget(caption)
        self.angle = QDoubleSpinBox()
        self.angle.installEventFilter(self)
        self.angle.lineEdit().installEventFilter(self)
        self.angle.setButtonSymbols(QDoubleSpinBox.NoButtons)
        self.angle.setToolTip("输入角度，或用 ↑ / ↓ 微调 0.1°")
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
        marks = [label(text) for text in ("0°", "180°", "360°")]
        ticks.addWidget(marks[0])
        ticks.addStretch()
        ticks.addWidget(marks[1])
        ticks.addStretch()
        ticks.addWidget(marks[2])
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
        self.rotation_controls = (caption, self.angle, self.slider, *marks, *self.quick_buttons)
        self.ratios = {}
        grid = QGridLayout()
        for i, name in enumerate(("自由", "原图", "1:1", "4:3", "3:4", "16:9", "9:16")):
            control = button(name, lambda checked, key=name: self.choose_ratio(key))
            control.setCheckable(True)
            control.hide()
            self.ratios[name] = control
            grid.addWidget(control, i // 3, i % 3)
        panel.addLayout(grid)
        self.crop_hint = label("拖动选区或边角，Shift 拖动重画\nCtrl 拖动画布")
        self.crop_hint.hide()
        panel.addWidget(self.crop_hint)
        self.result_size = label("应用后  —")
        panel.addWidget(self.result_size)
        self.angle.valueChanged.connect(self.change_angle)
        self.slider.valueChanged.connect(lambda value: self.angle.setValue(value / 10))
        actions = QHBoxLayout()
        self.cancel = button("取消", self.cancel_edit, "Esc")
        self.apply = button("应用", self.apply_edit, "Return", True)
        actions.addWidget(self.cancel)
        actions.addWidget(self.apply)
        panel.addLayout(actions)
        self.info = label("")
        self.info.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.info.setWordWrap(True)
        panel.addWidget(self.info)
        panel.addStretch()
        self.restore = button("恢复原图", self.restore_original)
        self.restore.setIcon(icon("restore", 17))
        panel.addWidget(self.restore)
        return scroll

    def footer(self):
        frame = QFrame(objectName="footer")
        footer = QHBoxLayout(frame)
        footer.setContentsMargins(16, 5, 16, 5)
        footer.setSpacing(5)
        self.size_label = label("")
        footer.addWidget(self.size_label)
        footer.addStretch()
        self.zoom_label = label("—")
        self.zoom_label.setMinimumWidth(61)
        self.zoom_label.setAlignment(Qt.AlignCenter)
        self.canvas.zoom_changed.connect(lambda value: self.zoom_label.setText(f"{value}%"))
        self.minus = glyph("minus", "缩小", lambda: self.canvas.zoom(0.8))
        self.plus = glyph("plus", "放大", lambda: self.canvas.zoom(1.25))
        self.fit = glyph("fit", "适应窗口", self.canvas.fit)
        for control in (self.minus, self.zoom_label, self.plus, self.fit):
            footer.addWidget(control)
        return frame

    def eventFilter(self, watched, event):
        # The spin box's line editor otherwise consumes the document shortcuts.
        if event.type() == QEvent.KeyPress and event.modifiers() == Qt.ControlModifier:
            if event.key() in (Qt.Key_Z, Qt.Key_Y):
                control = self.undo if event.key() == Qt.Key_Z else self.redo
                control.click()
                return True
        return super().eventFilter(watched, event)

    def refresh(self, *, refit=False):
        doc = self.document
        active = doc is not None
        for control in (self.rotate_tab, self.crop_tab, self.minus, self.plus, self.fit, self.angle, self.slider, *self.quick_buttons):
            control.setEnabled(active)
        page = self.inspector.currentWidget()
        for i in range(1, self.inspector.count()):
            self.inspector.widget(i).setEnabled(active)
        if active and isinstance(page, TonePage):
            page.clear()
        if not active:
            for control in (self.reset, self.apply, self.cancel, self.export, self.undo,
                            self.redo, self.restore):
                control.setEnabled(False)
            self.size_label.setText("尚未打开图片")
            self.info.setText("打开图片后可调整角度。")
            return
        pixels = doc.current
        self.pages.setCurrentWidget(self.canvas)
        self.filename.set_name(doc.source.name)
        self.canvas.display(pixels, refit=refit)
        h, w, channels = pixels.shape
        self.refresh_preview()
        mode = "RGBA" if channels == 4 else "RGB"
        self.size_label.setText(f"{w} × {h} px    ·    {mode}")

    def refresh_preview(self):
        doc = self.document
        edit = doc.pending
        previewing = edit is not None
        for name, _, factory in TOOLS:
            if factory:
                self.nav[name].setEnabled(not previewing or self.nav[name].isChecked())
        w, h = edit.size if edit else doc.current.shape[1::-1]
        self.result_size.setText(f"应用后  {w} × {h} px")
        self.info.setToolTip("")
        self.canvas.preview_rotation(edit.parameter if edit and edit.tool == "rotate" else 0)
        cropping = self.canvas.box is not None
        self.reset.setEnabled(cropping or self.angle.value() != 0)
        self.crop_tab.setEnabled(cropping or not previewing)
        self.rotate_tab.setEnabled(not cropping or not previewing)
        self.apply.setEnabled(previewing)
        self.cancel.setEnabled(previewing or cropping)
        self.export.setEnabled(not previewing)
        self.undo.setEnabled(not previewing and doc.can_undo)
        self.redo.setEnabled(not previewing and doc.can_redo)
        self.restore.setEnabled(not previewing and doc.current is not doc.original)
        self.setWindowTitle(f"{doc.source.name}  {'*' if doc.dirty else ''} — PixelLab")
        self.indicator.setText("预览中" if previewing else "未导出" if doc.dirty else "已保存")
        self.info.setText("请先应用或取消，再切换工具。" if previewing else "棋盘格仅为预览背景。")

    def confirm_discard(self):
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
        self.switch_mode(False)
        self.canvas.fitting = True
        self.refresh(refit=True)

    def export_image(self):
        doc = self.document
        if not doc or doc.pending:
            return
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
        self.info.setText("导出成功")
        self.info.setToolTip(str(target))

    def switch_mode(self, cropping):
        self.crop_tab.setChecked(cropping)
        self.rotate_tab.setChecked(not cropping)
        for widget in self.rotation_controls:
            widget.setVisible(not cropping)
        for control in (*self.ratios.values(), self.crop_hint):
            control.setVisible(cropping)
        self.reset.setToolTip("重置裁剪框" if cropping else "重置本次旋转")
        if cropping:
            if self.canvas.box is None:
                self.reset_angle()
                self.choose_ratio("自由")
        else:
            self.canvas.set_box(None)
            self.refresh_preview()

    def choose_ratio(self, name):
        for key, control in self.ratios.items():
            control.setChecked(key == name)
        h, w = self.document.current.shape[:2]
        ratio = None
        if name == "原图":
            ratio = w / h
        elif name != "自由":
            a, b = map(int, name.split(":"))
            ratio = a / b
        self.canvas.ratio = ratio
        self.select_box(centered((w, h), ratio))

    def select_box(self, box):
        self.document.preview_crop(box)
        self.canvas.set_box(box)
        self.refresh_preview()

    def reset_edit(self):
        if self.canvas.box is None:
            self.cancel_edit()
        else:
            self.choose_ratio("自由")

    def reset_angle(self):
        with QSignalBlocker(self.angle), QSignalBlocker(self.slider):
            self.angle.setValue(0)
            self.slider.setValue(0)

    def change_angle(self, degrees):
        with QSignalBlocker(self.slider):
            self.slider.setValue(round(degrees * 10))
        if self.document is None:
            return
        try:
            self.document.preview_rotation(degrees)
        except ValueError as error:
            self.cancel_edit()
            QMessageBox.warning(self, "旋转失败", str(error))
            return
        self.refresh_preview()

    def apply_edit(self):
        page = self.inspector.currentWidget()
        if isinstance(page, AdjustmentPage):
            page.flush()
        try:
            self.document.apply()
        except (ValueError, MemoryError, cv2.error) as error:
            QMessageBox.warning(self, "应用失败", str(error) or "内存不足，请缩小图片后重试")
            return
        self.reset_angle()
        self.switch_mode(False)
        self.refresh()

    def cancel_edit(self):
        self.reset_angle()
        self.document.cancel()
        self.switch_mode(False)
        self.refresh()

    def undo_edit(self):
        self.switch_mode(False)
        self.document.undo()
        self.refresh()

    def redo_edit(self):
        self.switch_mode(False)
        self.document.redo()
        self.refresh()

    def restore_original(self):
        self.switch_mode(False)
        self.document.restore()
        self.refresh()
