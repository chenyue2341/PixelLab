import numpy as np
import pytest
from PIL import Image

from pixel_lab.algorithms.filters import detail


@pytest.mark.parametrize("channels", [3, 4])
def test_default(channels):
    pixels = np.random.default_rng(42).integers(256, size=(31, 29, channels), dtype=np.uint8)
    np.testing.assert_array_equal(detail(pixels), pixels)


@pytest.mark.parametrize("shape", [(1, 1), (1, 2), (3, 1), (2, 2), (48, 65)])
@pytest.mark.parametrize("strengths", [(100, 0), (0, 100), (85, 65)])
def test_flat_and_tiny(shape, strengths):
    rgb = np.full((*shape, 3), [17, 200, 255], np.uint8)
    alpha = np.arange(rgb.shape[0]*rgb.shape[1], dtype=np.uint8).reshape(*shape, 1)
    for pixels in (rgb, np.dstack((rgb, alpha))):
        np.testing.assert_array_equal(detail(pixels, *strengths), pixels)


def test_step_and_clipping():
    edge = np.full((2, 40, 3), 80, np.uint8)
    edge[:, 20:] = 160
    sharp = detail(edge, sharpen=50)
    soft = detail(edge, smooth=50)
    assert sharp[0, 20, 0] > 160 and sharp[0, 19, 0] < 80
    assert 80 < soft[0, 19, 0] < soft[0, 20, 0] < 160
    assert np.all(sharp[:, 0] == 80) and np.all(sharp[:, -1] == 160)
    extreme = np.where(edge == 80, 0, 255).astype(np.uint8)
    np.testing.assert_array_equal(detail(extreme, sharpen=100), extreme)


def test_noise():
    rng = np.random.default_rng(23)
    pixels = rng.integers(80, 177, size=(128, 128, 3), dtype=np.uint8)
    mild = detail(pixels, smooth=25)
    strong = detail(pixels, smooth=75)
    assert strong.var() < mild.var() < pixels.var()
    assert abs(strong.mean() - pixels.mean()) < 1


@pytest.mark.parametrize("strengths", [(100, 0), (0, 100), (40, 60)])
def test_alpha_weights(strengths):
    a = np.zeros((3, 9, 4), dtype=np.uint8)
    a[:, :4] = [130, 120, 110, 255]
    a[:, 4] = [70, 60, 50, 64]
    a[:, 5:] = [0, 255, 0, 0]
    b = a.copy()
    b[:, 5:, :3] = [255, 0, 255]
    before = a.copy()
    result = detail(a, *strengths)
    np.testing.assert_array_equal(result[:, :5], detail(b, *strengths)[:, :5])
    np.testing.assert_array_equal(result[:, 5:], a[:, 5:])
    np.testing.assert_array_equal(result[..., 3], a[..., 3])
    np.testing.assert_array_equal(a, before)
    np.testing.assert_array_equal(detail(a[:, 5:], *strengths), a[:, 5:])
    if strengths == (0, 100):
        # Semi-transparent neighbour contributes less than the opaque centre.
        assert 100 < result[1, 4, 0] < 130


def test_normalized_gaussian_reference():
    # At the centre of this one-row image the full 7-tap kernel fits exactly.
    rgba = np.array([[[255, 0, 0, 0], [100, 100, 150, 255], [30, 20, 10, 128],
                      [200, 200, 120, 1], [70, 60, 10, 80], [0, 0, 0, 255],
                      [0, 255, 0, 0]]], np.uint8)
    weights = np.exp(-0.5 * np.arange(-3, 4)**2) * rgba[0, :, 3]
    reference = np.average(rgba[0, :, :3], axis=0, weights=weights)
    np.testing.assert_array_equal(detail(rgba, smooth=25)[0, 3, :3], np.rint(reference))


def test_stripe_continuity():
    source = np.random.default_rng(1).integers(256, size=(601, 900, 4), dtype=np.uint8)
    result = detail(source, 75, 100)
    np.testing.assert_array_equal(result[-40:], detail(source[-80:], 75, 100)[-40:])


def test_png_workflow(tmp_path, monkeypatch):
    from PySide6.QtWidgets import QApplication, QFileDialog
    from pixel_lab.ui import MainWindow

    app = QApplication.instance() or QApplication([])
    win = MainWindow()
    win.show()
    path = tmp_path / "noise.png"
    output = tmp_path / "filtered.png"
    source = np.random.default_rng(23).integers(256, size=(720, 1280, 4), dtype=np.uint8)
    Image.fromarray(source).save(path)
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *args: (str(path), ""))
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args, **kw: (str(output), ""))
    win.open_button.click()
    win.nav["detail"].click()
    app.processEvents()
    doc = win.document
    page = win.detail
    win.canvas.zoom(2)
    pose = win.canvas.viewportTransform()
    sharp, spin, reset = page.rows["sharpen"]
    sharp.setSliderDown(True)
    sharp.setValue(45)
    win.nav["color"].click()
    sharp.setSliderDown(False)
    assert not doc.pending and not page.timer.isActive()
    win.nav["detail"].click()
    sharp.setValue(30)
    assert spin.value() == 30
    reset.click()
    assert not doc.pending and not doc.dirty
    spin.setValue(80)
    assert sharp.value() == 80
    page.cancel.click()
    assert win.canvas._source is doc.original
    sharp.setValue(20)
    sharp.setSliderDown(True)
    for value in (45, 98, 65):
        sharp.setValue(value)
    sharp.setSliderDown(False)
    page.rows["smooth"][1].setValue(25)
    expected = detail(source, 65, 25)
    np.testing.assert_array_equal(win.canvas._source, expected)
    assert pose == win.canvas.viewportTransform()
    assert not win.export.isEnabled() and not win.nav["color"].isEnabled()
    page.apply.click()
    assert win.canvas.viewportTransform() == pose
    np.testing.assert_array_equal(doc.current, expected)
    win.undo.click()
    assert doc.current is doc.original and not doc.can_undo
    win.redo.click()
    win.export.click()
    with Image.open(output) as saved:
        np.testing.assert_array_equal(np.asarray(saved), expected)
    page.restore.click()
    assert doc.current is doc.original
    win.document = None
    win.close()


@pytest.mark.parametrize("strengths", [(-1, 0), (0, 101), (np.nan, 2)])
def test_invalid(strengths):
    with pytest.raises(ValueError):
        detail(np.zeros((1, 1, 3), np.uint8), *strengths)
