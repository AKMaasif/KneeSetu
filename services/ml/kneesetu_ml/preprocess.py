"""Decode a JPG, PNG, or DICOM knee film into a windowed grayscale array.

DICOM pixels are scaled with RescaleSlope and RescaleIntercept when those
tags exist. MONOCHROME1 is inverted so bone is light, matching a plain film.
The displayed preview uses a 1st-to-99th percentile window. Nothing here
identifies a person; callers should already have dropped names they do not need.
"""

from __future__ import annotations

import io

import numpy as np
from PIL import Image

IMAGE_SIZE = 224


class UnreadableImage(Exception):
    pass


def decode_upload(content: bytes, filename: str = "") -> np.ndarray:
    name = filename.lower()
    if _looks_like_dicom(content, name):
        return _decode_dicom(content)
    return _decode_raster(content)


def _looks_like_dicom(content: bytes, filename: str) -> bool:
    if filename.endswith(".dcm") or filename.endswith(".dicom"):
        return True
    return len(content) > 132 and content[128:132] == b"DICM"


def _decode_raster(content: bytes) -> np.ndarray:
    try:
        with Image.open(io.BytesIO(content)) as image:
            gray = image.convert("L")
            return np.asarray(gray, dtype=np.uint8)
    except Exception as exc:  # Pillow raises several private types
        raise UnreadableImage("raster") from exc


def _decode_dicom(content: bytes) -> np.ndarray:
    try:
        import pydicom
        from pydicom.filebase import DicomBytesIO
    except ImportError as exc:  # pragma: no cover
        raise UnreadableImage("pydicom-missing") from exc

    try:
        dataset = pydicom.dcmread(DicomBytesIO(content))
        pixels = dataset.pixel_array.astype(np.float32)
    except Exception as exc:
        raise UnreadableImage("dicom") from exc

    if pixels.ndim == 3:
        pixels = pixels[0]
    slope = float(getattr(dataset, "RescaleSlope", 1) or 1)
    intercept = float(getattr(dataset, "RescaleIntercept", 0) or 0)
    pixels = pixels * slope + intercept
    photometric = str(getattr(dataset, "PhotometricInterpretation", "MONOCHROME2"))
    if photometric.upper() == "MONOCHROME1":
        pixels = pixels.max() - pixels
    return _window_to_uint8(pixels)


def _window_to_uint8(values: np.ndarray) -> np.ndarray:
    flat = values.astype(np.float32)
    low = float(np.percentile(flat, 1))
    high = float(np.percentile(flat, 99))
    if high <= low:
        high = low + 1.0
    scaled = np.clip((flat - low) / (high - low), 0.0, 1.0)
    return (scaled * 255.0).astype(np.uint8)


def to_model_tensor(gray: np.ndarray, image_size: int = IMAGE_SIZE):
    import torch

    preview = _resize(gray, image_size)
    array = preview.astype(np.float32) / 255.0
    array = (array - 0.5) / 0.5
    tensor = torch.from_numpy(array)[None, None, :, :]
    return tensor, preview


def _resize(gray: np.ndarray, image_size: int) -> np.ndarray:
    image = Image.fromarray(gray, mode="L")
    image = image.resize((image_size, image_size), Image.BILINEAR)
    return np.asarray(image, dtype=np.uint8)
