package com.bluemedia.down.core

import android.content.Context
import android.os.Build
import android.os.Environment
import android.util.Log
import com.yausername.youtubedl_android.YoutubeDL
import com.yausername.youtubedl_android.YoutubeDLRequest
import com.yausername.youtubedl_android.mapper.VideoInfo
import com.bluemedia.down.util.Cookies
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

data class ResolvedMedia(
    val title: String,
    val uploader: String,
    val durationSec: Int,
    val thumbnail: String?,
    val aspectRatio: Float,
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

    fun resolve(context: Context, url: String): ResolvedMedia {
        if (KwaiScraper.isKwai(url)) {
            val info = KwaiScraper.fetch(url)
            return ResolvedMedia(
                title = info.title.ifBlank { "Vídeo do Kwai" },
                uploader = info.uploader,
                durationSec = info.durationSec,
                thumbnail = info.thumbnail,
                aspectRatio = 9f / 16f,
            )
        }

        val request = YoutubeDLRequest(url).apply {
            addOption("--no-warnings")
            addOption("--no-playlist")
            Cookies.file(context).takeIf { it.exists() && it.length() > 0 }?.let {
                addOption("--cookies", it.absolutePath)
            }
        }
        val video: VideoInfo = try {
            YoutubeDL.getInstance().getInfo(request)
        } catch (first: Exception) {
            Log.e("BlueMediaDown", "resolve falhou; atualizando yt-dlp", first)
            runCatching {
                YoutubeDL.getInstance().updateYoutubeDL(context, YoutubeDL.UpdateChannel.STABLE)
            }.onFailure { Log.e("BlueMediaDown", "update yt-dlp falhou", it) }
            YoutubeDL.getInstance().getInfo(request)
        }

        val width = video.width
        val height = video.height
        val aspect = if (width > 0 && height > 0) {
            (width.toFloat() / height.toFloat()).coerceIn(0.4f, 2.5f)
        } else {
            16f / 9f
        }
        return ResolvedMedia(
            title = video.title ?: url,
            uploader = video.uploader ?: "",
            durationSec = if (video.duration > 0) video.duration else 0,
            thumbnail = video.thumbnail,
            aspectRatio = aspect,
        )
    }

    fun download(
        context: Context,
        spec: DownloadSpec,
        processId: String,
        onProgress: (Float, String) -> Unit,
    ): File? {
        if (KwaiScraper.isKwai(spec.url)) {
            return downloadKwai(context, spec, onProgress)
        }
        val outDir = outputDir(context, spec.isAudio)
        val trimTag = buildTrimTag(spec)
        val template = if (spec.isPlaylist) {
            File(outDir, "%(playlist_title,uploader,title).50s/%(playlist_index&{}s - |)s%(title).70s$trimTag.%(ext)s")
        } else {
            File(outDir, "%(title).70s$trimTag.%(ext)s")
        }

        val req = YoutubeDLRequest(spec.url)
        req.addOption("--no-mtime")
        req.addOption("--no-warnings")
        Cookies.file(context).takeIf { it.exists() && it.length() > 0 }?.let {
            req.addOption("--cookies", it.absolutePath)
        }
        req.addOption("--print", "after_move:filepath")
        req.addOption("-o", template.absolutePath)
        if (!spec.isPlaylist) {
            req.addOption("--no-playlist")
        }

        val audioKbps = spec.bitrate.removeSuffix("kbps").toIntOrNull() ?: 128

        if (spec.isAudio) {
            req.addOption("-f", "bestaudio/best")
            req.addOption("-x")
            req.addOption("--audio-format", "mp3")
            req.addOption("--audio-quality", "${audioKbps}K")
        } else {
            val height = when (spec.resolution) {
                "360p" -> 360
                "720p" -> 720
                "4K" -> 2160
                else -> 1080
            }
            req.addOption("-f", "bestvideo[height<=$height]+bestaudio/bestvideo[width<=$height]+bestaudio/best[height<=$height]/best[width<=$height]/best")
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

        val downloaded = response.out
            .lineSequence()
            .map { it.trim() }
            .filter { it.isNotEmpty() }
            .map(::File)
            .lastOrNull { it.exists() && it.isFile }

        if (downloaded == null) {
            return null
        }

        if (spec.isAudio) {
            return finalizeName(downloaded, spec)
        }

        val fpsInt = if (spec.fps == "original") null else spec.fps.removeSuffix("fps").toIntOrNull()
        val wantAudioDown = audioKbps < 128
        val scaleHeight = if (spec.resolution == "360p") 360 else null

        var result = downloaded
        if (fpsInt != null || wantAudioDown || scaleHeight != null) {
            val compressed = compressVideo(context, downloaded, fpsInt, audioKbps, scaleHeight) { line ->
                onProgress(1f, line.trim().take(90))
            }
            if (compressed != null) {
                runCatching { downloaded.delete() }
                result = compressed
            }
        }
        return finalizeName(result, spec)
    }

    private fun finalizeName(file: File, spec: DownloadSpec, includeTrim: Boolean = false): File {
        val audioKbps = spec.bitrate.removeSuffix("kbps").toIntOrNull() ?: 128
        val parts = mutableListOf<String>()
        parts += if (spec.isAudio) "${audioKbps}k" else spec.resolution
        if (includeTrim) {
            val trim = buildTrimTag(spec).removePrefix("_")
            if (trim.isNotEmpty()) parts += trim
        }
        val tag = parts.joinToString("_")
        var base = file.nameWithoutExtension
        base = base.removeSuffix(".conv").removeSuffix("_compact").removeSuffix(".out")
        val target = uniqueTarget(File(file.parentFile, "${base}_${tag}.${file.extension}"))
        if (target.absolutePath == file.absolutePath) return file
        return try {
            if (file.renameTo(target)) {
                target
            } else {
                file.copyTo(target, overwrite = false)
                file.delete()
                target
            }
        } catch (e: Exception) {
            file
        }
    }

    private fun downloadKwai(
        context: Context,
        spec: DownloadSpec,
        onProgress: (Float, String) -> Unit,
    ): File? {
        val outDir = outputDir(context, spec.isAudio)
        val info = runCatching { KwaiScraper.fetch(spec.url) }.getOrNull() ?: return null
        val safeTitle = sanitize(info.title).ifBlank { "kwai_video" }
        val raw = File(outDir, "$safeTitle.kwai.mp4")
        runCatching { raw.delete() }
        onProgress(0f, "Baixando do Kwai...")
        if (!KwaiScraper.downloadFirst(info.directUrls, info.webpageUrl, raw)) {
            return null
        }
        onProgress(1f, "Processando...")
        return postProcessKwai(context, spec, raw, safeTitle, onProgress)
    }

    private fun postProcessKwai(
        context: Context,
        spec: DownloadSpec,
        raw: File,
        safeTitle: String,
        onProgress: (Float, String) -> Unit,
    ): File? {
        val audioKbps = spec.bitrate.removeSuffix("kbps").toIntOrNull() ?: 128
        val fpsInt = if (spec.fps == "original") null else spec.fps.removeSuffix("fps").toIntOrNull()
        val scaleHeight = if (!spec.isAudio && spec.resolution == "360p") 360 else null
        val trimStart = spec.trimStartSec
        val trimEnd = spec.trimEndSec
        val needsFfmpeg = spec.isAudio || scaleHeight != null || fpsInt != null || audioKbps < 128 ||
            trimStart != null || trimEnd != null

        if (!needsFfmpeg) {
            return finalizeName(raw, spec, includeTrim = true)
        }

        val ext = if (spec.isAudio) "mp3" else "mp4"
        val out = File(raw.parentFile, "$safeTitle.out.$ext")
        runCatching { out.delete() }

        val args = mutableListOf("-y", "-hide_banner")
        if (trimStart != null) args += listOf("-ss", trimStart.toString())
        args += listOf("-i", raw.absolutePath)
        if (trimStart != null && trimEnd != null) {
            args += listOf("-t", (trimEnd - trimStart).coerceAtLeast(1).toString())
        }

        if (spec.isAudio) {
            args += listOf("-vn", "-c:a", "libmp3lame", "-b:a", "${audioKbps}k", out.absolutePath)
        } else {
            val reencode = scaleHeight != null || fpsInt != null
            if (reencode) {
                val video = mutableListOf("-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-pix_fmt", "yuv420p")
                if (scaleHeight != null) {
                    video += listOf("-vf", scaleFilter(scaleHeight))
                    if (scaleHeight <= 480) video += listOf("-profile:v", "baseline", "-level", "3.1")
                }
                if (fpsInt != null) video += listOf("-r", fpsInt.toString())
                args += video
            } else {
                args += listOf("-c:v", "copy")
            }
            args += listOf("-c:a", "aac", "-b:a", "${audioKbps}k", "-movflags", "+faststart", out.absolutePath)
        }

        val ok = runFfmpeg(context, args) { line -> onProgress(1f, line.trim().take(90)) }
        return if (ok && out.exists()) {
            runCatching { raw.delete() }
            finalizeName(out, spec, includeTrim = true)
        } else {
            finalizeName(raw, spec, includeTrim = true)
        }
    }

    private fun sanitize(name: String): String {
        var value = name.replace(Regex("[<>:\"/\\\\|?*\\x00-\\x1f]"), "_")
            .replace(Regex("\\s+"), " ")
            .trim()
            .trim('.', ' ')
        if (value.length > 80) value = value.substring(0, 80)
        return value
    }

    private fun buildTrimTag(spec: DownloadSpec): String {
        if (spec.trimStartSec == null && spec.trimEndSec == null) return ""
        val start = spec.trimStartSec ?: 0
        val end = spec.trimEndSec
        return if (end != null) "_${shortTime(start)}-${shortTime(end)}" else "_de_${shortTime(start)}"
    }

    private fun uniqueTarget(target: File): File {
        if (!target.exists()) return target
        val base = target.nameWithoutExtension
        val ext = target.extension
        var i = 2
        while (true) {
            val candidate = File(target.parentFile, "${base}_$i.$ext")
            if (!candidate.exists()) return candidate
            i++
        }
    }

    private fun scaleFilter(target: Int): String =
        "scale='if(gt(iw,ih),-2,$target)':'if(gt(iw,ih),$target,-2)'"

    private fun shortTime(total: Int): String {
        val h = total / 3600
        val m = (total % 3600) / 60
        val s = total % 60
        return if (h > 0) "%dh%02dm%02ds".format(h, m, s) else "%dm%02ds".format(m, s)
    }

    private fun compressVideo(
        context: Context,
        input: File,
        fps: Int?,
        audioKbps: Int,
        scaleHeight: Int?,
        onLog: (String) -> Unit,
    ): File? {
        val output = File(input.parentFile, input.nameWithoutExtension + ".conv.mp4")
        val reencodeVideo = fps != null || scaleHeight != null
        val videoArgs = if (reencodeVideo) {
            val args = mutableListOf(
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-pix_fmt", "yuv420p",
            )
            if (scaleHeight != null) {
                args += listOf("-vf", scaleFilter(scaleHeight))
                if (scaleHeight <= 480) {
                    args += listOf("-profile:v", "baseline", "-level", "3.1")
                }
            }
            if (fps != null) {
                args += listOf("-r", fps.toString())
            }
            args
        } else {
            listOf("-c:v", "copy")
        }
        val args = mutableListOf("-y", "-hide_banner", "-i", input.absolutePath)
        args += videoArgs
        args += listOf(
            "-c:a", "aac", "-b:a", "${audioKbps}k",
            "-movflags", "+faststart",
            output.absolutePath,
        )
        val ok = runFfmpeg(context, args, onLog)
        return if (ok && output.exists()) output else null
    }

    fun convertToHeight(
        context: Context,
        input: File,
        height: Int,
        onLog: (String) -> Unit,
    ): File? {
        val output = File(input.parentFile, input.nameWithoutExtension + "_${height}p.mp4")
        val args = listOf(
            "-y", "-hide_banner",
            "-i", input.absolutePath,
            "-vf", scaleFilter(height),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "26",
            "-profile:v", "baseline", "-level", "3.1", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k",
            "-movflags", "+faststart",
            output.absolutePath,
        )
        val ok = runFfmpeg(context, args, onLog)
        return if (ok && output.exists()) output else null
    }

    private fun runFfmpeg(context: Context, args: List<String>, onLog: (String) -> Unit): Boolean {
        val nativeDir = context.applicationInfo.nativeLibraryDir
        val exe = File(nativeDir, "libffmpeg.so")
        val libDir = File(context.noBackupFilesDir, "youtubedl-android/packages/ffmpeg/usr/lib")
        val pb = ProcessBuilder(listOf(exe.absolutePath) + args).redirectErrorStream(true)
        pb.environment()["LD_LIBRARY_PATH"] = libDir.absolutePath + ":" + nativeDir
        return runCatching {
            val process = pb.start()
            process.inputStream.bufferedReader().forEachLine(onLog)
            process.waitFor() == 0
        }.getOrDefault(false)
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
