from tests.conftest import add_doctor, auth_header, register, screening_body, tiny_png


def test_patient_path_hides_the_grade_until_a_doctor_decides(client, grader):
    add_doctor()
    patient = register(client)
    header = auth_header(patient["token"])

    opened = client.post("/cases", headers=header)
    assert opened.status_code == 200
    case_id = opened.json()["id"]
    assert opened.json()["next_step"] == "screening"

    screened = client.post(f"/cases/{case_id}/screening", headers=header, json=screening_body())
    assert screened.status_code == 200
    body = screened.json()
    assert body["screening"]["risk_level"] == "high"
    assert body["screening"]["recommendation"] == "xray_recommended"
    assert body["next_step"] == "chair"
    assert any(item["code"] == "crepitus" for item in body["screening"]["factors"])

    stood = client.post(f"/cases/{case_id}/chair-stand", headers=header, json={"repetitions": 8})
    assert stood.status_code == 200
    assert stood.json()["chair_stand"]["band"] == "below_average"
    assert stood.json()["chair_stand"]["source"] == "rikli_jones_1999"
    assert stood.json()["next_step"] == "upload"

    uploaded = client.post(
        f"/cases/{case_id}/images",
        headers=header,
        files={"file": ("knee.png", tiny_png(), "image/png")},
    )
    assert uploaded.status_code == 200
    image = uploaded.json()["images"][-1]
    assert "ai_grade" not in image
    assert "heatmap_url" not in image
    assert image["grading_status"] == "graded"
    assert grader.calls == 1
    assert uploaded.json()["care_plan"] is None
    assert uploaded.json()["next_step"] == "waiting"

    hidden = client.get(f"/cases/{case_id}/care-plan", headers=header)
    assert hidden.status_code == 404
    preview = client.get(f"/images/{image['id']}/heatmap", headers=header)
    assert preview.status_code == 404

    doctor = client.post(
        "/auth/login",
        json={"email": "doctor@kneesetu.demo", "password": "demo-kneesetu"},
    )
    assert doctor.status_code == 200
    doctor_header = auth_header(doctor.json()["token"])
    queue = client.get("/doctor/cases", headers=doctor_header)
    assert queue.status_code == 200
    assert queue.json()["cases"][0]["ai_grade"] == 2
    assert queue.json()["cases"][0]["demo_mode"] is True

    detail = client.get(f"/doctor/cases/{case_id}", headers=doctor_header).json()
    assert detail["images"][-1]["ai_grade"] == 2
    assert detail["images"][-1]["demo_mode"] is True
    assert "Demo mode" in detail["images"][-1]["disclaimer"]
    heat = client.get(detail["images"][-1]["heatmap_url"], headers=doctor_header)
    assert heat.status_code == 200
    assert heat.content.startswith(b"\x89PNG")

    preview_plan = client.get(f"/doctor/cases/{case_id}/plan-preview?grade=3", headers=doctor_header)
    assert preview_plan.status_code == 200
    assert preview_plan.json()["language"] == "en"
    assert "3" in preview_plan.json()["summary"]

    decision = client.post(
        f"/doctor/cases/{case_id}/decision",
        headers=doctor_header,
        json={
            "grade": 3,
            "notes": "A bit more joint-space loss than the demo number.",
            "decision": "approve",
            "weight_guidance": "Custom weight note for the test.",
        },
    )
    assert decision.status_code == 200
    decided = decision.json()
    assert decided["status"] == "approved"
    assert decided["review"]["corrected"] is True
    assert decided["corrections"][0]["ai_grade"] == 2
    assert decided["corrections"][0]["doctor_grade"] == 3
    actions = [item["action"] for item in decided["audit"]]
    assert "grade.corrected" in actions
    assert "review.approved" in actions
    assert "case.viewed" in actions
    assert decided["care_plan"]["weight_guidance"] == "Custom weight note for the test."
    assert decided["care_plan"]["doctor_note"].startswith("A bit more")

    plan = client.get(f"/cases/{case_id}/care-plan", headers=header)
    assert plan.status_code == 200
    assert plan.json()["doctor_grade"] == 3
    assert plan.json()["language"] == "en"
    assert "ai_grade" not in client.get(f"/cases/{case_id}", headers=header).json()["images"][-1]

    other = register(client, email="other@example.com", name="Other Person")
    leaked = client.get(f"/cases/{case_id}", headers=auth_header(other["token"]))
    assert leaked.status_code == 404
    leaked_file = client.get(f"/images/{image['id']}/preview", headers=auth_header(other["token"]))
    assert leaked_file.status_code == 404


def test_red_flags_skip_the_grader_and_a_dead_service_still_stores_the_file(client, grader):
    patient = register(client, email="urgent@example.com")
    header = auth_header(patient["token"])
    case_id = client.post("/cases", headers=header).json()["id"]
    urgent = client.post(
        f"/cases/{case_id}/screening",
        headers=header,
        json=screening_body(red_fever=True, red_injury=True),
    )
    assert urgent.json()["screening"]["recommendation"] == "urgent_referral"
    assert urgent.json()["status"] == "urgent"
    assert urgent.json()["next_step"] == "urgent"

    uploaded = client.post(
        f"/cases/{case_id}/images",
        headers=header,
        files={"file": ("knee.png", tiny_png(), "image/png")},
    )
    assert uploaded.status_code == 200
    assert grader.calls == 0
    assert uploaded.json()["images"][-1]["grading_status"] == "skipped_red_flag"
    assert uploaded.json()["status"] == "urgent"

    second = register(client, email="offline@example.com", language="hi")
    header = auth_header(second["token"])
    case_id = client.post("/cases", headers=header).json()["id"]
    client.post(f"/cases/{case_id}/screening", headers=header, json=screening_body(age=44, sex="male", weight_kg=70, height_cm=175))
    grader.fail = True
    offline = client.post(
        f"/cases/{case_id}/images",
        headers=header,
        files={"file": ("knee.jpg", tiny_png(), "image/jpeg")},
    )
    assert offline.status_code == 200
    assert offline.json()["images"][-1]["grading_status"] == "service_unavailable"
    assert "ai_grade" not in offline.json()["images"][-1]

    add_doctor()
    doctor = client.post(
        "/auth/login",
        json={"email": "doctor@kneesetu.demo", "password": "demo-kneesetu"},
    )
    doctor_header = auth_header(doctor.json()["token"])
    referred = client.post(
        f"/doctor/cases/{case_id}/decision",
        headers=doctor_header,
        json={
            "grade": 1,
            "notes": "See the clinic.",
            "decision": "refer",
            "summary": "THIS SHOULD NOT REPLACE THE REFERRAL",
        },
    )
    assert referred.status_code == 200
    assert referred.json()["status"] == "referred"
    assert referred.json()["care_plan"]["kind"] == "referral"
    assert referred.json()["care_plan"]["language"] == "hi"
    assert "THIS SHOULD NOT REPLACE" not in referred.json()["care_plan"]["summary"]
    assert referred.json()["care_plan"]["doctor_note"] == "See the clinic."
    assert referred.json()["corrections"] == []
    patient_view = client.get(f"/cases/{case_id}/care-plan", headers=header)
    assert patient_view.status_code == 200
    assert patient_view.json()["kind"] == "referral"
    assert "क्लिनिक" in patient_view.json()["title"] or patient_view.json()["language"] == "hi"


def test_auth_and_form_guards(client):
    bad = client.post("/auth/login", json={"email": "missing@example.com", "password": "demo-kneesetu"})
    assert bad.status_code == 401
    created = register(client)
    again = client.post(
        "/auth/register",
        json={"name": "Test Patient", "email": "patient@example.com", "password": "demo-kneesetu", "language": "en"},
    )
    assert again.status_code == 409
    header = auth_header(created["token"])
    case_id = client.post("/cases", headers=header).json()["id"]
    again_case = client.post("/cases", headers=header)
    assert again_case.json()["id"] == case_id

    refused = client.post(f"/cases/{case_id}/chair-stand", headers=header, json={"repetitions": 10})
    assert refused.status_code == 400
    no_consent = client.post(f"/cases/{case_id}/screening", headers=header, json=screening_body(consent=False))
    assert no_consent.status_code == 422
    odd = client.post(
        f"/cases/{case_id}/images",
        headers=header,
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert odd.status_code == 400

    doctor_only = client.get("/doctor/cases", headers=header)
    assert doctor_only.status_code == 403
    changed = client.patch("/auth/me", headers=header, json={"language": "ar"})
    assert changed.json()["language"] == "ar"
    assert changed.json()["role"] == "patient"
