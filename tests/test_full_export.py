"""Exercise PixelLab's Windows widget tree, with deterministic dialog responses."""

import os
from pathlib import Path

import numpy as np
from PIL import Image
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

from pixel_lab.ui import MainWindow


def test_reduced_view_full_size_export(tmp_path, monkeypatch):
    folder = tmp_path / "中文 路径"
    if os.getenv("PIXELLAB_CAPTURE") == "1":
        folder = Path("handoff/P1_1/中文 路径")
    folder.mkdir(parents=True, exist_ok=True)
    source = folder / "四角 定位.png"
    png = folder / "旋转结果.png"
    jpeg = folder / "旋转结果.jpg"
    y, x = np.indices((900, 1500))
    rgba = np.stack((x * 255 // 1499, y * 255 // 899,
                     60 + 110 * ((x // 100 + y // 100) % 2),
                     np.where(x < 250, 0, np.where(y < 200, 128, 255))), axis=2).astype("uint8")
    Image.fromarray(rgba).save(source)
    raw = source.read_bytes()
    (folder / "损坏.png").write_bytes(b"invalid fixture")
    app = QApplication.instance() or QApplication([])
    editor = MainWindow()
    editor.show()

    def capture(name):
        app.processEvents()
        if os.getenv("PIXELLAB_CAPTURE") == "1":
            assert app.platformName() == "windows"
            assert editor.isVisible()
            assert editor.grab().save(str(folder.parent / (name + ".png")))

    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *args: (str(source), ""))
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.Yes)
    try:
        editor.open_button.click()
        capture("open")
        doc = editor.document
        np.testing.assert_array_equal(doc.current, rgba)
        editor.resize(780, 500)
        editor.fit.click()
        editor.minus.click()
        assert editor.canvas.transform().m11() < 1
        editor.angle.setCurrentIndex(1)
        expected = np.rot90(rgba, -1)
        np.testing.assert_array_equal(doc.preview, expected)
        editor.fit.click()
        capture("preview-small")
        editor.cancel.click()
        np.testing.assert_array_equal(doc.current, rgba)
        assert not doc.can_undo
        editor.angle.setCurrentIndex(1)
        editor.apply.click()
        editor.undo.click()
        np.testing.assert_array_equal(doc.current, rgba)
        editor.redo.click()
        np.testing.assert_array_equal(doc.current, expected)
        editor.restore.click()
        np.testing.assert_array_equal(doc.current, rgba)
        editor.undo.click()
        editor.resize(1120, 740)
        editor.fit.click()
        assert editor.canvas.transform().m11() < 1
        for path, fmt in [(png, "PNG"), (jpeg, "JPEG")]:
            monkeypatch.setattr(QFileDialog, "getSaveFileName",
                                lambda *args, **kwargs: (str(path), fmt))
            editor.export.click()
            assert path.is_file()
            with Image.open(path) as output:
                assert output.format == fmt and output.size == (900, 1500)
                decoded = np.array(output)
            if fmt == "PNG":
                np.testing.assert_array_equal(decoded, expected)
                capture("export")
            else:
                assert decoded.shape == (1500, 900, 3)
                assert np.all(decoded[10:200] == 255)
            monkeypatch.setattr(QFileDialog, "getOpenFileName",
                                lambda *args: (str(path), ""))
            editor.open_button.click()
            np.testing.assert_array_equal(editor.document.current, decoded)
            assert editor.document.source == path.resolve()
            assert not editor.document.dirty
        assert source.read_bytes() == raw
    finally:
        editor.document = None
        editor.close()
