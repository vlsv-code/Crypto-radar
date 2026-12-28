from pathlib import Path

root = Path("CryptoRadarAndroid/app/src/main/java/com/cryptoradar/app")
main = root / "MainActivity.kt"
s = main.read_text()
replacements = [
    ('import androidx.work.ExistingPeriodicWorkPolicy\\n', 'import androidx.work.ExistingPeriodicWorkPolicy\\nimport androidx.work.WorkInfo\\n'),
    ('    private lateinit var monitorBadge: TextView\\n', '    private lateinit var monitorBadge: TextView\\n    private lateinit var backgroundDiagnostics: TextView\\n'),
    ('        buildUi()\\n        handler.post(refresh)\\n', '        buildUi()\\n        observeBackgroundWork()\\n        handler.post(refresh)\\n'),
    ('PeriodicWorkRequestBuilder<ScanWorker>(15, TimeUnit.MINUTES).setConstraints(constraints).build()', 'PeriodicWorkRequestBuilder<ScanWorker>(15, TimeUnit.MINUTES).setConstraints(constraints).addTag("crypto_radar_periodic").build()'),
    ('enqueueUniquePeriodicWork("crypto_radar_15m", ExistingPeriodicWorkPolicy.KEEP, request)', 'enqueueUniquePeriodicWork("crypto_radar_15m", ExistingPeriodicWorkPolicy.UPDATE, request)'),
    ('OneTimeWorkRequestBuilder<ScanWorker>().setConstraints(Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build()).build()', 'OneTimeWorkRequestBuilder<ScanWorker>().setConstraints(Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build()).addTag("crypto_radar_manual").build()'),
]
for old, new in replacements:
    count = s.count(old)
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
        content.addView(diagnosticsCard)
        content.addView(space(9))
'''
if s.count(ui_anchor) != 1:
    raise SystemExit("MainActivity UI anchor missing or ambiguous")
s = s.replace(ui_anchor, ui_replacement, 1)
method_anchor = '    private fun startScan() {\\n'
method = '''    private fun observeBackgroundWork() {
        WorkManager.getInstance(this).getWorkInfosForUniqueWorkLiveData("crypto_radar_15m")
            .observe(this) { infos ->
                if (!::backgroundDiagnostics.isInitialized) return@observe
                val info = infos?.firstOrNull()
                if (info == null) {
                    backgroundDiagnostics.text = "Задача не зарегистрирована. При включённом мониторинге она будет создана при открытии приложения."
                    return@observe
                }
                val state = when (info.state) {
                    WorkInfo.State.ENQUEUED -> "ОЖИДАЕТ ЗАПУСКА"
                    WorkInfo.State.RUNNING -> "СКАНИРОВАНИЕ ВЫПОЛНЯЕТСЯ"
                    WorkInfo.State.SUCCEEDED -> "ЗАВЕРШЕНО"
                    WorkInfo.State.FAILED -> "ОШИБКА"
                    WorkInfo.State.BLOCKED -> "ЗАБЛОКИРОВАНО"
                    WorkInfo.State.CANCELLED -> "ОТМЕНЕНО"
                }
                val lastPlan = if (info.periodStartTimeMillis > 0L)
                    java.text.DateFormat.getDateTimeInstance(java.text.DateFormat.SHORT, java.text.DateFormat.MEDIUM).format(java.util.Date(info.periodStartTimeMillis))
                else "ещё не запускалась"
                val detail = info.outputData.getString("summary")?.take(180)
                backgroundDiagnostics.text = "Состояние: $state\\nПланировщик: WorkManager · интервал 15 мин\\nПоследняя отметка цикла: $lastPlan\\nПовторы после сбоя: ${info.runAttemptCount}" +
                    if (detail.isNullOrBlank()) "\\nAndroid может задерживать запуск из-за Doze, экономии батареи или отсутствия сети." else "\\nРезультат: $detail"
            }
    }

'''
if s.count(method_anchor) != 1:
    raise SystemExit("MainActivity method anchor missing or ambiguous")
s = s.replace(method_anchor, method + method_anchor, 1)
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
print("Applied background diagnostics patch")
