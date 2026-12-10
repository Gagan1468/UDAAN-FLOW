import pyotp


async def register_and_login_owner(
    client,
    email: str,
    slug: str,
    inst_name: str = "Apex Coaching",
    phone: str = "+919876543210",
):
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "phone": phone,
            "full_name": "Owner User",
            "password": "StrongPassword!123",
            "account_type": "INSTITUTE_OWNER",
            "institute_name": inst_name,
            "institute_slug": slug,
            "institute_city": "Kota",
        },
    )
    assert reg.status_code == 201, reg.text
    inst_id = reg.json()["institute_id"]

    login = await client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": "StrongPassword!123",
            "client_type": "ANDROID",
        },
    )
    assert login.status_code == 200
    data = login.json()
    assert data["status"] == "MFA_SETUP_REQUIRED"
    token = data["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    setup = await client.post("/api/v1/auth/mfa/setup", headers=headers)
    assert setup.status_code == 200
    secret = setup.json()["secret"]
    code = pyotp.TOTP(secret).now()

    confirm = await client.post(
        "/api/v1/auth/mfa/setup/confirm",
        json={"totp_code": code},
        headers=headers,
    )
    assert confirm.status_code == 200
    return {"token": token, "headers": headers, "institute_id": inst_id, "mfa_secret": secret}


async def test_mfa_login_challenge_and_logout_all(client):
    owner = await register_and_login_owner(client, "owner1@udaan.in", "apex-kota")

    # Second login must require MFA challenge
    login2 = await client.post(
        "/api/v1/auth/login",
        json={"email": "owner1@udaan.in", "password": "StrongPassword!123", "client_type": "ANDROID"},
    )
    assert login2.status_code == 200
    assert login2.json()["status"] == "MFA_REQUIRED"
    challenge = login2.json()["challenge_token"]

    totp_code = pyotp.TOTP(owner["mfa_secret"]).now()
    mfa_res = await client.post(
        "/api/v1/auth/mfa/verify",
        json={"challenge_token": challenge, "totp_code": totp_code},
    )
    assert mfa_res.status_code == 200
    new_token = mfa_res.json()["access_token"]
    assert new_token

    # Logout all revokes both tokens
    lo = await client.post("/api/v1/auth/logout-all", headers={"Authorization": f"Bearer {new_token}"})
    assert lo.status_code == 200

    me = await client.get("/api/v1/auth/me", headers=owner["headers"])
    assert me.status_code == 401


async def test_brute_force_lockout(client):
    await register_and_login_owner(client, "locktest@udaan.in", "lock-inst")
    for _ in range(5):
        res = await client.post(
            "/api/v1/auth/login",
            json={"email": "locktest@udaan.in", "password": "WrongPassword!1", "client_type": "ANDROID"},
        )
        assert res.status_code in (401, 429)


async def test_ip_allowlist_and_mfa_recovery(client):
    owner = await register_and_login_owner(client, "ipowner@udaan.in", "ip-inst")
    upd = await client.patch(
        "/api/v1/institutes/me",
        json={"ip_allowlist_enabled": True, "ip_allowlist_cidrs": ["10.99.99.0/24"]},
        headers=owner["headers"],
    )
    assert upd.status_code == 200

    # Normal request from testclient IP is now blocked with IP_ALLOWLIST_BLOCKED
    blocked = await client.get("/api/v1/institutes/me", headers=owner["headers"])
    assert blocked.status_code == 403
    assert blocked.json()["error"]["code"] == "IP_ALLOWLIST_BLOCKED"

    # MFA-backed network recovery unblocks this session
    code = pyotp.TOTP(owner["mfa_secret"]).now()
    rec = await client.post(
        "/api/v1/auth/recovery/ip-verify",
        json={"totp_code": code},
        headers=owner["headers"],
    )
    assert rec.status_code == 200

    ok = await client.get("/api/v1/institutes/me", headers=owner["headers"])
    assert ok.status_code == 200


async def test_web_cookie_csrf_protection(client):
    owner = await register_and_login_owner(client, "webowner@udaan.in", "web-inst")
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "webowner@udaan.in", "password": "StrongPassword!123", "client_type": "WEB"},
    )
    assert login.status_code == 200
    challenge = login.json()["challenge_token"]
    mfa_res = await client.post(
        "/api/v1/auth/mfa/verify",
        json={"challenge_token": challenge, "totp_code": pyotp.TOTP(owner["mfa_secret"]).now()},
    )
    assert mfa_res.status_code == 200
    csrf_token = mfa_res.json()["csrf_token"]
    assert csrf_token

    # Cookie-based POST without X-CSRF-Token must fail with 403
    no_csrf = await client.post("/api/v1/auth/logout")
    assert no_csrf.status_code == 403
    assert no_csrf.json()["error"]["code"] == "CSRF_VALIDATION_FAILED"

    # Cookie-based POST with valid X-CSRF-Token succeeds
    ok_csrf = await client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf_token})
    assert ok_csrf.status_code == 200
