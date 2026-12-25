package hr.juso.next8
import android.graphics.*
import android.view.*
import org.robolectric.shadows.ShadowSystemClock
import java.io.*
import java.time.Duration

/** Plays the panel by hand and films it: 30 frames a second, the fingers and the words with their times beside it. Work tool, not part of the app. */
class Tut(val s: Sim, val v: View, val name: String, val units: Float) {
    val dir = File("/tmp/tut_$name").also { it.deleteRecursively(); it.mkdirs() }; val U = v.height / units
    var now = 0L; private var T = 1000L; private var n = 0; private var on = false; private val touch = StringBuilder(); private val cap = StringBuilder(); private val b = Bitmap.createBitmap(v.width, v.height, Bitmap.Config.ARGB_8888); private val fps = 30.0
    val small = System.getenv("TUT_DRY") != null
    private val tiny = Bitmap.createBitmap(8, 8, Bitmap.Config.ARGB_8888)
    var beat: () -> Int = { 0 }                     // the step that plays
    fun pre(ms: Int) { s.run(ms); ShadowSystemClock.advanceBy(Duration.ofMillis(ms.toLong())); v.draw(Canvas(b)) }
    fun roll() { s.cmd("usb_rec tut_$name/a.wav"); on = true; now = 0 }
    fun go(ms: Int) { val e = now + ms; while (now < e) { s.run(10); ShadowSystemClock.advanceBy(Duration.ofMillis(10)); org.robolectric.Shadows.shadowOf(android.os.Looper.getMainLooper()).idle(); now += 10
            while (now >= n * 1000.0 / fps + 10) { if (!small || n % 30 == 0) { v.draw(Canvas(b)); FileOutputStream(File(dir, "p%05d.jpg".format(n))).use { b.compress(Bitmap.CompressFormat.JPEG, 90, it) }; s.cmd("shot tut_$name/f%05d.png".format(n)) } else v.draw(Canvas(tiny)); n++ } } }
    fun ev(a: Int, x: Float, y: Float) { T += 16; val e = MotionEvent.obtain(1000, T, a, x * U, y * U, 0); v.dispatchTouchEvent(e); e.recycle(); touch.append("$now $a $x $y\n") }
    fun tap(x: Float, y: Float, after: Int = 160, hold: Int = 60) { ev(0, x, y); go(hold); ev(1, x, y); go(after) }
    fun tap(p: Pair<Float, Float>, after: Int = 160, hold: Int = 60) = tap(p.first, p.second, after, hold)
    /** along a path, f from 0 to 1 -> offset */
    fun drag(x: Float, y: Float, ms: Int, after: Int = 200, f: (Double) -> Pair<Float, Float>) { ev(0, x, y); val k = maxOf(2, ms / 20); var q = 0f to 0f; for (i in 1..k) { go(20); q = f(i / k.toDouble()); ev(2, x + q.first, y + q.second) }; ev(1, x + q.first, y + q.second); go(after) }
    /** the words from now on, and where to look: a box in the panel's units, none for all of it */
    fun say(t: String, x: Float = 0f, y: Float = 0f, w: Float = 0f, h: Float = 0f) { cap.append("$now\tS\t$t\t$x\t$y\t$w\t$h\n") }
    fun look(x: Float = 0f, y: Float = 0f, w: Float = 0f, h: Float = 0f) { cap.append("$now\tL\t\t$x\t$y\t$w\t$h\n") }
    fun mark(t: String) { cap.append("$now\tM\t$t\t0\t0\t0\t0\n") }
    /** until the running step is the one asked for */
    fun until(step: Int, limit: Int = 20000) { var l = limit; while (beat() == step && l > 0) { go(10); l -= 10 }; while (beat() != step && l > 0) { go(10); l -= 10 } }
    fun end() { s.cmd("usb_recstop"); s.run(20); File(dir, "touch.txt").writeText(touch.toString()); File(dir, "cap.txt").writeText(cap.toString()); println("TUT $name $n frames, $now ms, bad ${s.bad}"); s.close() }
}
