import io

import numpy as np
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from kneesetu_ml.serve import app


def _film_png() -> bytes:
    canvas = Image.new("L", (180, 160), 30)
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle([40, 10, 90, 78], radius=12, fill=215)
    draw.rounded_rectangle([48, 88, 100, 150], radius=10, fill=185)
    draw.line([18, 82, 160, 84], fill=245, width=3)
    buffer = io.BytesIO()
    canvas.save(buffer, format="PNG")
    return buffer.getvalue()


def test_health_reports_demo_mode_without_weights(monkeypatch, tmp_path):
    monkeypatch.setenv("WEIGHTS_PATH", str(tmp_path / "missing.pt"))
    from kneesetu_ml import serve

    serve.load_model.cache_clear()
    client = TestClient(app)
    body = client.get("/health").json()
    assert body["status"] == "ok"
    assert body["demo_mode"] is True
    assert body["weights_loaded"] is False


def test_grade_endpoint_labels_demo_and_rejects_a_bad_photo(monkeypatch, tmp_path):
    monkeypatch.setenv("WEIGHTS_PATH", str(tmp_path / "missing.pt"))
    from kneesetu_ml import serve

    serve.load_model.cache_clear()
    client = TestClient(app)

    good = client.post("/v1/grade", files={"file": ("knee.png", _film_png(), "image/png")})
    assert good.status_code == 200
    body = good.json()
    assert body["demo_mode"] is True
    assert body["quality_ok"] is True
    assert body["heatmap_kind"] == "demo_saliency"
    assert 0 <= body["kl_grade"] <= 4
    assert body["heatmap_png_base64"]
    assert "Demo mode" in body["disclaimer"]

    tiny = io.BytesIO()
    Image.new("L", (8, 8), 10).save(tiny, format="PNG")
    poor = client.post("/v1/grade", files={"file": ("tiny.png", tiny.getvalue(), "image/png")})
    assert poor.status_code == 200
    poor_body = poor.json()
    assert poor_body["quality_ok"] is False
    assert poor_body["kl_grade"] is None
    assert "too_small" in poor_body["quality_issues"]

    garbage = client.post("/v1/grade", files={"file": ("notes.txt", b"not-an-image", "text/plain")})
    assert garbage.status_code == 200
    assert garbage.json()["quality_issues"] == ["unreadable"]

    empty = client.post("/v1/grade", files={"file": ("empty.png", b"", "image/png")})
    assert empty.status_code == 400
