"""File boundary for full-resolution, orientation-normalized pixels."""

import os
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np
from PIL import Image, ImageOps

FORMATS = {".png": "PNG", ".jpg": "JPEG", ".jpeg": "JPEG"}


def load_image(path: Path) -> np.ndarray:
    with Image.open(path, formats=("PNG", "JPEG")) as source:
        oriented = ImageOps.exif_transpose(source)
        mode = "RGBA" if oriented.has_transparency_data else "RGB"
        return np.array(oriented.convert(mode), dtype=np.uint8)


def export_image(pixels: np.ndarray, source: Path, target: Path, *,
                 overwrite: bool = False, quality: int = 95) -> None:
    fmt = FORMATS.get(target.suffix.lower())
    if not fmt:
        raise ValueError("请选择 .png、.jpg 或 .jpeg 扩展名")
    if target.resolve() == source.resolve() or (target.exists() and source.samefile(target)):
        raise ValueError("请另选导出路径，避免覆盖原图")
    if target.exists() and not overwrite:
        raise FileExistsError("目标文件已存在")
    image = Image.fromarray(pixels)
    options = {}
    if fmt == "JPEG":
        if not 1 <= quality <= 100:
            raise ValueError("JPEG 质量范围为 1 到 100")
        if image.mode == "RGBA":
            background = Image.new("RGB", image.size, "white")
            background.paste(image, mask=image.getchannel("A"))
            image = background
        options["quality"] = quality

    with NamedTemporaryFile(dir=target.parent, delete=False) as tmp:
        pending = Path(tmp.name)
    try:
        image.save(pending, format=fmt, **options)
        with Image.open(pending) as check:
            check.load()
            if check.size != image.size or check.format != fmt:
                raise OSError("导出文件校验失败")
        if overwrite:
            os.replace(pending, target)
        elif os.name == "nt":
            # Windows rename refuses an existing target, including on FAT volumes.
            os.rename(pending, target)
        else:
            # Create only if absent, including when a file appeared during encoding.
            os.link(pending, target)
    finally:
        pending.unlink(missing_ok=True)
