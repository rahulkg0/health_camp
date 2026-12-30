from tests.helpers import auth_headers, login_as


def test_encrypted_backups_and_retention(client):
    admin_token = login_as(client, "admin", "Admin@2026!")

    # Create encrypted backup
    bk = client.post("/api/admin/backups", headers=auth_headers(admin_token))
    assert bk.status_code == 201, bk.text
    filename = bk.json()["filename"]
    assert filename.endswith(".enc")

    # Verify backup decrypts cleanly
    ver = client.get(f"/api/admin/backups/{filename}/verify-decrypt", headers=auth_headers(admin_token))
    assert ver.status_code == 200
    assert ver.json()["valid"] is True
    assert ver.json()["decrypted_bytes"] > 50

    # Run retention policy
    ret = client.post("/api/admin/retention/run", headers=auth_headers(admin_token))
    assert ret.status_code == 200
    assert "anonymized_count" in ret.json()

    # Analytics overview works
    an = client.get("/api/analytics/overview", headers=auth_headers(admin_token))
    assert an.status_code == 200
    assert an.json()["total_registrations"] >= 2
