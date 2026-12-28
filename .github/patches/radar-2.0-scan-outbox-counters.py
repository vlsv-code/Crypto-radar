from pathlib import Path

root = Path("CryptoRadarAndroid/app/src/main/java/com/cryptoradar/app")
db = root / "RadarDb.kt"
s = db.read_text()
anchor = '''    fun pendingOutboxCount(): Int = readableDatabase.rawQuery(
'''
methods = '''    fun outboxEventCount(): Int = readableDatabase.rawQuery(
        "SELECT COUNT(*) FROM outbox_events", null
    ).use { c -> if (c.moveToFirst()) c.getInt(0) else 0 }

    fun signalCount(): Int = readableDatabase.rawQuery(
        "SELECT COUNT(*) FROM signals", null
    ).use { c -> if (c.moveToFirst()) c.getInt(0) else 0 }

'''
if "fun outboxEventCount()" not in s:
    if s.count(anchor) != 1:
        raise SystemExit("RadarDb pendingOutboxCount anchor missing/ambiguous")
    s = s.replace(anchor, methods + anchor, 1)
db.write_text(s)


main = root / "MainActivity.kt"
s = main.read_text()
field_anchor = '    private lateinit var backgroundDiagnostics: TextView\n'
field_new = field_anchor + '    private var latestBackgroundDiagnostic: String = "Диагностика ещё не получена. Дождись первого сканирования."\n'
if "latestBackgroundDiagnostic" not in s:
    if s.count(field_anchor) != 1:
        raise SystemExit("MainActivity diagnostics field anchor missing/ambiguous")
    s = s.replace(field_anchor, field_new, 1)

view_anchor = '''        diagnosticsCard.addView(backgroundDiagnostics)
        content.addView(diagnosticsCard)
'''
view_new = '''        diagnosticsCard.addView(backgroundDiagnostics)
        diagnosticsCard.addView(actionButton("КОПИРОВАТЬ ДИАГНОСТИКУ", panel2, cyan) {
            val clipboard = getSystemService(CLIPBOARD_SERVICE) as android.content.ClipboardManager
            clipboard.setPrimaryClip(android.content.ClipData.newPlainText("Crypto Radar diagnostics", latestBackgroundDiagnostic))
            android.widget.Toast.makeText(this, "Диагностика скопирована", android.widget.Toast.LENGTH_SHORT).show()
        }.apply { layoutParams = fullWidth() })
        content.addView(diagnosticsCard)
'''
if "КОПИРОВАТЬ ДИАГНОСТИКУ" not in s:
    if s.count(view_anchor) != 1:
        raise SystemExit("MainActivity diagnostics button anchor missing/ambiguous")
    s = s.replace(view_anchor, view_new, 1)

observer_anchor = '''            val fullDetail = info.outputData.getString("summary")
            val detail = fullDetail?.lineSequence()?.firstOrNull { it.startsWith("OUTBOX_DIAG:") }
'''
observer_new = '''            val fullDetail = info.outputData.getString("summary")
            latestBackgroundDiagnostic = "Состояние: $state\\nПланировщик: WorkManager · интервал 15 мин\\nСледующее окно (оценка): $nextText\\nПовторы после сбоя: ${info.runAttemptCount}\\n" +
                (fullDetail ?: "Подробный результат сканирования пока отсутствует.")
            val detail = fullDetail?.lineSequence()?.firstOrNull { it.startsWith("OUTBOX_DIAG:") }
'''
if "latestBackgroundDiagnostic = \"Состояние:" not in s:
    if s.count(observer_anchor) != 1:
        raise SystemExit("MainActivity fullDetail anchor missing/ambiguous")
    s = s.replace(observer_anchor, observer_new, 1)
main.write_text(s)


scanner = root / "RadarScanner.kt"
s = scanner.read_text()
old = '''        val api = BybitApi(); val db = RadarDb(context)
        try {
'''
new = '''        val api = BybitApi(); val db = RadarDb(context)
        val signalsBefore = db.signalCount()
        val outboxBefore = db.outboxEventCount()
        try {
'''
if old in s:
    s = s.replace(old, new, 1)
elif "val signalsBefore = db.signalCount()" not in s:
    raise SystemExit("RadarScanner start anchor missing")

old = '''            var noHistory = 0
            var unreliableVolumeBaselines = 0
            var blockedConflicts = 0
'''
new = '''            var noHistory = 0
            var unreliableVolumeBaselines = 0
            var blockedConflicts = 0
            var directionalCandidates = 0
            var qualifiedCandidates = 0
            var acceptedObservations = 0
'''
if old in s:
    s = s.replace(old, new, 1)
elif "var directionalCandidates = 0" not in s:
    raise SystemExit("RadarScanner counters anchor missing")

old = '''                    metrics.add(m)
                    if (finalScore >= 55 && !db.recordSignalObservation(m) && side != "WATCH") blockedConflicts++
'''
new = '''                    metrics.add(m)
                    if (side == "LONG" || side == "SHORT") directionalCandidates++
                    if (finalScore >= 55 && side != "WATCH") {
                        qualifiedCandidates++
                        if (db.recordSignalObservation(m)) acceptedObservations++ else blockedConflicts++
                    }
'''
if old in s:
    s = s.replace(old, new, 1)
elif "qualifiedCandidates++" not in s:
    raise SystemExit("RadarScanner recordSignalObservation anchor missing")

old = '''            db.saveRun("OK", summary)
            if (strong.isNotEmpty()) RadarNotifications.notify'''
new = '''            val scanDiag = "SCAN_DIAG: universe=" + universe.size +
                " selected=" + selected.size + " caps_loaded=" + caps.size + " cap_coverage=" + capCoverage + " cap_candidates=" + capCandidates.size +
                " metrics=" + metrics.size + " directional=" + directionalCandidates +
                " qualified_ge55=" + qualifiedCandidates + " accepted=" + acceptedObservations +
                " conflicts=" + blockedConflicts + " no_history_or_api_errors=" + noHistory +
                " unreliable_volume=" + unreliableVolumeBaselines +
                " new_signals=" + (db.signalCount() - signalsBefore) +
                " new_outbox_events=" + (db.outboxEventCount() - outboxBefore)
            val diagnosticSummary = scanDiag + "\\n" + summary
            db.saveRun("OK", diagnosticSummary)
            if (strong.isNotEmpty()) RadarNotifications.notify'''
if old in s:
    s = s.replace(old, new, 1)
elif "val scanDiag = " not in s:
    raise SystemExit("RadarScanner summary save anchor missing")

s = s.replace("            summary", "            diagnosticSummary", 1)
scanner.write_text(s)

worker = root / "ScanWorker.kt"
s = worker.read_text()
old = '''            val summary = "OUTBOX_DIAG: exported=" + exported + "; " + outboxDiag + "\\n" + result
'''
new = '''            val scanDiag = result.lineSequence().firstOrNull { it.startsWith("SCAN_DIAG:") } ?: "SCAN_DIAG: unavailable"
            val summary = "OUTBOX_DIAG: exported=" + exported + "; " + outboxDiag + "; " + scanDiag + "\\n" + result
'''
if old in s:
    s = s.replace(old, new, 1)
elif "SCAN_DIAG: unavailable" not in s:
    raise SystemExit("ScanWorker summary anchor missing")
worker.write_text(s)

print("Added per-scan candidate, persistence, and Outbox event counters")
