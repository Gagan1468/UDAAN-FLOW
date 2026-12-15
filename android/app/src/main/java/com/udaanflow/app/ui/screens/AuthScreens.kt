package com.udaanflow.app.ui.screens

import androidx.compose.animation.core.*
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.scale
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.udaanflow.app.R
import com.udaanflow.app.data.ApiClient
import com.udaanflow.app.data.InstituteSummary
import com.udaanflow.app.data.RegisterPayload
import com.udaanflow.app.security.CredentialHelper
import com.udaanflow.app.security.SecureScreenFlag
import com.udaanflow.app.ui.components.*
import com.udaanflow.app.ui.theme.Y2KColors
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

// 1. Splash Screen (Catchy Spring & Pulse Animation)
@Composable
fun SplashScreen(hasSession: Boolean, onDone: (Boolean) -> Unit) {
    val logoScale = remember { Animatable(0.45f) }
    val textAlpha = remember { Animatable(0f) }
    val infiniteTransition = rememberInfiniteTransition(label = "pulse")
    val ringScale by infiniteTransition.animateFloat(
        initialValue = 0.92f,
        targetValue = 1.24f,
        animationSpec = infiniteRepeatable(
            animation = tween(900, easing = FastOutSlowInEasing),
            repeatMode = RepeatMode.Reverse
        ),
        label = "ringScale"
    )
    val ringAlpha by infiniteTransition.animateFloat(
        initialValue = 0.45f,
        targetValue = 0.08f,
        animationSpec = infiniteRepeatable(
            animation = tween(900, easing = FastOutSlowInEasing),
            repeatMode = RepeatMode.Reverse
        ),
        label = "ringAlpha"
    )

    LaunchedEffect(Unit) {
        logoScale.animateTo(
            targetValue = 1f,
            animationSpec = spring(
                dampingRatio = Spring.DampingRatioMediumBouncy,
                stiffness = Spring.StiffnessLow
            )
        )
        textAlpha.animateTo(1f, animationSpec = tween(450))
        delay(850)
        onDone(hasSession)
    }

    Y2KBackground {
        Box(
            modifier = Modifier
                .fillMaxSize()
                .background(Y2KColors.CanvasTop),
            contentAlignment = Alignment.Center
        ) {
            Column(horizontalAlignment = Alignment.CenterHorizontally) {
                Box(contentAlignment = Alignment.Center) {
                    Box(
                        modifier = Modifier
                            .size(136.dp)
                            .scale(ringScale)
                            .clip(CircleShape)
                            .border(2.5.dp, Y2KColors.LimeAccent.copy(alpha = ringAlpha + 0.25f), CircleShape)
                    )
                    Image(
                        painter = painterResource(id = R.drawable.ic_brand_logo),
                        contentDescription = "Udaan Flow Logo",
                        contentScale = ContentScale.Crop,
                        modifier = Modifier
                            .size(98.dp)
                            .scale(logoScale.value)
                            .clip(RoundedCornerShape(26.dp))
                            .border(1.5.dp, Y2KColors.CardBorder, RoundedCornerShape(26.dp))
                    )
                }
                Spacer(Modifier.height(22.dp))
                Column(
                    horizontalAlignment = Alignment.CenterHorizontally,
                    modifier = Modifier.alpha(textAlpha.value)
                ) {
                    Text(
                        "Udaan Flow",
                        fontSize = 30.sp,
                        fontWeight = FontWeight.ExtraBold,
                        color = Y2KColors.Ink
                    )
                    Spacer(Modifier.height(6.dp))
                    Text(
                        "Smart Admissions • Attendance Autopay",
                        fontSize = 13.sp,
                        color = Y2KColors.Slate,
                        fontWeight = FontWeight.Medium
                    )
                }
            }
        }
    }
}

// 2. Onboarding Screen (Clean Photo-2 Layout)
@Composable
fun OnboardingScreen(
    deactivatedMessage: String? = null,
    onGetStarted: () -> Unit,
    onLogin: () -> Unit
) {
    Y2KBackground {
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(24.dp),
            verticalArrangement = Arrangement.SpaceBetween
        ) {
            Column {
                Spacer(Modifier.height(16.dp))
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(10.dp)
                ) {
                    Image(
                        painter = painterResource(id = R.drawable.ic_brand_logo),
                        contentDescription = "Udaan Flow Logo",
                        contentScale = ContentScale.Crop,
                        modifier = Modifier
                            .size(34.dp)
                            .clip(RoundedCornerShape(10.dp))
                    )
                    Text("Udaan Flow", style = MaterialTheme.typography.titleMedium)
                }
                Spacer(Modifier.height(28.dp))
                Text(
                    "Welcome To The Future Of Coaching Admissions",
                    fontSize = 28.sp,
                    lineHeight = 34.sp,
                    fontWeight = FontWeight.Bold,
                    color = Y2KColors.Ink
                )
                Spacer(Modifier.height(10.dp))
                Text(
                    "Manage enquiries, demo classes, and attendance-verified daily fees in one simple app.",
                    style = MaterialTheme.typography.bodyMedium
                )
            }

            Y2KGlossyCard {
                Text("What you can do", style = MaterialTheme.typography.titleMedium)
                Spacer(Modifier.height(10.dp))
                Text("• Submit & track admission enquiries in real time", style = MaterialTheme.typography.bodyMedium)
                Spacer(Modifier.height(6.dp))
                Text("• View demo class schedules & course details", style = MaterialTheme.typography.bodyMedium)
                Spacer(Modifier.height(6.dp))
                Text("• Attendance-gated daily fee autopay (Pay only when Present)", style = MaterialTheme.typography.bodyMedium)
            }

            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                if (!deactivatedMessage.isNullOrBlank()) {
                    Box(
                        modifier = Modifier
                            .fillMaxWidth()
                            .clip(RoundedCornerShape(14.dp))
                            .background(Color(0xFFFEF2F2))
                            .border(1.dp, Color(0xFFEF4444), RoundedCornerShape(14.dp))
                            .padding(14.dp)
                    ) {
                        Column {
                            Text(
                                "Institute Deactivated",
                                fontSize = 14.sp,
                                fontWeight = FontWeight.Bold,
                                color = Color(0xFFB91C1C)
                            )
                            Spacer(Modifier.height(4.dp))
                            Text(
                                deactivatedMessage,
                                fontSize = 12.sp,
                                color = Color(0xFF7F1D1D)
                            )
                        }
                    }
                }
                Y2KGlossyButton(
                    text = "Get Started (Sign Up)",
                    onClick = onGetStarted,
                    modifier = Modifier.fillMaxWidth()
                )
                Y2KGlossyButton(
                    text = "Already have an account? Sign In",
                    onClick = onLogin,
                    isPink = true,
                    modifier = Modifier.fillMaxWidth()
                )
            }
        }
    }
}

// 3. Login Screen
@Composable
fun LoginScreen(
    api: ApiClient,
    onSuccess: () -> Unit,
    onNavigateRegister: () -> Unit
) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    var email by remember { mutableStateOf("") }
    var password by remember { mutableStateOf("") }
    var error by remember { mutableStateOf<String?>(null) }
    var loading by remember { mutableStateOf(false) }

    LaunchedEffect(Unit) {
        CredentialHelper.getSavedPasswordCredential(context)?.let { (savedEmail, savedPass) ->
            email = savedEmail
            password = savedPass
        }
    }

    Y2KBackground {
        Column(
            modifier = Modifier.fillMaxSize().padding(24.dp),
            verticalArrangement = Arrangement.Center
        ) {
            Y2KGlossyCard {
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    Image(
                        painter = painterResource(id = R.drawable.ic_brand_logo),
                        contentDescription = "Udaan Flow Logo",
                        contentScale = ContentScale.Crop,
                        modifier = Modifier
                            .size(48.dp)
                            .clip(RoundedCornerShape(14.dp))
                            .border(1.5.dp, Color.White.copy(alpha = 0.4f), RoundedCornerShape(14.dp))
                    )
                    Text("Sign In to Udaan Flow", style = MaterialTheme.typography.headlineMedium)
                }
                Spacer(Modifier.height(12.dp))
                error?.let {
                    Text(it, color = Y2KColors.DeepPink, fontWeight = FontWeight.Bold)
                    Spacer(Modifier.height(8.dp))
                }
                Y2KTextField(
                    value = email,
                    onValueChange = { email = it },
                    label = "Email",
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Email)
                )
                Spacer(Modifier.height(10.dp))
                Y2KTextField(
                    value = password,
                    onValueChange = { password = it },
                    label = "Password",
                    visualTransformation = PasswordVisualTransformation()
                )
                Spacer(Modifier.height(16.dp))
                Y2KGlossyButton(
                    text = if (loading) "Signing in..." else "Sign In",
                    enabled = !loading,
                    modifier = Modifier.fillMaxWidth(),
                    onClick = {
                        scope.launch {
                            loading = true
                            error = null
                            runCatching {
                                api.login(email.trim(), password)
                                CredentialHelper.savePasswordCredential(context, email.trim(), password)
                            }.onSuccess { onSuccess() }
                                .onFailure { error = it.message ?: "Sign-in failed" }
                            loading = false
                        }
                    }
                )
                Spacer(Modifier.height(10.dp))
                Y2KGlossyButton(
                    text = "Create Student / Parent Account",
                    isPink = true,
                    modifier = Modifier.fillMaxWidth(),
                    onClick = onNavigateRegister
                )
            }
        }
    }
}

// 4. Registration Screen
@Composable
fun RegistrationScreen(
    api: ApiClient,
    selectedInstituteId: String?,
    onRegistered: (String, String?) -> Unit,
    onBackToLogin: () -> Unit
) {
    val scope = rememberCoroutineScope()
    var fullName by remember { mutableStateOf("") }
    var email by remember { mutableStateOf("") }
    var phone by remember { mutableStateOf("") }
    var password by remember { mutableStateOf("") }
    var accountType by remember { mutableStateOf("STUDENT") }
    var error by remember { mutableStateOf<String?>(null) }
    var loading by remember { mutableStateOf(false) }

    Y2KBackground {
        LazyColumn(
            modifier = Modifier.fillMaxSize().padding(20.dp),
            verticalArrangement = Arrangement.Center
        ) {
            item {
                Y2KGlossyCard {
                    Text("Create Account", style = MaterialTheme.typography.headlineMedium)
                    Spacer(Modifier.height(6.dp))
                    Text("We collect only details needed for your admission enquiry.", style = MaterialTheme.typography.bodyMedium)
                    Spacer(Modifier.height(12.dp))
                    error?.let { Text(it, color = Y2KColors.DeepPink, fontWeight = FontWeight.Bold) }
                    Y2KTextField(value = fullName, onValueChange = { fullName = it }, label = "Full Name")
                    Spacer(Modifier.height(8.dp))
                    Y2KTextField(value = email, onValueChange = { email = it }, label = "Email")
                    Spacer(Modifier.height(8.dp))
                    Y2KTextField(value = phone, onValueChange = { phone = it }, label = "Phone (+91...)")
                    Spacer(Modifier.height(8.dp))
                    Y2KTextField(
                        value = password,
                        onValueChange = { password = it },
                        label = "Password (10+ characters)",
                        visualTransformation = PasswordVisualTransformation()
                    )
                    Spacer(Modifier.height(10.dp))
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Y2KGlossyButton(
                            text = if (accountType == "STUDENT") "Student ✓" else "Student",
                            onClick = { accountType = "STUDENT" },
                            modifier = Modifier.weight(1f)
                        )
                        Y2KGlossyButton(
                            text = if (accountType == "PARENT_GUARDIAN") "Parent ✓" else "Parent",
                            isPink = true,
                            onClick = { accountType = "PARENT_GUARDIAN" },
                            modifier = Modifier.weight(1f)
                        )
                    }
                    Spacer(Modifier.height(14.dp))
                    Y2KGlossyButton(
                        text = if (loading) "Creating..." else "Register",
                        enabled = !loading,
                        modifier = Modifier.fillMaxWidth(),
                        onClick = {
                            scope.launch {
                                loading = true
                                error = null
                                runCatching {
                                    api.register(
                                        RegisterPayload(
                                            email = email.trim(),
                                            phone = phone.trim().ifBlank { null },
                                            fullName = fullName.trim(),
                                            password = password,
                                            accountType = accountType,
                                            instituteId = selectedInstituteId
                                        )
                                    )
                                }.onSuccess { res -> onRegistered(email.trim(), res.devVerificationCode) }
                                    .onFailure { error = it.message ?: "Registration failed" }
                                loading = false
                            }
                        }
                    )
                    Spacer(Modifier.height(8.dp))
                    Y2KGlossyButton(text = "Back to Sign In", isPink = true, modifier = Modifier.fillMaxWidth(), onClick = onBackToLogin)
                }
            }
        }
    }
}

// 5. Account Verification Screen
@Composable
fun AccountVerificationScreen(
    api: ApiClient,
    email: String,
    devHintCode: String? = null,
    onVerified: () -> Unit
) {
    SecureScreenFlag()
    val scope = rememberCoroutineScope()
    var code by remember { mutableStateOf(devHintCode.orEmpty()) }
    var error by remember { mutableStateOf<String?>(null) }

    Y2KBackground {
        Column(modifier = Modifier.fillMaxSize().padding(24.dp), verticalArrangement = Arrangement.Center) {
            Y2KGlossyCard {
                Text("Verify Your Account", style = MaterialTheme.typography.headlineMedium)
                Spacer(Modifier.height(6.dp))
                Text("Enter the 6-digit verification code sent to $email.", style = MaterialTheme.typography.bodyMedium)
                if (!devHintCode.isNullOrBlank()) {
                    Spacer(Modifier.height(6.dp))
                    Text("Local dev code: $devHintCode", color = Y2KColors.ElectricBlue, fontWeight = FontWeight.Bold)
                }
                Spacer(Modifier.height(12.dp))
                error?.let { Text(it, color = Y2KColors.DeepPink, fontWeight = FontWeight.Bold) }
                Y2KTextField(value = code, onValueChange = { code = it }, label = "Verification Code")
                Spacer(Modifier.height(14.dp))
                Y2KGlossyButton(
                    text = "Verify & Continue",
                    modifier = Modifier.fillMaxWidth(),
                    onClick = {
                        scope.launch {
                            runCatching { api.verifyAccount(email, code.trim()) }
                                .onSuccess { onVerified() }
                                .onFailure { error = it.message ?: "Invalid code" }
                        }
                    }
                )
            }
        }
    }
}

// 6. Institute Discovery / Joining Screen
@Composable
fun InstituteDiscoveryScreen(
    api: ApiClient,
    onSelectInstitute: (InstituteSummary) -> Unit
) {
    var city by remember { mutableStateOf("") }
    var institutes by remember { mutableStateOf<List<InstituteSummary>>(emptyList()) }
    val scope = rememberCoroutineScope()

    LaunchedEffect(Unit) {
        runCatching { api.discoverInstitutes() }.onSuccess { institutes = it }
    }

    Y2KBackground {
        Column(modifier = Modifier.fillMaxSize().padding(16.dp)) {
            Y2KGlossyCard {
                Text("Discover Coaching Institutes", style = MaterialTheme.typography.titleLarge)
                Spacer(Modifier.height(8.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                    Y2KTextField(
                        value = city,
                        onValueChange = { city = it },
                        label = "Filter by city",
                        modifier = Modifier.weight(1f)
                    )
                    Y2KGlossyButton(
                        text = "Search",
                        onClick = {
                            scope.launch {
                                runCatching { api.discoverInstitutes(city) }.onSuccess { institutes = it }
                            }
                        }
                    )
                }
            }
            Spacer(Modifier.height(12.dp))
            LazyColumn(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                items(institutes) { inst ->
                    Y2KGlossyCard(onClick = { onSelectInstitute(inst) }) {
                        Text(inst.name, style = MaterialTheme.typography.titleMedium)
                        Text("${inst.city} • ${inst.contactPhone}", style = MaterialTheme.typography.bodyMedium)
                    }
                }
                if (institutes.isEmpty()) {
                    item {
                        Y2KGlossyCard {
                            Text("No institutes found yet. Try clearing the city filter.", style = MaterialTheme.typography.bodyMedium)
                        }
                    }
                }
            }
        }
    }
}
