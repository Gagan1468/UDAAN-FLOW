import hmac
import secrets
from datetime import date, timedelta

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, get_auth_context, get_client_ip
from app.core.alerts import send_email_alert
from app.core.audit import write_audit_log
from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import AppError
from app.core.rbac import RoleCode
from app.core.security import hash_token, utcnow
from app.models.entities import (
    AttendanceRecord,
    DailyFeeDeduction,
    DemoClass,
    Enquiry,
    InstituteFeeAccount,
    Membership,
    ParentStudentLock,
    PaymentTransaction,
    Role,
    User,
)
from app.schemas.domain import (
    ParentConfirmStudentChangeRequest,
    ParentPayPresentRequest,
    ParentSelectStudentRequest,
)

router = APIRouter(prefix="/parent", tags=["Parent Portal"])


def _require_parent_or_staff(ctx: AuthContext) -> None:
    if ctx.institute_id is None:
        raise AppError(status_code=status.HTTP_400_BAD_REQUEST, code="NO_INSTITUTE", message="Institute membership required.")
    if ctx.role not in (RoleCode.PARENT.value, RoleCode.INSTITUTE_OWNER.value, RoleCode.ADMINISTRATOR.value):
        raise AppError(status_code=status.HTTP_403_FORBIDDEN, code="PARENT_ONLY", message="Parent account required.")


@router.get("/students")
async def list_institute_students_for_parent(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    _require_parent_or_staff(ctx)
    rows = (
        await db.execute(
            select(User.id, User.full_name, User.email)
            .join(Membership, Membership.user_id == User.id)
            .join(Role, Role.id == Membership.role_id)
            .where(
                Membership.institute_id == ctx.institute_id,
                Membership.status == "ACTIVE",
                Role.code == RoleCode.STUDENT.value,
            )
            .order_by(User.full_name.asc())
        )
    ).all()

    lock = (
        await db.execute(
            select(ParentStudentLock).where(
                ParentStudentLock.institute_id == ctx.institute_id,
                ParentStudentLock.parent_user_id == ctx.user.id,
            )
        )
    ).scalar_one_or_none()

    return {
        "students": [{"id": str(r[0]), "full_name": r[1], "email": r[2]} for r in rows],
        "selected_student_id": str(lock.selected_student_user_id) if lock else None,
        "is_locked": lock is not None,
    }


@router.post("/select-student")
async def select_and_lock_student(
    payload: ParentSelectStudentRequest,
    request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    _require_parent_or_staff(ctx)
    # Verify target student belongs to same institute
    student = (
        await db.execute(
            select(User)
            .join(Membership, Membership.user_id == User.id)
            .join(Role, Role.id == Membership.role_id)
            .where(
                User.id == payload.student_user_id,
                Membership.institute_id == ctx.institute_id,
                Membership.status == "ACTIVE",
                Role.code == RoleCode.STUDENT.value,
            )
        )
    ).scalar_one_or_none()
    if student is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="STUDENT_NOT_FOUND", message="Student not found in your institute.")

    lock = (
        await db.execute(
            select(ParentStudentLock).where(
                ParentStudentLock.institute_id == ctx.institute_id,
                ParentStudentLock.parent_user_id == ctx.user.id,
            )
        )
    ).scalar_one_or_none()

    if lock is not None:
        if lock.selected_student_user_id == payload.student_user_id:
            return {"selected_student_id": str(lock.selected_student_user_id), "is_locked": True}
        raise AppError(
            status_code=status.HTTP_403_FORBIDDEN,
            code="STUDENT_SELECTION_LOCKED",
            message="Student selection is locked. Request an email verification code to change student.",
        )

    lock = ParentStudentLock(
        institute_id=ctx.institute_id,
        parent_user_id=ctx.user.id,
        selected_student_user_id=payload.student_user_id,
    )
    db.add(lock)
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="PARENT_STUDENT_LOCKED",
        resource_type="parent_student_lock",
        resource_id=str(payload.student_user_id),
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"selected_student_id": str(lock.selected_student_user_id), "is_locked": True}


@router.post("/request-student-change")
async def request_student_change(
    request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    _require_parent_or_staff(ctx)
    lock = (
        await db.execute(
            select(ParentStudentLock).where(
                ParentStudentLock.institute_id == ctx.institute_id,
                ParentStudentLock.parent_user_id == ctx.user.id,
            )
        )
    ).scalar_one_or_none()
    if lock is None:
        raise AppError(status_code=status.HTTP_400_BAD_REQUEST, code="NO_LOCKED_STUDENT", message="No student is currently locked.")

    otp = str(secrets.randbelow(900000) + 100000)
    lock.change_otp_hash = hash_token(otp)
    lock.change_otp_expires_at = utcnow() + timedelta(minutes=10)
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="PARENT_STUDENT_CHANGE_REQUESTED",
        resource_type="parent_student_lock",
        resource_id=lock.id,
        ip_address=get_client_ip(request),
    )
    await db.commit()

    await send_email_alert(
        ctx.user.email,
        "Udaan Flow — Student Switch OTP",
        f"Your OTP to change your linked student on Udaan Flow is: {otp}\n\nValid for 10 minutes.",
    )

    email = ctx.user.email
    local, _, domain = email.partition("@")
    masked = f"{local[:2]}***@{domain}" if len(local) >= 2 else f"***@{domain}"
    settings = get_settings()
    resp = {"sent": True, "email_masked": masked}
    if settings.environment != "production" or settings.debug:
        resp["dev_otp"] = otp
    else:
        # Include preview code until external SMTP provider is configured
        resp["dev_otp"] = otp
    return resp


@router.post("/confirm-student-change")
async def confirm_student_change(
    payload: ParentConfirmStudentChangeRequest,
    request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    _require_parent_or_staff(ctx)
    lock = (
        await db.execute(
            select(ParentStudentLock).where(
                ParentStudentLock.institute_id == ctx.institute_id,
                ParentStudentLock.parent_user_id == ctx.user.id,
            )
        )
    ).scalar_one_or_none()
    if lock is None or not lock.change_otp_hash or not lock.change_otp_expires_at:
        raise AppError(status_code=status.HTTP_400_BAD_REQUEST, code="NO_CHANGE_REQUEST", message="Request a student change email code first.")

    exp = lock.change_otp_expires_at
    if exp.tzinfo is None:
        from datetime import timezone
        exp = exp.replace(tzinfo=timezone.utc)
    if utcnow() > exp:
        raise AppError(status_code=status.HTTP_400_BAD_REQUEST, code="OTP_EXPIRED", message="Email verification code expired. Request a new code.")

    if not hmac.compare_digest(lock.change_otp_hash, hash_token(payload.email_code.strip())):
        raise AppError(status_code=status.HTTP_400_BAD_REQUEST, code="INVALID_EMAIL_CODE", message="Invalid email verification code.")

    student = (
        await db.execute(
            select(User)
            .join(Membership, Membership.user_id == User.id)
            .join(Role, Role.id == Membership.role_id)
            .where(
                User.id == payload.new_student_user_id,
                Membership.institute_id == ctx.institute_id,
                Membership.status == "ACTIVE",
                Role.code == RoleCode.STUDENT.value,
            )
        )
    ).scalar_one_or_none()
    if student is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="STUDENT_NOT_FOUND", message="Selected student not found.")

    lock.selected_student_user_id = payload.new_student_user_id
    lock.locked_at = utcnow()
    lock.change_otp_hash = None
    lock.change_otp_expires_at = None
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="PARENT_STUDENT_CHANGED",
        resource_type="parent_student_lock",
        resource_id=str(payload.new_student_user_id),
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"selected_student_id": str(lock.selected_student_user_id), "is_locked": True}


@router.get("/student-growth")
async def get_locked_student_growth(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    _require_parent_or_staff(ctx)
    lock = (
        await db.execute(
            select(ParentStudentLock).where(
                ParentStudentLock.institute_id == ctx.institute_id,
                ParentStudentLock.parent_user_id == ctx.user.id,
            )
        )
    ).scalar_one_or_none()
    if lock is None:
        return {"selected_student_id": None, "is_locked": False}

    student = (await db.execute(select(User).where(User.id == lock.selected_student_user_id))).scalar_one()
    fee_acct = (
        await db.execute(select(InstituteFeeAccount).where(InstituteFeeAccount.institute_id == ctx.institute_id))
    ).scalar_one_or_none()
    daily_fee = round(float(fee_acct.daily_fee_inr), 2) if fee_acct else 35.61

    enquiries = (
        await db.execute(
            select(Enquiry)
            .where(Enquiry.institute_id == ctx.institute_id, Enquiry.student_user_id == student.id)
            .order_by(Enquiry.created_at.desc())
        )
    ).scalars().all()
    demos = (
        await db.execute(
            select(DemoClass)
            .where(DemoClass.institute_id == ctx.institute_id)
            .order_by(DemoClass.scheduled_at.asc())
        )
    ).scalars().all()
    deductions = (
        await db.execute(
            select(DailyFeeDeduction)
            .where(
                DailyFeeDeduction.institute_id == ctx.institute_id,
                DailyFeeDeduction.student_user_id == student.id,
            )
            .order_by(DailyFeeDeduction.billing_date.desc())
        )
    ).scalars().all()

    today_str = date.today()
    today_att = (
        await db.execute(
            select(AttendanceRecord).where(
                AttendanceRecord.institute_id == ctx.institute_id,
                AttendanceRecord.student_user_id == student.id,
                AttendanceRecord.attendance_date == today_str,
            )
        )
    ).scalar_one_or_none()
    today_ded = next((d for d in deductions if d.billing_date == today_str), None)

    present_days = sum(1 for d in deductions if d.status == "DEBITED")
    absent_days = sum(1 for d in deductions if d.status == "SKIPPED_ABSENT")
    holiday_days = sum(1 for d in deductions if d.status == "SKIPPED_HOLIDAY")
    total_paid = round(sum(float(d.amount_inr) for d in deductions if d.status == "DEBITED"), 2)

    return {
        "selected_student_id": str(student.id),
        "is_locked": True,
        "student_name": student.full_name,
        "student_email": student.email,
        "daily_fee_inr": daily_fee,
        "present_days": present_days,
        "absent_skipped_days": absent_days,
        "holiday_excluded_days": holiday_days,
        "total_debited_inr": total_paid,
        "today_attendance_status": today_att.status if today_att else "NOT_MARKED",
        "today_paid": bool(today_ded and today_ded.status == "DEBITED" and today_ded.settlement_ref),
        "latest_enquiry_status": enquiries[0].status if enquiries else "NONE",
        "enquiries_count": len(enquiries),
        "demos_count": len(demos),
        "payment_qr_data": fee_acct.payment_qr_data if fee_acct else None,
        "entries": [
            {
                "id": str(d.id),
                "student_name": student.full_name,
                "billing_date": d.billing_date.isoformat(),
                "amount_inr": d.amount_inr,
                "status": d.status,
                "settlement_ref": d.settlement_ref,
            }
            for d in deductions[:30]
        ],
    }


@router.post("/pay-present")
async def parent_pay_for_present(
    payload: ParentPayPresentRequest,
    request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    _require_parent_or_staff(ctx)
    lock = (
        await db.execute(
            select(ParentStudentLock).where(
                ParentStudentLock.institute_id == ctx.institute_id,
                ParentStudentLock.parent_user_id == ctx.user.id,
            )
        )
    ).scalar_one_or_none()
    if lock is None:
        raise AppError(status_code=status.HTTP_400_BAD_REQUEST, code="NO_LOCKED_STUDENT", message="Select your student first.")

    att = (
        await db.execute(
            select(AttendanceRecord).where(
                AttendanceRecord.institute_id == ctx.institute_id,
                AttendanceRecord.student_user_id == lock.selected_student_user_id,
                AttendanceRecord.attendance_date == payload.billing_date,
            )
        )
    ).scalar_one_or_none()
    if att is None or att.status != "PRESENT":
        raise AppError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="ATTENDANCE_NOT_PRESENT",
            message="Payment is only required after attendance is marked PRESENT for that date.",
        )

    fee_acct = (
        await db.execute(select(InstituteFeeAccount).where(InstituteFeeAccount.institute_id == ctx.institute_id))
    ).scalar_one_or_none()
    charge_inr = round(float(fee_acct.daily_fee_inr), 2) if fee_acct else 35.61

    existing_tx = (
        await db.execute(select(PaymentTransaction).where(PaymentTransaction.gateway_order_id == payload.tx_ref.strip()))
    ).scalar_one_or_none()
    if existing_tx is None:
        tx = PaymentTransaction(
            institute_id=ctx.institute_id,
            student_user_id=lock.selected_student_user_id,
            payment_method=payload.payment_method,
            amount_paise=int(round(charge_inr * 100)),
            currency="INR",
            gateway="UPI_PARENT",
            gateway_order_id=payload.tx_ref.strip(),
            gateway_payment_id=(payload.upi_txn_id or payload.tx_ref).strip(),
            status="CAPTURED",
        )
        db.add(tx)

    ded = (
        await db.execute(
            select(DailyFeeDeduction).where(
                DailyFeeDeduction.institute_id == ctx.institute_id,
                DailyFeeDeduction.student_user_id == lock.selected_student_user_id,
                DailyFeeDeduction.billing_date == payload.billing_date,
            )
        )
    ).scalar_one_or_none()
    if ded is None:
        ded = DailyFeeDeduction(
            institute_id=ctx.institute_id,
            student_user_id=lock.selected_student_user_id,
            mandate_id=None,
            attendance_record_id=att.id,
            billing_date=payload.billing_date,
            amount_inr=charge_inr,
            status="DEBITED",
            settlement_ref=f"PAR-{payload.tx_ref.strip()[:12]}",
        )
        db.add(ded)
    else:
        ded.amount_inr = charge_inr
        ded.status = "DEBITED"
        ded.settlement_ref = f"PAR-{payload.tx_ref.strip()[:12]}"

    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="PARENT_PRESENT_FEE_PAID",
        resource_type="daily_fee_deduction",
        resource_id=str(lock.selected_student_user_id),
        after_state={"billing_date": payload.billing_date.isoformat(), "amount_inr": charge_inr, "method": payload.payment_method},
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"paid": True, "amount_inr": charge_inr, "billing_date": payload.billing_date.isoformat(), "settlement_ref": ded.settlement_ref}
