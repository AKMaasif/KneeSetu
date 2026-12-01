"""Folder dataset for public knee X-ray collections graded 0 to 4.

Expected layout, which matches the common Kaggle release
"Knee Osteoarthritis Dataset with Severity Grading":

    train/0/*.jpg
    train/1/*.jpg
    train/2/*.jpg
    train/3/*.jpg
    train/4/*.jpg
    val/0/*.jpg
    test/0/*.jpg

Class folders named like "0Normal" are accepted. A single wrapping directory
inside the unzipped archive is accepted too. Images are not loaded until an
item is read, and this module never downloads data.
"""

from __future__ import annotations

import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}


class DatasetLayoutError(FileNotFoundError):
    pass


def class_index(folder_name: str) -> int | None:
    name = folder_name.strip().lower()
    if name in list("01234"):
        return int(name)
    if name and name[0] in "01234" and not name[1:2].isdigit():
        return int(name[0])
    return None


def resolve_splits(root: Path) -> dict[str, Path | None]:
    root = Path(root)
    if not root.exists():
        raise DatasetLayoutError(f"Data path does not exist: {root}")
    bases = [root]
    if root.is_dir():
        bases.extend(path for path in sorted(root.iterdir()) if path.is_dir())
    for base in bases:
        train = _find_split(base, ("train", "training"))
        if train is None:
            continue
        val = _find_split(base, ("val", "valid", "validation"))
        test = _find_split(base, ("test", "testing"))
        return {"base": base, "train": train, "val": val, "test": test}
    raise DatasetLayoutError(
        "Could not find class folders train/0 through train/4. "
        "Unzip the Kaggle knee KL dataset and pass that directory. "
        "Do not commit the images."
    )


def _find_split(base: Path, names: tuple[str, ...]) -> Path | None:
    for name in names:
        candidate = base / name
        if _is_class_folder(candidate):
            return candidate
    if _is_class_folder(base) and "train" in names:
        return base
    return None


def _is_class_folder(path: Path) -> bool:
    if not path.is_dir():
        return False
    found = {class_index(child.name) for child in path.iterdir() if child.is_dir()}
    return {0, 1, 2, 3, 4}.issubset({item for item in found if item is not None})


class KneeKLDataset:
    def __init__(self, root: Path, image_size: int = 224, augment: bool = False, seed: int = 0):
        self.root = Path(root)
        self.image_size = image_size
        self.augment = augment
        self.rng = random.Random(seed)
        self.samples: list[tuple[Path, int]] = []
        for child in sorted(self.root.iterdir()):
            if not child.is_dir():
                continue
            grade = class_index(child.name)
            if grade is None:
                continue
            for path in sorted(child.rglob("*")):
                if path.suffix.lower() in IMAGE_SUFFIXES and path.is_file():
                    self.samples.append((path, grade))
        if not self.samples:
            raise DatasetLayoutError(f"No images under {self.root}")

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, index: int):
        import torch

        path, grade = self.samples[index]
        with Image.open(path) as image:
            gray = image.convert("L")
        if self.augment:
            gray = augment_phone_photo(gray, self.rng)
        gray = gray.resize((self.image_size, self.image_size), Image.BILINEAR)
        array = np.asarray(gray, dtype=np.float32) / 255.0
        array = (array - 0.5) / 0.5
        tensor = torch.from_numpy(array)[None, :, :]
        return tensor, grade

    def class_counts(self) -> list[int]:
        counts = [0, 0, 0, 0, 0]
        for _path, grade in self.samples:
            counts[grade] += 1
        return counts


def split_train_val(dataset: KneeKLDataset, val_fraction: float, seed: int) -> tuple[list[int], list[int]]:
    by_class: dict[int, list[int]] = {grade: [] for grade in range(5)}
    for index, (_path, grade) in enumerate(dataset.samples):
        by_class[grade].append(index)
    rng = random.Random(seed)
    train_ids: list[int] = []
    val_ids: list[int] = []
    for grade, indexes in by_class.items():
        rng.shuffle(indexes)
        holdout = max(1, int(round(len(indexes) * val_fraction))) if len(indexes) > 1 else 0
        val_ids.extend(indexes[:holdout])
        train_ids.extend(indexes[holdout:])
    if not train_ids:
        raise DatasetLayoutError("Not enough images to keep a training split")
    return train_ids, val_ids


def augment_phone_photo(image: Image.Image, rng: random.Random) -> Image.Image:
    """Imitate a photograph of a film: tilt, blur, uneven light, and a glare spot."""
    working = image
    angle = rng.uniform(-8.0, 8.0)
    working = working.rotate(angle, resample=Image.BILINEAR, fillcolor=0)
    working = _perspective_tilt(working, rng)
    if rng.random() < 0.7:
        working = working.filter(ImageFilter.GaussianBlur(radius=rng.uniform(0.4, 1.6)))
    enhancer = ImageEnhance.Brightness(working)
    working = enhancer.enhance(rng.uniform(0.75, 1.25))
    if rng.random() < 0.8:
        working = _add_glare(working, rng)
    return working


def _perspective_tilt(image: Image.Image, rng: random.Random) -> Image.Image:
    width, height = image.size
    jx = int(width * rng.uniform(0.0, 0.06))
    jy = int(height * rng.uniform(0.0, 0.06))
    # Source quad mapped onto the output rectangle: upper left, lower left,
    # lower right, upper right.
    quad = (
        jx,
        jy,
        jx,
        height - 1 - jy,
        width - 1 - jx,
        height - 1,
        width - 1,
        jy,
    )
    return image.transform(image.size, Image.QUAD, quad, Image.BILINEAR)


def _add_glare(image: Image.Image, rng: random.Random) -> Image.Image:
    width, height = image.size
    overlay = Image.new("L", image.size, 0)
    draw = ImageDraw.Draw(overlay)
    x0 = rng.randint(0, max(1, width // 2))
    y0 = rng.randint(0, max(1, height // 2))
    draw.ellipse(
        [x0, y0, min(width, x0 + width // 2), min(height, y0 + height // 3)],
        fill=rng.randint(50, 130),
    )
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=rng.randint(6, 16)))
    base = np.asarray(image, dtype=np.int16)
    extra = np.asarray(overlay, dtype=np.int16) // 2
    merged = np.clip(base + extra, 0, 255).astype(np.uint8)
    return Image.fromarray(merged, mode="L")
