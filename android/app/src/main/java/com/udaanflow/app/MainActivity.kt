package com.udaanflow.app

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import com.udaanflow.app.crash.CrashReporter
import com.udaanflow.app.crash.PendingErrorReport
import com.udaanflow.app.data.AppVersionDto
import com.udaanflow.app.data.CourseDto
import com.udaanflow.app.data.ErrorReportPayload
import com.udaanflow.app.data.UserMe
import com.udaanflow.app.ui.components.Y2KBackground
import com.udaanflow.app.ui.components.Y2KBottomNav
import com.udaanflow.app.ui.screens.*
import com.udaanflow.app.ui.theme.ThemeState
import com.udaanflow.app.ui.theme.UdaanFlowTheme
import com.udaanflow.app.update.AppUpdater
import com.udaanflow.app.update.InstallResult
import kotlinx.coroutines.launch
import java.io.File

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val app = application as UdaanFlowApp
        ThemeState.isDark = app.tokenStore.isDarkMode()

        setContent {
            UdaanFlowTheme {
                val navController = rememberNavController()
                val backStack by navController.currentBackStackEntryAsState()
                val currentRoute = backStack?.destination?.route ?: "splash"
                val scope = rememberCoroutineScope()

                var currentUser by remember {
                    mutableStateOf(
                        app.tokenStore.getCachedUser()?.let { (name, email, role) ->
                            UserMe(
                                id = "",
                                email = email,
                                fullName = name,
                                isVerified = true,
                                mfaEnabled = false,
                                role = role
                            )
                        }
                    )
                }
                var selectedInstituteId by remember { mutableStateOf<String?>(null) }
                var pendingVerifyEmail by remember { mutableStateOf("") }
                var pendingDevCode by remember { mutableStateOf<String?>(null) }
                var selectedCourse by remember { mutableStateOf<CourseDto?>(null) }
                var availableUpdate by remember { mutableStateOf<AppVersionDto?>(null) }
                var isDownloadingUpdate by remember { mutableStateOf(false) }
                var downloadProgress by remember { mutableFloatStateOf(0f) }
                var downloadedApkFile by remember { mutableStateOf<File?>(null) }
                var updateStatusMessage by remember { mutableStateOf<String?>(null) }
                var deactivatedNotice by remember { mutableStateOf<String?>(null) }
                var pendingErrorReport by remember { mutableStateOf<PendingErrorReport?>(null) }
                var errorUserNote by remember { mutableStateOf("") }
                var isSendingReport by remember { mutableStateOf(false) }
                var reportFeedbackMsg by remember { mutableStateOf<String?>(null) }

                LaunchedEffect(Unit) {
                    CrashReporter.consumePendingCrash(this@MainActivity)?.let { crash ->
                        pendingErrorReport = crash
                    }
                    app.apiClient.onUnexpectedError = { errType, errMsg, trace ->
                        if (pendingErrorReport == null) {
                            pendingErrorReport = PendingErrorReport(
                                errorType = errType,
                                errorMessage = errMsg,
                                stackTrace = trace,
                                screenRoute = currentRoute
                            )
                        }
                    }
                    app.apiClient.onInstituteDeactivated = { msg ->
                        app.tokenStore.clearAccessToken()
                        app.tokenStore.clearCachedUser()
                        currentUser = null
                        deactivatedNotice = msg
                        navController.navigate("onboarding") {
                            popUpTo(0) { inclusive = true }
                        }
                    }
                    runCatching { app.apiClient.getLatestAppVersion() }.onSuccess { remote ->
                        if (remote.versionCode > BuildConfig.VERSION_CODE && remote.apkUrl.isNotBlank()) {
                            availableUpdate = remote
                        }
                    }
                }

                val bottomTabs = setOf("home", "enquiries", "schedule", "notifications", "profile")

                fun navigateToTab(target: String) {
                    if (target == "home") {
                        navController.popBackStack("home", inclusive = false)
                    } else {
                        navController.navigate(target) {
                            popUpTo("home") { inclusive = false }
                            launchSingleTop = true
                        }
                    }
                }

                LaunchedEffect(currentRoute) {
                    if (currentRoute in bottomTabs) {
                        runCatching { app.apiClient.getMe() }.onSuccess { me ->
                            currentUser = me
                            app.tokenStore.saveCachedUser(me.id, me.fullName, me.email, me.role)
                        }
                    }
                }

                Scaffold(
                    containerColor = com.udaanflow.app.ui.theme.Y2KColors.CanvasTop,
                    bottomBar = {
                        if (currentRoute in bottomTabs) {
                            Y2KBottomNav(
                                currentRoute = currentRoute,
                                onNavigate = { target -> navigateToTab(target) }
                            )
                        }
                    }
                ) { padding ->
                    Y2KBackground {
                        Box(modifier = Modifier.padding(padding)) {
                            NavHost(navController = navController, startDestination = "splash") {
                                composable("splash") {
                                    SplashScreen(
                                        hasSession = app.tokenStore.getAccessToken() != null,
                                        onDone = { loggedIn ->
                                            navController.navigate(if (loggedIn) "home" else "onboarding") {
                                                popUpTo("splash") { inclusive = true }
                                            }
                                        }
                                    )
                                }
                                composable("onboarding") {
                                    OnboardingScreen(
                                        deactivatedMessage = deactivatedNotice,
                                        onGetStarted = {
                                            deactivatedNotice = null
                                            navController.navigate("discover")
                                        },
                                        onLogin = {
                                            deactivatedNotice = null
                                            navController.navigate("login")
                                        }
                                    )
                                }
                                composable("discover") {
                                    InstituteDiscoveryScreen(
                                        api = app.apiClient,
                                        onSelectInstitute = { inst ->
                                            selectedInstituteId = inst.id
                                            navController.navigate("register")
                                        }
                                    )
                                }
                                composable("login") {
                                    LoginScreen(
                                        api = app.apiClient,
                                        onSuccess = {
                                            navController.navigate("home") {
                                                popUpTo("onboarding") { inclusive = true }
                                            }
                                        },
                                        onNavigateRegister = { navController.navigate("discover") }
                                    )
                                }
                                composable("register") {
                                    RegistrationScreen(
                                        api = app.apiClient,
                                        selectedInstituteId = selectedInstituteId,
                                        onRegistered = { email, devCode ->
                                            pendingVerifyEmail = email
                                            pendingDevCode = devCode
                                            navController.navigate("verify")
                                        },
                                        onBackToLogin = { navController.navigate("login") }
                                    )
                                }
                                composable("verify") {
                                    AccountVerificationScreen(
                                        api = app.apiClient,
                                        email = pendingVerifyEmail,
                                        devHintCode = pendingDevCode,
                                        onVerified = {
                                            navController.navigate("login") {
                                                popUpTo("verify") { inclusive = true }
                                            }
                                        }
                                    )
                                }
                                composable("home") {
                                    if (currentUser?.role == "PARENT") {
                                        ParentHomeScreen(
                                            api = app.apiClient,
                                            user = currentUser,
                                            onOpenNotifications = { navigateToTab("notifications") }
                                        )
                                    } else if (currentUser?.role in setOf("INSTITUTE_OWNER", "ADMINISTRATOR", "ADMISSION_STAFF")) {
                                        StaffAttendanceScreen(
                                            api = app.apiClient,
                                            user = currentUser
                                        )
                                    } else {
                                        StudentHomeScreen(
                                            api = app.apiClient,
                                            user = currentUser,
                                            onAddEnquiry = { navController.navigate("enquiry_form") },
                                            onViewEnquiries = { navigateToTab("enquiries") },
                                            onViewSchedule = { navigateToTab("schedule") },
                                            onOpenNotifications = { navigateToTab("notifications") },
                                            onOpenAutopay = { navController.navigate("autopay") },
                                            onViewCourse = { course ->
                                                selectedCourse = course
                                                navController.navigate("course_details")
                                            }
                                        )
                                    }
                                }
                                composable("enquiry_form") {
                                    AdmissionEnquiryFormScreen(
                                        api = app.apiClient,
                                        onSubmitted = { navController.navigate("enquiries") }
                                    )
                                }
                                composable("enquiries") {
                                    EnquiryStatusScreen(
                                        api = app.apiClient,
                                        onAddEnquiry = { navController.navigate("enquiry_form") }
                                    )
                                }
                                composable("course_details") {
                                    selectedCourse?.let { course ->
                                        CourseDetailsScreen(
                                            course = course,
                                            onApply = { navController.navigate("enquiry_form") }
                                        )
                                    }
                                }
                                composable("schedule") { DemoClassScheduleScreen(api = app.apiClient) }
                                composable("notifications") { NotificationsScreen(api = app.apiClient) }
                                composable("profile") {
                                    StudentProfileScreen(
                                        user = currentUser,
                                        isDarkMode = ThemeState.isDark,
                                        onToggleDarkMode = { enabled ->
                                            ThemeState.isDark = enabled
                                            app.tokenStore.setDarkMode(enabled)
                                        },
                                        onOpenAutopay = { navController.navigate("autopay") },
                                        onOpenGuardianLink = { navController.navigate("guardian_link") },
                                        onOpenPrivacy = { navController.navigate("privacy_settings") },
                                        onOpenSecurity = { navController.navigate("security_settings") },
                                        onOpenHelp = { navController.navigate("help_support") },
                                        onLogout = {
                                            scope.launch {
                                                app.apiClient.logout()
                                                app.tokenStore.clearCachedUser()
                                                currentUser = null
                                                navController.navigate("login") {
                                                    popUpTo("home") { inclusive = true }
                                                }
                                            }
                                        }
                                    )
                                }
                                composable("guardian_link") { ParentGuardianLinkingScreen(api = app.apiClient) }
                                composable("privacy_settings") { PrivacyConsentSettingsScreen(api = app.apiClient) }
                                composable("security_settings") { SecuritySettingsScreen(api = app.apiClient) }
                                composable("help_support") {
                                    HelpSupportScreen(
                                        onReportProblem = {
                                            errorUserNote = ""
                                            reportFeedbackMsg = null
                                            pendingErrorReport = PendingErrorReport(
                                                errorType = "USER_REPORT",
                                                errorMessage = "Manual problem report from Help & Support",
                                                stackTrace = "",
                                                screenRoute = currentRoute
                                            )
                                        }
                                    )
                                }
                                composable("autopay") { AutopayAndAttendanceScreen(api = app.apiClient) }
                            }
                        }
                    }
                }

                availableUpdate?.let { update ->
                    AlertDialog(
                        onDismissRequest = {
                            if (!update.forceUpdate && !isDownloadingUpdate) {
                                availableUpdate = null
                            }
                        },
                        title = { Text("Update Available (v${update.versionName})") },
                        text = {
                            Column(modifier = Modifier.fillMaxWidth()) {
                                Text(
                                    update.releaseNotes.ifBlank {
                                        "A new version of Udaan Flow is ready. Update now without losing your login."
                                    }
                                )
                                if (isDownloadingUpdate) {
                                    Spacer(modifier = Modifier.height(12.dp))
                                    LinearProgressIndicator(
                                        progress = { downloadProgress },
                                        modifier = Modifier.fillMaxWidth()
                                    )
                                    Spacer(modifier = Modifier.height(6.dp))
                                    Text("Downloading ${(downloadProgress * 100).toInt()}%...")
                                }
                                updateStatusMessage?.let { msg ->
                                    Spacer(modifier = Modifier.height(8.dp))
                                    Text(msg)
                                }
                            }
                        },
                        confirmButton = {
                            Button(
                                enabled = !isDownloadingUpdate,
                                onClick = {
                                    val cached = downloadedApkFile
                                    if (cached != null && cached.exists()) {
                                        when (AppUpdater.installApk(this@MainActivity, cached)) {
                                            InstallResult.NEEDS_PERMISSION -> {
                                                updateStatusMessage = "Allow 'Install unknown apps' in Settings, then tap Install again."
                                            }
                                            InstallResult.FAILED -> {
                                                downloadedApkFile = null
                                                updateStatusMessage = "APK file missing. Tap Update Now to re-download."
                                            }
                                            InstallResult.LAUNCHED -> {
                                                updateStatusMessage = "Installer opened. Tap Update to finish."
                                            }
                                        }
                                        return@Button
                                    }
                                    scope.launch {
                                        isDownloadingUpdate = true
                                        downloadProgress = 0f
                                        updateStatusMessage = null
                                        runCatching {
                                            AppUpdater.downloadApk(this@MainActivity, update.apkUrl, update.apkSha256) { p ->
                                                downloadProgress = p
                                            }
                                        }.onSuccess { file ->
                                            downloadedApkFile = file
                                            when (AppUpdater.installApk(this@MainActivity, file)) {
                                                InstallResult.NEEDS_PERMISSION -> {
                                                    updateStatusMessage = "Allow 'Install unknown apps' in Settings, then tap Install."
                                                }
                                                InstallResult.FAILED -> {
                                                    updateStatusMessage = "Could not open downloaded APK."
                                                }
                                                InstallResult.LAUNCHED -> {
                                                    updateStatusMessage = "Installer opened. Tap Update to finish."
                                                }
                                            }
                                        }.onFailure { err ->
                                            updateStatusMessage = err.message ?: "Download failed."
                                        }
                                        isDownloadingUpdate = false
                                    }
                                }
                            ) {
                                Text(
                                    when {
                                        isDownloadingUpdate -> "Downloading..."
                                        downloadedApkFile != null -> "Install Update"
                                        else -> "Update Now"
                                    }
                                )
                            }
                        },
                        dismissButton = {
                            if (!update.forceUpdate && !isDownloadingUpdate) {
                                TextButton(onClick = { availableUpdate = null }) {
                                    Text("Later")
                                }
                            }
                        }
                    )
                }

                pendingErrorReport?.let { report ->
                    AlertDialog(
                        onDismissRequest = {
                            if (!isSendingReport) {
                                pendingErrorReport = null
                                errorUserNote = ""
                                reportFeedbackMsg = null
                            }
                        },
                        title = {
                            Text(
                                if (report.errorType == "APP_CRASH") "App Crash Detected"
                                else if (report.errorType == "USER_REPORT") "Report a Problem"
                                else "Something Went Wrong"
                            )
                        },
                        text = {
                            Column(modifier = Modifier.fillMaxWidth()) {
                                Text(
                                    if (report.errorType == "USER_REPORT")
                                        "Describe the problem you faced. This report goes directly to the Developer Panel."
                                    else
                                        "An error occurred (${report.errorMessage.take(140)}). Send this report to help our developers fix it?"
                                )
                                Spacer(modifier = Modifier.height(10.dp))
                                OutlinedTextField(
                                    value = errorUserNote,
                                    onValueChange = { errorUserNote = it },
                                    label = { Text("What happened? (optional)") },
                                    modifier = Modifier.fillMaxWidth(),
                                    maxLines = 3
                                )
                                reportFeedbackMsg?.let { msg ->
                                    Spacer(modifier = Modifier.height(8.dp))
                                    Text(msg)
                                }
                            }
                        },
                        confirmButton = {
                            Button(
                                enabled = !isSendingReport,
                                onClick = {
                                    scope.launch {
                                        isSendingReport = true
                                        reportFeedbackMsg = null
                                        val payload = ErrorReportPayload(
                                            errorType = report.errorType,
                                            errorMessage = report.errorMessage,
                                            stackTrace = report.stackTrace,
                                            userNote = errorUserNote,
                                            screenRoute = report.screenRoute,
                                            appVersion = CrashReporter.appVersion(),
                                            deviceModel = CrashReporter.deviceModel(),
                                            osVersion = CrashReporter.osVersion(),
                                            userEmail = currentUser?.email ?: "",
                                            instituteId = selectedInstituteId
                                        )
                                        runCatching { app.apiClient.submitErrorReport(payload) }
                                            .onSuccess {
                                                pendingErrorReport = null
                                                errorUserNote = ""
                                                reportFeedbackMsg = null
                                            }
                                            .onFailure { err ->
                                                reportFeedbackMsg = err.message ?: "Failed to send report."
                                            }
                                        isSendingReport = false
                                    }
                                }
                            ) {
                                Text(if (isSendingReport) "Sending..." else "Send Report")
                            }
                        },
                        dismissButton = {
                            if (!isSendingReport) {
                                TextButton(
                                    onClick = {
                                        pendingErrorReport = null
                                        errorUserNote = ""
                                        reportFeedbackMsg = null
                                    }
                                ) {
                                    Text("Dismiss")
                                }
                            }
                        }
                    )
                }
            }
        }
    }
}
