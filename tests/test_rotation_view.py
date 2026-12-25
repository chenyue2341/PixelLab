"""Exercise the display transform separately from the exported pixel grid."""

from unittest.mock import patch

import numpy as np
import pytest
from PIL import Image
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog, QStyle, QStyleOptionSlider

from pixel_lab.algorithms.geometry import rotate
from pixel_lab.state import Document
from pixel_lab.ui import MainWindow


ANGLES = (0, 15, 39.3, 45, 90, 135, 180, 270, 359.9, 360)


@pytest.fixture
def editor(tmp_path):
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.resize(1120, 740)
    window.show()
    app.processEvents()
    yield window
    window.document = None
    window.close()


def install(editor, pixels, path):
    Image.fromarray(pixels).save(path)
    with patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")):
        editor.open_button.click()
    QApplication.processEvents()
    return editor.canvas


def pose(canvas):
    center = canvas.photo.mapToScene(canvas.photo.transformOriginPoint())
    return (canvas.sceneRect(), canvas.transform(), canvas.viewportTransform(),
            canvas.viewportTransform().map(center), canvas.photo.pixmap().cacheKey())


@pytest.mark.parametrize("h,w,channels", [(360, 640, 3), (437, 193, 3), (147, 226, 4)])
def test_fit_stays_fixed(editor, tmp_path, h, w, channels):
    data = np.full((h, w, channels), 215, dtype=np.uint8)
    if channels == 4:
        data[:, :w // 3, 3] = 0
    canvas = install(editor, data, tmp_path / "source.png")
    original = pose(canvas)
    check = canvas.viewport().grab().toImage().pixelColor(
        canvas.mapFromScene(canvas.sceneRect().topLeft()) + QPointF(9, 9).toPoint())
    for angle in ANGLES:
        editor.slider.setValue(round(angle * 10))
        QApplication.processEvents()
        assert pose(canvas) == original
        assert canvas.scene().sceneRect() == canvas.sceneRect()
        bounds = canvas.photo.sceneBoundingRect()
        assert canvas.sceneRect().contains(bounds)
        assert canvas.viewport().rect().contains(canvas.mapFromScene(bounds).boundingRect())
        assert canvas.viewport().grab().toImage().pixelColor(
            canvas.mapFromScene(canvas.sceneRect().topLeft()) + QPointF(9, 9).toPoint()) == check
        assert canvas.photo.rotation() % 360 == angle % 360
    assert not editor.document.dirty and not editor.document.can_undo


def test_manual_view_survives_drag_and_resize(editor, tmp_path):
    canvas = install(editor, np.zeros((360, 640, 3), np.uint8), tmp_path / "p.png")
    before = pose(canvas)
    editor.plus.click()
    editor.plus.click()
    editor.plus.click()
    canvas.centerOn(70, 40)
    QApplication.processEvents()
    user = pose(canvas)
    assert user[1].m11() > before[1].m11() and user[3] != before[3]
    for angle in ANGLES:
        editor.angle.setValue(angle)
        QApplication.processEvents()
        assert pose(canvas) == user
    editor.resize(820, 540)
    QApplication.processEvents()
    assert canvas.transform() == user[1]
    editor.fit.click()
    QApplication.processEvents()
    assert canvas.fitting and canvas.transform().m11() < before[1].m11()
    editor.angle.setValue(39.3)
    stable = pose(canvas)
    editor.cancel.click()
    assert pose(canvas) == stable


def test_pointer_drag_defers_all_resampling(editor, tmp_path, monkeypatch):
    data = np.arange(60 * 111 * 3, dtype=np.uint8).reshape(60, 111, 3)
    canvas = install(editor, data, tmp_path / "p.png")
    start = pose(canvas)
    calls = []

    def spy(pixels, angle):
        calls.append(angle)
        return rotate(pixels, angle)

    monkeypatch.setattr("pixel_lab.state.rotate", spy)
    slider = editor.slider
    options = QStyleOptionSlider()
    slider.initStyleOption(options)
    handle = slider.style().subControlRect(
        QStyle.CC_Slider, options, QStyle.SC_SliderHandle, slider)
    point = handle.center()
    QTest.mousePress(slider, Qt.LeftButton, Qt.NoModifier, point)
    assert slider.isSliderDown()
    for x in range(1, slider.width() - handle.width(), 3):
        last = point + QPointF(x, 0).toPoint()
        QTest.mouseMove(slider, last)
        QApplication.processEvents()
        assert pose(canvas) == start and not calls
        assert canvas.photo.rotation() == editor.angle.value()
    QTest.mouseRelease(slider, Qt.LeftButton, Qt.NoModifier, last)
    assert not calls and not editor.document.can_undo
    editor.angle.setValue(39.3)
    editor.apply.click()
    assert calls == [39.3]
    np.testing.assert_array_equal(editor.document.current, rotate(data, 39.3))
    editor.undo.click()
    np.testing.assert_array_equal(editor.document.current, data)
    assert not editor.document.can_undo
    editor.redo.click()
    editor.restore.click()
    np.testing.assert_array_equal(editor.document.current, data)


@pytest.mark.parametrize("angle", [15, 39.3, 45, 90, 135, 270, 359.9])
def test_scene_projection_and_png(editor, tmp_path, angle):
    # Position markers are fully inside, with differently sized color patches.
    source = np.full((81, 151, 4), [70, 70, 70, 255], dtype=np.uint8)
    source[5:17, 7:18] = (255, 0, 0, 255)
    source[55:73, 123:145] = (0, 255, 0, 255)
    source[26:40, 19:49, 3] = 0
    canvas = install(editor, source, tmp_path / "p.png")
    editor.angle.setValue(angle)
    expected = rotate(source, angle)
    h, w = expected.shape[:2]
    assert editor.result_size.text().endswith(f"{w} × {h} px")
    # Render the transformed Qt item on a transparent surface at output scale.
    frame = QImage(w, h, QImage.Format_RGBA8888)
    frame.fill(Qt.transparent)
    with QPainter(frame) as painter:
        canvas.scene().render(painter, QRectF(0, 0, w, h), QRectF(-w / 2, -h / 2, w, h))
    rendered = np.frombuffer(frame.bits(), np.uint8).reshape(h, w, 4)
    for channel in (0, 1):
        for array in (rendered, expected):
            assert (array[:, :, channel] > 220).sum() > 80
        at = [np.argwhere(array[:, :, channel] > 220).mean(0)
              for array in (rendered, expected)]
        np.testing.assert_allclose(*at, atol=0.6)
    if angle % 90 and angle != 359.9:
        assert rendered[0, 0, 3] == expected[0, 0, 3] == 0
    editor.apply.click()
    assert canvas.photo.rotation() == 0
    target = tmp_path / "result.png"
    with patch.object(QFileDialog, "getSaveFileName", return_value=(str(target), "")):
        editor.export.click()
    with Image.open(target) as saved:
        np.testing.assert_array_equal(np.array(saved), expected)
    editor.undo.click()
    np.testing.assert_array_equal(editor.document.current, source)


def test_drag_pan_and_resize_in_fit_mode(editor, tmp_path):
    canvas = install(editor, np.full((259, 533, 3), 200, np.uint8), tmp_path / "wide.png")
    editor.angle.setValue(39.3)
    small = pose(canvas)
    editor.resize(1280, 900)
    QApplication.processEvents()
    assert canvas.transform().m11() > small[1].m11()
    assert canvas.sceneRect() == small[0]
    for _ in range(4):
        editor.plus.click()
    viewport = canvas.viewport()
    initial = pose(canvas)
    center = viewport.rect().center()
    end = center + QPointF(43, 26).toPoint()
    QTest.mousePress(viewport, Qt.LeftButton, Qt.NoModifier, center)
    QTest.mouseMove(viewport, end)
    QTest.mouseRelease(viewport, Qt.LeftButton, Qt.NoModifier, end)
    QApplication.processEvents()
    shifted = pose(canvas)
    assert shifted[3] != initial[3]
    assert shifted[1] == initial[1]
    editor.angle.setValue(135)
    QApplication.processEvents()
    assert pose(canvas) == shifted
    editor.fit.click()
    QTest.qWait(70)
    assert canvas.fitting
    assert canvas.viewport().rect().contains(canvas.mapFromScene(canvas.sceneRect()).boundingRect())


def test_error_on_apply_is_atomic(editor, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    image = np.full((30, 60, 3), 72, np.uint8)
    canvas = install(editor, image, tmp_path / "small.png")
    doc = editor.document
    editor.angle.setValue(45)
    view = pose(canvas)
    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: warnings.append(args[1]))

    def unavailable(*args):
        raise MemoryError()

    monkeypatch.setattr("pixel_lab.state.rotate", unavailable)
    editor.apply.click()
    assert len(warnings) == 1 and not doc.can_undo
    assert doc.current is doc.original and doc.preview == 45
    assert pose(canvas) == view and editor.cancel.isEnabled()
    editor.cancel.click()
    assert not doc.dirty and canvas.photo.rotation() == 0
