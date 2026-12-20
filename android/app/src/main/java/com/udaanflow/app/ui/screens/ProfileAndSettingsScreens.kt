package com.udaanflow.app.ui.screens

import android.Manifest
import android.annotation.SuppressLint
import android.app.Activity
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.location.LocationManager
import android.net.Uri
import android.net.wifi.WifiManager
import android.os.Build
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.HelpOutline
import androidx.compose.material.icons.automirrored.filled.KeyboardArrowRight
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.core.content.ContextCompat
import com.udaanflow.app.data.*
import com.udaanflow.app.security.SecureScreenFlag
import com.udaanflow.app.ui.components.*
import com.udaanflow.app.ui.theme.Y2KColors
import kotlinx.coroutines.launch
import java.time.LocalDate
import java.time.YearMonth

@Composable
private fun ProfileMenuRow(
    icon: ImageVector,
    title: String,
    subtitle: String,
    onClick: () -> Unit
) {
    Y2KGlossyCard(modifier = Modifier.fillMaxWidth(), onClick = onClick) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(14.dp)
        ) {
            Box(
                modifier = Modifier
                    .size(40.dp)
                    .clip(RoundedCornerShape(12.dp))
                    .background(Y2KColors.ElectricBlue.copy(alpha = 0.16f)),
                contentAlignment = Alignment.Center
            ) {
                Icon(icon, contentDescription = title, tint = Y2KColors.SkyBlue)
            }
            Column(modifier = Modifier.weight(1f)) {
                Text(title, style = MaterialTheme.typography.titleMedium)
                Text(subtitle, style = MaterialTheme.typography.bodyMedium, fontSize = 12.sp)
            }
            Icon(
                Icons.AutoMirrored.Filled.KeyboardArrowRight,
                contentDescription = null,
                tint = Y2KColors.Slate
            )
        }
    }
}

// 13. Student Profile Screen (Clean Full-Width Cards & Avatar + Dark/Light Toggle)
@Composable
fun StudentProfileScreen(
    user: UserMe?,
    isDarkMode: Boolean,
    onToggleDarkMode: (Boolean) -> Unit,
    onOpenAutopay: () -> Unit,
    onOpenGuardianLink: () -> Unit,
    onOpenPrivacy: () -> Unit,
    onOpenSecurity: () -> Unit,
    onOpenHelp: () -> Unit,
    onLogout: () -> Unit
) {
    val initial = user?.fullName?.firstOrNull()?.uppercaseChar()?.toString() ?: "U"

    LazyColumn(
        modifier = Modifier.fillMaxSize().padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        item {
            Y2KGlossyCard(modifier = Modifier.fillMaxWidth()) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(14.dp)
                ) {
                    Box(
                        modifier = Modifier
                            .size(56.dp)
                            .clip(CircleShape)
                            .background(Y2KColors.ElectricBlue),
                        contentAlignment = Alignment.Center
                    ) {
                        Text(initial, color = Color.White, fontSize = 22.sp, fontWeight = FontWeight.Bold)
                    }
                    Column(modifier = Modifier.weight(1f)) {
                        Text(user?.fullName ?: "Student", style = MaterialTheme.typography.titleLarge)
                        Text(user?.email ?: "", style = MaterialTheme.typography.bodyMedium)
                        Spacer(Modifier.height(4.dp))
                        Y2KStatusPill(user?.role ?: "STUDENT")
                    }
                }
            }
        }
        item {
            Y2KGlossyCard(modifier = Modifier.fillMaxWidth()) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.SpaceBetween
                ) {
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                        Icon(
                            if (isDarkMode) Icons.Default.DarkMode else Icons.Default.LightMode,
                            contentDescription = "Theme",
                            tint = Y2KColors.SkyBlue
                        )
                        Column {
                            Text("Dark Mode", style = MaterialTheme.typography.titleMedium)
                            Text(
                                if (isDarkMode) "Dark theme enabled" else "Light cream theme enabled",
                                style = MaterialTheme.typography.bodyMedium,
                                fontSize = 12.sp
                            )
                        }
                    }
                    Switch(checked = isDarkMode, onCheckedChange = onToggleDarkMode)
                }
            }
        }
        item {
            ProfileMenuRow(
                icon = Icons.Default.AccountBalanceWallet,
                title = "Daily Fee Autopay & Calendar",
                subtitle = "UPI verification, ₹35.61/day autopay & holidays",
                onClick = onOpenAutopay
            )
        }
        item {
            ProfileMenuRow(
                icon = Icons.Default.SupervisorAccount,
                title = "Parent / Guardian Linking",
                subtitle = "Link parent account for admission updates",
                onClick = onOpenGuardianLink
            )
        }
        item {
            ProfileMenuRow(
                icon = Icons.Default.PrivacyTip,
                title = "Privacy & Consent Settings",
                subtitle = "Manage DPDP communication preferences",
                onClick = onOpenPrivacy
            )
        }
        item {
            ProfileMenuRow(
                icon = Icons.Default.Security,
                title = "Security Settings & Devices",
                subtitle = "Keystore protection & registered devices",
                onClick = onOpenSecurity
            )
        }
        item {
            ProfileMenuRow(
                icon = Icons.AutoMirrored.Filled.HelpOutline,
                title = "Help & Institute Support",
                subtitle = "Contact admission desk or privacy team",
                onClick = onOpenHelp
            )
        }
        item {
            Spacer(Modifier.height(4.dp))
            Y2KGlossyButton(
                text = "Sign Out",
                isPink = true,
                onClick = onLogout,
                modifier = Modifier.fillMaxWidth()
            )
        }
    }
}

// 14. Parent/Guardian Linking Screen
@Composable
fun ParentGuardianLinkingScreen(api: ApiClient) {
    val scope = rememberCoroutineScope()
    var studentEmail by remember { mutableStateOf("") }
    var statusMsg by remember { mutableStateOf<String?>(null) }

    Column(modifier = Modifier.fillMaxSize().padding(16.dp)) {
        Y2KGlossyCard(modifier = Modifier.fillMaxWidth()) {
            Text("Parent / Guardian Linking", style = MaterialTheme.typography.headlineMedium)
            Spacer(Modifier.height(6.dp))
            Text("Link a verified student account to view their admission status and manage guardian consent.", style = MaterialTheme.typography.bodyMedium)
            Spacer(Modifier.height(12.dp))
            statusMsg?.let { Text(it, color = Y2KColors.SafeGreen, fontWeight = FontWeight.Bold) }
            Y2KTextField(value = studentEmail, onValueChange = { studentEmail = it }, label = "Student Email")
            Spacer(Modifier.height(12.dp))
            Y2KGlossyButton(
                text = "Request Verification Link",
                modifier = Modifier.fillMaxWidth(),
                onClick = {
                    scope.launch {
                        runCatching { api.linkGuardian(studentEmail.trim()) }
                            .onSuccess { statusMsg = "Link request submitted for institute verification." }
                            .onFailure { statusMsg = it.message ?: "Request failed" }
                    }
                }
            )
        }
    }
}

// 15. Privacy & Consent Settings Screen
@Composable
fun PrivacyConsentSettingsScreen(api: ApiClient) {
    val scope = rememberCoroutineScope()
    var commConsent by remember { mutableStateOf(true) }
    var guardianUpdates by remember { mutableStateOf(true) }
    var msg by remember { mutableStateOf<String?>(null) }

    Column(modifier = Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Y2KGlossyCard(modifier = Modifier.fillMaxWidth()) {
            Text("Privacy & Consent Settings", style = MaterialTheme.typography.headlineMedium)
            Spacer(Modifier.height(6.dp))
            Text("Udaan Flow never uses student data for advertising or unrelated model training.", style = MaterialTheme.typography.bodyMedium)
            msg?.let { Text(it, color = Y2KColors.SafeGreen, fontWeight = FontWeight.Bold) }
            Spacer(Modifier.height(12.dp))
            Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                Text("Admission Updates & Alerts", modifier = Modifier.weight(1f))
                Switch(checked = commConsent, onCheckedChange = {
                    commConsent = it
                    scope.launch {
                        runCatching { api.updateConsent("COMMUNICATION", it) }
                            .onSuccess { msg = "Consent preference saved." }
                    }
                })
            }
            Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                Text("Guardian Progress Updates", modifier = Modifier.weight(1f))
                Switch(checked = guardianUpdates, onCheckedChange = {
                    guardianUpdates = it
                    scope.launch {
                        runCatching { api.updateConsent("GUARDIAN_UPDATES", it) }
                            .onSuccess { msg = "Consent preference saved." }
                    }
                })
            }
        }
    }
}

// 16. Security Settings Screen (Protected by FLAG_SECURE)
@Composable
fun SecuritySettingsScreen(api: ApiClient) {
    SecureScreenFlag()
    val scope = rememberCoroutineScope()
    var devices by remember { mutableStateOf<List<DeviceDto>>(emptyList()) }
    var label by remember { mutableStateOf("My Android Phone") }

    LaunchedEffect(Unit) {
        runCatching { api.listDevices() }.onSuccess { devices = it }
    }

    LazyColumn(modifier = Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        item {
            Y2KGlossyCard(modifier = Modifier.fillMaxWidth()) {
                Text("Security & Registered Devices", style = MaterialTheme.typography.headlineMedium)
                Spacer(Modifier.height(6.dp))
                Text("Session tokens are stored using Android Keystore AES256-GCM encryption.", style = MaterialTheme.typography.bodyMedium)
                Spacer(Modifier.height(10.dp))
                Y2KTextField(value = label, onValueChange = { label = it }, label = "Device Label")
                Spacer(Modifier.height(8.dp))
                Y2KGlossyButton(
                    text = "Register This Device",
                    modifier = Modifier.fillMaxWidth(),
                    onClick = {
                        scope.launch {
                            runCatching {
                                api.registerCurrentDevice(label.trim())
                                devices = api.listDevices()
                            }
                        }
                    }
                )
            }
        }
        items(devices) { d ->
            Y2KGlossyCard(modifier = Modifier.fillMaxWidth()) {
                Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                    Column {
                        Text(d.deviceLabel, style = MaterialTheme.typography.titleMedium)
                        Text(d.platform, style = MaterialTheme.typography.bodyMedium)
                    }
                    Y2KStatusPill(d.status)
                }
            }
        }
    }
}

// 17. Help & Support Screen
@Composable
fun HelpSupportScreen(onReportProblem: () -> Unit = {}) {
    Column(modifier = Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Y2KGlossyCard(modifier = Modifier.fillMaxWidth()) {
            Text("Help & Support", style = MaterialTheme.typography.headlineMedium)
            Spacer(Modifier.height(8.dp))
            Text("For admission corrections, account recovery, or guardian verification, contact your institute's admission desk.", style = MaterialTheme.typography.bodyMedium)
            Spacer(Modifier.height(8.dp))
            Text("Security & Privacy Contact: privacy@udaanflow.in", fontWeight = FontWeight.Bold, color = Y2KColors.SkyBlue)
            Spacer(Modifier.height(14.dp))
            Y2KGlossyButton(
                text = "Report a Problem / Bug",
                onClick = onReportProblem,
                modifier = Modifier.fillMaxWidth()
            )
        }
    }
}

// 18. Attendance-Gated Daily Fee Autopay + Holiday Calendar Screen
@Composable
fun AutopayAndAttendanceScreen(api: ApiClient) {
    SecureScreenFlag()
    val scope = rememberCoroutineScope()
    var feeAccount by remember { mutableStateOf<InstituteFeeAccountDto?>(null) }
    var mandate by remember { mutableStateOf<StudentMandateDto?>(null) }
    var ledger by remember { mutableStateOf(LedgerResponseDto()) }
    var holidays by remember { mutableStateOf<List<HolidayDto>>(emptyList()) }
    var upiVpa by remember { mutableStateOf("") }
    var statusMsg by remember { mutableStateOf<String?>(null) }
    var errorMsg by remember { mutableStateOf<String?>(null) }

    fun refresh() {
        scope.launch {
            feeAccount = api.getInstituteFeeAccount()
            mandate = api.getMyMandate()
            mandate?.let { upiVpa = it.payerUpiVpa }
            runCatching { api.getAutopayLedger() }.onSuccess { ledger = it }
            holidays = api.listHolidays()
        }
    }

    LaunchedEffect(Unit) { refresh() }

    val dailyRate = feeAccount?.dailyFeeInr ?: 35.61
    val currentMonth = YearMonth.now()
    val daysInMonth = currentMonth.lengthOfMonth()
    val holidayDates = holidays.filter { it.excludeForAllStudents }.map { it.holidayDate }.toSet()
    val ledgerByDate = ledger.entries.associateBy { it.billingDate }

    LazyColumn(
        modifier = Modifier.fillMaxSize().padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        item {
            Y2KGlossyCard(modifier = Modifier.fillMaxWidth()) {
                Text("Daily Fee Autopay", style = MaterialTheme.typography.headlineMedium)
                Spacer(Modifier.height(4.dp))
                Text(
                    "Auto-set at ₹${"%.2f".format(dailyRate)}/day. Holidays & Absent days are excluded (₹0.00).",
                    style = MaterialTheme.typography.bodyMedium
                )
                Spacer(Modifier.height(10.dp))
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween
                ) {
                    Column {
                        Text("Total Paid", fontSize = 11.sp, color = Y2KColors.Slate)
                        Text("₹${"%.2f".format(ledger.totalDebitedInr)}", color = Y2KColors.SafeGreen, fontWeight = FontWeight.Bold, fontSize = 18.sp)
                    }
                    Column {
                        Text("Present", fontSize = 11.sp, color = Y2KColors.Slate)
                        Text("${ledger.presentDays}d", color = Y2KColors.Ink, fontWeight = FontWeight.Bold, fontSize = 18.sp)
                    }
                    Column {
                        Text("Absent", fontSize = 11.sp, color = Y2KColors.Slate)
                        Text("${ledger.absentSkippedDays}d", color = Y2KColors.Slate, fontWeight = FontWeight.Bold, fontSize = 18.sp)
                    }
                    Column {
                        Text("Holidays", fontSize = 11.sp, color = Y2KColors.Slate)
                        Text("${ledger.holidayExcludedDays}d", color = Y2KColors.CoralAccent, fontWeight = FontWeight.Bold, fontSize = 18.sp)
                    }
                }
            }
        }

        // Simple UPI ID Verification -> Opens UPI App to Enable Real Autopay
        item {
            val payContext = LocalContext.current
            var pendingTxRef by remember { mutableStateOf<String?>(null) }

            val upiAppLauncher = rememberLauncherForActivityResult(
                ActivityResultContracts.StartActivityForResult()
            ) { result ->
                val rawResp = result.data?.getStringExtra("response").orEmpty()
                val params = rawResp.split("&")
                    .mapNotNull { part ->
                        val kv = part.split("=", limit = 2)
                        if (kv.size == 2) kv[0].trim().lowercase() to kv[1].trim() else null
                    }
                    .toMap()
                val upiStatus = params["status"]?.uppercase().orEmpty()
                val respCode = params["responsecode"].orEmpty()
                val upiTxnId = params["txnid"] ?: params["approvalrefno"]
                val isSuccess = result.resultCode == Activity.RESULT_OK &&
                    upiStatus != "FAILURE" &&
                    upiStatus != "FAILED" &&
                    (upiStatus == "SUCCESS" || respCode == "00" || rawResp.isBlank())

                val txRef = pendingTxRef
                if (isSuccess && txRef != null) {
                    scope.launch {
                        errorMsg = null
                        runCatching { api.confirmUpiMandate(txRef, upiTxnId, "SUCCESS") }
                            .onSuccess {
                                statusMsg = "UPI Autopay enabled (${it.mandateRef})! Attendance check-in is now unlocked."
                                pendingTxRef = null
                                refresh()
                            }
                            .onFailure { errorMsg = it.message ?: "Failed to confirm UPI Autopay." }
                    }
                } else {
                    errorMsg = "UPI payment was cancelled or failed. Complete UPI authorization to enable Autopay & unlock Attendance."
                }
            }

            fun openUpiAppForVerification() {
                scope.launch {
                    errorMsg = null
                    runCatching { api.getUpiIntent(dailyRate) }
                        .onSuccess { upi ->
                            pendingTxRef = upi.txRef
                            val intent = Intent(Intent.ACTION_VIEW, Uri.parse(upi.upiUri))
                            runCatching { upiAppLauncher.launch(intent) }
                                .onFailure {
                                    errorMsg = "No UPI app found on this device (Payee: ${upi.payeeVpa}). Install GPay/PhonePe/Paytm/FamPay."
                                }
                        }
                        .onFailure { errorMsg = it.message ?: "Unable to launch UPI app" }
                }
            }

            Y2KGlossyCard(modifier = Modifier.fillMaxWidth()) {
                Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                    Text("UPI Autopay Verification", style = MaterialTheme.typography.titleMedium)
                    mandate?.let { Y2KStatusPill(it.status) }
                }
                Spacer(Modifier.height(4.dp))
                Text(
                    "Enter your UPI ID, verify it in your UPI app (₹${"%.2f".format(dailyRate)}/day), and enable Autopay to unlock Attendance.",
                    style = MaterialTheme.typography.bodyMedium,
                    fontSize = 12.sp
                )
                Spacer(Modifier.height(8.dp))
                statusMsg?.let { Text(it, color = Y2KColors.SafeGreen, fontWeight = FontWeight.SemiBold) }
                errorMsg?.let { Text(it, color = Color(0xFFFB7185), fontWeight = FontWeight.SemiBold) }
                Y2KTextField(value = upiVpa, onValueChange = { upiVpa = it }, label = "Your UPI ID (e.g. gagan@okaxis)")
                Spacer(Modifier.height(10.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Y2KGlossyButton(
                        text = if (mandate == null) "Verify & Open UPI App" else "Update & Open UPI App",
                        modifier = Modifier.weight(1f),
                        onClick = {
                            val clean = upiVpa.trim()
                            if (!Regex("^[a-zA-Z0-9._-]{2,64}@[a-zA-Z0-9]{2,32}$").matches(clean)) {
                                errorMsg = "Enter a valid UPI ID (e.g. name@okaxis or 9876543210@fam)."
                                return@Y2KGlossyButton
                            }
                            scope.launch {
                                errorMsg = null
                                runCatching {
                                    api.saveMandate(clean, 100.0)
                                }.onSuccess {
                                    statusMsg = "UPI ID saved. Opening your UPI app to authorize Autopay..."
                                    refresh()
                                    openUpiAppForVerification()
                                }.onFailure { errorMsg = it.message ?: "Invalid UPI ID" }
                            }
                        }
                    )
                    if (mandate != null && mandate?.status != "PENDING_VERIFICATION") {
                        val nextState = if (mandate?.status == "ACTIVE") "PAUSED" else "ACTIVE"
                        Y2KGlossyButton(
                            text = if (nextState == "PAUSED") "Pause" else "Resume",
                            isPink = true,
                            onClick = {
                                scope.launch {
                                    runCatching { api.updateMandateStatus(nextState) }.onSuccess {
                                        statusMsg = "Autopay $nextState."
                                        refresh()
                                    }
                                }
                            }
                        )
                    }
                }
                Spacer(Modifier.height(10.dp))
                Y2KGlossyButton(
                    text = if (mandate?.status == "PENDING_VERIFICATION") {
                        "Complete UPI App Authorization (₹${"%.2f".format(dailyRate)})"
                    } else {
                        "Pay ₹${"%.2f".format(dailyRate)} via UPI App (GPay / PhonePe)"
                    },
                    isPink = true,
                    modifier = Modifier.fillMaxWidth(),
                    onClick = { openUpiAppForVerification() }
                )
                if (!feeAccount?.paymentQrData.isNullOrBlank()) {
                    var showStudentQr by remember { mutableStateOf(false) }
                    Spacer(Modifier.height(8.dp))
                    Y2KGlossyButton(
                        text = if (showStudentQr) "Hide Institute QR Code" else "Show Institute Payment QR Code",
                        modifier = Modifier.fillMaxWidth(),
                        onClick = { showStudentQr = !showStudentQr }
                    )
                    if (showStudentQr) {
                        Spacer(Modifier.height(10.dp))
                        Box(modifier = Modifier.fillMaxWidth(), contentAlignment = Alignment.Center) {
                            InstituteQrImage(feeAccount?.paymentQrData!!)
                        }
                    }
                }
            }
        }

        // Monthly Holiday & Attendance Calendar Grid
        item {
            Y2KGlossyCard(modifier = Modifier.fillMaxWidth()) {
                Text("${currentMonth.month.name.lowercase().replaceFirstChar { it.uppercase() }} ${currentMonth.year} Calendar", style = MaterialTheme.typography.titleMedium)
                Spacer(Modifier.height(4.dp))
                Text("Gold = Owner-Approved Holiday (₹0) • Green = Present • Gray = Absent", fontSize = 11.sp, color = Y2KColors.Slate)
                Spacer(Modifier.height(10.dp))
                val weeks = (1..daysInMonth).chunked(7)
                Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    weeks.forEach { week ->
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.spacedBy(6.dp)
                        ) {
                            for (day in week) {
                                val dateStr = currentMonth.atDay(day).toString()
                                val entry = ledgerByDate[dateStr]
                                val isHoliday = holidayDates.contains(dateStr) || entry?.status == "SKIPPED_HOLIDAY"
                                val cellBg = when {
                                    isHoliday -> Y2KColors.CoralAccent
                                    entry?.status == "DEBITED" -> Y2KColors.LavenderAccent
                                    entry?.status == "SKIPPED_ABSENT" -> Color(0xFFE5E7EB)
                                    else -> Y2KColors.SandPill
                                }
                                val cellTextColor = if (isHoliday || entry?.status == "DEBITED") Color.White else Y2KColors.Ink
                                Box(
                                    modifier = Modifier
                                        .weight(1f)
                                        .height(34.dp)
                                        .clip(RoundedCornerShape(8.dp))
                                        .background(cellBg),
                                    contentAlignment = Alignment.Center
                                ) {
                                    Text("$day", fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = cellTextColor)
                                }
                            }
                            repeat(7 - week.size) {
                                Spacer(modifier = Modifier.weight(1f))
                            }
                        }
                    }
                }
            }
        }

        // Smart Coaching Check-In (Unlocked ONLY after UPI ID is verified & Autopay is ACTIVE)
        if (mandate?.status != "ACTIVE") {
            item {
                Y2KGlossyCard(modifier = Modifier.fillMaxWidth()) {
                    Text("Attendance Locked", style = MaterialTheme.typography.titleMedium)
                    Spacer(Modifier.height(4.dp))
                    Text(
                        "Verify your UPI ID and complete Autopay authorization in your UPI app above to unlock Coaching Check-In & Attendance.",
                        style = MaterialTheme.typography.bodyMedium,
                        fontSize = 12.sp
                    )
                }
            }
        } else {
        item {
            val context = LocalContext.current
            var disputeReason by remember { mutableStateOf("") }

            @SuppressLint("MissingPermission")
            fun performGeoWifiCheckIn() {
                scope.launch {
                    errorMsg = null
                    val lm = context.getSystemService(Context.LOCATION_SERVICE) as LocationManager
                    val loc = lm.getLastKnownLocation(LocationManager.GPS_PROVIDER)
                        ?: lm.getLastKnownLocation(LocationManager.NETWORK_PROVIDER)
                    if (loc == null) {
                        errorMsg = "Unable to read GPS location. Turn on Location or request staff verification below."
                        return@launch
                    }
                    @Suppress("DEPRECATION")
                    val isMock = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) loc.isMock else loc.isFromMockProvider
                    val wm = context.applicationContext.getSystemService(Context.WIFI_SERVICE) as WifiManager
                    @Suppress("DEPRECATION")
                    val bssid = wm.connectionInfo?.bssid.orEmpty()
                    runCatching {
                        api.geofenceCheckIn(LocalDate.now().toString(), loc.latitude, loc.longitude, bssid, isMock)
                    }.onSuccess {
                        statusMsg = "Checked in at coaching: ₹${"%.2f".format(it.amountInr)} (${it.status})."
                        refresh()
                    }.onFailure {
                        errorMsg = it.message ?: "Check-in failed"
                    }
                }
            }

            val permLauncher = rememberLauncherForActivityResult(
                ActivityResultContracts.RequestPermission()
            ) { granted ->
                if (granted) performGeoWifiCheckIn()
                else errorMsg = "Location permission is required to verify 50m coaching presence."
            }

            Y2KGlossyCard(modifier = Modifier.fillMaxWidth()) {
                Text("Coaching Check-In (50m GPS + Wi-Fi)", style = MaterialTheme.typography.titleMedium)
                Spacer(Modifier.height(4.dp))
                Text(
                    "Connect to coaching Wi-Fi within 50m to check in. If you are at home, mark Absent (₹0).",
                    style = MaterialTheme.typography.bodyMedium,
                    fontSize = 12.sp
                )
                Spacer(Modifier.height(10.dp))
                Y2KGlossyButton(
                    text = "Check In at Coaching",
                    modifier = Modifier.fillMaxWidth(),
                    onClick = {
                        val hasPerm = ContextCompat.checkSelfPermission(
                            context, Manifest.permission.ACCESS_FINE_LOCATION
                        ) == PackageManager.PERMISSION_GRANTED
                        if (hasPerm) performGeoWifiCheckIn()
                        else permLauncher.launch(Manifest.permission.ACCESS_FINE_LOCATION)
                    }
                )
                Spacer(Modifier.height(8.dp))
                Y2KGlossyButton(
                    text = "I'm at Home / Absent Today (₹0)",
                    isPink = true,
                    modifier = Modifier.fillMaxWidth(),
                    onClick = {
                        scope.launch {
                            errorMsg = null
                            runCatching { api.markHomeAbsent(LocalDate.now().toString()) }
                                .onSuccess {
                                    statusMsg = "Marked Absent today. ₹0.00 deducted."
                                    refresh()
                                }
                                .onFailure { errorMsg = it.message }
                        }
                    }
                )
                Spacer(Modifier.height(12.dp))
                Y2KTextField(
                    value = disputeReason,
                    onValueChange = { disputeReason = it },
                    label = "At coaching but Wi-Fi/GPS failed? Reason..."
                )
                Spacer(Modifier.height(8.dp))
                Y2KGlossyButton(
                    text = "Request Staff Verification",
                    isPink = true,
                    modifier = Modifier.fillMaxWidth(),
                    onClick = {
                        if (disputeReason.trim().length < 3) {
                            errorMsg = "Enter a short reason for staff verification."
                            return@Y2KGlossyButton
                        }
                        scope.launch {
                            errorMsg = null
                            runCatching {
                                api.submitAttendanceDispute(LocalDate.now().toString(), disputeReason.trim())
                            }.onSuccess {
                                disputeReason = ""
                                statusMsg = "Verification request sent to coaching staff."
                            }.onFailure { errorMsg = it.message }
                        }
                    }
                )
            }
        }
        }

        if (holidays.isNotEmpty()) {
            item { Text("Institute Holiday Schedule", style = MaterialTheme.typography.titleMedium) }
            items(holidays) { h ->
                Y2KGlossyCard(modifier = Modifier.fillMaxWidth()) {
                    Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                        Column {
                            Text(h.title, style = MaterialTheme.typography.titleMedium)
                            Text(h.holidayDate, style = MaterialTheme.typography.bodyMedium)
                        }
                        Y2KStatusPill(h.status)
                    }
                }
            }
        }

        item { Text("Daily Fee & Attendance Ledger", style = MaterialTheme.typography.titleMedium) }
        items(ledger.entries) { entry ->
            Y2KGlossyCard(modifier = Modifier.fillMaxWidth()) {
                Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                    Column {
                        Text(entry.billingDate, style = MaterialTheme.typography.titleMedium)
                        Text("Amount: ₹${"%.2f".format(entry.amountInr)}", color = Y2KColors.SafeGreen, fontWeight = FontWeight.Bold)
                    }
                    Y2KStatusPill(entry.status)
                }
            }
        }
    }
}
