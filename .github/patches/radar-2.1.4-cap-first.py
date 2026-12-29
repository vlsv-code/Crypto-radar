from pathlib import Path

p = Path("CryptoRadarAndroid/app/src/main/java/com/cryptoradar/app/RadarScanner.kt")
s = p.read_text()
old = """            val selected = (universe.sortedByDescending { it.turnover24h }.take(35) +
                universe.sortedByDescending { abs(it.priceChangePct) }.take(15)).distinctBy { it.symbol }.take(45)
            if (selected.isEmpty()) throw IllegalStateException("Не найдено активных USDT perpetual с оборотом от \\$1 млн")

            val cg = CoinGeckoApi(context)
            val caps = runCatching { cg.marketCaps() }.getOrElse { emptyMap() }
            val capCoverage = cg.coverageLabel()
            val capCandidates = selected.mapNotNull { t ->
                val cap = caps[t.symbol.removeSuffix("USDT")]
                if (cap != null && cap in 30_000_000.0..1_000_000_000.0) t to cap else null
            }
"""
const replacement = """            val cg = CoinGeckoApi(context)
            val caps = runCatching { cg.marketCaps() }.getOrElse { emptyMap() }
            val capCoverage = cg.coverageLabel()

            // Apply the low/mid-cap universe filter BEFORE ranking the deep-scan shortlist.
            // Ranking the whole Bybit universe first caused eligible projects to be crowded
            // out by large-cap tickers, leaving only a handful of cap-valid candidates.
            val capUniverse = universe.mapNotNull { ticker ->
                val cap = caps[ticker.symbol.removeSuffix("USDT")]
                if (cap != null && cap in 30_000_000.0..1_000_000_000.0) ticker to cap else null
            }
            val selected = (capUniverse.sortedByDescending { it.first.turnover24h }.take(35) +
                capUniverse.sortedByDescending { abs(it.first.priceChangePct) }.take(15))
                .distinctBy { it.first.symbol }.take(45)
            val capCandidates = selected
            if (capCandidates.isEmpty()) throw IllegalStateException("Не найдено активных USDT perpetual с подтверждённой капитализацией \\$30 млн–\\$1 млрд и оборотом от \\$1 млн")
"""
if (!s.includes(old)) throw new Error("Scanner selection block not found");
s = s.replace(old, replacement);
const diagOld = '                append("Проверено подробно: ${capCandidates.size} из ${selected.size} выбранных кандидатов\\n")'
const diagNew = '                append("Подходят по cap: ${capUniverse.size} из ${universe.size}; глубоко проверено: ${capCandidates.size} (лимит 45)\\n")'
if (!s.includes(diagOld)) throw new Error("Scanner diagnostic line not found");
s = s.replace(diagOld, diagNew);
p.write_text(s);
print("Applied cap-first candidate selection");
