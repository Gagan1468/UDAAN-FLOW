package com.udaanflow.app.data

import com.udaanflow.app.BuildConfig
import com.udaanflow.app.security.SecureTokenStore
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import kotlinx.serialization.encodeToString
import kotlinx.serialization.json.Json
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import java.util.UUID
import java.util.concurrent.TimeUnit

class ApiException(val statusCode: Int, val code: String, override val message: String) : Exception(message)

class ApiClient(private val tokenStore: SecureTokenStore) {
    private val json = Json { ignoreUnknownKeys = true; encodeDefaults = true }
    private val jsonMedia = "application/json; charset=utf-8".toMediaType()
    var onInstituteDeactivated: ((String) -> Unit)? = null
    var onUnexpectedError: ((String, String, String) -> Unit)? = null

    private val client = OkHttpClient.Builder()
        .connectTimeout(15, TimeUnit.SECONDS)
        .readTimeout(20, TimeUnit.SECONDS)
        .build()

    private suspend inline fun <reified T> request(
        method: String,
        path: String,
        bodyJson: String? = null,
        idempotencyKey: String? = null,
        authenticated: Boolean = true
    ): T = withContext(Dispatchers.IO) {
        val builder = Request.Builder().url("${BuildConfig.API_BASE_URL}$path")
        if (authenticated) {
            tokenStore.getAccessToken()?.let { builder.addHeader("Authorization", "Bearer $it") }
        }
        if (idempotencyKey != null) {
            builder.addHeader("Idempotency-Key", idempotencyKey)
        }
        val reqBody = bodyJson?.toRequestBody(jsonMedia)
        builder.method(method, reqBody)

        try {
            client.newCall(builder.build()).execute().use { resp ->
                val raw = resp.body?.string().orEmpty()
                if (!resp.isSuccessful) {
                    val parsed = runCatching { json.decodeFromString<ApiErrorBody>(raw) }.getOrNull()
                    val errCode = parsed?.error?.code ?: "REQUEST_FAILED"
                    val errMsg = parsed?.error?.message ?: "Request failed (${resp.code})"
                    if (authenticated && errCode == "INSTITUTE_DEACTIVATED") {
                        tokenStore.clearAccessToken()
                        tokenStore.clearCachedUser()
                        withContext(Dispatchers.Main) {
                            onInstituteDeactivated?.invoke(errMsg)
                        }
                    } else if (resp.code >= 500 && path != "/app/report-error") {
                        withContext(Dispatchers.Main) {
                            onUnexpectedError?.invoke("SERVER_ERROR_${resp.code}", "$path -> $errMsg", raw.take(2000))
                        }
                    }
                    throw ApiException(
                        statusCode = resp.code,
                        code = errCode,
                        message = errMsg
                    )
                }
                if (T::class == Unit::class) return@withContext Unit as T
                json.decodeFromString<T>(raw)
            }
        } catch (e: ApiException) {
            throw e
        } catch (e: Exception) {
            if (path != "/app/report-error" && path != "/app/version") {
                withContext(Dispatchers.Main) {
                    onUnexpectedError?.invoke(
                        "NETWORK_OR_CLIENT_ERROR",
                        "$path -> ${e.message ?: e::class.java.simpleName}",
                        e.stackTraceToString().take(4000)
                    )
                }
            }
            throw e
        }
    }

    suspend fun register(payload: RegisterPayload): RegisterResult =
        request("POST", "/auth/register", json.encodeToString(payload), authenticated = false)

    suspend fun verifyAccount(email: String, code: String) {
        request<Unit>(
            "POST",
            "/auth/verify-account",
            """{"email":"$email","verification_code":"$code"}""",
            authenticated = false
        )
    }

    suspend fun login(email: String, password: String): LoginResult {
        val deviceId = tokenStore.getOrCreateDeviceRegistrationId()
        val res = request<LoginResult>(
            "POST",
            "/auth/login",
            json.encodeToString(LoginPayload(email, password, deviceId)),
            authenticated = false
        )
        res.accessToken?.let { tokenStore.saveAccessToken(it) }
        return res
    }

    suspend fun logout() {
        runCatching { request<Unit>("POST", "/auth/logout", "{}") }
        tokenStore.clearAccessToken()
    }

    suspend fun getMe(): UserMe = request("GET", "/auth/me")

    suspend fun discoverInstitutes(city: String? = null): List<InstituteSummary> {
        val q = if (city.isNullOrBlank()) "" else "?city=$city"
        return request("GET", "/institutes/discover$q", authenticated = false)
    }

    suspend fun listCourses(): List<CourseDto> = request("GET", "/courses")

    suspend fun listEnquiries(): List<EnquiryDto> = request("GET", "/enquiries")

    suspend fun submitEnquiry(payload: EnquiryCreatePayload): EnquiryDto =
        request(
            "POST",
            "/enquiries",
            json.encodeToString(payload),
            idempotencyKey = UUID.randomUUID().toString()
        )

    suspend fun listDemoClasses(): List<DemoClassDto> = request("GET", "/demo-classes")

    suspend fun listNotifications(): List<NotificationDto> = request("GET", "/notifications")

    suspend fun markNotificationRead(id: String) {
        request<Unit>("PATCH", "/notifications/$id/read", "{}")
    }

    suspend fun listConsents(): List<ConsentDto> = request("GET", "/privacy/consent")

    suspend fun updateConsent(purposeCode: String, granted: Boolean) {
        request<Unit>(
            "POST",
            "/privacy/consent",
            """{"purpose_code":"$purposeCode","granted":$granted,"policy_version":"v1.0"}"""
        )
    }

    suspend fun linkGuardian(studentEmail: String, relationship: String = "PARENT") {
        request<Unit>(
            "POST",
            "/guardians/link",
            """{"student_email":"$studentEmail","relationship_type":"$relationship"}"""
        )
    }

    suspend fun listDevices(): List<DeviceDto> = request("GET", "/devices")

    suspend fun registerCurrentDevice(label: String) {
        val deviceId = tokenStore.getOrCreateDeviceRegistrationId()
        request<Unit>(
            "POST",
            "/devices/register",
            """{"device_registration_id":"$deviceId","device_label":"$label","platform":"ANDROID"}"""
        )
    }

    suspend fun getInstituteFeeAccount(): InstituteFeeAccountDto? =
        runCatching { request<InstituteFeeAccountDto?>("GET", "/autopay/institute-account") }.getOrNull()

    suspend fun getMyMandate(): StudentMandateDto? =
        runCatching { request<StudentMandateDto?>("GET", "/autopay/mandate") }.getOrNull()

    suspend fun saveMandate(payerUpiVpa: String, maxDailyInr: Double = 100.0): StudentMandateDto =
        request(
            "PUT",
            "/autopay/mandate",
            """{"payer_upi_vpa":"$payerUpiVpa","max_daily_inr":$maxDailyInr,"consent_granted":true}"""
        )

    suspend fun updateMandateStatus(status: String): StudentMandateDto =
        request("PATCH", "/autopay/mandate/status", """{"status":"$status"}""")

    suspend fun verifyMyAttendance(dateStr: String, status: String): DailyFeeDeductionDto =
        request(
            "POST",
            "/attendance/verify",
            """{"attendance_date":"$dateStr","status":"$status","verified_by_app":"Udaan Attendance Verifier"}"""
        )

    suspend fun getAutopayLedger(): LedgerResponseDto = request("GET", "/autopay/ledger")

    suspend fun listHolidays(): List<HolidayDto> =
        runCatching { request<List<HolidayDto>>("GET", "/autopay/holidays") }.getOrDefault(emptyList())

    suspend fun geofenceCheckIn(
        dateStr: String,
        latitude: Double,
        longitude: Double,
        wifiBssid: String,
        isMock: Boolean
    ): DailyFeeDeductionDto =
        request(
            "POST",
            "/attendance/geofence-checkin",
            """{"attendance_date":"$dateStr","latitude":$latitude,"longitude":$longitude,"wifi_bssid":"$wifiBssid","is_mock_location":$isMock}"""
        )

    suspend fun markHomeAbsent(dateStr: String): DailyFeeDeductionDto =
        request("POST", "/attendance/mark-home-absent", """{"attendance_date":"$dateStr"}""")

    suspend fun submitAttendanceDispute(dateStr: String, reason: String) {
        request<Unit>(
            "POST",
            "/attendance/disputes",
            """{"attendance_date":"$dateStr","reason":"$reason"}"""
        )
    }

    suspend fun getUpiIntent(amountInr: Double? = null): UpiIntentDto {
        val q = if (amountInr != null) "?amount_inr=$amountInr" else ""
        return request("GET", "/payments/upi-intent$q")
    }

    suspend fun confirmUpiMandate(
        txRef: String,
        upiTxnId: String? = null,
        approvalStatus: String = "SUCCESS"
    ): StudentMandateDto {
        val txnJson = if (upiTxnId.isNullOrBlank()) "null" else "\"${upiTxnId.replace("\"", "")}\""
        return request(
            "POST",
            "/autopay/mandate/confirm-upi",
            """{"tx_ref":"$txRef","upi_txn_id":$txnJson,"approval_status":"$approvalStatus"}"""
        )
    }

    suspend fun getParentStudents(): ParentStudentsResponseDto =
        request("GET", "/parent/students")

    suspend fun selectParentStudent(studentUserId: String) {
        request<Unit>("POST", "/parent/select-student", """{"student_user_id":"$studentUserId"}""")
    }

    suspend fun requestParentStudentChange(): RequestStudentChangeResponseDto =
        request("POST", "/parent/request-student-change", "{}")

    suspend fun confirmParentStudentChange(emailCode: String, newStudentUserId: String) {
        request<Unit>(
            "POST",
            "/parent/confirm-student-change",
            """{"email_code":"$emailCode","new_student_user_id":"$newStudentUserId"}"""
        )
    }

    suspend fun getParentStudentGrowth(): ParentStudentGrowthDto =
        request("GET", "/parent/student-growth")

    suspend fun parentPayPresent(
        billingDate: String,
        txRef: String,
        upiTxnId: String?,
        paymentMethod: String = "UPI"
    ) {
        val txnJson = if (upiTxnId.isNullOrBlank()) "null" else "\"${upiTxnId.replace("\"", "")}\""
        request<Unit>(
            "POST",
            "/parent/pay-present",
            """{"billing_date":"$billingDate","tx_ref":"$txRef","upi_txn_id":$txnJson,"payment_method":"$paymentMethod"}"""
        )
    }

    suspend fun getLatestAppVersion(): AppVersionDto =
        request("GET", "/app/version", authenticated = false)

    suspend fun getMyInstituteUi(): InstituteUiConfigDto =
        request("GET", "/institutes/my-ui")

    suspend fun submitErrorReport(payload: ErrorReportPayload) {
        request<Unit>(
            "POST",
            "/app/report-error",
            json.encodeToString(payload),
            authenticated = false
        )
    }

    suspend fun getStaffStudents(): List<StaffStudentAttendanceItemDto> =
        request("GET", "/autopay/staff/students")

    suspend fun staffMarkAttendance(studentUserId: String, status: String) {
        request<Unit>(
            "POST",
            "/autopay/staff/mark-attendance",
            """{"student_user_id":"$studentUserId","status":"$status"}"""
        )
    }
}
