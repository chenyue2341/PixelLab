import numpy as np
import pytest
from PIL import Image
from PySide6.QtWidgets import QApplication, QFileDialog

from pixel_lab.algorithms.tone import light
from pixel_lab.ui import MainWindow


def gray(values):
    return np.repeat(np.array(values, np.uint8)[None, :, None], 3, axis=2)


@pytest.mark.parametrize("params,expected", [
    ({"sense": 100}, [0, 112, 164, 204, 255]),
    ({"sense": -100}, [0, 16, 92, 180, 255]),
    ({"brightness": 80}, [80, 144, 208, 255, 255]),
    ({"brightness": -80}, [0, 0, 48, 112, 175]),
    ({"ev": 1}, [0, 90, 176, 255, 255]),
    ({"ev": -1}, [0, 44, 92, 140, 188]),
    ({"contrast": 50}, [0, 32, 128, 224, 255]),
    ({"contrast": -50}, [64, 96, 128, 160, 192]),
])
def test_levels(params, expected):
    a = gray([0, 64, 128, 192, 255])
    np.testing.assert_array_equal(light(a, **params), gray(expected))


def test_order_and_alpha():
    a = np.arange(1024, dtype=np.uint8).reshape(16, 16, 4)
    a[0, :, 3] = 0
    assert light(a, ev=0) is a
    result = light(a, 50, -17, .7, 23)
    expected = light(light(light(light(a, ev=.7), sense=50), brightness=-17), contrast=23)
    np.testing.assert_array_equal(result, expected)
    np.testing.assert_array_equal(result[..., 3], a[..., 3])
    np.testing.assert_array_equal(result[0], a[0])


@pytest.fixture
def editor(tmp_path, monkeypatch):
    app = QApplication.instance() or QApplication([])
    win = MainWindow()
    win.show()
    path = tmp_path / "source.png"
    Image.fromarray(np.arange(768*1024*4, dtype=np.uint8).reshape(768, 1024, 4)).save(path)
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *args: (str(path), ""))
    win.open_button.click()
    app.processEvents()
    yield win
    win.document = None
    win.close()


def test_light_panel(editor, tmp_path, monkeypatch):
    w = editor
    d = w.document
    w.nav["light"].click()
    page = w.light
    w.canvas.zoom(3)
    pose = w.canvas.viewportTransform()
    for key, (slider, spin, reset) in page.rows.items():
        slider.setValue(-13)
        assert spin.value() == (-1.3 if key == "ev" else -13)
        spin.setValue(2)
        assert slider.value() == (20 if key == "ev" else 2)
        reset.click()
        assert not d.pending and slider.value() == 0
    page.rows["brightness"][0].setValue(20)
    page.reset.click()
    assert not d.dirty
    page.rows["ev"][1].setValue(-.5)
    page.cancel.click()
    assert w.canvas._source is d.current
    for v in (80, -50, 30):
        page.rows["sense"][0].setValue(v)
    page.rows["ev"][1].setValue(.5)
    assert w.canvas.viewportTransform() == pose
    assert not w.nav["crop"].isEnabled() and not w.export.isEnabled()
    expected = light(d.original, 30, ev=.5)
    np.testing.assert_array_equal(w.canvas._source, expected)
    assert d.current is d.original
    page.apply.click()
    np.testing.assert_array_equal(d.current, expected)
    w.undo.click()
    assert d.current is d.original and not d.can_undo
    w.redo.click()
    path = tmp_path / "result.png"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(path), ""))
    w.export.click()
    np.testing.assert_array_equal(np.array(Image.open(path)), expected)
    page.restore.click()
    assert d.current is d.original


def test_curve_knots():
    from pixel_lab.algorithms.tone import curve_lut
    np.testing.assert_array_equal(curve_lut([(0, 0), (255, 255)]), np.arange(256))
    lut = curve_lut([(0, 0), (100, 160), (200, 220), (255, 255)])
    assert lut[[0, 50, 100, 150, 200, 255]].tolist() == [0, 80, 160, 190, 220, 255]
    for knots in ([(100, 0), (100, 7)], [(120, 8), (50, 10)], [(1, 256)], [(0, 9)]):
        with pytest.raises(ValueError):
            curve_lut([(0, 0), *knots, (255, 255)])


def test_cdf_and_equalization():
    from pixel_lab.algorithms.histogram import distribution, equalize
    a = gray([90, 90, 91, 92, 92, 93]).reshape(2, 3, 3)
    counts, cdf = distribution(a)
    assert counts.sum() == 6 and counts[90:94].tolist() == [2, 1, 2, 1]
    np.testing.assert_allclose(cdf[90:94], np.array([2, 3, 5, 6])/6)
    np.testing.assert_array_equal(equalize(a), gray([0, 0, 64, 191, 191, 255]).reshape(a.shape))
    np.testing.assert_array_equal(equalize(gray([1, 2, 3])), gray([0, 128, 255]))
    constant = gray([70, 70])
    assert equalize(constant) is constant


def test_alpha_stats():
    from pixel_lab.algorithms.histogram import distribution, equalize
    from pixel_lab.algorithms.tone import map_rgb
    a = np.array([[[1, 2, 3, 0], [75, 80, 85, 1], [85, 90, 95, 128], [90, 95, 100, 255]]], np.uint8)
    assert distribution(a)[0].sum() == 3
    for result in (equalize(a), map_rgb(a, np.arange(255, -1, -1, dtype=np.uint8))):
        np.testing.assert_array_equal(result[..., 3], a[..., 3])
        np.testing.assert_array_equal(result[0, 0], a[0, 0])
    assert np.diff(equalize(a)[0, 2, :3]).tolist() == [5, 5]
    a[..., 3] = 0
    assert equalize(a) is a
    assert all(not x.any() for x in distribution(a))


def test_curve_panel(editor):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from pixel_lab.algorithms.histogram import distribution, equalize
    from pixel_lab.algorithms.tone import curve_lut, map_rgb
    w = editor
    d = w.document
    w.crop_tab.click()
    w.ratios["1:1"].click()
    w.apply.click()
    w.clockwise.click()
    w.apply.click()
    w.nav["light"].click()
    w.light.rows["brightness"][1].setValue(12)
    w.light.apply.click()
    before = light(np.rot90(d.original[:, 128:896], -1), brightness=12)
    np.testing.assert_array_equal(d.current, before)
    w.nav["curve"].click()
    page = w.curve
    g = page.graph
    QTest.qWait(30)
    def pos(x, y):
        return g.screen(x, y).toPoint()
    QTest.mouseClick(g, Qt.LeftButton, pos=pos(90, 150))
    assert len(g.points) == 3 and d.pending
    QTest.mouseClick(g, Qt.LeftButton, pos=pos(90, 120))
    assert len(g.points) == 3  # repeated X replaces the node
    QTest.mouseClick(g, Qt.RightButton, pos=pos(0, 0))
    assert g.points[0] == (0, 0)
    QTest.mousePress(g, Qt.LeftButton, pos=pos(*g.points[1]))
    QTest.mouseMove(g, pos(110, 180))
    QTest.mouseRelease(g, Qt.LeftButton, pos=pos(110, 180))
    assert abs(g.points[1][1]-180) <= 1
    expected = map_rgb(before, curve_lut(g.points))
    np.testing.assert_array_equal(w.canvas._source, expected)
    QTest.mouseClick(g, Qt.RightButton, pos=pos(*g.points[1]))
    assert len(g.points) == 2 and not d.pending
    page.toggle.click()
    assert not w.nav["light"].isEnabled()
    np.testing.assert_array_equal(w.canvas._source, equalize(before))
    np.testing.assert_array_equal(page.chart.data[1][0], distribution(equalize(before))[0])
    page.cancel.click()
    assert not page.toggle.isChecked() and w.canvas._source is d.current
    QTest.mouseClick(g, Qt.LeftButton, pos=pos(50, 100))
    page.reset.click()
    assert len(g.points) == 2
    QTest.mouseClick(g, Qt.LeftButton, pos=pos(110, 180))
    page.toggle.click()
    output = equalize(map_rgb(before, curve_lut(g.points)))
    page.apply.click()
    np.testing.assert_array_equal(d.current, output)
    w.undo.click()
    np.testing.assert_array_equal(d.current, before)
    w.redo.click()
    np.testing.assert_array_equal(d.current, output)


def test_noop_preserves_redo(tmp_path):
    from pixel_lab.state import Document
    from pixel_lab.algorithms.histogram import equalize
    d = Document(tmp_path / "a.png", gray([255, 255]))
    d.preview_rotation(90)
    d.apply()
    d.undo()
    for fn in (equalize, lambda image: light(image, brightness=40)):
        d.preview_pixels("tone", (), fn)
        d.apply()
        assert d.can_redo and not d.pending and not d.can_undo and not d.dirty
