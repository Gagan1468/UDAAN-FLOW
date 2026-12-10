import pyotp
from tests.test_auth_and_mfa import register_and_login_owner


async def test_admin_appointment_lifecycle_and_revocation(client):
    owner = await register_and_login_owner(client, "owner_appt@udaan.in", "appt-inst")

    # 1. Owner creates admin appointment (even if they try to pass audit:read, server strips owner-only perms)
    appt_res = await client.post(
        "/api/v1/admin-appointments",
        json={
            "appointee_email": "admin1@udaan.in",
            "appointee_full_name": "Admin One",
            "temporary_password": "AdminPassword!123",
            "scoped_permissions": ["enquiry:read_all", "audit:read"],
        },
        headers=owner["headers"],
    )
    assert appt_res.status_code == 201
    appt = appt_res.json()
    assert "audit:read" not in appt["scoped_permissions"]
    appt_id = appt["id"]

    # 2. Appointee logs in and accepts appointment
    adm_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "admin1@udaan.in", "password": "AdminPassword!123", "client_type": "ANDROID"},
    )
    assert adm_login.status_code == 200
    adm_token = adm_login.json()["access_token"]
    adm_headers = {"Authorization": f"Bearer {adm_token}"}

    accept_res = await client.post(f"/api/v1/admin-appointments/{appt_id}/accept", headers=adm_headers)
    assert accept_res.status_code == 200
    assert accept_res.json()["status"] == "PENDING_OWNER_APPROVAL"

    # 3. Owner approves appointment
    approve_res = await client.post(f"/api/v1/admin-appointments/{appt_id}/approve", headers=owner["headers"])
    assert approve_res.status_code == 200
    assert approve_res.json()["status"] == "ACTIVE"

    # 4. Admin logs in again (now has ADMINISTRATOR role -> must set up MFA)
    adm_login2 = await client.post(
        "/api/v1/auth/login",
        json={"email": "admin1@udaan.in", "password": "AdminPassword!123", "client_type": "ANDROID"},
    )
    assert adm_login2.status_code == 200
    adm_token2 = adm_login2.json()["access_token"]
    adm_headers2 = {"Authorization": f"Bearer {adm_token2}"}
    setup = await client.post("/api/v1/auth/mfa/setup", headers=adm_headers2)
    code = pyotp.TOTP(setup.json()["secret"]).now()
    await client.post("/api/v1/auth/mfa/setup/confirm", json={"totp_code": code}, headers=adm_headers2)

    # Admin can read enquiries, but CANNOT read owner-only audit logs
    assert (await client.get("/api/v1/enquiries", headers=adm_headers2)).status_code == 200
    assert (await client.get("/api/v1/audit-logs", headers=adm_headers2)).status_code == 403

    # 5. Owner uploads valid PDF authorization doc & rejects invalid executable
    pdf_res = await client.post(
        f"/api/v1/admin-appointments/{appt_id}/documents",
        files={"file": ("auth_letter.pdf", b"%PDF-1.4\n%ValidPDF", "application/pdf")},
        headers=owner["headers"],
    )
    assert pdf_res.status_code == 201

    bad_res = await client.post(
        f"/api/v1/admin-appointments/{appt_id}/documents",
        files={"file": ("evil.pdf", b"MZ\x90\x00NotAPDF", "application/pdf")},
        headers=owner["headers"],
    )
    assert bad_res.status_code == 400

    # 6. Owner revokes appointment -> Admin's existing session is immediately invalidated
    rev_res = await client.post(f"/api/v1/admin-appointments/{appt_id}/revoke", headers=owner["headers"])
    assert rev_res.status_code == 200
    assert rev_res.json()["status"] == "REVOKED"

    stale_req = await client.get("/api/v1/enquiries", headers=adm_headers2)
    assert stale_req.status_code == 401
