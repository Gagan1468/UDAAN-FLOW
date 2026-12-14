package com.udaanflow.app.ui.components

import androidx.compose.animation.core.Spring
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.spring
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ListAlt
import androidx.compose.material.icons.filled.CalendarMonth
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.filled.Notifications
import androidx.compose.material.icons.filled.Person
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.VisualTransformation
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.udaanflow.app.ui.theme.Y2KColors

@Composable
fun Y2KBackground(content: @Composable BoxScope.() -> Unit) {
    Box(
        modifier = Modifier
            .fillMaxSize()
            .background(Y2KColors.CanvasTop),
        content = content
    )
}

@Composable
fun Y2KGlossyCard(
    modifier: Modifier = Modifier,
    onClick: (() -> Unit)? = null,
    content: @Composable ColumnScope.() -> Unit
) {
    val shape = RoundedCornerShape(24.dp)
    val base = modifier
        .clip(shape)
        .background(Y2KColors.CardBg)
        .border(width = 1.dp, color = Y2KColors.CardBorder, shape = shape)
        .let { if (onClick != null) it.clickable(onClick = onClick) else it }
        .padding(16.dp)

    Column(modifier = base, content = content)
}

@Composable
fun Y2KGlossyButton(
    text: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    isPink: Boolean = false,
    enabled: Boolean = true
) {
    val bgColor = when {
        !enabled -> Y2KColors.ChromeMid
        isPink -> Y2KColors.SandPill
        else -> Y2KColors.LimeAccent
    }
    val textColor = when {
        !enabled -> Y2KColors.Slate
        isPink -> Y2KColors.Ink
        else -> Color(0xFF111827)
    }
    val interactionSource = remember { MutableInteractionSource() }
    val pressed by interactionSource.collectIsPressedAsState()
    val scale by animateFloatAsState(
        targetValue = if (pressed && enabled) 0.96f else 1f,
        animationSpec = spring(dampingRatio = 0.55f, stiffness = 520f),
        label = "springButtonScale"
    )
    Box(
        modifier = modifier
            .graphicsLayer {
                scaleX = scale
                scaleY = scale
            }
            .clip(CircleShape)
            .background(bgColor)
            .border(1.dp, Y2KColors.CardBorder, CircleShape)
            .clickable(
                interactionSource = interactionSource,
                indication = null,
                enabled = enabled,
                onClick = onClick
            )
            .padding(horizontal = 20.dp, vertical = 13.dp),
        contentAlignment = Alignment.Center
    ) {
        Text(
            text = text,
            color = textColor,
            fontWeight = FontWeight.SemiBold,
            fontSize = 14.sp
        )
    }
}

@Composable
fun SpringAnimatedBar(
    label: String,
    valueText: String,
    fraction: Float,
    barColor: Color
) {
    val animFraction by animateFloatAsState(
        targetValue = fraction.coerceIn(0.05f, 1f),
        animationSpec = spring(dampingRatio = Spring.DampingRatioLowBouncy, stiffness = 260f),
        label = "springBarFill"
    )
    Column(modifier = Modifier.fillMaxWidth().padding(vertical = 4.dp)) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween
        ) {
            Text(label, fontSize = 12.sp, color = Y2KColors.Slate, fontWeight = FontWeight.Medium)
            Text(valueText, fontSize = 12.sp, color = Y2KColors.Ink, fontWeight = FontWeight.Bold)
        }
        Spacer(Modifier.height(4.dp))
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .height(8.dp)
                .clip(CircleShape)
                .background(Y2KColors.CanvasTop)
        ) {
            Box(
                modifier = Modifier
                    .fillMaxWidth(animFraction)
                    .fillMaxHeight()
                    .clip(CircleShape)
                    .background(barColor)
            )
        }
    }
}

@Composable
fun Y2KStatusPill(status: String) {
    val bg = when (status) {
        "ADMITTED", "APPROVED", "DEBITED", "ACTIVE" -> Y2KColors.LimeAccent.copy(alpha = 0.45f)
        "FOLLOW_UP", "DEMO_SCHEDULED", "SKIPPED_ABSENT", "SKIPPED_HOLIDAY" -> Y2KColors.CoralAccent.copy(alpha = 0.22f)
        "REVOKED", "LOST" -> Color(0xFFFEE2E2)
        else -> Y2KColors.SandPill
    }
    val fg = when {
        status in setOf("ADMITTED", "APPROVED", "DEBITED", "ACTIVE") -> Color(0xFF111827)
        else -> Y2KColors.Ink
    }
    Box(
        modifier = Modifier
            .clip(CircleShape)
            .background(bg)
            .padding(horizontal = 12.dp, vertical = 5.dp)
    ) {
        Text(text = status, color = fg, fontSize = 11.sp, fontWeight = FontWeight.SemiBold)
    }
}

@Composable
fun Y2KTextField(
    value: String,
    onValueChange: (String) -> Unit,
    label: String,
    modifier: Modifier = Modifier,
    keyboardOptions: KeyboardOptions = KeyboardOptions.Default,
    visualTransformation: VisualTransformation = VisualTransformation.None,
    singleLine: Boolean = true
) {
    OutlinedTextField(
        value = value,
        onValueChange = onValueChange,
        label = { Text(label, color = Y2KColors.Slate) },
        textStyle = TextStyle(color = Y2KColors.Ink, fontSize = 15.sp, fontWeight = FontWeight.Medium),
        singleLine = singleLine,
        keyboardOptions = keyboardOptions,
        visualTransformation = visualTransformation,
        shape = RoundedCornerShape(16.dp),
        colors = OutlinedTextFieldDefaults.colors(
            focusedContainerColor = Y2KColors.InputBg,
            unfocusedContainerColor = Y2KColors.InputBg,
            focusedTextColor = Y2KColors.Ink,
            unfocusedTextColor = Y2KColors.Ink,
            focusedBorderColor = Y2KColors.Ink,
            unfocusedBorderColor = Y2KColors.ChromeMid,
            cursorColor = Y2KColors.Ink
        ),
        modifier = modifier.fillMaxWidth()
    )
}

/**
 * Floating white pill bottom navigation bar with Lime-Green active circle,
 * matching the uploaded reference UI.
 */
@Composable
fun Y2KBottomNav(
    currentRoute: String,
    onNavigate: (String) -> Unit
) {
    val items = listOf(
        Triple("home", "Home", Icons.Default.Home),
        Triple("enquiries", "Enquiries", Icons.AutoMirrored.Filled.ListAlt),
        Triple("schedule", "Schedule", Icons.Default.CalendarMonth),
        Triple("notifications", "Alerts", Icons.Default.Notifications),
        Triple("profile", "Profile", Icons.Default.Person)
    )
    Box(
        modifier = Modifier
            .fillMaxWidth()
            .background(Y2KColors.CanvasTop)
            .padding(horizontal = 16.dp, vertical = 10.dp),
        contentAlignment = Alignment.Center
    ) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .shadow(10.dp, RoundedCornerShape(32.dp), ambientColor = Color.Black.copy(alpha = 0.08f))
                .clip(RoundedCornerShape(32.dp))
                .background(Y2KColors.CardBg)
                .border(1.dp, Y2KColors.CardBorder, RoundedCornerShape(32.dp))
                .padding(horizontal = 10.dp, vertical = 8.dp),
            horizontalArrangement = Arrangement.SpaceAround,
            verticalAlignment = Alignment.CenterVertically
        ) {
            items.forEach { (route, label, icon) ->
                val selected = currentRoute == route
                Box(
                    modifier = Modifier
                        .size(44.dp)
                        .clip(CircleShape)
                        .background(if (selected) Y2KColors.LimeAccent else Color.Transparent)
                        .clickable { onNavigate(route) },
                    contentAlignment = Alignment.Center
                ) {
                    Icon(
                        icon,
                        contentDescription = label,
                        tint = if (selected) Color(0xFF111827) else Y2KColors.Slate,
                        modifier = Modifier.size(22.dp)
                    )
                }
            }
        }
    }
}
