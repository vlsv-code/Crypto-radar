# Build trigger: 2.1.7 corrects diagnostics, adds EEA endpoint fallback, and uses package v217.
from pathlib import Path
import re

root = Path("CryptoRadarAndroid/app/src/main/java/com/cryptoradar/app")
p = root / "BybitApi.kt"
s = p.read_text()
lines = [line for line in s.splitlines() if not line.startswith("import java.net.")]
insert_at = next(i for i, line in enumerate(lines) if line.startswith("import org.json"))
lines[insert_at + 1:insert_at + 1] = [
    "import java.io.IOException",
    "import java.net.HttpURLConnection",
    "import java.net.URL",
    "import java.net.URLEncoder",
]
s = "\n".join(lines) + "\n"

replacement = r'''    // Bybit documents api.bybit.eu for EEA users; retain global hosts as fallbacks.
    private val baseHosts = listOf("api.bybit.com", "api.bytick.com", "api.bybit.eu")

    private fun get(path: String): JSONObject {
        var lastNetworkError: IOException? = null
        var lastHttpError: String? = null
        for (host in baseHosts) {
            var conn: HttpURLConnection? = null
            try {
                conn = (URL("https://$host$path").openConnection() as HttpURLConnection).apply {
                    requestMethod = "GET"
                    connectTimeout = 12_000
                    readTimeout = 18_000
                    setRequestProperty("User-Agent", "CryptoRadarAndroid/2.1.7")
                    setRequestProperty("Accept", "application/json")
                }
                val code = conn.responseCode
                if (code !in 200..299) {
                    val error = conn.errorStream?.bufferedReader()?.use { it.readText() }?.take(240).orEmpty()
                    lastHttpError = "$host HTTP $code $error"
                    if (code == 403 || code == 429 || code in 500..599) {
                        android.util.Log.w("CryptoRadarNetwork", "Bybit endpoint $host returned HTTP $code; trying next endpoint")
                        continue
                    }
                    throw IllegalStateException("Bybit ($host) HTTP $code: $error")
                }
                val body = conn.inputStream.bufferedReader().use { it.readText() }
                val json = JSONObject(body)
                if (json.optInt("retCode", -1) != 0) {
                    throw IllegalStateException("Bybit (" + host + ") retCode=" + json.optInt("retCode") + ": " + json.optString("retMsg"))
                }
                return json.getJSONObject("result")
            } catch (e: IOException) {
                lastNetworkError = e
                android.util.Log.w("CryptoRadarNetwork", "Network failure for $host; trying next official Bybit endpoint", e)
            } finally {
                conn?.disconnect()
            }
        }
        val detail = lastHttpError ?: (lastNetworkError?.javaClass?.simpleName + ": " + (lastNetworkError?.message ?: "network error"))
        throw IllegalStateException("Не удалось подключиться ни к одному Bybit API: $detail", lastNetworkError)
    }

'''
s, n = re.subn(r'    private val base = "https://api\.bybit\.com".*?(?=    fun tickers\(\): List<Ticker>)',
               lambda _: replacement, s, count=1, flags=re.S)
if n != 1:
    raise SystemExit("Bybit API network block replacement count: " + str(n))
p.write_text(s)

# Fix the copyable diagnostic label, which was left at 2.1.5 by the previous patch.
main = root / "MainActivity.kt"
ms = main.read_text(encoding="utf-8")
old_label = 'append("Версия: 2.1.5\\n")'
new_label = 'append("Версия: 2.1.7\\n")'
if old_label not in ms:
    raise SystemExit("Diagnostic version label anchor not found")
ms = ms.replace(old_label, new_label, 1)
main.write_text(ms, encoding="utf-8")
print("Applied 2.1.7 endpoint and diagnostics fixes")
