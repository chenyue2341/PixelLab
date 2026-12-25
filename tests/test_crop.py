import numpy as np
import pytest
from PIL import Image
from PySide6.QtCore import QPointF, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog

from pixel_lab.algorithms.geometry import crop, rotate
from pixel_lab.state import Document
from pixel_lab.ui import MainWindow
from pixel_lab.ui.cropping import centered, drag_box


@pytest.mark.parametrize("box", [(-1, 0, 2, 3), (0, 0, 4, 5), (1, 2, 1, 3),
                                 (2, 3, 1, 1), (0, 0, 1.5, 2)])
def test_invalid(box):
    with pytest.raises(ValueError):
        crop(np.zeros((4, 4, 3), np.uint8), box)


@pytest.mark.parametrize("ratio", [1, 4/3, 3/4, 16/9, 9/16, 640/371])
def test_ratio(ratio):
    size = 640, 371
    box = centered(size, ratio)
    for handle in ("l", "t", "r", "b", "lt", "rt", "lb", "rb", "new", "move"):
        for point in [(210, 135), (-500, 700), (701, -1)]:
            x, y, r, b = drag_box(size, box, handle, (53, 67), point, ratio)
            assert 0 <= x < r <= 640 and 0 <= y < b <= 371
            assert abs((r-x) - ratio*(b-y)) <= max(1, ratio) + 1e-8


def test_mix(tmp_path):
    a = np.arange(60*80*4, dtype=np.uint8).reshape(60, 80, 4)
    a[:, :40, 3] = 0
    d = Document(tmp_path / "test.png", a)
    d.preview_crop((0, 0, 80, 60))
    assert not d.dirty
    d.preview_crop((2, 1, 53, 40))
    assert d.current is d.original and not d.can_undo
    with pytest.raises(ValueError):
        d.preview_rotation(90)
    with pytest.raises(ValueError):
        d.preview_rotation(0)
    with pytest.raises(ValueError):
        d.preview_crop((0, 0, 4.5, 6))
    d.apply()
    np.testing.assert_array_equal(d.current, a[1:40, 2:53])
    assert not np.shares_memory(d.current, d.original)
    d.preview_rotation(90)
    d.apply()
    np.testing.assert_array_equal(d.current, np.rot90(a[1:40, 2:53], -1))
    d.undo()
    d.undo()
    d.preview_rotation(39.3)
    d.apply()
    assert not d.can_redo
    d.preview_crop((1, 3, 49, 42))
    d.apply()
    np.testing.assert_array_equal(d.current, rotate(a, 39.3)[3:42, 1:49])


def test_canvas(tmp_path, monkeypatch):
    app = QApplication.instance() or QApplication([])
    win = MainWindow()
    win.show()
    path = tmp_path / "input.png"
    out = tmp_path / "out.png"
    a = np.arange(900*1600*4, dtype=np.uint8).reshape(900, 1600, 4)
    Image.fromarray(a).save(path)
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *args: (str(path), ""))
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args, **kw: (str(out), ""))
    win.open_button.click()
    app.processEvents()
    c = win.canvas
    d = win.document

    def drag(p, q, mod=Qt.NoModifier):
        view = c.viewport()
        QTest.mousePress(view, Qt.LeftButton, mod, p)
        QTest.mouseMove(view, q)
        QTest.mouseRelease(view, Qt.LeftButton, mod, q)

    def locate(x, y):
        return c.mapFromScene(c.photo.mapToScene(QPointF(x, y)))

    try:
        win.clockwise.click()
        assert not win.crop_tab.isEnabled()
        win.apply.click()
        win.crop_tab.click()
        win.ratios["1:1"].click()
        assert c.box == (0, 350, 900, 1250)
        assert not win.export.isEnabled() and not win.rotate_tab.isEnabled()
        win.reset.click()
        assert c.box == (0, 0, 900, 1600) and not win.apply.isEnabled()
        win.ratios["原图"].click()
        assert c.ratio == 900/1600
        win.ratios["自由"].click()
        drag(locate(100, 250), locate(800, 1400))
        assert win.apply.isEnabled()
        win.cancel.click()
        assert c.box is None and d.preview is None and d.can_undo
        win.crop_tab.click()
        c.zoom(1 / c.transform().m11())
        c.centerOn(0, 0)
        app.processEvents()
        before = c.horizontalScrollBar().value()
        drag(locate(450, 800), locate(400, 770), Qt.ControlModifier)
        assert c.horizontalScrollBar().value() - before == 50
        pose = c.viewportTransform()
        drag(locate(300, 650), locate(700, 1000))
        assert d.preview == (300, 650, 700, 1000)
        drag(locate(500, 800), locate(515, 830))
        drag(locate(715, 1030), locate(720, 1040))
        drag(locate(315, 850), locate(320, 850))
        assert d.preview == (320, 680, 720, 1040)
        assert "400 × 360" in win.result_size.text()
        assert c.viewportTransform() == pose
        win.fit.click()
        assert c.transform().m11() < 1
        win.apply.click()
        expected = np.rot90(a, -1)[680:1040, 320:720]
        np.testing.assert_array_equal(d.current, expected)
        win.undo.click()
        np.testing.assert_array_equal(d.current, np.rot90(a, -1))
        win.redo.click()
        win.export.click()
        with Image.open(out) as image:
            np.testing.assert_array_equal(np.asarray(image), expected)
    finally:
        win.document = None
        win.close()
