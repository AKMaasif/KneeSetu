"""Grad-CAM on KLNet.last_conv, plus a simple overlay colour map.

The colour map is drawn here so the service does not depend on OpenCV.
"""

from __future__ import annotations

import numpy as np
import torch


def compute_gradcam(model: torch.nn.Module, image: torch.Tensor, target_class: int | None = None):
    """Return a 0–1 map and the class it explains.

    `image` is a single example with shape (1, 1, H, W).
    """
    if image.ndim != 4 or image.size(0) != 1:
        raise ValueError("expected a batch of one grayscale image")

    model.eval()
    features: dict[str, torch.Tensor] = {}
    gradients: dict[str, torch.Tensor] = {}

    def save_features(_module, _inputs, output):
        features["value"] = output

    def save_gradients(_module, _grad_in, grad_out):
        gradients["value"] = grad_out[0]

    handle_f = model.last_conv.register_forward_hook(save_features)
    handle_b = model.last_conv.register_full_backward_hook(save_gradients)
    try:
        logits = model(image)
        if target_class is None:
            target_class = int(torch.argmax(logits, dim=1).item())
        score = logits[0, target_class]
        model.zero_grad(set_to_none=True)
        score.backward()
        activation = features["value"][0]
        gradient = gradients["value"][0]
        weights = gradient.mean(dim=(1, 2))
        cam = torch.relu((weights[:, None, None] * activation).sum(dim=0))
        cam = cam.detach()
        cam = cam - cam.min()
        peak = cam.max()
        if float(peak) > 0:
            cam = cam / peak
        return cam.cpu().numpy().astype(np.float32), target_class
    finally:
        handle_f.remove()
        handle_b.remove()


def colorize(cam: np.ndarray) -> np.ndarray:
    """Map a 0–1 heatmap to an RGBA image, teal where it is quiet and clay where it is strong."""
    cam = np.clip(cam.astype(np.float32), 0.0, 1.0)
    red = np.clip(14 + cam * 190, 0, 255)
    green = np.clip(107 - cam * 50, 0, 255)
    blue = np.clip(102 - cam * 60, 0, 255)
    alpha = np.clip(cam * 210, 0, 255)
    return np.dstack([red, green, blue, alpha]).astype(np.uint8)
