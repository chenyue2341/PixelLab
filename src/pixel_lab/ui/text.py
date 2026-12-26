"""Text inspector. Positions belong to the current full-size document."""

from PySide6.QtCore import QEvent, QSignalBlocker, Qt
from PySide6.QtGui import QColor, QFontDatabase, QIcon, QPixmap
from PySide6.QtWidgets import (QColorDialog, QComboBox, QHBoxLayout, QLabel,
                               QPlainTextEdit, QPushButton, QSlider, QSpinBox)

from pixel_lab.algorithms.overlay import TextStyle, render_text
from pixel_lab.ui.tonal import TonePage


class TextPage(TonePage):
    def __init__(self, editor):
        super().__init__(editor, "文字")
        self.position = None
        self.reset.clicked.disconnect(editor.cancel_edit)
        self.reset.setText("重置样式")
        self.reset.clicked.connect(self.reset_style)
        self.content = QPlainTextEdit()
        self.content.installEventFilter(self)
        self.content.setAccessibleName("文字内容")
        self.content.setPlaceholderText("输入文字，回车换行")
        self.content.setFixedHeight(86)
        self.content.setLineWrapMode(QPlainTextEdit.NoWrap)
        self.content.setTabChangesFocus(True)
        self.col.addWidget(self.content)
        self.family = QComboBox()
        self.family.addItems([f for f in QFontDatabase.families() if not f.startswith("@")])
        self.family.setMinimumContentsLength(8)
        self.family.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.family.setAccessibleName("系统字体")
        self.col.addWidget(self.family)

        row = QHBoxLayout()
        self.font_size = QSpinBox()
        self.font_size.setAccessibleName("字号")
        self.font_size.setRange(1, 2048)
        self.font_size.setSuffix(" px")
        self.font_size.setToolTip("以当前全尺寸图像的像素为单位")
        self.font_size.setKeyboardTracking(False)
        self.bold = QPushButton("加粗")
        self.italic = QPushButton("斜体")
        for button in (self.bold, self.italic):
            button.setCheckable(True)
            button.setProperty("quick", True)
            button.setFixedWidth(48)
        for widget in (self.font_size, self.bold, self.italic):
            row.addWidget(widget)
        self.col.addLayout(row)

        self.swatch = QPushButton(objectName="swatch")
        self.swatch.setAccessibleName("文字颜色")
        self.swatch.clicked.connect(self.choose_color)
        self.col.addWidget(self.swatch)
        opacity = QHBoxLayout()
        opacity.addWidget(QLabel("不透明度"))
        self.opacity = QSlider(Qt.Horizontal)
        self.opacity.setRange(0, 100)
        self.opacity.setAccessibleName("文字不透明度")
        opacity.addWidget(self.opacity, 1)
        self.percent = QLabel()
        self.percent.setMinimumWidth(44)
        self.percent.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        opacity.addWidget(self.percent)
        self.col.addLayout(opacity)
        self.center = QPushButton("在图中居中")
        self.center.clicked.connect(self.recenter)
        self.col.addWidget(self.center)
        self.actions()
        # Enter and IME confirmation stay local to the multiline editor.
        self.apply.setShortcut("")
        self.reset_style()
        for signal in (self.content.textChanged, self.family.currentTextChanged,
                       self.font_size.valueChanged, self.opacity.valueChanged,
                       self.bold.toggled, self.italic.toggled):
            signal.connect(self.update_preview)

    def eventFilter(self, watched, event):
        if (event.type() in (QEvent.ShortcutOverride, QEvent.KeyPress)
                and watched is self.content):
            control = None
            if event.key() == Qt.Key_Escape:
                control = self.cancel
            elif event.modifiers() == Qt.ControlModifier and not self.content.toPlainText():
                # Once the draft is committed, Ctrl+Z/Y operate on the document.
                if event.key() == Qt.Key_Z and not self.content.document().isUndoAvailable():
                    control = self.editor.undo
                if event.key() == Qt.Key_Y and not self.content.document().isRedoAvailable():
                    control = self.editor.redo
            if control is not None:
                event.accept()
                if event.type() == QEvent.KeyPress:
                    control.click()
                return True
        return super().eventFilter(watched, event)

    def choose_color(self):
        choice = QColorDialog.getColor(self.ink, self, "文字颜色")
        if choice.isValid():
            self.set_color(choice)
            self.update_preview()

    def set_color(self, color):
        self.ink = QColor(color)
        chip = QPixmap(18, 18)
        chip.fill(self.ink)
        self.swatch.setIcon(QIcon(chip))
        self.swatch.setText("颜色    " + self.ink.name().upper())

    def reset_style(self):
        doc = self.editor.document
        size = min(2048, max(8, round(min(doc.current.shape[:2]) / 10))) if doc else 48
        with (QSignalBlocker(self.family), QSignalBlocker(self.font_size), QSignalBlocker(self.opacity),
              QSignalBlocker(self.bold), QSignalBlocker(self.italic)):
            default = self.family.findText(TextStyle().family)
            self.family.setCurrentIndex(max(0, default))
            self.font_size.setValue(size)
            self.opacity.setValue(100)
            self.bold.setChecked(False)
            self.italic.setChecked(False)
            self.set_color(QColor("#ffffff"))
        self.update_preview()

    def clear(self):
        with QSignalBlocker(self.content):
            self.content.clear()
        self.position = None
        self.editor.canvas.set_text_box(None)
        if self.editor.document:
            self.reset_style()

    def recenter(self):
        self.position = None
        self.update_preview()

    def move_text(self, x, y):
        self.position = (x, y)
        self.update_preview()

    def style_params(self):
        return TextStyle(self.family.currentText(), self.font_size.value(), self.ink.getRgb()[:3],
                         round(self.opacity.value() * 255 / 100), self.bold.isChecked(),
                         self.italic.isChecked())

    def update_preview(self):
        self.percent.setText(f"{self.opacity.value()}%")
        doc = self.editor.document
        if not doc or self.editor.inspector.currentWidget() is not self:
            return
        text = self.content.toPlainText()
        self.center.setEnabled(self.position is not None)
        if not text.strip() or len(text) > 4096 or "\0" in text:
            doc.cancel()
            self.editor.canvas.display(doc.current)
            self.editor.canvas.set_text_box(None)
            self.editor.refresh_preview()
            self.status(bool(text))
            self.reset.setEnabled(True)
            if len(text) > 4096 or "\0" in text:
                self.note.setText("请移除空字符，并将内容缩短至 4096 字以内。")
            else:
                self.note.setText("输入文字后可拖动定位。应用后可继续添加。")
            return
        try:
            style = self.style_params()
            pixels, box = render_text(doc.current, text, style, self.position)
        except (MemoryError, ValueError) as error:
            self.editor.cancel_edit()
            self.note.setText(str(error) or "内存不足，请减小字号。")
            return
        preview = self.editor.preview_pixels("type", (text, style, box[:2]), lambda _: pixels)
        if preview is None:
            return
        self.editor.canvas.set_text_box(box)
        self.status(True)
        self.note.setText("拖动选框或点击图像定位，按住 Ctrl 平移画布。" if doc.pending
                          else "文字未改变像素，请调整位置、颜色或不透明度。")
