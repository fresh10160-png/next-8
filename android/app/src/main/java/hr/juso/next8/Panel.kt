// SPDX-License-Identifier: MPL-2.0
package hr.juso.next8

import android.annotation.SuppressLint
import android.content.Context
import android.graphics.*
import android.os.SystemClock
import android.view.*
import kotlin.math.*

interface Host { fun kept(): List<String>; fun keep(); fun fetch(name: String): ByteArray?; fun forget(name: String); fun importFile(); fun exportFile(); fun rename(); fun monitor(on: Boolean); fun record(on: Boolean); fun buzz(); fun install(); fun pickFirmware(); fun bundled(): String; fun busy(): Boolean; fun silent(): Boolean; fun first(): Boolean = false }

/** The front, on glass: the FM-1 holds its state, this draws it and says what is touched. 540 units high, its width as the screen allows. */
class Panel(ctx: Context, private val link: Link, private val host: Host) : View(ctx) {
    private val d = Draw(resources.getFont(R.font.p500), resources.getFont(R.font.p600), resources.getFont(R.font.p700), resources.getFont(R.font.p800), Skin(resources)); private var u = 2f; private var W = 1200f; private var k = 1f; private var face: Bitmap? = null
    @Volatile var usbIn = false; @Volatile var monitoring = false; @Volatile var recording = false; @Volatile var recSecs = 0; @Volatile var level = 0f; val scope = FloatArray(256); @Volatile var soundNote = ""; @Volatile var fwRun = false; @Volatile var fwPct = 0; @Volatile var fwName = ""; private var fwLine = ""; private var fwBad = false
    enum class Page { NONE, PATTERNS, TONES, NOTES, PHONE, GUIDE, KEYS }
    var page = Page.NONE; private var tab = 0; private var tcat = -1; private var popKey = -1; private var shelf = listOf<String>(); private var doomed = ""; private var said = ""; private var saidAt = -9999L; private var phraseOf: String? = null
    private fun t() = SystemClock.uptimeMillis()
    private val s get() = link.status
    fun say(m: String) { said = m; saidAt = t(); postInvalidateOnAnimation() }
    fun firmware(line: String, pct: Int, run: Boolean, bad: Boolean = false) { fwLine = line; fwPct = pct; fwRun = run; fwBad = bad; postInvalidateOnAnimation() }
    fun back(): Boolean { if (page != Page.NONE) { open(Page.NONE); return true }; return false }
    fun open(p: Page) { page = p; doomed = ""; if (p != Page.PATTERNS) phraseOf = null; if (p == Page.PATTERNS) shelf = host.kept(); if (p == Page.NOTES) { centre(s?.part ?: 1); follow = true }; pop = build2(); invalidate() }
    fun refresh() { shelf = host.kept(); if (page != Page.NONE) pop = build2(); invalidate() }

    // ----------------------------------------------------------------- what can be touched
    abstract inner class Wg(val x: Float, val y: Float, val w: Float, val h: Float) { open fun has(px: Float, py: Float) = px >= x - 4 && px < x + w + 4 && py >= y - 4 && py < y + h + 4; open fun print() {}; open fun draw() {}; open fun down(px: Float, py: Float) {}; open fun move(px: Float, py: Float, dx: Float, dy: Float) {}; open fun up() {}; open val name = "" }
    /** a key of the front: b its number in the firmware */
    inner class Key(override val name: String, val b: Int, x: Float, y: Float, w: Float, h: Float, val kind: Int = 0, val sign: String = "", val lamp: Boolean = true, val over: Float = 9f, val fs: Float = 12f, val alt: (() -> String)? = null) : Wg(x, y, w, h) {
        var held = false; private var at = 0L; private var used = false
        override fun print() { if (alt == null && name.isNotEmpty()) d.text(name, x + w / 2, y - over, fs, C.INK) }
        override fun draw() { alt?.let { d.text(it(), x + w / 2, y - over, fs, C.INK) }; d.key(x, y, w, h, kind, held, if (!lamp) -1 else if (s?.lamp(b) == true) 1 else 0, sign, 15f) }
        override fun down(px: Float, py: Float) { held = true; at = t(); host.buzz(); presses++; used = false; if (b == B.SHIFT) shiftAt = presses; link.press(b, true); invalidate() }
        override fun up() { held = false; if (b == B.SHIFT) { if (t() - at > 350 || presses != shiftAt) link.press(b, true) } else link.press(b, false); invalidate() } }
    private var presses = 0; private var shiftAt = 0
    inner class PartKey(val i: Int, x: Float, y: Float, w: Float, h: Float) : Wg(x, y, w, h) { private var held = false; private var at = 0L; private var long = false; override val name get() = "PART$i"
        override fun draw() { val st = s; d.key(x, y, w, h, if (st?.part == i) 3 else 0, held, if (st?.part(i) == true) 1 else 0); if (held && !long && t() - at > 480 && st?.how == 0) { long = true; open(Page.TONES) } else if (held && !long) postInvalidateOnAnimation() }
        override fun down(px: Float, py: Float) { held = true; long = false; at = t(); presses++; host.buzz(); link.press(B.PART + i, true); invalidate() }
        override fun up() { held = false; link.press(B.PART + i, false); invalidate() } }
    inner class Pot(val kn: Int, val cx: Float, val cy: Float, val rad: Float, val label: () -> String, val second: String, val num: String = "") : Wg(cx - rad * 1.2f, cy - rad * 1.2f, rad * 2.4f, rad * 2.4f) { private var mine = -1; private var acc = 0f; private var at = 0L; private var lastTap = 0L; override val name get() = label()
        private fun two() = kn == K.CUT || kn == K.RES || kn == K.ENV
        override fun print() { d.ticks(cx, cy, rad, two()); if (second.isNotEmpty()) { val w = d.width(second, 11f, 6, .036f) + 12; d.rect(cx - w / 2, 131f, w, 15f, C.INK) }; if (num.isNotEmpty()) { d.round(cx - 35f, 45f, 9f, false, C.SEL); d.text(num, cx - 35f, 45f, 12f, -1) } }
        override fun draw() { val f = s?.func == true; val v = if (mine >= 0) mine else s?.knob(kn) ?: 64; if (mine >= 0 && at > 0 && t() - at > 350) mine = -1
            d.knob(cx, cy, rad, v / 127f, two()); d.text(label(), cx, 121.5f, 13f, if (f && second.isNotEmpty()) 0xFF5B5E61.toInt() else C.INK)
            if (second.isNotEmpty()) { val w = d.width(second, 11f, 6, .036f) + 12; if (f) d.rect(cx - w / 2, 131f, w, 15f, C.SEL); d.text(second, cx, 138.6f, 11f, 0xFFECEEEF.toInt(), w = 6, sp = .036f) } }
        override fun down(px: Float, py: Float) { val n = t(); mine = s?.knob(kn) ?: 64; acc = 0f; at = 0; if (n - lastTap < 300) { mine = if (two()) 64 else if (kn == K.VOL) 127 else mine; link.knob(kn, mine) }; lastTap = n }
        override fun move(px: Float, py: Float, dx: Float, dy: Float) { acc += (dx * .6f - dy) * .62f; val e = acc.toInt(); if (e != 0) { acc -= e; val v = (mine + e).coerceIn(0, 127); if (v != mine) { mine = v; link.knob(kn, v) }; invalidate() } }
        override fun up() { at = t(); invalidate() } }
    inner class Dial(val cx: Float, val cy: Float, val rad: Float) : Wg(cx - rad, cy - rad, rad * 2, rad * 2) { var turn = -.7f; private var acc = 0f; private var far = 0f; override val name = "VALUE"
        override fun has(px: Float, py: Float) = hypot(px - cx, py - cy) < rad * 1.1f
        override fun draw() = d.dial(cx, cy, rad, turn)
        override fun down(px: Float, py: Float) { acc = 0f; far = 0f }
        override fun move(px: Float, py: Float, dx: Float, dy: Float) { val a = atan2(py - cy, px - cx); val b = atan2(py - dy - cy, px - dx - cx); var e = a - b; if (e > PI) e -= 2 * PI.toFloat(); if (e < -PI) e += 2 * PI.toFloat(); if (hypot(px - cx, py - cy) < rad * .22f) e = 0f; turn += e; acc += e / .262f; far += abs(e); val n = acc.toInt(); if (n != 0) { acc -= n; link.dial(n); host.buzz() }; invalidate() }
        override fun up() { invalidate() } }
    inner class Pad(val i: Int, x: Float, w: Float) : Wg(x, 412f, w, if (i in DARK) 116f else 98f) { var held = false; override val name get() = "PAD${i + 1}"
        override fun has(px: Float, py: Float) = px >= x - 2f && px < x + w + 2f && py > 404f
        private fun label(): String { val st = s ?: return ""; if (st.shift && !(st.recMode == 3 && st.part == 0)) return (if (st.func) Tables.CMDS[i] else Tables.PAGES[i]).replace(' ', '\n'); if (st.set == 1) return pn(link.pset[i]).let { if (it.isEmpty()) "-" else it + "\n" + nm(link.pset[i]) }
            if (st.set == 2) { val n = link.rset[2 * i]; return if (n == 127) "-" else nm(n) + "\n" + (if (link.rset[2 * i + 1] == 0) "R" else "PART ${link.rset[2 * i + 1]}") }
            if (st.recMode == 3 && st.part == 0 && !st.shift) return ""; val key = 59 + i + 12 * st.oct; return if (st.part == 0) Tables.DRUMS[key] ?: "" else if (key % 12 == 0) Pattern.note(key) else "" }
        override fun draw() = d.pad(x, y, w, h, i in DARK, held, s?.pad(i) == true, label())
        override fun down(px: Float, py: Float) { held = true; presses++; host.buzz(); link.pad(i, true, 60 + ((py - y) / h * 67).toInt().coerceIn(0, 67)); invalidate() }                       // harder towards the edge of the pad
        override fun up() { held = false; link.pad(i, false); invalidate() } }
    fun nm(n: Int) = if (n in 0 until 128) link.names[n] ?: "" else ""
    fun pn(n: Int): String { val st = s ?: return ""; return if (n < 0 || n >= link.npat) "" else if (n < st.fact) "A%02d".format(n + 1) else "U%02d".format(n - st.fact + 1) }

    private val wd = ArrayList<Wg>(); private var pop: List<Wg> = emptyList(); private lateinit var dial: Dial
    private fun mark(n: String) = if (n[0] == 'k' && n.length == 2) wd.firstOrNull { it is Pot && it.kn == n[1] - '0' } else if (page != Page.NONE) pop.firstOrNull { it.name == n } else find(n)
    fun find(n: String) = (pop + wd).firstOrNull { it.name == n || it is Key && it.sign == n }
    private fun kx(x: Float) = x * k

    // --------------------------------------------------------------------- the guide
    private var task: Task? = null; private var stepAt = 0; private var was: Link.Status? = null; private var n0 = IntArray(8); private var tone0 = 0; private var kept0 = 0; private var doneAt = 0L; private var helping = false; private var helpOf: Wg? = null; private var asked = false
    val guiding get() = task != null; val guideLine: String get() { val q = task; return if (helping) helpText() else if (q == null) "" else if (stepAt >= q.steps.size) "THAT IS IT" else q.steps[stepAt].say }
    fun guide(i: Int) { task = Guide.TASKS[i]; helping = false; open(Page.NONE); stepAt = -1; stepOn() }
    private fun guideOff() { task = null; helping = false; helpOf = null; invalidate() }
    private fun count(p: Int) = synchronized(link) { Pattern.events(link.pat, p) }.count { !it.knob }
    private fun stepOn() { stepAt++; was = s; for (i in 0..7) n0[i] = count(i); tone0 = Pattern.tone(link.pat, s?.part ?: 1); kept0 = host.kept().size; doneAt = 0; fresh = true; invalidate() }
    private var fresh = false                                      // a step just begun: what is so already is not asked for
    private fun guideTick() { val q = task ?: return; val st = s ?: return; if (stepAt >= q.steps.size) return; val w = was ?: st.also { was = it }
        if (q.steps[stepAt].ok(Now(st, w, link, page.name, ::count, n0, tone0, host.kept().size, kept0))) { if (doneAt == 0L) doneAt = t(); if (fresh || t() - doneAt > 120) { stepOn(); if (stepAt < q.steps.size) guideTick() } } else { doneAt = 0; fresh = false }; postInvalidateOnAnimation() }
    private fun key(w: Wg) = when (w) { is Pot -> "k${w.kn}"; is Key -> "b${w.b}"; is PartKey -> if (w.i == 0) "partR" else "part"; is Pad -> "pad"; else -> w.name }
    private fun helpText() = helpOf?.let { Guide.HELP[key(it)] } ?: "TAP ANY KEY, KNOB OR PAD TO READ WHAT IT DOES. NOTHING PLAYS MEANWHILE"
    private fun ring(w: Wg) { val a = .72f + .28f * kotlin.math.sin(t() / 170.0).toFloat(); val c = Color.argb((255 * a).toInt(), 255, 50, 34); if (w is Pot) d.frame(w.cx - w.rad * 1.28f, w.cy - w.rad * 1.28f, w.rad * 2.56f, w.rad * 2.56f, c, 4f, w.rad * 1.28f) else { d.frame(w.x - 4, w.y - 4, w.w + 8, w.h + 8, c, 4f, 9f); if (w is Pad) d.text("${w.i + 1}", w.x + w.w / 2, w.y + 48f, 22f, C.RED) } }
    private fun bar() { val q = task; val x = kx(130f); val w = kx(1190f) - x; d.rect(x, 383f, w, 25f, C.RED, 4f); val n = if (q != null && stepAt < q.steps.size) "${stepAt + 1}/${q.steps.size}" else ""
        if (n.isNotEmpty()) d.text(n, x + 10, 395.5f, 14f, 0xFF5E0C06.toInt(), 0); d.text(guideLine, x + (if (n.isEmpty()) 12f else 48f), 395.5f, 15f, 0xFF1B0505.toInt(), 0, max = w - 48 - 150)
        val b = if (helping || q == null || stepAt >= q.steps.size) listOf("CLOSE" to 1) else listOf("SKIP" to 0, "END" to 1); for ((i, z) in b.withIndex()) d.text(z.first, x + w - 34 - (b.size - 1 - i) * 62f, 395.5f, 13f, -1) }
    private fun barTap(px: Float) { val q = task; val r = kx(1190f) - px; if (helping || q == null || stepAt >= q.steps.size) { val list = !helping || r > 70; guideOff(); if (list && r > 70) open(Page.GUIDE) } else if (r < 66) guideOff() else if (r < 130) stepOn() }
    /** what the pads are at this moment, over the TAP key */
    private fun padsAre(st: Link.Status) = if (st.shift && !(st.recMode == 3 && st.part == 0)) (if (st.func) "COMMANDS" else "SETTINGS") else if (st.set == 1) "PATTERNS" else if (st.set == 2) "PHRASES" else if (st.recMode == 3 && st.part == 0 && !st.shift) "STEPS" else if (st.part == 0) "DRUMS" else "PART ${st.part}"
    override fun onSizeChanged(w: Int, h: Int, a: Int, b: Int) { u = h / 540f; W = w / u; k = W / 1200f; d.px = u; build() }
    fun build() { wd.clear(); if (width == 0) return; val kr = min(1f, k)
        fun key(n: String, b: Int, x: Float, y: Float, w: Float, h: Float, kind: Int = 0, sign: String = "", lamp: Boolean = true, over: Float = 9f, fs: Float = 12f, alt: (() -> String)? = null) { wd += Key(n, b, kx(x), y, kx(w), h, kind, sign, lamp, over, fs, alt) }
        fun pot(kn: Int, x: Float, l: String, sec: String = "", num: String = "", f: (() -> String)? = null) { wd += Pot(kn, kx(x), 76f, 30f * kr, f ?: { l }, sec, num) }
        pot(K.VOL, 50f, "VOLUME"); pot(K.BOOST, 124f, "LOW BOOST"); pot(K.ACC, 226f, "ACCENT RATE", "OCTAVE RANGE"); pot(K.TIME, 370f, "TIMING", "VELOCITY"); pot(K.FX, 520f, "TIME/RATE", "EFX LEVEL")
        pot(K.LFO, 764f, "LFO", "PORTA TIME", "1"); pot(K.CUT, 893f, "CUTOFF", "LEVEL", "2"); pot(K.RES, 1000f, "RESONANCE", "PANPOT", "3"); pot(K.ENV, 1104f, "ENVELOPE", "RELEASE", "4")
        key("ON", B.ARP, 268f, 82f, 40f, 30f, fs = 11f); key("QUANTIZE", B.QTYPE, 416f, 82f, 40f, 30f, fs = 11f) { val q = link.pat[O.QZ].toInt(); arrayOf("OFF", "GRID", "GROOVE", "SHUFFLE")[q and 3] }
        key("EFFECT", B.FX, 566f, 82f, 40f, 30f, fs = 11f) { if (s?.fx == true) "CHORUS" else "REVERB" }; key("RND PAN", B.RND, 640f, 82f, 48f, 30f, fs = 11f) { if (s?.func == true) "PORTA" else "RND PAN" }
        key("LFO KNOB", B.LFO, 808f, 82f, 40f, 30f, fs = 11f) { if (s?.lfo == true) "RATE" else "MOD" }; key("ENV KNOB", B.ENV, 1142f, 82f, 40f, 30f, fs = 11f) { if (s?.env == true) "ATTACK" else "DECAY" }
        key("PART SELECT", B.PSEL, 14f, 184f, 102f, 38f); key("PART MUTE", B.PMUTE, 14f, 240f, 102f, 38f); key("RHYTHM MUTE", B.RMUTE, 14f, 296f, 102f, 38f); key("SCALE / MEASURE", B.SCALE, 14f, 354f, 102f, 34f)
        key("- OCTAVE", B.OCTD, 134f, 280f, 60f, 36f, 1, "-", false); key("OCTAVE +", B.OCTU, 202f, 280f, 60f, 36f, 1, "+", false); key("TRANSPOSE", B.TRANS, 270f, 280f, 60f, 36f, 1, fs = 11f)
        key("PTN SET", B.PTNS, 134f, 338f, 60f, 36f, 1); key("RPS SET", B.RPSS, 202f, 338f, 60f, 36f, 1); key("PLAY MODE", B.MODE, 270f, 338f, 60f, 36f, 2, "", false, fs = 11f)
        for (i in 0..7) wd += PartKey(i, kx(134f + i * 73f), 192f, kx(66f), 44f)
        key("", B.SELL, 736f, 212f, 58f, 36f, 1, "<", false); key("", B.SELR, 870f, 212f, 58f, 36f, 1, ">", false); dial = Dial(kx(832f), 315f, 54f * kr); wd += dial
        key("BWD / TIE", B.BWD, 954f, 182f, 112f, 36f, 0, "<<", false); key("FWD / REST", B.FWD, 1074f, 182f, 112f, 36f, 0, ">>", false); key("REC", B.REC, 954f, 238f, 112f, 38f); key("STOP", B.STOP, 954f, 296f, 112f, 36f, 0, "[]", false); key("PLAY", B.PLAY, 1074f, 296f, 112f, 36f)
        key("", B.ENTER, 954f, 341f, 112f, 34f, 0, "ENTER", false); key("", B.EXIT, 1074f, 341f, 112f, 34f, 0, "EXIT", false)
        wd += object : Wg(kx(722f), 338f, kx(44f), 36f) { override val name = "GUIDE"; private var held = false; override fun print() { d.text("GUIDE", x + w / 2, y - 9f, 11f, C.INK) }; override fun draw() = d.key(x, y, w, h, 1, held, -1, "?", 18f); override fun down(px: Float, py: Float) { held = true; host.buzz(); invalidate() }; override fun up() { held = false; if (page == Page.GUIDE) open(Page.NONE) else open(Page.GUIDE) } }
        key("FUNC", B.FUNC, 14f, 411f, 102f, 36f, 2); key("SHIFT", B.SHIFT, 14f, 470f, 102f, 44f, 2); key("", B.TAP, 1112f, 412f, 74f, 98f, 1, "TAP", false)
        for (i in 0..15) wd += Pad(i, kx(132f + i * 60.6f), kx(57f))
        wd += object : Wg(kx(342f), 262f, kx(367f), 116f) { override val name = "DISPLAY"; override fun draw() = display(x, y, w, h); override fun down(px: Float, py: Float) { host.buzz(); open(Page.PATTERNS) } }
        wd += object : Wg(kx(1070f), 226f, kx(118f), 46f) { override val name = "PHONE"; override fun down(px: Float, py: Float) { host.buzz(); open(Page.PHONE) } }
        face?.recycle(); face = null; pop = build2(); invalidate() }
    private fun faceNow(): Bitmap { face?.let { return it }; val b = Bitmap.createBitmap(width, height, Bitmap.Config.ARGB_8888); d.c = Canvas(b); d.c.scale(u, u); d.plate(W)
        for ((x, w, n) in listOf(Triple(12f, 152f, "VOLUME"), Triple(172f, 150f, "ARPEGGIO"), Triple(320f, 152f, "PLAY QUANTIZE"), Triple(470f, 146f, "EFFECT"), Triple(624f, 564f, "REALTIME MODIFY"))) { d.frame(kx(x) + 1, 11f, kx(w) - 2, 144f, C.INK, 2f, 5f); d.path.rewind(); d.path.addRoundRect(RectF(kx(x), 10f, kx(x + w), 31f), floatArrayOf(6f, 6f, 6f, 6f, 0f, 0f, 0f, 0f), Path.Direction.CW); d.fill(C.INK); d.text(n, kx(x + w / 2), 20.7f, 12f, 0xFFE6E8EA.toInt(), w = 6, sp = .083f) }
        d.rect(kx(132f), 166f, kx(577f), 2f, C.INK); for ((i, n) in listOf("BD", "SD", "HH", "CLP", "CYM", "TOM/PERC", "HIT", "OTHERS").withIndex()) d.text(n, kx(167f + i * 73f), 245f, 12f, C.INK, w = 6); for (i in 0..7) d.text(if (i == 0) "R" else "$i", kx(167f + i * 73f), 179.4f, 17f, C.INK)
        for ((i, n) in listOf("TEMPO", "PTN SET", "PTN/\nSONG", "RPS SET", "TONE").withIndex()) n.split('\n').forEachIndexed { j, q -> d.text(q, kx(739f + i * 46.5f), 187f + j * 12f, 11f, C.INK, max = kx(44f)) }
        d.text("SELECT", kx(832f), 229f, 13f, C.INK, max = kx(60f)); d.text("VALUE", kx(902f), 364f, 13f, C.INK, 0)
        d.text("NEXT-8", kx(1130f), 236f, 27f, C.INK, w = 8, max = kx(112f), sp = .018f); val hw = d.width("HALFBOX", 12f, 7, .16f) + 17f; d.series(kx(1130f) - hw / 2, 256.4f, 12f); d.text("HALFBOX", kx(1130f) - hw / 2 + 17f, 256.4f, 12f, C.INK, 0, sp = .16f)
        d.rect(kx(130f), 386f, kx(970f), 20f, C.INK, 3f)
        for (w in wd) w.print(); face = b; return b }
    // ------------------------------------------------------------------- the display
    private fun display(x: Float, y: Float, w: Float, h: Float) { val st = s; val m = min(w / 367f, 1f); val z = x + w / 2; d.glass(x, y, w, h)
        d.text("CURRENT", z - 97.5f * m, y + 14.6f, 12f, C.DIM, sp = .083f); d.text("NEXT", z + 97.5f * m, y + 14.6f, 12f, C.DIM, sp = .083f)
        val cur = st?.cur ?: if (host.silent()) "OLd" else if (host.busy()) "bUS" else "---"; val nxt = st?.nxt ?: "---"
        d.seg(cur, z - 158.5f * m, y + 24f, m, 44f * m); d.seg(nxt, z + 34.5f * m, y + 24f, m, 44f * m); d.arrow(z + .5f, y + 56f, 11f * m, st?.playing == true && st.lamp(B.TAP))
        val msg = if (t() - saidAt < 3000) said else if (st == null) (if (host.busy()) "ANOTHER APP HAS THE FM-1" else if (host.silent()) "FM-1 RUNS OTHER FIRMWARE: TAP" else "CONNECT THE FM-1") else link.line; val ly = y + 101f
        if (msg.isNotEmpty()) d.text(msg, z, ly, 14f, C.HOT, w = 6, max = w - 24) else if (st != null) { fun l(o: Float, n: String, on: Boolean) { val a = z + (o - 183.5f) * m; d.round(a + 4.5f, ly, 4.5f, on, 0xFF4A1916.toInt()); d.text(n, a + 15, ly, 12f * m, C.DIM, 0, 6) }
            l(19f, "SONG", st.song > 0); l(91f, "PATTERN", st.song == 0); l(172f, "BEAT", st.lamp(B.TAP)); l(232f, "STEP REC", st.recMode == 3); d.text("%.1f".format(java.util.Locale.US, Pattern.u16(link.pat, O.BPM) / 10f), z + 169f * m, ly, 12f * m, C.DIM, 2, 6) } }
    @SuppressLint("DrawAllocation") override fun onDraw(cv: Canvas) { val f = faceNow(); cv.drawBitmap(f, 0f, 0f, null); d.c = cv; cv.save(); cv.scale(u, u); val st = s
        for (i in 0..4) d.round(kx(739f + i * 46.5f), 171.5f, 5.5f, st?.sel == i)
        val tri = st?.recMode == 3 && st.scale < 2; val per = if (tri) 3 else 4; for (i in 0..15) d.text("${i + 1}", kx(132f + i * 60.6f + 28.5f), 396f, 13f, if (i % per == 0) -1 else 0xFF9DA2A6.toInt())
        for (w in wd) w.draw()
        if (st != null && !guiding && !helping) { val a = kx(1149f); d.text("PADS:", a, 388f, 9.5f, 0xFF4A4D50.toInt(), w = 6, sp = .06f); d.text(padsAre(st), a, 400f, 12f, C.INK, max = kx(76f)) }
        if (st != null && !asked) { asked = true; if (host.first()) open(Page.GUIDE) }
        if (page == Page.TONES) { val k = (st?.part ?: 0) * 100 + if (tcat >= 0) tcat else Tables.TCAT[Pattern.tone(link.pat, st?.part ?: 0).coerceIn(Tables.TCAT.indices)]; if (k != popKey) { popKey = k; refresh() } }
        if (page != Page.NONE) { val v0 = wd[0]; d.rect(kx(10f), 8f, kx(116f), 150f, 0xFFCFD2D4.toInt()); d.frame(kx(12f) + 1, 11f, kx(106f) - 2, 144f, C.INK, 2f, 5f); d.path.rewind(); d.path.addRoundRect(RectF(kx(12f), 10f, kx(118f), 31f), floatArrayOf(6f, 6f, 6f, 6f, 0f, 0f, 0f, 0f), Path.Direction.CW); d.fill(C.INK); d.text("VOLUME", kx(65f), 20.8f, 12f, -1, w = 6, sp = .08f); cv.save(); cv.translate(kx(15f), 0f); v0.print(); v0.draw(); cv.restore()
            d.rect(kx(126f), 6f, kx(1068f), 376f, 0x70000000, 8f); d.glass(kx(130f), 10f, kx(1060f), 368f); for (w in pop) w.draw(); extra() }
        if (task != null || helping) { guideTick(); val q = task; if (helping) helpOf?.let { ring(it) } else if (q != null && stepAt < q.steps.size) for (n in q.steps[stepAt].at) mark(n)?.let { ring(it) }; bar() }
        cv.restore(); if (fwRun || (st?.playing == true) || t() - saidAt < 3100) postInvalidateOnAnimation() }

    // -------------------------------------------------------- pages on the display's glass
    inner class Cell(override val name: String, x: Float, y: Float, w: Float, h: Float, val on: () -> Boolean = { false }, val sub: String = "", val size: Float = 14f, val hold: (() -> Unit)? = null, val shown: String = name, val says: (() -> String)? = null, val f: () -> Unit) : Wg(x, y, w, h) { private var held = false; private var at = 0L; private var done = false
        override fun has(px: Float, py: Float) = px >= x - 1 && px < x + w + 1 && py >= y - 1 && py < y + h + 1
        override fun draw() { val o = on() || held; if (o) d.rect(x, y, w, h, C.RED, 3f) else { d.rect(x, y, w, h, 0xFF2A0D0C.toInt(), 3f); d.frame(x + .5f, y + .5f, w - 1, h - 1, 0xFF5E2320.toInt(), 1f, 3f) }; val i = if (o) 0xFF1B0505.toInt() else C.HOT
            if (sub.isEmpty()) d.text(says?.invoke() ?: shown, x + w / 2, y + h / 2, size, i, max = w - 8) else { d.text(sub, x + 7, y + h / 2, 10.5f, if (o) 0xFF4A0E0A.toInt() else C.LOW, 0); d.text(shown, x + 36, y + h / 2, size, i, 0, max = w - 42) }
            if (held && hold != null && !done) { if (t() - at > 500) { done = true; hold.invoke() } else postInvalidateOnAnimation() } }
        override fun down(px: Float, py: Float) { held = true; done = false; at = t(); host.buzz(); invalidate() }; override fun up() { held = false; if (!done) f(); invalidate() } }
    private fun build2(): List<Wg> { val l = ArrayList<Wg>(); if (page == Page.NONE || width == 0) return l; val x0 = kx(130f) + 14f; val x1 = kx(1190f) - 14f; val w = x1 - x0
        val tabs = listOf("PATTERNS" to Page.PATTERNS, "TONES" to Page.TONES, "NOTES" to Page.NOTES, "PHONE" to Page.PHONE, "GUIDE" to Page.GUIDE); tabs.forEachIndexed { i, (n, p) -> l += if (p == Page.GUIDE && (page == Page.TONES || page == Page.NOTES)) Cell("PLAY", x0 + i * 90f, 22f, 85f, 30f, { s?.playing == true }, size = 13f, says = { if (s?.playing == true) "STOP" else "PLAY" }) { val b = if (s?.playing == true) B.STOP else B.PLAY; link.press(b, true); link.press(b, false) }      // heard while it is written
            else Cell(n, x0 + i * 90f, 22f, 85f, 30f, { page == p || p == Page.GUIDE && page == Page.KEYS }, size = 13f) { open(p) } }; l += Cell("CLOSE", x1 - 92f, 22f, 92f, 30f) { open(Page.NONE) }
        if (page == Page.TONES || page == Page.NOTES) for (i in 0..7) l += Cell("PART$i", x0 + 458f + i * 31f, 22f, 28f, 30f, { s?.part == i }, shown = if (i == 0) "R" else "$i") { link.part(i); centre(i); tcat = -1; refresh() }
        fun grid(n: Int, cols: Int, y: Float, h: Float, f: (Int, Float, Float, Float) -> Wg?) { val cw = (w - (cols - 1) * 6) / cols; for (i in 0 until n) f(i, x0 + i % cols * (cw + 6), y + i / cols * (h + 6), cw)?.let { l += it } }
        when (page) {
            Page.PATTERNS -> { l += Cell("ON THE FM-1", x0, 62f, 126f, 28f, { tab == 0 }, size = 12.5f) { tab = 0; refresh() }; l += Cell("ON THE PHONE", x0 + 132, 62f, 126f, 28f, { tab == 1 }, size = 12.5f) { tab = 1; refresh() }
                val b = listOf("NAME" to { host.rename() }, "KEEP" to { host.keep(); tab = 1; refresh() }, "OPEN FILE" to { host.importFile() }, "SHARE" to { host.exportFile() }); b.forEachIndexed { i, (n, f) -> l += Cell(n, x1 - (b.size - i) * 102f + 6, 62f, 96f, 28f, size = 12.5f) { f() } }
                if (tab == 0) grid(link.npat, 7, 100f, 34f) { i, x, y, cw -> if (y > 340) null else Cell(link.names[i]?.ifBlank { "-" } ?: "-", x, y, cw, 34f, { s?.pat == i || (s?.want == i && t() / 250 % 2 == 0L) }, pn(i)) { val p = phraseOf; link.select(i); if (p != null) phraseOf = null } }
                else grid(shelf.size, 5, 100f, 34f) { i, x, y, cw -> if (y > 340) null else { val n = shelf[i]; Cell(if (doomed == n) "DELETE?" else n, x, y, cw, 34f, { doomed == n }, hold = { doomed = if (doomed == n) "" else n; refresh() }) { if (doomed == n) { host.forget(n); doomed = ""; refresh() } else host.fetch(n)?.let { link.next(it); say("$n: NEXT") } } } } }
            Page.TONES -> { val p = s?.part ?: 0; if (p == 0) grid(Tables.KITS.size, 4, 76f, 46f) { i, x, y, cw -> Cell(Tables.KITS[i], x, y, cw, 46f, { Pattern.tone(link.pat, 0) == i }, "%02d".format(i + 1), 15f) { link.tone(i) } }
                else { val c = if (tcat >= 0) tcat else Tables.TCAT[Pattern.tone(link.pat, p).coerceIn(Tables.TCAT.indices)]; grid(Tables.CATS.size, Tables.CATS.size, 62f, 30f) { i, x, y, cw -> Cell(Tables.CATS[i], x, y, cw, 30f, { c == i }, size = 12.5f) { tcat = i; refresh() } }
                    val t = Tables.ORDER.filter { Tables.TCAT[it] == c }; grid(t.size, 4, 106f, 46f) { i, x, y, cw -> Cell(Tables.TONES[t[i]], x, y, cw, 46f, { Pattern.tone(link.pat, s?.part ?: 0) == t[i] }, "%03d".format(Tables.ORDER.indexOf(t[i]) + 1), 15f) { link.tone(t[i]) } } } }
            Page.NOTES -> { l += Cell("<", x1 - 314f, 22f, 44f, 30f) { follow = false; view0 = max(0, view0 - 1); invalidate() }; l += Cell(">", x1 - 266f, 22f, 44f, 30f) { view0 = min((Pattern.ticks(link.pat) - 1) / Pattern.bar(link.pat), view0 + 1); follow = false; invalidate() }
                l += Cell("HIGHER", x1 - 212f, 22f, 54f, 30f, size = 11f) { low = min(low + 12, 96); invalidate() }; l += Cell("LOWER", x1 - 154f, 22f, 54f, 30f, size = 11f) { low = max(low - 12, 0); invalidate() }; l += Roll(x0, 60f, w, 286f)
                fun len(n: Int) { synchronized(link) { if (!Pattern.length(link.pat, n)) say("THE PATTERN IS FULL") }; view0 = min(view0, n - 1); refresh() }
                l += Cell("SHORTER", x0 + 150f, 352f, 62f, 20f, size = 11f) { val q = Pattern.u(link.pat, O.MEAS); if (q > 1) len((q + 1) / 2) }; l += Cell("LONGER", x0 + 216f, 352f, 62f, 20f, size = 11f) { val q = Pattern.u(link.pat, O.MEAS); if (q < 32) len(min(32, q * 2)) }
                HARD.forEachIndexed { i, (n, v) -> l += Cell(n, x0 + 352f + i * 50f, 352f, 47f, 20f, { hard == v }, size = 11f) { hard = v; invalidate() } } }
            Page.PHONE -> { val a = listOf(Triple("LISTEN", { monitoring }, { host.monitor(!monitoring) }), Triple(if (recording) "STOP RECORDING" else "RECORD WAV", { recording }, { host.record(!recording) })); a.forEachIndexed { i, (n, on, f) -> l += Cell(n, x0 + i * 152f, 72f, 146f, 38f, on) { f() } }
                l += Cell("INSTALL ${host.bundled()}", x0, 226f, 300f, 40f, { fwRun }) { if (!fwRun) host.install() }; l += Cell(if (fwName.isEmpty()) "ANOTHER FILE" else "FILE: $fwName", x0 + 306f, 226f, 240f, 40f, { fwName.isNotEmpty() }) { if (!fwRun) host.pickFirmware() } }
            Page.GUIDE -> { val cw = (w - 12) / 3; for ((i, q) in Guide.TASKS.withIndex()) l += Cell(q.name, x0 + i / 4 * (cw + 6), 72f + i % 4 * 60f, cw, 54f, sub = "${i + 1}", size = 16f) { guide(i) }
                l += Cell("WHAT DOES THIS DO?", x0 + 2 * (cw + 6), 72f, cw, 54f, size = 16f) { open(Page.NONE); task = null; helping = true; helpOf = null; invalidate() }; l += Cell("KEYS OF THE FM-1", x0 + 2 * (cw + 6), 132f, cw, 54f, size = 16f) { open(Page.KEYS) } }
            else -> {} }
        return l }
    private fun extra() { val x0 = kx(130f) + 14f; val x1 = kx(1190f) - 14f; val st = s
        when (page) { Page.PATTERNS -> if (tab == 1 && shelf.isEmpty()) d.text("NOTHING KEPT YET. KEEP PUTS THE PATTERN THAT PLAYS ON THIS PHONE.", x0, 122f, 13f, C.DIM, 0)
            Page.TONES -> d.text(if (st?.part == 0) "THE RHYTHM SETS. THE PADS BELOW PLAY THIS ONE." else "PART ${st?.part ?: "-"}. THE PADS BELOW PLAY IT.", x0, 350f, 13f, C.DIM, 0)
            Page.NOTES -> { d.text("MEASURE ${view0 + 1} OF ${Pattern.u(link.pat, O.MEAS)}", x0 + 46f, 362f, 11.5f, C.HOT, 0); d.text("VELOCITY", x0 + 346f, 362f, 11.5f, C.HOT, 2); val n = "${Pattern.count(link.pat)} OF ${O.NEV} EVENTS"; d.text(if (x1 - x0 > 990f) "TAP TO ADD OR TAKE AWAY, DRAG FOR LENGTH.   $n" else n, x1, 362f, 11.5f, C.LOW, 2) }
            Page.PHONE -> { if (monitoring || recording) { val y = 158f; d.rect(x0, y - 22, x1 - x0, 44f, 0xFF120505.toInt(), 3f); d.path.rewind(); for (i in 0 until 128) { val x = x0 + (x1 - x0) * i / 127f; val v = y - 20 * scope[2 * i].coerceIn(-1f, 1f); if (i == 0) d.path.moveTo(x, v) else d.path.lineTo(x, v) }; d.p.style = Paint.Style.STROKE; d.p.strokeWidth = 1.6f; d.p.shader = null; d.p.color = C.RED; d.c.drawPath(d.path, d.p) }
                d.text(if (recording) "RECORDING  %d:%02d".format(recSecs / 60, recSecs % 60) else if (usbIn) soundNote.ifEmpty { "THE FM-1'S SOUND, OVER THE CABLE" } else "NO SOUND FROM THE FM-1 ON THE CABLE YET", x0, 128f, 12.5f, C.DIM, 0); d.text("THE FM-1'S FIRMWARE", x0, 210f, 13f, C.HOT, 0); if (fwLine.isEmpty()) { d.text("IT TAKES THE PLACE OF THE FIRMWARE THAT IS ON THE FM-1, AND OF THE PATTERNS AND SOUNDS WHICH THAT ONE KEEPS THERE.", x0, 286f, 11.5f, C.DIM, 0, w = 5, max = x1 - x0); d.text("SAVE THOSE TO THE PHONE OR A COMPUTER FIRST.", x0, 303f, 11.5f, C.DIM, 0, w = 5) } else d.text(fwLine, x0, 286f, 13f, if (fwBad) C.RED else C.DIM, 0, max = x1 - x0); if (fwRun || fwPct > 0) { d.rect(x0, 300f, x1 - x0, 10f, C.OFF, 3f); d.rect(x0, 300f, (x1 - x0) * fwPct / 100f, 10f, C.RED, 3f) }
                d.text("NEXT-8 IS FREE AND OPEN SOURCE. BUILT ON FM1-BASE BY CHARLES VESTAL AND FELUCCA-BSP BY LEO KUROSHITA. NOT AFFILIATED WITH ROLAND OR M-VAVE.", x0, 350f, 11f, C.LOW, 0, w = 5, max = x1 - x0) }
            Page.GUIDE -> { val a = x0 + 2 * ((x1 - x0 - 12) / 3 + 6); listOf("A PATTERN IS EIGHT PARTS:", "R, THE DRUMS, AND 1 TO 7.", "PICK A PATTERN. MUTE AND TURN", "ITS PARTS WHILE IT PLAYS.", "RECORD OVER IT. WRITE IT.").forEachIndexed { i, n -> d.text(n, a, 210f + i * 19f, 14f, if (i < 2) C.HOT else C.DIM, 0, w = 6, max = x1 - a) }
                d.text(if (st == null) "CONNECT THE FM-1 FIRST." else "TAP ONE. THE THING TO TOUCH IS RINGED IN RED, AND THE GUIDE GOES ON WHEN YOU HAVE DONE IT.", x0, 336f, 13f, C.DIM, 0, max = x1 - x0) }
            Page.KEYS -> { fun box(n: Triple<String, String, String>, x: Float, y: Float, w: Float, h: Float) { d.rect(x, y, w, h, 0xFF2A0D0C.toInt(), 4f); val c = x + w / 2; d.text(n.first, c, y + 9.5f, 9.5f, C.LOW, w = 6, max = w - 6); d.text(n.second, c, y + 24f, 13f, C.HOT, max = w - 6); if (n.third.isNotEmpty()) d.text(n.third, c, y + 38.5f, 11f, C.RED, w = 6, max = w - 6) }
                val w = x1 - x0; val c = (w - 7 * 6) / 8; for ((i, n) in Guide.KNOBS.withIndex()) box(n, x0 + i * (c + 6), 60f, c, 46f); val b = (w - 6 * 6) / 7; for ((i, n) in Guide.BUTTONS.withIndex()) box(n, x0 + i % 7 * (b + 6), 114f + i / 7 * 52f, b, 46f)
                val g = (w - 15 * 5) / 16; val at = floatArrayOf(.5f, 1.5f, 2.5f, 4.5f, 5.5f, 7.5f, 8.5f, 9.5f, 11.5f, 12.5f, 14.5f); for ((i, n) in Guide.BLACK.withIndex()) { val x = x0 + at[i] * (g + 5); d.rect(x, 226f, g, 48f, 0xFF3A2A2C.toInt(), 14f); val q = n.split('\n'); q.forEachIndexed { j, z -> d.text(z, x + g / 2, 250f + (j - (q.size - 1) / 2f) * 13f, if (q.size > 1) 10.5f else 15f, C.HOT, max = g - 4) } }
                for (i in 0..15) { val x = x0 + i * (g + 5); d.rect(x, 280f, g, 48f, 0xFF4A2C26.toInt(), 14f); d.text("${i + 1}", x + g / 2, 304f, 15f, C.HOT) }
                d.text("SMALL: WHAT IS PRINTED ON THE FM-1. RED: WITH SEL HELD. THE WHITE KEYS ARE THE 16 PADS, THE BLACK ONES PICK THE PARTS.", x0, 350f, 13f, C.DIM, 0, max = w) }
            else -> {} } }

    // ------------------------------------------------------------------------ the notes
    private var follow = true; private var view0 = 0; private var low = 36; private val rows = 24; private var hard = 100                 // how hard a note that is tapped in will be struck
    /** the rows round the part's own notes */
    private fun centre(p: Int) { val l0 = synchronized(link) { Pattern.events(link.pat, p) }.filter { !it.knob }; view0 = (l0.minOfOrNull { it.t } ?: 0) / max(1, Pattern.bar(link.pat)); val l = l0.map { it.k }.sorted(); if (l.isNotEmpty()) low = (l[l.size / 2] - 12).coerceIn(0, 103).let { minOf(it, l[0]).coerceAtLeast(l.last() - 23) } else if (p > 0) low = if (Tables.TCAT[Pattern.tone(link.pat, p).coerceIn(Tables.TCAT.indices)] == 0) 28 else 53 }          // none yet: where a bass lies, or keys
    private fun lanes(): IntArray = if (s?.part == 0) DR else IntArray(rows) { low + rows - 1 - it }
    inner class Roll(x: Float, y: Float, w: Float, h: Float) : Wg(x, y, w, h) { override val name = "ROLL"; private val gx = x + 46; private val gw = w - 46; private var hold: Ev? = null; private var t0 = 0; private var made = false; private var moved = false; private var slot = -1
        private fun grid() = intArrayOf(16, 32, 12, 24)[s?.scale ?: 3]
        override fun draw() { val st = s ?: return; val la = lanes(); val rh = h / la.size; val bar = Pattern.bar(link.pat); if (follow && st.playing && !st.counting) view0 = (st.tick / bar).coerceIn(0, Pattern.u(link.pat, O.MEAS) - 1); val a = view0 * bar
            for ((i, n) in la.withIndex()) { val dark = if (st.part == 0) i % 2 == 1 else n % 12 in intArrayOf(1, 3, 6, 8, 10); d.rect(gx, y + i * rh, gw, rh - .6f, if (dark) 0xFF200A0A.toInt() else 0xFF2C1110.toInt()); d.text(if (st.part == 0) Tables.DRUMS[n] ?: "$n" else Pattern.note(n), gx - 6, y + i * rh + rh / 2, min(11f, rh * .86f), if (st.part != 0 && dark) C.LOW else if (st.part != 0 && n % 12 == 0) C.HOT else C.DIM, 2) }
            val g = grid(); for (i in 0..bar / g) { val q = i * g; d.rect(gx + q * gw / bar - .5f, y, if (q % 96 == 0) 1.6f else .8f, h, if (q % 96 == 0) 0xFF8A3A34.toInt() else 0xFF4A1C1A.toInt()) }
            val evs = synchronized(link) { Pattern.events(link.pat, st.part) }
            for (e in evs) { if (e.knob || e.t < a || e.t >= a + bar) continue; val i = la.indexOf(e.k); if (i < 0) continue; val nx = gx + (e.t - a) * gw / bar; val nw = if (st.part == 0) max(6f, g * gw / bar * .8f) else max(5f, min(e.gate, a + bar - e.t) * gw / bar - 1.5f); val b = .35f + .65f * e.v / 127f; d.rect(nx + .8f, y + i * rh + 1, nw, rh - 2.6f, Color.rgb((255 * b).toInt(), (64 * b * b).toInt(), (44 * b * b).toInt()), 2f); d.rect(nx + .8f, y + i * rh + 1, 2.4f, rh - 2.6f, 0xFFFFC4B8.toInt(), 1f) }
            if (st.playing && !st.counting) { val tk = (st.tick + link.ago() * Pattern.u16(link.pat, O.BPM) / 6250).toInt(); if (tk >= a && tk < a + bar) d.rect(gx + (tk - a) * gw / bar, y, 1.8f, h, 0xFFFFF0EA.toInt()) } }
        override fun down(px: Float, py: Float) { follow = false; val st = s ?: return; if (px < gx) { val la = lanes(); val n = la[((py - y) / h * la.size).toInt().coerceIn(0, la.size - 1)]; link.on(st.part, n, 100); link.off(st.part, n); return }
            val la = lanes(); val n = la[((py - y) / h * la.size).toInt().coerceIn(0, la.size - 1)]; val bar = Pattern.bar(link.pat); val a = view0 * bar; val tk = a + ((px - gx) / gw * bar).toInt().coerceIn(0, bar - 1); val g = grid(); moved = false; made = false
            synchronized(link) { val e = Pattern.events(link.pat, st.part).filter { !it.knob && it.k == n && tk >= it.t - 2 && tk < it.t + (if (st.part == 0) g else max(it.gate, 8)) }.maxByOrNull { it.t }; hold = e; t0 = tk / g * g; if (e == null) { made = true; if (!Pattern.add(link.pat, t0, st.part, n, hard, g * 4 / 5)) say("THE PATTERN IS FULL") else { hold = Pattern.events(link.pat, st.part).last { !it.knob && it.k == n && it.t == t0 }; link.on(st.part, n, hard); link.off(st.part, n) } } }; host.buzz(); invalidate() }
        override fun move(px: Float, py: Float, dx: Float, dy: Float) { val e = hold ?: return; val st = s ?: return; if (st.part == 0) return; val bar = Pattern.bar(link.pat); val g = grid(); val end = view0 * bar + ((px - gx) / gw * bar).toInt(); val len = max(g, ((end - e.t) / g + 1) * g) * 9 / 10; if (abs(len - e.gate) >= g / 2) { moved = true; synchronized(link) { Pattern.put(link.pat, e.slot, e.t, e.part, e.k, e.v, len) }; hold = Ev(e.slot, e.t, e.part, false, e.k, e.v, len); invalidate() } }
        override fun up() { val e = hold; if (e != null && !made && !moved) synchronized(link) { Pattern.free(link.pat, e.slot) }; hold = null; invalidate() } }

    // ------------------------------------------------------------------------- fingers
    private val at = HashMap<Int, Wg>(); private val last = HashMap<Int, PointF>()
    private fun pick(x: Float, y: Float): Wg? { if (page != Page.NONE && y < 384f && x > kx(126f)) return pop.lastOrNull { it.has(x, y) }; return wd.lastOrNull { it.has(x, y) && it is Pad && it.i in DARK && y < it.y + it.h } ?: wd.lastOrNull { it.has(x, y) } }
    @SuppressLint("ClickableViewAccessibility") override fun onTouchEvent(e: MotionEvent): Boolean { val i = e.actionIndex; val id = e.getPointerId(i)
        when (e.actionMasked) { MotionEvent.ACTION_DOWN, MotionEvent.ACTION_POINTER_DOWN -> { val x = e.getX(i) / u; val y = e.getY(i) / u; if ((guiding || helping) && y > 379f && y < 411f && x > kx(126f)) { barTap(x); return true }; if (helping) { helpOf = pick(x, y); host.buzz(); invalidate(); return true }; val w = pick(x, y) ?: return true; if (at.values.any { it === w }) return true; at[id] = w; last[id] = PointF(x, y); w.down(x, y) }
            MotionEvent.ACTION_MOVE -> for (j in 0 until e.pointerCount) { val q = e.getPointerId(j); val w = at[q] ?: continue; val x = e.getX(j) / u; val y = e.getY(j) / u; val l = last[q]!!; if (x == l.x && y == l.y) continue
                if (w is Pad) { val n = pick(x, y); if (n is Pad && n !== w && at.values.none { it === n }) { w.up(); at[q] = n; n.down(x, y) } } else w.move(x, y, x - l.x, y - l.y); l.set(x, y) }                                     // a finger slides from pad to pad
            MotionEvent.ACTION_UP, MotionEvent.ACTION_POINTER_UP -> { at.remove(id)?.up(); last.remove(id) }
            MotionEvent.ACTION_CANCEL -> { at.values.forEach { it.up() }; at.clear(); last.clear() } }
        return true }
    companion object { val HARD = listOf("SOFT" to 40, "LOW" to 60, "MID" to 80, "HIGH" to 100, "FULL" to 127); val DARK = setOf(2, 4, 7, 9, 11, 14); val DR = intArrayOf(49, 51, 54, 82, 62, 63, 64, 56, 50, 45, 41, 46, 44, 42, 39, 37, 40, 38, 35, 36) }
}
