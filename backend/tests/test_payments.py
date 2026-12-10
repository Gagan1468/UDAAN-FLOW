import hashlib
import hmac
import json

import httpx
from tests.test_auth_and_mfa import register_and_login_owner


async def test_upi_intent_and_unconfigured_gateway_guard(client):
    owner = await register_and_login_owner(
        client, "payowner1@udaan.in", "pay-inst1", "Pay Academy", phone="+919833300001"
    )
    await client.put(
        "/api/v1/autopay/institute-account",
        json={
            "settlement_upi_vpa": "payacademy@okaxis",
            "account_holder_name": "Pay Academy",
            "daily_fee_inr": 35.61,
            "autopay_enabled": True,
        },
        headers=owner["headers"],
    )

    intent = await client.get("/api/v1/payments/upi-intent", headers=owner["headers"])
    assert intent.status_code == 200
    assert "upi://pay?" in intent.json()["upi_uri"]
    assert "am=35.61" in intent.json()["upi_uri"]

    # Without Razorpay keys configured, server must return 503 (never fake an order)
    no_cfg = await client.post(
        "/api/v1/payments/orders",
        json={"amount_inr": 35.61, "payment_method": "UPI"},
        headers=owner["headers"],
    )
    assert no_cfg.status_code == 503
    assert no_cfg.json()["error"]["code"] == "PAYMENT_GATEWAY_NOT_CONFIGURED"


async def test_razorpay_order_hmac_verify_and_webhook(client, monkeypatch):
    from app.core.config import get_settings

    settings = get_settings()
    monkeypatch.setattr(settings, "razorpay_key_id", "rzp_test_key123")
    monkeypatch.setattr(settings, "razorpay_key_secret", "rzp_test_secret_xyz")
    monkeypatch.setattr(settings, "razorpay_webhook_secret", "rzp_wh_secret_abc")

    owner = await register_and_login_owner(
        client, "payowner2@udaan.in", "pay-inst2", "Pay Academy 2", phone="+919833300002"
    )

    orig_post = httpx.AsyncClient.post

    async def fake_post(self, url, **kwargs):
        if "api.razorpay.com" in str(url):
            return httpx.Response(
                200,
                json={"id": "order_RzpTest123", "amount": 3561, "currency": "INR"},
            )
        return await orig_post(self, url, **kwargs)

    monkeypatch.setattr(httpx.AsyncClient, "post", fake_post)

    order_res = await client.post(
        "/api/v1/payments/orders",
        json={"amount_inr": 35.61, "payment_method": "CARD"},
        headers=owner["headers"],
    )
    assert order_res.status_code == 201
    assert order_res.json()["order_id"] == "order_RzpTest123"
    assert order_res.json()["amount_paise"] == 3561

    # Invalid HMAC signature must fail
    bad_verify = await client.post(
        "/api/v1/payments/verify",
        json={
            "gateway_order_id": "order_RzpTest123",
            "gateway_payment_id": "pay_RzpTest999",
            "gateway_signature": "00000000000000000000000000000000",
        },
        headers=owner["headers"],
    )
    assert bad_verify.status_code == 400

    # Valid HMAC-SHA256 signature succeeds
    valid_sig = hmac.new(
        b"rzp_test_secret_xyz",
        b"order_RzpTest123|pay_RzpTest999",
        hashlib.sha256,
    ).hexdigest()
    ok_verify = await client.post(
        "/api/v1/payments/verify",
        json={
            "gateway_order_id": "order_RzpTest123",
            "gateway_payment_id": "pay_RzpTest999",
            "gateway_signature": valid_sig,
        },
        headers=owner["headers"],
    )
    assert ok_verify.status_code == 200
    assert ok_verify.json()["status"] == "CAPTURED"

    # Webhook verification
    wh_body = json.dumps(
        {
            "event": "payment.captured",
            "payload": {"payment": {"entity": {"id": "pay_RzpTest999", "order_id": "order_RzpTest123"}}},
        }
    ).encode("utf-8")
    wh_sig = hmac.new(b"rzp_wh_secret_abc", wh_body, hashlib.sha256).hexdigest()
    wh_res = await client.post(
        "/api/v1/payments/webhook",
        content=wh_body,
        headers={"X-Razorpay-Signature": wh_sig, "Content-Type": "application/json"},
    )
    assert wh_res.status_code == 200
    assert wh_res.json()["received"] is True
