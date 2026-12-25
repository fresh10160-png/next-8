// SPDX-License-Identifier: MPL-2.0
package hr.juso.next8

import android.content.res.Resources
import android.graphics.*
import kotlin.math.*

/** The knobs and the dial, modelled and rendered beforehand (android/render); everything flat is drawn here. */
class Skin(r: Resources) {
    private val o = BitmapFactory.Options().apply { inScaled = false }; private val rs = r; private fun b(id: Int) = BitmapFactory.decodeResource(rs, id, o).also { it.setHasMipMap(true) }
    val knob = b(R.drawable.r_knob); val ptr = b(R.drawable.r_ptr); val dial = b(R.drawable.r_dial); val dimple = b(R.drawable.r_dimple); val glow = b(R.drawable.r_glow);
}
object C { const val INK = 0xFF17181A.toInt(); const val SIL = 0xFFC3C6C8.toInt(); const val WHITE = 0xFFF2F4F5.toInt(); const val RED = 0xFFFF3222.toInt(); const val OFF = 0xFF3A1110.toInt(); const val GLASS = 0xFF1B0B0B.toInt(); const val DARK = 0xFF6A2723.toInt(); const val DIM = 0xFFD6B9B6.toInt(); const val HOT = 0xFFFFB4A4.toInt(); const val SEL = 0xFFC2170F.toInt(); const val LOW = 0xFF9A6862.toInt()
    fun dim(c: Int) = Color.rgb((Color.red(c) * .84f).toInt(), (Color.green(c) * .84f).toInt(), (Color.blue(c) * .84f).toInt()) }

/** Units: 1/540 of the screen's height, as the panel is laid out. */
class Draw(private val f5: Typeface, private val f6: Typeface, private val f7: Typeface, private val f8: Typeface, private val sk: Skin) {
    val p = Paint(Paint.ANTI_ALIAS_FLAG or Paint.FILTER_BITMAP_FLAG); private val tp = Paint(Paint.ANTI_ALIAS_FLAG or Paint.SUBPIXEL_TEXT_FLAG); private val bp = Paint(Paint.FILTER_BITMAP_FLAG); private val r = RectF(); val path = Path(); private val sr = Rect(); private val dr = RectF(); private val m = Matrix()
    lateinit var c: Canvas; var px = 2f
    fun alpha(col: Int, a: Float) = (col and 0xFFFFFF) or ((a.coerceIn(0f, 1f) * 255).toInt() shl 24)
    fun rect(x: Float, y: Float, w: Float, h: Float, col: Int, round: Float = 0f) { p.style = Paint.Style.FILL; p.shader = null; p.color = col; if (round > 0) { r.set(x, y, x + w, y + h); c.drawRoundRect(r, round, round, p) } else c.drawRect(x, y, x + w, y + h, p) }
    fun frame(x: Float, y: Float, w: Float, h: Float, col: Int, t: Float, round: Float = 0f) { p.style = Paint.Style.STROKE; p.strokeWidth = t; p.shader = null; p.color = col; r.set(x, y, x + w, y + h); c.drawRoundRect(r, round, round, p) }
    fun line(x: Float, y: Float, x2: Float, y2: Float, col: Int, t: Float) { p.style = Paint.Style.STROKE; p.strokeCap = Paint.Cap.ROUND; p.strokeWidth = t; p.shader = null; p.color = col; c.drawLine(x, y, x2, y2, p) }
    fun fill(col: Int) { p.style = Paint.Style.FILL; p.shader = null; p.color = col; c.drawPath(path, p) }
    private fun face(w: Int) = when (w) { 5 -> f5; 6 -> f6; 8 -> f8; else -> f7 }
    fun width(s: String, size: Float, w: Int = 7, sp: Float = 0f): Float { tp.textSize = size; tp.typeface = face(w); tp.textScaleX = 1f; tp.letterSpacing = sp; return tp.measureText(s) }
    /** al: 0 left, 1 middle, 2 right; y the capitals' middle; squeezed to fit max; w the weight in hundreds */
    fun text(s: String, x: Float, y: Float, size: Float, col: Int, al: Int = 1, w: Int = 7, max: Float = 0f, sp: Float = 0f): Float { var q = width(s, size, w, sp); tp.color = col; if (max > 0 && q > max) { tp.textScaleX = max / q; q = max }; val x0 = if (al == 0) x else if (al == 1) x - q / 2 else x - q; c.drawText(s, x0 + (if (al == 1) size * sp / 2 else 0f), y + size * CAP, tp); return x0 + q }
    private fun put(b: Bitmap, a: Int, e: Int, f: Int, g: Int, x: Float, y: Float, x2: Float, y2: Float) { if (x2 - x < .01f || y2 - y < .01f) return; sr.set(a, e, f, g); dr.set(x, y, x2, y2); c.drawBitmap(b, sr, dr, bp) }
    fun all(b: Bitmap, x: Float, y: Float, w: Float, h: Float, al: Int = 255) { bp.alpha = al; put(b, 0, 0, b.width, b.height, x, y, x + w, y + h); bp.alpha = 255 }
    /** the body: plain silver, lighter above */
    /** the sign of the HALFBOX series, a box with one half filled: s high, from x on */
    fun series(x: Float, y: Float, s: Float) { rect(x, y - s / 2, s * .46f, s, C.INK); val t = s * .13f; frame(x + s * .58f + t / 2, y - s / 2 + t / 2, s * .42f - t, s - t, C.INK, t) }
    fun plate(W: Float) { p.style = Paint.Style.FILL; p.color = -1; p.shader = LinearGradient(0f, 0f, 0f, 540f, 0xFFD3D6D8.toInt(), 0xFFB2B6B9.toInt(), Shader.TileMode.CLAMP); c.drawRect(0f, 0f, W, 540f, p); p.shader = null }
    fun knob(cx: Float, cy: Float, rad: Float, v: Float, mid: Boolean) { val s = rad / 1.62f * 5.2f; all(sk.knob, cx - s / 2, cy - s / 2, s, s); c.save(); c.rotate(-135f + 270f * v, cx, cy); all(sk.ptr, cx - s / 2, cy - s / 2, s, s); c.restore() }
    fun ticks(cx: Float, cy: Float, rad: Float, mid: Boolean) { for (i in 0..10) { val a = Math.toRadians(135.0 + 27.0 * i); val q = cos(a).toFloat(); val s = sin(a).toFloat(); val o = rad * 1.30f; p.style = Paint.Style.STROKE; p.strokeCap = Paint.Cap.BUTT; p.shader = null; p.strokeWidth = 1.8f; p.color = C.INK; c.drawLine(cx + q * rad * 1.17f, cy + s * rad * 1.15f, cx + q * o, cy + s * o, p) }
        if (mid) { path.rewind(); path.moveTo(cx, cy - rad * 1.16f); path.lineTo(cx - 3f, cy - rad * 1.16f - 5f); path.lineTo(cx + 3f, cy - rad * 1.16f - 5f); path.close(); fill(C.INK) } }
    fun dial(cx: Float, cy: Float, rad: Float, turn: Float) { val s = rad / 4.35f * 12.4f; all(sk.dial, cx - s / 2, cy - s / 2, s, s); val q = rad / 4.35f * 3.4f; val x = cx + sin(turn) * rad * .56f; val y = cy - cos(turn) * rad * .56f; all(sk.dimple, x - q / 2, y - q / 2, q, q) }
    /** a lamp's window: w x h, lit with its light round it */
    fun lamp(cx: Float, cy: Float, w: Float, h: Float, on: Boolean, off: Int = C.DARK) { if (on) all(sk.glow, cx - w * .5f - 13, cy - h * .5f - 12, w + 26, h + 24, 235); rect(cx - w / 2, cy - h / 2, w, h, if (on) C.RED else off, 2f) }
    fun round(cx: Float, cy: Float, rad: Float, on: Boolean, off: Int = C.DARK) { if (on) all(sk.glow, cx - rad - 10, cy - rad - 10, 2 * rad + 20, 2 * rad + 20, 235); p.style = Paint.Style.FILL; p.shader = null; p.color = if (on) C.RED else off; c.drawCircle(cx, cy, rad, p) }
    private fun shade(x: Float, y: Float, w: Float, h: Float, rad: Float, a: Int) { for (i in 0..3) rect(x - i, y + 3 - i, w + 2 * i, h + 2 * i, (a / (3 + 2 * i)) shl 24, rad + i) }
    /** a key: kind 0 grey, 1 black, 2 light, 3 grey and chosen; lit < 0 no lamp, else 0 or 1; a sign on it, or none */
    fun key(x: Float, y: Float, w: Float, h: Float, kind: Int, down: Boolean, lit: Int, sign: String = "", size: Float = 15f) { val dy = if (down) 1.5f else 0f; if (!down) shade(x, y, w, h, 5f, 110)
        val face = intArrayOf(0xFF7D8387.toInt(), 0xFF25272A.toInt(), 0xFFD9DCDE.toInt(), 0xFF4D5256.toInt())[kind]; val hi = intArrayOf(0xFFA5ABAF.toInt(), 0xFF44484B.toInt(), -1, 0xFFA5ABAF.toInt())[kind]
        rect(x, y + dy, w, h, 0xFF111213.toInt(), 5f); rect(x + 2, y + dy + 2, w - 4, h - 4, if (down) C.dim(face) else hi, 3.2f); if (!down) { path.rewind(); r.set(x + 2, y + 4, x + w - 2, y + h - 2); path.addRoundRect(r, floatArrayOf(2f, 2f, 2f, 2f, 3.2f, 3.2f, 3.2f, 3.2f), Path.Direction.CW); fill(face) }
        val ink = if (kind == 2) C.INK else -1; if (lit >= 0) lamp(x + w / 2, y + dy + h / 2 + .5f, 20f, 5f, lit > 0) else if (sign.isNotEmpty()) sign(sign, x + w / 2, y + dy + h / 2 + .5f, size, ink, w - 8) }
    private fun sign(s: String, x: Float, y: Float, z: Float, col: Int, max: Float) { val k = z * .5f; path.rewind()
        when (s) { "<" -> { path.moveTo(x - k * .8f, y); path.lineTo(x + k * .8f, y - k); path.lineTo(x + k * .8f, y + k) }; ">" -> { path.moveTo(x + k * .8f, y); path.lineTo(x - k * .8f, y - k); path.lineTo(x - k * .8f, y + k) }
            "<<" -> { for (o in floatArrayOf(-k * .85f, k * .85f)) { path.moveTo(x + o - k * .8f, y); path.lineTo(x + o + k * .8f, y - k); path.lineTo(x + o + k * .8f, y + k); path.close() } }; ">>" -> { for (o in floatArrayOf(-k * .85f, k * .85f)) { path.moveTo(x + o + k * .8f, y); path.lineTo(x + o - k * .8f, y - k); path.lineTo(x + o - k * .8f, y + k); path.close() } }
            "[]" -> { path.addRect(x - k * .75f, y - k * .75f, x + k * .75f, y + k * .75f, Path.Direction.CW) }
            else -> { text(s, x, y, z, col, max = max); return } }; path.close(); fill(col) }
    /** one of the sixteen: white, or black and longer */
    fun pad(x: Float, y: Float, w: Float, h: Float, black: Boolean, down: Boolean, on: Boolean, label: String) { val dy = if (down) 1.5f else 0f; if (!down) shade(x, y, w, h, 7f, 125)
        fun shape(a: Float, b: Float, e: Float, f: Float, t: Float, q: Float, col: Int) { path.rewind(); r.set(a, b, e, f); path.addRoundRect(r, floatArrayOf(t, t, t, t, q, q, q, q), Path.Direction.CW); fill(col) }
        val face = if (black) 0xFF26282B.toInt() else 0xFFE9EBEC.toInt(); shape(x, y + dy, x + w, y + dy + h, 4f, 8f, 0xFF111213.toInt()); shape(x + 2, y + dy + 2, x + w - 2, y + dy + h - 2, 2.4f, 6f, if (black) 0xFF131416.toInt() else 0xFFB9BDC0.toInt())
        shape(x + 2, y + dy + 2, x + w - 2, y + dy + h - (if (down) 5 else 9), 2.4f, 4f, if (down) C.dim(face) else if (black) 0xFF4A4E52.toInt() else -1); if (!down) shape(x + 2, y + 5, x + w - 2, y + h - 9, 1.5f, 4f, face)
        lamp(x + w / 2, y + dy + 14f, 24f, 6f, on, if (black) 0xFF5A2420.toInt() else 0xFF8B5B56.toInt())
        if (label.isNotEmpty()) { val l = label.split('\n'); l.forEachIndexed { i, s -> text(s, x + w / 2, y + dy + h - 22f - (l.size - 1 - i) * 13f, 11.5f, if (black) 0xFFECEEEF.toInt() else C.INK, max = w - 6) } } }
    /** the display's glass */
    fun glass(x: Float, y: Float, w: Float, h: Float) { rect(x, y, w, h, C.INK, 6f); rect(x + 3, y + 3, w - 6, h - 6, C.GLASS, 3f) }
    fun arrow(x: Float, y: Float, k: Float, on: Boolean) { path.rewind(); path.moveTo(x - k * .82f, y - k); path.lineTo(x + k * .82f, y); path.lineTo(x - k * .82f, y + k); path.close(); fill(if (on) C.RED else 0xFF8C1F18.toInt()) }
    /** three letters of seven bars; k: a bar's box is 36 x 64 of these */
    fun seg(s: String, x: Float, y: Float, k: Float, gap: Float, on: Int = C.RED) { for (i in s.indices) { val q = SEG[s[i].uppercaseChar()] ?: 0; val v = if (s[i] == 'C' || s[i] == 'c') 57 else q
        for (j in 0..6) { path.rewind(); val b = BAR[j]; for (n in b.indices step 2) { val bx = x + i * gap + (b[n] + (32 - b[n + 1]) * .0875f) * k; val by = y + b[n + 1] * k; if (n == 0) path.moveTo(bx, by) else path.lineTo(bx, by) }; path.close(); fill(if (v shr j and 1 != 0) on else C.OFF) } } }
    companion object { const val CAP = .352f; val BAR = arrayOf(floatArrayOf(5f, 2f, 29f, 2f, 25f, 7f, 9f, 7f), floatArrayOf(31f, 4f, 31f, 28f, 28f, 31f, 26f, 27f, 26f, 9f), floatArrayOf(31f, 36f, 31f, 60f, 26f, 55f, 26f, 37f, 28f, 33f), floatArrayOf(5f, 62f, 29f, 62f, 25f, 57f, 9f, 57f), floatArrayOf(3f, 36f, 6f, 33f, 8f, 37f, 8f, 55f, 3f, 60f), floatArrayOf(3f, 4f, 8f, 9f, 8f, 27f, 6f, 31f, 3f, 28f), floatArrayOf(7f, 32f, 10f, 29.5f, 24f, 29.5f, 27f, 32f, 24f, 34.5f, 10f, 34.5f))
        val SEG = HashMap<Char, Int>().apply { "0123456789".forEachIndexed { i, ch -> put(ch, intArrayOf(63, 6, 91, 79, 102, 109, 125, 7, 127, 111)[i]) }; ('A'..'Z').forEachIndexed { i, ch -> put(ch, intArrayOf(119, 124, 57, 94, 121, 113, 61, 118, 6, 14, 118, 56, 84, 84, 92, 115, 103, 80, 109, 120, 62, 28, 62, 118, 110, 91)[i]) }; put('-', 64) } }
}
