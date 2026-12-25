// SPDX-License-Identifier: MPL-2.0
package hr.juso.next8

/** The guide: what to touch next, one thing at a time, and it goes on when that has happened on the FM-1. No Android in here. */
class Now(val st: Link.Status, val was: Link.Status, val link: Link, val page: String, val n: (Int) -> Int, val n0: IntArray, val tone0: Int, val kept: Int, val kept0: Int) {
    val part get() = st.part
    val tone get() = Pattern.tone(link.pat, was.part)
    fun knob(k: Int) = st.knob(k) != was.knob(k)
    fun more(p: Int, by: Int) = n(p) >= n0[p] + by }
class Step(val say: String, vararg val at: String, val ok: (Now) -> Boolean)
class Task(val name: String, vararg val steps: Step)

object Guide {
    private val play = Step("PRESS PLAY", "PLAY") { it.st.playing }
    private val close = Step("CLOSE", "CLOSE") { it.page == "NONE" }
    private val some = arrayOf("PART1", "PART2", "PART3")
    val TASKS = listOf(
        Task("PLAY THE PATTERNS", play,
            Step("PRESS PTN SET: THE PADS ARE NOW 16 PATTERNS", "PTN SET") { it.st.set == 1 },
            Step("TAP ANOTHER PAD: IT IS NEXT", "PAD3", "PAD9", "PAD12") { it.st.want != it.was.pat },
            Step("IT COMES WHEN THIS ONE HAS PLAYED ITS LAST BAR. WAIT FOR CURRENT TO CHANGE", "DISPLAY") { it.st.pat == it.st.want },
            Step("PRESS PTN SET AGAIN: THE PADS ARE NOTES", "PTN SET") { it.st.set == 0 }),
        Task("TAKE PARTS IN AND OUT", play,
            Step("PRESS PART MUTE: THE EIGHT KEYS ARE NOW ON AND OFF", "PART MUTE") { it.st.how == 1 },
            Step("TAP PART 1: ITS LAMP GOES OUT, THE BASS IS GONE", "PART1") { !it.st.part(1) },
            Step("TAP IT AGAIN: IT IS BACK. DO THIS LIVE, THAT IS WHAT THE BOX IS FOR", "PART1") { it.st.part(1) },
            Step("PRESS RHYTHM MUTE: THE SAME KEYS ARE NOW THE DRUMS, AS WRITTEN UNDER THEM", "RHYTHM MUTE") { it.st.how == 2 },
            Step("TAP BD: THE KICK IS OUT", "PART0") { !it.st.part(0) }, Step("AND IN AGAIN", "PART0") { it.st.part(0) },
            Step("PRESS PART SELECT: THE KEYS PICK A PART AGAIN", "PART SELECT") { it.st.how == 0 }),
        Task("BEND THE SOUND", play, Step("PICK PART 1, THE BASS. THE KNOBS ON THE RIGHT WORK ON THE PART YOU PICKED", "PART1") { it.part == 1 },
            Step("SLIDE UP AND DOWN ON CUTOFF", "k4") { it.knob(K.CUT) }, Step("AND ON RESONANCE", "k5") { it.knob(K.RES) },
            Step("PRESS FUNC: THE KNOBS NOW DO WHAT THE BLACK LABELS SAY", "FUNC") { it.st.func },
            Step("THE SAME KNOB IS NOW THE PART'S LEVEL", "k4") { it.knob(K.CUT) }, Step("FUNC AGAIN, BACK TO THE FIRST ROW", "FUNC") { !it.st.func }),
        Task("CHANGE A SOUND", play, Step("HOLD A PART KEY FOR A MOMENT: ITS SOUNDS OPEN", *some) { it.page == "TONES" },
            Step("TAP ANOTHER ONE. IT CHANGES WHILE IT PLAYS") { it.tone != it.tone0 }, close),
        Task("MAKE A BEAT", Step("PRESS STOP", "STOP") { !it.st.playing }, Step("TAP THE DISPLAY: THE PATTERNS OPEN", "DISPLAY") { it.page == "PATTERNS" },
            Step("TAP AN EMPTY PLACE, U01 TO U21", "-") { it.st.pat >= it.st.fact && Pattern.count(it.link.pat) == 0 }, close,
            Step("PICK R: THE DRUMS", "PART0") { it.part == 0 }, Step("PRESS REC", "REC") { it.st.recMode != 0 }, Step("AND REC ONCE MORE: STEP RECORDING, A PAD IS NOW A SIXTEENTH", "REC") { it.st.recMode == 3 },
            Step("HOLD SHIFT AND TAP BD, THE KICK", "SHIFT", "PAD2") { it.st.drum == 36 },
            Step("THE KICK ON EVERY BEAT: PADS 1, 5, 9, 13", "PAD1", "PAD5", "PAD9", "PAD13") { !it.st.shift && it.more(0, 4) }, Step("PRESS PLAY, YOU CAN GO ON WHILE IT RUNS", "PLAY") { it.st.playing },
            Step("HOLD SHIFT AND TAP THE CLAP", "SHIFT", "PAD5") { it.st.drum == 39 }, Step("LET SHIFT GO, ITS LAMP GOES OUT. PADS 5 AND 13", "PAD5", "PAD13") { !it.st.shift && it.more(0, 2) },
            Step("HOLD SHIFT AND TAP THE OPEN HAT", "SHIFT", "PAD12") { it.st.drum == 46 }, Step("PADS 3, 7, 11, 15", "PAD3", "PAD7", "PAD11", "PAD15") { !it.st.shift && it.more(0, 4) },
            Step("PRESS EXIT: THE BEAT STANDS", "EXIT") { it.st.recMode == 0 }),
        Task("PLAY A BASS LINE INTO IT", Step("PICK PART 1", "PART1") { it.part == 1 }, play, Step("PRESS REC WHILE IT PLAYS", "REC") { it.st.rec },
            Step("PLAY A FEW PADS. IT GOES ROUND AND KEEPS WHAT YOU PLAY", "PAD2", "PAD5", "PAD7", "PAD9") { it.more(1, 4) }, Step("PRESS REC: NOTHING MORE IS TAKEN DOWN", "REC") { !it.st.rec },
            Step("PRESS QUANTIZE UNTIL IT SAYS GRID: THE TIMING IS STRAIGHT, YOUR NOTES STAY AS THEY WERE", "QUANTIZE") { Pattern.u(it.link.pat, O.QZ) == 1 },
            Step("A WRONG NOTE? TAP THE DISPLAY", "DISPLAY") { it.page != "NONE" }, Step("THEN NOTES", "NOTES") { it.page == "NOTES" }, Step("A TAP ADDS A NOTE OR TAKES IT AWAY. NOW LONGER: TWO BARS, THE SECOND A COPY TO CHANGE AS YOU LIKE", "LONGER") { Pattern.u(it.link.pat, O.MEAS) > 1 }, close),
        Task("PLAY PHRASES OVER IT", play, Step("PRESS RPS SET: EACH PAD IS NOW A PART OF ANOTHER PATTERN", "RPS SET") { it.st.set == 2 },
            Step("HOLD A PAD: IT PLAYS ALONG AS LONG AS YOU HOLD IT. TRY A FEW", "PAD2", "PAD3", "PAD6", "PAD7") { a -> (0..15).any { a.st.pad(it) } }, Step("PRESS RPS SET AGAIN: THE PADS ARE NOTES", "RPS SET") { it.st.set == 0 }),
        Task("KEEP WHAT YOU MADE", Step("PRESS ENTER: IT ASKS WHERE. VALUE CHANGES THE PLACE", "ENTER") { it.st.edit != 0 || !it.st.dirty }, Step("ENTER AGAIN WRITES IT ON THE FM-1", "ENTER") { it.st.edit == 0 && !it.st.dirty },
            Step("ON THE PHONE TOO: TAP THE DISPLAY", "DISPLAY") { it.page == "PATTERNS" }, Step("KEEP", "KEEP") { it.kept > it.kept0 }, close))
    /** what a thing on the front does: k a knob, b a button, by their numbers */
    val HELP = mapOf("k8" to "VOLUME. THE FM-1'S MASTER KNOB COMES AFTER IT", "k7" to "LOW BOOST: MORE OF THE LOWEST OCTAVE", "k0" to "HOW STRONG THE ARPEGGIO'S ACCENTS ARE. WITH FUNC: OVER HOW MANY OCTAVES IT RUNS", "k1" to "HOW FAR THE TIMING IS PULLED TO THE GRID, THE GROOVE OR THE SHUFFLE. WITH FUNC: THE LOUDNESS",
        "k2" to "THE EFFECT'S TIME OR RATE. WITH FUNC: ITS LEVEL", "k3" to "A SLOW WAVE ON THE SOUND. WITH FUNC: HOW SLOWLY NOTES GLIDE", "k4" to "BRIGHTNESS OF THE PART YOU PICKED. WITH FUNC: ITS LEVEL", "k5" to "HOW SHARP THE CUTOFF SOUNDS. WITH FUNC: LEFT OR RIGHT", "k6" to "HOW LONG A NOTE LIVES. WITH FUNC: WHAT IS LEFT WHEN YOU LET GO",
        "b0" to "THE ARPEGGIO: HOLD A CHORD, IT PLAYS IT NOTE BY NOTE", "b1" to "PLAY QUANTIZE: OFF, GRID, GROOVE, SHUFFLE. YOUR NOTES ARE NOT CHANGED", "b2" to "WHICH EFFECT THE KNOB WORKS ON: THE REVERB OR THE CHORUS", "b3" to "EVERY NOTE SOMEWHERE ELSE BETWEEN LEFT AND RIGHT. WITH FUNC: GLIDING NOTES", "b4" to "THE LFO KNOB: HOW MUCH, OR HOW FAST", "b5" to "THE ENVELOPE KNOB: THE NOTE'S LENGTH, OR ITS START",
        "b6" to "THE EIGHT KEYS PICK THE PART THAT PADS AND KNOBS WORK ON", "b7" to "THE EIGHT KEYS SWITCH PARTS OFF AND ON", "b8" to "THE EIGHT KEYS SWITCH KINDS OF DRUMS OFF AND ON, AS WRITTEN UNDER THEM", "b9" to "THE PADS AN OCTAVE LOWER", "b10" to "THE PADS AN OCTAVE HIGHER", "b11" to "HOLD IT AND TURN VALUE: EVERYTHING BUT THE DRUMS GOES UP OR DOWN",
        "b12" to "THE PADS ARE 16 PATTERNS. PRESS AGAIN FOR NOTES", "b13" to "THE PADS ARE 16 PHRASES THAT PLAY ALONG WHILE HELD. HOLD THIS AND TAP A PAD: THE PART YOU PICKED GOES THERE", "b14" to "PATTERNS, OR A SONG OF PATTERNS", "b15" to "WHAT VALUE CHANGES: TEMPO, SET, PATTERN, PHRASES, TONE", "b16" to "WHAT VALUE CHANGES: TEMPO, SET, PATTERN, PHRASES, TONE", "b17" to "A MEASURE BACK. IN STEP RECORDING: MAKE THE LAST NOTE LONGER", "b18" to "A MEASURE ON. IN STEP RECORDING: A REST",
        "b19" to "WHILE IT PLAYS: RECORD WHAT YOU PLAY. WHILE IT RESTS: ONCE GETS READY, TWICE IS STEP RECORDING", "b20" to "STOP", "b21" to "START, OR STOP", "b22" to "YES. ALSO: WRITE THE PATTERN ON THE FM-1, PRESS IT TWICE", "b23" to "OUT OF WHATEVER IS OPEN: BACK TO PLAIN PADS", "b24" to "WHERE IT IS. IN STEP RECORDING: HOW LONG A STEP IS", "b25" to "THE KNOBS DO WHAT THE BLACK LABELS SAY. PRESS AGAIN FOR THE FIRST ROW",
        "b26" to "HOLD IT AND TAP A PAD: ITS PAGE OF SETTINGS. WITH FUNC: ITS COMMAND", "b27" to "TAP IT FOUR TIMES IN THE TEMPO YOU WANT", "partR" to "R, THE DRUMS. HOLD IT TO CHOOSE THE RHYTHM SET", "part" to "A PART OF THE PATTERN. TAP TO PICK IT, HOLD TO CHOOSE ITS SOUND", "pad" to "A PAD: A NOTE OF THE PART YOU PICKED; OR A STEP, A PATTERN, A PHRASE. WHICH, STANDS OVER THE TAP KEY",
        "VALUE" to "CHANGES WHAT SELECT POINTS TO. AT FIRST THAT IS THE PATTERN", "DISPLAY" to "WHAT PLAYS AND WHAT COMES NEXT. TAP IT FOR PATTERNS, TONES AND NOTES", "PHONE" to "TAP THE NAME: LISTEN, RECORD, INSTALL", "GUIDE" to "THIS GUIDE")
    /** the FM-1's own keys: what is printed there, what it does here, and with SEL held */
    val KNOBS = listOf(Triple("MASTER", "VOLUME", ""), Triple("SELECT", "PART", "LOW BOOST"), Triple("PRESETS", "VALUE", ""), Triple("ALGORITHM", "TIMING", "EFFECT"), Triple("KNOB 1", "LFO", "FINE"), Triple("KNOB 2", "CUTOFF", "FINE"), Triple("KNOB 3", "RESONANCE", "FINE"), Triple("KNOB 4", "ENVELOPE", "FINE"))
    val BUTTONS = listOf(Triple("FX", "EFFECT", "QUANTIZE"), Triple("SEL", "SHIFT, HOLD", ""), Triple("ENV", "DECAY/ATTACK", ""), Triple("LFO", "MOD/RATE", "RND PAN"), Triple("EDIT", "FUNC", "SCALE"), Triple("GLO", "SELECT >", "SELECT <"), Triple("HOME", "PLAY MODE", "EXIT"), Triple("SAVE", "ENTER", "EXIT"), Triple("ARP", "ARPEGGIO", ""), Triple("SEQ", "PADS: PTN, RPS", "KEYBOARD"), Triple("PLAY", "PLAY", "STOP"), Triple("REC", "REC", ""), Triple("OCT-", "OCTAVE -", "BWD"), Triple("OCT+", "OCTAVE +", "FWD"))
    val BLACK = listOf("R", "1", "2", "3", "4", "5", "6", "7", "PART\nMUTE", "RHY\nMUTE", "TAP")
}
