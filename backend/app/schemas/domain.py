import re
import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import EmailStr, Field, field_validator, model_validator

from app.schemas.common import StrictSchema


class InstituteOut(StrictSchema):
    id: uuid.UUID
    name: str
    slug: str
    city: str
    contact_email: str
    contact_phone: str
    ip_allowlist_enabled: bool
    ip_allowlist_cidrs: list[str]
    data_retention_days: int
    notification_preferences: dict


class InstituteUpdate(StrictSchema):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    city: str | None = Field(default=None, max_length=80)
    contact_email: EmailStr | None = None
    contact_phone: str | None = Field(default=None, min_length=8, max_length=20)
    ip_allowlist_enabled: bool | None = None
    ip_allowlist_cidrs: list[str] | None = None
    data_retention_days: int | None = Field(default=None, ge=30, le=3650)
    notification_preferences: dict | None = None


class CourseCreate(StrictSchema):
    title: str = Field(min_length=2, max_length=160)
    code: str = Field(min_length=2, max_length=40)
    description: str = Field(default="", max_length=2000)
    duration_months: int = Field(default=12, ge=1, le=60)


class CourseUpdate(StrictSchema):
    title: str | None = Field(default=None, min_length=2, max_length=160)
    description: str | None = Field(default=None, max_length=2000)
    duration_months: int | None = Field(default=None, ge=1, le=60)
    is_active: bool | None = None


class CourseOut(StrictSchema):
    id: uuid.UUID
    institute_id: uuid.UUID
    title: str
    code: str
    description: str
    duration_months: int
    is_active: bool
    created_at: datetime


EnquiryStatus = Literal[
    "NEW",
    "ASSIGNED",
    "CONTACTED",
    "FOLLOW_UP",
    "DEMO_SCHEDULED",
    "ADMITTED",
    "LOST",
    "ON_HOLD",
]


class EnquiryCreate(StrictSchema):
    institute_id: uuid.UUID | None = None
    course_id: uuid.UUID | None = None
    student_name: str = Field(min_length=2, max_length=140)
    contact_phone: str = Field(min_length=8, max_length=20)
    contact_email: EmailStr | None = None
    guardian_contact: str | None = Field(default=None, max_length=20)
    source: Literal["ANDROID_APP", "WEB_PORTAL", "WALK_IN", "REFERRAL", "PHONE"] = "ANDROID_APP"
    notes: str = Field(default="", max_length=2000)
    next_follow_up_date: date | None = None


class EnquiryUpdate(StrictSchema):
    student_name: str | None = Field(default=None, min_length=2, max_length=140)
    contact_phone: str | None = Field(default=None, min_length=8, max_length=20)
    contact_email: EmailStr | None = None
    guardian_contact: str | None = Field(default=None, max_length=20)
    course_id: uuid.UUID | None = None
    notes: str | None = Field(default=None, max_length=2000)
    next_follow_up_date: date | None = None


class EnquiryAssignRequest(StrictSchema):
    staff_user_id: uuid.UUID


class EnquiryStatusRequest(StrictSchema):
    status: EnquiryStatus
    reason: str = Field(default="", max_length=500)


class EnquiryOut(StrictSchema):
    id: uuid.UUID
    institute_id: uuid.UUID
    student_user_id: uuid.UUID | None
    course_id: uuid.UUID | None
    student_name: str
    contact_phone: str
    contact_email: str | None
    guardian_contact: str | None
    source: str
    status: str
    notes: str
    next_follow_up_date: date | None
    assigned_staff_id: uuid.UUID | None
    created_at: datetime
    updated_at: datetime


class FollowUpCreate(StrictSchema):
    enquiry_id: uuid.UUID
    channel: Literal["PHONE", "IN_PERSON", "EMAIL", "SMS"] = "PHONE"
    summary: str = Field(min_length=2, max_length=2000)
    outcome: Literal["CONNECTED", "NO_ANSWER", "CALLBACK_REQUESTED", "INTERESTED", "NOT_INTERESTED"] = "CONNECTED"
    next_follow_up_date: date | None = None


class FollowUpOut(StrictSchema):
    id: uuid.UUID
    institute_id: uuid.UUID
    enquiry_id: uuid.UUID
    staff_user_id: uuid.UUID
    channel: str
    summary: str
    outcome: str
    next_follow_up_date: date | None
    created_at: datetime


class DemoClassCreate(StrictSchema):
    course_id: uuid.UUID | None = None
    enquiry_id: uuid.UUID | None = None
    title: str = Field(min_length=2, max_length=160)
    scheduled_at: datetime
    mode: Literal["OFFLINE", "ONLINE"] = "OFFLINE"


class DemoClassOut(StrictSchema):
    id: uuid.UUID
    institute_id: uuid.UUID
    course_id: uuid.UUID | None
    enquiry_id: uuid.UUID | None
    title: str
    scheduled_at: datetime
    mode: str
    status: str
    created_at: datetime


class AdmissionCreate(StrictSchema):
    enquiry_id: uuid.UUID


class AdmissionOut(StrictSchema):
    id: uuid.UUID
    institute_id: uuid.UUID
    enquiry_id: uuid.UUID
    approved_by_user_id: uuid.UUID
    admission_number: str
    status: str
    admitted_at: datetime


class StaffInviteRequest(StrictSchema):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=140)
    phone: str | None = Field(default=None, max_length=20)
    temporary_password: str = Field(min_length=10, max_length=128)


class StaffStatusUpdate(StrictSchema):
    status: Literal["ACTIVE", "SUSPENDED", "REVOKED"]


class AdminAppointmentCreate(StrictSchema):
    appointee_email: EmailStr
    appointee_full_name: str = Field(min_length=2, max_length=140)
    temporary_password: str = Field(min_length=10, max_length=128)
    scoped_permissions: list[str] = Field(default_factory=list)


class AdminAppointmentOut(StrictSchema):
    id: uuid.UUID
    institute_id: uuid.UUID
    appointee_user_id: uuid.UUID
    appointed_by_owner_id: uuid.UUID
    scoped_permissions: list[str]
    status: str
    created_at: datetime
    approved_at: datetime | None
    revoked_at: datetime | None


class DeviceRegisterRequest(StrictSchema):
    device_registration_id: str = Field(min_length=16, max_length=128)
    device_label: str = Field(min_length=2, max_length=120)
    platform: Literal["ANDROID", "WEB"]


class DeviceOut(StrictSchema):
    id: uuid.UUID
    user_id: uuid.UUID
    institute_id: uuid.UUID | None
    device_registration_id: str
    device_label: str
    platform: str
    status: str
    created_at: datetime
    approved_at: datetime | None
    revoked_at: datetime | None


class GuardianLinkRequest(StrictSchema):
    student_email: EmailStr
    relationship_type: Literal["PARENT", "GUARDIAN"] = "PARENT"


class ConsentRecordCreate(StrictSchema):
    purpose_code: Literal["ADMISSION_PROCESSING", "COMMUNICATION", "GUARDIAN_UPDATES"]
    granted: bool
    policy_version: str = Field(default="v1.0", max_length=30)
    subject_student_id: uuid.UUID | None = None


class PrivacyRequestCreate(StrictSchema):
    request_type: Literal["CORRECTION", "DELETION"]
    details: str = Field(min_length=5, max_length=1000)


_UPI_VPA_RE = re.compile(r"^[a-zA-Z0-9.\-_]{2,100}@[a-zA-Z][a-zA-Z0-9]{1,63}$")


def validate_upi_vpa(value: str) -> str:
    value = value.strip()
    if not _UPI_VPA_RE.fullmatch(value):
        raise ValueError("Enter a valid UPI ID such as name@bank.")
    return value


class InstituteFeeAccountUpsert(StrictSchema):
    settlement_upi_vpa: str = Field(min_length=5, max_length=120)

    @field_validator("settlement_upi_vpa")
    @classmethod
    def _check_vpa(cls, v: str) -> str:
        return validate_upi_vpa(v)
    account_holder_name: str = Field(min_length=2, max_length=140)
    bank_ifsc: str = Field(default="", max_length=20)
    account_last4: str = Field(default="0000", min_length=4, max_length=4)
    daily_fee_inr: float = Field(default=35.61, ge=1.0, le=10000.0)
    autopay_enabled: bool = True
    connected_attendance_app: str = Field(default="Udaan Attendance Verifier", min_length=2, max_length=80)
    latitude: float | None = Field(default=None, ge=-90.0, le=90.0)
    longitude: float | None = Field(default=None, ge=-180.0, le=180.0)
    geofence_radius_meters: int = Field(default=50, ge=10, le=1000)
    wifi_bssid: str = Field(default="", max_length=32)
    payment_qr_data: str | None = Field(default=None, max_length=250000)


class InstituteFeeAccountOut(StrictSchema):
    id: uuid.UUID
    institute_id: uuid.UUID
    settlement_upi_vpa: str
    account_holder_name: str
    bank_ifsc: str
    account_last4: str
    daily_fee_inr: float
    autopay_enabled: bool
    connected_attendance_app: str
    latitude: float | None = None
    longitude: float | None = None
    geofence_radius_meters: int = 50
    wifi_bssid: str = ""
    payment_qr_data: str | None = None


class ParentSelectStudentRequest(StrictSchema):
    student_user_id: uuid.UUID


class ParentConfirmStudentChangeRequest(StrictSchema):
    email_code: str = Field(min_length=4, max_length=12)
    new_student_user_id: uuid.UUID


class ParentPayPresentRequest(StrictSchema):
    billing_date: date
    tx_ref: str = Field(min_length=4, max_length=64)
    upi_txn_id: str | None = Field(default=None, max_length=120)
    payment_method: Literal["UPI", "UPI_QR", "UPI_AUTOPAY"] = "UPI"


class StudentMandateUpsert(StrictSchema):
    payer_upi_vpa: str = Field(min_length=5, max_length=120)
    max_daily_inr: float = Field(default=100.0, ge=1.0, le=10000.0)
    consent_granted: bool = True


class StudentMandateConfirmUpi(StrictSchema):
    tx_ref: str = Field(min_length=4, max_length=64)
    upi_txn_id: str | None = Field(default=None, max_length=120)
    approval_status: str = Field(default="SUCCESS", max_length=32)


class StudentMandateStatusUpdate(StrictSchema):
    status: Literal["ACTIVE", "PAUSED", "REVOKED"]


class StudentMandateOut(StrictSchema):
    id: uuid.UUID
    institute_id: uuid.UUID
    student_user_id: uuid.UUID
    payer_upi_vpa: str
    mandate_ref: str
    max_daily_inr: float
    consent_granted: bool
    status: str


class AttendanceVerifyRequest(StrictSchema):
    student_user_id: uuid.UUID | None = None
    attendance_date: date
    status: Literal["PRESENT", "ABSENT"]
    verified_by_app: str = Field(default="Udaan Attendance Verifier", min_length=2, max_length=80)


class DailyFeeDeductionOut(StrictSchema):
    id: uuid.UUID
    institute_id: uuid.UUID
    student_user_id: uuid.UUID
    billing_date: date
    amount_inr: float
    status: str
    settlement_ref: str | None
    created_at: datetime


class HolidayCreate(StrictSchema):
    holiday_date: date
    title: str = Field(min_length=2, max_length=140)


class HolidayOut(StrictSchema):
    id: uuid.UUID
    institute_id: uuid.UUID
    holiday_date: date
    title: str
    status: str
    exclude_for_all_students: bool
    created_at: datetime


class ConnectorKeyCreate(StrictSchema):
    label: str = Field(min_length=2, max_length=80)


class ConnectorKeyOut(StrictSchema):
    id: uuid.UUID
    label: str
    key_prefix: str
    is_active: bool
    created_at: datetime
    last_used_at: datetime | None = None


class AttendanceWebhookPayload(StrictSchema):
    # Prefer student_id: names are not unique, and this payload moves money.
    student_id: uuid.UUID | None = None
    student_name: str | None = Field(default=None, min_length=1, max_length=140)
    attendance_date: date
    status: Literal["PRESENT", "ABSENT"] = "PRESENT"
    source: str = Field(default="cloud-face-attendance", min_length=2, max_length=80)

    @model_validator(mode="after")
    def _require_identifier(self) -> "AttendanceWebhookPayload":
        if self.student_id is None and not (self.student_name and self.student_name.strip()):
            raise ValueError("Provide student_id (preferred) or student_name.")
        return self


class GeofenceCheckInRequest(StrictSchema):
    attendance_date: date
    latitude: float = Field(ge=-90.0, le=90.0)
    longitude: float = Field(ge=-180.0, le=180.0)
    wifi_bssid: str = Field(default="", max_length=32)
    is_mock_location: bool = False


class HomeAbsentRequest(StrictSchema):
    attendance_date: date


class AttendanceDisputeCreate(StrictSchema):
    attendance_date: date
    reason: str = Field(min_length=3, max_length=500)


class AttendanceDisputeResolve(StrictSchema):
    decision: Literal["APPROVE", "REJECT"]


class PaymentOrderCreate(StrictSchema):
    amount_inr: float = Field(gt=0.0, le=100000.0)
    payment_method: Literal["UPI", "UPI_AUTOPAY", "CARD", "NETBANKING"] = "UPI"
    purpose: str = Field(default="DAILY_FEE", max_length=60)


class PaymentVerifyRequest(StrictSchema):
    gateway_order_id: str = Field(min_length=4, max_length=80)
    gateway_payment_id: str = Field(min_length=4, max_length=80)
    gateway_signature: str = Field(min_length=16, max_length=256)
