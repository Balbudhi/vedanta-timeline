#!/usr/bin/env python3
"""Locate printed text lines on a page image by horizontal ink projection.

lines(path) -> list of (top, bottom) pixel rows, top to bottom. A band is a run of rows whose
ink exceeds a fraction of the page's typical text-row ink; bands thinner than min_h are merged
into a neighbour (vowel signs, dots). Used to crop single lines for a targeted second read.
"""
import numpy as np
from PIL import Image


def lines(path, frac=0.12, min_h=12, gap=4):
    img = np.asarray(Image.open(path).convert("L"), dtype=np.float32)
    h, w = img.shape
    # ignore the dark gutter/binding strip: use only the central 85% of the width
    x0, x1 = int(w * 0.08), int(w * 0.95)
    ink = (img[:, x0:x1] < 140).sum(axis=1).astype(float)
    level = np.percentile(ink[ink > 0], 75) if (ink > 0).any() else 1
    on = ink > level * frac
    bands, start = [], None
    for y, v in enumerate(on):
        if v and start is None:
            start = y
        elif not v and start is not None:
            bands.append([start, y]); start = None
    if start is not None:
        bands.append([start, h])
    # merge bands separated by tiny gaps (mātrā / repha above, u/ṛ below)
    merged = []
    for b in bands:
        if merged and b[0] - merged[-1][1] <= gap:
            merged[-1][1] = b[1]
        else:
            merged.append(b)
    out = []
    for b in merged:
        if b[1] - b[0] < min_h:
            if out and b[0] - out[-1][1] < 25:
                out[-1][1] = b[1]
            continue
        out.append(b)
    return [tuple(b) for b in out]


if __name__ == "__main__":
    import sys
    for p in sys.argv[1:]:
        print(p, len(lines(p)))
