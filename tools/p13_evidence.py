"""Run in the project root on Windows with a fresh evidence directory."""

from pathlib import Path
import sys
import time
from unittest.mock import patch

import numpy as np
from PIL import Image
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog, QStyle, QStyleOptionSlider

from p12_evidence import sample

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pixel_lab.ui import MainWindow


def sample_view(window):
    canvas = window.canvas
    bounds = canvas.sceneRect()
    center = canvas.viewportTransform().map(canvas.photo.sceneBoundingRect().center())
    return (round(bounds.width(), 3), round(bounds.height(), 3),
            round(canvas.transform().m11(), 9), round(center.x(), 4), round(center.y(), 4))


def collect():
    tag = sys.argv[1]
    out = Path("handoff/P1_3") / tag
    out.mkdir(parents=True, exist_ok=False)
    source = out / "input.png"
    pixels = sample()
    Image.fromarray(pixels).save(source)
    app = QApplication([])
    assert app.platformName() == "windows"
    window = MainWindow()
    window.resize(1120, 740)
    window.show()
    QTest.qWait(120)
    try:
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(source), "")):
            window.open_button.click()
        QTest.qWait(100)
        canvas = window.canvas
        print(tag, app.platformName(), window.size(), "image", pixels.shape)
        print("degrees scene_width scene_height scale center_x center_y")
        for angle in [0, 15, 39.3, 45, 90, 135, 180, 270, 359.9, 360]:
            window.angle.setValue(angle)
            QTest.qWait(55)
            print(angle, *sample_view(window))
            if angle in (0, 15, 39.3, 45, 90, 135):
                name = str(angle).replace(".", "_")
                assert window.grab().save(str(out / f"{name}.png"))
        window.reset.click()
        slider = window.slider
        option = QStyleOptionSlider()
        slider.initStyleOption(option)
        handle = slider.style().subControlRect(
            QStyle.CC_Slider, option, QStyle.SC_SliderHandle, slider)
        start = handle.center()
        views = []
        angles = []
        slider.valueChanged.connect(lambda value: angles.append(value))
        QTest.mousePress(slider, Qt.LeftButton, Qt.NoModifier, start)
        assert slider.isSliderDown()
        costs = []
        distance = slider.width() - handle.width()
        for x in range(1, distance + 1):
            t = time.perf_counter()
            pos = start + QPoint(x, 0)
            QTest.mouseMove(slider, pos)
            app.processEvents()
            costs.append((time.perf_counter() - t) * 1000)
            QTest.qWait(8)
            views.append(sample_view(window))
        QTest.mouseRelease(slider, Qt.LeftButton, Qt.NoModifier, pos)
        QTest.qWait(85)
        print("events", len(angles), "range", min(angles), max(angles),
              "unique views", len(set(views)), "movement ms p50/p95/max",
              np.round(np.percentile(costs, [50, 95, 100]), 3))
        print("drag first/last", views[0], views[-1])
        assert len(angles) > 60 and max(angles) >= 3500
        if tag != "before":
            assert len(set(views)) == 1
            # Second drag, separately from timing. Look for an empty centre
            # or a changing checker tile in each rendered viewport sample.
            slider.setValue(0)
            center = canvas.mapFromScene(0, 0)
            corner = canvas.mapFromScene(canvas.sceneRect().topLeft()) + QPoint(8, 8)
            frames = []
            key = canvas.photo.pixmap().cacheKey()
            QTest.mousePress(slider, Qt.LeftButton, Qt.NoModifier, start)
            for x in range(1, distance + 1):
                pos = start + QPoint(x, 0)
                QTest.mouseMove(slider, pos)
                QTest.qWait(8)
                shot = canvas.viewport().grab()
                ratio = shot.devicePixelRatio()
                frame = shot.toImage()
                frames.append((frame.pixelColor(center * ratio).getRgb(),
                               frame.pixelColor(corner * ratio).getRgb()))
                assert canvas.photo.pixmap().cacheKey() == key
                assert sample_view(window) == views[0]
            QTest.mouseRelease(slider, Qt.LeftButton, Qt.NoModifier, pos)
            # The synthetic chart centre is bright; checkerboard and canvas are dark.
            blank = sum(max(rgb[:3]) < 100 for rgb, _ in frames)
            tiles = len({color for _, color in frames})
            print("second sweep samples", len(frames), "blank centres", blank,
                  "unique corner colors", tiles, "one source pixmap")
            assert blank == 0 and tiles == 1
            window.angle.setValue(39.3)
            window.apply.click()
            target = out / "applied.png"
            with patch.object(QFileDialog, "getSaveFileName", return_value=(str(target), "")):
                window.export.click()
            with Image.open(target) as file:
                result = np.array(file)
            np.testing.assert_array_equal(result, window.document.current)
            print("PNG HWC", result.shape, "channel differences",
                  np.count_nonzero(result != window.document.current))
            assert window.grab().save(str(out / "applied-window.png"))
    finally:
        window.document = None
        window.close()


if __name__ == "__main__":
    collect()
