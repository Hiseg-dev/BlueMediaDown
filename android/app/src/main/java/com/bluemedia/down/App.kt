package com.bluemedia.down

import android.app.Application
import android.util.Log
import com.yausername.ffmpeg.FFmpeg
import com.yausername.youtubedl_android.YoutubeDL

class App : Application() {
    override fun onCreate() {
        super.onCreate()
        initError = runCatching {
            YoutubeDL.getInstance().init(this)
            null
        }.getOrElse {
            Log.e("BlueMediaDown", "init yt-dlp falhou", it)
            it.message ?: it.toString()
        }
        runCatching { FFmpeg.getInstance().init(this) }
            .onFailure { Log.e("BlueMediaDown", "init ffmpeg falhou", it) }
    }

    companion object {
        @Volatile
        var initError: String? = null
    }
}
