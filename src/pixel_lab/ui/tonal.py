"""Same-size tonal previews use the document's single pending operation."""

from PySide6.QtCore import QSignalBlocker, Qt, QTimer
from PySide6.QtWidgets import (QDoubleSpinBox, QFrame, QHBoxLayout, QLabel,
                               QPushButton, QScrollArea, QSlider, QVBoxLayout)

from pixel_lab.algorithms.color import color
from pixel_lab.algorithms.filters import detail
from pixel_lab.algorithms.tone import light


class TonePage(QScrollArea):
    def __init__(self, editor, title):
        super().__init__()
        self.editor = editor
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        frame = QFrame(objectName="tools")
        self.setWidget(frame)
        self.col = QVBoxLayout(frame)
        self.col.setContentsMargins(18, 16, 18, 16)
        self.col.setSpacing(10)
        header = QHBoxLayout()
        header.addWidget(QLabel(title, objectName="heading"))
        header.addStretch()
        self.reset = QPushButton("全部重置")
        self.reset.clicked.connect(editor.cancel_edit)
        header.addWidget(self.reset)
        self.col.addLayout(header)

    def actions(self):
        row = QHBoxLayout()
        self.cancel = QPushButton("取消")
        self.apply = QPushButton("应用", objectName="primary")
        self.cancel.setShortcut("Esc")
        self.apply.setShortcut("Return")
        self.cancel.clicked.connect(self.editor.cancel_edit)
        self.apply.clicked.connect(self.editor.apply_edit)
        row.addWidget(self.cancel)
        row.addWidget(self.apply)
        self.col.addLayout(row)
        self.note = QLabel(objectName="muted")
        self.note.setWordWrap(True)
        self.col.addWidget(self.note)
        self.col.addStretch()
        self.restore = QPushButton("恢复原图")
        self.restore.clicked.connect(self.editor.restore_original)
        self.col.addWidget(self.restore)

    def status(self, modified):
        doc = self.editor.document
        active = doc.pending is not None
        self.apply.setEnabled(active)
        self.cancel.setEnabled(modified)
        self.reset.setEnabled(modified)
        self.restore.setEnabled(not active and doc.current is not doc.original)
        self.note.setText("请先应用或取消，再切换工具。" if active else
                          "像素未改变。" if modified else "调整参数可实时预览。")


class AdjustmentPage(TonePage):
    def __init__(self, editor, title, tool, operation, controls):
        super().__init__(editor, title)
        self.tool = tool
        self.operation = operation
        self.timer = QTimer(self, singleShot=True, interval=40)
        self.timer.timeout.connect(self.update_preview)
        self.rows = {}
        for key, title, low, high in controls:
            row = QHBoxLayout()
            row.addWidget(QLabel(title))
            row.addStretch()
            spin = QDoubleSpinBox()
            scale = 10 if key == "ev" else 1
            spin.setDecimals(int(scale == 10))
            spin.setSingleStep(1 / scale)
            spin.setRange(low, high)
            spin.setButtonSymbols(QDoubleSpinBox.NoButtons)
            spin.setFixedWidth(96)
            spin.setAlignment(Qt.AlignCenter)
            spin.setAccessibleName(title)
            spin.installEventFilter(editor)
            spin.lineEdit().installEventFilter(editor)
            if key == "ev":
                spin.setSuffix(" EV")
            elif key == "hue":
                spin.setSuffix("°")
            row.addWidget(spin)
            reset = QPushButton("归零")
            reset.setAccessibleName("重置" + title)
            reset.clicked.connect(lambda checked, s=spin: s.setValue(0))
            row.addWidget(reset)
            self.col.addLayout(row)
            slider = QSlider(Qt.Horizontal)
            slider.setAccessibleName(title + "滑块")
            slider.setRange(low * scale, high * scale)
            self.col.addWidget(slider)
            self.rows[key] = slider, spin, reset
            slider.valueChanged.connect(lambda v, s=spin, f=scale: s.setValue(v/f))
            slider.sliderReleased.connect(self.flush)
            spin.valueChanged.connect(lambda v, s=slider, f=scale: self.sync(s, round(v*f)))
        self.actions()

    def sync(self, slider, value):
        with QSignalBlocker(slider):
            slider.setValue(value)
        if slider.isSliderDown():
            if not self.timer.isActive():
                self.timer.start()
        else:
            self.update_preview()

    def flush(self):
        if self.timer.isActive():
            self.update_preview()

    def update_preview(self):
        self.timer.stop()
        params = tuple(spin.value() for _, spin, _ in self.rows.values())
        self.editor.preview_pixels(self.tool, params, lambda source: self.operation(source, *params))
        self.status(any(params))

    def clear(self):
        self.timer.stop()
        for slider, spin, _ in self.rows.values():
            with QSignalBlocker(spin), QSignalBlocker(slider):
                spin.setValue(0)
                slider.setValue(0)
        if self.editor.document:
            self.status(False)


class LightPage(AdjustmentPage):
    def __init__(self, editor):
        super().__init__(editor, "光照", "light", light, [
            ("sense", "光感", -100, 100),
            ("brightness", "亮度", -100, 100),
            ("ev", "曝光", -3, 3),
            ("contrast", "对比度", -100, 100),
        ])


class DetailPage(AdjustmentPage):
    def __init__(self, editor):
        super().__init__(editor, "细节", "detail", detail, [
            ("sharpen", "锐化", 0, 100),
            ("smooth", "平滑", 0, 100),
        ])
        self.rows["sharpen"][0].setToolTip("反遮罩锐化 · 半径固定，最大增益 2")
        self.rows["smooth"][0].setToolTip("高斯平滑 · 最大 σ 4 px，先平滑再锐化")


class ColorPage(AdjustmentPage):
    def __init__(self, editor):
        super().__init__(editor, "色彩", "color", color, [
            ("hue", "色相", -180, 180),
            ("saturation", "饱和度", -100, 100),
            ("lightness", "HSL 明度", -100, 100),
            ("temperature", "色温", -100, 100),
            ("tint", "色调", -100, 100),
        ])
        self.rows["temperature"][0].setToolTip("冷 ← → 暖")
        self.rows["tint"][0].setToolTip("绿 ← → 品红")
