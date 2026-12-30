from tests.helpers import auth_headers, login_as


def test_login_and_rbac_enforcement(client):
    admin_token = login_as(client, "admin", "Admin@2026!")
    teacher_token = login_as(client, "teacher1", "Teacher@2026!")
    student_token = login_as(client, "student1", "Student@2026!")

    # Verify /api/auth/me returns exact canonical roles
    assert client.get("/api/auth/me", headers=auth_headers(admin_token)).json()["role"] == "admin"
    assert client.get("/api/auth/me", headers=auth_headers(teacher_token)).json()["role"] == "teacher"
    assert client.get("/api/auth/me", headers=auth_headers(student_token)).json()["role"] == "student"

    # Teacher and Student cannot access camp management or other participants' records
    for tok in (teacher_token, student_token):
        assert client.get("/api/students", headers=auth_headers(tok)).status_code == 403
        assert client.get("/api/admin/settings", headers=auth_headers(tok)).status_code == 403
        assert client.get("/api/audit", headers=auth_headers(tok)).status_code == 403
        assert client.get("/api/analytics/overview", headers=auth_headers(tok)).status_code == 403
        assert client.get("/api/reports/export/csv", headers=auth_headers(tok)).status_code == 403
        assert client.get("/api/report-tokens", headers=auth_headers(tok)).status_code == 403

    # Student and Teacher CAN access their own participant profile & screening
    s_prof = client.get("/api/my/profile", headers=auth_headers(student_token))
    assert s_prof.status_code == 200
    assert s_prof.json()["student_id_code"] == "DEMO-STU-001"
    assert len(client.get("/api/my/screening", headers=auth_headers(student_token)).json()) == 1
    assert client.get("/api/my/report/download", headers=auth_headers(student_token)).content[:4] == b"%PDF"

    t_prof = client.get("/api/my/profile", headers=auth_headers(teacher_token))
    assert t_prof.status_code == 200
    assert t_prof.json()["student_id_code"] == "DEMO-TCH-001"

    # Admin can access management endpoints
    assert client.get("/api/admin/users", headers=auth_headers(admin_token)).status_code == 200
    assert client.get("/api/students", headers=auth_headers(admin_token)).status_code == 200
