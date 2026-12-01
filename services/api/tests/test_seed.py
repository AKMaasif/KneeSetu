from app.db import SessionLocal
from app.seed import seed

from tests.conftest import auth_header


def test_seed_stories_cover_three_languages(client):
    db = SessionLocal()
    seed(db)
    db.close()

    doctor = client.post(
        "/auth/login",
        json={"email": "doctor@kneesetu.demo", "password": "demo-kneesetu"},
    )
    assert doctor.status_code == 200
    header = auth_header(doctor.json()["token"])
    queue = client.get("/doctor/cases", headers=header).json()["cases"]
    languages = {item["patient"]["language"] for item in queue}
    assert languages == {"en", "hi", "ar"}
    assert any(item["status"] == "urgent" or item["status"] == "awaiting_review" for item in queue)

    layla = client.post(
        "/auth/login",
        json={"email": "layla@kneesetu.demo", "password": "demo-kneesetu"},
    )
    layla_header = auth_header(layla.json()["token"])
    current = client.get("/cases/current", headers=layla_header)
    assert current.status_code == 200
    body = current.json()
    assert body["patient"]["language"] == "ar"
    assert body["status"] == "approved"
    assert body["next_step"] == "plan"
    assert "ai_grade" not in body["images"][-1]
    plan = client.get(f"/cases/{body['id']}/care-plan", headers=layla_header)
    assert plan.status_code == 200
    assert plan.json()["language"] == "ar"
    assert plan.json()["doctor_grade"] == 2
    assert plan.json()["prayer"]

    detail = client.get(f"/doctor/cases/{body['id']}", headers=header).json()
    assert detail["images"][-1]["demo_mode"] is True
    assert detail["images"][-1]["ai_grade"] == 3
    assert detail["corrections"][0]["doctor_grade"] == 2
    assert detail["review"]["grade"] == 2
