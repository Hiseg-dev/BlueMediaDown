package com.bluemedia.down.feature.home

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.ContentCut
import androidx.compose.material.icons.outlined.ContentPaste
import androidx.compose.material.icons.outlined.DirectionsCar
import androidx.compose.material.icons.outlined.Download
import androidx.compose.material.icons.outlined.Link
import androidx.compose.material.icons.outlined.Search
import androidx.compose.material.icons.outlined.Settings
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.FilledTonalButton
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.RangeSlider
import androidx.compose.material3.Switch
import androidx.compose.material3.Tab
import androidx.compose.material3.TabRow
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalClipboardManager
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import coil.compose.AsyncImage
import com.bluemedia.down.core.DownloadSpec
import com.bluemedia.down.data.DownloadViewModel
import com.bluemedia.down.model.MediaPreview
import com.bluemedia.down.ui.components.MonoPill
import com.bluemedia.down.ui.components.SpecSelector
import com.bluemedia.down.ui.theme.SlateVariant

@Composable
fun HomeScreen(vm: DownloadViewModel, onEnqueued: () -> Unit = {}) {
    var url by remember { mutableStateOf("") }
    var isPlaylist by remember { mutableStateOf(false) }
    var formatIndex by remember { mutableIntStateOf(0) }
    var resolution by remember { mutableStateOf("1080p") }
    var fps by remember { mutableStateOf("original") }
    var bitrate by remember { mutableStateOf("128kbps") }
    var trimEnabled by remember { mutableStateOf(true) }
    var trimRange by remember { mutableStateOf(0f..300f) }

    val metadata by vm.metadata.collectAsState()
    val resolving by vm.resolving.collectAsState()
    val clipboard = LocalClipboardManager.current

    val durationSec = metadata?.durationSec ?: 0
    val trimAvailable = durationSec > 0
    LaunchedEffect(durationSec) {
        if (durationSec > 0) {
            trimRange = 0f..durationSec.toFloat()
        }
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.fillMaxWidth()) {
            Box(
                modifier = Modifier
                    .size(36.dp)
                    .clip(RoundedCornerShape(10.dp))
                    .background(MaterialTheme.colorScheme.primaryContainer),
                contentAlignment = Alignment.Center,
            ) {
                Icon(Icons.Outlined.Download, contentDescription = null, tint = MaterialTheme.colorScheme.primary)
            }
            Spacer(Modifier.width(12.dp))
            Text("BlueMediaDowns", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold)
            Spacer(Modifier.weight(1f))
            IconButton(onClick = {}) {
                Icon(Icons.Outlined.Settings, contentDescription = "Ajustes")
            }
        }

        SourceCard(
            url = url,
            onUrl = { url = it },
            resolving = resolving,
            onPaste = { clipboard.getText()?.text?.let { if (it.isNotBlank()) url = it } },
            onFetch = { vm.resolve(url) },
        )
        PreviewCard(metadata, isPlaylist) { isPlaylist = it }
        FilledTonalButton(
            onClick = {
                resolution = "360p"
                fps = "23fps"
                bitrate = "96kbps"
            },
            modifier = Modifier.fillMaxWidth(),
            shape = RoundedCornerShape(20.dp),
        ) {
            Icon(Icons.Outlined.DirectionsCar, contentDescription = null)
            Spacer(Modifier.width(8.dp))
            Text("Preset Autorrádio: 360p · 23fps · 96k")
        }
        QualityCard(
            formatIndex = formatIndex,
            onFormat = { formatIndex = it },
            resolution = resolution,
            onResolution = { resolution = it },
            fps = fps,
            onFps = { fps = it },
            bitrate = bitrate,
            onBitrate = { bitrate = it },
        )
        TrimCard(
            enabled = trimEnabled,
            available = trimAvailable,
            onEnabled = { trimEnabled = it },
            range = trimRange,
            maxSeconds = durationSec.coerceAtLeast(1),
            onRange = { trimRange = it },
        )

        Button(
            onClick = {
                vm.download(
                    DownloadSpec(
                        url = url,
                        isAudio = formatIndex == 1,
                        resolution = resolution,
                        fps = fps,
                        bitrate = bitrate,
                        trimStartSec = if (trimEnabled && trimAvailable) trimRange.start.toInt() else null,
                        trimEndSec = if (trimEnabled && trimAvailable) trimRange.endInclusive.toInt() else null,
                        isPlaylist = isPlaylist,
                    )
                )
                onEnqueued()
            },
            enabled = url.isNotBlank(),
            modifier = Modifier
                .fillMaxWidth()
                .height(52.dp),
            shape = RoundedCornerShape(28.dp),
        ) {
            Icon(Icons.Outlined.Download, contentDescription = null)
            Spacer(Modifier.width(8.dp))
            Text("Adicionar à Fila / Baixar", fontWeight = FontWeight.SemiBold)
        }
        Spacer(Modifier.height(8.dp))
    }
}

@Composable
private fun SourceCard(
    url: String,
    onUrl: (String) -> Unit,
    resolving: Boolean,
    onPaste: () -> Unit,
    onFetch: () -> Unit,
) {
    Card(
        shape = RoundedCornerShape(16.dp),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
    ) {
        Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text("Link da Mídia", style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
            OutlinedTextField(
                value = url,
                onValueChange = onUrl,
                modifier = Modifier.fillMaxWidth(),
                placeholder = { Text("Cole a URL do vídeo ou playlist...") },
                leadingIcon = { Icon(Icons.Outlined.Link, contentDescription = null) },
                singleLine = true,
                shape = RoundedCornerShape(12.dp),
            )
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                FilledTonalButton(onClick = onPaste, modifier = Modifier.weight(1f), shape = RoundedCornerShape(28.dp)) {
                    Icon(Icons.Outlined.ContentPaste, contentDescription = null)
                    Spacer(Modifier.width(6.dp))
                    Text("Colar")
                }
                Button(onClick = onFetch, enabled = !resolving, modifier = Modifier.weight(1f), shape = RoundedCornerShape(28.dp)) {
                    if (resolving) {
                        CircularProgressIndicator(modifier = Modifier.size(18.dp), strokeWidth = 2.dp)
                    } else {
                        Icon(Icons.Outlined.Search, contentDescription = null)
                    }
                    Spacer(Modifier.width(6.dp))
                    Text(if (resolving) "Buscando..." else "Buscar")
                }
            }
        }
    }
}

@Composable
private fun PreviewCard(preview: MediaPreview?, isPlaylist: Boolean, onPlaylist: (Boolean) -> Unit) {
    Card(
        shape = RoundedCornerShape(16.dp),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
    ) {
        Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .aspectRatio(preview?.aspectRatio ?: (16f / 9f))
                    .clip(RoundedCornerShape(12.dp))
                    .background(SlateVariant),
            ) {
                if (!preview?.thumbnailUrl.isNullOrBlank()) {
                    AsyncImage(
                        model = preview?.thumbnailUrl,
                        contentDescription = preview?.title,
                        contentScale = ContentScale.Crop,
                        modifier = Modifier.fillMaxSize(),
                    )
                }
                MonoPill(
                    text = preview?.duration ?: "--:--",
                    modifier = Modifier
                        .align(Alignment.BottomEnd)
                        .padding(8.dp),
                )
            }
            Text(
                preview?.title ?: "Cole a URL e toque em Buscar",
                style = MaterialTheme.typography.titleMedium,
                fontWeight = FontWeight.SemiBold,
                maxLines = 2,
            )
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                Text(
                    preview?.channel ?: "—",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    modifier = Modifier.weight(1f),
                )
                Spacer(Modifier.width(8.dp))
                Text(
                    preview?.duration ?: "--:--",
                    style = MaterialTheme.typography.bodySmall,
                    fontFamily = FontFamily.Monospace,
                    color = MaterialTheme.colorScheme.primary,
                )
            }
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Text("Vídeo Único", style = MaterialTheme.typography.labelMedium)
                Spacer(Modifier.weight(1f))
                Switch(checked = isPlaylist, onCheckedChange = onPlaylist)
                Spacer(Modifier.weight(1f))
                Text(
                    "Playlist Completa",
                    style = MaterialTheme.typography.labelMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
            }
        }
    }
}

@Composable
private fun QualityCard(
    formatIndex: Int,
    onFormat: (Int) -> Unit,
    resolution: String,
    onResolution: (String) -> Unit,
    fps: String,
    onFps: (String) -> Unit,
    bitrate: String,
    onBitrate: (String) -> Unit,
) {
    Card(
        shape = RoundedCornerShape(16.dp),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
    ) {
        Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            TabRow(selectedTabIndex = formatIndex, containerColor = MaterialTheme.colorScheme.surface) {
                Tab(selected = formatIndex == 0, onClick = { onFormat(0) }, text = { Text("Vídeo (MP4/MKV)") })
                Tab(selected = formatIndex == 1, onClick = { onFormat(1) }, text = { Text("Áudio (MP3/M4A)") })
            }
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                SpecSelector("Resolução", resolution, listOf("360p", "720p", "1080p", "4K"), onResolution, Modifier.weight(1f))
                SpecSelector("FPS", fps, listOf("original", "23fps", "30fps", "60fps"), onFps, Modifier.weight(1f))
                SpecSelector("Bitrate", bitrate, listOf("64kbps", "96kbps", "128kbps", "192kbps", "320kbps"), onBitrate, Modifier.weight(1f))
            }
        }
    }
}

@Composable
private fun TrimCard(
    enabled: Boolean,
    available: Boolean,
    onEnabled: (Boolean) -> Unit,
    range: ClosedFloatingPointRange<Float>,
    maxSeconds: Int,
    onRange: (ClosedFloatingPointRange<Float>) -> Unit,
) {
    Card(
        shape = RoundedCornerShape(16.dp),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
    ) {
        Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.fillMaxWidth()) {
                Icon(Icons.Outlined.ContentCut, contentDescription = null, tint = MaterialTheme.colorScheme.primary)
                Spacer(Modifier.width(8.dp))
                Text("Recortar Clipe", style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.SemiBold)
                Spacer(Modifier.weight(1f))
                Switch(checked = enabled && available, onCheckedChange = onEnabled, enabled = available)
            }
            if (!available) {
                Text(
                    "Busque a mídia para habilitar o recorte.",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
            } else if (enabled) {
                RangeSlider(value = range, onValueChange = onRange, valueRange = 0f..maxSeconds.toFloat())
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                    Column {
                        Text("Início", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        Text(mmss(range.start), fontFamily = FontFamily.Monospace, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.primary)
                    }
                    MonoPill("Duração: " + mmss(range.endInclusive - range.start))
                    Column(horizontalAlignment = Alignment.End) {
                        Text("Fim", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        Text(mmss(range.endInclusive), fontFamily = FontFamily.Monospace, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.primary)
                    }
                }
            }
        }
    }
}

private fun mmss(seconds: Float): String {
    val total = seconds.toInt().coerceAtLeast(0)
    return "%02d:%02d".format(total / 60, total % 60)
}
