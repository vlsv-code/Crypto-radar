from pathlib import Path

root = Path("CryptoRadarAndroid/app/src/main/java/com/cryptoradar/app")
main = root / "MainActivity.kt"
s = main.read_text()

if "import androidx.work.WorkInfo" not in s:
    lines = s.splitlines()
    work_imports = [i for i, line in enumerate(lines) if line.startswith("import androidx.work.")]
    insert_at = max(work_imports) + 1 if work_imports else 1
    lines.insert(insert_at, "import androidx.work.WorkInfo")
    s = "\n".join(lines) + "\n"

replacements = [
    ('    private lateinit var monitorBadge: TextView\n', '    private lateinit var monitorBadge: TextView\n    private lateinit var backgroundDiagnostics: TextView\n    private var backgroundWorkLiveData: androidx.lifecycle.LiveData<List<WorkInfo>>? = null\n    private var backgroundWorkObserver: androidx.lifecycle.Observer<List<WorkInfo>>? = null\n'),
    ('        buildUi()\n        handler.post(refresh)\n', '        buildUi()\n        observeBackgroundWork()\n        handler.post(refresh)\n'),
    ('PeriodicWorkRequestBuilder<ScanWorker>(15, TimeUnit.MINUTES).setConstraints(constraints).build()', 'PeriodicWorkRequestBuilder<ScanWorker>(15, TimeUnit.MINUTES).setConstraints(constraints).addTag("crypto_radar_periodic").build()'),
    ('enqueueUniquePeriodicWork("crypto_radar_15m", ExistingPeriodicWorkPolicy.KEEP, request)', 'enqueueUniquePeriodicWork("crypto_radar_15m", ExistingPeriodicWorkPolicy.UPDATE, request)'),
    ('OneTimeWorkRequestBuilder<ScanWorker>().setConstraints(Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build()).build()', 'OneTimeWorkRequestBuilder<ScanWorker>().setConstraints(Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build()).addTag("crypto_radar_manual").build()'),
    ('    override fun onDestroy() { handler.removeCallbacks(refresh); super.onDestroy() }\n', '''    override fun onDestroy() {
        handler.removeCallbacks(refresh)
        val liveData = backgroundWorkLiveData
        val observer = backgroundWorkObserver
        if (liveData != null && observer != null) liveData.removeObserver(observer)
        backgroundWorkObserver = null
        backgroundWorkLiveData = null
        super.onDestroy()
    }
'''),
]
for old, new in replacements:
    count = s.count(old)
    if count == 0 and new in s:
        continue
    if count != 1:
        raise SystemExit(f"MainActivity replacement expected once, got {count}: {old[:90]}")
    s = s.replace(old, new, 1)

ui_anchor = '''        statusCard.addView(status)
        content.addView(statusCard)
        content.addView(space(9))
'''
ui_replacement = '''        statusCard.addView(status)
        content.addView(statusCard)
        content.addView(space(8))
        val diagnosticsCard = card().apply { setPadding(dp(14), dp(12), dp(14), dp(12)) }
        diagnosticsCard.addView(label("ФОНОВЫЙ ПЛАНИРОВЩИК", 9f, cyan, true))
        backgroundDiagnostics = label("Проверка WorkManager…", 10f, white, false).apply {
            setPadding(0, dp(7), 0, 0)
            setLineSpacing(dp(3).toFloat(), 1f)
        }
        diagnosticsCard.addView(backgroundDiagnostics)
        val copyDiagnostics = actionButton("КОПИРОВАТЬ ДИАГНОСТИКУ", cyan, bg) {
            val clipboard = getSystemService(android.content.Context.CLIPBOARD_SERVICE) as android.content.ClipboardManager
            val report = buildString {
                append("CRYPTO RADAR · ДИАГНОСТИКА\\n")
                append("Версия: 2.1.1\\n")
                append("Время: ").append(java.text.DateFormat.getDateTimeInstance().format(java.util.Date())).append("\\n\\n")
                append(if (::backgroundDiagnostics.isInitialized) backgroundDiagnostics.text else "Диагностика ещё не загружена")
                append("\\n\\n")
                append("Состояние экрана: ").append(status.text)
            }
            clipboard.setPrimaryClip(android.content.ClipData.newPlainText("Crypto Radar diagnostics", report))
            android.widget.Toast.makeText(this, "Диагностика скопирована", android.widget.Toast.LENGTH_SHORT).show()
        }
        diagnosticsCard.addView(space(8))
        diagnosticsCard.addView(copyDiagnostics)
        content.addView(diagnosticsCard)
        content.addView(space(9))
'''
if ui_anchor in s:
    s = s.replace(ui_anchor, ui_replacement, 1)
elif "ФОНОВЫЙ ПЛАНИРОВЩИК" not in s:
    raise SystemExit("MainActivity UI anchor missing or ambiguous")

method_anchor = '    private fun startScan() {\n'
method = '''    private fun observeBackgroundWork() {
        val observer = androidx.lifecycle.Observer<List<WorkInfo>> { infos ->
            if (!::backgroundDiagnostics.isInitialized) return@Observer
            val info = infos.firstOrNull()
            if (info == null) {
                backgroundDiagnostics.text = "Задача не зарегистрирована. При включённом мониторинге она будет создана при открытии приложения."
                return@Observer
            }
            val state = when (info.state) {
                WorkInfo.State.ENQUEUED -> "ОЖИДАЕТ ЗАПУСКА"
                WorkInfo.State.RUNNING -> "СКАНИРОВАНИЕ ВЫПОЛНЯЕТСЯ"
                WorkInfo.State.SUCCEEDED -> "ЗАВЕРШЕНО"
                WorkInfo.State.FAILED -> "ОШИБКА"
                WorkInfo.State.BLOCKED -> "ЗАБЛОКИРОВАНО"
                WorkInfo.State.CANCELLED -> "ОТМЕНЕНО"
            }
            val nextRun = info.nextScheduleTimeMillis
            val nextText = if (nextRun <= 0L || nextRun == Long.MAX_VALUE) "не рассчитано" else
                java.text.DateFormat.getDateTimeInstance(java.text.DateFormat.SHORT, java.text.DateFormat.MEDIUM).format(java.util.Date(nextRun))
            val detail = info.outputData.getString("summary")?.take(180)
            backgroundDiagnostics.text = "Состояние: $state\\nПланировщик: WorkManager · интервал 15 мин\\nСледующее окно (оценка): $nextText\\nПовторы после сбоя: ${info.runAttemptCount}" +
                if (detail.isNullOrBlank()) "\\nAndroid может задерживать запуск из-за Doze, экономии батареи или отсутствия сети." else "\\nРезультат: $detail"
        }
        backgroundWorkObserver = observer
        val liveData = WorkManager.getInstance(this).getWorkInfosForUniqueWorkLiveData("crypto_radar_15m")
        backgroundWorkLiveData = liveData
        liveData.observeForever(observer)
    }

'''
if method_anchor in s:
    s = s.replace(method_anchor, method + method_anchor, 1)
elif "private fun observeBackgroundWork()" not in s:
    raise SystemExit("MainActivity method anchor missing")
main.write_text(s)

worker = root / "ScanWorker.kt"
worker.write_text('''package com.cryptoradar.app

import android.content.Context
import android.util.Log
import androidx.work.CoroutineWorker
import androidx.work.WorkerParameters

class ScanWorker(context: Context, params: WorkerParameters) : CoroutineWorker(context, params) {
    override suspend fun doWork(): Result {
        val startedAt = System.currentTimeMillis()
        val db = RadarDb(applicationContext)
        val workKind = if (tags.contains("crypto_radar_periodic")) "PERIODIC" else "MANUAL"
        Log.i("CryptoRadarWorker", "$workKind scan started; attempt=$runAttemptCount; id=$id")
        db.saveRun("RUNNING", "$workKind: сбор данных Bybit и обновление истории; attempt=$runAttemptCount")
        return try {
            val result = RadarScanner(applicationContext).run()
            runCatching { db.exportPendingOutbox(applicationContext) }
                .onFailure { Log.e("CryptoRadarOutbox", "Outbox export pass failed", it) }
            setProgress(androidx.work.workDataOf("summary" to result.take(8000)))
            val elapsed = (System.currentTimeMillis() - startedAt) / 1000
            Log.i("CryptoRadarWorker", "$workKind scan finished in ${elapsed}s; result=${result.take(500)}")
            if (result.startsWith("Ошибка")) Result.retry() else Result.success(androidx.work.workDataOf("summary" to result.take(8000)))
        } catch (t: Throwable) {
            Log.e("CryptoRadarWorker", "$workKind scan crashed", t)
            db.saveRun("ERROR", "$workKind worker exception: ${t.javaClass.simpleName}: ${t.message ?: "без описания"}")
            if (t is kotlinx.coroutines.CancellationException) throw t
            Result.retry()
        }
    }
}
''')

# Add a compact, read-only view of signal/outbox state for field diagnosis.
db = root / "RadarDb.kt"
s = db.read_text()
marker = '''    fun pendingOutboxCount(): Int = readableDatabase.rawQuery(
        "SELECT COUNT(*) FROM outbox_events WHERE status='PENDING' AND exported_ms IS NULL", null
    ).use { c -> if (c.moveToFirst()) c.getInt(0) else 0 }
'''
method = '''    fun outboxDiagnostics(): String {
        val db = readableDatabase
        val signalCount = db.rawQuery("SELECT COUNT(*) FROM signals WHERE signal_key IS NOT NULL", null).use {
            if (it.moveToFirst()) it.getInt(0) else 0
        }
        val stats = db.rawQuery(
            "SELECT COUNT(*), COALESCE(SUM(CASE WHEN exported_ms IS NULL THEN 1 ELSE 0 END),0), MAX(created_ms) FROM outbox_events",
            null
        ).use {
            if (it.moveToFirst()) Triple(it.getInt(0), it.getInt(1), it.getLong(2)) else Triple(0, 0, 0L)
        }
        return "signals_with_key=" + signalCount + " events=" + stats.first +
            " not_exported=" + stats.second + " latest_event_ms=" + stats.third
    }

'''
if marker in s:
    s = s.replace(marker, marker + "\n" + method, 1)
elif "fun outboxDiagnostics()" not in s:
    raise SystemExit("RadarDb outbox diagnostics anchor missing")
db.write_text(s)

worker = root / "ScanWorker.kt"
s = worker.read_text()
start = s.index("            val result = RadarScanner(applicationContext).run()")
end = s.index("            val elapsed =", start)
replacement = '''            val result = RadarScanner(applicationContext).run()
            val exported = runCatching { db.exportPendingOutbox(applicationContext) }
                .onFailure { Log.e("CryptoRadarOutbox", "Outbox export pass failed", it) }
                .getOrDefault(-1)
            val outboxDiag = runCatching { db.outboxDiagnostics() }
                .getOrElse { "diagnostics_error=" + it.javaClass.simpleName + ":" + (it.message ?: "unknown") }
            val summary = "OUTBOX_DIAG: exported=" + exported + "; " + outboxDiag + "\\n" + result
            Log.i("CryptoRadarOutbox", summary.lineSequence().first())
            setProgress(androidx.work.workDataOf("summary" to summary.take(8000)))
'''
s = s[:start] + replacement + s[end:]
s = s.replace('Result.success(androidx.work.workDataOf("summary" to result.take(8000)))',
              'Result.success(androidx.work.workDataOf("summary" to summary.take(8000)))', 1)
worker.write_text(s)

main = root / "MainActivity.kt"
s = main.read_text()
old = '            val detail = info.outputData.getString("summary")?.take(180)'
new = '''            val fullDetail = info.outputData.getString("summary")
            val detail = fullDetail?.lineSequence()?.firstOrNull { it.startsWith("OUTBOX_DIAG:") }
                ?: fullDetail?.take(180)'''
if old in s:
    s = s.replace(old, new, 1)
elif "val fullDetail = info.outputData.getString" not in s:
    raise SystemExit("MainActivity outbox diagnostics display anchor missing")
main.write_text(s)

print("Applied background diagnostics + outbox counters")


# 2.1.1: expose manual work state as well as the periodic scheduler.
# The old diagnostics watched only "crypto_radar_15m", so pressing the
# manual-scan button could enqueue work while the screen continued to show
# the unrelated periodic job as ENQUEUED.
main = root / "MainActivity.kt"
s = main.read_text()
field_anchor = '    private var backgroundWorkObserver: androidx.lifecycle.Observer<List<WorkInfo>>? = null\n'
field_add = field_anchor + '''    private var manualWorkLiveData: androidx.lifecycle.LiveData<List<WorkInfo>>? = null
    private var manualWorkObserver: androidx.lifecycle.Observer<List<WorkInfo>>? = null
    private var periodicDiagnosticText: String = "Автосканирование: проверка…"
    private var latestBackgroundDiagnostic: String = ""
    private var manualDiagnosticText: String = "Ручной запуск: ещё не выполнялся."
'''
if field_anchor in s and "manualWorkLiveData" not in s:
    s = s.replace(field_anchor, field_add, 1)

start = s.index("    private fun observeBackgroundWork() {")
end = s.index("    private fun startScan() {", start)
method = r'''    private fun observeBackgroundWork() {
        fun stateName(info: WorkInfo): String = when (info.state) {
            WorkInfo.State.ENQUEUED -> "ОЖИДАЕТ ЗАПУСКА"
            WorkInfo.State.RUNNING -> "СКАНИРОВАНИЕ ВЫПОЛНЯЕТСЯ"
            WorkInfo.State.SUCCEEDED -> "ЗАВЕРШЕНО"
            WorkInfo.State.FAILED -> "ОШИБКА"
            WorkInfo.State.BLOCKED -> "ЗАБЛОКИРОВАНО"
            WorkInfo.State.CANCELLED -> "ОТМЕНЕНО"
        }
        fun render() {
            latestBackgroundDiagnostic = periodicDiagnosticText + "\n\n" + manualDiagnosticText
            if (::backgroundDiagnostics.isInitialized) backgroundDiagnostics.text = latestBackgroundDiagnostic
        }
        val periodicObserver = androidx.lifecycle.Observer<List<WorkInfo>> { infos ->
            val info = infos.firstOrNull()
            periodicDiagnosticText = if (info == null) {
                "АВТОСКАНИРОВАНИЕ: задача не зарегистрирована."
            } else {
                val nextRun = info.nextScheduleTimeMillis
                val nextText = if (nextRun <= 0L || nextRun == Long.MAX_VALUE) "не рассчитано" else
                    java.text.DateFormat.getDateTimeInstance(java.text.DateFormat.SHORT, java.text.DateFormat.MEDIUM).format(java.util.Date(nextRun))
                val detail = info.outputData.getString("summary")
                    ?: info.progress.getString("summary")
                "АВТОСКАНИРОВАНИЕ: ${stateName(info)}\nСледующее окно (оценка): $nextText · повторы: ${info.runAttemptCount}" +
                    if (detail.isNullOrBlank()) "" else "\nРезультат: " + detail.lineSequence().firstOrNull { it.startsWith("OUTBOX_DIAG:") }?.take(180).orEmpty()
            }
            render()
        }
        val manualObserver = androidx.lifecycle.Observer<List<WorkInfo>> { infos ->
            val info = infos.firstOrNull()
            manualDiagnosticText = if (info == null) {
                "РУЧНОЙ ЗАПУСК: ещё не выполнялся."
            } else {
                val detail = info.outputData.getString("summary") ?: info.progress.getString("summary")
                "РУЧНОЙ ЗАПУСК: ${stateName(info)} · повторы: ${info.runAttemptCount}" +
                    if (detail.isNullOrBlank()) "" else "\nРезультат: " + detail.lineSequence().firstOrNull { it.startsWith("OUTBOX_DIAG:") }?.take(220).orEmpty()
            }
            render()
        }
        backgroundWorkObserver = periodicObserver
        manualWorkObserver = manualObserver
        val wm = WorkManager.getInstance(this)
        val periodicLiveData = wm.getWorkInfosForUniqueWorkLiveData("crypto_radar_15m")
        val manualLiveData = wm.getWorkInfosForUniqueWorkLiveData("crypto_radar_manual")
        backgroundWorkLiveData = periodicLiveData
        manualWorkLiveData = manualLiveData
        periodicLiveData.observeForever(periodicObserver)
        manualLiveData.observeForever(manualObserver)
    }

'''
s = s[:start] + method + s[end:]
s = s.replace('WorkManager.getInstance(this).enqueueUniqueWork("crypto_radar_manual", ExistingWorkPolicy.REPLACE, req)',
              'WorkManager.getInstance(this).enqueueUniqueWork("crypto_radar_manual", ExistingWorkPolicy.KEEP, req)')
s = s.replace('        status.text = "Сканирование запущено. Первичная загрузка cap может занять несколько минут."',
'''        status.text = "Ручное сканирование поставлено в очередь. Статус отображается в разделе РАЗРАБОТКА."
        android.widget.Toast.makeText(this, "Ручное сканирование поставлено в очередь", android.widget.Toast.LENGTH_SHORT).show()''')
old_destroy = '''        val liveData = backgroundWorkLiveData
        val observer = backgroundWorkObserver
        if (liveData != null && observer != null) liveData.removeObserver(observer)
        backgroundWorkObserver = null
        backgroundWorkLiveData = null
'''
new_destroy = '''        val liveData = backgroundWorkLiveData
        val observer = backgroundWorkObserver
        if (liveData != null && observer != null) liveData.removeObserver(observer)
        val manualLiveData = manualWorkLiveData
        val manualObserver = manualWorkObserver
        if (manualLiveData != null && manualObserver != null) manualLiveData.removeObserver(manualObserver)
        backgroundWorkObserver = null
        backgroundWorkLiveData = null
        manualWorkObserver = null
        manualWorkLiveData = null
'''
if old_destroy in s:
    s = s.replace(old_destroy, new_destroy, 1)
main.write_text(s)
print("Added separate periodic/manual WorkManager diagnostics and non-cancelling manual enqueue")
