from pathlib import Path

import numpy as np
import pytest
from PIL import Image, UnidentifiedImageError

from pixel_lab.image_io import export_image, load_image


def test_chinese_rgba_roundtrip_and_source_protection(tmp_path):
    source = tmp_path / "照片.png"
    pixels = np.arange(24, dtype=np.uint8).reshape(2, 3, 4)
    Image.fromarray(pixels).save(source)
    raw = source.read_bytes()
    target = tmp_path / "结果.PNG"
    export_image(load_image(source), source, target)
    np.testing.assert_array_equal(load_image(target), pixels)
    with pytest.raises(ValueError):
        export_image(pixels, source, source, overwrite=True)
    with pytest.raises(FileExistsError):
        export_image(pixels, source, target)
    assert source.read_bytes() == raw


def test_jpeg_and_exif(tmp_path):
    source = tmp_path / "方向.jpg"
    Image.new("RGB", (4, 2), "red").save(source, exif=Image.Exif())
    with Image.open(source) as image:
        exif = image.getexif()
        exif[274] = 6
        image.save(tmp_path / "转向.jpeg", exif=exif)
    assert load_image(tmp_path / "转向.jpeg").shape == (4, 2, 3)
    target = tmp_path / "透明.jpg"
    export_image(np.zeros((2, 3, 4), dtype=np.uint8), source, target)
    assert np.all(load_image(target) == 255)


def test_errors_and_atomic_failure(tmp_path, monkeypatch):
    source = tmp_path / "bad.png"
    source.write_bytes(b"invalid")
    with pytest.raises(UnidentifiedImageError):
        load_image(source)
    target = tmp_path / "old.png"
    target.write_bytes(b"old")
    pixels = np.zeros((2, 3, 3), dtype=np.uint8)
    with pytest.raises(ValueError):
        export_image(pixels, source, tmp_path / "out.bmp")
    with pytest.raises(OSError):
        export_image(pixels, source, tmp_path / "missing" / "out.png")

    def fail_replace(pending, destination):
        assert Path(pending).stat().st_size
        raise PermissionError("locked")

    monkeypatch.setattr("os.replace", fail_replace)
    with pytest.raises(PermissionError):
        export_image(pixels, source, target, overwrite=True)
    assert target.read_bytes() == b"old"
    assert set(tmp_path.iterdir()) == {source, target}


def test_grayscale_and_overwrite(tmp_path):
    source = tmp_path / "灰度.png"
    Image.new("L", (2, 1), 93).save(source)
    pixels = load_image(source)
    assert pixels.shape == (1, 2, 3) and np.all(pixels == 93)
    target = tmp_path / "old.png"
    target.write_bytes(b"old")
    export_image(pixels, source, target, overwrite=True)
    np.testing.assert_array_equal(load_image(target), pixels)
