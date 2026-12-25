"""Run Windows Qt with a project-generated, low-contrast color target."""
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np
from PIL import Image
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pixel_lab.algorithms.histogram import distribution
from pixel_lab.algorithms.tone import light
from pixel_lab.ui import MainWindow


def capture():
    folder = Path("handoff/P2_2")
    folder.mkdir(parents=True, exist_ok=True)
    source = folder / "target.png"
    y, x = np.indices((480, 720))
    base = 65 + x//9 + 12*np.sin(y/30)
    pixels = np.stack((base + 25*(y//120 == 0), base + y//18,
                       base + 28*(y//120 == 3)), axis=-1).astype(np.uint8)
    Image.fromarray(pixels).save(source)
    app = QApplication([])
    assert app.platformName() == "windows"
    w = MainWindow()
    w.show()
    with patch.object(QFileDialog, "getOpenFileName", return_value=(str(source), "")):
        w.open_button.click()

    def save(name):
        QTest.qWait(120)
        shot = w.grab()
        assert shot.save(str(folder / (name + ".png")))
        before = w.document.current
        preview = w.canvas._source
        delta = np.abs(preview.astype(int) - before)
        print(name, shot.size().toTuple(), "max", delta.max(), "changed channels", np.count_nonzero(delta))
        w.inspector.currentWidget().apply.click()
        np.testing.assert_array_equal(preview, w.document.current)
        Image.fromarray(w.document.current).save(folder / (name + "_result.png"))

    w.nav["light"].click()
    for row, value in zip(w.light.rows.values(), (35, 8, .4, 25)):
        row[1].setValue(value)
    save("light")
    ramp = np.repeat(np.array([0, 64, 128, 192, 255], np.uint8)[None, :, None], 3, 2)
    for params in (dict(sense=100), dict(brightness=80), dict(ev=1), dict(ev=-1), dict(contrast=50)):
        print(params, light(ramp, **params)[0, :, 0].tolist())
    w.undo.click()
    w.nav["curve"].click()
    QTest.qWait(100)
    graph = w.curve.graph
    QTest.mouseClick(graph, Qt.LeftButton, pos=graph.screen(105, 156).toPoint())
    print("knots", graph.points)
    save("curve")
    w.undo.click()
    w.curve.toggle.click()
    QTest.qWait(100)
    assert w.curve.chart.grab().save(str(folder / "histogram.png"))
    columns = [np.arange(256)]
    for name, image in (("current", w.document.current), ("preview", w.canvas._source)):
        hist, cdf = distribution(image)
        bins = np.flatnonzero(hist)
        print(name, "count", hist.sum(), "min/max", bins[0], bins[-1], "CDF end", cdf[-1])
        columns.extend([hist, cdf])
    np.savetxt(folder / "histogram.txt", np.column_stack(columns),
               fmt="%d %d %.10f %d %.10f", header="Y count_before cdf_before count_after cdf_after")
    save("equalized")
    w.document = None
    w.close()


if __name__ == "__main__":
    capture()
