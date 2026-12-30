from tests.helpers import auth_headers, login_as


def test_pdf_generation_whatsapp_and_exports(client):
    admin_token = login_as(client, "admin", "Admin@2026!")

    students = client.get("/api/students", headers=auth_headers(admin_token)).json()
    approved_student = [s for s in students if s["verification_status"] == "approved"][0]

    # Record measurements
    sc = client.post(
        "/api/screenings",
        json={
            "student_id": approved_student["id"],
            "height_cm": 140.0,
            "weight_kg": 35.0,
            "systolic_bp": 100,
            "diastolic_bp": 65,
            "spo2_percent": 99.0,
            "temperature_c": 36.6,
        },
        headers=auth_headers(admin_token),
    ).json()

    # PDF generation works immediately without clinical approval gate
    rpt = client.post(f"/api/reports/generate/{sc['id']}", headers=auth_headers(admin_token))
    assert rpt.status_code == 201, rpt.text
    report_id = rpt.json()["id"]

    # Download PDF requires auth
    assert client.get(f"/api/reports/{report_id}/download").status_code == 401
    pdf_resp = client.get(f"/api/reports/{report_id}/download", headers=auth_headers(admin_token))
    assert pdf_resp.status_code == 200
    assert pdf_resp.content[:4] == b"%PDF"

    # Manual WhatsApp fallback returns wa.me link without public report URL
    wa_resp = client.post(
        "/api/whatsapp/send",
        json={"student_id": approved_student["id"], "report_id": report_id, "mode": "manual_fallback"},
        headers=auth_headers(admin_token),
    )
    assert wa_resp.status_code == 200, wa_resp.text
    assert wa_resp.json()["manual_share_url"].startswith("https://wa.me/")
    assert "/api/reports/" not in wa_resp.json()["manual_share_url"]

    # Withdraw consent -> WhatsApp send must be blocked
    client.patch(
        f"/api/students/{approved_student['id']}/consent",
        json={"consent_given": False, "consent_withdrawn": True, "consent_notes": "Parent withdrew consent"},
        headers=auth_headers(admin_token),
    )
    blocked_wa = client.post(
        "/api/whatsapp/send",
        json={"student_id": approved_student["id"], "report_id": report_id, "mode": "manual_fallback"},
        headers=auth_headers(admin_token),
    )
    assert blocked_wa.status_code == 400

    # Exports and class summary
    assert client.get("/api/reports/class-summary", headers=auth_headers(admin_token)).status_code == 200
    assert client.get("/api/reports/export/csv", headers=auth_headers(admin_token)).status_code == 200
    assert client.get("/api/reports/export/excel", headers=auth_headers(admin_token)).status_code == 200
