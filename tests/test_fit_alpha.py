"""Fitting must include the transparent margins, in both orientations."""

import numpy as np
from PySide6.QtWidgets import QApplication

from pixel_lab.ui.canvas import Canvas


def test_fit_includes_transparent_margins():
    app = QApplication.instance() or QApplication([])
    canvas = Canvas()
    canvas.resize(520, 390)
    canvas.show()
    try:
        pixels = np.full((900, 1500, 4), 255, dtype=np.uint8)
        pixels[:, :250, 3] = 0
        for array in (pixels, np.rot90(pixels, -1).copy()):
            canvas.display(array)
            canvas.fit()
            for _ in range(3):
                app.processEvents()
            bounds = canvas.mapFromScene(canvas.sceneRect()).boundingRect()
            viewport = canvas.viewport().rect()
            print("viewport:", viewport.getRect(), "image:", bounds.getRect())
            assert viewport.contains(bounds)
            assert canvas.horizontalScrollBar().maximum() == 0
            assert canvas.verticalScrollBar().maximum() == 0
    finally:
        canvas.close()
