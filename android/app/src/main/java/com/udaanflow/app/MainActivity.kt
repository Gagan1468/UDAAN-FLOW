package com.udaanflow.app

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Scaffold
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import com.udaanflow.app.data.CourseDto
import com.udaanflow.app.data.UserMe
import com.udaanflow.app.ui.components.Y2KBackground
import com.udaanflow.app.ui.components.Y2KBottomNav
import com.udaanflow.app.ui.screens.*
import com.udaanflow.app.ui.theme.ThemeState
import com.udaanflow.app.ui.theme.UdaanFlowTheme
import kotlinx.coroutines.launch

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
                                        onGetStarted = { navController.navigate("discover") },
                                        onLogin = { navController.navigate("login") }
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
                                composable("help_support") { HelpSupportScreen() }
                                composable("autopay") { AutopayAndAttendanceScreen(api = app.apiClient) }
                            }
                        }
                    }
                }
            }
        }
    }
}
