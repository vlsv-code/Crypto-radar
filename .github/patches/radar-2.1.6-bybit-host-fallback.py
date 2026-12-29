# Build trigger: 2.1.6 workflow includes the official Bybit endpoint fallback.
from pathlib import Path
import re

p = Path("CryptoRadarAndroid/app/src/main/java/com/cryptoradar/app/BybitApi.kt")
s = p.read_text()
# Normalize imports exactly; naive substring replacement also matched URLEncoder.
lines = [line for line in s.splitlines() if not line.startswith("import java.net.")]
insert_at = next(i for i, line in enumerate(lines) if line.startswith("import org.json"))
lines[insert_at + 1:insert_at + 1] = [
    "import java.net.HttpURLConnection",
    "import java.net.URL",
    "import java.net.URLEncoder",
    "import java.net.UnknownHostException",
]
s = "\n".join(lines) + "\n"


replacement = r'''    private val baseHosts = listOf("api.bybit.com", "api.bytick.com")

    private fun get(path: String): JSONObject {
        var lastDnsError: UnknownHostException? = null
        for (host in baseHosts) {
            var conn: HttpURLConnection? = null
            try {
                conn = (URL("https://$host$path").openConnection() as HttpURLConnection).apply {
                    requestMethod = "GET"
                    connectTimeout = 12_000
                    readTimeout = 18_000
                    setRequestProperty("User-Agent", "CryptoRadarAndroid/2.1.6")
                    setRequestProperty("Accept", "application/json")
                }
                val body = conn.inputStream.bufferedReader().use { it.readText() }
                val json = JSONObject(body)
                if (json.optInt("retCode", -1) != 0) {
                    throw IllegalStateException("Bybit (" + host + ") retCode=" + json.optInt("retCode") + ": " + json.optString("retMsg"))
                }
                return json.getJSONObject("result")
            } catch (e: UnknownHostException) {
                lastDnsError = e
                android.util.Log.w("CryptoRadarNetwork", "DNS failed for " + host + "; trying next official Bybit endpoint", e)
            } finally {
                conn?.disconnect()
            }
        }
        throw IllegalStateException(
            "Не удалось разрешить DNS ни для api.bybit.com, ни для api.bytick.com",
            lastDnsError
        )
    }

'''
s, n = re.subn(r'    private val base = "https://api\.bybit\.com".*?(?=    fun tickers\(\): List<Ticker>)',
               lambda _: replacement, s, count=1, flags=re.S)
if n != 1:
    raise SystemExit("Bybit API network block replacement count: " + str(n))
p.write_text(s)

# Rebuild after correcting the workflow patch path.
