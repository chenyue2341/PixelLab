"""Global HSL and empirical balance on encoded uint8 RGB(A)."""

import cv2
import numpy as np


def color(image, hue=0, saturation=0, lightness=0, temperature=0, tint=0):
    """Rotate hue in degrees. Other controls use signed percentages."""
    if not np.isfinite(hue) or any(not -100 <= x <= 100 for x in
                                   (saturation, lightness, temperature, tint)):
        raise ValueError("色彩参数超出范围")
    hue %= 360
    use_hsl = hue or saturation or lightness
    if not (use_hsl or temperature or tint):
        return image

    # Channel offsets in byte units. Positive values mean warm / magenta.
    balance = (.5 * temperature + .25 * tint, -.5 * tint,
               -.5 * temperature + .25 * tint)
    result = image.copy()
    # Limit float temporaries on large images, no neighbours needed.
    rows = max(1, 524288 // image.shape[1])
    for start in range(0, len(image), rows):
        block = result[start:start + rows]
        rgb = block[..., :3]
        if use_hsl:
            # OpenCV stores true HSL in H, L, S order for float RGB in [0,1].
            hls = cv2.cvtColor(rgb.astype(np.float32) / 255, cv2.COLOR_RGB2HLS)
            if hue:
                angle = hls[..., 0]
                angle += hue
                np.subtract(angle, 360, out=angle, where=angle >= 360)
            if saturation:
                hls[..., 2] *= 1 + saturation / 100
                np.minimum(hls[..., 2], 1, out=hls[..., 2])
            if lightness:
                level = hls[..., 1]
                target = 1 if lightness > 0 else 0
                level += (target - level) * (abs(lightness) / 100)
            rgb = cv2.cvtColor(hls, cv2.COLOR_HLS2RGB)
            rgb *= 255
        # Saturating conversion with a single rounding after balance.
        block[..., :3] = cv2.add(rgb, balance, dtype=cv2.CV_8U)
        if block.shape[2] == 4:
            hidden = block[..., 3] == 0
            block[hidden] = image[start:start + rows][hidden]
    return result
