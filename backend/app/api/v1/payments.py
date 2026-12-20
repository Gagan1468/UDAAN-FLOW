import hashlib
import hmac
import json
import secrets
from urllib.parse import quote

import httpx
from fastapi import APIRouter, Depends, Header, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, get_auth_context, get_client_ip
from app.core.audit import write_audit_log
from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import AppError
from app.core.rbac import RoleCode
from app.models.entities import InstituteFeeAccount, PaymentTransaction, User
from app.schemas.domain import PaymentOrderCreate, PaymentVerifyRequest

router = APIRouter(prefix="/payments", tags=["Payments"])


@router.get("/methods")
async def get_payment_methods(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    settings = get_settings()
    razorpay_ready = bool(settings.razorpay_key_id and settings.razorpay_key_secret)
    fee_acct = None
    if ctx.institute_id:
        fee_acct = (
            await db.execute(
                select(InstituteFeeAccount).where(InstituteFeeAccount.institute_id == ctx.institute_id)
            )
        ).scalar_one_or_none()

    return {
        "gateway": "RAZORPAY",
        "razorpay_configured": razorpay_ready,
        "upi_intent_configured": bool(fee_acct and fee_acct.settlement_upi_vpa),
        "settlement_upi_vpa": fee_acct.settlement_upi_vpa if fee_acct else None,
        "daily_fee_inr": fee_acct.daily_fee_inr if fee_acct else 35.61,
        "supported_methods": [
            {"code": "UPI", "label": "UPI App (GPay / PhonePe / Paytm / BHIM)"},
            {"code": "UPI_AUTOPAY", "label": "UPI AutoPay Mandate (Razorpay)"},
            {"code": "CARD", "label": "Debit / Credit Card (Razorpay)"},
            {"code": "NETBANKING", "label": "NetBanking (Razorpay)"},
        ],
    }


@router.get("/upi-intent")
async def get_upi_intent_link(
    amount_inr: float | None = None,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    if ctx.institute_id is None:
        raise AppError(status_code=status.HTTP_400_BAD_REQUEST, code="NO_INSTITUTE", message="Institute membership required.")
    fee_acct = (
        await db.execute(select(InstituteFeeAccount).where(InstituteFeeAccount.institute_id == ctx.institute_id))
    ).scalar_one_or_none()
    if fee_acct is None or not fee_acct.settlement_upi_vpa:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="UPI_NOT_CONFIGURED", message="Institute owner has not configured a settlement UPI VPA.")

    charge = round(amount_inr if amount_inr is not None else float(fee_acct.daily_fee_inr), 2)
    tx_ref = f"UF{secrets.token_hex(6).upper()}"
    upi_uri = (
        f"upi://pay?pa={quote(fee_acct.settlement_upi_vpa)}"
        f"&pn={quote(fee_acct.account_holder_name)}"
        f"&tr={quote(tx_ref)}"
        f"&tn={quote('Udaan Flow Fee')}"
        f"&am={charge:.2f}"
        f"&cu=INR"
    )
    return {
        "upi_uri": upi_uri,
        "payee_vpa": fee_acct.settlement_upi_vpa,
        "payee_name": fee_acct.account_holder_name,
        "amount_inr": charge,
        "tx_ref": tx_ref,
        "payment_qr_data": fee_acct.payment_qr_data,
    }


@router.post("/orders", status_code=status.HTTP_201_CREATED)
async def create_razorpay_order(
    payload: PaymentOrderCreate,
    request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    if ctx.institute_id is None:
        raise AppError(status_code=status.HTTP_400_BAD_REQUEST, code="NO_INSTITUTE", message="Institute membership required.")

    settings = get_settings()
    if not settings.razorpay_key_id or not settings.razorpay_key_secret:
        raise AppError(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            code="PAYMENT_GATEWAY_NOT_CONFIGURED",
            message="Razorpay credentials (RAZORPAY_KEY_ID / RAZORPAY_KEY_SECRET) are not configured on the server.",
        )

    amount_paise = int(round(payload.amount_inr * 100))
    receipt = f"uf_{secrets.token_hex(8)}"

    async with httpx.AsyncClient(timeout=15.0) as client:
        rzp_res = await client.post(
            "https://api.razorpay.com/v1/orders",
            auth=(settings.razorpay_key_id, settings.razorpay_key_secret),
            json={
                "amount": amount_paise,
                "currency": "INR",
                "receipt": receipt,
                "notes": {
                    "institute_id": str(ctx.institute_id),
                    "student_user_id": str(ctx.user.id),
                    "purpose": payload.purpose,
                    "payment_method": payload.payment_method,
                },
            },
        )
    if rzp_res.status_code >= 400:
        raise AppError(
            status_code=status.HTTP_502_BAD_GATEWAY,
            code="RAZORPAY_ORDER_FAILED",
            message="Payment gateway rejected order creation.",
        )

    order_data = rzp_res.json()
    order_id = order_data["id"]

    tx = PaymentTransaction(
        institute_id=ctx.institute_id,
        student_user_id=ctx.user.id,
        payment_method=payload.payment_method,
        amount_paise=amount_paise,
        currency="INR",
        gateway="RAZORPAY",
        gateway_order_id=order_id,
        status="CREATED",
    )
    db.add(tx)
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="PAYMENT_ORDER_CREATED",
        resource_type="payment_transaction",
        resource_id=order_id,
        after_state={"amount_paise": amount_paise, "method": payload.payment_method},
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {
        "order_id": order_id,
        "amount_paise": amount_paise,
        "currency": "INR",
        "key_id": settings.razorpay_key_id,
        "payment_method": payload.payment_method,
    }


@router.post("/verify")
async def verify_razorpay_payment(
    payload: PaymentVerifyRequest,
    request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    settings = get_settings()
    if not settings.razorpay_key_secret:
        raise AppError(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            code="PAYMENT_GATEWAY_NOT_CONFIGURED",
            message="Razorpay secret is not configured.",
        )

    tx = (
        await db.execute(
            select(PaymentTransaction).where(
                PaymentTransaction.gateway_order_id == payload.gateway_order_id,
                PaymentTransaction.institute_id == ctx.institute_id,
                PaymentTransaction.student_user_id == ctx.user.id,
            )
        )
    ).scalar_one_or_none()
    if tx is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="ORDER_NOT_FOUND", message="Payment order not found.")

    msg = f"{payload.gateway_order_id}|{payload.gateway_payment_id}".encode("utf-8")
    expected_sig = hmac.new(
        settings.razorpay_key_secret.encode("utf-8"),
        msg,
        hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(expected_sig, payload.gateway_signature.strip()):
        tx.status = "FAILED"
        await db.commit()
        raise AppError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="INVALID_PAYMENT_SIGNATURE",
            message="Payment signature verification failed.",
        )

    tx.gateway_payment_id = payload.gateway_payment_id
    tx.status = "CAPTURED"
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="PAYMENT_CAPTURED",
        resource_type="payment_transaction",
        resource_id=tx.id,
        after_state={"order_id": tx.gateway_order_id, "payment_id": tx.gateway_payment_id},
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"verified": True, "status": "CAPTURED", "payment_id": tx.gateway_payment_id}


@router.post("/webhook")
async def razorpay_webhook(
    request: Request,
    x_razorpay_signature: str | None = Header(default=None, alias="X-Razorpay-Signature"),
    db: AsyncSession = Depends(get_db),
):
    settings = get_settings()
    if not settings.razorpay_webhook_secret:
        raise AppError(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            code="WEBHOOK_SECRET_NOT_CONFIGURED",
            message="RAZORPAY_WEBHOOK_SECRET is not configured.",
        )
    if not x_razorpay_signature:
        raise AppError(status_code=status.HTTP_401_UNAUTHORIZED, code="MISSING_SIGNATURE", message="Missing webhook signature.")

    raw_body = await request.body()
    expected = hmac.new(
        settings.razorpay_webhook_secret.encode("utf-8"),
        raw_body,
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(expected, x_razorpay_signature.strip()):
        raise AppError(status_code=status.HTTP_401_UNAUTHORIZED, code="INVALID_WEBHOOK_SIGNATURE", message="Invalid webhook signature.")

    event = json.loads(raw_body.decode("utf-8"))
    event_type = event.get("event", "")
    payment_entity = event.get("payload", {}).get("payment", {}).get("entity", {})
    order_id = payment_entity.get("order_id")
    payment_id = payment_entity.get("id")

    if order_id:
        tx = (
            await db.execute(select(PaymentTransaction).where(PaymentTransaction.gateway_order_id == order_id))
        ).scalar_one_or_none()
        if tx is not None:
            if event_type == "payment.captured":
                captured_amount = payment_entity.get("amount")
                if captured_amount is not None and int(captured_amount) != int(tx.amount_paise):
                    tx.status = "AMOUNT_MISMATCH"
                else:
                    tx.status = "CAPTURED"
                tx.gateway_payment_id = payment_id
            elif event_type == "payment.failed":
                tx.status = "FAILED"
                tx.gateway_payment_id = payment_id
            await db.commit()

    return {"received": True, "event": event_type}


@router.get("/transactions")
async def list_payment_transactions(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    if ctx.institute_id is None:
        return []
    stmt = (
        select(PaymentTransaction, User.full_name)
        .join(User, PaymentTransaction.student_user_id == User.id)
        .where(PaymentTransaction.institute_id == ctx.institute_id)
    )
    if ctx.role not in (RoleCode.INSTITUTE_OWNER, RoleCode.ADMINISTRATOR):
        stmt = stmt.where(PaymentTransaction.student_user_id == ctx.user.id)
    rows = (await db.execute(stmt.order_by(PaymentTransaction.created_at.desc()).limit(50))).all()
    return [
        {
            "id": str(tx.id),
            "student_name": full_name,
            "payment_method": tx.payment_method,
            "amount_inr": round(tx.amount_paise / 100.0, 2),
            "gateway": tx.gateway,
            "gateway_order_id": tx.gateway_order_id,
            "gateway_payment_id": tx.gateway_payment_id,
            "status": tx.status,
            "created_at": tx.created_at,
        }
        for tx, full_name in rows
    ]
