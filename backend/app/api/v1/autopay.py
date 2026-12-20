import math
import re
import secrets
import uuid
from datetime import date
from pathlib import Path

from fastapi import APIRouter, Depends, Header, Request, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from pydantic import BaseModel, Field

from app.api.deps import AuthContext, get_auth_context, get_client_ip, require_owner, require_permissions
from app.core.alerts import notify_student_and_guardians
from app.core.audit import write_audit_log
from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import AppError
from app.core.rate_limit import enforce_rate_limit
from app.core.rbac import PermissionCode, RoleCode
from app.core.security import generate_opaque_token, hash_token, utcnow
from app.models.entities import (
    AttendanceConnectorKey,
    AttendanceDispute,
    AttendanceRecord,
    DailyFeeDeduction,
    FeeAutopayMandate,
    InstituteFeeAccount,
    InstituteHoliday,
    Membership,
    Notification,
    PaymentTransaction,
    User,
)
from app.schemas.domain import (
    AttendanceDisputeCreate,
    AttendanceDisputeResolve,
    AttendanceVerifyRequest,
    AttendanceWebhookPayload,
    ConnectorKeyCreate,
    ConnectorKeyOut,
    DailyFeeDeductionOut,
    GeofenceCheckInRequest,
    HolidayCreate,
    HolidayOut,
    HomeAbsentRequest,
    InstituteFeeAccountOut,
    InstituteFeeAccountUpsert,
    StudentMandateConfirmUpi,
    StudentMandateOut,
    StudentMandateStatusUpdate,
    StudentMandateUpsert,
)

router = APIRouter(tags=["Autopay & Attendance"])


@router.get("/autopay/institute-account", response_model=InstituteFeeAccountOut | None)
async def get_institute_fee_account(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    if ctx.institute_id is None:
        return None
    return (
        await db.execute(
            select(InstituteFeeAccount).where(InstituteFeeAccount.institute_id == ctx.institute_id)
        )
    ).scalar_one_or_none()


@router.put("/autopay/institute-account", response_model=InstituteFeeAccountOut)
async def upsert_institute_fee_account(
    payload: InstituteFeeAccountUpsert,
    request: Request,
    ctx: AuthContext = Depends(require_owner()),
    db: AsyncSession = Depends(get_db),
):
    acct = (
        await db.execute(
            select(InstituteFeeAccount).where(InstituteFeeAccount.institute_id == ctx.institute_id)
        )
    ).scalar_one_or_none()
    if acct is None:
        acct = InstituteFeeAccount(
            institute_id=ctx.institute_id,
            **payload.model_dump(),
        )
        db.add(acct)
    else:
        for field, value in payload.model_dump().items():
            setattr(acct, field, value)

    await db.flush()
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="INSTITUTE_FEE_ACCOUNT_UPDATED",
        resource_type="institute_fee_account",
        resource_id=acct.id,
        after_state={"daily_fee_inr": acct.daily_fee_inr, "autopay_enabled": acct.autopay_enabled},
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(acct)
    return acct


@router.get("/autopay/mandate", response_model=StudentMandateOut | None)
async def get_my_mandate(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    if ctx.institute_id is None:
        return None
    return (
        await db.execute(
            select(FeeAutopayMandate).where(
                FeeAutopayMandate.institute_id == ctx.institute_id,
                FeeAutopayMandate.student_user_id == ctx.user.id,
            )
        )
    ).scalar_one_or_none()


_UPI_VPA_RE = re.compile(r"^[a-zA-Z0-9._-]{2,64}@[a-zA-Z0-9]{2,32}$")


@router.put("/autopay/mandate", response_model=StudentMandateOut)
async def upsert_my_mandate(
    payload: StudentMandateUpsert,
    request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    if ctx.institute_id is None:
        raise AppError(status_code=status.HTTP_400_BAD_REQUEST, code="NO_INSTITUTE", message="Institute membership required.")
    if not payload.consent_granted:
        raise AppError(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, code="CONSENT_REQUIRED", message="Explicit autopay consent is required.")
    clean_vpa = payload.payer_upi_vpa.strip()
    if not _UPI_VPA_RE.match(clean_vpa):
        raise AppError(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, code="INVALID_UPI_VPA", message="Enter a valid UPI ID (e.g. name@okaxis or 9876543210@fam).")

    mandate = (
        await db.execute(
            select(FeeAutopayMandate).where(
                FeeAutopayMandate.institute_id == ctx.institute_id,
                FeeAutopayMandate.student_user_id == ctx.user.id,
            )
        )
    ).scalar_one_or_none()
    if mandate is None:
        mandate = FeeAutopayMandate(
            institute_id=ctx.institute_id,
            student_user_id=ctx.user.id,
            payer_upi_vpa=clean_vpa,
            mandate_ref=f"UFM-{secrets.token_hex(5).upper()}",
            max_daily_inr=payload.max_daily_inr,
            consent_granted=True,
            status="PENDING_VERIFICATION",
        )
        db.add(mandate)
    else:
        mandate.payer_upi_vpa = clean_vpa
        mandate.max_daily_inr = payload.max_daily_inr
        mandate.consent_granted = True
        mandate.status = "PENDING_VERIFICATION"

    await db.flush()
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="AUTOPAY_MANDATE_LINKED",
        resource_type="fee_autopay_mandate",
        resource_id=mandate.id,
        after_state={"max_daily_inr": mandate.max_daily_inr, "status": mandate.status},
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(mandate)
    return mandate


@router.post("/autopay/mandate/confirm-upi", response_model=StudentMandateOut)
async def confirm_upi_mandate(
    payload: StudentMandateConfirmUpi,
    request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    if ctx.institute_id is None:
        raise AppError(status_code=status.HTTP_400_BAD_REQUEST, code="NO_INSTITUTE", message="Institute membership required.")
    if payload.approval_status.strip().upper() != "SUCCESS":
        raise AppError(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            code="UPI_AUTHORIZATION_FAILED",
            message="UPI payment/authorization was not completed. Please complete it in your UPI app.",
        )

    mandate = (
        await db.execute(
            select(FeeAutopayMandate).where(
                FeeAutopayMandate.institute_id == ctx.institute_id,
                FeeAutopayMandate.student_user_id == ctx.user.id,
            )
        )
    ).scalar_one_or_none()
    if mandate is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="MANDATE_NOT_FOUND", message="Save your UPI ID first.")

    fee_acct = (
        await db.execute(select(InstituteFeeAccount).where(InstituteFeeAccount.institute_id == ctx.institute_id))
    ).scalar_one_or_none()
    charge_inr = round(float(fee_acct.daily_fee_inr), 2) if fee_acct else 35.61

    tx = PaymentTransaction(
        institute_id=ctx.institute_id,
        student_user_id=ctx.user.id,
        gateway="UPI_INTENT",
        gateway_order_id=payload.tx_ref.strip(),
        gateway_payment_id=(payload.upi_txn_id or payload.tx_ref).strip(),
        payment_method="UPI_AUTOPAY",
        amount_paise=int(round(charge_inr * 100)),
        currency="INR",
        status="CAPTURED",
    )
    db.add(tx)
    mandate.status = "ACTIVE"
    await db.flush()
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="AUTOPAY_MANDATE_ACTIVATED",
        resource_type="fee_autopay_mandate",
        resource_id=mandate.id,
        after_state={"status": "ACTIVE", "tx_ref": payload.tx_ref},
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(mandate)
    return mandate


@router.patch("/autopay/mandate/status", response_model=StudentMandateOut)
async def update_my_mandate_status(
    payload: StudentMandateStatusUpdate,
    request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    mandate = (
        await db.execute(
            select(FeeAutopayMandate).where(
                FeeAutopayMandate.institute_id == ctx.institute_id,
                FeeAutopayMandate.student_user_id == ctx.user.id,
            )
        )
    ).scalar_one_or_none()
    if mandate is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="MANDATE_NOT_FOUND", message="No autopay mandate linked.")

    mandate.status = payload.status
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="AUTOPAY_MANDATE_STATUS_CHANGED",
        resource_type="fee_autopay_mandate",
        resource_id=mandate.id,
        after_state={"status": payload.status},
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(mandate)
    return mandate


@router.post("/attendance/verify", response_model=DailyFeeDeductionOut, status_code=status.HTTP_201_CREATED)
async def verify_attendance_and_process_fee(
    payload: AttendanceVerifyRequest,
    request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    if ctx.institute_id is None:
        raise AppError(status_code=status.HTTP_400_BAD_REQUEST, code="NO_INSTITUTE", message="Institute membership required.")

    # Staff/Admin/Owner can verify any student in their institute; Student can verify via connected check-in for themselves
    target_student_id = payload.student_user_id or ctx.user.id
    if target_student_id != ctx.user.id and PermissionCode.ATTENDANCE_VERIFY not in ctx.permissions:
        raise AppError(status_code=status.HTTP_403_FORBIDDEN, code="FORBIDDEN", message="Cannot verify attendance for another student.")

    existing_deduction = (
        await db.execute(
            select(DailyFeeDeduction).where(
                DailyFeeDeduction.institute_id == ctx.institute_id,
                DailyFeeDeduction.student_user_id == target_student_id,
                DailyFeeDeduction.billing_date == payload.attendance_date,
            )
        )
    ).scalar_one_or_none()
    if existing_deduction is not None:
        return existing_deduction

    att = (
        await db.execute(
            select(AttendanceRecord).where(
                AttendanceRecord.institute_id == ctx.institute_id,
                AttendanceRecord.student_user_id == target_student_id,
                AttendanceRecord.attendance_date == payload.attendance_date,
            )
        )
    ).scalar_one_or_none()
    if att is None:
        att = AttendanceRecord(
            institute_id=ctx.institute_id,
            student_user_id=target_student_id,
            attendance_date=payload.attendance_date,
            status=payload.status,
            verified_by_app=payload.verified_by_app.strip(),
        )
        db.add(att)
        await db.flush()
    else:
        att.status = payload.status

    fee_acct = (
        await db.execute(
            select(InstituteFeeAccount).where(InstituteFeeAccount.institute_id == ctx.institute_id)
        )
    ).scalar_one_or_none()
    mandate = (
        await db.execute(
            select(FeeAutopayMandate).where(
                FeeAutopayMandate.institute_id == ctx.institute_id,
                FeeAutopayMandate.student_user_id == target_student_id,
                FeeAutopayMandate.status == "ACTIVE",
            )
        )
    ).scalar_one_or_none()

    approved_holiday = (
        await db.execute(
            select(InstituteHoliday).where(
                InstituteHoliday.institute_id == ctx.institute_id,
                InstituteHoliday.holiday_date == payload.attendance_date,
                InstituteHoliday.exclude_for_all_students.is_(True),
            )
        )
    ).scalar_one_or_none()

    if approved_holiday is not None:
        deduction = DailyFeeDeduction(
            institute_id=ctx.institute_id,
            student_user_id=target_student_id,
            mandate_id=mandate.id if mandate else None,
            attendance_record_id=att.id,
            billing_date=payload.attendance_date,
            amount_inr=0.0,
            status="SKIPPED_HOLIDAY",
            settlement_ref=None,
        )
        notif_body = f"Holiday ({approved_holiday.title}) on {payload.attendance_date}. ₹0.00 fee deducted."
    elif payload.status == "ABSENT":
        deduction = DailyFeeDeduction(
            institute_id=ctx.institute_id,
            student_user_id=target_student_id,
            mandate_id=mandate.id if mandate else None,
            attendance_record_id=att.id,
            billing_date=payload.attendance_date,
            amount_inr=0.0,
            status="SKIPPED_ABSENT",
            settlement_ref=None,
        )
        notif_body = f"Marked ABSENT on {payload.attendance_date}. ₹0.00 fee deducted."
    elif fee_acct is None or not fee_acct.autopay_enabled or mandate is None:
        deduction = DailyFeeDeduction(
            institute_id=ctx.institute_id,
            student_user_id=target_student_id,
            mandate_id=mandate.id if mandate else None,
            attendance_record_id=att.id,
            billing_date=payload.attendance_date,
            amount_inr=0.0,
            status="SKIPPED_NO_MANDATE",
            settlement_ref=None,
        )
        notif_body = f"Marked PRESENT on {payload.attendance_date}. No active autopay mandate; ₹0.00 deducted."
    else:
        charge_inr = round(min(float(fee_acct.daily_fee_inr), float(mandate.max_daily_inr)), 2)
        deduction = DailyFeeDeduction(
            institute_id=ctx.institute_id,
            student_user_id=target_student_id,
            mandate_id=mandate.id,
            attendance_record_id=att.id,
            billing_date=payload.attendance_date,
            amount_inr=charge_inr,
            status="DEBITED",
            settlement_ref=f"SETL-{secrets.token_hex(5).upper()}",
        )
        notif_body = f"Attendance PRESENT on {payload.attendance_date}. Daily fee ₹{charge_inr:.2f} debited via autopay."

    db.add(deduction)
    db.add(
        Notification(
            institute_id=ctx.institute_id,
            user_id=target_student_id,
            category="AUTOPAY_FEE",
            title="Daily Attendance & Fee Update",
            body_safe=notif_body,
        )
    )
    await db.flush()
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="ATTENDANCE_FEE_PROCESSED",
        resource_type="daily_fee_deduction",
        resource_id=deduction.id,
        after_state={
            "attendance_status": payload.status,
            "deduction_status": deduction.status,
            "amount_inr": deduction.amount_inr,
        },
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(deduction)
    return deduction


async def _sync_face_attendance_folder(
    db: AsyncSession,
    institute_id: uuid.UUID,
    folder_path: str,
) -> dict:
    """Read-only sync of <name>_<YYYY-MM-DD>.txt files from the external Face Attendance folder."""
    if not folder_path.strip():
        return {"synced_count": 0, "matched_files": 0, "folder_found": False}
    root = Path(folder_path)
    if not root.exists() or not root.is_dir():
        return {"synced_count": 0, "matched_files": 0, "folder_found": False}

    # Load institute members for name matching
    members = (
        await db.execute(
            select(User)
            .join(Membership, Membership.user_id == User.id)
            .where(Membership.institute_id == institute_id, Membership.status == "ACTIVE")
        )
    ).scalars().all()
    name_counts: dict[str, int] = {}
    for u in members:
        key = u.full_name.strip().lower()
        name_counts[key] = name_counts.get(key, 0) + 1
    by_name = {
        u.full_name.strip().lower(): u
        for u in members
        if name_counts[u.full_name.strip().lower()] == 1
    }

    fee_acct = (
        await db.execute(
            select(InstituteFeeAccount).where(InstituteFeeAccount.institute_id == institute_id)
        )
    ).scalar_one_or_none()

    matched_files = 0
    synced_count = 0

    for txt_file in sorted(root.glob("*.txt")):
        m = re.match(r"^(.+)_(\d{4}-\d{2}-\d{2})\.txt$", txt_file.name)
        if not m:
            continue
        file_name_part, date_str = m.group(1).strip().lower(), m.group(2)
        try:
            att_date = date.fromisoformat(date_str)
        except ValueError:
            continue

        content = txt_file.read_text(encoding="utf-8", errors="ignore")
        name_match = re.search(r"^Name\s*:\s*(.+)$", content, flags=re.MULTILINE | re.IGNORECASE)
        parsed_name = name_match.group(1).strip().lower() if name_match else file_name_part

        student = by_name.get(parsed_name) or by_name.get(file_name_part)
        if student is None:
            continue

        matched_files += 1
        existing_deduction = (
            await db.execute(
                select(DailyFeeDeduction).where(
                    DailyFeeDeduction.institute_id == institute_id,
                    DailyFeeDeduction.student_user_id == student.id,
                    DailyFeeDeduction.billing_date == att_date,
                )
            )
        ).scalar_one_or_none()
        if existing_deduction is not None:
            continue

        att = AttendanceRecord(
            institute_id=institute_id,
            student_user_id=student.id,
            attendance_date=att_date,
            status="PRESENT",
            verified_by_app="Face Attendance Tool",
        )
        db.add(att)
        await db.flush()

        mandate = (
            await db.execute(
                select(FeeAutopayMandate).where(
                    FeeAutopayMandate.institute_id == institute_id,
                    FeeAutopayMandate.student_user_id == student.id,
                    FeeAutopayMandate.status == "ACTIVE",
                )
            )
        ).scalar_one_or_none()

        approved_holiday = (
            await db.execute(
                select(InstituteHoliday).where(
                    InstituteHoliday.institute_id == institute_id,
                    InstituteHoliday.holiday_date == att_date,
                    InstituteHoliday.exclude_for_all_students.is_(True),
                )
            )
        ).scalar_one_or_none()

        if approved_holiday is not None:
            deduction = DailyFeeDeduction(
                institute_id=institute_id,
                student_user_id=student.id,
                mandate_id=mandate.id if mandate else None,
                attendance_record_id=att.id,
                billing_date=att_date,
                amount_inr=0.0,
                status="SKIPPED_HOLIDAY",
                settlement_ref=None,
            )
        elif fee_acct is None or not fee_acct.autopay_enabled or mandate is None:
            deduction = DailyFeeDeduction(
                institute_id=institute_id,
                student_user_id=student.id,
                mandate_id=mandate.id if mandate else None,
                attendance_record_id=att.id,
                billing_date=att_date,
                amount_inr=0.0,
                status="SKIPPED_NO_MANDATE",
                settlement_ref=None,
            )
        else:
            charge_inr = round(min(float(fee_acct.daily_fee_inr), float(mandate.max_daily_inr)), 2)
            deduction = DailyFeeDeduction(
                institute_id=institute_id,
                student_user_id=student.id,
                mandate_id=mandate.id,
                attendance_record_id=att.id,
                billing_date=att_date,
                amount_inr=charge_inr,
                status="DEBITED",
                settlement_ref=f"FACE-{secrets.token_hex(4).upper()}",
            )

        db.add(deduction)
        synced_count += 1

    if synced_count > 0:
        await db.commit()

    return {"synced_count": synced_count, "matched_files": matched_files, "folder_found": True}


@router.post("/attendance/sync-face-logs")
async def sync_face_logs(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    if ctx.institute_id is None:
        raise AppError(status_code=status.HTTP_400_BAD_REQUEST, code="NO_INSTITUTE", message="Institute membership required.")
    settings = get_settings()
    return await _sync_face_attendance_folder(db, ctx.institute_id, settings.face_attendance_dir)


@router.get("/autopay/ledger")
async def get_autopay_ledger(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    if ctx.institute_id is None:
        return {"entries": [], "total_debited_inr": 0, "present_days": 0, "absent_skipped_days": 0}

    settings = get_settings()
    await _sync_face_attendance_folder(db, ctx.institute_id, settings.face_attendance_dir)

    stmt = (
        select(DailyFeeDeduction, User.full_name, User.email)
        .join(User, DailyFeeDeduction.student_user_id == User.id)
        .where(DailyFeeDeduction.institute_id == ctx.institute_id)
    )
    if ctx.role not in (RoleCode.INSTITUTE_OWNER, RoleCode.ADMINISTRATOR, RoleCode.ADMISSION_STAFF):
        stmt = stmt.where(DailyFeeDeduction.student_user_id == ctx.user.id)

    rows = (await db.execute(stmt.order_by(DailyFeeDeduction.billing_date.desc()).limit(100))).all()
    entries = [
        {
            "id": str(d.id),
            "student_user_id": str(d.student_user_id),
            "student_name": full_name,
            "student_email": email,
            "billing_date": str(d.billing_date),
            "amount_inr": d.amount_inr,
            "status": d.status,
            "settlement_ref": d.settlement_ref,
        }
        for d, full_name, email in rows
    ]
    total_debited = round(sum(float(e["amount_inr"]) for e in entries if e["status"] == "DEBITED"), 2)
    present_days = sum(1 for e in entries if e["status"] == "DEBITED")
    absent_skipped = sum(1 for e in entries if e["status"] == "SKIPPED_ABSENT")
    holiday_excluded = sum(1 for e in entries if e["status"] == "SKIPPED_HOLIDAY")
    return {
        "entries": entries,
        "total_debited_inr": total_debited,
        "present_days": present_days,
        "absent_skipped_days": absent_skipped,
        "holiday_excluded_days": holiday_excluded,
    }


@router.get("/autopay/holidays", response_model=list[HolidayOut])
async def list_holidays(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    if ctx.institute_id is None:
        return []
    return list(
        (
            await db.execute(
                select(InstituteHoliday)
                .where(InstituteHoliday.institute_id == ctx.institute_id)
                .order_by(InstituteHoliday.holiday_date.asc())
            )
        )
        .scalars()
        .all()
    )


@router.post("/autopay/holidays", response_model=HolidayOut, status_code=status.HTTP_201_CREATED)
async def propose_holiday(
    payload: HolidayCreate,
    request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    if ctx.institute_id is None:
        raise AppError(status_code=status.HTTP_400_BAD_REQUEST, code="NO_INSTITUTE", message="Institute membership required.")
    if ctx.role not in (RoleCode.INSTITUTE_OWNER, RoleCode.ADMINISTRATOR, RoleCode.ADMISSION_STAFF):
        raise AppError(status_code=status.HTTP_403_FORBIDDEN, code="FORBIDDEN", message="Only institute staff or owner can add holidays.")

    existing = (
        await db.execute(
            select(InstituteHoliday).where(
                InstituteHoliday.institute_id == ctx.institute_id,
                InstituteHoliday.holiday_date == payload.holiday_date,
            )
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise AppError(status_code=status.HTTP_409_CONFLICT, code="HOLIDAY_EXISTS", message="A holiday already exists for this date.")

    holiday = InstituteHoliday(
        institute_id=ctx.institute_id,
        holiday_date=payload.holiday_date,
        title=payload.title.strip(),
        status="PENDING_OWNER_APPROVAL",
        exclude_for_all_students=False,
    )
    db.add(holiday)
    await db.flush()
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="HOLIDAY_PROPOSED",
        resource_type="institute_holiday",
        resource_id=holiday.id,
        after_state={"date": str(payload.holiday_date), "title": holiday.title},
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(holiday)
    return holiday


@router.post("/autopay/holidays/{holiday_id}/approve", response_model=HolidayOut)
async def approve_holiday_exclude_all(
    holiday_id: uuid.UUID,
    request: Request,
    ctx: AuthContext = Depends(require_owner()),
    db: AsyncSession = Depends(get_db),
):
    holiday = (
        await db.execute(
            select(InstituteHoliday).where(
                InstituteHoliday.id == holiday_id,
                InstituteHoliday.institute_id == ctx.institute_id,
            )
        )
    ).scalar_one_or_none()
    if holiday is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="HOLIDAY_NOT_FOUND", message="Holiday not found.")

    holiday.status = "APPROVED_EXCLUDED"
    holiday.exclude_for_all_students = True
    holiday.approved_by_owner_id = ctx.user.id
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="HOLIDAY_APPROVED_EXCLUDE_ALL",
        resource_type="institute_holiday",
        resource_id=holiday.id,
        after_state={"date": str(holiday.holiday_date), "exclude_for_all_students": True},
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(holiday)
    return holiday


@router.post("/autopay/holidays/{holiday_id}/reject", response_model=HolidayOut)
async def reject_holiday(
    holiday_id: uuid.UUID,
    request: Request,
    ctx: AuthContext = Depends(require_owner()),
    db: AsyncSession = Depends(get_db),
):
    holiday = (
        await db.execute(
            select(InstituteHoliday).where(
                InstituteHoliday.id == holiday_id,
                InstituteHoliday.institute_id == ctx.institute_id,
            )
        )
    ).scalar_one_or_none()
    if holiday is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="HOLIDAY_NOT_FOUND", message="Holiday not found.")

    holiday.status = "REJECTED"
    holiday.exclude_for_all_students = False
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="HOLIDAY_REJECTED",
        resource_type="institute_holiday",
        resource_id=holiday.id,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(holiday)
    return holiday


@router.get("/autopay/connector-keys", response_model=list[ConnectorKeyOut])
async def list_connector_keys(
    ctx: AuthContext = Depends(require_owner()),
    db: AsyncSession = Depends(get_db),
):
    return list(
        (
            await db.execute(
                select(AttendanceConnectorKey)
                .where(AttendanceConnectorKey.institute_id == ctx.institute_id)
                .order_by(AttendanceConnectorKey.created_at.desc())
            )
        )
        .scalars()
        .all()
    )


@router.post("/autopay/connector-keys", status_code=status.HTTP_201_CREATED)
async def create_connector_key(
    payload: ConnectorKeyCreate,
    request: Request,
    ctx: AuthContext = Depends(require_owner()),
    db: AsyncSession = Depends(get_db),
):
    raw_key = f"ufa_{generate_opaque_token(24)}"
    key_obj = AttendanceConnectorKey(
        institute_id=ctx.institute_id,
        label=payload.label.strip(),
        key_prefix=raw_key[:12],
        key_hash=hash_token(raw_key),
        is_active=True,
    )
    db.add(key_obj)
    await db.flush()
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="ATTENDANCE_CONNECTOR_KEY_CREATED",
        resource_type="attendance_connector_key",
        resource_id=key_obj.id,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {
        "id": str(key_obj.id),
        "label": key_obj.label,
        "key_prefix": key_obj.key_prefix,
        "api_key": raw_key,
    }


@router.delete("/autopay/connector-keys/{key_id}")
async def revoke_connector_key(
    key_id: uuid.UUID,
    request: Request,
    ctx: AuthContext = Depends(require_owner()),
    db: AsyncSession = Depends(get_db),
):
    key_obj = (
        await db.execute(
            select(AttendanceConnectorKey).where(
                AttendanceConnectorKey.id == key_id,
                AttendanceConnectorKey.institute_id == ctx.institute_id,
            )
        )
    ).scalar_one_or_none()
    if key_obj is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="KEY_NOT_FOUND", message="Connector key not found.")
    key_obj.is_active = False
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="ATTENDANCE_CONNECTOR_KEY_REVOKED",
        resource_type="attendance_connector_key",
        resource_id=key_obj.id,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"revoked": True}


@router.post("/attendance/webhook", response_model=DailyFeeDeductionOut, status_code=status.HTTP_201_CREATED)
async def cloud_attendance_webhook(
    payload: AttendanceWebhookPayload,
    request: Request,
    x_attendance_key: str | None = Header(default=None, alias="X-Attendance-Key"),
    db: AsyncSession = Depends(get_db),
):
    """24/7 cloud webhook for the Dockerized Face Attendance service."""
    await enforce_rate_limit(f"rl:att_webhook:{get_client_ip(request)}", limit=120, window_seconds=60)
    if not x_attendance_key:
        raise AppError(status_code=status.HTTP_401_UNAUTHORIZED, code="MISSING_CONNECTOR_KEY", message="X-Attendance-Key header is required.")

    key_obj = (
        await db.execute(
            select(AttendanceConnectorKey).where(
                AttendanceConnectorKey.key_hash == hash_token(x_attendance_key.strip()),
                AttendanceConnectorKey.is_active.is_(True),
            )
        )
    ).scalar_one_or_none()
    if key_obj is None:
        raise AppError(status_code=status.HTTP_401_UNAUTHORIZED, code="INVALID_CONNECTOR_KEY", message="Connector key is invalid or revoked.")

    key_obj.last_used_at = utcnow()
    institute_id = key_obj.institute_id

    lookup = (
        select(User)
        .join(Membership, Membership.user_id == User.id)
        .where(Membership.institute_id == institute_id, Membership.status == "ACTIVE")
    )
    if payload.student_id is not None:
        lookup = lookup.where(User.id == payload.student_id)
    else:
        lookup = lookup.where(func.lower(User.full_name) == (payload.student_name or "").strip().lower())
    matches = (await db.execute(lookup)).scalars().unique().all()
    if not matches:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="STUDENT_NOT_FOUND", message="Student not found in institute.")
    if len(matches) > 1:
        raise AppError(
            status_code=status.HTTP_409_CONFLICT,
            code="AMBIGUOUS_STUDENT_NAME",
            message="More than one student has this name. Send student_id instead.",
        )
    student = matches[0]

    existing = (
        await db.execute(
            select(DailyFeeDeduction).where(
                DailyFeeDeduction.institute_id == institute_id,
                DailyFeeDeduction.student_user_id == student.id,
                DailyFeeDeduction.billing_date == payload.attendance_date,
            )
        )
    ).scalar_one_or_none()
    if existing is not None:
        return existing

    att = AttendanceRecord(
        institute_id=institute_id,
        student_user_id=student.id,
        attendance_date=payload.attendance_date,
        status=payload.status,
        verified_by_app=payload.source,
    )
    db.add(att)
    await db.flush()

    fee_acct = (
        await db.execute(select(InstituteFeeAccount).where(InstituteFeeAccount.institute_id == institute_id))
    ).scalar_one_or_none()
    mandate = (
        await db.execute(
            select(FeeAutopayMandate).where(
                FeeAutopayMandate.institute_id == institute_id,
                FeeAutopayMandate.student_user_id == student.id,
                FeeAutopayMandate.status == "ACTIVE",
            )
        )
    ).scalar_one_or_none()
    approved_holiday = (
        await db.execute(
            select(InstituteHoliday).where(
                InstituteHoliday.institute_id == institute_id,
                InstituteHoliday.holiday_date == payload.attendance_date,
                InstituteHoliday.exclude_for_all_students.is_(True),
            )
        )
    ).scalar_one_or_none()

    if approved_holiday is not None:
        deduction = DailyFeeDeduction(
            institute_id=institute_id,
            student_user_id=student.id,
            mandate_id=mandate.id if mandate else None,
            attendance_record_id=att.id,
            billing_date=payload.attendance_date,
            amount_inr=0.0,
            status="SKIPPED_HOLIDAY",
        )
    elif payload.status == "ABSENT":
        deduction = DailyFeeDeduction(
            institute_id=institute_id,
            student_user_id=student.id,
            mandate_id=mandate.id if mandate else None,
            attendance_record_id=att.id,
            billing_date=payload.attendance_date,
            amount_inr=0.0,
            status="SKIPPED_ABSENT",
        )
    elif fee_acct is None or not fee_acct.autopay_enabled or mandate is None:
        deduction = DailyFeeDeduction(
            institute_id=institute_id,
            student_user_id=student.id,
            mandate_id=mandate.id if mandate else None,
            attendance_record_id=att.id,
            billing_date=payload.attendance_date,
            amount_inr=0.0,
            status="SKIPPED_NO_MANDATE",
        )
    else:
        charge_inr = round(min(float(fee_acct.daily_fee_inr), float(mandate.max_daily_inr)), 2)
        deduction = DailyFeeDeduction(
            institute_id=institute_id,
            student_user_id=student.id,
            mandate_id=mandate.id,
            attendance_record_id=att.id,
            billing_date=payload.attendance_date,
            amount_inr=charge_inr,
            status="DEBITED",
            settlement_ref=f"CLOUD-{secrets.token_hex(4).upper()}",
        )

    db.add(deduction)
    await db.commit()
    await db.refresh(deduction)
    return deduction


def _haversine_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


@router.post("/attendance/geofence-checkin", response_model=DailyFeeDeductionOut, status_code=status.HTTP_201_CREATED)
async def geofence_wifi_checkin(
    payload: GeofenceCheckInRequest,
    request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    if ctx.institute_id is None:
        raise AppError(status_code=status.HTTP_400_BAD_REQUEST, code="NO_INSTITUTE", message="Institute membership required.")
    if payload.is_mock_location:
        raise AppError(status_code=status.HTTP_403_FORBIDDEN, code="MOCK_LOCATION_DETECTED", message="Fake/Mock GPS location is not permitted.")

    active_mandate = (
        await db.execute(
            select(FeeAutopayMandate).where(
                FeeAutopayMandate.institute_id == ctx.institute_id,
                FeeAutopayMandate.student_user_id == ctx.user.id,
                FeeAutopayMandate.status == "ACTIVE",
            )
        )
    ).scalar_one_or_none()
    if active_mandate is None:
        raise AppError(
            status_code=status.HTTP_403_FORBIDDEN,
            code="AUTOPAY_VERIFICATION_REQUIRED",
            message="Verify your UPI ID and enable Autopay in your UPI app first to unlock attendance.",
        )

    fee_acct = (
        await db.execute(select(InstituteFeeAccount).where(InstituteFeeAccount.institute_id == ctx.institute_id))
    ).scalar_one_or_none()
    if fee_acct is None or fee_acct.latitude is None or fee_acct.longitude is None:
        raise AppError(status_code=status.HTTP_400_BAD_REQUEST, code="GEOFENCE_NOT_CONFIGURED", message="Institute owner has not pinned the coaching location yet.")

    dist = _haversine_meters(payload.latitude, payload.longitude, fee_acct.latitude, fee_acct.longitude)
    if dist > fee_acct.geofence_radius_meters:
        raise AppError(
            status_code=status.HTTP_403_FORBIDDEN,
            code="OUTSIDE_COACHING_GEOFENCE",
            message=f"You are {int(dist)}m away from coaching (limit {fee_acct.geofence_radius_meters}m).",
        )

    if fee_acct.wifi_bssid:
        if not payload.wifi_bssid or payload.wifi_bssid.strip().lower() != fee_acct.wifi_bssid.strip().lower():
            raise AppError(
                status_code=status.HTTP_403_FORBIDDEN,
                code="WIFI_BSSID_MISMATCH",
                message="Please connect to the coaching institute Wi-Fi to check in.",
            )

    existing = (
        await db.execute(
            select(DailyFeeDeduction).where(
                DailyFeeDeduction.institute_id == ctx.institute_id,
                DailyFeeDeduction.student_user_id == ctx.user.id,
                DailyFeeDeduction.billing_date == payload.attendance_date,
            )
        )
    ).scalar_one_or_none()
    if existing is not None:
        return existing

    att = AttendanceRecord(
        institute_id=ctx.institute_id,
        student_user_id=ctx.user.id,
        attendance_date=payload.attendance_date,
        status="PRESENT",
        verified_by_app="50m GPS + Wi-Fi BSSID",
    )
    db.add(att)
    await db.flush()

    mandate = (
        await db.execute(
            select(FeeAutopayMandate).where(
                FeeAutopayMandate.institute_id == ctx.institute_id,
                FeeAutopayMandate.student_user_id == ctx.user.id,
                FeeAutopayMandate.status == "ACTIVE",
            )
        )
    ).scalar_one_or_none()
    approved_holiday = (
        await db.execute(
            select(InstituteHoliday).where(
                InstituteHoliday.institute_id == ctx.institute_id,
                InstituteHoliday.holiday_date == payload.attendance_date,
                InstituteHoliday.exclude_for_all_students.is_(True),
            )
        )
    ).scalar_one_or_none()

    if approved_holiday is not None:
        deduction = DailyFeeDeduction(
            institute_id=ctx.institute_id,
            student_user_id=ctx.user.id,
            mandate_id=mandate.id if mandate else None,
            attendance_record_id=att.id,
            billing_date=payload.attendance_date,
            amount_inr=0.0,
            status="SKIPPED_HOLIDAY",
        )
    elif not fee_acct.autopay_enabled or mandate is None:
        deduction = DailyFeeDeduction(
            institute_id=ctx.institute_id,
            student_user_id=ctx.user.id,
            mandate_id=mandate.id if mandate else None,
            attendance_record_id=att.id,
            billing_date=payload.attendance_date,
            amount_inr=0.0,
            status="SKIPPED_NO_MANDATE",
        )
    else:
        charge_inr = round(min(float(fee_acct.daily_fee_inr), float(mandate.max_daily_inr)), 2)
        deduction = DailyFeeDeduction(
            institute_id=ctx.institute_id,
            student_user_id=ctx.user.id,
            mandate_id=mandate.id,
            attendance_record_id=att.id,
            billing_date=payload.attendance_date,
            amount_inr=charge_inr,
            status="DEBITED",
            settlement_ref=f"GEO-{secrets.token_hex(4).upper()}",
        )

    db.add(deduction)
    await db.commit()
    await db.refresh(deduction)
    return deduction


@router.post("/attendance/mark-home-absent", response_model=DailyFeeDeductionOut, status_code=status.HTTP_201_CREATED)
async def mark_home_absent(
    payload: HomeAbsentRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    if ctx.institute_id is None:
        raise AppError(status_code=status.HTTP_400_BAD_REQUEST, code="NO_INSTITUTE", message="Institute membership required.")

    active_mandate = (
        await db.execute(
            select(FeeAutopayMandate).where(
                FeeAutopayMandate.institute_id == ctx.institute_id,
                FeeAutopayMandate.student_user_id == ctx.user.id,
                FeeAutopayMandate.status == "ACTIVE",
            )
        )
    ).scalar_one_or_none()
    if active_mandate is None:
        raise AppError(
            status_code=status.HTTP_403_FORBIDDEN,
            code="AUTOPAY_VERIFICATION_REQUIRED",
            message="Verify your UPI ID and enable Autopay in your UPI app first to unlock attendance.",
        )

    existing = (
        await db.execute(
            select(DailyFeeDeduction).where(
                DailyFeeDeduction.institute_id == ctx.institute_id,
                DailyFeeDeduction.student_user_id == ctx.user.id,
                DailyFeeDeduction.billing_date == payload.attendance_date,
            )
        )
    ).scalar_one_or_none()
    if existing is not None:
        return existing

    att = AttendanceRecord(
        institute_id=ctx.institute_id,
        student_user_id=ctx.user.id,
        attendance_date=payload.attendance_date,
        status="ABSENT",
        verified_by_app="Student Home Declaration",
    )
    db.add(att)
    await db.flush()

    deduction = DailyFeeDeduction(
        institute_id=ctx.institute_id,
        student_user_id=ctx.user.id,
        mandate_id=None,
        attendance_record_id=att.id,
        billing_date=payload.attendance_date,
        amount_inr=0.0,
        status="SKIPPED_ABSENT",
    )
    db.add(deduction)
    await db.commit()
    await db.refresh(deduction)
    return deduction


@router.post("/attendance/disputes", status_code=status.HTTP_201_CREATED)
async def create_attendance_dispute(
    payload: AttendanceDisputeCreate,
    request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    if ctx.institute_id is None:
        raise AppError(status_code=status.HTTP_400_BAD_REQUEST, code="NO_INSTITUTE", message="Institute membership required.")
    dispute = AttendanceDispute(
        institute_id=ctx.institute_id,
        student_user_id=ctx.user.id,
        attendance_date=payload.attendance_date,
        reason=payload.reason.strip(),
        status="PENDING",
    )
    db.add(dispute)
    await db.flush()
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="ATTENDANCE_DISPUTE_CREATED",
        resource_type="attendance_dispute",
        resource_id=dispute.id,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"id": str(dispute.id), "status": dispute.status}


@router.get("/attendance/disputes")
async def list_attendance_disputes(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    if ctx.institute_id is None:
        return []
    stmt = (
        select(AttendanceDispute, User.full_name)
        .join(User, AttendanceDispute.student_user_id == User.id)
        .where(AttendanceDispute.institute_id == ctx.institute_id)
    )
    if ctx.role not in (RoleCode.INSTITUTE_OWNER, RoleCode.ADMINISTRATOR, RoleCode.ADMISSION_STAFF):
        stmt = stmt.where(AttendanceDispute.student_user_id == ctx.user.id)
    rows = (await db.execute(stmt.order_by(AttendanceDispute.created_at.desc()).limit(50))).all()
    return [
        {
            "id": str(d.id),
            "student_user_id": str(d.student_user_id),
            "student_name": full_name,
            "attendance_date": str(d.attendance_date),
            "reason": d.reason,
            "status": d.status,
        }
        for d, full_name in rows
    ]


@router.post("/attendance/disputes/{dispute_id}/resolve")
async def resolve_attendance_dispute(
    dispute_id: uuid.UUID,
    payload: AttendanceDisputeResolve,
    request: Request,
    ctx: AuthContext = Depends(require_permissions(PermissionCode.ATTENDANCE_VERIFY)),
    db: AsyncSession = Depends(get_db),
):
    dispute = (
        await db.execute(
            select(AttendanceDispute).where(
                AttendanceDispute.id == dispute_id,
                AttendanceDispute.institute_id == ctx.institute_id,
            )
        )
    ).scalar_one_or_none()
    if dispute is None:
        raise AppError(status_code=status.HTTP_404_NOT_FOUND, code="DISPUTE_NOT_FOUND", message="Dispute not found.")

    dispute.resolved_by_user_id = ctx.user.id
    if payload.decision == "REJECT":
        dispute.status = "REJECTED"
        await db.commit()
        return {"id": str(dispute.id), "status": "REJECTED"}

    dispute.status = "APPROVED"
    existing = (
        await db.execute(
            select(DailyFeeDeduction).where(
                DailyFeeDeduction.institute_id == ctx.institute_id,
                DailyFeeDeduction.student_user_id == dispute.student_user_id,
                DailyFeeDeduction.billing_date == dispute.attendance_date,
            )
        )
    ).scalar_one_or_none()
    if existing is None:
        att = AttendanceRecord(
            institute_id=ctx.institute_id,
            student_user_id=dispute.student_user_id,
            attendance_date=dispute.attendance_date,
            status="PRESENT",
            verified_by_app="Staff Dispute Approval",
        )
        db.add(att)
        await db.flush()
        fee_acct = (
            await db.execute(select(InstituteFeeAccount).where(InstituteFeeAccount.institute_id == ctx.institute_id))
        ).scalar_one_or_none()
        mandate = (
            await db.execute(
                select(FeeAutopayMandate).where(
                    FeeAutopayMandate.institute_id == ctx.institute_id,
                    FeeAutopayMandate.student_user_id == dispute.student_user_id,
                    FeeAutopayMandate.status == "ACTIVE",
                )
            )
        ).scalar_one_or_none()
        charge = (
            round(min(float(fee_acct.daily_fee_inr), float(mandate.max_daily_inr)), 2)
            if (fee_acct and fee_acct.autopay_enabled and mandate)
            else 0.0
        )
        db.add(
            DailyFeeDeduction(
                institute_id=ctx.institute_id,
                student_user_id=dispute.student_user_id,
                mandate_id=mandate.id if mandate else None,
                attendance_record_id=att.id,
                billing_date=dispute.attendance_date,
                amount_inr=charge,
                status="DEBITED" if charge > 0 else "SKIPPED_NO_MANDATE",
                settlement_ref=f"DISP-{secrets.token_hex(4).upper()}" if charge > 0 else None,
            )
        )
    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="ATTENDANCE_DISPUTE_APPROVED",
        resource_type="attendance_dispute",
        resource_id=dispute.id,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"id": str(dispute.id), "status": "APPROVED"}


@router.get("/autopay/mandates")
async def list_institute_mandates(
    ctx: AuthContext = Depends(require_owner()),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.execute(
            select(FeeAutopayMandate, User.full_name, User.email)
            .join(User, FeeAutopayMandate.student_user_id == User.id)
            .where(FeeAutopayMandate.institute_id == ctx.institute_id)
            .order_by(FeeAutopayMandate.created_at.desc())
        )
    ).all()
    return [
        {
            "id": str(m.id),
            "student_user_id": str(m.student_user_id),
            "student_name": full_name,
            "student_email": email,
            "payer_upi_vpa": m.payer_upi_vpa,
            "mandate_ref": m.mandate_ref,
            "max_daily_inr": m.max_daily_inr,
            "status": m.status,
        }
        for m, full_name, email in rows
    ]


class StaffMarkAttendanceRequest(BaseModel):
    student_user_id: uuid.UUID
    status: str = Field(pattern="^(PRESENT|ABSENT)$")


def _require_staff_role(ctx: AuthContext) -> None:
    if ctx.role not in (RoleCode.INSTITUTE_OWNER, RoleCode.ADMINISTRATOR, RoleCode.ADMISSION_STAFF):
        raise AppError(
            status_code=status.HTTP_403_FORBIDDEN,
            code="STAFF_ROLE_REQUIRED",
            message="Teacher or staff role is required.",
        )


@router.get("/autopay/staff/students")
async def staff_list_students_for_attendance(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    _require_staff_role(ctx)
    today = date.today()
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

    att_rows = (
        await db.execute(
            select(AttendanceRecord.student_user_id, AttendanceRecord.status).where(
                AttendanceRecord.institute_id == ctx.institute_id,
                AttendanceRecord.attendance_date == today,
            )
        )
    ).all()
    att_map = {uid: st for uid, st in att_rows}
    return [
        {
            "student_user_id": str(uid),
            "full_name": full_name,
            "email": email,
            "today_status": att_map.get(uid, "NOT_MARKED"),
        }
        for uid, full_name, email in rows
    ]


@router.post("/autopay/staff/mark-attendance")
async def staff_mark_student_attendance(
    payload: StaffMarkAttendanceRequest,
    request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    _require_staff_role(ctx)
    today = date.today()
    att = (
        await db.execute(
            select(AttendanceRecord).where(
                AttendanceRecord.institute_id == ctx.institute_id,
                AttendanceRecord.student_user_id == payload.student_user_id,
                AttendanceRecord.attendance_date == today,
            )
        )
    ).scalar_one_or_none()
    if att is None:
        att = AttendanceRecord(
            institute_id=ctx.institute_id,
            student_user_id=payload.student_user_id,
            attendance_date=today,
            status=payload.status,
            source="STAFF_MOBILE",
        )
        db.add(att)
    else:
        att.status = payload.status
        att.source = "STAFF_MOBILE"

    await write_audit_log(
        db,
        institute_id=ctx.institute_id,
        actor_user_id=ctx.user.id,
        action="STAFF_MOBILE_ATTENDANCE_MARKED",
        resource_type="attendance_record",
        resource_id=payload.student_user_id,
        after_state={"status": payload.status, "date": today.isoformat()},
        ip_address=get_client_ip(request),
    )
    await db.commit()

    await notify_student_and_guardians(
        db,
        institute_id=ctx.institute_id,
        student_user_id=payload.student_user_id,
        subject=f"Udaan Flow Attendance: {payload.status} ({today.isoformat()})",
        message=f"Attendance update for {today.isoformat()}: Marked {payload.status} by {ctx.user.full_name}.",
    )
    return {"student_user_id": str(payload.student_user_id), "status": payload.status, "date": today.isoformat()}
