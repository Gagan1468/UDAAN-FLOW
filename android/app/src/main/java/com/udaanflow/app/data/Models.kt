package com.udaanflow.app.data

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

@Serializable
data class ApiErrorBody(
    val error: ApiErrorDetail? = null
)

@Serializable
data class ApiErrorDetail(
    val code: String = "REQUEST_FAILED",
    val message: String = "Request failed"
)

@Serializable
data class LoginPayload(
    val email: String,
    val password: String,
    @SerialName("device_registration_id") val deviceRegistrationId: String,
    @SerialName("client_type") val clientType: String = "ANDROID"
)

@Serializable
data class RegisterPayload(
    val email: String,
    val phone: String? = null,
    @SerialName("full_name") val fullName: String,
    val password: String,
    @SerialName("account_type") val accountType: String = "STUDENT",
    @SerialName("institute_id") val instituteId: String? = null
)

@Serializable
data class RegisterResult(
    @SerialName("user_id") val userId: String,
    @SerialName("institute_id") val instituteId: String? = null,
    @SerialName("verification_required") val verificationRequired: Boolean = true,
    val message: String = "",
    @SerialName("dev_verification_code") val devVerificationCode: String? = null
)

@Serializable
data class LoginResult(
    val status: String,
    @SerialName("access_token") val accessToken: String? = null,
    @SerialName("challenge_token") val challengeToken: String? = null,
    @SerialName("user_id") val userId: String,
    @SerialName("institute_id") val instituteId: String? = null,
    val role: String? = null,
    @SerialName("mfa_verified") val mfaVerified: Boolean = false
)

@Serializable
data class UserMe(
    val id: String,
    val email: String,
    val phone: String? = null,
    @SerialName("full_name") val fullName: String,
    @SerialName("is_verified") val isVerified: Boolean,
    @SerialName("mfa_enabled") val mfaEnabled: Boolean,
    @SerialName("institute_id") val instituteId: String? = null,
    val role: String? = null,
    val permissions: List<String> = emptyList()
)

@Serializable
data class InstituteSummary(
    val id: String,
    val name: String,
    val slug: String,
    val city: String,
    @SerialName("contact_phone") val contactPhone: String
)

@Serializable
data class CourseDto(
    val id: String,
    val title: String,
    val code: String,
    val description: String = "",
    @SerialName("duration_months") val durationMonths: Int = 12,
    @SerialName("is_active") val isActive: Boolean = true
)

@Serializable
data class EnquiryDto(
    val id: String,
    @SerialName("institute_id") val instituteId: String,
    @SerialName("course_id") val courseId: String? = null,
    @SerialName("student_name") val studentName: String,
    @SerialName("contact_phone") val contactPhone: String,
    @SerialName("contact_email") val contactEmail: String? = null,
    @SerialName("guardian_contact") val guardianContact: String? = null,
    val source: String,
    val status: String,
    val notes: String = "",
    @SerialName("next_follow_up_date") val nextFollowUpDate: String? = null
)

@Serializable
data class EnquiryCreatePayload(
    @SerialName("course_id") val courseId: String? = null,
    @SerialName("student_name") val studentName: String,
    @SerialName("contact_phone") val contactPhone: String,
    @SerialName("contact_email") val contactEmail: String? = null,
    @SerialName("guardian_contact") val guardianContact: String? = null,
    val source: String = "ANDROID_APP",
    val notes: String = ""
)

@Serializable
data class DemoClassDto(
    val id: String,
    val title: String,
    @SerialName("scheduled_at") val scheduledAt: String,
    val mode: String,
    val status: String
)

@Serializable
data class NotificationDto(
    val id: String,
    val category: String,
    val title: String,
    val body: String,
    @SerialName("is_read") val isRead: Boolean
)

@Serializable
data class ConsentDto(
    val id: String,
    @SerialName("purpose_code") val purposeCode: String,
    val granted: Boolean,
    @SerialName("policy_version") val policyVersion: String
)

@Serializable
data class DeviceDto(
    val id: String,
    @SerialName("device_label") val deviceLabel: String,
    val platform: String,
    val status: String
)

@Serializable
data class InstituteFeeAccountDto(
    val id: String,
    @SerialName("settlement_upi_vpa") val settlementUpiVpa: String,
    @SerialName("account_holder_name") val accountHolderName: String,
    @SerialName("daily_fee_inr") val dailyFeeInr: Double = 35.61,
    @SerialName("autopay_enabled") val autopayEnabled: Boolean,
    @SerialName("connected_attendance_app") val connectedAttendanceApp: String,
    @SerialName("payment_qr_data") val paymentQrData: String? = null
)

@Serializable
data class StudentMandateDto(
    val id: String,
    @SerialName("payer_upi_vpa") val payerUpiVpa: String,
    @SerialName("mandate_ref") val mandateRef: String,
    @SerialName("max_daily_inr") val maxDailyInr: Double = 100.0,
    val status: String
)

@Serializable
data class LedgerEntryDto(
    val id: String,
    @SerialName("student_name") val studentName: String,
    @SerialName("billing_date") val billingDate: String,
    @SerialName("amount_inr") val amountInr: Double = 0.0,
    val status: String,
    @SerialName("settlement_ref") val settlementRef: String? = null
)

@Serializable
data class LedgerResponseDto(
    val entries: List<LedgerEntryDto> = emptyList(),
    @SerialName("total_debited_inr") val totalDebitedInr: Double = 0.0,
    @SerialName("present_days") val presentDays: Int = 0,
    @SerialName("absent_skipped_days") val absentSkippedDays: Int = 0,
    @SerialName("holiday_excluded_days") val holidayExcludedDays: Int = 0
)

@Serializable
data class DailyFeeDeductionDto(
    val id: String,
    @SerialName("billing_date") val billingDate: String,
    @SerialName("amount_inr") val amountInr: Double = 0.0,
    val status: String,
    @SerialName("settlement_ref") val settlementRef: String? = null
)

@Serializable
data class HolidayDto(
    val id: String,
    @SerialName("holiday_date") val holidayDate: String,
    val title: String,
    val status: String,
    @SerialName("exclude_for_all_students") val excludeForAllStudents: Boolean
)

@Serializable
data class UpiIntentDto(
    @SerialName("upi_uri") val upiUri: String,
    @SerialName("payee_vpa") val payeeVpa: String,
    @SerialName("payee_name") val payeeName: String,
    @SerialName("amount_inr") val amountInr: Double,
    @SerialName("tx_ref") val txRef: String,
    @SerialName("payment_qr_data") val paymentQrData: String? = null
)

@Serializable
data class ParentStudentItemDto(
    val id: String,
    @SerialName("full_name") val fullName: String,
    val email: String
)

@Serializable
data class ParentStudentsResponseDto(
    val students: List<ParentStudentItemDto> = emptyList(),
    @SerialName("selected_student_id") val selectedStudentId: String? = null,
    @SerialName("is_locked") val isLocked: Boolean = false
)

@Serializable
data class RequestStudentChangeResponseDto(
    val sent: Boolean,
    @SerialName("email_masked") val emailMasked: String,
    @SerialName("dev_otp") val devOtp: String? = null
)

@Serializable
data class ParentStudentGrowthDto(
    @SerialName("selected_student_id") val selectedStudentId: String? = null,
    @SerialName("is_locked") val isLocked: Boolean = false,
    @SerialName("student_name") val studentName: String = "",
    @SerialName("student_email") val studentEmail: String = "",
    @SerialName("daily_fee_inr") val dailyFeeInr: Double = 35.61,
    @SerialName("present_days") val presentDays: Int = 0,
    @SerialName("absent_skipped_days") val absentSkippedDays: Int = 0,
    @SerialName("holiday_excluded_days") val holidayExcludedDays: Int = 0,
    @SerialName("total_debited_inr") val totalDebitedInr: Double = 0.0,
    @SerialName("today_attendance_status") val todayAttendanceStatus: String = "NOT_MARKED",
    @SerialName("today_paid") val todayPaid: Boolean = false,
    @SerialName("latest_enquiry_status") val latestEnquiryStatus: String = "NONE",
    @SerialName("enquiries_count") val enquiriesCount: Int = 0,
    @SerialName("demos_count") val demosCount: Int = 0,
    @SerialName("payment_qr_data") val paymentQrData: String? = null,
    val entries: List<LedgerEntryDto> = emptyList()
)

@Serializable
data class AppVersionDto(
    @SerialName("version_code") val versionCode: Int,
    @SerialName("version_name") val versionName: String,
    @SerialName("apk_url") val apkUrl: String,
    @SerialName("apk_sha256") val apkSha256: String = "",
    @SerialName("release_notes") val releaseNotes: String = "",
    @SerialName("force_update") val forceUpdate: Boolean = false
)

@Serializable
data class InstituteUiConfigDto(
    @SerialName("institute_id") val instituteId: String = "",
    @SerialName("institute_name") val instituteName: String = "",
    @SerialName("institute_slug") val instituteSlug: String = "",
    @SerialName("brand_title") val brandTitle: String = "",
    @SerialName("welcome_banner") val welcomeBanner: String = "",
    @SerialName("accent_hex") val accentHex: String = "#2563EB",
    @SerialName("hero_badge") val heroBadge: String = "",
    @SerialName("custom_notice") val customNotice: String = "",
    @SerialName("custom_cta_label") val customCtaLabel: String = "",
    @SerialName("custom_cta_url") val customCtaUrl: String = "",
    @SerialName("show_courses") val showCourses: Boolean = true,
    @SerialName("show_demos") val showDemos: Boolean = true,
    @SerialName("show_autopay") val showAutopay: Boolean = true
)

@Serializable
data class ErrorReportPayload(
    @SerialName("error_type") val errorType: String,
    @SerialName("error_message") val errorMessage: String,
    @SerialName("stack_trace") val stackTrace: String = "",
    @SerialName("user_note") val userNote: String = "",
    @SerialName("screen_route") val screenRoute: String = "",
    @SerialName("app_version") val appVersion: String = "",
    @SerialName("device_model") val deviceModel: String = "",
    @SerialName("os_version") val osVersion: String = "",
    @SerialName("user_email") val userEmail: String = "",
    @SerialName("institute_id") val instituteId: String? = null
)

@Serializable
data class StaffStudentAttendanceItemDto(
    @SerialName("student_user_id") val studentUserId: String,
    @SerialName("full_name") val fullName: String,
    val email: String,
    @SerialName("today_status") val todayStatus: String = "NOT_MARKED"
)
