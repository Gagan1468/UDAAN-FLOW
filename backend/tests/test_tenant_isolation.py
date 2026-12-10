from tests.test_auth_and_mfa import register_and_login_owner


async def test_cross_tenant_isolation(client):
    owner_a = await register_and_login_owner(client, "ownera@udaan.in", "inst-a", "Institute A", phone="+919876543211")
    owner_b = await register_and_login_owner(client, "ownerb@udaan.in", "inst-b", "Institute B", phone="+919876543212")

    # Owner A creates a course and an enquiry
    c_res = await client.post(
        "/api/v1/courses",
        json={"title": "JEE Advanced", "code": "JEE26", "duration_months": 12},
        headers=owner_a["headers"],
    )
    assert c_res.status_code == 201

    e_res = await client.post(
        "/api/v1/enquiries",
        json={
            "institute_id": owner_b["institute_id"],  # Attempt to spoof Institute B!
            "student_name": "Aarav Sharma",
            "contact_phone": "+919999888877",
            "source": "WEB_PORTAL",
        },
        headers=owner_a["headers"],
    )
    assert e_res.status_code == 201
    # Backend must ignore client-supplied institute_id and bind to Owner A's institute
    assert e_res.json()["institute_id"] == owner_a["institute_id"]
    enq_id = e_res.json()["id"]

    # Owner B cannot list or fetch Owner A's enquiry
    list_b = await client.get("/api/v1/enquiries", headers=owner_b["headers"])
    assert list_b.status_code == 200
    assert len(list_b.json()) == 0

    get_b = await client.get(f"/api/v1/enquiries/{enq_id}", headers=owner_b["headers"])
    assert get_b.status_code == 404


async def test_student_and_guardian_isolation(client):
    owner = await register_and_login_owner(client, "owner_iso@udaan.in", "iso-inst")
    inst_id = owner["institute_id"]

    # Register two students
    for idx in (1, 2):
        await client.post(
            "/api/v1/auth/register",
            json={
                "email": f"student{idx}@udaan.in",
                "full_name": f"Student {idx}",
                "password": "StudentPassword!123",
                "account_type": "STUDENT",
                "institute_id": inst_id,
            },
        )
    s1_tok = (
        await client.post(
            "/api/v1/auth/login",
            json={"email": "student1@udaan.in", "password": "StudentPassword!123", "client_type": "ANDROID"},
        )
    ).json()["access_token"]
    s2_tok = (
        await client.post(
            "/api/v1/auth/login",
            json={"email": "student2@udaan.in", "password": "StudentPassword!123", "client_type": "ANDROID"},
        )
    ).json()["access_token"]

    enq = await client.post(
        "/api/v1/enquiries",
        json={"student_name": "Student 1", "contact_phone": "+919111122222"},
        headers={"Authorization": f"Bearer {s1_tok}"},
    )
    assert enq.status_code == 201
    enq_id = enq.json()["id"]

    # Student 2 cannot access Student 1's enquiry
    s2_get = await client.get(f"/api/v1/enquiries/{enq_id}", headers={"Authorization": f"Bearer {s2_tok}"})
    assert s2_get.status_code == 403
