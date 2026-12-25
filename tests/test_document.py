from pathlib import Path

import numpy as np
import pytest

from pixel_lab.algorithms.geometry import rotate
from pixel_lab.state import Document


SAMPLE = np.arange(24, dtype=np.uint8).reshape(2, 3, 4)


@pytest.mark.parametrize("degrees,indices", [
    (90, [[3, 0], [4, 1], [5, 2]]),
    (180, [[5, 4, 3], [2, 1, 0]]),
    (-90, [[2, 5], [1, 4], [0, 3]]),
    (360, [[0, 1, 2], [3, 4, 5]]),
])
def test_mapping(degrees, indices):
    result = rotate(SAMPLE, degrees)
    np.testing.assert_array_equal(result, SAMPLE.reshape(-1, 4)[indices])
    assert result.flags.c_contiguous and not np.shares_memory(result, SAMPLE)


def test_preview_isolated_and_history_branches():
    doc = Document(Path("a.png"), SAMPLE)
    doc.preview_rotation(90)
    doc.preview_rotation(180)
    assert doc.preview == 180
    assert doc.current is doc.original
    doc.cancel()
    assert not doc.dirty and not doc.can_undo
    doc.preview_rotation(90)
    doc.apply()
    first = doc.current
    np.testing.assert_array_equal(first, np.rot90(SAMPLE, -1))
    doc.apply()
    assert doc.current is first and doc.dirty
    doc.undo()
    assert not doc.can_undo and not doc.dirty
    doc.redo()
    assert doc.current is first
    doc.mark_exported()
    doc.restore()
    assert doc.current is doc.original and doc.dirty
    doc.undo()
    assert not doc.dirty
    doc.preview_rotation(-90)
    doc.apply()
    assert not doc.can_redo
    np.testing.assert_array_equal(doc.original, SAMPLE)


def test_memory_limit_and_invalid_angle():
    doc = Document(Path("a.png"), SAMPLE, SAMPLE.nbytes)
    with pytest.raises(ValueError):
        doc.preview_rotation(float("nan"))
    for _ in range(3):
        doc.preview_rotation(90)
        doc.apply()
    doc.undo()
    assert not doc.can_undo
    with pytest.raises(ValueError):
        doc.current[0, 0] = 0
