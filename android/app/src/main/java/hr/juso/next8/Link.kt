// SPDX-License-Identifier: MPL-2.0
package hr.juso.next8

/** The front's buttons and knobs, in the firmware's order (app/panel.h). */
object B { const val ARP = 0; const val QTYPE = 1; const val FX = 2; const val RND = 3; const val LFO = 4; const val ENV = 5; const val PSEL = 6; const val PMUTE = 7; const val RMUTE = 8; const val OCTD = 9; const val OCTU = 10; const val TRANS = 11; const val PTNS = 12; const val RPSS = 13; const val MODE = 14; const val SELL = 15; const val SELR = 16; const val BWD = 17; const val FWD = 18
    const val REC = 19; const val STOP = 20; const val PLAY = 21; const val ENTER = 22; const val EXIT = 23; const val SCALE = 24; const val FUNC = 25; const val SHIFT = 26; const val TAP = 27; const val PART = 28; const val PAD = 36 }
object K { const val ACC = 0; const val TIME = 1; const val FX = 2; const val LFO = 3; const val CUT = 4; const val RES = 5; const val ENV = 6; const val BOOST = 7; const val VOL = 8 }

/**
 * The phone's half of the link (PROTOCOL.md): F0 7D 4E 38 cmd .. F7. The FM-1 keeps the state of the whole front; the phone draws it and sends
 * what is touched. The pattern's bytes are on both sides and only what changes crosses. No Android in here, so the tests run it
 * against the FM-1's own firmware in the simulator.
 */
class Link(private val send: (ByteArray) -> Unit, private val now: () -> Long) {
    class Status(val b: ByteArray) {
        private fun f(m: Int) = b[0].toInt() and m != 0; private fun w(i: Int) = b[i].toInt() shl 7 or b[i + 1].toInt(); private fun q(i: Int) = b[i].toInt() or (b[i + 1].toInt() shl 7) or (b[i + 2].toInt() shl 14) or (b[i + 3].toInt() shl 21)
        val playing get() = f(1); val rec get() = f(2); val dirty get() = f(4); val ext get() = f(8); val synced get() = f(16); val quiet get() = f(32); val counting get() = f(64)
        val cur = String(b, 1, 3, Charsets.US_ASCII); val nxt = String(b, 4, 3, Charsets.US_ASCII)
        private val lb = q(7); private val lp = q(11)
        fun lamp(i: Int) = lb shr i and 1 != 0; fun pad(i: Int) = lp shr i and 1 != 0; fun part(i: Int) = lp shr (16 + i) and 1 != 0
        fun knob(i: Int) = b[15 + i].toInt()
        val sel get() = b[24].toInt(); val how get() = b[25].toInt(); private val m get() = b[26].toInt(); val set get() = m and 3; val func get() = m and 4 != 0; val shift get() = m and 8 != 0; val lfo get() = m and 16 != 0; val env get() = m and 32 != 0; val fx get() = m and 64 != 0
        val part get() = b[27].toInt() and 7; val recMode get() = b[28].toInt(); val edit get() = b[29].toInt(); val drum get() = b[30].toInt(); val pat get() = w(31); val want get() = w(33); val oct get() = b[35].toInt() - 64; val scale get() = b[36].toInt(); val spos get() = w(37)
        val sum get() = w(39); val version get() = b[41].toInt(); val fact get() = b[42].toInt(); val user get() = b[43].toInt(); val pset get() = b[44].toInt(); val rset get() = b[45].toInt(); val song get() = b[46].toInt()
        val tick get() = w(47); val turns get() = b[49].toInt(); val cpu get() = b[50].toInt(); val voices get() = b[51].toInt()
    }
    val pat = Pattern.blank(); private val theirs = pat.copyOf()                    // what is shown and edited; what the FM-1 is known to have
    @Volatile var status: Status? = null; private set
    @Volatile var line = ""; private set
    private var statusAt = 0L
    /** how old what is known is, ms */
    fun ago() = now() - statusAt
    val pset = IntArray(16) { 127 }; val rset = IntArray(32) { 127 }                 // what lies under the pads: patterns; a pattern and a part each
    val names = arrayOfNulls<String>(128); val used = BooleanArray(128); var npat = 29; private set
    var connected = false; private set; var onChange: () -> Unit = {}
    private var lastRx = 0L; private var lastHello = 0L; private var synced = false; private val out = ArrayDeque<ByteArray>(); private var sent = 0; private var acked = 0; private var ackAt = 0L; private var nameAt = 999; private var nameAsked = 0L; private var odd = 0
    val live get() = connected && synced
    @Synchronized fun holds(k: Int): ByteArray? { val s = status ?: return null; return if (synced && s.synced && s.pat == k && s.want == k && out.isEmpty() && !pending() && s.sum == sum()) theirs.copyOf() else null }
    @Synchronized fun open() { connected = false; synced = false; status = null; out.clear(); hello() }
    @Synchronized fun close() { connected = false; synced = false; status = null; out.clear() }
    private fun hello() { lastHello = now(); sent = 0; acked = 0; tx(0x10); nameAt = 0 }
    @Synchronized fun cmd(c: Int, vararg v: Int) { if (connected) out.addLast(frame(c, v)) }
    /** what is played or pressed: at once, before anything waiting */
    @Synchronized fun now(c: Int, vararg v: Int) { if (connected) tx(c, *v) }
    fun press(b: Int, down: Boolean) = now(0x30, b, if (down) 1 else 0)
    fun pad(i: Int, down: Boolean, vel: Int = 100) = now(0x33, i, if (down) 1 else 0, vel)
    /** a knob: only its latest place waits */
    @Synchronized fun knob(k: Int, v: Int) { if (!connected) return; if (room()) { tx(0x31, k, v); return }; out.removeAll { it[4].toInt() == 0x31 && it[5].toInt() == k }; out.addLast(frame(0x31, intArrayOf(k, v))) }
    fun dial(e: Int) = now(0x32, (e + 64).coerceIn(1, 127))
    fun select(n: Int) = cmd(0x12, n shr 7, n and 127)
    fun part(n: Int) = now(0x34, 0, n)
    fun tone(n: Int) = now(0x34, 1, n and 127, n shr 7)
    fun on(part: Int, note: Int, vel: Int) = now(0x20, part, note, vel)
    fun off(part: Int, note: Int) = now(0x21, part, note)
    fun again() { nameAt = 0 }
    /** a pattern of the phone's: plays at the end of the one that plays, or its part goes under a pad */
    @Synchronized fun next(b: ByteArray) { if (!connected) return; coming(b); out.addLast(frame(0x1B, intArrayOf())) }
    @Synchronized fun phrase(b: ByteArray, part: Int, pad: Int) { if (!connected) return; coming(b); out.addLast(frame(0x1C, intArrayOf(pad, part))) }
    private fun coming(b: ByteArray) { var i = 0; while (i < O.SIZE) { val n = minOf(84, O.SIZE - i); out.addLast(frame(0x16, bytes(b, i, n))); i += n } }
    private fun bytes(b: ByteArray, i: Int, n: Int): IntArray { val v = ArrayList<Int>(n + n / 7 + 5); v += i shr 7; v += i and 127; v += n
        for (a in 0 until n step 7) { val m = minOf(7, n - a); var top = 0; for (j in 0 until m) top = top or ((b[i + a + j].toInt() and 255 shr 7) shl j); v += top; for (j in 0 until m) v += b[i + a + j].toInt() and 127 }; return v.toIntArray() }
    /** Called every few milliseconds: what waits and what has changed goes out, as fast as the FM-1 takes it and no faster. */
    @Synchronized fun tick() { val t = now()
        if (!connected) { if (t - lastHello > 700) hello(); return }
        if (t - lastRx > 2500) { connected = false; synced = false; status = null; onChange(); return }
        if (acked != sent && t - ackAt > 600) acked = sent
        while (out.isNotEmpty() && room()) raw(out.removeFirst())
        if (synced && out.isEmpty()) flush()
        if (nameAt < npat && t - nameAsked > 30 && out.isEmpty() && synced && room()) { nameAsked = t; tx(0x18, nameAt shr 7, nameAt and 127, 8); nameAt += 8 } }
    private fun sum(): Int { fun s(a: Int, e: Int): Int { var x = 0x811C9DC5.toInt(); for (i in a until e) x = (x xor (theirs[i].toInt() and 255)) * 16777619; return x }; return s(4, O.SIZE) and 0x3FFF }
    private fun room() = (sent - acked and 127) < 12
    private fun pending(): Boolean { for (i in 4 until O.SIZE) if (pat[i] != theirs[i]) return true; return false }
    private fun flush() { var i = 4
        while (i < O.SIZE) { if (pat[i] == theirs[i]) { i++; continue }
            if (!room()) return
            if (i >= O.EV && i < O.GATE) i -= i % 4                                                                              // an event's four bytes together
            var k = i; while (k + 1 < O.SIZE && k + 1 - i < 84 && (pat[k + 1] != theirs[k + 1] || (k + 4 < O.SIZE && (2..4).any { pat[k + it] != theirs[k + it] }))) k++
            if (i == O.BPM + 1) i--; if (k == O.BPM) k++; if (k >= O.EV && k < O.GATE) k = k or 3
            val n = k + 1 - i; raw(frame(0x17, bytes(pat, i, n))); System.arraycopy(pat, i, theirs, i, n); i = k + 1 } }
    private fun frame(c: Int, v: IntArray) = ByteArray(6 + v.size).also { it[0] = 0xF0.toByte(); it[1] = 0x7D; it[2] = 0x4E; it[3] = 0x38; it[4] = c.toByte(); v.forEachIndexed { i, x -> it[5 + i] = (x and 127).toByte() }; it[it.size - 1] = 0xF7.toByte() }
    private fun tx(c: Int, vararg v: Int) = raw(frame(c, v))
    private fun raw(f: ByteArray) { if (sent == acked) ackAt = now(); sent = sent + 1 and 127; send(f) }

    private val buf = ByteArray(8192); private var n = -1
    fun receive(d: ByteArray, off: Int = 0, cnt: Int = d.size) { for (i in off until off + cnt) { val b = d[i].toInt() and 255
        when { b == 0xF0 -> n = 0; b == 0xF7 -> { if (n > 0) got(buf.copyOf(n)); n = -1 }; b >= 0xF8 -> {}; b >= 0x80 -> n = -1; n in 0 until buf.size -> buf[n++] = b.toByte() } } }
    @Synchronized private fun got(f: ByteArray) {
        if (f.size < 4 || f[0].toInt() != 0x7D || f[1].toInt() != 0x4E || f[2].toInt() != 0x38) return
        val t = now(); lastRx = t
        when (f[3].toInt()) {
            1 -> if (f.size >= 56) { val s = Status(f.copyOfRange(4, f.size)); val o = status; status = s; statusAt = t; npat = s.fact + s.user
                connected = true
                if (o != null && o.dirty && !s.dirty && s.pat < 128) { names[s.pat] = Pattern.name(pat); used[s.pat] = true }
                if (s.synced && !synced) synced = true
                if (s.synced && synced && out.isEmpty() && sent == acked && !pending() && s.sum != sum()) { if (++odd > 2) { odd = 0; tx(0x1E) } } else odd = 0
                onChange() }
            2 -> { val at = f[4].toInt() shl 7 or f[5].toInt(); for (i in 0 until f[6].toInt()) { val k = 7 + 9 * i; if (at + i >= 128 || k + 9 > f.size) break; used[at + i] = f[k].toInt() != 0; names[at + i] = String(f, k + 1, 8, Charsets.US_ASCII).trimEnd() }; onChange() }
            3 -> { acked = f[4].toInt(); ackAt = t }
            4 -> { var o = f[4].toInt() shl 7 or f[5].toInt(); var c = f[6].toInt(); var i = 7
                while (c > 0 && i < f.size) { val top = f[i++].toInt(); for (j in 0 until minOf(7, c)) { if (i >= f.size || o >= O.SIZE) break; val v = (f[i++].toInt() or ((top shr j and 1) shl 7)).toByte(); val mine = synced && pat[o] != theirs[o]; theirs[o] = v; if (!mine) pat[o] = v; o++ }; c -= 7 }
                onChange() }
            7 -> if (f.size >= 38) { for (i in 0 until 16) if (f[4].toInt() == 0) pset[i] = f[6 + 2 * i].toInt() else { rset[2 * i] = f[6 + 2 * i].toInt(); rset[2 * i + 1] = f[7 + 2 * i].toInt() }; onChange() }
            6 -> { line = String(f, 4, f.size - 4, Charsets.US_ASCII); onChange() }
        } }
}
