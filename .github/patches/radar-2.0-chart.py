from pathlib import Path
p = Path("CryptoRadarAndroid/app/src/main/java/com/cryptoradar/app/MainActivity.kt")
s = p.read_text()
a = s.index("private class CandlestickChartView(")
b = s.index("private class TrendChartView(", a)
new = r'''private class CandlestickChartView(
    context: android.content.Context,
    private val candles: List<Candle>,
    private val signal: SignalSummary
) : View(context) {
    private val d = resources.displayMetrics.density
    private val grid = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.rgb(45, 59, 78); strokeWidth = d }
    private val up = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.rgb(54, 211, 153); style = Paint.Style.FILL }
    private val down = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.rgb(255, 104, 119); style = Paint.Style.FILL }
    private val wickUp = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.rgb(54, 211, 153); strokeWidth = 1.4f*d }
    private val wickDown = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.rgb(255, 104, 119); strokeWidth = 1.4f*d }
    private val volumePaint = Paint(Paint.ANTI_ALIAS_FLAG)
    private val entryPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.rgb(67,190,220); strokeWidth = 1.5f*d; pathEffect = android.graphics.DashPathEffect(floatArrayOf(7f,4f),0f) }
    private val stopPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.rgb(255,104,119); strokeWidth = 1.5f*d; pathEffect = android.graphics.DashPathEffect(floatArrayOf(5f,4f),0f) }
    private val targetPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.rgb(54,211,153); strokeWidth = 1.2f*d; pathEffect = android.graphics.DashPathEffect(floatArrayOf(4f,4f),0f) }
    private val markerPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.rgb(67,190,220); style = Paint.Style.FILL }
    private val crosshairPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.rgb(210,220,235); strokeWidth = d; pathEffect = android.graphics.DashPathEffect(floatArrayOf(3f,4f),0f) }
    private val text = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.rgb(139,155,176); textSize = 9f*resources.displayMetrics.scaledDensity }
    private var zoom = 1f
    private var endIndex = candles.size
    private var selectedIndex: Int? = null
    private var downX = 0f
    private var lastX = 0f
    private var dragging = false
    private var scaling = false
    private val scaleDetector = android.view.ScaleGestureDetector(context, object : android.view.ScaleGestureDetector.SimpleOnScaleGestureListener() {
        override fun onScaleBegin(detector: android.view.ScaleGestureDetector): Boolean { scaling = true; dragging = false; return true }
        override fun onScale(detector: android.view.ScaleGestureDetector): Boolean {
            zoom = (zoom * detector.scaleFactor).coerceIn(1f,6f)
            endIndex = endIndex.coerceIn(1,candles.size)
            invalidate()
            return true
        }
        override fun onScaleEnd(detector: android.view.ScaleGestureDetector) { scaling = false }
    })

    init { isClickable = true; isFocusable = true }

    override fun onTouchEvent(event: android.view.MotionEvent): Boolean {
        scaleDetector.onTouchEvent(event)
        when (event.actionMasked) {
            android.view.MotionEvent.ACTION_DOWN -> { downX=event.x; lastX=event.x; dragging=false; return true }
            android.view.MotionEvent.ACTION_POINTER_DOWN -> { scaling=true; return true }
            android.view.MotionEvent.ACTION_MOVE -> {
                if (event.pointerCount==1 && !scaling) {
                    val dx=event.x-lastX
                    if (kotlin.math.abs(event.x-downX)>5f*d) dragging=true
                    if (dragging && width>0) {
                        val count=visibleCount()
                        val step=(width-16f*d).coerceAtLeast(1f)/count
                        val shift=(dx/step).toInt()
                        if (shift!=0) {
                            endIndex=(endIndex-shift).coerceIn(count,candles.size)
                            selectedIndex=null; lastX=event.x; invalidate()
                        }
                    }
                }
                return true
            }
            android.view.MotionEvent.ACTION_UP -> {
                if (!dragging && !scaling) { selectedIndex=indexAt(event.x); invalidate() }
                scaling=false; performClick(); return true
            }
            android.view.MotionEvent.ACTION_CANCEL -> { dragging=false; scaling=false; return true }
        }
        return true
    }

    override fun performClick(): Boolean { super.performClick(); return true }
    private fun visibleCount(): Int = (candles.size/zoom).toInt().coerceIn(12.coerceAtMost(candles.size),candles.size)
    private fun visibleStart(): Int = (endIndex-visibleCount()).coerceIn(0,(candles.size-visibleCount()).coerceAtLeast(0))
    private fun indexAt(x: Float): Int? {
        if (candles.isEmpty()) return null
        val left=8f*d; val right=width-8f*d; val count=visibleCount(); val step=(right-left)/count
        return (visibleStart()+((x-left)/step).toInt()).coerceIn(visibleStart(),(visibleStart()+count-1).coerceAtMost(candles.lastIndex))
    }

    override fun onDraw(canvas: Canvas) {
        super.onDraw(canvas)
        if (candles.isEmpty()) return
        val left=8f*d; val right=width-8f*d; val top=14f*d; val priceBottom=height*.70f
        val volumeTop=height*.77f; val volumeBottom=height-18f*d
        val count=visibleCount(); val start=visibleStart(); val end=(start+count).coerceAtMost(candles.size)
        val visible=candles.subList(start,end)
        repeat(4) { i -> val yy=top+(priceBottom-top)*i/3f; canvas.drawLine(left,yy,right,yy,grid) }
        val stopPrice=signal.stopLoss
        val targets=listOfNotNull(signal.takeProfit1,signal.takeProfit2,signal.takeProfit3)
        val levels=listOfNotNull(signal.price.takeIf { it>0.0 },stopPrice)+targets
        val minPrice=minOf(visible.minOf { it.low },levels.minOrNull()?:Double.MAX_VALUE)
        val maxPrice=maxOf(visible.maxOf { it.high },levels.maxOrNull()?:0.0)
        val range=(maxPrice-minPrice).takeIf { it>0.0 }?:(minPrice*.01).coerceAtLeast(1e-8)
        val maxVol=visible.maxOf { it.turnover }.coerceAtLeast(1.0)
        val step=(right-left)/count; val bodyWidth=(step*.62f).coerceAtLeast(2f*d)
        fun y(price: Double)=priceBottom-((price-minPrice)/range).toFloat()*(priceBottom-top)
        visible.forEachIndexed { i,c ->
            val x=left+step*(i+.5f); val rising=c.close>=c.open
            canvas.drawLine(x,y(c.high),x,y(c.low),if(rising) wickUp else wickDown)
            val yo=y(c.open); val yc=y(c.close); val rt=minOf(yo,yc); val rb=maxOf(yo,yc).coerceAtLeast(rt+1.5f*d)
            canvas.drawRect(x-bodyWidth/2,rt,x+bodyWidth/2,rb,if(rising) up else down)
            volumePaint.color=if(rising) Color.argb(150,54,211,153) else Color.argb(150,255,104,119)
            val vh=((c.turnover/maxVol).toFloat()*(volumeBottom-volumeTop)).coerceAtLeast(1f*d)
            canvas.drawRect(x-bodyWidth/2,volumeBottom-vh,x+bodyWidth/2,volumeBottom,volumePaint)
        }
        fun drawLevel(price: Double,caption: String,paint: Paint) {
            val yy=y(price)
            if(yy in top..priceBottom) {
                canvas.drawLine(left,yy,right,yy,paint)
                canvas.drawText("$caption \${String.format(java.util.Locale.US,"%.6g",price)}",left+3f*d,(yy-3f*d).coerceAtLeast(top+9f*d),text)
            }
        }
        if(signal.price>0.0) drawLevel(signal.price,"ENTRY",entryPaint)
        if(stopPrice!=null) drawLevel(stopPrice,"SL",stopPaint)
        targets.forEachIndexed { i,price -> drawLevel(price,"TP\${i+1}",targetPaint) }
        val signalIndex=candles.indices.minByOrNull { kotlin.math.abs(candles[it].startMs-signal.createdMs) }
        if(signalIndex!=null && signalIndex in start until end) {
            val local=signalIndex-start; val c=candles[signalIndex]; val x=left+step*(local+.5f)
            val markerY=y(if(signal.side=="SHORT") c.high else c.low)
            val marker=Path().apply {
                if(signal.side=="SHORT") { moveTo(x,markerY); lineTo(x-5f*d,markerY+8f*d); lineTo(x+5f*d,markerY+8f*d) }
                else { moveTo(x,markerY); lineTo(x-5f*d,markerY-8f*d); lineTo(x+5f*d,markerY-8f*d) }
                close()
            }
            canvas.drawPath(marker,markerPaint)
            canvas.drawText(signal.side,(x+4f*d).coerceAtMost(right-35f*d),(markerY-4f*d).coerceAtLeast(top+10f*d),text)
        }
        val selected=selectedIndex?.takeIf { it in start until end }
        if(selected!=null) {
            val local=selected-start; val c=candles[selected]; val x=left+step*(local+.5f)
            canvas.drawLine(x,top,x,volumeBottom,crosshairPaint)
            canvas.drawText("O \${fmtPrice(c.open)}  H \${fmtPrice(c.high)}  L \${fmtPrice(c.low)}  C \${fmtPrice(c.close)}",left,10f*d,text)
        } else canvas.drawText(String.format(java.util.Locale.US,"%.6g",maxPrice),left,10f*d,text)
        canvas.drawText(String.format(java.util.Locale.US,"%.6g",minPrice),left,priceBottom+11f*d,text)
        canvas.drawText("ОБОРОТ",left,volumeTop-3f*d,text)
        canvas.drawText("\${visible.size}/\${candles.size} свечей · pinch/drag",right-115f*d,height-3f*d,text)
    }
    private fun fmtPrice(value: Double)=String.format(java.util.Locale.US,"%.6g",value)
}

'''
new = new.replace(r"\${", "${")
s = s[:a] + new + s[b:]
p.write_text(s)
print("Interactive chart patch applied.")


# Make the chart own touch gestures inside the surrounding ScrollView.
s = p.read_text()
touch_pairs = [
('''    private var scaling = false
    private val scaleDetector''','''    private var scaling = false
    private var longPressTriggered = false
    private val longPressAction = Runnable { selectedIndex = indexAt(downX); longPressTriggered = true; invalidate() }
    private val scaleDetector'''),
('''            android.view.MotionEvent.ACTION_DOWN -> { downX=event.x; lastX=event.x; dragging=false; return true }
            android.view.MotionEvent.ACTION_POINTER_DOWN -> { scaling=true; return true }''','''            android.view.MotionEvent.ACTION_DOWN -> {
                parent?.requestDisallowInterceptTouchEvent(true)
                downX=event.x; lastX=event.x; dragging=false; longPressTriggered=false
                postDelayed(longPressAction, android.view.ViewConfiguration.getLongPressTimeout().toLong())
                return true
            }
            android.view.MotionEvent.ACTION_POINTER_DOWN -> {
                removeCallbacks(longPressAction)
                scaling=true; dragging=false
                parent?.requestDisallowInterceptTouchEvent(true)
                return true
            }'''),
('''                    if (kotlin.math.abs(event.x-downX)>5f*d) dragging=true''','''                    if (kotlin.math.abs(event.x-downX)>5f*d) { dragging=true; removeCallbacks(longPressAction) }'''),
('''            android.view.MotionEvent.ACTION_UP -> {
                if (!dragging && !scaling) { selectedIndex=indexAt(event.x); invalidate() }
                scaling=false; performClick(); return true
            }
            android.view.MotionEvent.ACTION_CANCEL -> { dragging=false; scaling=false; return true }''','''            android.view.MotionEvent.ACTION_UP -> {
                removeCallbacks(longPressAction)
                if (!dragging && !scaling && !longPressTriggered) { selectedIndex=indexAt(event.x); invalidate() }
                dragging=false; scaling=false
                parent?.requestDisallowInterceptTouchEvent(false)
                performClick(); return true
            }
            android.view.MotionEvent.ACTION_CANCEL -> {
                removeCallbacks(longPressAction); dragging=false; scaling=false
                parent?.requestDisallowInterceptTouchEvent(false); return true
            }'''),
('''    override fun performClick(): Boolean { super.performClick(); return true }''','''    override fun performClick(): Boolean { super.performClick(); return true }
    override fun onDetachedFromWindow() { removeCallbacks(longPressAction); super.onDetachedFromWindow() }'''),
('''            canvas.drawText("O ${fmtPrice(c.open)}  H ${fmtPrice(c.high)}  L ${fmtPrice(c.low)}  C ${fmtPrice(c.close)}",left,10f*d,text)''','''            canvas.drawText("${java.text.SimpleDateFormat("dd.MM HH:mm", java.util.Locale.getDefault()).format(java.util.Date(c.startMs))}  O ${fmtPrice(c.open)}  H ${fmtPrice(c.high)}  L ${fmtPrice(c.low)}  C ${fmtPrice(c.close)}",left,10f*d,text)'''),
('''        } else canvas.drawText(String.format(java.util.Locale.US,"%.6g",maxPrice),left,10f*d,text)''','''        } else canvas.drawText("Коснись свечи или удерживай палец · ${String.format(java.util.Locale.US,"%.6g",maxPrice)}",left,10f*d,text)''')
]
for old, new in touch_pairs:
    if old not in s: raise SystemExit("chart interaction anchor missing: " + old[:70])
    s=s.replace(old,new,1)
p.write_text(s)
