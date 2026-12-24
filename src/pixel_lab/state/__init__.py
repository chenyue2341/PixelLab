"""Document state and history for a single open image."""

from pathlib import Path

import numpy as np

from pixel_lab.algorithms.geometry import rotate


class Document:
    def __init__(self, path: Path, image: np.ndarray, history_bytes: int = 128 << 20):
        self.source = path.resolve()
        self.original = image.copy()
        self.original.setflags(write=False)
        self.current = self.original
        self.preview = None
        self._past = []
        self._future = []
        self._limit = max(0, history_bytes // image.nbytes)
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

    def preview_rotation(self, degrees: int):
        self.preview = rotate(self.current, degrees) if degrees % 360 else None

    def cancel(self):
        self.preview = None

    def _commit(self, pixels):
        self.preview = None
        if pixels is self.current:
            return
        pixels.setflags(write=False)
        self._past.append(self.current)
        if len(self._past) > self._limit:
            self._past.pop(0)
        self.current = pixels
        self._future.clear()

    def apply(self):
        if self.preview is not None:
            self._commit(self.preview)

    def restore(self):
        self._commit(self.original)

    def undo(self):
        self.cancel()
        if self._past:
            self._future.append(self.current)
            self.current = self._past.pop()

    def redo(self):
        self.cancel()
        if self._future:
            self._past.append(self.current)
            self.current = self._future.pop()
