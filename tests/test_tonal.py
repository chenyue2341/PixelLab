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
