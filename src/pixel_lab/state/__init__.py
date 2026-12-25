"""Document state and history for a single open image."""

from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import numpy as np

from pixel_lab.algorithms.geometry import crop, crop_size, rotate, rotation_size


@dataclass(frozen=True)
class Edit:
    tool: str
    parameter: object
    size: tuple[int, int]
    render: Callable[[np.ndarray], np.ndarray]


class Document:
    def __init__(self, path: Path, image: np.ndarray, history_bytes: int = 128 << 20):
        self.source = path.resolve()
        self.original = image.copy()
        self.original.setflags(write=False)
        self.current = self.original
        self.pending = None
        self._past = []
        self._future = []
        self._budget = max(0, history_bytes)
        self._saved = self.current

    @property
    def dirty(self):
        return self.current is not self._saved or self.pending is not None

    @property
    def can_undo(self):
        return bool(self._past)

    @property
    def can_redo(self):
        return bool(self._future)

    def mark_exported(self):
        self._saved = self.current

    @property
    def preview(self):
        return self.pending.parameter if self.pending else None

    def stage(self, edit: Edit, identity=False):
        """Keep only parameters and a deferred renderer until apply succeeds."""
        if self.pending and self.pending.tool != edit.tool:
            raise ValueError("请先应用或取消当前预览")
        self.pending = None if identity else edit

    def preview_pixels(self, tool, parameters, transform):
        """Cache the exact full-size candidate. No-op previews preserve redo."""
        pixels = transform(self.current)
        if pixels.shape != self.current.shape or pixels.dtype != self.current.dtype:
            raise ValueError("调色预览必须保持原尺寸和数据类型")
        same = pixels is self.current or np.array_equal(pixels, self.current)
        pixels.setflags(write=False)
        self.stage(Edit(tool, parameters, pixels.shape[1::-1], lambda _: pixels), identity=same)
        return self.current if same else pixels

    def preview_rotation(self, degrees: float):
        # Preview holds only an angle. Compute size arithmetically for the UI.
        height, width = self.current.shape[:2]
        size = rotation_size(width, height, degrees)
        angle = degrees % 360
        self.stage(Edit("rotate", angle, size, lambda image: rotate(image, angle)), identity=angle == 0)
        return size

    def preview_crop(self, box):
        box = tuple(box)
        size = crop_size(self.current, box)
        edit = Edit("crop", box, size, lambda image: crop(image, box))
        self.stage(edit, identity=size == self.current.shape[1::-1])

    def cancel(self):
        self.pending = None

    def _remember(self, stack):
        """Keep the closest snapshots when rotation changes size or channels."""
        stack.append(self.current)
        total = sum(frame.nbytes for frame in self._past + self._future)
        while total > self._budget:
            total -= stack.pop(0).nbytes

    def _commit(self, pixels):
        self.pending = None
        if pixels is self.current:
            return
        pixels.setflags(write=False)
        self._future.clear()
        self._remember(self._past)
        self.current = pixels

    def apply(self):
        if self.pending:
            self._commit(self.pending.render(self.current))

    def restore(self):
        self._commit(self.original)

    def undo(self):
        self.cancel()
        if self._past:
            pixels = self._past.pop()
            self._remember(self._future)
            self.current = pixels

    def redo(self):
        self.cancel()
        if self._future:
            pixels = self._future.pop()
            self._remember(self._past)
            self.current = pixels
