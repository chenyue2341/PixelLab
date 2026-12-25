"""Same-size tonal previews use the document's single pending operation."""

from PySide6.QtCore import QSignalBlocker, Qt
from PySide6.QtWidgets import (QDoubleSpinBox, QFrame, QHBoxLayout, QLabel,
                               QPushButton, QScrollArea, QSlider, QVBoxLayout)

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


class LightPage(TonePage):
    def __init__(self, editor):
        super().__init__(editor, "光照")
        self.rows = {}
        for key, title in (("sense", "光感"), ("brightness", "亮度"),
                           ("ev", "曝光"), ("contrast", "对比度")):
            row = QHBoxLayout()
            row.addWidget(QLabel(title))
            row.addStretch()
            spin = QDoubleSpinBox()
            scale, limit = (10, 3) if key == "ev" else (1, 100)
            spin.setDecimals(int(scale == 10))
            spin.setSingleStep(1 / scale)
            spin.setRange(-limit, limit)
            spin.setButtonSymbols(QDoubleSpinBox.NoButtons)
            spin.setFixedWidth(96)
            spin.setAlignment(Qt.AlignCenter)
            spin.setAccessibleName(title)
            spin.installEventFilter(editor)
            spin.lineEdit().installEventFilter(editor)
            if key == "ev":
                spin.setSuffix(" EV")
            row.addWidget(spin)
            reset = QPushButton("归零")
            reset.setAccessibleName("重置" + title)
            reset.clicked.connect(lambda checked, s=spin: s.setValue(0))
            row.addWidget(reset)
            self.col.addLayout(row)
            slider = QSlider(Qt.Horizontal)
            slider.setAccessibleName(title + "滑块")
            slider.setRange(-limit*scale, limit*scale)
            self.col.addWidget(slider)
            self.rows[key] = slider, spin, reset
            slider.valueChanged.connect(lambda v, s=spin, f=scale: s.setValue(v/f))
            spin.valueChanged.connect(lambda v, s=slider, f=scale: self.sync(s, round(v*f)))
        self.actions()

    def sync(self, slider, value):
        with QSignalBlocker(slider):
            slider.setValue(value)
        params = tuple(spin.value() for _, spin, _ in self.rows.values())
        self.editor.preview_pixels("light", params, lambda source: light(source, *params))
        self.status(any(params))

    def clear(self):
        for slider, spin, _ in self.rows.values():
            with QSignalBlocker(spin), QSignalBlocker(slider):
                spin.setValue(0)
                slider.setValue(0)
        if self.editor.document:
            self.status(False)
