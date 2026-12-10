from tests.test_auth_and_mfa import register_and_login_owner


async def test_enquiry_workflow_idempotency_and_mass_assignment(client):
    owner = await register_and_login_owner(client, "flow@udaan.in", "flow-inst")

    # Mass assignment attempt (extra field 'status': 'ADMITTED') must be rejected
    mass_res = await client.post(
        "/api/v1/enquiries",
        json={"student_name": "Test", "contact_phone": "+919876543210", "status": "ADMITTED"},
        headers=owner["headers"],
    )
    assert mass_res.status_code == 422

    # Idempotency-Key prevents duplicate enquiry creation
    idem_headers = {**owner["headers"], "Idempotency-Key": "sub-12345"}
    e1 = await client.post(
        "/api/v1/enquiries",
        json={"student_name": "Priya Verma", "contact_phone": "+919811122233"},
        headers=idem_headers,
    )
    e2 = await client.post(
        "/api/v1/enquiries",
        json={"student_name": "Priya Verma", "contact_phone": "+919811122233"},
        headers=idem_headers,
    )
    assert e1.status_code == 201
    assert e2.status_code == 201
    assert e1.json()["id"] == e2.json()["id"]
    enq_id = e1.json()["id"]

    # Invite staff and assign enquiry
    staff = await client.post(
        "/api/v1/staff/invite",
        json={"email": "staff1@udaan.in", "full_name": "Staff One", "temporary_password": "StaffPassword!123"},
        headers=owner["headers"],
    )
    assert staff.status_code == 201
    staff_id = staff.json()["user_id"]

    assign = await client.post(
        f"/api/v1/enquiries/{enq_id}/assign",
        json={"staff_user_id": staff_id},
        headers=owner["headers"],
    )
    assert assign.status_code == 200
    assert assign.json()["status"] == "ASSIGNED"

    # Staff logs in and records follow-up + schedules demo
    st_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "staff1@udaan.in", "password": "StaffPassword!123", "client_type": "ANDROID"},
    )
    st_headers = {"Authorization": f"Bearer {st_login.json()['access_token']}"}

    fu = await client.post(
        "/api/v1/follow-ups",
        json={"enquiry_id": enq_id, "channel": "PHONE", "summary": "Spoke with parent", "outcome": "INTERESTED"},
        headers=st_headers,
    )
    assert fu.status_code == 201

    demo = await client.post(
        "/api/v1/demo-classes",
        json={"enquiry_id": enq_id, "title": "Physics Demo", "scheduled_at": "2026-12-15T10:00:00Z", "mode": "OFFLINE"},
        headers=st_headers,
    )
    assert demo.status_code == 201

    # Owner finalizes admission
    adm = await client.post("/api/v1/admissions", json={"enquiry_id": enq_id}, headers=owner["headers"])
    assert adm.status_code == 201
    assert adm.json()["admission_number"].startswith("UF-")

    # Audit logs recorded the workflow
    audits = await client.get("/api/v1/audit-logs", headers=owner["headers"])
    assert audits.status_code == 200
    actions = {a["action"] for a in audits.json()}
    assert {"ENQUIRY_CREATED", "ENQUIRY_ASSIGNED", "FOLLOW_UP_CREATED", "DEMO_CLASS_SCHEDULED", "ADMISSION_APPROVED"}.issubset(actions)
