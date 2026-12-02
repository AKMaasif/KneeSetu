import os
import tempfile

os.environ["DATABASE_URL"] = "sqlite+pysqlite:///:memory:"
os.environ["SEED_DEMO"] = "false"
os.environ["JWT_SECRET"] = "test-secret"
os.environ["DATA_DIR"] = tempfile.mkdtemp(prefix="kneesetu-")
os.environ["ML_URL"] = "http://127.0.0.1:9"

import base64
import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.auth import hash_password, new_id
from app.db import Base, SessionLocal, engine
from app.main import app
from app.ml_client import GradingError, set_grader
from app.models import User


class FakeGrader:
    def __init__(self) -> None:
        self.calls = 0
        self.fail = False

    def grade_file(self, filename: str, content: bytes, content_type: str) -> dict:
        self.calls += 1
        if self.fail:
            raise GradingError("down")
        return {
            "demo_mode": True,
            "model_version": "demo-mock-test",
            "kl_grade": 2,
            "confidence": 0.41,
            "probabilities": [0.1, 0.15, 0.41, 0.2, 0.14],
            "low_confidence": True,
            "heatmap_kind": "demo_saliency",
            "quality_ok": True,
            "quality_issues": [],
            "preview_png_base64": _png(),
            "heatmap_png_base64": _png(),
            "disclaimer": "Demo mode. Not clinical.",
        }


def _png() -> str:
    buffer = io.BytesIO()
    Image.new("RGB", (8, 8), (120, 40, 40)).save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode("ascii")


@pytest.fixture()
def grader():
    fake = FakeGrader()
    set_grader(fake)
    return fake


@pytest.fixture()
def client(grader):
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as test_client:
        yield test_client
    Base.metadata.drop_all(bind=engine)


def auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def register(client: TestClient, **overrides) -> dict:
    body = {
        "name": "Test Patient",
        "email": "patient@example.com",
        "password": "demo-kneesetu",
        "language": "en",
    }
    body.update(overrides)
    response = client.post("/auth/register", json=body)
    assert response.status_code == 200, response.text
    return response.json()


def add_doctor(email: str = "doctor@kneesetu.demo", name: str = "Dr. Meera Fernando") -> None:
    db = SessionLocal()
    db.add(
        User(
            id=new_id(),
            email=email,
            name=name,
            password_hash=hash_password("demo-kneesetu"),
            role="doctor",
            language="en",
        )
    )
    db.commit()
    db.close()


def screening_body(**overrides) -> dict:
    body = {
        "consent": True,
        "age": 62,
        "sex": "female",
        "height_cm": 158,
        "weight_kg": 78,
        "pain_week": 3,
        "pain_walk": 2,
        "pain_stairs": 3,
        "pain_rising": 3,
        "stiffness_minutes": 15,
        "stiffness_after_rest": 2,
        "crepitus": True,
        "swelling": 1,
        "bony_tenderness": True,
        "difficulty_squat": 3,
        "difficulty_kneel": 3,
        "difficulty_walk": 2,
        "giving_way": False,
        "red_fever": False,
        "red_sudden_swelling": False,
        "red_injury": False,
        "red_night_pain": False,
        "red_cannot_bear_weight": False,
    }
    body.update(overrides)
    return body


def tiny_png() -> bytes:
    buffer = io.BytesIO()
    Image.new("L", (96, 96), 140).save(buffer, format="PNG")
    return buffer.getvalue()
