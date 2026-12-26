"""Run the integrated P2.3 Windows evidence sweep on deterministic fixtures."""

import numpy as np
from PIL import Image

from p23_evidence import capture, colors, measure, open_target, run
from pixel_lab.algorithms.filters import detail


def report(label, pixels):
    mono = pixels[..., 0].astype(float)
    variance = mono[220:380, 100:620].var()
    gradient = mono[80, 360] - mono[80, 359]
    print(label, "step", mono[80, 356:364].tolist(), "adjacent gradient", gradient,
          "noise variance", round(variance, 5))


def experiments(app, window, folder):
    colors(app, window, folder)
    rng = np.random.default_rng(23)
    target = np.full((420, 720, 3), 80, np.uint8)
    target[:180, 360:] = 160
    noise = rng.normal(128, 18, (240, 720))
    target[180:] = np.clip(np.rint(noise), 0, 255).astype(np.uint8)[..., None]
    open_target(window, folder, "edge_noise", target)
    window.nav["detail"].click()
    report("input", target)
    for name, params in [
        ("sharp", dict(sharpen=50)), ("smooth", dict(smooth=50)),
        ("both", dict(sharpen=65, smooth=25)),
    ]:
        capture(window, folder, name, params)
        with Image.open(folder / (name + "_result.png")) as saved:
            result = np.array(saved)
            np.testing.assert_array_equal(result, detail(target, **params))
            report(name, result)

    rgba = np.dstack((target, np.full(target.shape[:2], 255, np.uint8)))
    rgba[:, 320:400, 3] = 64
    rgba[:, 400:] = [0, 255, 0, 0]
    open_target(window, folder, "alpha", rgba)
    params = dict(sharpen=35, smooth=75)
    capture(window, folder, "weighted", params)
    alt = rgba.copy()
    alt[:, 400:, :3] = [255, 0, 255]
    with Image.open(folder / "weighted_result.png") as saved:
        result = np.array(saved)
        np.testing.assert_array_equal(result, detail(rgba, **params))
        np.testing.assert_array_equal(result[:, 400:], rgba[:, 400:])
        alpha_diff = np.count_nonzero(result[..., 3] != rgba[..., 3])
        visible_diff = np.count_nonzero(result[:, :400] != detail(alt, **params)[:, :400])
        print("alpha changes", alpha_diff, "visible differences after hidden swap", visible_diff)
        assert not alpha_diff and not visible_diff

    measure(app, window, window.detail, "sharpen", target)
    measure(app, window, window.detail, "smooth", target)
    measure(app, window, window.detail, "smooth", rgba, dict(sharpen=35))


if __name__ == "__main__":
    run("P2_3", experiments)
