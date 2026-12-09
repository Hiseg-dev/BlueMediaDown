package com.bluemedia.down.feature.queue

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Close
import androidx.compose.material.icons.outlined.Pause
import androidx.compose.material.icons.outlined.PlayArrow
import androidx.compose.material.icons.outlined.SelectAll
import androidx.compose.material.icons.outlined.Settings
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Tab
import androidx.compose.material3.TabRow
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.bluemedia.down.data.DownloadViewModel
import com.bluemedia.down.model.DownloadTask
import com.bluemedia.down.model.TaskStatus
import com.bluemedia.down.ui.theme.SlateVariant
import com.bluemedia.down.util.FileShare

@Composable
fun QueueScreen(vm: DownloadViewModel) {
    var tab by remember { mutableIntStateOf(0) }
    val tasks by vm.tasks.collectAsState()

    val visible = when (tab) {
        0 -> tasks.filter {
            it.status == TaskStatus.QUEUED ||
                it.status == TaskStatus.DOWNLOADING ||
                it.status == TaskStatus.CONVERTING
        }
        1 -> tasks.filter {
            it.status == TaskStatus.CONVERTING ||
                (it.status == TaskStatus.DONE && !it.isAudio && !it.converted)
        }
        else -> tasks.filter {
            it.status == TaskStatus.DONE || it.status == TaskStatus.PAUSED || it.status == TaskStatus.ERROR
        }
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.fillMaxWidth()) {
            Text("Downloads e Fila", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold)
            Spacer(Modifier.weight(1f))
            IconButton(onClick = {}) {
                Icon(Icons.Outlined.Settings, contentDescription = "Ajustes")
            }
        }

        TabRow(selectedTabIndex = tab, containerColor = MaterialTheme.colorScheme.surface) {
            Tab(selected = tab == 0, onClick = { tab = 0 }, text = { Text("Ativos") })
            Tab(selected = tab == 1, onClick = { tab = 1 }, text = { Text("Conversão") })
            Tab(selected = tab == 2, onClick = { tab = 2 }, text = { Text("Concluídos") })
        }

        LazyColumn(
            verticalArrangement = Arrangement.spacedBy(12.dp),
            modifier = Modifier.weight(1f),
        ) {
            items(visible, key = { it.id }) { task ->
                TaskCard(
                    task = task,
                    onCancel = { vm.cancel(task.id) },
                    onConvert = { vm.convert(task.id, 360) },
                )
            }
            if (visible.isEmpty()) {
                item {
                    Text(
                        "Nenhum item.",
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        modifier = Modifier.padding(16.dp),
                    )
                }
            }
        }

        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
            OutlinedButton(onClick = {}, modifier = Modifier.weight(1f), shape = RoundedCornerShape(28.dp)) {
                Icon(Icons.Outlined.SelectAll, contentDescription = null)
                Spacer(Modifier.width(4.dp))
                Text("Selecionar Tudo", maxLines = 1)
            }
            Button(onClick = {}, modifier = Modifier.weight(1f), shape = RoundedCornerShape(28.dp)) {
                Icon(Icons.Outlined.PlayArrow, contentDescription = null)
                Spacer(Modifier.width(4.dp))
                Text("Iniciar Tudo", maxLines = 1)
            }
        }
    }
}

@Composable
private fun TaskCard(task: DownloadTask, onCancel: () -> Unit, onConvert: () -> Unit) {
    Card(
        shape = RoundedCornerShape(16.dp),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
    ) {
        Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Box(
                    Modifier
                        .width(72.dp)
                        .height(52.dp)
                        .clip(RoundedCornerShape(8.dp))
                        .background(SlateVariant),
                )
                Spacer(Modifier.width(12.dp))
                Column(Modifier.weight(1f)) {
                    Text(
                        task.title,
                        style = MaterialTheme.typography.titleSmall,
                        fontWeight = FontWeight.Medium,
                        maxLines = 2,
                    )
                    Spacer(Modifier.height(4.dp))
                    Text(
                        task.spec,
                        style = MaterialTheme.typography.labelSmall,
                        fontFamily = FontFamily.Monospace,
                        color = MaterialTheme.colorScheme.primary,
                    )
                }
                if (task.status == TaskStatus.DOWNLOADING || task.status == TaskStatus.QUEUED) {
                    IconButton(onClick = {}) {
                        Icon(Icons.Outlined.Pause, contentDescription = "Pausar")
                    }
                    IconButton(onClick = onCancel) {
                        Icon(Icons.Outlined.Close, contentDescription = "Cancelar")
                    }
                }
            }
            LinearProgressIndicator(
                progress = { task.progress.coerceIn(0f, 1f) },
                modifier = Modifier
                    .fillMaxWidth()
                    .height(6.dp)
                    .clip(RoundedCornerShape(3.dp)),
            )
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                Text(
                    task.detail,
                    style = MaterialTheme.typography.bodySmall,
                    fontFamily = FontFamily.Monospace,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
                Text(
                    "${(task.progress * 100).toInt()}%",
                    style = MaterialTheme.typography.bodySmall,
                    fontFamily = FontFamily.Monospace,
                    color = MaterialTheme.colorScheme.primary,
                )
            }
            if (task.status == TaskStatus.DONE) {
                val context = LocalContext.current
                val path = task.outputPath
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    if (path != null) {
                        OutlinedButton(
                            onClick = { runCatching { FileShare.open(context, path) } },
                            modifier = Modifier.weight(1f),
                            shape = RoundedCornerShape(20.dp),
                        ) {
                            Text("Abrir", maxLines = 1)
                        }
                        OutlinedButton(
                            onClick = { runCatching { FileShare.share(context, path) } },
                            modifier = Modifier.weight(1f),
                            shape = RoundedCornerShape(20.dp),
                        ) {
                            Text("Enviar", maxLines = 1)
                        }
                    }
                    if (!task.isAudio && !task.converted) {
                        OutlinedButton(
                            onClick = onConvert,
                            modifier = Modifier.weight(1f),
                            shape = RoundedCornerShape(20.dp),
                        ) {
                            Text("360p", maxLines = 1)
                        }
                    }
                }
            }
        }
    }
}
