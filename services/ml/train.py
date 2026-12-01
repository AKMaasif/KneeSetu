"""Train KLNet on a public knee X-ray set graded Kellgren–Lawrence 0 to 4.

Dataset
-------
The loader expects the folder layout used by the Kaggle set
"Knee Osteoarthritis Dataset with Severity Grading":

    https://www.kaggle.com/datasets/shashwatwork/knee-osteoarthritis-dataset-with-severity

Another OAI-derived mirror is cited in the KneeSetu proposal:

    https://www.kaggle.com/datasets/tommyngx/kneeoa

Each archive has its own licence. Read that licence before you download.
OAI itself is not a Kaggle licence: access is through the NIMH Data Archive
and a data-use certification (https://nda.nih.gov/oai). MOST is requested
through the NIA Aging Research Biobank. Do not commit images or weight files.

Download example, after you have accepted the dataset terms and created a
Kaggle API token:

    kaggle datasets download -d shashwatwork/knee-osteoarthritis-dataset-with-severity -p data/raw
    unzip data/raw/*.zip -d data/knee-kl

Expected folders:

    data/knee-kl/train/0/*.jpg
    data/knee-kl/train/1/*.jpg
    ...
    data/knee-kl/train/4/*.jpg
    data/knee-kl/val/0/*.jpg
    data/knee-kl/test/0/*.jpg

If the archive has train and test but no val split, the script holds out
10 percent of train (stratified) unless you pass --val-from-train.

    python train.py --data data/knee-kl --epochs 15 --out models/kl_grader.pt

Phone-photo augmentations (tilt, blur, brightness, glare) are on by default
so a later photo of a film is less of a surprise than a clean DICOM crop.
The loss is cross-entropy plus an ordinal penalty: grade 3 sits nearer
grade 2 than grade 0.

The checkpoint is a local research file. It does not make KneeSetu a
medical device, and it should not be copied into git.
"""

from __future__ import annotations

import argparse
import random
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader, Subset

from kneesetu_ml.data import DatasetLayoutError, KneeKLDataset, resolve_splits, split_train_val
from kneesetu_ml.loss import kl_loss
from kneesetu_ml.model import KLNet


def main() -> None:
    parser = argparse.ArgumentParser(description="Train a Kellgren–Lawrence grader")
    parser.add_argument("--data", required=True, help="Path to the unzipped KL dataset")
    parser.add_argument("--epochs", type=int, default=12)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--image-size", type=int, default=224)
    parser.add_argument("--num-workers", type=int, default=2)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--val-from-train", type=float, default=0.1)
    parser.add_argument("--out", default="models/kl_grader.pt")
    parser.add_argument("--no-augment", action="store_true")
    args = parser.parse_args()

    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)

    try:
        splits = resolve_splits(Path(args.data))
    except DatasetLayoutError as exc:
        raise SystemExit(str(exc)) from exc

    train_root = splits["train"]
    assert train_root is not None
    full_train = KneeKLDataset(
        train_root,
        image_size=args.image_size,
        augment=not args.no_augment,
        seed=args.seed,
    )
    if splits["val"] is not None:
        train_ds = full_train
        val_ds = KneeKLDataset(splits["val"], image_size=args.image_size, augment=False)
        train_loader = DataLoader(
            train_ds,
            batch_size=args.batch_size,
            shuffle=True,
            num_workers=args.num_workers,
        )
        val_loader = DataLoader(val_ds, batch_size=args.batch_size, shuffle=False, num_workers=args.num_workers)
        counts = train_ds.class_counts()
    else:
        train_ids, val_ids = split_train_val(full_train, args.val_from_train, args.seed)
        train_loader = DataLoader(
            Subset(full_train, train_ids),
            batch_size=args.batch_size,
            shuffle=True,
            num_workers=args.num_workers,
        )
        plain = KneeKLDataset(train_root, image_size=args.image_size, augment=False, seed=args.seed)
        val_loader = DataLoader(
            Subset(plain, val_ids),
            batch_size=args.batch_size,
            shuffle=False,
            num_workers=args.num_workers,
        )
        counts = [0, 0, 0, 0, 0]
        for index in train_ids:
            counts[full_train.samples[index][1]] += 1

    weights = _class_weights(counts)
    model = KLNet()
    optimizer = torch.optim.Adam(model.parameters(), lr=args.lr)
    best_state = None
    best_accuracy = -1.0

    for epoch in range(1, args.epochs + 1):
        model.train()
        running = 0.0
        seen = 0
        for images, targets in train_loader:
            targets = targets.to(dtype=torch.long)
            optimizer.zero_grad(set_to_none=True)
            logits = model(images)
            loss = kl_loss(logits, targets, class_weights=weights)
            loss.backward()
            optimizer.step()
            running += float(loss.detach()) * images.size(0)
            seen += images.size(0)
        accuracy = _accuracy(model, val_loader)
        print(f"epoch {epoch} train_loss {running / max(seen, 1):.4f} val_acc {accuracy:.3f}")
        if accuracy >= best_accuracy:
            best_accuracy = accuracy
            best_state = {key: value.detach().cpu().clone() for key, value in model.state_dict().items()}

    if best_state is None:
        raise SystemExit("Training produced no checkpoint")

    destination = Path(args.out)
    destination.parent.mkdir(parents=True, exist_ok=True)
    torch.save(
        {
            "model_state": best_state,
            "architecture": "KLNet-v1",
            "classes": [0, 1, 2, 3, 4],
            "image_size": args.image_size,
            "val_accuracy": best_accuracy,
            "class_counts": counts,
            "trained_at": datetime.now(timezone.utc).isoformat(),
            "note": "Research weights for KneeSetu. Not a medical device. Do not commit this file.",
        },
        destination,
    )
    print(f"saved {destination} val_acc {best_accuracy:.3f}")


def _class_weights(counts: list[int]) -> torch.Tensor:
    total = sum(counts)
    weights = []
    for count in counts:
        if count <= 0:
            weights.append(1.0)
        else:
            weights.append(total / (len(counts) * count))
    return torch.tensor(weights, dtype=torch.float32)


@torch.no_grad()
def _accuracy(model: KLNet, loader: DataLoader) -> float:
    model.eval()
    correct = 0
    seen = 0
    for images, targets in loader:
        targets = targets.to(dtype=torch.long)
        pred = model(images).argmax(dim=1)
        correct += int((pred == targets).sum().item())
        seen += images.size(0)
    return correct / seen if seen else 0.0


if __name__ == "__main__":
    main()
