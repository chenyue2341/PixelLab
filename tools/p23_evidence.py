"""Reproduce the Windows color experiments using original synthetic targets."""
from datetime import datetime
from pathlib import Path
import platform
import sys
from time import perf_counter
from unittest.mock import patch

import cv2
import numpy as np
from PIL import Image
from PySide6 import __version__ as qt_version
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pixel_lab.algorithms.color import color
from pixel_lab.ui import MainWindow


def open_target(window, folder, name, pixels):
    path = folder / (name + ".png")
    Image.fromarray(pixels).save(path)
    with patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")):
        window.open_button.click()
    np.testing.assert_array_equal(window.document.original, pixels)


def capture(window, folder, name, params):
    page = window.inspector.currentWidget()
    for key, value in params.items():
        page.rows[key][1].setValue(value)
    QTest.qWait(120)
    shot = window.grab()
    assert shot.save(str(folder / (name + ".png")))
    preview = window.canvas._source
    delta = np.abs(preview.astype(int) - window.document.current)
    print(name, params, shot.size().toTuple(), "max diff", delta.max(),
          "changed channels", np.count_nonzero(delta))
    assert page.apply.isEnabled()
    page.apply.click()
    np.testing.assert_array_equal(preview, window.document.current)
    Image.fromarray(window.document.current).save(folder / (name + "_result.png"))
    window.undo.click()
    assert window.document.current is window.document.original


def measure(app, window, page, key, target, fixed=None):
    # Exclude setup. Time synchronous widget input through Qt event processing.
    window.document = None
    from pixel_lab.state import Document
    window.document = Document(Path("UHD.png"), cv2.resize(target, (3840, 2160),
                                                         interpolation=cv2.INTER_NEAREST))
    window.refresh(refit=True)
    if fixed:
        for name, value in fixed.items():
            page.rows[name][1].setValue(value)
    app.processEvents()
    slider = page.rows[key][0]
    samples = []
    for value in (15, 30, 45):
        start = perf_counter()
        slider.setValue(value)
        app.processEvents()
        samples.append(round(1000 * (perf_counter() - start), 2))
    print("3840x2160", "RGBA" if target.shape[2] == 4 else "RGB", key, fixed,
          "15/30/45 ms", samples)
    start = perf_counter()
    slider.setSliderDown(True)
    for value in range(46, 86):
        slider.setValue(value)
    slider.setSliderDown(False)
    app.processEvents()
    elapsed = (perf_counter() - start) * 1000
    assert window.document.pending.parameter[list(page.rows).index(key)] == 85
    print("40 consecutive changes through release ms", round(elapsed, 2))
    page.cancel.click()


def colors(app, window, folder):
    patches = np.array([[255, 0, 0], [0, 255, 0], [0, 0, 255], [128]*3,
                        [180, 120, 60], [90, 150, 210]], np.uint8)
    target = np.tile(patches.repeat(120, axis=0)[None], (420, 1, 1))
    target[210:] = np.linspace(0, 1, 210)[:, None, None] * target[210:]
    open_target(window, folder, "patches", target)
    window.nav["color"].click()
    print("original", patches.tolist())
    for key, values in dict(hue=[120, 480], saturation=[-100, -50, 100],
                            lightness=[-100, 50, 100], temperature=[-100, 100],
                            tint=[-100, 100]).items():
        for value in values:
            print(key, value, color(patches[None], **{key: value})[0].tolist())
    for name, params in [
        ("primaries", dict(hue=120)), ("gray", dict(saturation=-100)),
        ("warm", dict(temperature=100)), ("green", dict(tint=-100)),
        ("combined", dict(hue=-36, saturation=40, lightness=16, temperature=-20, tint=28)),
    ]:
        capture(window, folder, name, params)
        with Image.open(folder / (name + "_result.png")) as saved:
            np.testing.assert_array_equal(np.array(saved), color(target, **params))
    measure(app, window, window.color, "hue", target)


def run(stage, experiment):
    folder = Path("handoff") / stage
    folder.mkdir(parents=True, exist_ok=True)
    app = QApplication([])
    assert app.platformName() == "windows"
    window = MainWindow()
    window.show()
    print(datetime.now().astimezone().isoformat(), platform.platform(), platform.python_version(),
          "Qt binding", qt_version, "numpy", np.__version__, "OpenCV", cv2.__version__,
          "DPR", window.devicePixelRatioF())
    experiment(app, window, folder)
    window.document = None
    window.close()


if __name__ == "__main__":
    run("P2_3A", colors)
