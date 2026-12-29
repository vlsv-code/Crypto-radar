package com.cryptoradar.app

import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.net.URLEncoder

class BybitApi {
    private val base = "https://api.bybit.com"

    private fun get(path: String): JSONObject {
        val conn = (URL(base + path).openConnection() as HttpURLConnection)
        conn.requestMethod = "GET"
        conn.connectTimeout = 12_000
        conn.readTimeout = 18_000
        conn.setRequestProperty("User-Agent", "CryptoRadarAndroid/1.0")
        try {
            val body = conn.inputStream.bufferedReader().use { it.readText() }
            val json = JSONObject(body)
            if (json.optInt("retCode", -1) != 0) throw IllegalStateException("Bybit retCode=${json.optInt("retCode")}: ${json.optString("retMsg")}")
            return json.getJSONObject("result")
        } finally { conn.disconnect() }
    }

    fun tickers(): List<Ticker> {
        val list = get("/v5/market/tickers?category=linear").getJSONArray("list")
        return (0 until list.length()).mapNotNull { i ->
            val o = list.getJSONObject(i)
            val symbol = o.optString("symbol")
            if (!symbol.endsWith("USDT") || symbol.contains("1000000") || symbol.contains("10000")) return@mapNotNull null
            Ticker(symbol, o.optString("lastPrice").toDoubleOrNull() ?: 0.0,
                (o.optString("price24hPcnt").toDoubleOrNull() ?: 0.0) * 100.0,
                o.optString("turnover24h").toDoubleOrNull() ?: 0.0)
        }
    }

    fun instruments(): Set<String> {
        val active = mutableSetOf<String>()
        var cursor = ""
        var pages = 0
        do {
            val q = "/v5/market/instruments-info?category=linear&limit=1000" + if (cursor.isNotBlank()) "&cursor=${URLEncoder.encode(cursor, "UTF-8")}" else ""
            val result = get(q)
            val arr = result.getJSONArray("list")
            for (i in 0 until arr.length()) {
                val o = arr.getJSONObject(i)
                if (o.optString("status") == "Trading" && o.optString("symbol").endsWith("USDT") &&
                    (o.optString("contractType").isBlank() || o.optString("contractType").contains("Perpetual", true))) active.add(o.optString("symbol"))
            }
            cursor = result.optString("nextPageCursor")
            pages++
        } while (cursor.isNotBlank() && pages < 10)
        return active
    }

    fun candles(
        symbol: String,
        limit: Int = 700,
        interval: String = "15",
        startMs: Long? = null,
        endMs: Long? = null
    ): List<Candle> {
        val safeInterval = interval.takeIf { it in setOf("5", "15", "60", "240") } ?: "15"
        val range = buildString {
            if (startMs != null) append("&start=$startMs")
            if (endMs != null) append("&end=$endMs")
        }
        val arr = get("/v5/market/kline?category=linear&symbol=$symbol&interval=$safeInterval&limit=${limit.coerceIn(1, 1000)}$range").getJSONArray("list")
        return (0 until arr.length()).mapNotNull { i ->
            val a = arr.getJSONArray(i)
            if (a.length() < 7) null else Candle(a.optString(0).toLongOrNull() ?: 0L,
                a.optString(1).toDoubleOrNull() ?: 0.0, a.optString(2).toDoubleOrNull() ?: 0.0,
                a.optString(3).toDoubleOrNull() ?: 0.0, a.optString(4).toDoubleOrNull() ?: 0.0,
                a.optString(5).toDoubleOrNull() ?: 0.0, a.optString(6).toDoubleOrNull() ?: 0.0)
        }.sortedBy { it.startMs }
    }

    fun oiSnapshot(symbol: String): OiSnapshot? = runCatching {
        val a = get("/v5/market/open-interest?category=linear&symbol=$symbol&intervalTime=15min&limit=5").getJSONArray("list")
        if (a.length() == 0) return null
        val newest = a.getJSONObject(0).optString("openInterest").toDoubleOrNull() ?: return null
        val older = if (a.length() >= 2) a.getJSONObject(1).optString("openInterest").toDoubleOrNull() else null
        val change = if (older != null && older != 0.0) (newest - older) / older * 100.0 else null
        OiSnapshot(newest, change)
    }.getOrNull()

    fun fundingSnapshot(symbol: String): FundingSnapshot? = runCatching {
        val a = get("/v5/market/funding/history?category=linear&symbol=$symbol&limit=1").getJSONArray("list")
        if (a.length() == 0) return null
        val item = a.getJSONObject(0)
        val rate = item.optString("fundingRate").toDoubleOrNull() ?: return null
        FundingSnapshot(rate * 100.0, item.optString("fundingRateTimestamp").toLongOrNull())
    }.getOrNull()

    fun spreadPct(symbol: String): Double? = runCatching {
        val r = get("/v5/market/orderbook?category=linear&symbol=$symbol&limit=1")
        val bids = r.getJSONArray("b"); val asks = r.getJSONArray("a")
        if (bids.length() == 0 || asks.length() == 0) return null
        val bid = bids.getJSONArray(0).optString(0).toDoubleOrNull() ?: return null
        val ask = asks.getJSONArray(0).optString(0).toDoubleOrNull() ?: return null
        val mid = (bid + ask) / 2.0
        if (mid <= 0) null else (ask - bid) / mid * 100.0
    }.getOrNull()
}
