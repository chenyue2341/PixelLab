"""Document state and history for a single open image."""

from pathlib import Path

import numpy as np

from pixel_lab.algorithms.geometry import rotate, rotation_size


class Document:
    def __init__(self, path: Path, image: np.ndarray, history_bytes: int = 128 << 20):
        self.source = path.resolve()
        self.original = image.copy()
        self.original.setflags(write=False)
        self.current = self.original
        self.preview = None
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

    def preview_rotation(self, degrees: float):
        # Preview holds only an angle. Compute size arithmetically for the UI.
        height, width = self.current.shape[:2]
        size = rotation_size(width, height, degrees)
        self.preview = degrees % 360 or None
        return size

    def cancel(self):
        self.preview = None

    def _remember(self, stack):
        """Keep the closest snapshots when rotation changes size or channels."""
        stack.append(self.current)
        total = sum(frame.nbytes for frame in self._past + self._future)
        while total > self._budget:
            total -= stack.pop(0).nbytes

    def _commit(self, pixels):
        self.preview = None
        if pixels is self.current:
            return
        pixels.setflags(write=False)
        self._future.clear()
        self._remember(self._past)
        self.current = pixels

    def apply(self):
        if self.preview is not None:
            self._commit(rotate(self.current, self.preview))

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
