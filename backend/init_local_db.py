import asyncio
import os

os.environ.setdefault("ENVIRONMENT", "development")
os.environ.setdefault("COOKIE_SECURE", "false")
os.environ.setdefault("USE_IN_MEMORY_REDIS", "true")
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./udaan_local.db")

import app.models  # noqa: F401
from sqlalchemy import select
from app.core.database import AsyncSessionLocal, Base, engine
from app.core.rbac import RoleCode
from app.core.security import encrypt_mfa_secret, hash_password
from datetime import date

from app.core.seed import seed_rbac
from app.models.entities import Course, Institute, InstituteFeeAccount, InstituteHoliday, Membership, Role, User


async def main() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as db:
        await seed_rbac(db)

        existing = (
            await db.execute(select(Institute).where(Institute.slug == "udaan-delhi"))
        ).scalar_one_or_none()
        if existing is None:
            inst = Institute(
                name="Udaan Excellence Academy",
                slug="udaan-delhi",
                city="New Delhi",
                contact_email="admissions@udaanacademy.in",
                contact_phone="+919811001122",
            )
            db.add(inst)
            await db.flush()

            owner = User(
                email="owner@udaanacademy.in",
                phone="+919811001122",
                full_name="Rajesh Sharma",
                password_hash=hash_password("OwnerPass!2026"),
                is_verified=True,
                mfa_secret_encrypted=encrypt_mfa_secret("Q47VSYOIMRXTDQYJLBDQ2G2GGZW63NR3"),
            )
            db.add(owner)
            await db.flush()

            owner_role = (
                await db.execute(select(Role).where(Role.code == RoleCode.INSTITUTE_OWNER.value))
            ).scalar_one()
            db.add(
                Membership(
                    institute_id=inst.id,
                    user_id=owner.id,
                    role_id=owner_role.id,
                    status="ACTIVE",
                )
            )
            db.add(
                Course(
                    institute_id=inst.id,
                    title="JEE Main & Advanced 2027",
                    code="JEE27",
                    description="Comprehensive 12-month Physics, Chemistry & Mathematics coaching.",
                    duration_months=12,
                )
            )
            db.add(
                Course(
                    institute_id=inst.id,
                    title="NEET UG Foundation",
                    code="NEET27",
                    description="Medical entrance coaching with weekly mock tests.",
                    duration_months=12,
                )
            )
            db.add(
                InstituteFeeAccount(
                    institute_id=inst.id,
                    settlement_upi_vpa="demo@upi",  # local demo data only
                    account_holder_name="Udaan Excellence Academy",
                    bank_ifsc="UTIB0000123",
                    account_last4="8899",
                    daily_fee_inr=35.61,
                    autopay_enabled=True,
                    connected_attendance_app="Udaan Attendance Verifier",
                )
            )
            db.add(
                InstituteHoliday(
                    institute_id=inst.id,
                    holiday_date=date(2026, 12, 13),
                    title="Sunday Weekly Off",
                    status="APPROVED_EXCLUDED",
                    exclude_for_all_students=True,
                    approved_by_owner_id=owner.id,
                )
            )
            db.add(
                InstituteHoliday(
                    institute_id=inst.id,
                    holiday_date=date(2026, 12, 25),
                    title="Christmas Holiday",
                    status="PENDING_OWNER_APPROVAL",
                    exclude_for_all_students=False,
                )
            )
            await db.commit()


if __name__ == "__main__":
    asyncio.run(main())
