"""Reproduce the Windows BAS-01..15 run using the real PixelLab controls."""

from dataclasses import replace
from datetime import datetime
import hashlib
from io import BytesIO
from pathlib import Path
import platform
import sys
from unittest.mock import patch

import cv2
import numpy as np
from PIL import Image, __version__ as pillow_version
from PySide6 import __version__ as binding
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QRawFont, QTextCursor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QColorDialog, QFileDialog, QMessageBox

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pixel_lab.algorithms.color import color
from pixel_lab.algorithms.filters import detail
from pixel_lab.algorithms.geometry import rotate
from pixel_lab.algorithms.histogram import equalize
from pixel_lab.algorithms.overlay import TextStyle, render_text, text_font
from pixel_lab.algorithms.tone import curve_lut, light, map_rgb
from pixel_lab.ui import MainWindow


def target():
    """Original synthetic RGB target: smooth chroma, stripes and a zone plate."""
    y, x = np.indices((800, 1200), dtype=np.float32)
    ramp = (x / 1200 + y / 800) / 2
    rgb = np.array([14, 33, 54]) + ramp[..., None] * [53, 78, 105]
    distance = np.hypot(x - 870, y - 255)
    rgb[distance < 540] += [4, 17, 26]
    rgb[distance < 255] = [244, 154, 89]
    disk = distance < 193
    rgb[disk] = [212, 74, 56] + (36 * np.cos(distance[disk]**2 / 273))[:, None]
    for index in range(7):
        band = y > (435 + index*38 + 49*np.sin(x/131 + index/3))
        rgb[band] = [46 - index*5, 192 - index*22, 185 - index*19]
    return np.clip(np.rint(rgb), 0, 255).astype(np.uint8)


def compare(stage, actual, expected):
    np.testing.assert_array_equal(actual, expected)
    print(stage, actual.shape, "differing channels 0", "sha256", hashlib.sha256(actual).hexdigest())


def alpha_experiment(out):
    base = np.full((220, 780, 4), [31, 82, 153, 0], np.uint8)
    base[:, 260:520, 3] = 96
    base[:, 520:, 3] = 255
    text = "像素   Signal    文字"
    style = TextStyle(size=72, opacity=128, color=(249, 160, 63), bold=True)
    pixels, rect = render_text(base, text, style)
    mask, _ = render_text(np.zeros_like(base), text, replace(style, opacity=255))
    coverage = mask[..., 3]
    source_alpha = np.rint(coverage.astype(float) * style.opacity / 255) / 255
    dest_alpha = base[..., 3].astype(float) / 255
    total = source_alpha + dest_alpha * (1 - source_alpha)
    expected = base.copy()
    visible = source_alpha > 0
    weight = (source_alpha[visible] / total[visible])[:, None]
    expected[visible, :3] = np.rint(weight * style.color + (1 - weight) * base[visible, :3])
    expected[..., 3] = np.rint(255 * total)
    compare("alpha float reference", pixels, expected)
    for name, array in (("rgba_before", base), ("rgba_after", pixels), ("coverage", coverage)):
        Image.fromarray(array).save(out / (name + ".png"))
    assert not np.any(pixels[coverage == 0] != base[coverage == 0])
    print("straight RGBA", repr(text), style, "box", rect)
    print("uncovered pixels", np.count_nonzero(coverage == 0), "changed outside 0",
          "antialiased pixels", np.count_nonzero((coverage > 0) & (coverage < 255)))
    for x in (0, 260, 520):
        y, dx = np.argwhere(coverage[:, x:x+260] == 255)[0]
        x += dx
        print("sample", int(x), int(y), "coverage 255", base[y, x].tolist(), pixels[y, x].tolist())


def workflow(app, win, out):
    def shot(name):
        QTest.qWait(120)
        pixmap = win.grab()
        assert pixmap.save(str(out / (name + ".png")))
        print("grab", name, pixmap.size().toTuple(), "DPR", pixmap.devicePixelRatio())

    source = out / "signal.png"
    pixels = target()
    Image.fromarray(pixels).save(source)
    raw = source.read_bytes()
    with patch.object(QFileDialog, "getOpenFileName", return_value=(str(source), "")):
        win.open_button.click()
    app.processEvents()
    doc, canvas = win.document, win.canvas
    compare("open", doc.current, pixels)
    states = [doc.original]

    def apply(name, button, expected):
        assert doc.pending and doc.current is states[-1] and button.isEnabled()
        assert not win.export.isEnabled()
        button.click()
        assert not doc.pending and doc.current is not states[-1]
        compare(name, doc.current, expected)
        states.append(doc.current)

    win.crop_tab.click()
    win.ratios["1:1"].click()
    print("crop", canvas.box)
    assert canvas.box == (200, 0, 1000, 800)
    apply("01 crop", win.apply, pixels[:, 200:1000])
    win.angle.setValue(17.5)
    shot("rotation")
    apply("02 rotate 17.5", win.apply, rotate(doc.current, 17.5))
    win.nav["light"].click()
    for row, value in zip(win.light.rows.values(), (26, 7, .3, 10)):
        row[1].setValue(value)
    apply("03-06 light 26 7 .3 10", win.light.apply, light(doc.current, 26, 7, .3, 10))
    win.nav["color"].click()
    for row, value in zip(win.color.rows.values(), (-14, 26, -8, 15, 8)):
        row[1].setValue(value)
    apply("09 10 13 14 color -14 26 -8 15 8", win.color.apply,
          color(doc.current, -14, 26, -8, 15, 8))
    win.nav["curve"].click()
    QTest.qWait(60)
    graph = win.curve.graph
    QTest.mouseClick(graph, Qt.LeftButton, pos=graph.screen(105, 124).toPoint())
    assert len(graph.points) == 3
    win.curve.toggle.click()
    print("actual curve points", graph.points)
    apply("07 08 curve + equalize", win.curve.apply,
          equalize(map_rgb(doc.current, curve_lut(graph.points))))
    win.nav["detail"].click()
    win.detail.rows["sharpen"][0].setValue(45)
    win.detail.rows["smooth"][1].setValue(16)
    apply("11 12 detail 45 16", win.detail.apply, detail(doc.current, 45, 16))
    shot("pipeline")
    Image.fromarray(doc.current).save(out / "before_text.png")
    win.nav["type"].click()
    page = win.text_page
    page.family.setCurrentText("Microsoft YaHei UI")
    page.font_size.setValue(66)
    page.bold.click()
    page.opacity.setValue(90)
    with patch.object(QColorDialog, "getColor", return_value=QColor("#f8f6df")):
        page.swatch.click()
    page.content.setFocus()
    page.content.setPlainText("像素实验室")
    page.content.moveCursor(QTextCursor.End)
    QTest.keyClick(page.content, Qt.Key_Return)
    QTest.keyClicks(page.content, "PixelLab")
    text = "像素实验室\nPixelLab"
    assert page.content.toPlainText() == text and doc.current is states[-1]
    font = QRawFont.fromFont(text_font(page.style_params()))
    print("resolved system font", font.familyName(), font.styleName(), font.pixelSize())
    assert all(font.supportsCharacter(ord(c)) for c in "像素实验室PixelLab")
    app.processEvents()
    x, y, w, h = canvas.text_box
    start = canvas.mapFromScene(canvas.photo.mapToScene(QPointF(x+w/2, y+h/2)))
    end = canvas.mapFromScene(canvas.photo.mapToScene(QPointF(335, 330)))
    view = canvas.viewport()
    QTest.mousePress(view, Qt.LeftButton, pos=start)
    QTest.mouseMove(view, end, 35)
    QTest.mouseRelease(view, Qt.LeftButton, pos=end)
    assert page.position and page.position != (x, y)
    print("text", repr(text), page.style_params(), "drag", (x, y), "to", page.position)
    expected, box = render_text(doc.current, text, page.style_params(), page.position)
    assert canvas.text_box == box
    compare("15 live preview", canvas._source, expected)
    shot("text_preview")
    count = np.count_nonzero(np.any(expected != doc.current, axis=2))
    print("changed pixels", count, "max delta", np.abs(expected.astype(int) - doc.current).max())
    assert count > 0
    outside = np.ones(doc.current.shape[:2], dtype=bool)
    left, top, width, height = box
    outside[top:top + height, left:left + width] = False
    assert not np.any(expected[outside] != doc.current[outside])
    print("selection", box, "pixels outside", int(outside.sum()), "changed outside 0")
    apply("15 text", page.apply, expected)
    assert canvas.text_box is None
    shot("applied")
    for ext in ("png", "jpg"):
        target_path = out / ("finished." + ext)
        with (patch.object(QFileDialog, "getSaveFileName", return_value=(str(target_path), "")),
              patch.object(QMessageBox, "question", return_value=QMessageBox.Yes)):
            win.export.click()
        assert not doc.dirty
        actual = np.asarray(Image.open(target_path))
        if ext == "png":
            compare("export PNG", actual, expected)
        else:
            assert actual.shape == expected.shape[:2] + (3,)
            ref = Image.new("RGB", actual.shape[1::-1], "white")
            ref.paste(Image.fromarray(expected), mask=Image.fromarray(expected[..., 3]))
            stream = BytesIO()
            ref.save(stream, format="JPEG", quality=95)
            compare("export JPEG", actual, np.asarray(Image.open(stream)))
            print("JPEG vs white-matte pixels MAE", np.abs(actual.astype(int) - np.asarray(ref)).mean())
    shot("exported")
    assert source.read_bytes() == raw
    compare("source readback", np.asarray(Image.open(source)), states[0])
    for frame in reversed(states[:-1]):
        win.undo.click()
        assert doc.current is frame
    assert not doc.can_undo
    for frame in states[1:]:
        win.redo.click()
        assert doc.current is frame
    assert not doc.can_redo
    page.restore.click()
    assert doc.current is doc.original
    win.undo.click()
    assert doc.current is states[-1]
    win.undo.click()
    assert doc.current is states[-2] and doc.can_redo
    page.content.setPlainText("新分支")
    page.apply.click()
    assert not doc.can_redo and doc.current is not states[-1]
    win.undo.click()
    assert doc.current is states[-2]
    print("7 undo, 7 redo, restore, undo restore, branch invalidation, source protection PASS")


if __name__ == "__main__":
    folder = Path("handoff/P2_4/run")
    folder.mkdir(parents=True, exist_ok=False)
    if not __debug__:
        raise RuntimeError("Run without -O so validation checks remain enabled.")
    app = QApplication([])
    assert app.platformName() == "windows"
    window = MainWindow()
    window.show()
    print(datetime.now().astimezone().isoformat(), platform.platform(), platform.python_version(),
          binding, np.__version__, pillow_version, cv2.__version__, app.platformName())
    try:
        alpha_experiment(folder)
        workflow(app, window, folder)
    finally:
        window.document = None
        window.close()
