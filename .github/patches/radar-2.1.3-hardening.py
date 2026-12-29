from pathlib import Path

root = Path("CryptoRadarAndroid/app/src/main/java/com/cryptoradar/app")
(root / "CoinGeckoApi.kt").write_text(r'''package com.cryptoradar.app

import android.content.Context
import org.json.JSONArray
import java.net.HttpURLConnection
import java.net.URL

class CoinGeckoApi(private val context: Context) {
    private val prefs = context.getSharedPreferences("cg_cache", Context.MODE_PRIVATE)
    private val ttlMs = 12L * 60L * 60L * 1000L

    fun marketCaps(): Map<String, Double> {
        val now = System.currentTimeMillis()
        val pages = mutableListOf<Pair<Int, String>>()
        var freshPages = 0
        for (page in 1..7) {
            val key = "page_\${page}_body"
            val timeKey = "page_\${page}_at"
            val cached = prefs.getString(key, null)
            val cachedAt = prefs.getLong(timeKey, 0L)
            val body = if (cached != null && now - cachedAt < ttlMs) cached else {
                try {
                    val url = URL("https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&order=market_cap_desc&per_page=250&page=$page&sparkline=false")
                    val c = url.openConnection() as HttpURLConnection
                    c.connectTimeout = 12_000
                    c.readTimeout = 18_000
                    try {
                        val response = c.inputStream.bufferedReader().use { it.readText() }
                        JSONArray(response)
                        prefs.edit().putString(key, response).putLong(timeKey, now).apply()
                        freshPages++
                        response
                    } finally { c.disconnect() }
                } catch (_: Exception) {
                    cached
                }
            }
            if (body != null) pages.add(page to body)
            if (page < 7) Thread.sleep(900)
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
                if (map.containsKey(symbol)) { map.remove(symbol); ambiguous.add(symbol) }
                else map[symbol] = cap
            }
        }
        prefs.edit().putInt("pages", pages.size).putInt("fresh_pages", freshPages).putLong("coverage_at", now).apply()
        if (map.isEmpty()) throw IllegalStateException("CoinGecko не вернул однозначные данные market cap")
        return map
    }

    fun coverageLabel(): String =
        "доступно \${prefs.getInt("pages", 0)} из 7 страниц CoinGecko; обновлено сейчас \${prefs.getInt("fresh_pages", 0)}"
}
''')

worker = root / "ScanWorker.kt"
s = worker.read_text()
s = s.replace(
'''        db.saveRun("RUNNING", "$workKind: сбор данных Bybit и обновление истории; attempt=$runAttemptCount")
        return try {''',
'''        val diag = applicationContext.getSharedPreferences("worker_diagnostics", Context.MODE_PRIVATE)
        if (workKind == "PERIODIC") diag.edit().putLong("periodic_started_ms", startedAt).putString("periodic_status", "RUNNING").apply()
        db.saveRun("RUNNING", "$workKind: сбор данных Bybit и обновление истории; attempt=$runAttemptCount")
        return try {''', 1)
s = s.replace(
'''            Log.i("CryptoRadarWorker", "$workKind scan finished in \${elapsed}s; result=\${result.take(500)}")
            if (result.startsWith("Ошибка")) Result.retry() else Result.success(androidx.work.workDataOf("summary" to summary.take(8000)))''',
'''            Log.i("CryptoRadarWorker", "$workKind scan finished in \${elapsed}s; result=\${result.take(500)}")
            if (workKind == "PERIODIC") diag.edit()
                .putLong("periodic_finished_ms", System.currentTimeMillis())
                .putString("periodic_status", if (result.startsWith("Ошибка")) "ERROR" else "OK")
                .putString("periodic_summary", result.take(1200)).apply()
            if (result.startsWith("Ошибка")) Result.retry() else Result.success(androidx.work.workDataOf("summary" to summary.take(8000)))''', 1)
s = s.replace(
'''            db.saveRun("ERROR", "$workKind worker exception: \${t.javaClass.simpleName}: \${t.message ?: "без описания"}")
            if (t is kotlinx.coroutines.CancellationException) throw t''',
'''            db.saveRun("ERROR", "$workKind worker exception: \${t.javaClass.simpleName}: \${t.message ?: "без описания"}")
            if (workKind == "PERIODIC") diag.edit()
                .putLong("periodic_finished_ms", System.currentTimeMillis())
                .putString("periodic_status", "ERROR")
                .putString("periodic_summary", "\${t.javaClass.simpleName}: \${t.message ?: "без описания"}").apply()
            if (t is kotlinx.coroutines.CancellationException) throw t''', 1)
worker.write_text(s)

main = root / "MainActivity.kt"
s = main.read_text()
s = s.replace('append("Версия: 2.1.1\\\\n")', 'append("Версия: 2.1.3\\\\n")')
old = '''        fun render() {
            latestBackgroundDiagnostic = periodicDiagnosticText + "\\n\\n" + manualDiagnosticText
            if (::backgroundDiagnostics.isInitialized) backgroundDiagnostics.text = latestBackgroundDiagnostic
        }'''
new = '''        fun render() {
            val diag = getSharedPreferences("worker_diagnostics", MODE_PRIVATE)
            val finished = diag.getLong("periodic_finished_ms", 0L)
            val lastPeriodic = if (finished > 0L) {
                val stamp = java.text.DateFormat.getDateTimeInstance(java.text.DateFormat.SHORT, java.text.DateFormat.MEDIUM).format(java.util.Date(finished))
                "Последний фактический автоскан: $stamp · \${diag.getString("periodic_status", "UNKNOWN")}\\\\n" +
                    (diag.getString("periodic_summary", "") ?: "").lineSequence().firstOrNull().orEmpty()
            } else "Последний фактический автоскан: ещё не зафиксирован."
            latestBackgroundDiagnostic = periodicDiagnosticText + "\\n" + lastPeriodic + "\\n\\n" + manualDiagnosticText
            if (::backgroundDiagnostics.isInitialized) backgroundDiagnostics.text = latestBackgroundDiagnostic
        }'''
if old not in s: raise SystemExit("diagnostics render anchor missing")
s = s.replace(old, new, 1)
main.write_text(s)
print("Applied 2.1.3 CoinGecko page cache and periodic-run diagnostics")
