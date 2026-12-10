package com.udaanflow.app.ui.theme

import androidx.compose.material3.LocalContentColor
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp

object ThemeState {
    var isDark by mutableStateOf(false)
}

object Y2KColors {
    val CanvasTop: Color get() = if (ThemeState.isDark) Color(0xFF0A0D14) else Color(0xFFF5F4EE)
    val CardBg: Color get() = if (ThemeState.isDark) Color(0xFF141923) else Color(0xFFFFFFFF)
    val CardBorder: Color get() = if (ThemeState.isDark) Color(0xFF242C3D) else Color(0xFFE6E4DC)
    val SandPill: Color get() = if (ThemeState.isDark) Color(0xFF1E2636) else Color(0xFFEAE8DF)
    val LimeAccent: Color get() = Color(0xFFB4F03A)
    val SkyAccent: Color get() = Color(0xFF7DD3FC)
    val LavenderAccent: Color get() = Color(0xFFC084FC)
    val CoralAccent: Color get() = Color(0xFFFB923C)
    val PinkAccent: Color get() = Color(0xFFF472B6)
    val SafeGreen: Color get() = if (ThemeState.isDark) Color(0xFF4ADE80) else Color(0xFF15803D)
    val ElectricBlue: Color get() = if (ThemeState.isDark) Color(0xFF3B82F6) else Color(0xFF111827)
    val SkyBlue: Color get() = if (ThemeState.isDark) Color(0xFF60A5FA) else Color(0xFF2563EB)
    val HotPink: Color get() = if (ThemeState.isDark) Color(0xFFFB7185) else Color(0xFFDC2626)
    val DeepPink: Color get() = if (ThemeState.isDark) Color(0xFFFB7185) else Color(0xFFDC2626)
    val Ink: Color get() = if (ThemeState.isDark) Color(0xFFF8FAFC) else Color(0xFF111827)
    val Slate: Color get() = if (ThemeState.isDark) Color(0xFF94A3B8) else Color(0xFF6B7280)
    val InputBg: Color get() = if (ThemeState.isDark) Color(0xFF0E121B) else Color(0xFFFFFFFF)
    val ChromeMid: Color get() = if (ThemeState.isDark) Color(0xFF2C3548) else Color(0xFFD6D3C9)
}

@Composable
fun UdaanFlowTheme(content: @Composable () -> Unit) {
    val isDark = ThemeState.isDark
    val scheme = if (isDark) {
        darkColorScheme(
            primary = Y2KColors.ElectricBlue,
            secondary = Y2KColors.LimeAccent,
            tertiary = Y2KColors.LavenderAccent,
            background = Y2KColors.CanvasTop,
            surface = Y2KColors.CardBg,
            onPrimary = Color.White,
            onSecondary = Color(0xFF111827),
            onBackground = Y2KColors.Ink,
            onSurface = Y2KColors.Ink
        )
    } else {
        lightColorScheme(
            primary = Y2KColors.Ink,
            secondary = Y2KColors.LimeAccent,
            tertiary = Y2KColors.LavenderAccent,
            background = Y2KColors.CanvasTop,
            surface = Y2KColors.CardBg,
            onPrimary = Color.White,
            onSecondary = Y2KColors.Ink,
            onBackground = Y2KColors.Ink,
            onSurface = Y2KColors.Ink
        )
    }

    val typography = Typography(
        headlineMedium = TextStyle(fontSize = 24.sp, fontWeight = FontWeight.Bold, color = Y2KColors.Ink),
        titleLarge = TextStyle(fontSize = 20.sp, fontWeight = FontWeight.Bold, color = Y2KColors.Ink),
        titleMedium = TextStyle(fontSize = 16.sp, fontWeight = FontWeight.SemiBold, color = Y2KColors.Ink),
        bodyLarge = TextStyle(fontSize = 15.sp, fontWeight = FontWeight.Normal, color = Y2KColors.Ink),
        bodyMedium = TextStyle(fontSize = 14.sp, fontWeight = FontWeight.Normal, color = Y2KColors.Slate),
        bodySmall = TextStyle(fontSize = 12.sp, fontWeight = FontWeight.Normal, color = Y2KColors.Slate),
        labelMedium = TextStyle(fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = Y2KColors.Ink)
    )

    MaterialTheme(
        colorScheme = scheme,
        typography = typography
    ) {
        CompositionLocalProvider(LocalContentColor provides Y2KColors.Ink) {
            content()
        }
    }
}
