"""Collect real P1.1 regression outputs from the project root on Windows."""

import os
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "handoff/P1_1"
PYTHON = ROOT / ".venv/Scripts/python.exe"


def run(name, *args, capture=False):
    env = os.environ.copy()
    if capture:
        env["PIXELLAB_CAPTURE"] = "1"
    result = subprocess.run([PYTHON, *args], cwd=ROOT, env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    (OUT / f"{name}.txt").write_bytes(result.stdout)
    print(name, result.returncode, result.stdout.splitlines()[-1])
    result.check_returncode()


def main():
    if Path(sys.executable) != PYTHON:
        raise SystemExit("Use the project .venv")
    OUT.mkdir(parents=True, exist_ok=True)
    run("python", "--version")
    run("pip", "-m", "pip", "check")
    run("original", "-m", "pytest", "-q", "tests/test_document.py",
        "tests/test_io.py", "tests/test_window.py")
    run("regression", "-m", "pytest", "-q")
    run("verbose", "-m", "pytest", "-vv", capture=True)

    folder = OUT / "中文 路径"
    with Image.open(folder / "四角 定位.png") as original:
        source = np.array(original)
    expected = np.rot90(source, -1)
    with Image.open(folder / "旋转结果.png") as result:
        png = np.array(result)
    with Image.open(folder / "旋转结果.jpg") as result:
        jpeg = np.array(result)
    assert source.shape == (900, 1500, 4)
    assert png.shape == expected.shape
    assert jpeg.shape == (1500, 900, 3)
    diff = np.count_nonzero(png != expected)
    alpha_diff = np.count_nonzero(png[:, :, 3] != expected[:, :, 3])
    opaque = expected[:, :, 3:] / 255.0
    white = expected[:, :, :3] * opaque + 255 * (1 - opaque)
    mae = np.abs(jpeg.astype(float) - white).mean()
    data = (
        f"input HWC={source.shape} output PNG HWC={png.shape} JPEG HWC={jpeg.shape}\n"
        f"PNG mismatches: {diff}/{expected.size}; alpha: {alpha_diff}/{expected.shape[0]*expected.shape[1]}\n"
        f"JPEG mean absolute error vs white composite (0..255): {mae:.6f}\n"
    )
    print(data)
    (OUT / "pixels.txt").write_text(data, encoding="utf-8")
    np.testing.assert_array_equal(png, expected)


if __name__ == "__main__":
    main()
