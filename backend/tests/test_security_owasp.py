from tests.test_auth_and_mfa import register_and_login_owner


async def test_security_headers_and_sqli_safety(client):
    owner = await register_and_login_owner(client, "sec@udaan.in", "sec-inst", phone="+919800000001")

    res = await client.get(
        "/api/v1/enquiries",
        params={"search": "' OR '1'='1; DROP TABLE enquiries; --"},
        headers=owner["headers"],
    )
    assert res.status_code == 200
    assert res.json() == []
    assert res.headers.get("X-Content-Type-Options") == "nosniff"
    assert res.headers.get("X-Frame-Options") == "DENY"
    assert res.headers.get("Cache-Control") == "no-store"


async def test_guardian_link_verification_boundary(client):
    owner = await register_and_login_owner(client, "gowner@udaan.in", "g-inst", phone="+919800000002")
    inst_id = owner["institute_id"]

    # Register student and parent
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "child@udaan.in",
            "full_name": "Child Student",
            "password": "StudentPassword!123",
            "account_type": "STUDENT",
            "institute_id": inst_id,
        },
    )
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "parent@udaan.in",
            "full_name": "Parent Guardian",
            "password": "ParentPassword!123",
            "account_type": "PARENT_GUARDIAN",
            "institute_id": inst_id,
        },
    )

    child_tok = (
        await client.post(
            "/api/v1/auth/login",
            json={"email": "child@udaan.in", "password": "StudentPassword!123", "client_type": "ANDROID"},
        )
    ).json()["access_token"]
    parent_tok = (
        await client.post(
            "/api/v1/auth/login",
            json={"email": "parent@udaan.in", "password": "ParentPassword!123", "client_type": "ANDROID"},
        )
    ).json()["access_token"]

    # Student creates enquiry
    enq = await client.post(
        "/api/v1/enquiries",
        json={"student_name": "Child Student", "contact_phone": "+919111100000"},
        headers={"Authorization": f"Bearer {child_tok}"},
    )
    assert enq.status_code == 201
    enq_id = enq.json()["id"]

    # Parent requests link (PENDING)
    link_res = await client.post(
        "/api/v1/guardians/link",
        json={"student_email": "child@udaan.in", "relationship_type": "PARENT"},
        headers={"Authorization": f"Bearer {parent_tok}"},
    )
    assert link_res.status_code == 201
    link_id = link_res.json()["id"]

    # Before verification, parent CANNOT view child's enquiry
    denied = await client.get(f"/api/v1/enquiries/{enq_id}", headers={"Authorization": f"Bearer {parent_tok}"})
    assert denied.status_code == 403

    # Owner verifies guardian link -> now parent CAN view child's enquiry
    ver = await client.post(f"/api/v1/guardians/{link_id}/verify", headers=owner["headers"])
    assert ver.status_code == 200

    allowed = await client.get(f"/api/v1/enquiries/{enq_id}", headers={"Authorization": f"Bearer {parent_tok}"})
    assert allowed.status_code == 200


async def test_device_bola_protection(client):
    owner_a = await register_and_login_owner(client, "deva@udaan.in", "deva-inst", phone="+919800000003")
    owner_b = await register_and_login_owner(client, "devb@udaan.in", "devb-inst", phone="+919800000004")

    dev = await client.post(
        "/api/v1/devices/register",
        json={
            "device_registration_id": "uf-and-device-1234567890",
            "device_label": "Owner A Phone",
            "platform": "ANDROID",
        },
        headers=owner_a["headers"],
    )
    assert dev.status_code == 201
    dev_id = dev.json()["id"]

    # Owner B cannot revoke Owner A's device
    rev = await client.delete(f"/api/v1/devices/{dev_id}", headers=owner_b["headers"])
    assert rev.status_code == 403
