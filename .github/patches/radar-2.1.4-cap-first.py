from pathlib import Path
import re

p = Path("CryptoRadarAndroid/app/src/main/java/com/cryptoradar/app/RadarScanner.kt")
s = p.read_text(encoding="utf-8")

pattern = re.compile(
    r'''(?P<indent>\s*)val selected = \(universe\.sortedByDescending \{ it\.turnover24h \}\.take\(35\) \+\s*
(?P=indent)    universe\.sortedByDescending \{ abs\(it\.priceChangePct\) \}\.take\(15\)\)\.distinctBy \{ it\.symbol \}\.take\(45\)\s*
(?P=indent)if \(selected\.isEmpty\(\)\) throw IllegalStateException\([^\n]*\)\s*
\s*
(?P=indent)val cg = CoinGeckoApi\(context\)\s*
(?P=indent)val caps = runCatching \{ cg\.marketCaps\(\) \}\.getOrElse \{ emptyMap\(\) \}\s*
(?P=indent)val capCoverage = cg\.coverageLabel\(\)\s*
(?P=indent)val capCandidates = selected\.mapNotNull \{ t ->\s*
(?P=indent)    val cap = caps\[t\.symbol\.removeSuffix\("USDT"\)\]\s*
(?P=indent)    if \(cap != null && cap in 30_000_000\.0\.\.1_000_000_000\.0\) t to cap else null\s*
(?P=indent)\}\s*''',
    re.MULTILINE
)

replacement = r'''\g<indent>val cg = CoinGeckoApi(context)
\g<indent>val caps = runCatching { cg.marketCaps() }.getOrElse { emptyMap() }
\g<indent>val capCoverage = cg.coverageLabel()

\g<indent>// Filter the complete Bybit universe by confirmed market cap BEFORE ranking.
\g<indent>// Otherwise large-cap tickers crowd eligible low/mid-cap instruments out of the shortlist.
\g<indent>val capUniverse = universe.mapNotNull { ticker ->
\g<indent>    val cap = caps[ticker.symbol.removeSuffix("USDT")]
\g<indent>    if (cap != null && cap in 30_000_000.0..1_000_000_000.0) ticker to cap else null
\g<indent>}
\g<indent>val selected = (capUniverse.sortedByDescending { it.first.turnover24h }.take(35) +
\g<indent>    capUniverse.sortedByDescending { abs(it.first.priceChangePct) }.take(15))
\g<indent>    .distinctBy { it.first.symbol }.take(45)
\g<indent>val capCandidates = selected
\g<indent>if (capCandidates.isEmpty()) throw IllegalStateException("Нет активных USDT perpetual с подтверждённой капитализацией в диапазоне 30 млн–1 млрд долларов и оборотом от 1 млн долларов")
'''

s2, n = pattern.subn(lambda m: replacement.replace(r"\g<indent>", m.group("indent")), s, count=1)
if n != 1:
    raise SystemExit(f"Could not replace candidate-selection block (matches={n})")

s2 = s2.replace(
    'append("Проверено подробно: ${capCandidates.size} из ${selected.size} выбранных кандидатов\\n")',
    'append("Подходят по cap: ${capUniverse.size} из ${universe.size}; глубоко проверено: ${capCandidates.size} (лимит 45)\\n")'
)
p.write_text(s2, encoding="utf-8")
print("Applied cap-first candidate selection")
