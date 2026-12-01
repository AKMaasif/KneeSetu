"""Deterministic stand-in used when no trained weights are on disk.

The grade is a function of the picture, so two films do not always show the
same number, but the confidence is capped and the result is always marked
as a demo. The coloured map is a saliency sketch from edges in the middle
of the frame. It is not Grad-CAM and it is not a clinical heatmap.
"""

from __future__ import annotations

import hashlib

import numpy as np

from kneesetu_ml.gradcam import colorize

DEMO_VERSION = "demo-mock-0.1"
CONFIDENCE_CAP = 0.49
DISCLAIMER = (
    "Demo mode. No trained weights were loaded. "
    "This grade is not a Kellgren–Lawrence reading and must not be used for care."
)


def mock_grade(gray: np.ndarray) -> dict:
    energy = _central_edge_energy(gray)
    digest = hashlib.sha256(np.ascontiguousarray(gray).tobytes()).digest()
    mix = digest[0] / 255.0
    raw = max(0.0, min(0.999, energy * 0.65 + mix * 0.35))
    grade = min(4, int(raw * 5))

    weights = [np.exp(-abs(index - grade)) for index in range(5)]
    total = float(sum(weights))
    probabilities = [float(item / total) for item in weights]
    confidence = min(max(probabilities), CONFIDENCE_CAP)
    heatmap = colorize(_demo_saliency(gray))
    return {
        "demo_mode": True,
        "model_version": DEMO_VERSION,
        "kl_grade": grade,
        "confidence": confidence,
        "probabilities": probabilities,
        "low_confidence": True,
        "heatmap": heatmap,
        "heatmap_kind": "demo_saliency",
        "disclaimer": DISCLAIMER,
    }


def _central_edge_energy(gray: np.ndarray) -> float:
    height, width = gray.shape
    band = gray[height // 3 : 2 * height // 3, width // 4 : 3 * width // 4]
    if band.size < 4:
        band = gray
    values = band.astype(np.float32)
    horizontal = np.abs(np.diff(values, axis=1)).mean() if values.shape[1] > 1 else 0.0
    vertical = np.abs(np.diff(values, axis=0)).mean() if values.shape[0] > 1 else 0.0
    return float(min(1.0, (horizontal + vertical) / 40.0))


def _demo_saliency(gray: np.ndarray) -> np.ndarray:
    values = gray.astype(np.float32)
    height, width = values.shape
    horizontal = np.zeros_like(values)
    vertical = np.zeros_like(values)
    horizontal[:, 1:] = np.abs(np.diff(values, axis=1))
    vertical[1:, :] = np.abs(np.diff(values, axis=0))
    edges = horizontal + vertical
    yy = np.linspace(-1.0, 1.0, height, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, width, dtype=np.float32)[None, :]
    window = np.exp(-((yy / 0.45) ** 2 + (xx / 0.7) ** 2))
    saliency = edges * window
    peak = float(saliency.max())
    if peak <= 0:
        saliency = window
        peak = float(saliency.max())
    return (saliency / peak).astype(np.float32)
