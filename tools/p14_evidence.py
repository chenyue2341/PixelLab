"""Capture actual PixelLab widgets with the same generated input on both builds."""

from pathlib import Path
import sys
from unittest.mock import patch

from PIL import Image
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog

from p12_evidence import sample

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pixel_lab.ui import MainWindow


def capture():
    folder = Path("handoff/P1_4") / sys.argv[1]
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
        save("empty")
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(source), "")):
            window.open_button.click()
        save("open")
        window.angle.setValue(39.3)
        save("preview")
        window.resize(780, 500)
        save("compact")
        window.resize(1440, 900)
        save("large")
        window.apply.click()
        assert window.document.can_undo
        save("applied")
    finally:
        window.document = None
        window.close()


if __name__ == "__main__":
    capture()
