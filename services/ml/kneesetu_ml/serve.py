"""Inference HTTP service.

If WEIGHTS_PATH points at a checkpoint written by train.py, grades come from
KLNet and the overlay is Grad-CAM. Otherwise the service stays up in demo
mode and labels every grade as not clinical.
"""

from __future__ import annotations

import base64
import io
import os
from functools import lru_cache

import numpy as np
from fastapi import FastAPI, File, UploadFile
from fastapi.responses import JSONResponse
from PIL import Image

from kneesetu_ml.gradcam import colorize, compute_gradcam
from kneesetu_ml.mock import mock_grade
from kneesetu_ml.model import KLNet
from kneesetu_ml.preprocess import IMAGE_SIZE, UnreadableImage, decode_upload, to_model_tensor
from kneesetu_ml.quality import assess_quality

app = FastAPI(title="KneeSetu grading", version="0.1.0")

REAL_DISCLAIMER = (
    "Research model output. This is not a certified medical device. "
    "A doctor must confirm the grade before anyone acts on it."
)
LOW_CONFIDENCE = 0.55


def weights_path() -> str:
    return os.environ.get("WEIGHTS_PATH", "models/kl_grader.pt")


@lru_cache(maxsize=1)
def load_model():
    path = weights_path()
    if not os.path.isfile(path):
        return None
    import torch

    checkpoint = torch.load(path, map_location="cpu", weights_only=False)
    model = KLNet()
    model.load_state_dict(checkpoint["model_state"])
    model.eval()
    return model


@app.get("/health")
def health():
    loaded = load_model() is not None
    return {
        "status": "ok",
        "weights_loaded": loaded,
        "demo_mode": not loaded,
        "weights_path": weights_path(),
        "model": "KLNet-v1" if loaded else "demo-mock-0.1",
    }


@app.post("/v1/grade")
async def grade(file: UploadFile = File(...)):
    content = await file.read()
    if not content:
        return JSONResponse(status_code=400, content={"detail": "Empty file"})
    try:
        gray = decode_upload(content, file.filename or "")
    except UnreadableImage:
        return _payload(
            quality={"ok": False, "issues": ["unreadable"], "blur_variance": 0.0},
            grade=None,
            extra={"demo_mode": load_model() is None, "model_version": _version()},
        )

    quality = assess_quality(gray)
    preview = _png_b64(_resize_preview(gray))
    if not quality["ok"]:
        return _payload(
            quality=quality,
            grade=None,
            extra={
                "demo_mode": load_model() is None,
                "model_version": _version(),
                "preview_png_base64": preview,
                "disclaimer": "Image quality check failed. No grade was produced.",
            },
        )

    model = load_model()
    if model is None:
        demo = mock_grade(gray)
        heatmap = demo.pop("heatmap")
        return _payload(
            quality=quality,
            grade=demo,
            extra={
                "preview_png_base64": preview,
                "heatmap_png_base64": _png_b64(heatmap),
            },
        )

    return _from_model(model, gray, quality, preview)


def _from_model(model, gray: np.ndarray, quality: dict, preview: str):
    import torch

    tensor, _preview = to_model_tensor(gray, IMAGE_SIZE)
    with torch.no_grad():
        logits = model(tensor)
        probabilities = torch.softmax(logits, dim=1)[0]
    grade = int(torch.argmax(probabilities).item())
    confidence = float(probabilities[grade].item())
    probs = [float(item) for item in probabilities.tolist()]
    cam, _explained = compute_gradcam(model, tensor, target_class=grade)
    heatmap = colorize(_resize_cam(cam, gray.shape))
    body = {
        "demo_mode": False,
        "model_version": "KLNet-v1",
        "kl_grade": grade,
        "confidence": round(confidence, 4),
        "probabilities": [round(item, 4) for item in probs],
        "low_confidence": confidence < LOW_CONFIDENCE,
        "heatmap_kind": "grad_cam",
        "disclaimer": REAL_DISCLAIMER,
    }
    return _payload(
        quality=quality,
        grade=body,
        extra={"preview_png_base64": preview, "heatmap_png_base64": _png_b64(heatmap)},
    )


def _version() -> str:
    return "KLNet-v1" if load_model() is not None else "demo-mock-0.1"


def _payload(quality: dict, grade: dict | None, extra: dict):
    body = {
        "demo_mode": True,
        "model_version": "demo-mock-0.1",
        "kl_grade": None,
        "confidence": None,
        "probabilities": None,
        "low_confidence": True,
        "heatmap_kind": None,
        "heatmap_png_base64": None,
        "preview_png_base64": extra.get("preview_png_base64"),
        "quality_ok": quality["ok"],
        "quality_issues": quality["issues"],
        "blur_variance": quality.get("blur_variance"),
        "disclaimer": extra.get("disclaimer", ""),
    }
    if grade:
        body.update(grade)
    for key, value in extra.items():
        if key != "disclaimer":
            body[key] = value
    return body


def _resize_preview(gray: np.ndarray, limit: int = 640) -> np.ndarray:
    image = Image.fromarray(gray, mode="L")
    image.thumbnail((limit, limit))
    return np.asarray(image.convert("RGB"))


def _resize_cam(cam: np.ndarray, shape: tuple[int, int]) -> np.ndarray:
    image = Image.fromarray((np.clip(cam, 0, 1) * 255).astype(np.uint8), mode="L")
    image = image.resize((shape[1], shape[0]), Image.BILINEAR)
    return np.asarray(image, dtype=np.float32) / 255.0


def _png_b64(array: np.ndarray) -> str:
    if array.ndim == 2:
        image = Image.fromarray(array, mode="L")
    elif array.shape[2] == 4:
        image = Image.fromarray(array, mode="RGBA")
    else:
        image = Image.fromarray(array, mode="RGB")
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode("ascii")
