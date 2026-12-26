"""Text coverage in document pixels and straight-alpha source-over blending."""

from dataclasses import dataclass
from math import ceil, floor

import numpy as np
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QFont, QFontMetricsF, QGuiApplication, QImage, QPainter


@dataclass(frozen=True)
class TextStyle:
    family: str = "Microsoft YaHei UI"
    size: int = 48
    color: tuple[int, int, int] = (255, 255, 255)
    opacity: int = 255
    bold: bool = False
    italic: bool = False

    def __post_init__(self):
        if not isinstance(self.family, str) or not self.family.strip():
            raise ValueError("请选择字体")
        if type(self.size) is not int or not 1 <= self.size <= 2048:
            raise ValueError("字号范围为 1–2048 px")
        if not isinstance(self.color, tuple) or len(self.color) != 3 or any(
                type(v) is not int or not 0 <= v <= 255 for v in (*self.color, self.opacity)):
            raise ValueError("颜色与不透明度应为 0–255 的整数")
        if type(self.bold) is not bool or type(self.italic) is not bool:
            raise ValueError("字形开关无效")


def text_font(style):
    """Use installed families, allowing Qt's font merging for missing glyphs."""
    if not isinstance(QGuiApplication.instance(), QGuiApplication):
        raise RuntimeError("文字栅格化需要 Qt 图形应用")
    font = QFont()
    font.setFamilies([style.family, "Microsoft YaHei UI", "SimSun", "Segoe UI"])
    font.setPixelSize(style.size)
    font.setBold(style.bold)
    font.setItalic(style.italic)
    font.setStyleStrategy(QFont.PreferAntialias)
    return font


def layout_text(text, style):
    """Return a font, baseline origins and logical extent, independent of the view."""
    if not isinstance(text, str) or len(text) > 4096 or "\0" in text:
        raise ValueError("请输入至多 4096 个有效字符")
    if not isinstance(style, TextStyle):
        raise ValueError("文字样式无效")
    font = text_font(style)
    metrics = QFontMetricsF(font)
    lines = text.replace("\r\n", "\n").replace("\r", "\n").expandtabs(4).split("\n")
    # Include italic overhangs as well as trailing spaces in the drag target.
    bounds = [metrics.boundingRect(line) for line in lines]
    left = min([0] + [floor(b.left()) for b in bounds])
    right = max(ceil(max(b.right(), metrics.horizontalAdvance(line)))
                for b, line in zip(bounds, lines))
    step = ceil(metrics.lineSpacing())
    baseline = ceil(metrics.ascent())
    runs = [(line, -left, baseline + i * step) for i, line in enumerate(lines)]
    height = ceil(metrics.height()) + (len(lines) - 1) * step
    return font, runs, (max(1, right - left), height)


def composite(dst, coverage, style):
    """Composite a constant RGB source through an antialiased mask into a writable tile."""
    # Use integer numerators so a half-covered edge rounds only at the output.
    source = (coverage.astype(np.uint32) * style.opacity + 127) // 255
    visible = source > 0
    if not visible.any():
        return
    base = dst[visible].astype(np.uint32)
    alpha = base[:, 3] if dst.shape[2] == 4 else 255
    top = 255 * source[visible]
    bottom = (255 - source[visible]) * alpha
    total = top + bottom
    for channel, value in enumerate(style.color):
        numerator = top * value + bottom * base[:, channel]
        base[:, channel] = (numerator + total // 2) // total
    if dst.shape[2] == 4:
        base[:, 3] = (total + 127) // 255
    dst[visible] = base


def render_text(image, text, style, position=None):
    """Return pixels and (x, y, width, height). None places the block centrally."""
    if (not isinstance(image, np.ndarray) or image.dtype != np.uint8 or image.ndim != 3
            or image.shape[2] not in (3, 4) or not image.size):
        raise ValueError("需要非空 uint8 RGB 或 RGBA 图像")
    font, runs, (width, height) = layout_text(text, style)
    h, w = image.shape[:2]
    if position is None:
        position = (max(0, (w - width) // 2), max(0, (h - height) // 2))
    if (not isinstance(position, tuple) or len(position) != 2 or
            any(type(n) is not int for n in position)):
        raise ValueError("文字位置须为整数像素坐标")
    x, y = position
    box = x, y, width, height
    left, top = max(x, 0), max(y, 0)
    right, bottom = min(x + width, w), min(y + height, h)
    if left >= right or top >= bottom or not text.strip() or not style.opacity:
        return image, box

    # Only rasterize the intersection. White ink supplies coverage, never the RGB.
    mask = QImage(right - left, bottom - top, QImage.Format_RGBA8888_Premultiplied)
    if mask.isNull():
        raise MemoryError("文字区域内存不足")
    mask.fill(Qt.transparent)
    with QPainter(mask) as painter:
        painter.setRenderHint(QPainter.TextAntialiasing)
        painter.setFont(font)
        painter.setPen(Qt.white)
        for line, dx, dy in runs:
            painter.drawText(QPointF(x + dx - left, y + dy - top), line)
    coverage = np.frombuffer(mask.constBits(), np.uint8).reshape(mask.height(), mask.width(), 4)[..., 3]
    if not coverage.any():
        return image, box
    result = image.copy()
    # Bound temporary blend arrays independently of the size of the text block.
    rows = max(1, 262144 // mask.width())
    for start in range(0, mask.height(), rows):
        stop = min(start + rows, mask.height())
        composite(result[top + start:top + stop, left:right], coverage[start:stop], style)
    return result, box
