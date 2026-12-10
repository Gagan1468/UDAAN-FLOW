from datetime import date, timedelta

from arq.connections import RedisSettings
from sqlalchemy import select

from app.core.config import get_settings
from app.core.database import AsyncSessionLocal
from app.core.security import utcnow
from app.models.entities import Enquiry, Institute, Notification


async def send_due_follow_up_reminders(ctx: dict) -> int:
    """Create privacy-safe in-app reminders for staff with follow-ups due today."""
    today = date.today()
    created = 0
    async with AsyncSessionLocal() as db:
        rows = (
            await db.execute(
                select(Enquiry).where(
                    Enquiry.next_follow_up_date == today,
                    Enquiry.assigned_staff_id.is_not(None),
                    Enquiry.status.in_(["ASSIGNED", "CONTACTED", "FOLLOW_UP"]),
                )
            )
        ).scalars().all()
        for enq in rows:
            db.add(
                Notification(
                    institute_id=enq.institute_id,
                    user_id=enq.assigned_staff_id,
                    category="FOLLOW_UP_DUE",
                    title="Follow-up due today",
                    body_safe="You have an assigned admission follow-up scheduled for today.",
                )
            )
            created += 1
        await db.commit()
    return created


async def enforce_data_retention(ctx: dict) -> int:
    """Archive/anonymize expired lost enquiries past institute retention period."""
    anonymized = 0
    async with AsyncSessionLocal() as db:
        institutes = (await db.execute(select(Institute))).scalars().all()
        for inst in institutes:
            cutoff = utcnow() - timedelta(days=inst.data_retention_days)
            stale = (
                await db.execute(
                    select(Enquiry).where(
                        Enquiry.institute_id == inst.id,
                        Enquiry.status == "LOST",
                        Enquiry.updated_at < cutoff,
                        Enquiry.student_name != "REDACTED",
                    )
                )
            ).scalars().all()
            for enq in stale:
                enq.student_name = "REDACTED"
                enq.contact_phone = "0000000000"
                enq.contact_email = None
                enq.guardian_contact = None
                enq.notes = ""
                anonymized += 1
        await db.commit()
    return anonymized


class WorkerSettings:
    functions = [send_due_follow_up_reminders, enforce_data_retention]
    redis_settings = RedisSettings.from_dsn(get_settings().redis_url)
