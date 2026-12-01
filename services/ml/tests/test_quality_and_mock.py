import io

import numpy as np
from PIL import Image, ImageDraw

from kneesetu_ml.mock import mock_grade
from kneesetu_ml.preprocess import decode_upload
from kneesetu_ml.quality import assess_quality


def test_flat_image_fails_the_quality_gate():
    result = assess_quality(np.full((128, 128), 180, dtype=np.uint8))
    assert result["ok"] is False
    assert "low_contrast" in result["issues"]
    assert "blurry" in result["issues"]


def test_tiny_image_is_rejected_without_a_blur_label():
    result = assess_quality(np.zeros((16, 16), dtype=np.uint8))
    assert result["ok"] is False
    assert "too_small" in result["issues"]
    assert "blurry" not in result["issues"]


def test_edged_film_passes():
    canvas = Image.new("L", (160, 160), 25)
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([30, 18, 78, 78], fill=210)
    draw.rectangle([82, 84, 140, 150], fill=170)
    draw.line([20, 80, 150, 82], fill=240, width=2)
    gray = np.asarray(canvas, dtype=np.uint8)
    noise = np.random.default_rng(1).integers(0, 12, gray.shape, dtype=np.uint8)
    gray = np.clip(gray.astype(np.int16) + noise, 0, 255).astype(np.uint8)
    result = assess_quality(gray)
    assert result["ok"] is True
    assert result["issues"] == []


def test_mock_grade_is_deterministic_capped_and_labelled():
    gray = np.zeros((96, 120), dtype=np.uint8)
    gray[30:70, 20:50] = 200
    gray[30:70, 70:110] = 140
    first = mock_grade(gray)
    second = mock_grade(gray)
    assert first["demo_mode"] is True
    assert first["heatmap_kind"] == "demo_saliency"
    assert first["kl_grade"] == second["kl_grade"]
    assert 0 <= first["kl_grade"] <= 4
    assert first["confidence"] <= 0.55
    assert first["low_confidence"] is True
    assert abs(sum(first["probabilities"]) - 1) < 1e-6
    assert "not" in first["disclaimer"].lower() or "Demo" in first["disclaimer"]
    assert first["heatmap"].shape == (96, 120, 4)


def test_png_and_dicom_decode_to_grayscale():
    buffer = io.BytesIO()
    Image.new("RGB", (80, 90), (20, 180, 40)).save(buffer, format="PNG")
    gray = decode_upload(buffer.getvalue(), "photo.png")
    assert gray.shape == (90, 80)
    assert gray.dtype == np.uint8

    dicom = _synthetic_dicom()
    decoded = decode_upload(dicom, "film.dcm")
    assert decoded.ndim == 2
    assert decoded.shape == (64, 48)
    assert decoded.std() > 0


def _synthetic_dicom() -> bytes:
    from pydicom.dataset import Dataset, FileDataset
    from pydicom.uid import ExplicitVRLittleEndian, generate_uid

    pixels = np.tile(np.linspace(0, 4000, 48, dtype=np.uint16), (64, 1))
    meta = Dataset()
    meta.MediaStorageSOPClassUID = "1.2.840.10008.5.1.4.1.1.1"
    meta.MediaStorageSOPInstanceUID = generate_uid()
    meta.TransferSyntaxUID = ExplicitVRLittleEndian
    dataset = FileDataset("demo.dcm", {}, file_meta=meta, preamble=b"\0" * 128)
    dataset.SOPClassUID = meta.MediaStorageSOPClassUID
    dataset.SOPInstanceUID = meta.MediaStorageSOPInstanceUID
    dataset.PatientName = "SYNTHETIC"
    dataset.Modality = "CR"
    dataset.Rows, dataset.Columns = pixels.shape
    dataset.BitsAllocated = 16
    dataset.BitsStored = 16
    dataset.HighBit = 15
    dataset.PixelRepresentation = 0
    dataset.SamplesPerPixel = 1
    dataset.PhotometricInterpretation = "MONOCHROME2"
    dataset.PixelData = pixels.tobytes()
    dataset.is_little_endian = True
    dataset.is_implicit_VR = False
    out = io.BytesIO()
    dataset.save_as(out)
    return out.getvalue()
