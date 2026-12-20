package com.udaanflow.app.ui.screens

import android.app.Activity
import android.content.Intent
import android.graphics.BitmapFactory
import android.net.Uri
import android.util.Base64
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Lock
import androidx.compose.material.icons.filled.Notifications
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.udaanflow.app.R
import com.udaanflow.app.data.*
import com.udaanflow.app.security.SecureScreenFlag
import com.udaanflow.app.ui.components.*
import com.udaanflow.app.ui.theme.Y2KColors
import kotlinx.coroutines.launch
import java.time.LocalDate

// 7. Student Home Screen (Exact White/Cream Photo UI adapted for Udaan Flow)
@Composable
fun StudentHomeScreen(
    api: ApiClient,
    user: UserMe?,
    onAddEnquiry: () -> Unit,
    onViewEnquiries: () -> Unit,
    onViewSchedule: () -> Unit,
    onOpenNotifications: () -> Unit,
    onOpenAutopay: () -> Unit,
    onViewCourse: (CourseDto) -> Unit
) {
    var enquiries by remember { mutableStateOf<List<EnquiryDto>>(emptyList()) }
    var courses by remember { mutableStateOf<List<CourseDto>>(emptyList()) }
    var demos by remember { mutableStateOf<List<DemoClassDto>>(emptyList()) }
    var ledger by remember { mutableStateOf(LedgerResponseDto()) }
    var instUi by remember { mutableStateOf<InstituteUiConfigDto?>(null) }
    val ctx = LocalContext.current

    LaunchedEffect(Unit) {
        runCatching { api.listEnquiries() }.onSuccess { enquiries = it }
        runCatching { api.listCourses() }.onSuccess { courses = it }
        runCatching { api.listDemoClasses() }.onSuccess { demos = it }
        runCatching { api.getAutopayLedger() }.onSuccess { ledger = it }
        runCatching { api.getMyInstituteUi() }.onSuccess { instUi = it }
    }

    val customAccent = remember(instUi?.accentHex) {
        runCatching {
            Color(android.graphics.Color.parseColor(instUi?.accentHex ?: "#2563EB"))
        }.getOrElse { Color(0xFF2563EB) }
    }

    LazyColumn(
        modifier = Modifier.fillMaxSize().padding(horizontal = 18.dp, vertical = 14.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        // Top Bar: HOME + Bell + Brand Logo
        item {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                val headerText = instUi?.brandTitle?.takeIf { it.isNotBlank() }
                    ?: instUi?.instituteName?.takeIf { it.isNotBlank() }
                    ?: "HOME"
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                    Text(headerText, fontSize = 18.sp, fontWeight = FontWeight.SemiBold, color = Y2KColors.Ink)
                    instUi?.heroBadge?.takeIf { it.isNotBlank() }?.let { badge ->
                        Box(
                            modifier = Modifier
                                .clip(RoundedCornerShape(999.dp))
                                .background(customAccent)
                                .padding(horizontal = 8.dp, vertical = 3.dp)
                        ) {
                            Text(badge, fontSize = 10.sp, fontWeight = FontWeight.Bold, color = Color.White)
                        }
                    }
                }
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp), verticalAlignment = Alignment.CenterVertically) {
                    Box(
                        modifier = Modifier
                            .size(40.dp)
                            .clip(CircleShape)
                            .background(Y2KColors.CardBg)
                            .border(1.dp, Y2KColors.CardBorder, CircleShape)
                            .clickable { onOpenNotifications() },
                        contentAlignment = Alignment.Center
                    ) {
                        Icon(Icons.Default.Notifications, contentDescription = "Alerts", tint = Y2KColors.Ink, modifier = Modifier.size(20.dp))
                    }
                    Image(
                        painter = painterResource(id = R.drawable.ic_brand_logo),
                        contentDescription = "Udaan Flow Logo",
                        contentScale = ContentScale.Crop,
                        modifier = Modifier
                            .size(40.dp)
                            .clip(CircleShape)
                            .border(1.dp, Y2KColors.CardBorder, CircleShape)
                    )
                }
            }
        }

        // Institute-Scoped Custom UI Banner & Notice (only visible for this registered institute)
        instUi?.let { ui ->
            if (ui.welcomeBanner.isNotBlank() || ui.customNotice.isNotBlank() || ui.customCtaLabel.isNotBlank()) {
                item {
                    Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                        if (ui.welcomeBanner.isNotBlank()) {
                            Box(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .clip(RoundedCornerShape(16.dp))
                                    .background(customAccent)
                                    .padding(horizontal = 16.dp, vertical = 12.dp)
                            ) {
                                Text(ui.welcomeBanner, color = Color.White, fontSize = 13.sp, fontWeight = FontWeight.SemiBold)
                            }
                        }
                        if (ui.customNotice.isNotBlank()) {
                            Box(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .clip(RoundedCornerShape(16.dp))
                                    .background(Y2KColors.CardBg)
                                    .border(1.dp, Y2KColors.CardBorder, RoundedCornerShape(16.dp))
                                    .padding(14.dp)
                            ) {
                                Column {
                                    Text("INSTITUTE NOTICE", fontSize = 10.sp, fontWeight = FontWeight.Bold, color = customAccent)
                                    Spacer(modifier = Modifier.height(4.dp))
                                    Text(ui.customNotice, fontSize = 13.sp, color = Y2KColors.Ink)
                                }
                            }
                        }
                        if (ui.customCtaLabel.isNotBlank()) {
                            Box(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .clip(RoundedCornerShape(14.dp))
                                    .background(customAccent)
                                    .clickable {
                                        val url = ui.customCtaUrl.trim()
                                        if (url.startsWith("http://") || url.startsWith("https://")) {
                                            runCatching {
                                                ctx.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url)))
                                            }
                                        }
                                    }
                                    .padding(vertical = 11.dp),
                                contentAlignment = Alignment.Center
                            ) {
                                Text(ui.customCtaLabel, color = Color.White, fontSize = 13.sp, fontWeight = FontWeight.Bold)
                            }
                        }
                    }
                }
            }
        }

        // Title + "Autopay Hub" Pill (matching "Compliance Monitor" + "Go to Hub")
        item {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Column {
                    Text("Admission", fontSize = 26.sp, fontWeight = FontWeight.Medium, color = Y2KColors.Ink)
                    Text("Monitor", fontSize = 26.sp, fontWeight = FontWeight.Medium, color = Y2KColors.Ink)
                }
                Box(
                    modifier = Modifier
                        .clip(CircleShape)
                        .background(Y2KColors.CardBg)
                        .border(1.dp, Y2KColors.CardBorder, CircleShape)
                        .clickable { onOpenAutopay() }
                        .padding(horizontal = 18.dp, vertical = 10.dp)
                ) {
                    Text("Autopay Hub", fontSize = 13.sp, fontWeight = FontWeight.SemiBold, color = Y2KColors.Ink)
                }
            }
        }

        // Main Benchmark Card (matching "EMPLOYEE RISK STATUS" + colored horizontal pills)
        item {
            Y2KGlossyCard(modifier = Modifier.fillMaxWidth()) {
                Text("ADMISSION & FEE STATUS", fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = Y2KColors.Slate)
                Spacer(Modifier.height(6.dp))
                Text(
                    "₹${"%.2f".format(ledger.totalDebitedInr)} Paid",
                    fontSize = 26.sp,
                    fontWeight = FontWeight.Medium,
                    color = Y2KColors.Ink
                )
                Spacer(Modifier.height(14.dp))
                val bars = listOf(
                    Triple("Present Days", "${ledger.presentDays}d", Y2KColors.LimeAccent),
                    Triple("Active Enquiries", "${enquiries.size}", Y2KColors.SkyAccent),
                    Triple("Demo Classes", "${demos.size}", Y2KColors.LavenderAccent),
                    Triple("Holidays Excluded", "${ledger.holidayExcludedDays}d", Y2KColors.PinkAccent)
                )
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    bars.forEach { (label, valText, pillColor) ->
                        Row(
                            modifier = Modifier
                                .fillMaxWidth()
                                .clip(RoundedCornerShape(14.dp))
                                .background(Y2KColors.CanvasTop)
                                .padding(horizontal = 14.dp, vertical = 10.dp),
                            horizontalArrangement = Arrangement.SpaceBetween,
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Text(label, fontSize = 13.sp, color = Y2KColors.Slate, fontWeight = FontWeight.Medium)
                            Box(
                                modifier = Modifier
                                    .clip(CircleShape)
                                    .background(pillColor)
                                    .padding(horizontal = 10.dp, vertical = 3.dp)
                            ) {
                                Text(valText, fontSize = 11.sp, fontWeight = FontWeight.Bold, color = Y2KColors.Ink)
                            }
                        }
                    }
                }
            }
        }

        // Quick Action Cards (matching "Review" / "Missing a background Check" cards)
        item {
            Y2KGlossyCard(modifier = Modifier.fillMaxWidth(), onClick = onAddEnquiry) {
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    Text("Enquiry", color = Y2KColors.SafeGreen, fontWeight = FontWeight.Bold, fontSize = 13.sp)
                    Column(modifier = Modifier.weight(1f)) {
                        Text("Submit New Admission Enquiry", fontWeight = FontWeight.SemiBold, color = Y2KColors.Ink, fontSize = 14.sp)
                        Text("Apply to any course at your institute", fontSize = 12.sp, color = Y2KColors.Slate)
                    }
                }
            }
        }

        item {
            Y2KGlossyCard(modifier = Modifier.fillMaxWidth(), onClick = onViewSchedule) {
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    Text("Demos", color = Y2KColors.SkyBlue, fontWeight = FontWeight.Bold, fontSize = 13.sp)
                    Column(modifier = Modifier.weight(1f)) {
                        Text("View Demo Class Schedule", fontWeight = FontWeight.SemiBold, color = Y2KColors.Ink, fontSize = 14.sp)
                        Text("Check upcoming offline & online sessions", fontSize = 12.sp, color = Y2KColors.Slate)
                    }
                }
            }
        }

        // Course Carousel
        item {
            Text("Explore Courses", style = MaterialTheme.typography.titleMedium)
            Spacer(Modifier.height(8.dp))
            LazyRow(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                items(courses) { course ->
                    Y2KGlossyCard(modifier = Modifier.width(205.dp), onClick = { onViewCourse(course) }) {
                        Text(course.code, color = Y2KColors.SafeGreen, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                        Spacer(Modifier.height(2.dp))
                        Text(course.title, style = MaterialTheme.typography.titleMedium, maxLines = 1)
                        Text("${course.durationMonths} months", style = MaterialTheme.typography.bodyMedium)
                    }
                }
            }
        }
    }
}

// 8. Admission Enquiry Form Screen
@Composable
fun AdmissionEnquiryFormScreen(
    api: ApiClient,
    onSubmitted: () -> Unit
) {
    val scope = rememberCoroutineScope()
    var studentName by remember { mutableStateOf("") }
    var phone by remember { mutableStateOf("") }
    var email by remember { mutableStateOf("") }
    var guardianPhone by remember { mutableStateOf("") }
    var notes by remember { mutableStateOf("") }
    var error by remember { mutableStateOf<String?>(null) }
    var submitting by remember { mutableStateOf(false) }

    LazyColumn(modifier = Modifier.fillMaxSize().padding(16.dp)) {
        item {
            Y2KGlossyCard {
                Text("Submit Admission Enquiry", style = MaterialTheme.typography.headlineMedium)
                Spacer(Modifier.height(6.dp))
                Text(
                    "Only necessary contact details are collected to process your coaching admission enquiry.",
                    style = MaterialTheme.typography.bodyMedium
                )
                Spacer(Modifier.height(12.dp))
                error?.let { Text(it, color = Y2KColors.DeepPink, fontWeight = FontWeight.Bold) }
                Y2KTextField(value = studentName, onValueChange = { studentName = it }, label = "Student Name *")
                Spacer(Modifier.height(8.dp))
                Y2KTextField(value = phone, onValueChange = { phone = it }, label = "Contact Phone *")
                Spacer(Modifier.height(8.dp))
                Y2KTextField(value = email, onValueChange = { email = it }, label = "Email (optional)")
                Spacer(Modifier.height(8.dp))
                Y2KTextField(value = guardianPhone, onValueChange = { guardianPhone = it }, label = "Guardian Phone (if minor)")
                Spacer(Modifier.height(8.dp))
                Y2KTextField(value = notes, onValueChange = { notes = it }, label = "Preferred Batch / Notes", singleLine = false)
                Spacer(Modifier.height(14.dp))
                Y2KGlossyButton(
                    text = if (submitting) "Submitting..." else "Submit Enquiry",
                    enabled = !submitting,
                    modifier = Modifier.fillMaxWidth(),
                    onClick = {
                        scope.launch {
                            submitting = true
                            error = null
                            runCatching {
                                api.submitEnquiry(
                                    EnquiryCreatePayload(
                                        studentName = studentName.trim(),
                                        contactPhone = phone.trim(),
                                        contactEmail = email.trim().ifBlank { null },
                                        guardianContact = guardianPhone.trim().ifBlank { null },
                                        notes = notes.trim()
                                    )
                                )
                            }.onSuccess { onSubmitted() }
                                .onFailure { error = it.message ?: "Unable to submit enquiry" }
                            submitting = false
                        }
                    }
                )
            }
        }
    }
}

// 9. Enquiry Status Screen
@Composable
fun EnquiryStatusScreen(api: ApiClient, onAddEnquiry: () -> Unit) {
    var enquiries by remember { mutableStateOf<List<EnquiryDto>>(emptyList()) }
    LaunchedEffect(Unit) {
        runCatching { api.listEnquiries() }.onSuccess { enquiries = it }
    }
    LazyColumn(modifier = Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item {
            Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                Text("Enquiry Status", style = MaterialTheme.typography.headlineMedium)
                Y2KGlossyButton(text = "+ New", onClick = onAddEnquiry)
            }
        }
        items(enquiries) { enq ->
            Y2KGlossyCard {
                Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                    Column(modifier = Modifier.weight(1f)) {
                        Text(enq.studentName, style = MaterialTheme.typography.titleMedium)
                        Text("Source: ${enq.source}", style = MaterialTheme.typography.bodyMedium)
                        enq.nextFollowUpDate?.let { Text("Next follow-up: $it", fontSize = 12.sp, color = Y2KColors.ElectricBlue) }
                    }
                    Y2KStatusPill(enq.status)
                }
            }
        }
        if (enquiries.isEmpty()) {
            item {
                Y2KGlossyCard { Text("No enquiries submitted yet. Tap + New to get started.", style = MaterialTheme.typography.bodyMedium) }
            }
        }
    }
}

// 10. Course Details Screen
@Composable
fun CourseDetailsScreen(course: CourseDto, onApply: () -> Unit) {
    Column(modifier = Modifier.fillMaxSize().padding(16.dp)) {
        Y2KGlossyCard {
            Text(course.code, color = Y2KColors.ElectricBlue, fontWeight = FontWeight.Bold)
            Spacer(Modifier.height(4.dp))
            Text(course.title, style = MaterialTheme.typography.headlineMedium)
            Spacer(Modifier.height(8.dp))
            Text("Duration: ${course.durationMonths} months", fontWeight = FontWeight.SemiBold)
            Spacer(Modifier.height(8.dp))
            Text(course.description.ifBlank { "Comprehensive coaching program." }, style = MaterialTheme.typography.bodyMedium)
            Spacer(Modifier.height(16.dp))
            Y2KGlossyButton(text = "Enquire for this Course", onClick = onApply, modifier = Modifier.fillMaxWidth())
        }
    }
}

// 11. Demo-Class Schedule Screen
@Composable
fun DemoClassScheduleScreen(api: ApiClient) {
    var demos by remember { mutableStateOf<List<DemoClassDto>>(emptyList()) }
    LaunchedEffect(Unit) {
        runCatching { api.listDemoClasses() }.onSuccess { demos = it }
    }
    LazyColumn(modifier = Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item { Text("Demo Class Schedule", style = MaterialTheme.typography.headlineMedium) }
        items(demos) { demo ->
            Y2KGlossyCard {
                Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                    Column {
                        Text(demo.title, style = MaterialTheme.typography.titleMedium)
                        Text("${demo.mode} • ${demo.scheduledAt}", style = MaterialTheme.typography.bodyMedium)
                    }
                    Y2KStatusPill(demo.status)
                }
            }
        }
        if (demos.isEmpty()) {
            item { Y2KGlossyCard { Text("No demo classes scheduled yet.", style = MaterialTheme.typography.bodyMedium) } }
        }
    }
}

// 12. Notifications Screen (Privacy-Safe Payloads)
@Composable
fun NotificationsScreen(api: ApiClient) {
    val scope = rememberCoroutineScope()
    var itemsList by remember { mutableStateOf<List<NotificationDto>>(emptyList()) }

    LaunchedEffect(Unit) {
        runCatching { api.listNotifications() }.onSuccess { itemsList = it }
    }

    LazyColumn(modifier = Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item { Text("Notifications", style = MaterialTheme.typography.headlineMedium) }
        items(itemsList) { notif ->
            Y2KGlossyCard(onClick = {
                scope.launch {
                    runCatching { api.markNotificationRead(notif.id) }
                    itemsList = itemsList.map { if (it.id == notif.id) it.copy(isRead = true) else it }
                }
            }) {
                Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                    Text(notif.title, style = MaterialTheme.typography.titleMedium)
                    if (!notif.isRead) Y2KStatusPill("NEW")
                }
                Spacer(Modifier.height(4.dp))
                Text(notif.body, style = MaterialTheme.typography.bodyMedium)
            }
        }
        if (itemsList.isEmpty()) {
            item { Y2KGlossyCard { Text("You are all caught up.", style = MaterialTheme.typography.bodyMedium) } }
        }
    }
}

@Composable
fun InstituteQrImage(qrDataUrl: String) {
    val bmp = remember(qrDataUrl) {
        runCatching {
            val base64Part = qrDataUrl.substringAfter("base64,", qrDataUrl)
            val bytes = Base64.decode(base64Part, Base64.DEFAULT)
            BitmapFactory.decodeByteArray(bytes, 0, bytes.size)
        }.getOrNull()
    }
    if (bmp != null) {
        Image(
            bitmap = bmp.asImageBitmap(),
            contentDescription = "Institute Payment QR Code",
            modifier = Modifier
                .size(200.dp)
                .clip(RoundedCornerShape(16.dp))
                .background(Color.White)
                .padding(8.dp),
            contentScale = ContentScale.Fit
        )
    }
}

// 19. Dedicated Parent Portal Screen (Distinct from Student Home)
@Composable
fun ParentHomeScreen(
    api: ApiClient,
    user: UserMe?,
    onOpenNotifications: () -> Unit
) {
    SecureScreenFlag()
    val scope = rememberCoroutineScope()
    val context = LocalContext.current

    var studentsResp by remember { mutableStateOf(ParentStudentsResponseDto()) }
    var growth by remember { mutableStateOf(ParentStudentGrowthDto()) }
    var selectedPickId by remember { mutableStateOf<String?>(null) }
    var showChangeFlow by remember { mutableStateOf(false) }
    var emailOtp by remember { mutableStateOf("") }
    var changeTargetId by remember { mutableStateOf<String?>(null) }
    var showQr by remember { mutableStateOf(false) }
    var qrUtrRef by remember { mutableStateOf("") }
    var pendingTxRef by remember { mutableStateOf<String?>(null) }
    var statusMsg by remember { mutableStateOf<String?>(null) }
    var errorMsg by remember { mutableStateOf<String?>(null) }

    fun refresh() {
        scope.launch {
            runCatching { api.getParentStudents() }.onSuccess {
                studentsResp = it
                if (selectedPickId == null) selectedPickId = it.selectedStudentId ?: it.students.firstOrNull()?.id
            }
            runCatching { api.getParentStudentGrowth() }.onSuccess { growth = it }
        }
    }

    LaunchedEffect(Unit) { refresh() }

    val upiLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.StartActivityForResult()
    ) { result ->
        val rawResp = result.data?.getStringExtra("response").orEmpty()
        val params = rawResp.split("&").mapNotNull {
            val kv = it.split("=", limit = 2)
            if (kv.size == 2) kv[0].trim().lowercase() to kv[1].trim() else null
        }.toMap()
        val upiStatus = params["status"]?.uppercase().orEmpty()
        val respCode = params["responsecode"].orEmpty()
        val upiTxnId = params["txnid"] ?: params["approvalrefno"]
        val ok = result.resultCode == Activity.RESULT_OK &&
            upiStatus != "FAILURE" && upiStatus != "FAILED" &&
            (upiStatus == "SUCCESS" || respCode == "00" || rawResp.isBlank())
        val txRef = pendingTxRef
        if (ok && txRef != null) {
            scope.launch {
                runCatching {
                    api.parentPayPresent(LocalDate.now().toString(), txRef, upiTxnId, "UPI")
                }.onSuccess {
                    statusMsg = "Today's attendance fee paid via UPI!"
                    pendingTxRef = null
                    refresh()
                }.onFailure { errorMsg = it.message ?: "Payment confirmation failed" }
            }
        } else {
            errorMsg = "UPI payment was cancelled or failed."
        }
    }

    LazyColumn(
        modifier = Modifier.fillMaxSize().padding(horizontal = 18.dp, vertical = 14.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        // Parent Top Bar
        item {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Column {
                    Text("PARENT PORTAL", fontSize = 18.sp, fontWeight = FontWeight.Bold, color = Y2KColors.Ink)
                    Text("Guardian: ${user?.fullName ?: "Parent"}", fontSize = 12.sp, color = Y2KColors.Slate)
                }
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp), verticalAlignment = Alignment.CenterVertically) {
                    Box(
                        modifier = Modifier
                            .size(40.dp)
                            .clip(CircleShape)
                            .background(Y2KColors.CardBg)
                            .border(1.dp, Y2KColors.CardBorder, CircleShape)
                            .clickable { onOpenNotifications() },
                        contentAlignment = Alignment.Center
                    ) {
                        Icon(Icons.Default.Notifications, contentDescription = "Alerts", tint = Y2KColors.Ink, modifier = Modifier.size(20.dp))
                    }
                    Image(
                        painter = painterResource(id = R.drawable.ic_brand_logo),
                        contentDescription = "Udaan Flow Logo",
                        contentScale = ContentScale.Crop,
                        modifier = Modifier.size(40.dp).clip(CircleShape)
                    )
                }
            }
        }

        statusMsg?.let { msg ->
            item { Text(msg, color = Y2KColors.SafeGreen, fontWeight = FontWeight.SemiBold, fontSize = 13.sp) }
        }
        errorMsg?.let { msg ->
            item { Text(msg, color = Color(0xFFFB7185), fontWeight = FontWeight.SemiBold, fontSize = 13.sp) }
        }

        // Student Selection / Locked Card
        item {
            Y2KGlossyCard(modifier = Modifier.fillMaxWidth()) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text(
                        if (studentsResp.isLocked) "Locked Student Profile" else "Choose Your Student",
                        style = MaterialTheme.typography.titleMedium
                    )
                    if (studentsResp.isLocked) {
                        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                            Icon(Icons.Default.Lock, contentDescription = "Locked", tint = Y2KColors.SafeGreen, modifier = Modifier.size(16.dp))
                            Y2KStatusPill("LOCKED")
                        }
                    }
                }
                Spacer(Modifier.height(8.dp))

                if (!studentsResp.isLocked) {
                    if (studentsResp.students.isEmpty()) {
                        Text("No students registered in your institute yet.", style = MaterialTheme.typography.bodyMedium)
                    } else {
                        Text("Select one student from the list. Once locked, changing requires email code verification.", fontSize = 12.sp, color = Y2KColors.Slate)
                        Spacer(Modifier.height(8.dp))
                        studentsResp.students.forEach { st ->
                            val picked = selectedPickId == st.id
                            Row(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .padding(vertical = 4.dp)
                                    .clip(RoundedCornerShape(14.dp))
                                    .background(if (picked) Y2KColors.LimeAccent.copy(alpha = 0.28f) else Y2KColors.CanvasTop)
                                    .border(1.dp, if (picked) Y2KColors.SafeGreen else Y2KColors.CardBorder, RoundedCornerShape(14.dp))
                                    .clickable { selectedPickId = st.id }
                                    .padding(12.dp),
                                horizontalArrangement = Arrangement.SpaceBetween,
                                verticalAlignment = Alignment.CenterVertically
                            ) {
                                Column {
                                    Text(st.fullName, fontWeight = FontWeight.Bold, color = Y2KColors.Ink)
                                    Text(st.email, fontSize = 11.sp, color = Y2KColors.Slate)
                                }
                                if (picked) Y2KStatusPill("SELECTED")
                            }
                        }
                        Spacer(Modifier.height(10.dp))
                        Y2KGlossyButton(
                            text = "Confirm & Lock Student",
                            modifier = Modifier.fillMaxWidth(),
                            onClick = {
                                val id = selectedPickId ?: return@Y2KGlossyButton
                                scope.launch {
                                    errorMsg = null
                                    runCatching { api.selectParentStudent(id) }
                                        .onSuccess {
                                            statusMsg = "Student locked! Growth & attendance loaded."
                                            refresh()
                                        }
                                        .onFailure { errorMsg = it.message }
                                }
                            }
                        )
                    }
                } else {
                    Text(growth.studentName, fontSize = 20.sp, fontWeight = FontWeight.Bold, color = Y2KColors.Ink)
                    Text(growth.studentEmail, fontSize = 12.sp, color = Y2KColors.Slate)
                    Spacer(Modifier.height(10.dp))
                    Y2KGlossyButton(
                        text = "Request Student Change (Email Verification)",
                        isPink = true,
                        modifier = Modifier.fillMaxWidth(),
                        onClick = {
                            scope.launch {
                                errorMsg = null
                                runCatching { api.requestParentStudentChange() }
                                    .onSuccess { res ->
                                        showChangeFlow = true
                                        changeTargetId = studentsResp.students.firstOrNull { it.id != growth.selectedStudentId }?.id
                                        statusMsg = "Email verification code sent to ${res.emailMasked}" +
                                            (res.devOtp?.let { " (Code: $it)" } ?: "")
                                    }
                                    .onFailure { errorMsg = it.message }
                            }
                        }
                    )

                    if (showChangeFlow) {
                        Spacer(Modifier.height(10.dp))
                        Text("Select New Student & Enter Email Code:", fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = Y2KColors.Ink)
                        studentsResp.students.filter { it.id != growth.selectedStudentId }.forEach { st ->
                            val picked = changeTargetId == st.id
                            Row(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .padding(vertical = 3.dp)
                                    .clip(RoundedCornerShape(12.dp))
                                    .background(if (picked) Y2KColors.SkyAccent.copy(alpha = 0.25f) else Y2KColors.CanvasTop)
                                    .clickable { changeTargetId = st.id }
                                    .padding(10.dp),
                                horizontalArrangement = Arrangement.SpaceBetween
                            ) {
                                Text(st.fullName, fontWeight = FontWeight.Medium, color = Y2KColors.Ink)
                                if (picked) Y2KStatusPill("NEW")
                            }
                        }
                        Spacer(Modifier.height(6.dp))
                        Y2KTextField(value = emailOtp, onValueChange = { emailOtp = it }, label = "6-Digit Email Code")
                        Spacer(Modifier.height(8.dp))
                        Y2KGlossyButton(
                            text = "Verify Code & Switch Student",
                            modifier = Modifier.fillMaxWidth(),
                            onClick = {
                                val target = changeTargetId ?: return@Y2KGlossyButton
                                scope.launch {
                                    errorMsg = null
                                    runCatching { api.confirmParentStudentChange(emailOtp.trim(), target) }
                                        .onSuccess {
                                            showChangeFlow = false
                                            emailOtp = ""
                                            statusMsg = "Student switched & locked!"
                                            refresh()
                                        }
                                        .onFailure { errorMsg = it.message ?: "Invalid email code" }
                                }
                            }
                        )
                    }
                }
            }
        }

        // Student Growth & Pay for Present (only when student locked)
        if (studentsResp.isLocked) {
            item {
                Y2KGlossyCard(modifier = Modifier.fillMaxWidth()) {
                    Text("Student Growth & Attendance", style = MaterialTheme.typography.titleMedium)
                    Spacer(Modifier.height(8.dp))
                    Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                        Column {
                            Text("Present", fontSize = 11.sp, color = Y2KColors.Slate)
                            Text("${growth.presentDays}d", fontWeight = FontWeight.Bold, fontSize = 18.sp, color = Y2KColors.SafeGreen)
                        }
                        Column {
                            Text("Absent", fontSize = 11.sp, color = Y2KColors.Slate)
                            Text("${growth.absentSkippedDays}d", fontWeight = FontWeight.Bold, fontSize = 18.sp, color = Y2KColors.Slate)
                        }
                        Column {
                            Text("Admission", fontSize = 11.sp, color = Y2KColors.Slate)
                            Text(growth.latestEnquiryStatus, fontWeight = FontWeight.Bold, fontSize = 14.sp, color = Y2KColors.Ink)
                        }
                        Column {
                            Text("Total Paid", fontSize = 11.sp, color = Y2KColors.Slate)
                            Text("₹${"%.2f".format(growth.totalDebitedInr)}", fontWeight = FontWeight.Bold, fontSize = 18.sp, color = Y2KColors.SafeGreen)
                        }
                    }
                    Spacer(Modifier.height(10.dp))
                    val totalTracked = (growth.presentDays + growth.absentSkippedDays + growth.holidayExcludedDays).coerceAtLeast(1)
                    SpringAnimatedBar(
                        label = "Attendance Rate",
                        valueText = "${(growth.presentDays * 100) / totalTracked}%",
                        fraction = growth.presentDays.toFloat() / totalTracked.toFloat(),
                        barColor = Y2KColors.LimeAccent
                    )
                }
            }

            // Pay for Present + Institute QR Code (Protected by FLAG_SECURE)
            item {
                Y2KGlossyCard(modifier = Modifier.fillMaxWidth()) {
                    Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                        Text("Pay for Today's Attendance", style = MaterialTheme.typography.titleMedium)
                        Y2KStatusPill(growth.todayAttendanceStatus)
                    }
                    Spacer(Modifier.height(6.dp))
                    if (growth.todayAttendanceStatus != "PRESENT") {
                        Text(
                            "Payment unlocks only after your child's attendance is marked PRESENT today (₹0 on Absent/Holiday).",
                            style = MaterialTheme.typography.bodyMedium,
                            fontSize = 12.sp
                        )
                    } else if (growth.todayPaid) {
                        Text("Today's attendance fee (₹${"%.2f".format(growth.dailyFeeInr)}) is already PAID.", color = Y2KColors.SafeGreen, fontWeight = FontWeight.Bold)
                    } else {
                        Text(
                            "Attendance marked PRESENT today. Fee due: ₹${"%.2f".format(growth.dailyFeeInr)}",
                            fontWeight = FontWeight.SemiBold,
                            color = Y2KColors.Ink
                        )
                        Spacer(Modifier.height(10.dp))
                        Y2KGlossyButton(
                            text = "Pay ₹${"%.2f".format(growth.dailyFeeInr)} via UPI App",
                            modifier = Modifier.fillMaxWidth(),
                            onClick = {
                                scope.launch {
                                    errorMsg = null
                                    runCatching { api.getUpiIntent(growth.dailyFeeInr) }
                                        .onSuccess { upi ->
                                            pendingTxRef = upi.txRef
                                            val intent = Intent(Intent.ACTION_VIEW, Uri.parse(upi.upiUri))
                                            runCatching { upiLauncher.launch(intent) }
                                                .onFailure { errorMsg = "No UPI app installed. Use the QR Code option below." }
                                        }
                                        .onFailure { errorMsg = it.message }
                                }
                            }
                        )
                        if (!growth.paymentQrData.isNullOrBlank()) {
                            Spacer(Modifier.height(8.dp))
                            Y2KGlossyButton(
                                text = if (showQr) "Hide Institute QR Code" else "Pay via Institute QR Code",
                                isPink = true,
                                modifier = Modifier.fillMaxWidth(),
                                onClick = { showQr = !showQr }
                            )
                            if (showQr) {
                                Spacer(Modifier.height(10.dp))
                                Column(modifier = Modifier.fillMaxWidth(), horizontalAlignment = Alignment.CenterHorizontally) {
                                    InstituteQrImage(growth.paymentQrData!!)
                                    Spacer(Modifier.height(8.dp))
                                    Y2KTextField(value = qrUtrRef, onValueChange = { qrUtrRef = it }, label = "Enter 12-digit UPI UTR / Ref ID")
                                    Spacer(Modifier.height(8.dp))
                                    Y2KGlossyButton(
                                        text = "Confirm QR Payment",
                                        modifier = Modifier.fillMaxWidth(),
                                        onClick = {
                                            if (qrUtrRef.trim().length < 6) {
                                                errorMsg = "Enter valid UPI UTR / Reference number (min 6 chars)."
                                                return@Y2KGlossyButton
                                            }
                                            scope.launch {
                                                runCatching {
                                                    api.parentPayPresent(
                                                        LocalDate.now().toString(),
                                                        "QR-${qrUtrRef.trim()}",
                                                        qrUtrRef.trim(),
                                                        "UPI_QR"
                                                    )
                                                }.onSuccess {
                                                    qrUtrRef = ""
                                                    showQr = false
                                                    statusMsg = "QR payment recorded!"
                                                    refresh()
                                                }.onFailure { errorMsg = it.message }
                                            }
                                        }
                                    )
                                }
                            }
                        }
                    }
                }
            }

            item { Text("Recent Attendance & Fee History", style = MaterialTheme.typography.titleMedium) }
            items(growth.entries) { entry ->
                Y2KGlossyCard(modifier = Modifier.fillMaxWidth()) {
                    Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                        Column {
                            Text(entry.billingDate, style = MaterialTheme.typography.titleMedium)
                            Text("₹${"%.2f".format(entry.amountInr)}", color = Y2KColors.SafeGreen, fontWeight = FontWeight.Bold)
                        }
                        Y2KStatusPill(entry.status)
                    }
                }
            }
        }
    }
}

@Composable
fun StaffAttendanceScreen(api: ApiClient, user: UserMe?) {
    val scope = rememberCoroutineScope()
    var students by remember { mutableStateOf<List<StaffStudentAttendanceItemDto>>(emptyList()) }
    var statusMsg by remember { mutableStateOf<String?>(null) }
    var errorMsg by remember { mutableStateOf<String?>(null) }

    fun reload() {
        scope.launch {
            runCatching { api.getStaffStudents() }
                .onSuccess { students = it }
                .onFailure { errorMsg = it.message }
        }
    }

    LaunchedEffect(Unit) { reload() }

    LazyColumn(
        modifier = Modifier.fillMaxSize().padding(18.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        item {
            Text("Teacher / Staff Attendance", fontSize = 24.sp, fontWeight = FontWeight.Bold, color = Y2KColors.Ink)
            Text(
                "Signed in as ${user?.fullName ?: "Staff"} (${user?.role ?: ""}) • Today ${LocalDate.now()}",
                style = MaterialTheme.typography.bodyMedium
            )
        }
        statusMsg?.let { msg ->
            item { Text(msg, color = Y2KColors.SafeGreen, fontWeight = FontWeight.SemiBold) }
        }
        errorMsg?.let { err ->
            item { Text(err, color = Color(0xFFDC2626), fontWeight = FontWeight.SemiBold) }
        }
        if (students.isEmpty()) {
            item {
                Y2KGlossyCard(modifier = Modifier.fillMaxWidth()) {
                    Text("No enrolled students found in this institute yet.", style = MaterialTheme.typography.bodyMedium)
                }
            }
        }
        items(students) { st ->
            Y2KGlossyCard(modifier = Modifier.fillMaxWidth()) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Column(modifier = Modifier.weight(1f)) {
                        Text(st.fullName, style = MaterialTheme.typography.titleMedium)
                        Text(st.email, style = MaterialTheme.typography.bodySmall)
                    }
                    Y2KStatusPill(st.todayStatus)
                }
                Spacer(Modifier.height(10.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Y2KGlossyButton(
                        text = "Present",
                        onClick = {
                            scope.launch {
                                errorMsg = null
                                runCatching { api.staffMarkAttendance(st.studentUserId, "PRESENT") }
                                    .onSuccess {
                                        statusMsg = "Marked ${st.fullName} PRESENT (Alert sent)"
                                        reload()
                                    }
                                    .onFailure { errorMsg = it.message }
                            }
                        },
                        modifier = Modifier.weight(1f)
                    )
                    Y2KGlossyButton(
                        text = "Absent",
                        onClick = {
                            scope.launch {
                                errorMsg = null
                                runCatching { api.staffMarkAttendance(st.studentUserId, "ABSENT") }
                                    .onSuccess {
                                        statusMsg = "Marked ${st.fullName} ABSENT (Alert sent)"
                                        reload()
                                    }
                                    .onFailure { errorMsg = it.message }
                            }
                        },
                        modifier = Modifier.weight(1f)
                    )
                }
            }
        }
    }
}
