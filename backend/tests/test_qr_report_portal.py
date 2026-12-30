from app.core.config import settings
from app.services.otp_service import rate_limiter
from tests.helpers import auth_headers, login_as


def test_qr_report_portal_lifecycle(client, monkeypatch):
    rate_limiter.reset()
    admin_token = login_as(client, "admin", "Admin@2026!")

    students = client.get("/api/students", headers=auth_headers(admin_token)).json()
    approved_student = [s for s in students if s["verification_status"] == "approved"][0]

    # Record screening -> automatically issues ReportAccessToken
    sc = client.post(
        "/api/screenings",
        json={
            "student_id": approved_student["id"],
            "height_cm": 142.0,
            "weight_kg": 36.0,
            "systolic_bp": 100,
            "diastolic_bp": 64,
            "spo2_percent": 99.0,
            "temperature_c": 36.6,
        },
        headers=auth_headers(admin_token),
    ).json()

    tokens = client.get("/api/report-tokens", headers=auth_headers(admin_token)).json()
    assert len(tokens) >= 1
    tok_item = tokens[0]
    assert tok_item["status"] == "active"
    raw_token = tok_item["report_access_url"].split("token=")[1]
    assert approved_student["full_name"] not in tok_item["report_access_url"]
    assert approved_student["guardian_whatsapp"] not in tok_item["report_access_url"]

    # QR PNG endpoint returns image/png
    qr_resp = client.get(f"/api/report-tokens/{tok_item['id']}/qr", headers=auth_headers(admin_token))
    assert qr_resp.status_code == 200
    assert qr_resp.headers["content-type"] == "image/png"

    # Portal info returns minimal branding only (no PII) and reports OTP_PROVIDER=none
    info = client.get(f"/api/parent-portal/info?token={raw_token}").json()
    assert info["valid"] is True
    assert info["otp_provider_configured"] is False
    assert "student_name" not in info

    # Without configured OTP provider, request-otp returns 503, while verify-direct works with phone + student_id_code
    no_prov = client.post(
        "/api/parent-portal/request-otp",
        json={"token": raw_token, "guardian_whatsapp": approved_student["guardian_whatsapp"]},
    )
    assert no_prov.status_code == 503

    bad_direct = client.post(
        "/api/parent-portal/verify-direct",
        json={"token": raw_token, "guardian_whatsapp": approved_student["guardian_whatsapp"], "student_id_code": "WRONG"},
    )
    assert bad_direct.status_code == 403

    ok_direct = client.post(
        "/api/parent-portal/verify-direct",
        json={
            "token": raw_token,
            "guardian_whatsapp": approved_student["guardian_whatsapp"],
            "student_id_code": approved_student["student_id_code"],
        },
    )
    assert ok_direct.status_code == 200
    assert client.get(f"/api/parent-portal/download?dl_token={ok_direct.json()['download_token']}").content[:4] == b"%PDF"

    # Simulate configured SMS webhook provider for verification flow test
    captured_otp = {}
    monkeypatch.setattr(settings, "OTP_PROVIDER", "webhook")
    monkeypatch.setattr(settings, "OTP_WEBHOOK_URL", "https://sms.example.local/send")

    def fake_send_otp(phone: str, otp_code: str, school_name: str) -> str:
        captured_otp["code"] = otp_code
        return "webhook"

    monkeypatch.setattr("app.api.routes.parent_portal.send_otp", fake_send_otp)

    # Wrong phone number rejected
    bad_phone = client.post(
        "/api/parent-portal/request-otp",
        json={"token": raw_token, "guardian_whatsapp": "+919999999999"},
    )
    assert bad_phone.status_code == 403

    # Registered guardian phone succeeds
    ok_req = client.post(
        "/api/parent-portal/request-otp",
        json={"token": raw_token, "guardian_whatsapp": approved_student["guardian_whatsapp"]},
    )
    assert ok_req.status_code == 200
    assert "code" in captured_otp

    # Wrong OTP fails
    bad_otp = client.post(
        "/api/parent-portal/verify-otp",
        json={"token": raw_token, "guardian_whatsapp": approved_student["guardian_whatsapp"], "otp_code": "000000"},
    )
    assert bad_otp.status_code == 401

    # Correct OTP succeeds and returns short-lived download_token
    ver = client.post(
        "/api/parent-portal/verify-otp",
        json={
            "token": raw_token,
            "guardian_whatsapp": approved_student["guardian_whatsapp"],
            "otp_code": captured_otp["code"],
        },
    )
    assert ver.status_code == 200, ver.text
    ver_data = ver.json()
    assert ver_data["student_name"] == approved_student["full_name"]
    assert ver_data["class_name"] == approved_student["class_name"]
    assert ver_data["section"] == approved_student["section"]

    # Unauthenticated download blocked
    assert client.get("/api/parent-portal/download?dl_token=invalidtokenstringvalue123456").status_code == 401

    # Valid short-lived download token streams PDF
    pdf = client.get(f"/api/parent-portal/download?dl_token={ver_data['download_token']}")
    assert pdf.status_code == 200
    assert pdf.content[:4] == b"%PDF"

    # Revoke token -> portal access blocked
    rev = client.post(f"/api/report-tokens/{tok_item['id']}/revoke", headers=auth_headers(admin_token))
    assert rev.status_code == 200
    assert client.get(f"/api/parent-portal/info?token={raw_token}").status_code == 403

    # Regenerate token -> new active token issued
    regen = client.post(
        f"/api/report-tokens/regenerate/{approved_student['id']}",
        headers=auth_headers(admin_token),
    )
    assert regen.status_code == 200
    new_token = regen.json()["report_access_url"].split("token=")[1]
    assert new_token != raw_token
    assert client.get(f"/api/parent-portal/info?token={new_token}").status_code == 200

    # Access monitoring events recorded
    events = client.get("/api/report-tokens/events", headers=auth_headers(admin_token)).json()
    event_types = {e["event_type"] for e in events}
    assert {"token_issued", "otp_requested", "otp_verified", "pdf_downloaded", "token_revoked", "token_regenerated"} <= event_types
