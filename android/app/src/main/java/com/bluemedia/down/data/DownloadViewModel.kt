package com.bluemedia.down.data

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.bluemedia.down.App
import com.bluemedia.down.core.DownloadEngine
import com.bluemedia.down.core.DownloadSpec
import com.bluemedia.down.model.DownloadTask
import com.bluemedia.down.model.MediaPreview
import com.bluemedia.down.model.TaskStatus
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import java.io.File
import java.util.UUID

class DownloadViewModel(app: Application) : AndroidViewModel(app) {

    private val _tasks = MutableStateFlow<List<DownloadTask>>(emptyList())
    val tasks: StateFlow<List<DownloadTask>> = _tasks.asStateFlow()

    private val _metadata = MutableStateFlow<MediaPreview?>(null)
    val metadata: StateFlow<MediaPreview?> = _metadata.asStateFlow()

    private val _resolving = MutableStateFlow(false)
    val resolving: StateFlow<Boolean> = _resolving.asStateFlow()

    init {
        _tasks.value = TaskStore.load(getApplication())
    }

    fun resolve(url: String) {
        if (url.isBlank()) return
        _resolving.value = true
        viewModelScope.launch(Dispatchers.IO) {
            try {
                val info = DownloadEngine.resolve(getApplication<Application>(), url)
                val width = info.width
                val height = info.height
                val aspect = if (width > 0 && height > 0) {
                    (width.toFloat() / height.toFloat()).coerceIn(0.4f, 2.5f)
                } else {
                    16f / 9f
                }
                _metadata.value = MediaPreview(
                    title = info.title ?: url,
                    channel = info.uploader ?: "Desconhecido",
                    duration = if (info.duration > 0) fmtDur(info.duration) else "--:--",
                    durationSec = if (info.duration > 0) info.duration else 0,
                    thumbnailUrl = info.thumbnail,
                    aspectRatio = aspect,
                )
            } catch (e: Exception) {
                android.util.Log.e("BlueMediaDown", "resolve", e)
                val raw = App.initError?.let { "Init: $it" } ?: (e.message ?: e.toString())
                val low = raw.lowercase()
                val hint = if (listOf("login", "cookies", "private", "sign in", "rate-limit", "rate limit", "empty media", "not a bot").any { low.contains(it) }) {
                    "\n\nSe for Instagram/Facebook/X, importe cookies em Ajustes."
                } else {
                    ""
                }
                _metadata.value = MediaPreview("Falha ao buscar", raw + hint, "--:--")
            } finally {
                _resolving.value = false
            }
        }
    }

    fun clearPreview() {
        _metadata.value = null
    }

    fun download(spec: DownloadSpec) {
        val id = UUID.randomUUID().toString()
        val label = specLabel(spec)
        val initialTitle = _metadata.value?.title ?: spec.url
        _tasks.update {
            it + DownloadTask(
                id = id,
                title = initialTitle,
                spec = label,
                status = TaskStatus.QUEUED,
                progress = 0f,
                detail = "Na fila",
                isAudio = spec.isAudio,
            )
        }
        persist()

        viewModelScope.launch(Dispatchers.IO) {
            update(id) { it.copy(status = TaskStatus.DOWNLOADING, detail = "Iniciando...") }
            val file = runCatching {
                DownloadEngine.download(getApplication(), spec, id) { progress, line ->
                    val detail = line.trim().take(90)
                    update(id) {
                        it.copy(
                            status = TaskStatus.DOWNLOADING,
                            progress = progress,
                            detail = if (detail.isNotEmpty()) detail else "Baixando...",
                        )
                    }
                }
            }.getOrNull()

            if (file != null) {
                update(id) {
                    it.copy(
                        status = TaskStatus.DONE,
                        progress = 1f,
                        detail = "Concluído • ${file.name}",
                        outputPath = file.absolutePath,
                    )
                }
            } else {
                update(id) { it.copy(status = TaskStatus.ERROR, detail = "Falha no download") }
            }
            persist()
        }
    }

    fun convert(taskId: String, height: Int = 360) {
        val task = _tasks.value.firstOrNull { it.id == taskId } ?: return
        val path = task.outputPath ?: return
        viewModelScope.launch(Dispatchers.IO) {
            update(taskId) { it.copy(status = TaskStatus.CONVERTING, detail = "Convertendo ${height}p...") }
            val output = runCatching {
                DownloadEngine.convertToHeight(getApplication(), File(path), height) { line ->
                    val detail = line.trim().take(90)
                    if (detail.isNotEmpty()) update(taskId) { it.copy(detail = detail) }
                }
            }.getOrNull()

            if (output != null) {
                update(taskId) {
                    it.copy(
                        status = TaskStatus.DONE,
                        progress = 1f,
                        detail = "Convertido • ${output.name}",
                        outputPath = output.absolutePath,
                        converted = true,
                    )
                }
            } else {
                update(taskId) { it.copy(status = TaskStatus.ERROR, detail = "Falha na conversão") }
            }
            persist()
        }
    }

    fun cancel(taskId: String) {
        DownloadEngine.cancel(taskId)
        update(taskId) { it.copy(status = TaskStatus.PAUSED, detail = "Cancelado") }
        persist()
    }

    private fun persist() {
        TaskStore.save(getApplication(), _tasks.value)
    }

    private fun update(id: String, transform: (DownloadTask) -> DownloadTask) {
        _tasks.update { list -> list.map { if (it.id == id) transform(it) else it } }
    }

    private fun fmtDur(seconds: Int): String =
        "%02d:%02d".format(seconds / 60, seconds % 60)

    private fun specLabel(spec: DownloadSpec): String =
        if (spec.isAudio) "${spec.bitrate} • MP3"
        else "${spec.resolution} • ${spec.fps} • ${spec.bitrate} • MP4"
}
