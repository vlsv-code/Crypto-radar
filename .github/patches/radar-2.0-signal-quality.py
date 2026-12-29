from pathlib import Path
root = Path("CryptoRadarAndroid")
def edit(rel, pairs):
    p = root / rel
    s = p.read_text()
    for old, new in pairs:
        if old not in s:
            raise SystemExit(f"missing signal-quality anchor in {rel}: {old[:100]!r}")
        s = s.replace(old, new, 1)
    p.write_text(s)

edit("app/src/main/java/com/cryptoradar/app/Models.kt", [
    ('    val riskModel: String = "LEGACY"\n)', '    val riskModel: String = "LEGACY",\n    val reversalConfirmed: Boolean = false\n)')
])
edit("app/src/main/java/com/cryptoradar/app/RadarScanner.kt", [
    ('                    val latest = closed.last()\n', '''                    val latest = closed.last()
                    val fifteenMinChange = if (closed.size >= 2 && closed[closed.lastIndex - 1].close > 0.0)
                        (latest.close - closed[closed.lastIndex - 1].close) / closed[closed.lastIndex - 1].close * 100.0 else 0.0
'''),
    ('''                    val trendAligned = hourChange != 0.0 && fourHourChange != 0.0 && hourChange * fourHourChange > 0.0
                    val side = when {
                        !trendAligned -> "WATCH"
                        oi != null && hourChange > 0 && oi > 0 -> "LONG"
                        oi != null && hourChange < 0 && oi > 0 -> "SHORT"
                        else -> "WATCH"
                    }''', '''                    val trendAligned = hourChange != 0.0 && fourHourChange != 0.0 && hourChange * fourHourChange > 0.0
                    val reversalConfirmed = oi != null && oi > 0.0 &&
                        fifteenMinChange != 0.0 && hourChange != 0.0 && fourHourChange != 0.0 &&
                        fifteenMinChange * hourChange > 0.0 && hourChange * fourHourChange > 0.0
                    val side = when {
                        !reversalConfirmed -> "WATCH"
                        hourChange > 0.0 -> "LONG"
                        else -> "SHORT"
                    }'''),
    ('                    val reasonList = mutableListOf("15m turnover x${"%.2f".format(ratio)} к медиане", "изменение за 1ч ${"%.2f".format(hourChange)}%")',
     '                    val reasonList = mutableListOf("15m turnover x${"%.2f".format(ratio)} к медиане", "изменение 15м ${"%.2f".format(fifteenMinChange)}%", "изменение за 1ч ${"%.2f".format(hourChange)}%")'),
    ('                    if (side == "WATCH" && trendAligned) reasonList.add("нет подтверждения направления через OI")',
     '                    if (side == "WATCH") reasonList.add("нет полного подтверждения 15м/1ч/4ч + положительный OI")\n                    if (reversalConfirmed) reasonList.add("REVERSAL_CONFIRMED: 15м/1ч/4ч согласованы, OI растёт")'),
    ('stopLoss, takeProfit1, takeProfit2, takeProfit3, if (riskDistance != null) "WIDE_2X" else "WATCH")',
     'stopLoss, takeProfit1, takeProfit2, takeProfit3, if (riskDistance != null) "WIDE_2X" else "WATCH", reversalConfirmed)')
])
edit("app/src/main/java/com/cryptoradar/app/RadarDb.kt", [
    ('''            val watchEpisode = if (m.side == "WATCH") {''', '''            val latestDirectional = if (m.side == "LONG" || m.side == "SHORT") {
                db.rawQuery(
                    "SELECT id,side,state,created_ms FROM signals WHERE symbol=? AND side IN ('LONG','SHORT') ORDER BY created_ms DESC LIMIT 1",
                    arrayOf(m.symbol)
                ).use { c -> if (c.moveToFirst()) arrayOf(c.getLong(0), c.getString(1), c.getString(2), c.getLong(3)) else null }
            } else null

            val watchEpisode = if (m.side == "WATCH") {'''),
    ('''            if (active != null && active.second != m.side) {
                val conflict = ContentValues().apply {
                    put("blocked_ms", now); put("symbol", m.symbol); put("active_signal_id", active.first)
                    put("candidate_side", m.side); put("candidate_score", m.score)
                    put("candidate_price", m.price); put("reasons", m.reasons)
                }
                db.insert("signal_conflicts", null, conflict)
                db.setTransactionSuccessful()
                return false
            }

            val signalId''', '''            val previousOpposite = latestDirectional != null &&
                latestDirectional[1] != m.side &&
                latestDirectional[2] != "ACTIVE"
            val oppositeCooldownMs = 60L * 60L * 1000L
            val cooldownActive = previousOpposite &&
                now - (latestDirectional!![3] as Long) < oppositeCooldownMs
            val reversalNotConfirmed = previousOpposite && !m.reversalConfirmed

            if ((active != null && active.second != m.side) ||
                (active == null && previousOpposite && (cooldownActive || reversalNotConfirmed))) {
                val blockedId = active?.first ?: (latestDirectional!![0] as Long)
                val guardReason = when {
                    active != null -> "blocked: opposite signal while previous signal is ACTIVE"
                    cooldownActive && reversalNotConfirmed -> "blocked: 60m cooldown and reversal confirmation missing"
                    cooldownActive -> "blocked: opposite-side 60m cooldown"
                    else -> "blocked: reversal confirmation missing"
                }
                val conflict = ContentValues().apply {
                    put("blocked_ms", now); put("symbol", m.symbol); put("active_signal_id", blockedId)
                    put("candidate_side", m.side); put("candidate_score", m.score)
                    put("candidate_price", m.price); put("reasons", "${guardReason} · ${m.reasons}")
                }
                db.insert("signal_conflicts", null, conflict)
                db.setTransactionSuccessful()
                return false
            }

            val signalId'''),
    ('''            val conditions = mutableListOf("s.side=?")
            val args = mutableListOf(signal.side)''', '''            // Strict isolation: never borrow outcomes from another ticker or risk model.
            val conditions = mutableListOf("s.side=?", "s.symbol=?", "s.risk_model=?")
            val args = mutableListOf(signal.side, signal.symbol, signal.riskModel)'''),
    ('"направление + рейтинг + оборот + OI",\n            1 to "направление + рейтинг + оборот",\n            2 to "направление + рейтинг",\n            3 to "только направление"',
     '"тикер + модель + направление + рейтинг + оборот + OI",\n            1 to "тикер + модель + направление + рейтинг + оборот",\n            2 to "тикер + модель + направление + рейтинг",\n            3 to "тикер + модель + только направление"')
])
print("Signal quality, per-ticker analytics isolation and reversal guard applied.")
