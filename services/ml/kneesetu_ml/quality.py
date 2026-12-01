"""Cheap image-quality gate before a grade is offered.

A phone photo of a film is often blurred, dark, or blown out by glare.
This check does not decide the Kellgren–Lawrence grade. It only asks for
another picture when the file is too small, too smooth, or badly exposed.
"""

from __future__ import annotations

import numpy as np

MIN_SIDE = 64
BLUR_VARIANCE = 15.0
MIN_STD = 12.0
MIN_MEAN = 12.0
MAX_MEAN = 243.0


def laplacian_variance(gray: np.ndarray) -> float:
    values = gray.astype(np.float32)
    if values.shape[0] < 3 or values.shape[1] < 3:
        return 0.0
    centre = values[1:-1, 1:-1]
    lap = (
        -4.0 * centre
        + values[:-2, 1:-1]
        + values[2:, 1:-1]
        + values[1:-1, :-2]
        + values[1:-1, 2:]
    )
    return float(lap.var())


def assess_quality(gray: np.ndarray) -> dict:
    if gray.ndim != 2 or gray.size == 0:
        return {"ok": False, "issues": ["unreadable"], "blur_variance": 0.0}

    issues: list[str] = []
    height, width = gray.shape
    if min(height, width) < MIN_SIDE:
        issues.append("too_small")

    mean = float(gray.mean())
    std = float(gray.std())
    blur = laplacian_variance(gray)
    if mean < MIN_MEAN:
        issues.append("underexposed")
    if mean > MAX_MEAN:
        issues.append("overexposed")
    if std < MIN_STD:
        issues.append("low_contrast")
    if blur < BLUR_VARIANCE:
        issues.append("blurry")

    # A tiny file is already rejected; do not also call it blurry.
    if "too_small" in issues and "blurry" in issues:
        issues.remove("blurry")

    return {"ok": not issues, "issues": issues, "blur_variance": round(blur, 2)}
