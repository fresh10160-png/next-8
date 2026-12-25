// SPDX-License-Identifier: MPL-2.0
package hr.juso.next8

/** A pattern's bytes, as in app/seq.h: 4096, the same on the FM-1, in its flash and here. */
object O { const val SIZE = 4096; const val NAME = 4; const val BPM = 12; const val MEAS = 14; const val BEAT = 15; const val FX = 20; const val QZ = 28; const val ARP = 34; const val PART = 40; const val NPT = 26; const val EV = 256; const val NEV = 768; const val GATE = EV + 4 * NEV
    const val TONE = 0; const val TONEH = 1; const val LEVEL = 2 }
/** one event: a note, or a knob */
class Ev(val slot: Int, val t: Int, val part: Int, val knob: Boolean, val k: Int, val v: Int, val gate: Int)
object Pattern {
    const val PPQ = 96
    fun blank() = ByteArray(O.SIZE).also { b -> "NX81INIT    ".forEachIndexed { i, c -> b[i] = c.code.toByte() }; put16(b, O.BPM, 1300); b[O.MEAS] = 1; b[O.BEAT] = 4; for (i in O.EV until O.GATE) b[i] = -1 }
    fun ok(b: ByteArray) = b.size == O.SIZE && String(b, 0, 4, Charsets.US_ASCII) == "NX81"
    fun u(b: ByteArray, i: Int) = b[i].toInt() and 255
    fun u16(b: ByteArray, i: Int) = u(b, i) or (u(b, i + 1) shl 8)
    fun put16(b: ByteArray, i: Int, v: Int) { b[i] = v.toByte(); b[i + 1] = (v shr 8).toByte() }
    fun name(b: ByteArray) = String(b, O.NAME, 8, Charsets.US_ASCII).map { if (it.code in 32..126) it else ' ' }.joinToString("").trimEnd()
    fun setName(b: ByteArray, s: String) { val n = s.padEnd(8); for (i in 0 until 8) b[O.NAME + i] = (if (n[i].code in 32..126) n[i].code else 32).toByte() }
    fun bar(b: ByteArray) = u(b, O.BEAT) * PPQ
    fun ticks(b: ByteArray) = u(b, O.MEAS) * bar(b)
    fun tone(b: ByteArray, p: Int) = u(b, O.PART + p * O.NPT) or (u(b, O.PART + p * O.NPT + 1) shl 7)
    private fun raw(b: ByteArray, s: Int): Int { val i = O.EV + 4 * s; return u(b, i) or (u(b, i + 1) shl 8) or (u(b, i + 2) shl 16) or (u(b, i + 3) shl 24) }
    fun gateTicks(g: Int) = if (g <= 96) maxOf(1, g) else if (g < 200) 96 + (g - 96) * 4 else 512 + (g - 200) * 64
    fun gateOf(t: Int) = if (t <= 96) maxOf(1, t) else if (t < 512) 96 + ((t - 94) shr 2) else if (t > 4032) 255 else 200 + ((t - 480) shr 6)
    fun events(b: ByteArray, part: Int = -1): List<Ev> { val l = ArrayList<Ev>(); for (s in 0 until O.NEV) { val e = raw(b, s); if (e == -1) continue; val p = e ushr 15 and 7; if (part >= 0 && p != part) continue; l += Ev(s, e ushr 18, p, e ushr 14 and 1 == 1, e ushr 7 and 127, e and 127, gateTicks(u(b, O.GATE + s))) }; return l }
    fun put(b: ByteArray, slot: Int, t: Int, part: Int, k: Int, v: Int, gate: Int) { val e = (t shl 18) or (part shl 15) or (k shl 7) or v; b[O.GATE + slot] = gateOf(gate).toByte(); for (i in 0 until 4) b[O.EV + 4 * slot + i] = (e shr 8 * i).toByte() }
    fun free(b: ByteArray, slot: Int) { for (i in 0 until 4) b[O.EV + 4 * slot + i] = -1 }
    fun add(b: ByteArray, t: Int, part: Int, k: Int, v: Int, gate: Int): Boolean { for (s in 0 until O.NEV) if (raw(b, s) == -1) { put(b, s, t, part, k, v, gate); return true }; return false }
    fun count(b: ByteArray): Int { var n = 0; for (s in 0 until O.NEV) if (raw(b, s) != -1) n++; return n }
    /** so many measures; longer: what is there goes on repeating. False: not all of it found room */
    fun length(b: ByteArray, meas: Int): Boolean { val was = ticks(b); b[O.MEAS] = meas.toByte(); val len = ticks(b); val l = events(b); for (e in l) if (e.t >= was) free(b, e.slot); var ok = true; var t = was
        while (t < len) { for (e in l) if (e.t < was && e.t + t < len && ok) { ok = false; for (s in 0 until O.NEV) if (raw(b, s) == -1) { val v = raw(b, e.slot) + (t shl 18); b[O.GATE + s] = b[O.GATE + e.slot]; for (i in 0 until 4) b[O.EV + 4 * s + i] = (v shr 8 * i).toByte(); ok = true; break } }; t += was }; return ok }
    val NOTES = arrayOf("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
    fun note(n: Int) = NOTES[n % 12] + (n / 12 - 1)
}
