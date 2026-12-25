"""Exercise the actual Windows Qt editor with generated positioning samples."""

import json
from pathlib import Path
import sys
import time
from unittest.mock import patch

import numpy as np
from PIL import Image
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pixel_lab.algorithms.geometry import rotate
from pixel_lab.ui import MainWindow


def sample():
    """Original synthetic RGB chart with four different corner markers."""
    y, x = np.indices((360, 640))
    pixels = np.stack((35 + x // 5, 65 + y // 3,
                       124 + 42 * ((x // 40 + y // 40) % 2)), axis=-1).astype("uint8")
    pixels[20:90, 20:90] = [255, 85, 67]
    pixels[20:90, -90:-20] = [242, 205, 72]
    pixels[-90:-20, 20:90] = [83, 171, 235]
    pixels[-90:-20, -90:-20] = [76, 222, 141]
    return pixels


def collect():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("handoff/P1_2")
    out.mkdir(parents=True, exist_ok=True)
    source = out / "input.png"
    pixels = sample()
    Image.fromarray(pixels).save(source)
    raw = source.read_bytes()
    app = QApplication.instance() or QApplication([])
    assert app.platformName() == "windows"
    editor = MainWindow()
    editor.show()
    QTest.qWait(120)
    print("Qt platform:", app.platformName(), "source HWC:", pixels.shape)
    try:
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(source), "")):
            editor.open_button.click()
        doc = editor.document
        assert doc.source == source.resolve()
        for angle in [15, 30, 45, 73.5, 135, 359.9, 90]:
            tag = f"cw-{angle:g}".replace(".", "_")
            size = (780, 500) if angle == 135 else (1120, 740)
            editor.resize(*size)
            app.processEvents()
            start = time.perf_counter()
            editor.angle.setValue(angle)
            app.processEvents()
            elapsed = (time.perf_counter() - start) * 1000
            assert doc.preview == angle and editor.canvas.photo.rotation() == angle
            assert editor.slider.value() == round(angle * 10)
            assert not editor.export.isEnabled()
            QTest.qWait(80)
            assert editor.isVisible() and editor.grab().save(str(out / f"{tag}-window.png"))
            editor.apply.click()
            preview = doc.current
            expected = np.rot90(pixels, -1) if angle == 90 else rotate(pixels, angle)
            result = {"clockwise": angle, "preview_ms": round(elapsed, 2),
                      "width": preview.shape[1], "height": preview.shape[0]}
            if preview.shape[2] == 4:
                alpha = preview[:, :, 3]
                result["transparent"] = int((alpha == 0).sum())
                result["partial"] = int(((alpha > 0) & (alpha < 255)).sum())
                assert result["partial"] > 0
            for ext in ["png", "jpg"]:
                target = out / f"{tag}.{ext}"
                if target.exists():
                    raise FileExistsError(target)
                with patch.object(QFileDialog, "getSaveFileName", return_value=(str(target), ext)):
                    editor.export.click()
                with Image.open(target) as encoded:
                    decoded = np.array(encoded)
                if ext == "png":
                    result["png_channel_differences"] = int(np.count_nonzero(decoded != expected))
                    np.testing.assert_array_equal(decoded, expected)
                else:
                    reference = preview[:, :, :3].astype(float)
                    if preview.shape[2] == 4:
                        coverage = preview[:, :, 3:] / 255.0
                        reference = reference * coverage + 255 * (1 - coverage)
                    result["jpeg_white_mae"] = round(float(np.abs(reference - decoded).mean()), 6)
                    if angle == 45:
                        assert decoded[:8, :8].min() >= 250
            print(json.dumps(result))
            editor.undo.click()
            np.testing.assert_array_equal(doc.current, pixels)
        assert raw == source.read_bytes()
        print("Source unchanged. All samples based on one applied input.")
    finally:
        editor.document = None
        editor.close()


if __name__ == "__main__":
    collect()
