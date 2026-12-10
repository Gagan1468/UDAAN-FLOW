from tests.test_auth_and_mfa import register_and_login_owner


async def test_attendance_gated_daily_fee_autopay(client):
    owner = await register_and_login_owner(
        client, "feeowner@udaan.in", "fee-inst", "Fee Academy", phone="+919822200001"
    )
    inst_id = owner["institute_id"]

    # 1. Owner configures settlement account & ₹200/day fee
    acct = await client.put(
        "/api/v1/autopay/institute-account",
        json={
            "settlement_upi_vpa": "feeacademy@okicici",
            "account_holder_name": "Fee Academy Trust",
            "bank_ifsc": "ICIC0001234",
            "account_last4": "4321",
            "daily_fee_inr": 200,
            "autopay_enabled": True,
            "connected_attendance_app": "Udaan Attendance Verifier",
        },
        headers=owner["headers"],
    )
    assert acct.status_code == 200
    assert acct.json()["daily_fee_inr"] == 200

    # 2. Student registers, logs in, and links autopay mandate
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "feestudent@udaan.in",
            "full_name": "Rohan Kumar",
            "password": "StudentPassword!123",
            "account_type": "STUDENT",
            "institute_id": inst_id,
        },
    )
    st_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "feestudent@udaan.in", "password": "StudentPassword!123", "client_type": "ANDROID"},
    )
    st_id = st_login.json()["user_id"]
    st_headers = {"Authorization": f"Bearer {st_login.json()['access_token']}"}

    mandate = await client.put(
        "/api/v1/autopay/mandate",
        json={"payer_upi_vpa": "rohan@okhdfcbank", "max_daily_inr": 500, "consent_granted": True},
        headers=st_headers,
    )
    assert mandate.status_code == 200
    assert mandate.json()["status"] == "PENDING_VERIFICATION"

    confirmed = await client.post(
        "/api/v1/autopay/mandate/confirm-upi",
        json={"tx_ref": "UF-TEST-01", "upi_txn_id": "UPI123456", "approval_status": "SUCCESS"},
        headers=st_headers,
    )
    assert confirmed.status_code == 200
    assert confirmed.json()["status"] == "ACTIVE"

    # 3. Day 1: Connected attendance app verifies PRESENT -> ₹200 debited
    day1 = await client.post(
        "/api/v1/attendance/verify",
        json={
            "student_user_id": st_id,
            "attendance_date": "2026-12-08",
            "status": "PRESENT",
            "verified_by_app": "Udaan Attendance Verifier",
        },
        headers=owner["headers"],
    )
    assert day1.status_code == 201
    assert day1.json()["status"] == "DEBITED"
    assert day1.json()["amount_inr"] == 200
    assert day1.json()["settlement_ref"].startswith("SETL-")

    # 4. Idempotency: re-verifying same PRESENT date must NOT double-charge
    day1_dup = await client.post(
        "/api/v1/attendance/verify",
        json={
            "student_user_id": st_id,
            "attendance_date": "2026-12-08",
            "status": "PRESENT",
        },
        headers=owner["headers"],
    )
    assert day1_dup.json()["id"] == day1.json()["id"]

    # 5. Day 2: Connected attendance app verifies ABSENT -> ₹0 deducted
    day2 = await client.post(
        "/api/v1/attendance/verify",
        json={
            "student_user_id": st_id,
            "attendance_date": "2026-12-09",
            "status": "ABSENT",
            "verified_by_app": "Udaan Attendance Verifier",
        },
        headers=owner["headers"],
    )
    assert day2.status_code == 201
    assert day2.json()["status"] == "SKIPPED_ABSENT"
    assert day2.json()["amount_inr"] == 0

    # 6. Student ledger shows 1 present (₹200) and 1 absent skipped (₹0)
    ledger = await client.get("/api/v1/autopay/ledger", headers=st_headers)
    assert ledger.status_code == 200
    assert ledger.json()["total_debited_inr"] == 200
    assert ledger.json()["present_days"] == 1
    assert ledger.json()["absent_skipped_days"] == 1


async def test_decimal_35_61_and_owner_holiday_exclusion(client):
    owner = await register_and_login_owner(
        client, "holowner@udaan.in", "hol-inst", "Holiday Academy", phone="+919822200002"
    )
    inst_id = owner["institute_id"]

    await client.put(
        "/api/v1/autopay/institute-account",
        json={
            "settlement_upi_vpa": "holacademy@okicici",
            "account_holder_name": "Holiday Academy",
            "daily_fee_inr": 35.61,
            "autopay_enabled": True,
        },
        headers=owner["headers"],
    )

    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "holstudent@udaan.in",
            "full_name": "Gagan",
            "password": "StudentPassword!123",
            "account_type": "STUDENT",
            "institute_id": inst_id,
        },
    )
    st_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "holstudent@udaan.in", "password": "StudentPassword!123", "client_type": "ANDROID"},
    )
    st_id = st_login.json()["user_id"]
    st_headers = {"Authorization": f"Bearer {st_login.json()['access_token']}"}

    await client.put(
        "/api/v1/autopay/mandate",
        json={"payer_upi_vpa": "gagan@okaxis", "max_daily_inr": 100.0, "consent_granted": True},
        headers=st_headers,
    )
    await client.post(
        "/api/v1/autopay/mandate/confirm-upi",
        json={"tx_ref": "UF-TEST-02", "upi_txn_id": "UPI123457", "approval_status": "SUCCESS"},
        headers=st_headers,
    )

    # Propose holiday -> requires owner approval before excluding all students
    hol = await client.post(
        "/api/v1/autopay/holidays",
        json={"holiday_date": "2026-12-25", "title": "Christmas Holiday"},
        headers=owner["headers"],
    )
    assert hol.status_code == 201
    assert hol.json()["status"] == "PENDING_OWNER_APPROVAL"
    hol_id = hol.json()["id"]

    # Owner confirms "Exclude for all students"
    app_hol = await client.post(f"/api/v1/autopay/holidays/{hol_id}/approve", headers=owner["headers"])
    assert app_hol.status_code == 200
    assert app_hol.json()["exclude_for_all_students"] is True

    # Attendance on holiday date must auto-exclude fee (₹0.00, SKIPPED_HOLIDAY)
    hol_att = await client.post(
        "/api/v1/attendance/verify",
        json={"student_user_id": st_id, "attendance_date": "2026-12-25", "status": "PRESENT"},
        headers=owner["headers"],
    )
    assert hol_att.status_code == 201
    assert hol_att.json()["status"] == "SKIPPED_HOLIDAY"
    assert hol_att.json()["amount_inr"] == 0.0

    # Normal working day debits exact ₹35.61
    work_att = await client.post(
        "/api/v1/attendance/verify",
        json={"student_user_id": st_id, "attendance_date": "2026-12-26", "status": "PRESENT"},
        headers=owner["headers"],
    )
    assert work_att.status_code == 201
    assert work_att.json()["status"] == "DEBITED"
    assert work_att.json()["amount_inr"] == 35.61


async def test_face_attendance_folder_sync(client, tmp_path, monkeypatch):
    from app.core.config import get_settings

    owner = await register_and_login_owner(
        client, "faceowner@udaan.in", "face-inst", "Face Academy", phone="+919822200003"
    )
    inst_id = owner["institute_id"]

    await client.put(
        "/api/v1/autopay/institute-account",
        json={
            "settlement_upi_vpa": "face@okicici",
            "account_holder_name": "Face Academy",
            "daily_fee_inr": 35.61,
            "autopay_enabled": True,
        },
        headers=owner["headers"],
    )

    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "gagan.face@udaan.in",
            "full_name": "Gagan",
            "password": "StudentPassword!123",
            "account_type": "STUDENT",
            "institute_id": inst_id,
        },
    )
    st_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "gagan.face@udaan.in", "password": "StudentPassword!123", "client_type": "ANDROID"},
    )
    st_headers = {"Authorization": f"Bearer {st_login.json()['access_token']}"}
    await client.put(
        "/api/v1/autopay/mandate",
        json={"payer_upi_vpa": "gagan@okaxis", "max_daily_inr": 100.0, "consent_granted": True},
        headers=st_headers,
    )
    await client.post(
        "/api/v1/autopay/mandate/confirm-upi",
        json={"tx_ref": "UF-TEST-03", "upi_txn_id": "UPI123458", "approval_status": "SUCCESS"},
        headers=st_headers,
    )

    # Create sample face_attendance .txt file
    sample = tmp_path / "gagan_2026-12-09.txt"
    sample.write_text(
        "Name : gagan\nProfession : Student\nStatus : Late\nTime : 07:55 PM\nNotes : I am present\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(get_settings(), "face_attendance_dir", str(tmp_path))

    sync1 = await client.post("/api/v1/attendance/sync-face-logs", headers=owner["headers"])
    assert sync1.status_code == 200
    assert sync1.json()["synced_count"] == 1

    # Re-sync must not double-charge
    sync2 = await client.post("/api/v1/attendance/sync-face-logs", headers=owner["headers"])
    assert sync2.json()["synced_count"] == 0

    ledger = await client.get("/api/v1/autopay/ledger", headers=st_headers)
    assert ledger.json()["total_debited_inr"] == 35.61


async def test_cloud_webhook_and_key_revocation(client):
    owner = await register_and_login_owner(
        client, "cloudowner@udaan.in", "cloud-inst", "Cloud Academy", phone="+919822200004"
    )
    inst_id = owner["institute_id"]

    await client.put(
        "/api/v1/autopay/institute-account",
        json={
            "settlement_upi_vpa": "cloud@okicici",
            "account_holder_name": "Cloud Academy",
            "daily_fee_inr": 35.61,
            "autopay_enabled": True,
        },
        headers=owner["headers"],
    )

    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "cloud.gagan@udaan.in",
            "full_name": "Gagan",
            "password": "StudentPassword!123",
            "account_type": "STUDENT",
            "institute_id": inst_id,
        },
    )
    st_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "cloud.gagan@udaan.in", "password": "StudentPassword!123", "client_type": "ANDROID"},
    )
    st_headers = {"Authorization": f"Bearer {st_login.json()['access_token']}"}
    await client.put(
        "/api/v1/autopay/mandate",
        json={"payer_upi_vpa": "gagan@okaxis", "max_daily_inr": 100.0, "consent_granted": True},
        headers=st_headers,
    )
    await client.post(
        "/api/v1/autopay/mandate/confirm-upi",
        json={"tx_ref": "UF-TEST-04", "upi_txn_id": "UPI123459", "approval_status": "SUCCESS"},
        headers=st_headers,
    )

    # Owner generates Cloud Connector Key
    key_res = await client.post(
        "/api/v1/autopay/connector-keys",
        json={"label": "Cloud Gate Camera 1"},
        headers=owner["headers"],
    )
    assert key_res.status_code == 201
    api_key = key_res.json()["api_key"]
    key_id = key_res.json()["id"]

    # Cloud worker posts attendance via webhook
    wh = await client.post(
        "/api/v1/attendance/webhook",
        json={"student_name": "Gagan", "attendance_date": "2026-12-09", "status": "PRESENT"},
        headers={"X-Attendance-Key": api_key},
    )
    assert wh.status_code == 201
    assert wh.json()["status"] == "DEBITED"
    assert wh.json()["amount_inr"] == 35.61

    # Owner revokes key -> subsequent webhook call must fail with 401
    rev = await client.delete(f"/api/v1/autopay/connector-keys/{key_id}", headers=owner["headers"])
    assert rev.status_code == 200

    wh_revoked = await client.post(
        "/api/v1/attendance/webhook",
        json={"student_name": "Gagan", "attendance_date": "2026-12-10", "status": "PRESENT"},
        headers={"X-Attendance-Key": api_key},
    )
    assert wh_revoked.status_code == 401


async def test_geofence_wifi_and_home_absent_and_disputes(client):
    owner = await register_and_login_owner(
        client, "geoowner@udaan.in", "geo-inst", "Geo Academy", phone="+919822200005"
    )
    inst_id = owner["institute_id"]

    # Owner pins coaching coordinates (New Delhi) + Wi-Fi BSSID + 50m radius
    await client.put(
        "/api/v1/autopay/institute-account",
        json={
            "settlement_upi_vpa": "geo@okicici",
            "account_holder_name": "Geo Academy",
            "daily_fee_inr": 35.61,
            "autopay_enabled": True,
            "latitude": 28.6139,
            "longitude": 77.2090,
            "geofence_radius_meters": 50,
            "wifi_bssid": "aa:bb:cc:dd:ee:ff",
        },
        headers=owner["headers"],
    )

    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "geo.student@udaan.in",
            "full_name": "Gagan",
            "password": "StudentPassword!123",
            "account_type": "STUDENT",
            "institute_id": inst_id,
        },
    )
    st_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "geo.student@udaan.in", "password": "StudentPassword!123", "client_type": "ANDROID"},
    )
    st_headers = {"Authorization": f"Bearer {st_login.json()['access_token']}"}
    await client.put(
        "/api/v1/autopay/mandate",
        json={"payer_upi_vpa": "gagan@okaxis", "max_daily_inr": 100.0, "consent_granted": True},
        headers=st_headers,
    )

    # 0. Attendance must be blocked until UPI Autopay is confirmed in UPI app
    blocked_res = await client.post(
        "/api/v1/attendance/geofence-checkin",
        json={
            "attendance_date": "2026-12-09",
            "latitude": 28.6139,
            "longitude": 77.2090,
            "wifi_bssid": "aa:bb:cc:dd:ee:ff",
        },
        headers=st_headers,
    )
    assert blocked_res.status_code == 403
    assert blocked_res.json()["error"]["code"] == "AUTOPAY_VERIFICATION_REQUIRED"

    await client.post(
        "/api/v1/autopay/mandate/confirm-upi",
        json={"tx_ref": "UF-TEST-05", "upi_txn_id": "UPI123460", "approval_status": "SUCCESS"},
        headers=st_headers,
    )

    # 1. Mock GPS rejected
    mock_res = await client.post(
        "/api/v1/attendance/geofence-checkin",
        json={
            "attendance_date": "2026-12-09",
            "latitude": 28.6139,
            "longitude": 77.2090,
            "wifi_bssid": "aa:bb:cc:dd:ee:ff",
            "is_mock_location": True,
        },
        headers=st_headers,
    )
    assert mock_res.status_code == 403
    assert mock_res.json()["error"]["code"] == "MOCK_LOCATION_DETECTED"

    # 2. Outside 50m rejected
    far_res = await client.post(
        "/api/v1/attendance/geofence-checkin",
        json={
            "attendance_date": "2026-12-09",
            "latitude": 28.6200,
            "longitude": 77.2090,
            "wifi_bssid": "aa:bb:cc:dd:ee:ff",
        },
        headers=st_headers,
    )
    assert far_res.status_code == 403
    assert far_res.json()["error"]["code"] == "OUTSIDE_COACHING_GEOFENCE"

    # 3. Wrong Wi-Fi BSSID rejected
    bad_wifi = await client.post(
        "/api/v1/attendance/geofence-checkin",
        json={
            "attendance_date": "2026-12-09",
            "latitude": 28.6139,
            "longitude": 77.2090,
            "wifi_bssid": "11:22:33:44:55:66",
        },
        headers=st_headers,
    )
    assert bad_wifi.status_code == 403
    assert bad_wifi.json()["error"]["code"] == "WIFI_BSSID_MISMATCH"

    # 4. Inside 50m + matching Wi-Fi BSSID -> DEBITED ₹35.61
    ok_res = await client.post(
        "/api/v1/attendance/geofence-checkin",
        json={
            "attendance_date": "2026-12-09",
            "latitude": 28.6139,
            "longitude": 77.2090,
            "wifi_bssid": "AA:BB:CC:DD:EE:FF",
        },
        headers=st_headers,
    )
    assert ok_res.status_code == 201
    assert ok_res.json()["status"] == "DEBITED"
    assert ok_res.json()["amount_inr"] == 35.61

    # 5. Next day student declares "I'm at home / Absent" -> SKIPPED_ABSENT ₹0
    home_res = await client.post(
        "/api/v1/attendance/mark-home-absent",
        json={"attendance_date": "2026-12-10"},
        headers=st_headers,
    )
    assert home_res.status_code == 201
    assert home_res.json()["status"] == "SKIPPED_ABSENT"
    assert home_res.json()["amount_inr"] == 0.0

    # 6. Day 3: Wi-Fi down -> student submits dispute -> Owner approves -> DEBITED ₹35.61
    disp = await client.post(
        "/api/v1/attendance/disputes",
        json={"attendance_date": "2026-12-11", "reason": "At coaching, router was off"},
        headers=st_headers,
    )
    assert disp.status_code == 201
    disp_id = disp.json()["id"]

    res_disp = await client.post(
        f"/api/v1/attendance/disputes/{disp_id}/resolve",
        json={"decision": "APPROVE"},
        headers=owner["headers"],
    )
    assert res_disp.status_code == 200
    assert res_disp.json()["status"] == "APPROVED"
