package com.bluemedia.down.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

private val DarkColors = darkColorScheme(
    primary = ElectricBlue,
    onPrimary = Color.White,
    primaryContainer = BlueContainer,
    onPrimaryContainer = OnBlueContainer,
    secondary = SecondaryBlue,
    onSecondary = Color(0xFF001A42),
    secondaryContainer = Color(0xFF182F59),
    onSecondaryContainer = OnBlueContainer,
    background = Charcoal,
    onBackground = TextPrimary,
    surface = SlateSurface,
    onSurface = TextPrimary,
    surfaceVariant = SlateVariant,
    onSurfaceVariant = TextSecondary,
    error = ErrorRed,
    errorContainer = Color(0xFF410002),
    onError = Color.White,
)

@Composable
fun BlueMediaDownTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = DarkColors,
        typography = AppTypography,
        content = content,
    )
}
