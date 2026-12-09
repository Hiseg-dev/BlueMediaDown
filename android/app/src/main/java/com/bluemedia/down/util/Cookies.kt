package com.bluemedia.down.util

import android.content.Context
import android.net.Uri
import java.io.File

object Cookies {

    fun file(context: Context): File = File(context.filesDir, "cookies.txt")

    fun exists(context: Context): Boolean = file(context).let { it.exists() && it.length() > 0 }

    fun importFrom(context: Context, uri: Uri): Boolean = runCatching {
        context.contentResolver.openInputStream(uri)?.use { input ->
            file(context).outputStream().use { out -> input.copyTo(out) }
        }
        exists(context)
    }.getOrDefault(false)

    fun clear(context: Context) {
        runCatching { file(context).delete() }
    }
}
