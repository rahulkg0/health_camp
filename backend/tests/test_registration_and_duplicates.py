from tests.helpers import auth_headers, login_as


def test_qr_self_registration_pending_queue_and_duplicates(client):
    payload = {
        "student_id_code": "STU-2026-101",
        "full_name": "Test Student One",
        "age_years": 12,
        "sex": "female",
        "class_name": "7",
        "section": "A",
        "guardian_name": "Test Guardian One",
        "guardian_whatsapp": "+919876543210",
        "consent_given": True,
    }
    resp = client.post("/api/public/register", json=payload)
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["verification_status"] == "pending"
    assert data["reference_code"].startswith("PEND-")

    # Duplicate student_id_code must be rejected
    dup_resp = client.post("/api/public/register", json=payload)
    assert dup_resp.status_code == 409

    # Duplicate identity (different student_id_code, same name/class/section/whatsapp) must be rejected
    dup_id_payload = {**payload, "student_id_code": "STU-2026-999"}
    dup_id_resp = client.post("/api/public/register", json=dup_id_payload)
    assert dup_id_resp.status_code == 409

    admin_token = login_as(client, "admin", "Admin@2026!")
    students = client.get("/api/students", headers=auth_headers(admin_token)).json()
    target = [s for s in students if s["student_id_code"] == "STU-2026-101"][0]
    assert target["registration_number"] is None
    assert target["qr_token"] is None

    # Screening must be blocked while pending
    screen_resp = client.post(
        "/api/screenings",
        json={
            "student_id": target["id"],
            "height_cm": 145.0,
            "weight_kg": 38.0,
            "systolic_bp": 102,
            "diastolic_bp": 66,
            "spo2_percent": 99.0,
            "temperature_c": 36.7,
        },
        headers=auth_headers(admin_token),
    )
    assert screen_resp.status_code == 400

    # Approve registration -> generates registration_number and opaque qr_token
    verify_resp = client.post(
        f"/api/students/{target['id']}/verify",
        json={"approved": True, "whatsapp_verified": True},
        headers=auth_headers(admin_token),
    )
    assert verify_resp.status_code == 200, verify_resp.text
    approved = verify_resp.json()
    assert approved["verification_status"] == "approved"
    assert approved["registration_number"].startswith("HC-2026-")
    assert approved["qr_token"] is not None

    # QR PNG endpoint works for authenticated admin
    qr_png = client.get(f"/api/students/{target['id']}/qr-code", headers=auth_headers(admin_token))
    assert qr_png.status_code == 200
    assert qr_png.headers["content-type"] == "image/png"
