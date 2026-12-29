from pathlib import Path
import re

root = Path("CryptoRadarAndroid/app/src/main/java/com/cryptoradar/app")
p = root / "BybitApi.kt"
s = p.read_text(encoding="utf-8")

replacement = r'''    // Official Bybit endpoints. Record every attempt for useful field diagnostics.
    private val baseHosts = listOf("api.bybit.com", "api.bytick.com", "api.bybit.eu")

    private fun get(path: String): JSONObject {
        val attempts = mutableListOf<String>()
        var lastNetworkError: IOException? = null
        for (host in baseHosts) {
            var conn: HttpURLConnection? = null
            val startedNs = System.nanoTime()
            try {
                conn = (URL("https://$host$path").openConnection() as HttpURLConnection).apply {
                    requestMethod = "GET"
                    connectTimeout = 12_000
                    readTimeout = 18_000
                    setRequestProperty("User-Agent", "CryptoRadarAndroid/2.1.9")
                    setRequestProperty("Accept", "application/json")
                }
                val code = conn.responseCode
                val elapsedMs = (System.nanoTime() - startedNs) / 1_000_000L
                if (code !in 200..299) {
                    val error = conn.errorStream?.bufferedReader()?.use { it.readText() }?.take(180).orEmpty()
                    val item = "$host: HTTP $code (${elapsedMs}ms)" + if (error.isBlank()) "" else " $error"
                    attempts.add(item)
                    android.util.Log.w("CryptoRadarNetwork", "Bybit endpoint attempt: $item")
                    if (code == 403 || code == 429 || code in 500..599) continue
                    throw IllegalStateException("Bybit ($host) HTTP $code: $error")
                }
                val body = conn.inputStream.bufferedReader().use { it.readText() }
                val json = JSONObject(body)
                if (json.optInt("retCode", -1) != 0) {
                    throw IllegalStateException("Bybit (" + host + ") retCode=" + json.optInt("retCode") + ": " + json.optString("retMsg"))
                }
                attempts.add("$host: OK (${elapsedMs}ms)")
                android.util.Log.i("CryptoRadarNetwork", "Bybit endpoint selected: $host; attempts=" + attempts.joinToString(" | "))
                return json.getJSONObject("result")
            } catch (e: IOException) {
                lastNetworkError = e
                val elapsedMs = (System.nanoTime() - startedNs) / 1_000_000L
                val item = "$host: ${e.javaClass.simpleName}: ${e.message ?: "network error"} (${elapsedMs}ms)"
                attempts.add(item)
                android.util.Log.w("CryptoRadarNetwork", "Bybit endpoint attempt: $item", e)
            } finally {
                conn?.disconnect()
            }
        }
        val detail = attempts.joinToString(" ; ").ifBlank { "no endpoint attempts recorded" }
        throw IllegalStateException("Bybit API: все адреса недоступны. $detail", lastNetworkError)
    }

'''
s, n = re.subn(r'    // Bybit documents api\.bybit\.eu.*?(?=    fun tickers\(\): List<Ticker>)',
               lambda _: replacement, s, count=1, flags=re.S)
if n != 1:
    raise SystemExit("Bybit transport block anchor mismatch; no source changed")
p.write_text(s, encoding="utf-8")

main = root / "MainActivity.kt"
ms = main.read_text(encoding="utf-8")
# Replace the diagnostic label line without depending on Kotlin escape depth.
lines = ms.splitlines()
label_count = 0
for i, line in enumerate(lines):
    if 'append("Версия:' in line:
        lines[i] = re.sub(r'append\("Версия:.*?"\)', 'append("Версия: 2.1.9\\\\n")', line, count=1)
        label_count += 1
        break
if label_count == 0:
    raise SystemExit("Diagnostic version label anchor mismatch; refusing mislabeled APK")
ms = "\\n".join(lines) + ("\\n" if ms.endswith("\\n") else "")
main.write_text(ms, encoding="utf-8")
print("Applied 2.1.9 per-endpoint Bybit diagnostics and version label")
