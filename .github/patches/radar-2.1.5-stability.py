from pathlib import Path
import re

root = Path("CryptoRadarAndroid/app/src/main/java/com/cryptoradar/app")

# CoinGecko: retry rate limits/transient errors, retain stale cache, and expose exact coverage.
(root / "CoinGeckoApi.kt").write_text(r'''package com.cryptoradar.app

import android.content.Context
import org.json.JSONArray
import java.net.HttpURLConnection
import java.net.URL

class CoinGeckoApi(private val context: Context) {
    private val prefs = context.getSharedPreferences("cg_cache", Context.MODE_PRIVATE)
    private val ttlMs = 12L * 60L * 60L * 1000L

    private fun fetchPage(page: Int): String {
        var lastError = "unknown"
        for (attempt in 0..3) {
            var connection: HttpURLConnection? = null
            try {
                val url = URL("https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&order=market_cap_desc&per_page=250&page=$page&sparkline=false")
                connection = (url.openConnection() as HttpURLConnection).apply {
                    connectTimeout = 10_000
                    readTimeout = 15_000
                    requestMethod = "GET"
                    setRequestProperty("Accept", "application/json")
                    setRequestProperty("User-Agent", "CryptoRadar-Android/2.1.5")
                }
                val code = connection.responseCode
                if (code in 200..299) {
                    val body = connection.inputStream.bufferedReader().use { it.readText() }
                    JSONArray(body)
                    return body
                }
                val error = connection.errorStream?.bufferedReader()?.use { it.readText() }?.take(240).orEmpty()
                lastError = "HTTP $code $error"
                if (code != 429 && code !in 500..599) break
                val retryAfter = connection.getHeaderField("Retry-After")?.toLongOrNull()?.coerceIn(1L, 8L)
                val waitMs = retryAfter?.times(1000L) ?: (1200L shl attempt)
                if (attempt < 3) Thread.sleep(waitMs)
            } catch (e: Exception) {
                lastError = e.javaClass.simpleName + ": " + (e.message ?: "network error")
                if (attempt < 3) Thread.sleep(1200L shl attempt)
            } finally {
                connection?.disconnect()
            }
        }
        throw IllegalStateException(lastError)
    }

    fun marketCaps(): Map<String, Double> {
        val now = System.currentTimeMillis()
        val pages = mutableListOf<Pair<Int, String>>()
        var freshPages = 0
        val pageErrors = mutableListOf<String>()
        for (page in 1..7) {
            val key = "page_${page}_body"
            val timeKey = "page_${page}_at"
            val cached = prefs.getString(key, null)
            val cachedAt = prefs.getLong(timeKey, 0L)
            val body = if (cached != null && now - cachedAt < ttlMs) cached else {
                try {
                    val response = fetchPage(page)
                    prefs.edit().putString(key, response).putLong(timeKey, System.currentTimeMillis()).apply()
                    freshPages++
                    response
                } catch (e: Exception) {
                    pageErrors.add("p$page: ${e.message}")
                    cached
                }
            }
            if (body != null) pages.add(page to body)
            if (page < 7) Thread.sleep(1800)
        }

        val map = mutableMapOf<String, Double>()
        val ambiguous = mutableSetOf<String>()
        for ((_, body) in pages) {
            val arr = try { JSONArray(body) } catch (_: Exception) { continue }
            for (i in 0 until arr.length()) {
                val o = arr.optJSONObject(i) ?: continue
                val symbol = o.optString("symbol").uppercase()
                val cap = o.optDouble("market_cap", 0.0)
                if (symbol.isBlank() || cap <= 0.0 || symbol in ambiguous) continue
                if (map.containsKey(symbol)) {
                    map.remove(symbol)
                    ambiguous.add(symbol)
                } else map[symbol] = cap
            }
        }
        prefs.edit()
            .putInt("pages", pages.size)
            .putInt("fresh_pages", freshPages)
            .putLong("coverage_at", now)
            .putString("page_errors", pageErrors.joinToString("; ").take(1000))
            .apply()
        if (map.isEmpty()) throw IllegalStateException("CoinGecko не вернул однозначные данные market cap")
        return map
    }

    fun coverageLabel(): String {
        val errors = prefs.getString("page_errors", "").orEmpty()
        return "доступно ${prefs.getInt("pages", 0)} из 7 страниц CoinGecko; обновлено сейчас ${prefs.getInt("fresh_pages", 0)}" +
            if (errors.isBlank()) "" else "; ошибки: $errors"
    }
}
''', encoding="utf-8")

# Reopening the app must not replace/cancel an already running periodic worker.
main = root / "MainActivity.kt"
s = main.read_text(encoding="utf-8")
s = s.replace("ExistingPeriodicWorkPolicy.UPDATE", "ExistingPeriodicWorkPolicy.KEEP")
s = s.replace("Версия: 2.1.3\\n", "Версия: 2.1.5\\n")
main.write_text(s, encoding="utf-8")

# Serialize manual and periodic scans; mark expected WorkManager cancellation explicitly.
worker = root / "ScanWorker.kt"
s = worker.read_text(encoding="utf-8")
if "import kotlinx.coroutines.sync.Mutex" not in s:
    s = s.replace("import androidx.work.WorkerParameters", "import androidx.work.WorkerParameters\nimport kotlinx.coroutines.sync.Mutex\nimport kotlinx.coroutines.sync.withLock")
if "private object ScanExecutionGate" not in s:
    s = s.replace("class ScanWorker(context: Context, params: WorkerParameters)", "private object ScanExecutionGate { val mutex = Mutex() }\n\nclass ScanWorker(context: Context, params: WorkerParameters)")
s = s.replace("val result = RadarScanner(applicationContext).run()", "val result = ScanExecutionGate.mutex.withLock { RadarScanner(applicationContext).run() }")
old = '''            if (t is kotlinx.coroutines.CancellationException) throw t
            Result.retry()'''
new = '''            if (t is kotlinx.coroutines.CancellationException) {
                if (workKind == "PERIODIC") diag.edit()
                    .putLong("periodic_finished_ms", System.currentTimeMillis())
                    .putString("periodic_status", "CANCELLED")
                    .putString("periodic_summary", "Задача отменена WorkManager; повторный запуск будет по расписанию.").apply()
                throw t
            }
            Result.retry()'''
if old not in s:
    raise SystemExit("Cancellation handler anchor missing")
s = s.replace(old, new, 1)
worker.write_text(s, encoding="utf-8")
print("Applied 2.1.5 stability fixes")
