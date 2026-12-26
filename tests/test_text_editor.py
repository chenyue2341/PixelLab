"""Exercise the actual text inspector, preview, history and file commands."""

from io import BytesIO
from unittest.mock import patch

import numpy as np
from PIL import Image
import pytest
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QColor, QTextCursor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QColorDialog, QFileDialog, QMessageBox

from pixel_lab.algorithms.overlay import render_text
from pixel_lab.ui import MainWindow


@pytest.fixture
def editor(tmp_path):
    app = QApplication.instance() or QApplication([])
    win = MainWindow()
    win.show()
    win.activateWindow()
    src = tmp_path / "未修改.png"
    pixels = np.random.default_rng(24).integers(256, size=(480, 720, 4), dtype=np.uint8)
    Image.fromarray(pixels).save(src)
    with patch.object(QFileDialog, "getOpenFileName", return_value=(str(src), "")):
        win.open_button.click()
    win.nav["type"].click()
    QTest.qWait(80)
    app.processEvents()
    yield win
    win.document = None
    win.close()


def test_input_and_cancel(editor):
    p, doc = editor.text_page, editor.document
    assert not p.apply.isEnabled() and not p.content.toPlainText()
    p.content.setFocus()
    p.content.setPlainText("中文")
    p.content.moveCursor(QTextCursor.End)
    QTest.keyClick(p.content, Qt.Key_Return)
    QTest.keyClicks(p.content, "English")
    QTest.keyClick(p.content, Qt.Key_Enter)
    QTest.qWait(60)
    assert p.content.toPlainText() == "中文\nEnglish\n"
    assert doc.pending and doc.current is doc.original and not doc.can_undo
    assert not editor.export.isEnabled() and not editor.nav["crop"].isEnabled()
    with patch.object(QColorDialog, "getColor", return_value=QColor("#e57634")):
        p.swatch.click()
    p.opacity.setValue(50)
    p.font_size.setValue(37)
    p.bold.click()
    p.italic.click()
    assert p.style_params().color == (229, 118, 52)
    expected, box = render_text(doc.current, p.content.toPlainText(), p.style_params())
    np.testing.assert_array_equal(editor.canvas._source, expected)
    assert editor.canvas.text_box == box
    p.reset.click()
    assert p.content.toPlainText() == "中文\nEnglish\n" and p.opacity.value() == 100
    assert not p.bold.isChecked() and not p.italic.isChecked()
    assert p.cancel.isEnabled()
    QTest.keyClick(p.content, Qt.Key_Escape)
    QTest.qWait(60)
    assert not doc.dirty and not doc.can_undo and not doc.can_redo
    assert editor.canvas._source is doc.original and editor.canvas.text_box is None
    assert not p.content.toPlainText() and editor.export.isEnabled()


def test_history_and_branch(editor):
    p, doc = editor.text_page, editor.document
    p.content.setPlainText("第一段")
    first = editor.canvas._source
    p.apply.click()
    assert doc.current is first and not p.content.toPlainText()
    assert editor.canvas.text_box is None
    p.content.setPlainText("Second")
    p.move_text(18, 30)
    second = editor.canvas._source
    p.apply.click()
    assert doc.current is second
    editor.undo.click()
    assert doc.current is first
    editor.undo.click()
    assert doc.current is doc.original and not doc.can_undo
    editor.redo.click()
    assert doc.current is first
    editor.redo.click()
    assert doc.current is second and not doc.can_redo
    p.restore.click()
    assert doc.current is doc.original
    editor.undo.click()
    assert doc.current is second
    editor.undo.click()
    assert doc.current is first
    p.content.setPlainText("撤销分支")
    p.cancel.click()
    assert doc.can_redo
    p.content.setPlainText("新分支")
    p.apply.click()
    assert not doc.can_redo and doc.current is not second
    editor.undo.click()
    assert doc.current is first


def test_noop(editor):
    p, d = editor.text_page, editor.document
    p.content.setPlainText("A")
    p.apply.click()
    editor.undo.click()
    for value in ("", " \n ", "x"*4097):
        p.content.setPlainText(value)
        p.apply.click()
        assert d.current is d.original and not d.pending and not d.can_undo
        assert d.can_redo
    p.content.setPlainText("不透明度")
    p.opacity.setValue(0)
    assert not d.pending and not p.apply.isEnabled()
    p.cancel.click()
    assert d.can_redo and not d.dirty
    p.content.setPlainText("完全裁掉")
    p.move_text(719, 479)
    assert not d.pending and d.can_redo
    editor.nav["crop"].click()
    assert editor.canvas.text_box is None


def test_drag_zoom_pan(editor):
    c, p = editor.canvas, editor.text_page
    p.font_size.setValue(38)
    p.content.setPlainText("移动\nMove")
    x, y, width, height = c.text_box
    assert abs(x * 2 + width - 720) <= 1 and abs(y * 2 + height - 480) <= 1
    view = c.viewport()
    c.zoom(3 / c.transform().m11())
    c.centerOn(0, 0)
    QTest.qWait(60)
    middle = c.mapFromScene(c.photo.mapToScene(QPointF(360, 240)))

    def drag(start, delta, modifier=Qt.NoModifier):
        QTest.mousePress(view, Qt.LeftButton, modifier, start)
        QTest.mouseMove(view, start + delta, 30)
        QTest.mouseRelease(view, Qt.LeftButton, modifier, start + delta)

    pose = c.viewportTransform()
    drag(middle, QPoint(84, -45))
    assert p.position == (x + 28, y - 15)
    assert pose == c.viewportTransform()
    preview = c._source
    drag(middle, QPoint(-72, 30), Qt.ControlModifier)
    assert pose != c.viewportTransform()
    c.zoom(1.25)
    assert p.position == (x + 28, y - 15) and c._source is preview
    center = c.mapFromScene(c.photo.mapToScene(QPointF(x + 28 + width/2, y - 15 + height/2)))
    drag(center, QPoint(-75, 30))
    assert p.position == (x + 8, y - 7)
    expected, box = render_text(editor.document.current, "移动\nMove", p.style_params(), p.position)
    assert c.text_box == box
    np.testing.assert_array_equal(c._source, expected)
    p.center.click()
    assert c.text_box[:2] == (x, y)
    p.cancel.click()
    assert c.text_box is None


@pytest.mark.parametrize("ext", [".png", ".jpg"])
def test_text_export(editor, tmp_path, ext):
    doc, page = editor.document, editor.text_page
    before = doc.source.read_bytes()
    page.content.setPlainText("像素 Pixel")
    page.opacity.setValue(68)
    preview, _ = render_text(doc.current, "像素 Pixel", page.style_params())
    page.apply.click()
    assert editor.canvas.text_box is None
    np.testing.assert_array_equal(doc.current, preview)
    with (patch.object(QFileDialog, "getSaveFileName", return_value=(str(doc.source), "")),
          patch.object(QMessageBox, "warning") as warn):
        editor.export.click()
        warn.assert_called_once()
    assert doc.dirty
    output = tmp_path / ("全尺寸" + ext)
    with patch.object(QFileDialog, "getSaveFileName", return_value=(str(output), "")):
        editor.export.click()
    assert doc.source.read_bytes() == before and not doc.dirty
    np.testing.assert_array_equal(np.array(Image.open(doc.source)), doc.original)
    with Image.open(output) as actual:
        assert actual.size == (720, 480)
        if ext == ".jpg":
            white = Image.new("RGB", actual.size, "white")
            white.paste(Image.fromarray(preview), mask=Image.fromarray(preview[..., 3]))
            stream = BytesIO()
            white.save(stream, format="JPEG", quality=95)
            preview = np.asarray(Image.open(stream))
        np.testing.assert_array_equal(np.asarray(actual), preview)


def test_open_during_text(editor, tmp_path):
    page, doc = editor.text_page, editor.document
    page.content.setPlainText("无污染")
    path = tmp_path / "other.png"
    Image.new("RGB", (37, 29), (8, 24, 50)).save(path)
    with (patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")),
          patch.object(QMessageBox, "question", side_effect=[QMessageBox.No, QMessageBox.Yes])):
        editor.open_button.click()
        assert editor.document is doc and doc.pending
        editor.open_button.click()
    assert editor.document is not doc and not editor.document.dirty
    assert not page.content.toPlainText() and editor.canvas.text_box is None
    assert editor.canvas._source is editor.document.current


def test_text_between_other_tools(editor):
    from pixel_lab.algorithms.color import color
    from pixel_lab.algorithms.filters import detail

    doc, page = editor.document, editor.text_page
    editor.nav["color"].click()
    editor.color.rows["hue"][1].setValue(120)
    editor.color.apply.click()
    before = color(doc.original, hue=120)
    np.testing.assert_array_equal(doc.current, before)
    editor.nav["type"].click()
    page.font_size.setValue(49)
    page.content.setPlainText("先调色")
    page.content.setPlainText("最终 Final")
    page.opacity.setValue(39)
    expected, _ = render_text(before, "最终 Final", page.style_params())
    np.testing.assert_array_equal(editor.canvas._source, expected)
    page.apply.click()
    editor.nav["detail"].click()
    editor.detail.rows["smooth"][1].setValue(25)
    editor.detail.apply.click()
    np.testing.assert_array_equal(doc.current, detail(expected, smooth=25))
    for frame in (expected, before, doc.original):
        editor.undo.click()
        np.testing.assert_array_equal(doc.current, frame)
    assert not doc.can_undo


def test_click_to_position(editor):
    p, c, doc = editor.text_page, editor.canvas, editor.document
    p.content.setPlainText("定位")
    click = c.mapFromScene(c.photo.mapToScene(QPointF(90, 90)))
    QTest.mouseClick(c.viewport(), Qt.LeftButton, pos=click)
    x, y, w, h = c.text_box
    tolerance = 1 + .5 / c.transform().m11()
    assert abs(x + w/2 - 90) <= tolerance and abs(y + h/2 - 90) <= tolerance
    p.cancel.click()
    assert not doc.pending and not doc.can_undo


def test_local_and_document_shortcuts(editor):
    p, d = editor.text_page, editor.document
    p.content.setFocus()
    QTest.keyClicks(p.content, "abc")
    QTest.keyClick(p.content, Qt.Key_Z, Qt.ControlModifier)
    assert not p.content.toPlainText() and d.current is d.original
    QTest.keyClick(p.content, Qt.Key_Y, Qt.ControlModifier)
    assert p.content.toPlainText() == "abc" and d.pending
    p.apply.click()
    applied = d.current
    p.content.setFocus()
    QTest.keyClick(p.content, Qt.Key_Z, Qt.ControlModifier)
    assert d.current is d.original
    QTest.keyClick(p.content, Qt.Key_Y, Qt.ControlModifier)
    assert d.current is applied


def test_small_panel(editor):
    editor.resize(780, 500)
    QTest.qWait(60)
    page = editor.text_page
    assert page.horizontalScrollBar().maximum() == 0
    assert page.widget().width() <= page.viewport().width()
    for item in (page.family, page.font_size, page.italic, page.swatch, page.apply):
        page.ensureWidgetVisible(item)
        assert page.viewport().rect().contains(item.mapTo(page.viewport(), item.rect().center()))
