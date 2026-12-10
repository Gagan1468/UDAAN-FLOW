package com.udaanflow.app.ui.screens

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
import androidx.compose.material.icons.filled.Notifications
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.udaanflow.app.R
import com.udaanflow.app.data.*
import com.udaanflow.app.ui.components.*
import com.udaanflow.app.ui.theme.Y2KColors
import kotlinx.coroutines.launch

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

    LaunchedEffect(Unit) {
        runCatching { api.listEnquiries() }.onSuccess { enquiries = it }
        runCatching { api.listCourses() }.onSuccess { courses = it }
        runCatching { api.listDemoClasses() }.onSuccess { demos = it }
        runCatching { api.getAutopayLedger() }.onSuccess { ledger = it }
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
                Text("HOME", fontSize = 18.sp, fontWeight = FontWeight.SemiBold, color = Y2KColors.Ink)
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
