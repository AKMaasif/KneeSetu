"""Cross-entropy plus a penalty on the distance between expected and true grade."""

from __future__ import annotations

import torch
import torch.nn.functional as F


def kl_loss(
    logits: torch.Tensor,
    target: torch.Tensor,
    class_weights: torch.Tensor | None = None,
) -> torch.Tensor:
    ce = F.cross_entropy(logits, target, weight=class_weights)
    probs = torch.softmax(logits, dim=1)
    grades = torch.arange(logits.size(1), device=logits.device, dtype=probs.dtype)
    expected = (probs * grades).sum(dim=1)
    ordinal = F.mse_loss(expected, target.to(dtype=probs.dtype))
    return ce + 0.3 * ordinal
