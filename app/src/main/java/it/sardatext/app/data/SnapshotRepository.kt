package it.sardatext.app.data

import android.content.Context
import java.io.File
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL

/**
 * Scarica lo snapshot da GitHub Pages e lo conserva nella cache interna.
 *
 * La cache viene scritta solo dopo che il JSON è stato parsato con successo,
 * così un download interrotto non può corrompere i dati già disponibili.
 */
class SnapshotRepository(context: Context) {
    private val cacheFile = File(context.filesDir, CACHE_FILE)

    fun readCache(): Snapshot? {
        if (!cacheFile.exists()) return null
        return runCatching {
            SnapshotParser.parse(cacheFile.readText(Charsets.UTF_8))
        }.getOrNull()
    }

    @Throws(IOException::class, SnapshotFormatException::class)
    fun fetch(): Snapshot {
        val url = URL("$FEED_URL?ts=${System.currentTimeMillis()}")
        val connection = (url.openConnection() as HttpURLConnection).apply {
            connectTimeout = CONNECT_TIMEOUT_MS
            readTimeout = READ_TIMEOUT_MS
            requestMethod = "GET"
            instanceFollowRedirects = true
            setRequestProperty("Accept", "application/json")
            setRequestProperty("User-Agent", "SARDATEXT/0.2 (Android)")
        }

        try {
            val status = connection.responseCode
            if (status !in 200..299) {
                throw IOException("HTTP $status")
            }

            val raw = connection.inputStream
                .bufferedReader(Charsets.UTF_8)
                .use { it.readText() }
            if (raw.length < MIN_PAYLOAD_LENGTH) {
                throw IOException("Risposta troppo corta")
            }

            val snapshot = SnapshotParser.parse(raw)
            writeCache(raw)
            return snapshot
        } finally {
            connection.disconnect()
        }
    }

    private fun writeCache(raw: String) {
        val temporary = File(cacheFile.parentFile, "${cacheFile.name}.tmp")
        temporary.writeText(raw, Charsets.UTF_8)
        if (!temporary.renameTo(cacheFile)) {
            cacheFile.writeText(raw, Charsets.UTF_8)
            temporary.delete()
        }
    }

    private companion object {
        const val FEED_URL =
            "https://fastfab.github.io/sardatext/snapshot.json"
        const val CACHE_FILE = "snapshot.json"
        const val CONNECT_TIMEOUT_MS = 15_000
        const val READ_TIMEOUT_MS = 20_000
        const val MIN_PAYLOAD_LENGTH = 100
    }
}
