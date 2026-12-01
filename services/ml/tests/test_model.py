import numpy as np
import torch

from kneesetu_ml.data import KneeKLDataset, class_index, resolve_splits
from kneesetu_ml.gradcam import colorize, compute_gradcam
from kneesetu_ml.loss import kl_loss
from kneesetu_ml.model import KLNet


def test_class_folder_names():
    assert class_index("0") == 0
    assert class_index("3") == 3
    assert class_index("2Mild") == 2
    assert class_index("grade2") is None


def test_dataset_contract(tmp_path):
    root = tmp_path / "archive" / "knee"
    for grade in range(5):
        folder = root / "train" / str(grade)
        folder.mkdir(parents=True)
        from PIL import Image

        Image.new("L", (24, 24), color=40 + grade * 30).save(folder / "a.png")
    splits = resolve_splits(tmp_path / "archive")
    assert splits["train"] == root / "train"
    assert splits["val"] is None
    dataset = KneeKLDataset(splits["train"], image_size=32, augment=True, seed=1)
    assert len(dataset) == 5
    image, grade = dataset[0]
    assert tuple(image.shape) == (1, 32, 32)
    assert 0 <= grade <= 4
    assert dataset.class_counts() == [1, 1, 1, 1, 1]


def test_forward_gradcam_and_ordinal_loss():
    model = KLNet()
    images = torch.randn(4, 1, 32, 32)
    logits = model(images)
    assert logits.shape == (4, 5)

    target = torch.tensor([2, 2, 2, 2])
    perfect = torch.tensor(
        [
            [-8.0, -8.0, 8.0, -8.0, -8.0],
            [-8.0, -8.0, 8.0, -8.0, -8.0],
            [-8.0, -8.0, 8.0, -8.0, -8.0],
            [-8.0, -8.0, 8.0, -8.0, -8.0],
        ]
    )
    reversed_grades = torch.tensor(
        [
            [8.0, -8.0, -8.0, -8.0, -8.0],
            [8.0, -8.0, -8.0, -8.0, -8.0],
            [8.0, -8.0, -8.0, -8.0, -8.0],
            [8.0, -8.0, -8.0, -8.0, -8.0],
        ]
    )
    assert float(kl_loss(perfect, target)) < float(kl_loss(reversed_grades, target))

    single = images[:1].detach().requires_grad_(True)
    cam, explained = compute_gradcam(model, single)
    assert cam.shape[0] > 0 and cam.shape[1] > 0
    assert np.isfinite(cam).all()
    assert 0 <= explained <= 4
    overlay = colorize(cam)
    assert overlay.shape[2] == 4
