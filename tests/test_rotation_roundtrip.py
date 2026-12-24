"""Repeated turns must preserve every channel, not only the dimensions."""

from pathlib import Path

import numpy as np
import pytest

from pixel_lab.state import Document


@pytest.mark.parametrize("turns", [(90, 90, 90, 90), (90, -90), (-90, 90)])
def test_rotation_round_trip(turns):
    source = np.arange(60, dtype=np.uint8).reshape(3, 5, 4)
    doc = Document(Path("sample.png"), source)
    for count, angle in enumerate(turns, 1):
        doc.preview_rotation(angle)
        doc.apply()
        np.testing.assert_array_equal(doc.current, np.rot90(source, -sum(turns[:count]) // 90))
    np.testing.assert_array_equal(doc.current, source)
    np.testing.assert_array_equal(doc.original, source)
    doc.undo()
    assert doc.current.shape == (5, 3, 4)
    doc.redo()
    np.testing.assert_array_equal(doc.current, source)
