package com.bluemedia.down.core

import okhttp3.OkHttpClient
import okhttp3.Request
import java.io.File
import java.util.concurrent.TimeUnit

data class KwaiInfo(
    val title: String,
    val uploader: String,
    val durationSec: Int,
    val thumbnail: String?,
    val directUrls: List<String>,
    val webpageUrl: String,
)

object KwaiScraper {

    private const val UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 " +
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

    private val client = OkHttpClient.Builder()
        .connectTimeout(30, TimeUnit.SECONDS)
        .readTimeout(60, TimeUnit.SECONDS)
        .followRedirects(true)
        .build()

    fun isKwai(url: String): Boolean {
        val host = runCatching { java.net.URI(url).host?.lowercase() }.getOrNull() ?: return false
        val h = host.removePrefix("www.").removePrefix("m.")
        val domains = listOf("kwai.com", "kwai-video.com", "k.kwai.com", "v.kwai.com", "kuaishou.com")
        return domains.any { h == it || h.endsWith(".$it") }
    }

    fun fetch(url: String): KwaiInfo {
        val request = Request.Builder()
            .url(url)
            .header("User-Agent", UA)
            .header("Accept-Language", "pt-BR,pt;q=0.9,en;q=0.8")
            .header("Referer", "https://www.kwai.com/")
            .build()
        client.newCall(request).execute().use { response ->
            val finalUrl = response.request.url.toString()
            val html = response.body?.string().orEmpty()
            return parse(url, finalUrl, html)
        }
    }

    fun downloadFirst(urls: List<String>, referer: String, dest: File): Boolean {
        for (direct in urls) {
            val ok = runCatching {
                val request = Request.Builder()
                    .url(direct)
                    .header("User-Agent", UA)
                    .header("Referer", referer)
                    .build()
                client.newCall(request).execute().use { response ->
                    if (!response.isSuccessful) return@use false
                    val body = response.body ?: return@use false
                    dest.parentFile?.mkdirs()
                    body.byteStream().use { input ->
                        dest.outputStream().use { output ->
                            val buffer = ByteArray(1 shl 16)
                            while (true) {
                                val read = input.read(buffer)
                                if (read < 0) break
                                output.write(buffer, 0, read)
                            }
                        }
                    }
                    true
                }
            }.getOrDefault(false)
            if (ok && dest.length() > 0) return true
            runCatching { dest.delete() }
        }
        return false
    }

    private fun parse(url: String, finalUrl: String, html: String): KwaiInfo {
        val idPatterns = listOf(
            "/(?:video|short-video)/(\\d{6,})",
            "[?&]photoId=(\\d+)",
            "\"photoId\"\\s*:\\s*\"?(\\d+)",
            "photo-id=\"(\\d+)\"",
        )
        var photoId = ""
        for (pattern in idPatterns) {
            Regex(pattern).find(finalUrl)?.let { photoId = it.groupValues[1] }
            if (photoId.isNotEmpty()) break
        }
        if (photoId.isEmpty()) {
            for (pattern in idPatterns) {
                Regex(pattern).find(html)?.let { photoId = it.groupValues[1] }
                if (photoId.isNotEmpty()) break
            }
        }
        if (photoId.isEmpty()) throw IllegalStateException("Não consegui identificar o vídeo no link do Kwai.")

        var anchor = html.indexOf("photo_id_str:\"$photoId\"")
        if (anchor == -1) anchor = html.indexOf(photoId)
        val from = anchor.coerceAtLeast(0)
        val segment = html.substring(from, (from + 40000).coerceAtMost(html.length))

        val start = segment.indexOf("transcode_manifest_info:")
        if (start == -1) throw IllegalStateException("O Kwai não retornou os links do vídeo.")
        var block = segment.substring(start, (start + 14000).coerceAtMost(segment.length))
        for (stopToken in listOf("playInfo:", "videoFeature:", "photo_id_str:")) {
            val stop = block.indexOf(stopToken)
            if (stop > 0) block = block.substring(0, stop)
        }

        val urls = LinkedHashSet<String>()
        Regex("url:\"(https:(?:\\\\u002F|/)[^\"]+)\"").findAll(block).forEach { match ->
            val direct = unescape(match.groupValues[1])
            if (direct.contains(".mp4")) urls.add(direct)
        }
        Regex("\"url\"\\s*:\\s*\"(https://[^\"]+\\.mp4[^\"]*)\"").findAll(block).forEach { match ->
            urls.add(unescape(match.groupValues[1]))
        }
        if (urls.isEmpty()) throw IllegalStateException("Não encontrei o arquivo de vídeo nessa página do Kwai.")

        val title = meta(html, "og:title").ifBlank { "Vídeo do Kwai" }
        val description = meta(html, "og:description")
        var uploader = ""
        Regex("from\\s+(.+?)\\(@([^)]+)\\)").find(description)?.let {
            uploader = "${it.groupValues[1].trim()} (@${it.groupValues[2]})"
        }
        val duration = Regex("duration:(\\d+)").find(block)?.groupValues?.get(1)?.toIntOrNull()
            ?.let { value -> if (value > 500) Math.round(value / 1000.0).toInt() else value }
            ?: 0
        val thumbnail = meta(html, "og:image").ifBlank { null }

        return KwaiInfo(
            title = title,
            uploader = uploader,
            durationSec = duration,
            thumbnail = thumbnail,
            directUrls = urls.toList(),
            webpageUrl = finalUrl,
        )
    }

    private fun meta(html: String, prop: String): String {
        val pattern = Regex("<meta[^>]+(?:property|name)=\"${Regex.escape(prop)}\"[^>]*content=\"([^\"]*)\"")
        return pattern.find(html)?.groupValues?.get(1)?.let { unescape(it).trim() } ?: ""
    }

    private fun unescape(value: String): String =
        value.replace("\\u002F", "/")
            .replace("\\/", "/")
            .replace("\\u0026", "&")
            .replace("\\u003D", "=")
}
