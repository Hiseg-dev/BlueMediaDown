package com.bluemedia.down.data

import android.content.Context
import com.bluemedia.down.model.DownloadTask
import com.bluemedia.down.model.TaskStatus
import org.json.JSONArray
import org.json.JSONObject
import java.io.File

object TaskStore {

    private fun file(context: Context) = File(context.filesDir, "tasks.json")

    fun load(context: Context): List<DownloadTask> {
        val f = file(context)
        if (!f.exists()) return emptyList()
        return runCatching {
            val arr = JSONArray(f.readText())
            (0 until arr.length()).map { i ->
                val o = arr.getJSONObject(i)
                val raw = runCatching { TaskStatus.valueOf(o.getString("status")) }
                    .getOrDefault(TaskStatus.PAUSED)
                val status = when (raw) {
                    TaskStatus.QUEUED, TaskStatus.DOWNLOADING, TaskStatus.CONVERTING -> TaskStatus.PAUSED
                    else -> raw
                }
                DownloadTask(
                    id = o.getString("id"),
                    title = o.optString("title"),
                    spec = o.optString("spec"),
                    status = status,
                    progress = o.optDouble("progress", 0.0).toFloat(),
                    detail = if (status == TaskStatus.PAUSED) "Interrompido" else o.optString("detail"),
                    outputPath = if (o.has("outputPath") && !o.isNull("outputPath")) o.getString("outputPath") else null,
                    isAudio = o.optBoolean("isAudio", false),
                    converted = o.optBoolean("converted", false),
                )
            }
        }.getOrDefault(emptyList())
    }

    fun save(context: Context, tasks: List<DownloadTask>) {
        runCatching {
            val arr = JSONArray()
            tasks.forEach { t ->
                val o = JSONObject()
                o.put("id", t.id)
                o.put("title", t.title)
                o.put("spec", t.spec)
                o.put("status", t.status.name)
                o.put("progress", t.progress.toDouble())
                o.put("detail", t.detail)
                if (t.outputPath != null) o.put("outputPath", t.outputPath) else o.put("outputPath", JSONObject.NULL)
                o.put("isAudio", t.isAudio)
                o.put("converted", t.converted)
                arr.put(o)
            }
            file(context).writeText(arr.toString())
        }
    }
}
