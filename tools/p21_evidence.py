"""Capture the crop preview, committed frame and lossless export in a fresh directory."""

from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np
from PIL import Image
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog

from p12_evidence import sample

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pixel_lab.ui import MainWindow


def capture():
    folder = Path("handoff/P2_1/capture")
    folder.mkdir(parents=True, exist_ok=False)
    source = folder / "Color study.png"
    Image.fromarray(sample()).save(source)
    app = QApplication([])
    assert app.platformName() == "windows"
    window = MainWindow()
    window.resize(1120, 740)
    window.show()

    def save(name):
        QTest.qWait(120)
        shot = window.grab()
        assert shot.save(str(folder / (name + ".png")))
        print(name, window.size().toTuple(), shot.size().toTuple(), shot.devicePixelRatio())

    try:
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(source), "")):
            window.open_button.click()
        window.crop_tab.click()
        window.ratios["4:3"].click()
        save("crop")
        window.apply.click()
        save("applied")
        target = folder / "result.png"
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(target), "")):
            window.export.click()
        with Image.open(target) as output:
            diff = np.abs(np.asarray(output, dtype=int) - sample()[:, 80:560])
            print("RGB [0:360,80:560]", output.size, "max diff", diff.max(), "changed", np.count_nonzero(diff))
            assert not diff.any()
    finally:
        window.document = None
        window.close()


if __name__ == "__main__":
    capture()
