import asyncio
import logging
import smtplib
import uuid
from email.message import EmailMessage

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.entities import GuardianLink, StudentProfile, User

logger = logging.getLogger(__name__)


def _send_email_sync(to_email: str, subject: str, body: str) -> bool:
    settings = get_settings()
    if not settings.smtp_host or not settings.smtp_user or not settings.smtp_password:
        return False
    msg = EmailMessage()
    msg["From"] = settings.smtp_from_email or settings.smtp_user
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body)

    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as server:
        if settings.smtp_use_tls:
            server.starttls()
        server.login(settings.smtp_user, settings.smtp_password)
        server.send_message(msg)
    return True


async def send_email_alert(to_email: str, subject: str, body: str) -> bool:
    """Send an email via SMTP when configured; returns False without raising if unconfigured/failed."""
    if not to_email:
        return False
    try:
        return await asyncio.to_thread(_send_email_sync, to_email, subject, body)
    except Exception as exc:
        logger.warning("Email alert failed for %s: %s", to_email, exc)
        return False


async def send_whatsapp_alert(to_phone: str, message: str) -> bool:
    """Send a WhatsApp message via Meta Cloud API when configured; never raises."""
    settings = get_settings()
    if not to_phone or not settings.whatsapp_phone_number_id or not settings.whatsapp_access_token:
        return False
    digits = "".join(ch for ch in to_phone if ch.isdigit())
    if len(digits) == 10:
        digits = f"91{digits}"
    if len(digits) < 10:
        return False
    url = f"https://graph.facebook.com/v20.0/{settings.whatsapp_phone_number_id}/messages"
    payload = {
        "messaging_product": "whatsapp",
        "to": digits,
        "type": "text",
        "text": {"body": message[:4096]},
    }
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                url,
                json=payload,
                headers={"Authorization": f"Bearer {settings.whatsapp_access_token}"},
            )
            return 200 <= resp.status_code < 300
    except Exception as exc:
        logger.warning("WhatsApp alert failed for %s: %s", digits, exc)
        return False


async def notify_student_and_guardians(
    db: AsyncSession,
    institute_id: uuid.UUID,
    student_user_id: uuid.UUID,
    subject: str,
    message: str,
) -> None:
    """Dispatch non-blocking email and WhatsApp alerts to the student and any verified guardians."""
    student = (await db.execute(select(User).where(User.id == student_user_id))).scalar_one_or_none()
    targets: list[User] = []
    if student is not None:
        targets.append(student)

    profile = (
        await db.execute(
            select(StudentProfile).where(
                StudentProfile.institute_id == institute_id,
                StudentProfile.user_id == student_user_id,
            )
        )
    ).scalar_one_or_none()
    if profile is not None:
        guardian_ids = (
            await db.execute(
                select(GuardianLink.guardian_user_id).where(
                    GuardianLink.institute_id == institute_id,
                    GuardianLink.student_profile_id == profile.id,
                    GuardianLink.status == "VERIFIED",
                )
            )
        ).scalars().all()
        if guardian_ids:
            guardians = (await db.execute(select(User).where(User.id.in_(guardian_ids)))).scalars().all()
            targets.extend(guardians)

    seen_emails: set[str] = set()
    seen_phones: set[str] = set()
    for u in targets:
        if u.email and u.email not in seen_emails:
            seen_emails.add(u.email)
            await send_email_alert(u.email, subject, message)
        if u.phone and u.phone not in seen_phones:
            seen_phones.add(u.phone)
            await send_whatsapp_alert(u.phone, message)
