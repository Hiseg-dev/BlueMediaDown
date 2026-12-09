package com.bluemedia.down.util

import android.content.Context
import android.content.Intent
import androidx.core.content.FileProvider
import java.io.File

object FileShare {

    private fun uri(context: Context, path: String) =
        FileProvider.getUriForFile(context, "${context.packageName}.fileprovider", File(path))

    private fun mime(path: String): String = when {
        path.endsWith(".mp3", true) || path.endsWith(".m4a", true) ||
            path.endsWith(".flac", true) || path.endsWith(".wav", true) -> "audio/*"
        else -> "video/*"
    }

    fun open(context: Context, path: String) {
        val view = Intent(Intent.ACTION_VIEW)
            .setDataAndType(uri(context, path), mime(path))
            .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        context.startActivity(
            Intent.createChooser(view, "Abrir com").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        )
    }

    fun share(context: Context, path: String) {
        val send = Intent(Intent.ACTION_SEND)
            .setType(mime(path))
            .putExtra(Intent.EXTRA_STREAM, uri(context, path))
            .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        context.startActivity(
            Intent.createChooser(send, "Compartilhar").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        )
    }
}
