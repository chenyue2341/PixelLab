"""Regression checks for the editor chrome with real Qt widgets."""

from unittest.mock import patch

import numpy as np
import pytest
from PIL import Image
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog, QLabel, QPushButton, QToolButton, QWidget

from pixel_lab.ui import MainWindow


@pytest.fixture
def editor(tmp_path):
    app = QApplication.instance() or QApplication([])
    win = MainWindow()
    win.show()
    win.activateWindow()
    QTest.qWait(70)
    assert not win.undo.isEnabled() and not win.redo.isEnabled()
    source = tmp_path / ("原始图像" * 22 + ".png")
    Image.fromarray(np.arange(128 * 192 * 3, dtype=np.uint8).reshape(128, 192, 3)).save(source)
    with patch.object(QFileDialog, "getOpenFileName", return_value=(str(source), "")):
        win.open_button.click()
    app.processEvents()
    yield win
    win.document = None
    win.close()


def test_history_icons(editor):
    doc = editor.document
    for control, name, key in [(editor.undo, "撤销", "Ctrl+Z"), (editor.redo, "重做", "Ctrl+Y")]:
        assert not control.text() and not control.icon().isNull()
        assert name in control.toolTip() and key in control.toolTip()
        assert control.accessibleName() == name
        assert control.shortcut().toString() == key
        assert not control.isEnabled()
    editor.clockwise.click()
    assert not editor.undo.isEnabled() and not editor.redo.isEnabled()
    editor.apply.click()
    assert editor.undo.isEnabled() and not editor.redo.isEnabled()
    editor.undo.click()
    assert doc.current is doc.original and editor.redo.isEnabled()
    editor.redo.click()
    np.testing.assert_array_equal(doc.current, np.rot90(doc.original, -1))
    editor.restore.click()
    editor.undo.click()
    editor.half_turn.click()
    editor.apply.click()
    assert not editor.redo.isEnabled()


@pytest.mark.parametrize("focus", ["canvas", "angle", "slider"])
def test_real_history_shortcuts(editor, focus):
    doc = editor.document
    editor.angle.setValue(39.3)
    editor.apply.click()
    applied = doc.current
    target = getattr(editor, focus)
    target.setFocus()
    for key, expected in [(Qt.Key_Z, doc.original), (Qt.Key_Y, applied)]:
        QTest.keyClick(target, key, Qt.ControlModifier)
        QTest.qWait(165)
        assert doc.current is expected
    editor.angle.setValue(45)
    QTest.keyClick(editor.canvas, Qt.Key_Z, Qt.ControlModifier)
    QTest.qWait(150)
    assert doc.current is applied and doc.preview == 45


def test_only_available_tools_navigate(editor):
    pages = ["crop", "light", "color", "curve", "detail", "type"]
    assert editor.inspector.count() == len(pages)
    assert len(editor.nav) == 7
    for name, tool in editor.nav.items():
        assert tool.isEnabled() == (name in pages)
        assert not tool.icon().isNull()
        previous = editor.inspector.currentIndex()
        tool.click()
        expected = pages.index(name) if name in pages else previous
        assert editor.inspector.currentIndex() == expected
    editor.nav["crop"].click()
    assert editor.nav["crop"].isChecked()


def test_color_workflow(editor, tmp_path):
    from pixel_lab.algorithms.color import color

    editor.nav["color"].click()
    page = editor.color
    doc = editor.document
    editor.canvas.zoom(4)
    pose = editor.canvas.viewportTransform()
    for slider, spin, reset in page.rows.values():
        slider.setValue(30)
        assert spin.value() == 30
        spin.setValue(-60)
        assert slider.value() == -60
        reset.click()
        assert not doc.pending and slider.value() == 0
    hue = page.rows["hue"][0]
    hue.setValue(50)
    page.cancel.click()
    assert editor.canvas._source is doc.original and not doc.dirty
    page.rows["lightness"][1].setValue(12)
    hue.setSliderDown(True)
    for angle in range(10, 121):
        hue.setValue(angle)
    hue.setSliderDown(False)
    expected = color(doc.original, hue=120, lightness=12)
    np.testing.assert_array_equal(editor.canvas._source, expected)
    assert editor.canvas.viewportTransform() == pose
    assert doc.current is doc.original and not editor.nav["crop"].isEnabled()
    page.apply.click()
    np.testing.assert_array_equal(doc.current, expected)
    editor.undo.click()
    assert doc.current is doc.original and not doc.can_undo
    editor.redo.click()
    target = tmp_path / "color.png"
    with patch.object(QFileDialog, "getSaveFileName", return_value=(str(target), "")):
        editor.export.click()
    np.testing.assert_array_equal(np.array(Image.open(target)), expected)
    page.restore.click()
    assert doc.current is doc.original


@pytest.mark.parametrize("width,height", [(780, 500), (960, 600), (1120, 740), (1440, 900)])
def test_responsive_editor(editor, width, height):
    editor.resize(width, height)
    editor.angle.setValue(39.3)
    QTest.qWait(70)
    print("requested", width, height, "window", editor.size().toTuple(),
          "DPR", editor.devicePixelRatioF(), "canvas", editor.canvas.size().toTuple())
    # Windows constrains oversized requests to the actual desktop work area.
    available = editor.screen().availableGeometry()
    assert min(width, available.width()) <= editor.width() <= width
    assert min(height, available.height() - 48) <= editor.height() <= height
    assert editor.filename.toolTip() == editor.document.source.name
    assert editor.filename.text().endswith(".png")
    assert editor.canvas.width() >= 360 and editor.canvas.height() >= 300
    bar = editor.open_button.parentWidget()
    foot = editor.fit.parentWidget()
    area = editor.inspector.currentWidget()
    rail = editor.nav["crop"].parentWidget()
    regions = [editor.pages, editor.inspector, bar, foot, rail]
    for index, ctl in enumerate(regions):
        assert editor.rect().contains(ctl.geometry())
        for other in regions[index + 1:]:
            assert not ctl.geometry().intersects(other.geometry())
    assert area.verticalScrollBar().maximum() == 0
    for parent in (bar, foot, area.widget(), rail):
        controls = [w for w in parent.findChildren(QWidget)
                    if isinstance(w, (QLabel, QPushButton, QToolButton)) and w.isVisible()]
        if parent is area.widget():
            controls.extend((editor.angle, editor.slider))
        for i, ctl in enumerate(controls):
            assert parent.rect().contains(ctl.geometry())
            assert not any(ctl.geometry().intersects(other.geometry()) for other in controls[i+1:])
            if isinstance(ctl, (QPushButton, QToolButton, QLabel)) and ctl.text():
                assert ctl.fontMetrics().horizontalAdvance(ctl.text()) <= ctl.width() + 1
                assert ctl.fontMetrics().height() <= ctl.height() + 1
    assert editor.angle.lineEdit().width() > editor.angle.fontMetrics().horizontalAdvance("360.0°")
    assert not editor.canvas.sceneRect().isEmpty()
