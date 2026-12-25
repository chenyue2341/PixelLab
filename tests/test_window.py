"""Exercise the actual Qt controls with deterministic native dialog responses."""

import numpy as np
import pytest
from PIL import Image
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

from pixel_lab.image_io import load_image
from pixel_lab.ui import MainWindow


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def editor(app, tmp_path, monkeypatch):
    window = MainWindow()
    window.show()
    app.processEvents()
    assert not window.export.isEnabled()
    source = tmp_path / "编辑样图.png"
    pixels = np.arange(60, dtype=np.uint8).reshape(4, 5, 3)
    Image.fromarray(pixels).save(source)
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a: (str(source), ""))
    QTest.mouseClick(window.open_button, Qt.LeftButton)
    app.processEvents()
    assert window.document.source == source.resolve()
    yield window
    window.document = None
    window.close()


def choose_target(monkeypatch, name, fmt="PNG"):
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **kw: (str(name), fmt))


def test_edit_workflow(editor, tmp_path, monkeypatch):
    doc = editor.document
    pixels = load_image(doc.source)
    original_bytes = doc.source.read_bytes()
    assert editor.canvas.photo.pixmap().size().toTuple() == (5, 4)
    start = editor.canvas.transform().m11()
    editor.minus.click()
    assert editor.canvas.transform().m11() < start
    editor.plus.click()
    editor.fit.click()
    assert editor.canvas.fitting
    editor.clockwise.click()
    assert editor.canvas.photo.pixmap().size().toTuple() == (5, 4)
    assert editor.canvas.photo.sceneBoundingRect().size().toTuple() == (4, 5)
    assert editor.result_size.text().endswith("4 × 5 px")
    assert not editor.export.isEnabled()
    editor.cancel.click()
    assert not doc.dirty
    editor.clockwise.click()
    editor.apply.click()
    expected = np.rot90(pixels, -1)
    np.testing.assert_array_equal(doc.current, expected)
    editor.undo.click()
    np.testing.assert_array_equal(doc.current, pixels)
    editor.redo.click()
    np.testing.assert_array_equal(doc.current, expected)
    editor.restore.click()
    np.testing.assert_array_equal(doc.current, pixels)
    editor.undo.click()
    target = tmp_path / "导出.png"
    choose_target(monkeypatch, target)
    editor.export.click()
    np.testing.assert_array_equal(load_image(target), expected)
    assert not doc.dirty
    assert doc.source.read_bytes() == original_bytes
    choose_target(monkeypatch, tmp_path / "照片", "JPEG (*.jpg *.jpeg)")
    editor.export.click()
    assert load_image(tmp_path / "照片.jpg").shape == expected.shape


def test_cancel_invalid_files_and_discard(editor, tmp_path, monkeypatch):
    doc = editor.document
    editor.counterclockwise.click()
    editor.apply.click()
    previous = doc.current
    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda parent, title, msg: warnings.append(title))
    monkeypatch.setattr(QMessageBox, "question", lambda *a: QMessageBox.No)
    assert not editor.close()
    editor.open_button.click()
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a: ("", ""))
    editor.open_button.click()
    choose_target(monkeypatch, "")
    editor.export.click()
    assert not warnings and doc.dirty

    broken = tmp_path / "损坏.png"
    broken.write_bytes(b"broken")
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a: (str(broken), ""))
    monkeypatch.setattr(QMessageBox, "question", lambda *a: QMessageBox.Yes)
    editor.open_button.click()
    choose_target(monkeypatch, doc.source)
    editor.export.click()
    choose_target(monkeypatch, tmp_path / "missing" / "out.png")
    editor.export.click()
    assert warnings == ["打开失败", "导出失败", "导出失败"]
    assert editor.document is doc and doc.current is previous and doc.dirty
    assert editor.close()


def test_overwrite_declined_and_replace_document(editor, tmp_path, monkeypatch):
    target = tmp_path / "其他.png"
    Image.new("RGB", (20, 10), "green").save(target)
    raw = target.read_bytes()
    choose_target(monkeypatch, target)
    monkeypatch.setattr(QMessageBox, "question", lambda *a: QMessageBox.No)
    editor.export.click()
    assert target.read_bytes() == raw
    editor.clockwise.click()
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a: (str(target), ""))
    monkeypatch.setattr(QMessageBox, "question", lambda *a: QMessageBox.Yes)
    editor.open_button.click()
    assert editor.angle.value() == 0
    assert not editor.document.dirty and not editor.document.can_undo
    assert editor.canvas.photo.pixmap().size().toTuple() == (20, 10)
