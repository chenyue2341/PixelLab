import numpy as np
import pytest
from PIL import Image
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

from pixel_lab.algorithms.geometry import rotate
from pixel_lab.ui import MainWindow


@pytest.fixture
def window(tmp_path, monkeypatch):
    app = QApplication.instance() or QApplication([])
    editor = MainWindow()
    editor.show()
    app.processEvents()
    assert not editor.slider.isEnabled() and not editor.angle.isEnabled()
    source = tmp_path / "非方形 原图.png"
    pixels = np.arange(60 * 111 * 3, dtype=np.uint8).reshape(60, 111, 3)
    Image.fromarray(pixels).save(source)
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *args: (str(source), ""))
    editor.open_button.click()
    try:
        yield editor
    finally:
        editor.document = None
        editor.close()


def test_bidirectional_and_actions(window):
    doc = window.document
    window.angle.setValue(73.5)
    assert window.slider.value() == 735
    assert window.result_size.text().endswith("90 × 124 px")
    window.slider.setValue(3599)
    assert window.angle.value() == 359.9
    assert not window.export.isEnabled()
    window.reset.click()
    assert window.slider.value() == window.angle.value() == 0
    assert not doc.dirty and window.export.isEnabled()
    for control, angle in [(window.clockwise, 90), (window.counterclockwise, 270),
                           (window.half_turn, 180)]:
        control.click()
        assert window.slider.value() == angle * 10
        assert doc.preview == angle and window.canvas.photo.rotation() == angle
    window.slider.setValue(3600)
    assert window.angle.value() == 360
    assert not window.apply.isEnabled() and not doc.dirty and not doc.can_undo
    window.reset.click()
    window.angle.setValue(15)
    window.cancel.click()
    assert not doc.dirty and not doc.can_undo and doc.preview is None


def test_drag_preview_history_and_reset(window):
    doc = window.document
    window.slider.setSliderDown(True)
    for position in (100, 150, 300, 450):
        window.slider.setValue(position)
    QTest.qWait(80)
    assert doc.preview == 45 and window.canvas.photo.rotation() == 45
    window.slider.setValue(735)
    window.slider.setSliderDown(False)
    expected = rotate(doc.original, 73.5)
    assert doc.preview == 73.5 and window.canvas.photo.rotation() == 73.5
    assert doc.current is doc.original and not doc.can_undo
    window.apply.click()
    assert window.angle.value() == 0 and window.slider.value() == 0
    np.testing.assert_array_equal(doc.current, expected)
    window.angle.setValue(135)
    window.reset.click()
    np.testing.assert_array_equal(doc.current, expected)
    window.undo.click()
    assert not doc.can_undo and doc.current is doc.original
    window.redo.click()
    np.testing.assert_array_equal(doc.current, expected)
    window.restore.click()
    assert doc.current is doc.original
    window.undo.click()
    np.testing.assert_array_equal(doc.current, expected)


def test_typed_angle(window):
    window.angle.setFocus()
    window.angle.selectAll()
    QTest.keyClicks(window.angle, "73.5")
    assert window.slider.value() == 735
    assert window.angle.value() == 73.5
    assert window.canvas.photo.rotation() == 73.5
    window.apply.click()
    np.testing.assert_array_equal(window.document.current, rotate(window.document.original, 73.5))


def test_drag_cancel_stops_pending_preview(window):
    window.slider.setSliderDown(True)
    window.slider.setValue(333)
    window.cancel.click()
    window.slider.setSliderDown(False)
    QTest.qWait(65)
    assert not window.document.dirty and window.slider.value() == 0
    assert not window.document.can_undo


def test_oblique_png_and_jpeg(window, tmp_path, monkeypatch):
    doc = window.document
    original = doc.source.read_bytes()
    window.angle.setValue(30)
    assert not window.export.isEnabled()
    window.apply.click()
    assert doc.current.shape[2] == 4
    for ext in (".png", ".jpg"):
        target = tmp_path / ("旋转 30" + ext)
        monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(target), ""))
        window.export.click()
        with Image.open(target) as file:
            assert file.size == doc.current.shape[:2][::-1]
            decoded = np.array(file)
        if ext == ".png":
            np.testing.assert_array_equal(decoded, doc.current)
            assert decoded[0, 0, 3] == 0 and decoded[:, :, 3].max() == 255
        else:
            assert decoded.shape[2] == 3
            assert np.min(decoded[:6, :6]) > 248
    assert doc.source.read_bytes() == original and not doc.dirty


def test_failed_preview_keeps_pixels(window, monkeypatch):
    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a: warnings.append(a[1]))

    def unavailable(*args):
        raise ValueError("unavailable")

    window.angle.setValue(90)
    monkeypatch.setattr(window.document, "preview_rotation", unavailable)
    window.angle.setValue(45)
    assert warnings and window.document.current is window.document.original
    assert not window.document.dirty and window.angle.value() == 0
    assert window.export.isEnabled()


def test_return_applies_escape_cancels(window):
    window.angle.setValue(30)
    window.canvas.setFocus()
    QTest.keyClick(window, Qt.Key_Escape)
    QTest.qWait(170)
    assert window.document.preview is None and not window.document.dirty
    window.angle.setValue(30)
    window.canvas.setFocus()
    QTest.keyClick(window, Qt.Key_Return)
    QTest.qWait(170)
    assert window.document.can_undo and window.angle.value() == 0
    np.testing.assert_array_equal(window.document.current, rotate(window.document.original, 30))
