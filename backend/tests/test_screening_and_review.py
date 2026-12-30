from tests.helpers import auth_headers, login_as


def test_screening_bmi_and_auto_token_rbac(client):
    admin_token = login_as(client, "admin", "Admin@2026!")
    teacher_token = login_as(client, "teacher1", "Teacher@2026!")
    student_token = login_as(client, "student1", "Student@2026!")

    students = client.get("/api/students", headers=auth_headers(admin_token)).json()
    approved_student = [s for s in students if s["verification_status"] == "approved"][0]

    # Teacher and Student cannot record screening measurements for participants
    for tok in (teacher_token, student_token):
        forbidden = client.post(
            "/api/screenings",
            json={
                "student_id": approved_student["id"],
                "height_cm": 150.0,
                "weight_kg": 45.0,
                "systolic_bp": 105,
                "diastolic_bp": 68,
                "spo2_percent": 98.5,
                "temperature_c": 36.8,
            },
            headers=auth_headers(tok),
        )
        assert forbidden.status_code == 403

    # Admin / Student Organiser records measurements -> auto BMI, no clinical approval gate
    s_resp = client.post(
        "/api/screenings",
        json={
            "student_id": approved_student["id"],
            "height_cm": 150.0,
            "weight_kg": 45.0,
            "systolic_bp": 105,
            "diastolic_bp": 68,
            "spo2_percent": 98.5,
            "temperature_c": 36.8,
        },
        headers=auth_headers(admin_token),
    )
    assert s_resp.status_code == 201, s_resp.text
    screening = s_resp.json()
    assert screening["bmi"] == 20.0
    assert screening["review_status"] == "reviewed"

    # Report-Access QR token is automatically issued
    tokens = client.get("/api/report-tokens", headers=auth_headers(admin_token)).json()
    assert any(t["screening_id"] == screening["id"] and t["status"] == "active" for t in tokens)
