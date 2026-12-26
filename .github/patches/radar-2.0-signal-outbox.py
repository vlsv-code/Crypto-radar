from pathlib import Path

root = Path("CryptoRadarAndroid")
def edit(rel, pairs):
    p = root / rel
    s = p.read_text()
    for old, new in pairs:
        if old not in s:
            raise SystemExit(f"signal-outbox anchor missing in {rel}: {old[:120]!r}")
        s = s.replace(old, new, 1)
    p.write_text(s)

edit("app/src/main/java/com/cryptoradar/app/Models.kt", [
    ('    val reversalConfirmed: Boolean = false\n)', '    val reversalConfirmed: Boolean = false,\n    val candleStartMs: Long = 0L\n)')
])

edit("app/src/main/java/com/cryptoradar/app/RadarScanner.kt", [
    ('stopLoss, takeProfit1, takeProfit2, takeProfit3, if (riskDistance != null) "WIDE_2X" else "WATCH", reversalConfirmed)',
     'stopLoss, takeProfit1, takeProfit2, takeProfit3, if (riskDistance != null) "WIDE_2X" else "WATCH", reversalConfirmed, latest.startMs)')
])

edit("app/src/main/java/com/cryptoradar/app/RadarDb.kt", [
    ('SQLiteOpenHelper(context, "crypto_radar.db", null, 7)', 'SQLiteOpenHelper(context, "crypto_radar.db", null, 8)'),
    ("risk_model TEXT NOT NULL DEFAULT 'LEGACY')", "risk_model TEXT NOT NULL DEFAULT 'LEGACY', signal_key TEXT, strategy_version TEXT, timeframe TEXT, source TEXT)"),
    ('''        if (oldVersion < 7) {
            db.execSQL("ALTER TABLE signals ADD COLUMN stop_loss REAL")
            db.execSQL("ALTER TABLE signals ADD COLUMN take_profit_1 REAL")
            db.execSQL("ALTER TABLE signals ADD COLUMN take_profit_2 REAL")
            db.execSQL("ALTER TABLE signals ADD COLUMN take_profit_3 REAL")
            db.execSQL("ALTER TABLE signals ADD COLUMN risk_model TEXT NOT NULL DEFAULT 'LEGACY'")
        }
    }

    fun setFavorite''',
     '''        if (oldVersion < 7) {
            db.execSQL("ALTER TABLE signals ADD COLUMN stop_loss REAL")
            db.execSQL("ALTER TABLE signals ADD COLUMN take_profit_1 REAL")
            db.execSQL("ALTER TABLE signals ADD COLUMN take_profit_2 REAL")
            db.execSQL("ALTER TABLE signals ADD COLUMN take_profit_3 REAL")
            db.execSQL("ALTER TABLE signals ADD COLUMN risk_model TEXT NOT NULL DEFAULT 'LEGACY'")
        }
        if (oldVersion < 8) {
            db.execSQL("ALTER TABLE signals ADD COLUMN signal_key TEXT")
            db.execSQL("ALTER TABLE signals ADD COLUMN strategy_version TEXT")
            db.execSQL("ALTER TABLE signals ADD COLUMN timeframe TEXT")
            db.execSQL("ALTER TABLE signals ADD COLUMN source TEXT")
            db.execSQL("CREATE UNIQUE INDEX IF NOT EXISTS idx_signals_signal_key ON signals(signal_key) WHERE signal_key IS NOT NULL")
            db.execSQL("CREATE TABLE IF NOT EXISTS outbox_events(event_id INTEGER PRIMARY KEY AUTOINCREMENT, signal_key TEXT NOT NULL UNIQUE, created_ms INTEGER NOT NULL, payload_json TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'PENDING', attempts INTEGER NOT NULL DEFAULT 0, last_error TEXT, delivered_ms INTEGER, exported_ms INTEGER)")
            db.execSQL("CREATE INDEX IF NOT EXISTS idx_outbox_status_created ON outbox_events(status,created_ms)")
        }
    }

    fun setFavorite'''),
    ('''            put("risk_model", m.riskModel)
        }
        val db = writableDatabase
        val signalId = db.insert("signals", null, v)''',
     '''            put("risk_model", m.riskModel)
            val signalKey = canonicalSignalKey(m)
            if (signalKey != null) {
                put("signal_key", signalKey)
                put("strategy_version", "radar-2.0")
                put("timeframe", "15m")
                put("source", "android_app")
            }
        }
        val db = writableDatabase
        val signalId = db.insert("signals", null, v)'''),
    ('''        if (signalId >= 0L && m.price > 0.0) {
            for (horizon in listOf(15, 30, 60, 240)) {''',
     '''        if (signalId >= 0L && m.price > 0.0) {
            for (horizon in listOf(15, 30, 60, 240)) {'''),
    ('''                db.insertWithOnConflict("signal_outcomes", null, outcome, SQLiteDatabase.CONFLICT_IGNORE)
            }
        }
        return signalId
    }

    fun saveRun''',
     '''                db.insertWithOnConflict("signal_outcomes", null, outcome, SQLiteDatabase.CONFLICT_IGNORE)
            }
        }
        val signalKey = canonicalSignalKey(m)
        if (signalId >= 0L && signalKey != null && (m.side == "LONG" || m.side == "SHORT")) {
            val payload = org.json.JSONObject()
                .put("schema_version", 1)
                .put("signal_key", signalKey)
                .put("market", "CRYPTO")
                .put("category", "linear")
                .put("symbol", m.symbol)
                .put("side", m.side)
                .put("timeframe", "15m")
                .put("candle_start_ms", m.candleStartMs)
                .put("strategy_version", "radar-2.0")
                .put("source", "android_app")
                .put("created_ms", createdMs)
                .put("score", m.score)
                .put("price", m.price)
                .put("risk_model", m.riskModel)
                .put("stop_loss", m.stopLoss ?: org.json.JSONObject.NULL)
                .put("take_profit_1", m.takeProfit1 ?: org.json.JSONObject.NULL)
                .put("take_profit_2", m.takeProfit2 ?: org.json.JSONObject.NULL)
                .put("take_profit_3", m.takeProfit3 ?: org.json.JSONObject.NULL)
                .put("invalidation", m.invalidation)
                .put("reasons", m.reasons)
            val event = ContentValues().apply {
                put("signal_key", signalKey)
                put("created_ms", createdMs)
                put("payload_json", payload.toString())
                put("status", "PENDING")
            }
            db.insertWithOnConflict("outbox_events", null, event, SQLiteDatabase.CONFLICT_IGNORE)
        }
        return signalId
    }

    private fun canonicalSignalKey(m: MarketMetrics): String? {
        if ((m.side != "LONG" && m.side != "SHORT") || m.candleStartMs <= 0L) return null
        val canonical = listOf("CRYPTO", "linear", m.symbol, "15m", m.side, m.candleStartMs.toString(), "radar-2.0").joinToString("|")
        val digest = java.security.MessageDigest.getInstance("SHA-256")
            .digest(canonical.toByteArray(Charsets.UTF_8))
            .joinToString("") { "%02x".format(it) }
        return "CR1-$digest"
    }

    fun exportPendingOutbox(context: Context, limit: Int = 100): Int {
        if (android.os.Build.VERSION.SDK_INT < 29) return 0
        val db = writableDatabase
        data class Pending(val id: Long, val key: String, val payload: String)
        val rows = mutableListOf<Pending>()
        db.rawQuery(
            "SELECT event_id,signal_key,payload_json FROM outbox_events WHERE exported_ms IS NULL ORDER BY created_ms LIMIT ?",
            arrayOf(limit.coerceIn(1, 500).toString())
        ).use { c ->
            while (c.moveToNext()) rows.add(Pending(c.getLong(0), c.getString(1), c.getString(2)))
        }
        var exported = 0
        val resolver = context.contentResolver
        val collection = android.provider.MediaStore.Downloads.EXTERNAL_CONTENT_URI
        val relativePath = android.os.Environment.DIRECTORY_DOWNLOADS + "/CryptoRadar/outbox/"
        for (row in rows) {
            try {
                val fileName = row.key + ".json"
                val selection = "${android.provider.MediaStore.MediaColumns.DISPLAY_NAME}=? AND ${android.provider.MediaStore.MediaColumns.RELATIVE_PATH}=?"
                val existing = resolver.query(
                    collection,
                    arrayOf(android.provider.BaseColumns._ID),
                    selection,
                    arrayOf(fileName, relativePath),
                    null
                )?.use { c ->
                    if (c.moveToFirst()) android.content.ContentUris.withAppendedId(collection, c.getLong(0)) else null
                }
                val uri = existing ?: resolver.insert(collection, ContentValues().apply {
                    put(android.provider.MediaStore.MediaColumns.DISPLAY_NAME, fileName)
                    put(android.provider.MediaStore.MediaColumns.MIME_TYPE, "application/json")
                    put(android.provider.MediaStore.MediaColumns.RELATIVE_PATH, relativePath)
                    put(android.provider.MediaStore.MediaColumns.IS_PENDING, 1)
                }) ?: throw IllegalStateException("MediaStore insert returned null")
                resolver.update(uri, ContentValues().apply {
                    put(android.provider.MediaStore.MediaColumns.IS_PENDING, 1)
                }, null, null)
                resolver.openOutputStream(uri, "wt")?.use { stream ->
                    stream.write(row.payload.toByteArray(Charsets.UTF_8))
                } ?: throw IllegalStateException("Cannot open outbox event file")
                val published = resolver.update(uri, ContentValues().apply {
                    put(android.provider.MediaStore.MediaColumns.IS_PENDING, 0)
                }, null, null)
                if (published <= 0) throw IllegalStateException("MediaStore did not publish outbox event")
                val ack = ContentValues().apply { put("exported_ms", System.currentTimeMillis()) }
                db.update("outbox_events", ack, "event_id=? AND exported_ms IS NULL", arrayOf(row.id.toString()))
                exported++
            } catch (t: Throwable) {
                android.util.Log.e("CryptoRadarOutbox", "Export failed for ${row.key}", t)
            }
        }
        return exported
    }

    fun pendingOutboxCount(): Int = readableDatabase.rawQuery(
        "SELECT COUNT(*) FROM outbox_events WHERE status='PENDING' AND exported_ms IS NULL", null
    ).use { c -> if (c.moveToFirst()) c.getInt(0) else 0 }

    fun saveRun''')
])

edit("app/src/main/java/com/cryptoradar/app/RadarDb.kt", [
    ('db.execSQL("CREATE TABLE runs(id INTEGER PRIMARY KEY AUTOINCREMENT, created_ms INTEGER, status TEXT, details TEXT)")',
     'db.execSQL("CREATE TABLE outbox_events(event_id INTEGER PRIMARY KEY AUTOINCREMENT, signal_key TEXT NOT NULL UNIQUE, created_ms INTEGER NOT NULL, payload_json TEXT NOT NULL, status TEXT NOT NULL DEFAULT \'PENDING\', attempts INTEGER NOT NULL DEFAULT 0, last_error TEXT, delivered_ms INTEGER, exported_ms INTEGER)")\n        db.execSQL("CREATE INDEX idx_outbox_status_created ON outbox_events(status,created_ms)")\n        db.execSQL("CREATE UNIQUE INDEX idx_signals_signal_key ON signals(signal_key) WHERE signal_key IS NOT NULL")\n        db.execSQL("CREATE TABLE runs(id INTEGER PRIMARY KEY AUTOINCREMENT, created_ms INTEGER, status TEXT, details TEXT)")')
])

edit("app/src/main/java/com/cryptoradar/app/ScanWorker.kt", [
    ('        val result = RadarScanner(applicationContext).run()',
     '        val result = RadarScanner(applicationContext).run()\n        runCatching { RadarDb(applicationContext).exportPendingOutbox(applicationContext) }\n            .onFailure { android.util.Log.e("CryptoRadarOutbox", "Outbox export pass failed", it) }')
])

edit("app/src/main/java/com/cryptoradar/app/RadarDb.kt", [
    ('addCsv("signal_log.csv", "created_ms,symbol,side,score,price,cap,volume_ratio,oi_change,funding,spread,reasons,invalidation,state,stop_loss,take_profit_1,take_profit_2,take_profit_3,risk_model",\n                "SELECT created_ms,symbol,side,score,price,cap,volume_ratio,oi_change,funding,spread,reasons,invalidation,state,stop_loss,take_profit_1,take_profit_2,take_profit_3,risk_model FROM signals ORDER BY created_ms", 18)',
     'addCsv("signal_log.csv", "id,created_ms,symbol,side,score,price,cap,volume_ratio,oi_change,funding,spread,reasons,invalidation,state,stop_loss,take_profit_1,take_profit_2,take_profit_3,risk_model",\n                "SELECT id,created_ms,symbol,side,score,price,cap,volume_ratio,oi_change,funding,spread,reasons,invalidation,state,stop_loss,take_profit_1,take_profit_2,take_profit_3,risk_model FROM signals ORDER BY created_ms", 19)')
])

print("Signal identity + SQLite outbox patch applied.")
