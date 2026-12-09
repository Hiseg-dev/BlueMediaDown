package com.bluemedia.down.model

enum class MediaType { VIDEO, AUDIO }

enum class TaskStatus { QUEUED, DOWNLOADING, CONVERTING, DONE, ERROR, PAUSED }

data class DownloadTask(
    val id: String,
    val title: String,
    val spec: String,
    val status: TaskStatus,
    val progress: Float,
    val detail: String,
    val outputPath: String? = null,
    val isAudio: Boolean = false,
    val converted: Boolean = false,
)

data class MediaPreview(
    val title: String,
    val channel: String,
    val duration: String,
    val durationSec: Int = 0,
    val thumbnailUrl: String? = null,
    val aspectRatio: Float = 16f / 9f,
)
