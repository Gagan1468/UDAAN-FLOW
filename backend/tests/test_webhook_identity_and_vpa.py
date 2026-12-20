from sqlalchemy import select

from app.models.entities import User
from tests.test_auth_and_mfa import register_and_login_owner


async def _setup(client, email, slug, phone):
    owner = await register_and_login_owner(client, email, slug, f"{slug} Academy", phone=phone)
    await client.put(
        "/api/v1/autopay/institute-account",
        json={"settlement_upi_vpa": "inst@okicici", "account_holder_name": "Inst", "daily_fee_inr": 35.61},
        headers=owner["headers"],
    )
    key = await client.post(
        "/api/v1/autopay/connector-keys", json={"label": "cam"}, headers=owner["headers"]
    )
    return owner, {"X-Attendance-Key": key.json()["api_key"]}


async def _register_student(client, inst_id, email, name):
    res = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": name,
            "password": "StudentPassword!123",
            "account_type": "STUDENT",
            "institute_id": inst_id,
        },
    )
    assert res.status_code in (200, 201), res.text


async def test_duplicate_name_is_rejected_not_guessed(client):
    owner, key = await _setup(client, "dupowner@udaan.in", "dup-inst", "+919822200101")
    await _register_student(client, owner["institute_id"], "rahul1@udaan.in", "Rahul Sharma")
    await _register_student(client, owner["institute_id"], "rahul2@udaan.in", "Rahul Sharma")

    res = await client.post(
        "/api/v1/attendance/webhook",
        json={"student_name": "Rahul Sharma", "attendance_date": "2026-12-09"},
        headers=key,
    )
    assert res.status_code == 409
    assert res.json()["error"]["code"] == "AMBIGUOUS_STUDENT_NAME"


async def test_student_id_resolves_duplicate_names(client, db_session):
    owner, key = await _setup(client, "idowner@udaan.in", "id-inst", "+919822200102")
    await _register_student(client, owner["institute_id"], "amit1@udaan.in", "Amit Verma")
    await _register_student(client, owner["institute_id"], "amit2@udaan.in", "Amit Verma")
    user = (await db_session.execute(select(User).where(User.email == "amit2@udaan.in"))).scalar_one()

    res = await client.post(
        "/api/v1/attendance/webhook",
        json={"student_id": str(user.id), "attendance_date": "2026-12-09"},
        headers=key,
    )
    assert res.status_code == 201


async def test_student_id_from_other_institute_is_not_found(client, db_session):
    owner_a, key_a = await _setup(client, "ownera@udaan.in", "inst-a", "+919822200103")
    owner_b, _ = await _setup(client, "ownerb@udaan.in", "inst-b", "+919822200104")
    await _register_student(client, owner_b["institute_id"], "bstudent@udaan.in", "B Student")
    user = (await db_session.execute(select(User).where(User.email == "bstudent@udaan.in"))).scalar_one()

    res = await client.post(
        "/api/v1/attendance/webhook",
        json={"student_id": str(user.id), "attendance_date": "2026-12-09"},
        headers=key_a,
    )
    assert res.status_code == 404


async def test_webhook_requires_an_identifier(client):
    _, key = await _setup(client, "noidowner@udaan.in", "noid-inst", "+919822200105")
    res = await client.post(
        "/api/v1/attendance/webhook", json={"attendance_date": "2026-12-09"}, headers=key
    )
    assert res.status_code == 422


async def test_invalid_upi_vpa_rejected(client):
    owner = await register_and_login_owner(
        client, "vpaowner@udaan.in", "vpa-inst", "Vpa Academy", phone="+919822200106"
    )
    for bad in ["notavpa", "a b@bank", "@bank", "name@"]:
        res = await client.put(
            "/api/v1/autopay/institute-account",
            json={"settlement_upi_vpa": bad, "account_holder_name": "X Y", "daily_fee_inr": 35.61},
            headers=owner["headers"],
        )
        assert res.status_code == 422, bad
