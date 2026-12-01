"""Small grayscale network for five Kellgren–Lawrence grades.

The head is a 5-way classifier. Training adds an ordinal penalty so that
predicting grade 3 for a grade 2 film is cheaper than predicting grade 0.
`last_conv` is the layer Grad-CAM reads.
"""

from __future__ import annotations

import torch
from torch import nn


class KLNet(nn.Module):
    def __init__(self) -> None:
        super().__init__()
        self.features = nn.Sequential(
            nn.Conv2d(1, 16, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2),
            nn.Conv2d(16, 32, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2),
            nn.Conv2d(32, 64, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2),
        )
        self.last_conv = nn.Conv2d(64, 64, kernel_size=3, padding=1)
        # Not inplace: Grad-CAM's backward hook cannot follow an in-place view.
        self.relu = nn.ReLU(inplace=False)
        self.pool = nn.AdaptiveAvgPool2d(1)
        self.classifier = nn.Linear(64, 5)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.features(x)
        x = self.relu(self.last_conv(x))
        x = self.pool(x)
        x = torch.flatten(x, 1)
        return self.classifier(x)
