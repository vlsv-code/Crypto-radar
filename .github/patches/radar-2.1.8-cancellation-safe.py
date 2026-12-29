from pathlib import Path

root = Path("CryptoRadarAndroid/app/src/main/java/com/cryptoradar/app")
dollar = chr(36)

worker = root / "ScanWorker.kt"
s = worker.read_text(encoding="utf-8")
s = s.replace(
    'diag.edit().putLong("periodic_started_ms", startedAt).putString("periodic_status", "RUNNING").apply()',
    'diag.edit().putLong("periodic_started_ms", startedAt).putLong("periodic_finished_ms", 0L).putString("periodic_status", "RUNNING").putString("periodic_summary", "Сканирование выполняется").apply()'
)
start = s.index('        } catch (t: Throwable) {')
end = s.index('\n        }\n    }\n}', start) + len('\n        }')
catch_block = '''        } catch (t: Throwable) {
            if (t is kotlinx.coroutines.CancellationException) {
                Log.i("CryptoRadarWorker", "$workKind scan cancelled by WorkManager; id=$id")
                db.saveRun("CANCELLED", "$workKind: задача остановлена системой; следующий запуск будет по расписанию.")
                if (workKind == "PERIODIC") diag.edit()
                    .putLong("periodic_finished_ms", System.currentTimeMillis())
                    .putString("periodic_status", "CANCELLED")
                    .putString("periodic_summary", "Задача остановлена Android/WorkManager; повторный запуск будет по расписанию.").apply()
                throw t
            }
            Log.e("CryptoRadarWorker", "$workKind scan crashed", t)
            db.saveRun("ERROR", "$workKind worker exception: @{t.javaClass.simpleName}: @{t.message ?: "без описания"}")
            if (workKind == "PERIODIC") diag.edit()
                .putLong("periodic_finished_ms", System.currentTimeMillis())
                .putString("periodic_status", "ERROR")
                .putString("periodic_summary", "@{t.javaClass.simpleName}: @{t.message ?: "без описания"}").apply()
            Result.retry()
        }'''.replace("@", dollar)
s = s[:start] + catch_block + s[end:]
worker.write_text(s, encoding="utf-8")

scanner = root / "RadarScanner.kt"
s = scanner.read_text(encoding="utf-8")
if "import kotlinx.coroutines.CancellationException" not in s:
    s = s.replace("import kotlinx.coroutines.Dispatchers", "import kotlinx.coroutines.CancellationException\nimport kotlinx.coroutines.Dispatchers")
if "import kotlinx.coroutines.currentCoroutineContext" not in s:
    s = s.replace("import kotlinx.coroutines.delay", "import kotlinx.coroutines.delay\nimport kotlinx.coroutines.currentCoroutineContext\nimport kotlinx.coroutines.ensureActive")
s = s.replace(
    '            for ((ticker, cap) in capCandidates) {\n                try {',
    '            for ((ticker, cap) in capCandidates) {\n                currentCoroutineContext().ensureActive()\n                try {'
)
s = s.replace(
    '                } catch (_: Exception) { noHistory++ }',
    '                } catch (e: CancellationException) { throw e } catch (_: Exception) { noHistory++ }'
)
s = s.replace(
    '        } catch (e: Exception) {\n            val msg = "Ошибка сканирования:',
    '        } catch (e: CancellationException) {\n            throw e\n        } catch (e: Exception) {\n            val msg = "Ошибка сканирования:'
)
scanner.write_text(s, encoding="utf-8")

cg = root / "CoinGeckoApi.kt"
s = cg.read_text(encoding="utf-8")
s = s.replace("import java.net.URL", "import java.net.URL\nimport kotlinx.coroutines.CancellationException\nimport kotlinx.coroutines.delay")
s = s.replace("    private fun fetchPage(page: Int): String {", "    private suspend fun fetchPage(page: Int): String {")
s = s.replace("    fun marketCaps(): Map<String, Double> {", "    suspend fun marketCaps(): Map<String, Double> {")
s = s.replace("if (attempt < 3) Thread.sleep(waitMs)", "if (attempt < 3) delay(waitMs)")
s = s.replace(
    '''            } catch (e: Exception) {
                lastError = e.javaClass.simpleName + ": " + (e.message ?: "network error")
                if (attempt < 3) Thread.sleep(1200L shl attempt)''',
    '''            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                lastError = e.javaClass.simpleName + ": " + (e.message ?: "network error")
                if (attempt < 3) delay(1200L shl attempt)'''
)
old_page = '''                } catch (e: Exception) {
                    pageErrors.add("p$page: ''' + dollar + '''{e.message}")
                    cached
                }'''
new_page = '''                } catch (e: CancellationException) {
                    throw e
                } catch (e: Exception) {
                    pageErrors.add("p$page: ''' + dollar + '''{e.message}")
                    cached
                }'''
s = s.replace(old_page, new_page)
s = s.replace("if (page < 7) Thread.sleep(1800)", "if (page < 7) delay(1800)")
if "Thread.sleep" in s:
    raise SystemExit("CoinGecko still contains blocking Thread.sleep")
cg.write_text(s, encoding="utf-8")
print("Applied cancellation-safe worker, scanner, and CoinGecko backoff")
