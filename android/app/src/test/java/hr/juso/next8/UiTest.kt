// SPDX-License-Identifier: MPL-2.0
package hr.juso.next8
import android.app.Application
import android.graphics.*
import android.view.MotionEvent
import org.junit.*
import org.junit.Assert.*
import org.junit.runner.RunWith
import org.robolectric.*
import org.robolectric.annotation.*
import java.io.*

/** The app's panel against the FM-1's own firmware in the simulator, over the link's real bytes. */
@RunWith(RobolectricTestRunner::class) @Config(sdk = [35], application = Application::class) @GraphicsMode(GraphicsMode.Mode.NATIVE)
class UiTest {
    private val dir = File("/tmp/n8ui").also { it.mkdirs() }
    private inner class H : Host { var n = ""; val kept = HashMap<String, ByteArray>(); override fun kept() = kept.keys.sorted(); override fun keep() { kept[Pattern.name(s.link.pat)] = s.link.pat.copyOf() }; override fun fetch(name: String) = kept[name]; override fun forget(name: String) { kept.remove(name) }; override fun importFile() { n = "in" }; override fun exportFile() { n = "out" }; override fun rename() { n = "name" }; override fun monitor(on: Boolean) { n = "mon" }; override fun record(on: Boolean) { n = "rec" }; override fun buzz() {}; override fun install() { n = "install" }; override fun pickFirmware() { n = "pick" }; override fun bundled() = "NEXT-8 0.1.2"; override fun busy() = false; override fun silent() = false }
    private val host = H(); private lateinit var v: Panel; private lateinit var s: Sim; private var U = 1f; private var T = 1000L
    private fun open(w: Int, h: Int, live: Boolean = true) { s = Sim(); s.run(400); if (live) { s.link.open(); s.run(2000) }; v = Panel(RuntimeEnvironment.getApplication(), s.link, host); v.measure(android.view.View.MeasureSpec.makeMeasureSpec(w, 1 shl 30), android.view.View.MeasureSpec.makeMeasureSpec(h, 1 shl 30)); v.layout(0, 0, w, h); U = h / 540f }
    private fun shot(n: String) { val b = Bitmap.createBitmap(v.width, v.height, Bitmap.Config.ARGB_8888); v.draw(Canvas(b)); File(dir, "$n.png").outputStream().use { b.compress(Bitmap.CompressFormat.PNG, 100, it) } }
    private fun ev(a: Int, x: Float, y: Float) { T += 16; val e = MotionEvent.obtain(1000, T, a, x * U, y * U, 0); v.onTouchEvent(e); e.recycle() }
    private fun mid(n: String): Pair<Float, Float> { val w = v.find(n) ?: error("no $n"); return w.x + w.w / 2 to w.y + w.h / 2 }
    private fun tap(n: String, ms: Int = 100) { val (x, y) = mid(n); ev(0, x, y); s.run(30); ev(1, x, y); s.run(ms) }
    private fun hold(n: String) { val (x, y) = mid(n); ev(0, x, y); s.run(40) }
    private fun let(n: String) { val (x, y) = mid(n); ev(1, x, y); s.run(80) }
    private fun drag(n: String, dy: Float) { val (x, y) = mid(n); ev(0, x, y); for (i in 1..20) { ev(2, x, y + dy * i / 20); s.run(8) }; ev(1, x, y + dy); s.run(150) }
    private val st get() = s.link.status!!
    @After fun end() { if (::s.isInitialized) { assertTrue(s.bad.toString(), s.bad.isEmpty()); s.close() } }

    @Test fun panel() { open(2400, 1080); assertTrue(s.link.live); assertEquals("Rooftop1", Pattern.name(s.link.pat)); assertEquals("A01", st.cur); assertTrue(s.link.holds(0) != null); shot("0")
        tap("PLAY", 1500); assertTrue(st.playing); shot("1play"); drag("CUTOFF", -60f); shot("2cut"); tap("FUNC"); assertTrue(st.func); shot("3func"); tap("FUNC"); tap("SHIFT"); assertTrue(st.shift); shot("4shift"); tap("SHIFT"); assertFalse(st.shift)
        tap("RPS SET"); assertEquals(2, st.set); shot("5rps"); hold("PAD2"); assertTrue(st.pad(1)); s.run(400); shot("6rps"); let("PAD2"); assertFalse(st.pad(1)); tap("RPS SET"); tap("PTN SET"); assertEquals(1, st.set); shot("7ptn"); tap("PAD3", 60); assertEquals(2, st.want); s.run(9000); assertEquals(2, st.pat); assertEquals("Rooftop3", Pattern.name(s.link.pat)); tap("PTN SET") }
    @Test fun parts() { open(2400, 1080); tap("PART3"); assertEquals(3, st.part); tap("PART MUTE"); tap("PART3"); s.expect("mute", 8); tap("PART3"); s.expect("mute", 0); tap("RHYTHM MUTE"); tap("PART2"); s.expect("rmute", 4); shot("8rhy"); tap("PART2"); tap("PART SELECT"); tap("PART0"); assertEquals(0, st.part); shot("9drums") }
    @Test fun knobs() { open(2400, 1080); tap("PART1"); val at = O.PART + O.NPT; val was = s.link.pat[at + 5]; drag("CUTOFF", -60f); assertTrue(s.link.pat[at + 5] > was); tap("FUNC"); drag("CUTOFF", 40f); assertTrue(s.link.pat[at + 2] < 100); tap("FUNC")
        tap("QUANTIZE"); val q = s.link.pat[O.QZ].toInt(); tap("QUANTIZE"); assertEquals(q + 1 and 3, s.link.pat[O.QZ].toInt()); drag("LOW BOOST", -40f); assertTrue(st.knob(K.BOOST) > 20)
        val d = v.find("VALUE")!!; val cx = d.x + d.w / 2; val cy = d.y + d.h / 2; tap("PLAY", 50); tap("STOP"); ev(0, cx, cy - 40); for (i in 1..12) { val a = i * .1f; ev(2, cx + 40 * Math.sin(a.toDouble()).toFloat(), cy - 40 * Math.cos(a.toDouble()).toFloat()); s.run(10) }; ev(1, cx, cy); s.run(400); assertEquals(4, st.pat); s.expect("dirty", 0) }
    @Test fun pages() { open(2400, 1080); tap("DISPLAY"); assertEquals(Panel.Page.PATTERNS, v.page); s.run(300); shot("a1patterns"); tap("Sunrise"); assertEquals(9, st.pat); tap("KEEP"); assertEquals(1, host.kept.size); shot("a2phone"); tap("TONES"); tap("PART2"); shot("a3tones"); tap("STAB"); tap("LEAD"); tap("HOOVER"); assertEquals("HOOVER", Tables.TONES[Pattern.tone(s.link.pat, 2)]); tap("PART0"); shot("a3kits"); tap("ELECTRO"); assertEquals("ELECTRO", Tables.KITS[Pattern.tone(s.link.pat, 0)]); tap("PART2"); tap("NOTES"); shot("a4notes"); tap("PART0"); shot("a5drums")
        tap("PART1"); val n = Pattern.events(s.link.pat, 1).size; val r = v.find("ROLL")!!; ev(0, r.x + 60, r.y + 8); ev(1, r.x + 60, r.y + 8); s.run(300); assertEquals(n + 1, Pattern.events(s.link.pat, 1).size); s.expect("events", Pattern.count(s.link.pat)); tap("PHONE"); shot("a6phone"); tap("INSTALL NEXT-8 0.1.2"); assertEquals("install", host.n); v.firmware("WRITING", 42, true); shot("a7install"); tap("CLOSE"); assertEquals(Panel.Page.NONE, v.page)
        tap("PLAY", 200); val b = host.kept["Sunrise"]!!; Pattern.setName(b, "FROMFILE"); s.link.next(b); s.run(12000); assertEquals("FROMFILE", Pattern.name(s.link.pat)) }
    @Test fun recording() { open(2400, 1080); tap("PART4"); val n = Pattern.events(s.link.pat, 4).size; tap("REC"); assertEquals(1, st.recMode); tap("PLAY", 50); s.run(2200); assertTrue(st.rec); hold("PAD2"); s.run(200); let("PAD2"); s.run(300); assertEquals(n + 1, Pattern.events(s.link.pat, 4).size); tap("STOP"); assertEquals(0, st.recMode)
        tap("REC"); tap("REC"); assertEquals(3, st.recMode); shot("b1step"); tap("PAD2"); tap("PAD5"); tap("FWD / REST"); tap("PAD6"); s.run(200); assertEquals(n + 4, Pattern.events(s.link.pat, 4).size); assertEquals(96, st.spos); tap("PART0"); shot("b2steps"); val m = Pattern.events(s.link.pat, 0).size; tap("PAD2"); assertEquals(m + 1, Pattern.events(s.link.pat, 0).size); tap("PAD2"); assertEquals(m, Pattern.events(s.link.pat, 0).size); tap("EXIT"); assertEquals(0, st.recMode)
        tap("SHIFT"); tap("PAD6"); assertEquals(6, st.edit); shot("b3edit"); tap("SHIFT"); tap("FUNC"); tap("SHIFT"); tap("PAD6"); assertEquals(32 + 5, st.edit); shot("b4cmd"); tap("EXIT") }
    @Test fun otherScreens() { open(1920, 1080, false); shot("c1off"); open(1920, 1080); shot("c2_169"); val k = s; open(2340, 1080); shot("c3"); k.close() }
    /** the guide by its own word: what it says is done, and it goes on */
    private fun look(ms: Int = 400) { for (i in 0 until ms / 20) { s.run(20); android.os.SystemClock.sleep(20); v.draw(Canvas(tiny)) } }
    private val tiny = Bitmap.createBitmap(8, 8, Bitmap.Config.ARGB_8888)
    private fun says(w: String) = assertTrue("'${v.guideLine}' is not '$w'; shift ${st.shift}, drum ${st.drum}, rec ${st.recMode}, drums ${Pattern.events(s.link.pat, 0).map { "${it.k}@${it.t}" }}", v.guideLine.startsWith(w))
    private fun go(w: String, n: String, ms: Int = 100) { look(); says(w); tap(n, ms) }
    @Test fun guide() { open(2400, 1080); tap("GUIDE"); assertEquals(Panel.Page.GUIDE, v.page); shot("d0guide"); tap("KEYS OF THE FM-1"); shot("d1keys"); tap("GUIDE"); tap("PLAY THE PATTERNS"); look(); shot("d2first")
        go("PRESS PLAY", "PLAY"); go("PRESS PTN SET:", "PTN SET"); look(); shot("d3pads"); go("TAP ANOTHER PAD", "PAD3"); look(); says("IT COMES WHEN"); s.run(9000); go("PRESS PTN SET AGAIN", "PTN SET"); look(); says("THAT IS IT"); v.guide(1)
        go("PRESS PART MUTE", "PART MUTE"); look(); shot("d4mute"); go("TAP PART 1", "PART1"); go("TAP IT AGAIN", "PART1"); go("PRESS RHYTHM MUTE", "RHYTHM MUTE"); go("TAP BD", "PART0"); go("AND IN AGAIN", "PART0"); go("PRESS PART SELECT", "PART SELECT"); look(); says("THAT IS IT")
        v.guide(2); look(); if (v.guideLine.startsWith("PICK PART 1")) tap("PART1"); look(); says("SLIDE UP"); shot("d5knob"); drag("CUTOFF", -40f); look(); says("AND ON"); drag("RESONANCE", -40f); go("PRESS FUNC", "FUNC"); look(); says("THE SAME KNOB"); drag("CUTOFF", 20f); go("FUNC AGAIN", "FUNC"); look(); says("THAT IS IT") }
    @Test fun guideBeat() { open(2400, 1080); v.guide(4); look(); go("TAP THE DISPLAY", "DISPLAY"); look(); shot("d6empty"); go("TAP AN EMPTY", "-", 400); go("CLOSE", "CLOSE"); go("PICK R", "PART0"); go("PRESS REC", "REC"); go("AND REC", "REC"); look(); says("THE KICK"); for (i in listOf(1, 5, 9, 13)) tap("PAD$i"); go("PRESS PLAY", "PLAY"); look(); says("HOLD SHIFT AND TAP THE CLAP"); tap("SHIFT"); look(60); shot("d7clap"); tap("PAD5"); tap("SHIFT"); look(); says("LET SHIFT"); tap("PAD5"); tap("PAD13")
        look(); says("HOLD SHIFT AND TAP THE OPEN"); tap("SHIFT"); tap("PAD12"); tap("SHIFT"); look(); for (i in listOf(3, 7, 11, 15)) tap("PAD$i"); look(); shot("d8beat"); go("PRESS EXIT", "EXIT"); look(); says("THAT IS IT"); assertEquals(10, Pattern.events(s.link.pat, 0).size)
        v.guide(5); look(); go("PICK PART 1", "PART1"); go("PRESS REC", "REC"); look(); says("PLAY A FEW"); for (i in listOf(2, 5, 7, 9)) { tap("PAD$i", 200) }; go("PRESS REC: NOTHING", "REC"); go("PRESS QUANTIZE", "QUANTIZE"); go("A WRONG NOTE", "DISPLAY"); go("THEN NOTES", "NOTES"); look(); shot("d9notes"); says("A TAP ADDS"); val c = Pattern.count(s.link.pat); tap("LONGER", 400); assertEquals(2, Pattern.u(s.link.pat, O.MEAS)); assertEquals(2 * c, Pattern.count(s.link.pat)); s.expect("events", 2 * c); go("CLOSE", "CLOSE"); look(); says("THAT IS IT"); tap("STOP")
        v.guide(7); go("PRESS ENTER", "ENTER"); go("ENTER AGAIN", "ENTER", 500); go("ON THE PHONE", "DISPLAY"); go("KEEP", "KEEP"); go("CLOSE", "CLOSE"); look(); says("THAT IS IT"); s.expect("dirty", 0) }
    @Test fun guideRest() { open(2400, 1080); v.guide(3); go("PRESS PLAY", "PLAY"); look(); val (x, y) = mid("PART2"); ev(0, x, y); look(700); ev(1, x, y); assertEquals(Panel.Page.TONES, v.page); look(); says("TAP ANOTHER"); tap("STAB"); tap("ORGAN STAB"); go("CLOSE", "CLOSE"); look(); says("THAT IS IT"); v.guide(6); go("PRESS RPS", "RPS SET"); look(); says("HOLD A PAD"); hold("PAD2"); look(); let("PAD2"); go("PRESS RPS", "RPS SET"); look(); says("THAT IS IT")
        tap("STOP"); tap("GUIDE"); tap("WHAT DOES THIS DO?"); tap("SHIFT"); assertFalse(st.shift); assertTrue(v.guideLine, v.guideLine.startsWith("HOLD IT AND TAP A PAD")); look(40); shot("e0what") }
}
