import numpy as np
import pytest

from pixel_lab.algorithms.color import color


@pytest.mark.parametrize("channels", [3, 4])
def test_identity_and_alpha(channels):
    a = np.random.default_rng(23).integers(256, size=(17, 15, channels), dtype=np.uint8)
    a[0] = 0
    a[0, :, :3] = 87
    before = a.copy()
    np.testing.assert_array_equal(color(a), before)
    result = color(a, 75, 43, -30, -19, 53)
    assert np.any(a[1:] != result[1:])
    if channels == 4:
        np.testing.assert_array_equal(a[..., 3], result[..., 3])
        np.testing.assert_array_equal(a[0], result[0])
    np.testing.assert_array_equal(a, before)


@pytest.mark.parametrize("degrees,order", [(120, [1, 2, 0]), (-120, [2, 0, 1]),
                                           (480, [1, 2, 0]), (360, [0, 1, 2])])
def test_primaries(degrees, order):
    primaries = np.eye(3, dtype=np.uint8)[None] * 255
    np.testing.assert_array_equal(color(primaries, hue=degrees), primaries[:, order])


def test_hsl_independent():
    patch = np.array([[[180, 120, 60]]], np.uint8)
    for name, value, expected in [
        ("saturation", -100, [120, 120, 120]), ("saturation", -50, [150, 120, 90]),
        ("saturation", 100, [240, 120, 0]), ("hue", 120, [60, 180, 120]),
        ("lightness", -50, [90, 60, 30]), ("lightness", -100, [0]*3),
        ("lightness", 100, [255]*3),
    ]:
        np.testing.assert_array_equal(color(patch, **{name: value}), [[expected]])
    np.testing.assert_array_equal(color(patch, 120, 100, -50), [[[0, 120, 60]]])


def test_neutrals():
    ramp = np.repeat(np.arange(256, dtype=np.uint8)[None, :, None], 3, 2)
    np.testing.assert_array_equal(color(ramp, 153, 100), ramp)
    for sign in (-1, 1):
        r, g, b = color(ramp, temperature=sign * 100)[0, 128].astype(int)
        assert sign * (r - 128) > 0 and g == 128 and r + b == 256
        r, g, b = color(ramp, tint=sign * 100)[0, 128].astype(int)
        assert r == b and sign * (r - 128) > 0 and sign * (g - 128) < 0


@pytest.mark.parametrize("invalid", [dict(saturation=101), dict(tint=-101), dict(hue=np.nan)])
def test_bad_parameter(invalid):
    with pytest.raises(ValueError):
        color(np.zeros((1, 1, 3), np.uint8), **invalid)
