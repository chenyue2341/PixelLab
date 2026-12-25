"""Document state and history for a single open image."""

from dataclasses import dataclass
from typing import Callable
from pathlib import Path

import numpy as np

from pixel_lab.algorithms.geometry import rotate, rotation_size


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
        return self.current is not self._saved or self.preview is not None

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

    def stage(self, edit: Edit | None):
        """Keep only parameters and a deferred renderer until apply succeeds."""
        if edit and self.pending and self.pending.tool != edit.tool:
            raise ValueError("请先应用或取消当前预览")
        self.pending = edit

    def preview_rotation(self, degrees: float):
        # Preview holds only an angle. Compute size arithmetically for the UI.
        height, width = self.current.shape[:2]
        size = rotation_size(width, height, degrees)
        angle = degrees % 360
        self.stage(Edit("rotate", angle, size, lambda image: rotate(image, angle)) if angle else None)
        return size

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
