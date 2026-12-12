from pathlib import Path
r=Path("CryptoRadarAndroid")
def e(f, pairs):
 p=r/f; s=p.read_text()
 for a,b in pairs:
  if a not in s: raise SystemExit("missing block "+str(f)+": "+a[:60])
  s=s.replace(a,b,1)
 p.write_text(s)
e("app/build.gradle.kts",[("versionCode = 12","versionCode = 16"),('versionName = "1.9.0"','versionName = "2.0.0"')])
e("app/src/main/java/com/cryptoradar/app/Models.kt",[
('    val invalidation: String\n)\n\ndata class OiSnapshot','    val invalidation: String,\n    val stopLoss: Double? = null,\n    val takeProfit1: Double? = null,\n    val takeProfit2: Double? = null,\n    val takeProfit3: Double? = null,\n    val riskModel: String = "LEGACY"\n)\n\ndata class OiSnapshot'),
('    val state: String = "ACTIVE"\n)','    val state: String = "ACTIVE",\n    val stopLoss: Double? = null,\n    val takeProfit1: Double? = null,\n    val takeProfit2: Double? = null,\n    val takeProfit3: Double? = null,\n    val riskModel: String = "LEGACY"\n)')])
e("app/src/main/java/com/cryptoradar/app/RadarDb.kt",[
('SQLiteOpenHelper(context, "crypto_radar.db", null, 6)','SQLiteOpenHelper(context, "crypto_radar.db", null, 7)'),
("state TEXT NOT NULL DEFAULT 'ACTIVE')","state TEXT NOT NULL DEFAULT 'ACTIVE', stop_loss REAL, take_profit_1 REAL, take_profit_2 REAL, take_profit_3 REAL, risk_model TEXT NOT NULL DEFAULT 'LEGACY')"),
('            db.execSQL("UPDATE signals SET state=\'WATCH\' WHERE side=\'WATCH\'")\n        }\n    }','            db.execSQL("UPDATE signals SET state=\'WATCH\' WHERE side=\'WATCH\'")\n        }\n        if (oldVersion < 7) {\n            db.execSQL("ALTER TABLE signals ADD COLUMN stop_loss REAL")\n            db.execSQL("ALTER TABLE signals ADD COLUMN take_profit_1 REAL")\n            db.execSQL("ALTER TABLE signals ADD COLUMN take_profit_2 REAL")\n            db.execSQL("ALTER TABLE signals ADD COLUMN take_profit_3 REAL")\n            db.execSQL("ALTER TABLE signals ADD COLUMN risk_model TEXT NOT NULL DEFAULT \'LEGACY\'")\n        }\n    }'),
('            put("reasons", m.reasons); put("invalidation", m.invalidation)','            put("reasons", m.reasons); put("invalidation", m.invalidation)\n            if (m.stopLoss != null) put("stop_loss", m.stopLoss)\n            if (m.takeProfit1 != null) put("take_profit_1", m.takeProfit1)\n            if (m.takeProfit2 != null) put("take_profit_2", m.takeProfit2)\n            if (m.takeProfit3 != null) put("take_profit_3", m.takeProfit3)\n            put("risk_model", m.riskModel)'),
('invalidation,created_ms,state FROM signals','invalidation,created_ms,state,stop_loss,take_profit_1,take_profit_2,take_profit_3,risk_model FROM signals'),
('SELECT id,symbol,side,score,price,cap,volume_ratio,oi_change,funding,spread,reasons,invalidation,created_ms,state FROM signals WHERE id=? LIMIT 1','SELECT id,symbol,side,score,price,cap,volume_ratio,oi_change,funding,spread,reasons,invalidation,created_ms,state,stop_loss,take_profit_1,take_profit_2,take_profit_3,risk_model FROM signals WHERE id=? LIMIT 1'),
('createdMs = c.getLong(12), state = c.getString(13) ?: "ACTIVE"\n            ))','createdMs = c.getLong(12), state = c.getString(13) ?: "ACTIVE",\n                stopLoss = if (c.isNull(14)) null else c.getDouble(14),\n                takeProfit1 = if (c.isNull(15)) null else c.getDouble(15), takeProfit2 = if (c.isNull(16)) null else c.getDouble(16),\n                takeProfit3 = if (c.isNull(17)) null else c.getDouble(17), riskModel = c.getString(18) ?: "LEGACY"\n            ))'),
('c.getString(10) ?: "", c.getString(11) ?: "", c.getLong(12), c.getString(13) ?: "ACTIVE"\n            )','c.getString(10) ?: "", c.getString(11) ?: "", c.getLong(12), c.getString(13) ?: "ACTIVE",\n                if (c.isNull(14)) null else c.getDouble(14), if (c.isNull(15)) null else c.getDouble(15),\n                if (c.isNull(16)) null else c.getDouble(16), if (c.isNull(17)) null else c.getDouble(17), c.getString(18) ?: "LEGACY"\n            )'),
('                        put("state", "HISTORICAL")','                        put("state", "HISTORICAL")\n                        num(r, "stop_loss")?.let { put("stop_loss", it) }\n                        num(r, "take_profit_1")?.let { put("take_profit_1", it) }\n                        num(r, "take_profit_2")?.let { put("take_profit_2", it) }\n                        num(r, "take_profit_3")?.let { put("take_profit_3", it) }\n                        put("risk_model", value(r, "risk_model") ?: "LEGACY")'),
('addCsv("signal_log.csv", "created_ms,symbol,side,score,price,cap,volume_ratio,oi_change,funding,spread,reasons,invalidation,state",\n                "SELECT created_ms,symbol,side,score,price,cap,volume_ratio,oi_change,funding,spread,reasons,invalidation,state FROM signals ORDER BY created_ms", 13)','addCsv("signal_log.csv", "created_ms,symbol,side,score,price,cap,volume_ratio,oi_change,funding,spread,reasons,invalidation,state,stop_loss,take_profit_1,take_profit_2,take_profit_3,risk_model",\n                "SELECT created_ms,symbol,side,score,price,cap,volume_ratio,oi_change,funding,spread,reasons,invalidation,state,stop_loss,take_profit_1,take_profit_2,take_profit_3,risk_model FROM signals ORDER BY created_ms", 18)')])
e("app/src/main/java/com/cryptoradar/app/RadarScanner.kt",[
('''                    val invalidation = when {
                        side == "LONG" -> "Отмена идеи: закрытие 15m ниже ${latest.low}"
                        side == "SHORT" -> "Отмена идеи: закрытие 15m выше ${latest.high}"
                        else -> "Направление не подтверждено"
                    }
                    if (!trendAligned) reasonList.add("направление не совпадает на 1ч и 4ч")''','''                    val entry = ticker.lastPrice.takeIf { it > 0.0 } ?: latest.close
                    val atr = closed.takeLast(15).zipWithNext().map { (prev, cur) ->
                        max(cur.high-cur.low, max(abs(cur.high-prev.close), abs(cur.low-prev.close)))
                    }.average().takeIf { it.isFinite() && it > 0.0 } ?: (entry*0.005)
                    // Legacy geometry used the latest signal candle extreme as SL,
                    // with TP1/TP2/TP3 at 1R/2R/3R. Keep that baseline explicit:
                    // new SL is never closer than 2x legacy SL distance; ATR can widen it further.
                    val legacyStopDistance = when (side) {
                        "LONG" -> abs(entry-latest.low)
                        "SHORT" -> abs(latest.high-entry)
                        else -> 0.0
                    }
                    val minimumWideStopDistance = legacyStopDistance * 2.0
                    val volatilityFloor = atr * 2.0
                    val riskDistance = if ((side=="LONG" || side=="SHORT") &&
                        entry.isFinite() && entry > 0.0 && legacyStopDistance.isFinite()) {
                        max(minimumWideStopDistance, volatilityFloor).takeIf { it.isFinite() && it > 0.0 }
                    } else null
                    val direction = if (side=="SHORT") -1.0 else 1.0
                    val stopLoss = riskDistance?.let { entry-direction*it }
                    // Relative to the legacy 1R/2R/3R targets, these are >=2x farther.
                    val takeProfit1 = riskDistance?.let { entry+direction*it*2.0 }
                    val takeProfit2 = riskDistance?.let { entry+direction*it*4.0 }
                    val takeProfit3 = riskDistance?.let { entry+direction*it*6.0 }
                    val invalidation = if (stopLoss!=null) "Отмена идеи: закрытие 15m за широким SL " + stopLoss else "Направление не подтверждено"
                    if (riskDistance!=null) reasonList.add("Wide Risk 2x: SL >=2x структура/ATR; цели 2R/4R/6R")
                    if (!trendAligned) reasonList.add("направление не совпадает на 1ч и 4ч")'''),
('cap, ratio, oi, funding, spread, finalScore, side, reasonList.joinToString(" · "), invalidation)','cap, ratio, oi, funding, spread, finalScore, side, reasonList.joinToString(" · "), invalidation,\n                        stopLoss, takeProfit1, takeProfit2, takeProfit3, if (riskDistance != null) "WIDE_2X" else "WATCH")')])
e("app/src/main/java/com/cryptoradar/app/MainActivity.kt",[
('        box.addView(row)\n        val adaptText = if (adaptive.sampleCount > 0)','''        box.addView(row)
        if (signal.stopLoss != null || signal.takeProfit1 != null) {
            val riskLine = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL; setPadding(0, dp(8), 0, 0) }
            riskLine.addView(label("SL  " + (signal.stopLoss?.let { formatPrice(it) } ?: "—"), 10f, red, true), LinearLayout.LayoutParams(0, -2, 1f))
            riskLine.addView(label("TP1  " + (signal.takeProfit1?.let { formatPrice(it) } ?: "—"), 10f, green, true))
            box.addView(riskLine)
            box.addView(label(if (signal.riskModel == "WIDE_2X") "WIDE RISK 2X · ЦЕЛИ 2R / 4R / 6R" else "LEGACY RISK", 8f, muted, true).apply { setPadding(0, dp(4), 0, 0) })
        }
        val adaptText = if (adaptive.sampleCount > 0)'''),
('        root.addView(metrics)\n\n        root.addView(section("СВЕЧНОЙ ГРАФИК", "BYBIT / OHLC"))','''        root.addView(metrics)
        root.addView(section("ТОРГОВЫЙ ПЛАН", if (signal.riskModel == "WIDE_2X") "WIDE RISK 2X" else "LEGACY / ИСТОРИЯ"))
        val riskCard = card()
        val riskDistance = if (signal.stopLoss != null) kotlin.math.abs(signal.price-signal.stopLoss) else null
        val riskPct = riskDistance?.takeIf { signal.price>0.0 }?.div(signal.price)?.times(100.0)
        addMetricPair(riskCard, "ENTRY", formatPrice(signal.price), "SL", signal.stopLoss?.let { formatPrice(it) } ?: "не задан")
        addMetricPair(riskCard, "Риск до SL", riskPct?.let { fmt(it,2)+"%" } ?: "нет данных", "Модель", if (signal.riskModel=="WIDE_2X") "2× + ATR" else "Старая")
        addMetricPair(riskCard, "TAKE PROFIT 1", signal.takeProfit1?.let { formatPrice(it) } ?: "—", "TAKE PROFIT 2", signal.takeProfit2?.let { formatPrice(it) } ?: "—")
        addMetricPair(riskCard, "TAKE PROFIT 3", signal.takeProfit3?.let { formatPrice(it) } ?: "—", "План целей", if (signal.riskModel=="WIDE_2X") "2R / 4R / 6R" else "не пересчитывался")
        riskCard.addView(label("Широкий стоп не означает больший денежный риск: размер позиции должен уменьшаться пропорционально расстоянию до SL. Уровни информационные, ордера не выставляются.",9f,muted,false).apply { setPadding(0,dp(8),0,0) })
        root.addView(riskCard)

        root.addView(section("СВЕЧНОЙ ГРАФИК", "BYBIT / OHLC"))'''),
('TP1–TP3: расчётные уровни 1R / 2R / 3R от ENTRY и структурного SL, не биржевые ордера.','На графике показаны сохранённые уровни сигнала. Исторические сигналы без уровней остаются без искусственного пересчёта.'),
('''        val stopPrice = Regex("([0-9]+(?:\\\\.[0-9]+)?)\\\\s*$").find(signal.invalidation)?.groupValues?.get(1)?.toDoubleOrNull()
        val risk = stopPrice?.let { kotlin.math.abs(signal.price - it) }?.takeIf { it > 0.0 }
        val targets = if (risk != null && signal.price > 0.0) {
            val direction = if (signal.side == "SHORT") -1.0 else 1.0
            listOf(1.0, 2.0, 3.0).map { signal.price + direction * risk * it }
        } else emptyList()''','''        val stopPrice = signal.stopLoss
        val targets = listOfNotNull(signal.takeProfit1, signal.takeProfit2, signal.takeProfit3)''')])
print("2.0 transformations applied")
