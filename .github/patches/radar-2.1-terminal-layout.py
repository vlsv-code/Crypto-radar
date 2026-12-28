from pathlib import Path
base = Path('CryptoRadarAndroid') if Path('CryptoRadarAndroid').exists() else Path('.')
p = base / 'app/src/main/java/com/cryptoradar/app/MainActivity.kt'
s = p.read_text()
start = s.index('    private fun buildUi() {')
end = s.index('\n    private fun buildSignalFilters()', start)
ui = s[start:end]
old = '''        val scroll = ScrollView(this).apply { setBackgroundColor(bg); clipToPadding = false; isFillViewport = true }
        val content = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(20), dp(18), dp(20), dp(30))
        }
'''
new = '''        val root = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setBackgroundColor(bg) }
        val analysisScroll = ScrollView(this).apply { setBackgroundColor(bg); clipToPadding = false; isFillViewport = true }
        val developerScroll = ScrollView(this).apply { setBackgroundColor(bg); clipToPadding = false; isFillViewport = true; visibility = View.GONE }
        val analysisContent = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(dp(16), dp(14), dp(16), dp(28)) }
        val developerContent = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(dp(16), dp(14), dp(16), dp(28)) }
        analysisScroll.addView(analysisContent)
        developerScroll.addView(developerContent)
        var content = analysisContent
        val pageHost = android.widget.FrameLayout(this)
        pageHost.addView(analysisScroll, android.widget.FrameLayout.LayoutParams(-1, -1))
        pageHost.addView(developerScroll, android.widget.FrameLayout.LayoutParams(-1, -1))
        val tabs = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; setPadding(dp(12), dp(8), dp(12), dp(8)); background = shape(panel, 0) }
        val analysisTab = Button(this).apply { text = "АНАЛИЗ"; isAllCaps = false; textSize = 12f; typeface = Typeface.DEFAULT_BOLD; setTextColor(bg); background = shape(cyan, 12); setPadding(dp(8), 0, dp(8), 0) }
        val developerTab = Button(this).apply { text = "РАЗРАБОТКА"; isAllCaps = false; textSize = 12f; typeface = Typeface.DEFAULT_BOLD; setTextColor(muted); background = shape(panel2, 12); setPadding(dp(8), 0, dp(8), 0) }
        fun selectPage(developer: Boolean) {
            analysisScroll.visibility = if (developer) View.GONE else View.VISIBLE
            developerScroll.visibility = if (developer) View.VISIBLE else View.GONE
            analysisTab.background = shape(if (developer) panel2 else cyan, 12)
            analysisTab.setTextColor(if (developer) muted else bg)
            developerTab.background = shape(if (developer) cyan else panel2, 12)
            developerTab.setTextColor(if (developer) bg else muted)
        }
        analysisTab.setOnClickListener { selectPage(false) }
        developerTab.setOnClickListener { selectPage(true) }
        tabs.addView(analysisTab, LinearLayout.LayoutParams(0, dp(42), 1f).apply { rightMargin = dp(5) })
        tabs.addView(developerTab, LinearLayout.LayoutParams(0, dp(42), 1f).apply { leftMargin = dp(5) })
'''
if ui.count(old) != 1: raise SystemExit('initial UI root anchor mismatch')
ui = ui.replace(old, new, 1)
ui = ui.replace('        content.addView(top)\n', '        root.addView(top.apply { setPadding(dp(16), dp(16), dp(16), dp(10)) })\n        root.addView(tabs)\n', 1)
qstart = ui.find('        val quickNav = LinearLayout(this)')
qend = ui.find('        content.addView(space(18))', qstart)
if qstart < 0 or qend < 0: raise SystemExit('quick navigation block not found')
ui = ui[:qstart] + ui[qend:]
anchor = '        content.addView(section("ОБЗОР РЫНКА", "01  /  LIVE"))'
if ui.count(anchor) != 1: raise SystemExit('market title anchor mismatch')
ui = ui.replace(anchor, '        content.addView(section("РЫНОЧНЫЙ ОБЗОР", "TRADING DESK"))\n' + anchor, 1)
anchor = '        val diagnosticsCard = card().apply { setPadding(dp(14), dp(12), dp(14), dp(12)) }'
if ui.count(anchor) != 1: raise SystemExit('developer page start anchor mismatch')
ui = ui.replace(anchor, '        content = developerContent\n        content.addView(section("СИСТЕМА И ДИАГНОСТИКА", "DEVELOPER CONSOLE"))\n' + anchor, 1)
anchor = '        val kpiRow = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }'
if ui.count(anchor) != 1: raise SystemExit('KPI anchor mismatch')
ui = ui.replace(anchor, '        content = analysisContent\n' + anchor, 1)
anchor = '        val scan = actionButton("ЗАПУСТИТЬ СКАНИРОВАНИЕ", cyan, bg) { startScan() }'
if ui.count(anchor) != 1: raise SystemExit('scan control anchor mismatch')
ui = ui.replace(anchor, '        content = developerContent\n' + anchor, 1)
anchor = '        content.addView(section("ИЗБРАННЫЕ ТИКЕРЫ", "WATCHLIST"))'
if ui.count(anchor) != 1: raise SystemExit('analysis content anchor mismatch')
ui = ui.replace(anchor, '        content = analysisContent\n        content.addView(section("ТОРГОВЫЕ ИДЕИ", "WATCHLIST + SIGNALS"))\n' + anchor, 1)
anchor = '        content.addView(section("БАЗА НАБЛЮДЕНИЙ", "05  /  DATA"))'
if ui.count(anchor) != 1: raise SystemExit('database section anchor mismatch')
ui = ui.replace(anchor, '        content = developerContent\n' + anchor, 1)
old = '''        scroll.addView(content)
        setContentView(scroll)
'''
new = '''        val footer = label("CRYPTO RADAR  ·  BYBIT PUBLIC DATA  ·  НЕ ИСПОЛНЯЕТ СДЕЛКИ", 8f, muted, true).apply {
            gravity = Gravity.CENTER
            setPadding(dp(8), dp(9), dp(8), dp(9))
            background = shape(panel, 0)
        }
        root.addView(pageHost, LinearLayout.LayoutParams(-1, 0, 1f))
        root.addView(footer, LinearLayout.LayoutParams(-1, -2))
        setContentView(root)
'''
if ui.count(old) != 1: raise SystemExit('page host ending anchor mismatch')
ui = ui.replace(old, new, 1)
s = s[:start] + ui + s[end:]
p.write_text(s)
print('Applied two-page terminal navigation: Analysis / Developer')
