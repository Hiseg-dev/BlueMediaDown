package com.bluemedia.down.core

import android.content.Context
import android.os.Build
import android.os.Environment
import android.util.Log
import com.yausername.youtubedl_android.YoutubeDL
import com.yausername.youtubedl_android.YoutubeDLRequest
import com.yausername.youtubedl_android.mapper.VideoInfo
import java.io.File

data class DownloadSpec(
    val url: String,
    val isAudio: Boolean,
    val resolution: String,
    val fps: String,
    val bitrate: String,
    val trimStartSec: Int?,
    val trimEndSec: Int?,
    val isPlaylist: Boolean,
)

object DownloadEngine {

    fun outputDir(context: Context, isAudio: Boolean): File {
        val publicBase = Environment.getExternalStoragePublicDirectory(
            if (isAudio) Environment.DIRECTORY_MUSIC else Environment.DIRECTORY_DOWNLOADS
        )
        val publicDir = File(publicBase, "BlueMediaDowns")
        val hasAccess = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            Environment.isExternalStorageManager()
        } else {
            true
        }
        var target = if (hasAccess) publicDir else File(context.getExternalFilesDir(null), "BlueMediaDowns")
        target.mkdirs()
        if (!target.canWrite()) {
            target = File(context.getExternalFilesDir(null), "BlueMediaDowns").apply { mkdirs() }
        }
        return target
    }

    fun resolve(context: Context, url: String): VideoInfo {
        val request = YoutubeDLRequest(url).apply {
            addOption("--no-warnings")
            addOption("--no-playlist")
        }
        return try {
            YoutubeDL.getInstance().getInfo(request)
        } catch (first: Exception) {
            Log.e("BlueMediaDown", "resolve falhou; atualizando yt-dlp", first)
            runCatching {
                YoutubeDL.getInstance().updateYoutubeDL(context, YoutubeDL.UpdateChannel.STABLE)
            }.onFailure { Log.e("BlueMediaDown", "update yt-dlp falhou", it) }
            YoutubeDL.getInstance().getInfo(request)
        }
    }

    fun download(
        context: Context,
        spec: DownloadSpec,
        processId: String,
        onProgress: (Float, String) -> Unit,
    ): File? {
        val outDir = outputDir(context, spec.isAudio)
        val template = if (spec.isPlaylist) {
            File(outDir, "%(playlist_title,uploader,title).50s/%(playlist_index&{}s - |)s%(title).70s.%(ext)s")
        } else {
            File(outDir, "%(title).70s.%(ext)s")
        }

        val req = YoutubeDLRequest(spec.url)
        req.addOption("--no-mtime")
        req.addOption("--no-warnings")
        req.addOption("--print", "after_move:filepath")
        req.addOption("-o", template.absolutePath)
        if (!spec.isPlaylist) {
            req.addOption("--no-playlist")
        }

        if (spec.isAudio) {
            req.addOption("-f", "bestaudio/best")
            req.addOption("-x")
            req.addOption("--audio-format", "mp3")
            req.addOption("--audio-quality", "0")
        } else {
            val height = when (spec.resolution) {
                "720p" -> 720
                "4K" -> 2160
                else -> 1080
            }
            req.addOption("-f", "bestvideo[height<=$height]+bestaudio/best[height<=$height]/best")
            req.addOption("--merge-output-format", "mp4")
        }

        if (spec.trimStartSec != null || spec.trimEndSec != null) {
            val start = spec.trimStartSec?.let(::fmtTime) ?: ""
            val end = spec.trimEndSec?.let(::fmtTime) ?: "inf"
            req.addOption("--download-sections", "*$start-$end")
        }

        val response = YoutubeDL.getInstance().execute(req, processId) { progress, _, line ->
            onProgress((progress / 100f).coerceIn(0f, 1f), line)
        }

        return response.out
            .lineSequence()
            .map { it.trim() }
            .filter { it.isNotEmpty() }
            .map(::File)
            .lastOrNull { it.exists() && it.isFile }
    }

    fun convertToHeight(
        context: Context,
        input: File,
        height: Int,
        onLog: (String) -> Unit,
    ): File? {
        val nativeDir = context.applicationInfo.nativeLibraryDir
        val exe = File(nativeDir, "libffmpeg.so")
        val libDir = File(context.noBackupFilesDir, "youtubedl-android/packages/ffmpeg/usr/lib")
        val output = File(input.parentFile, input.nameWithoutExtension + "_${height}p.mp4")

        val cmd = listOf(
            exe.absolutePath,
            "-y", "-hide_banner",
            "-i", input.absolutePath,
            "-vf", "scale=-2:$height",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "26",
            "-profile:v", "baseline", "-level", "3.1", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k",
            "-movflags", "+faststart",
            output.absolutePath,
        )
        val pb = ProcessBuilder(cmd).redirectErrorStream(true)
        pb.environment()["LD_LIBRARY_PATH"] = libDir.absolutePath + ":" + nativeDir
        return runCatching {
            val process = pb.start()
            process.inputStream.bufferedReader().forEachLine(onLog)
            val code = process.waitFor()
            if (code == 0 && output.exists()) output else null
        }.getOrNull()
    }

    fun cancel(processId: String) {
        runCatching { YoutubeDL.getInstance().destroyProcessById(processId) }
    }

    private fun fmtTime(total: Int): String {
        val h = total / 3600
        val m = (total % 3600) / 60
        val s = total % 60
        return "%02d:%02d:%02d".format(h, m, s)
    }
}
