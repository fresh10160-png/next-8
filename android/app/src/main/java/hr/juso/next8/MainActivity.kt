// SPDX-License-Identifier: MPL-2.0
package hr.juso.next8

import android.Manifest
import android.app.*
import android.content.*
import android.content.pm.PackageManager
import android.os.*
import android.text.InputFilter
import android.text.InputType
import android.view.*
import android.widget.EditText
import java.io.File

class MainActivity : Activity(), Host {
    private lateinit var usb: Usb; private lateinit var link: Link; private lateinit var panel: Panel; private lateinit var sound: Sound; private var after: (() -> Unit)? = null; private var backAt = -9999L
    override fun onCreate(b: Bundle?) { super.onCreate(b)
        usb = Usb(this) { link }; link = Link({ usb.send(it) }) { SystemClock.elapsedRealtime() }
        try { val f = File(filesDir, "last.nx8"); if (f.length() == O.SIZE.toLong()) { val d = f.readBytes(); if (Pattern.ok(d)) d.copyInto(link.pat) } } catch (_: java.io.IOException) {}       // last seen, until the FM-1 is on the cable
        panel = Panel(this, link, this); link.onChange = { panel.postInvalidateOnAnimation() }; sound = Sound(this) { panel }
        setContentView(panel); window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON); usb.start(); sound.start(); hide() }
    override fun onWindowFocusChanged(f: Boolean) { super.onWindowFocusChanged(f); if (f) hide() }
    override fun onPause() { super.onPause(); try { File(filesDir, "last.nx8").writeBytes(synchronized(link) { link.pat.copyOf() }) } catch (_: java.io.IOException) {} }
    override fun onDestroy() { sound.stop(); usb.stop(); super.onDestroy() }
    override fun onStart() { super.onStart(); usb.front(true) }
    override fun onStop() { if (!panel.monitoring && !panel.recording && !panel.fwRun) usb.front(false); super.onStop() }
    @Suppress("DEPRECATION") private fun hide() { if (Build.VERSION.SDK_INT >= 30) { window.setDecorFitsSystemWindows(false); window.insetsController?.let { it.hide(WindowInsets.Type.systemBars()); it.systemBarsBehavior = WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE } }
        else window.decorView.systemUiVisibility = View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY or View.SYSTEM_UI_FLAG_FULLSCREEN or View.SYSTEM_UI_FLAG_HIDE_NAVIGATION or View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN or View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION or View.SYSTEM_UI_FLAG_LAYOUT_STABLE }
    @Deprecated("") override fun onBackPressed() { if (panel.back()) return; val t = SystemClock.elapsedRealtime(); if (t - backAt < 2000) { @Suppress("DEPRECATION") super.onBackPressed() } else { backAt = t; panel.say("BACK AGAIN TO CLOSE") } }
    override fun busy() = usb.busy
    override fun silent() = usb.silent
    override fun first(): Boolean { val p = getPreferences(MODE_PRIVATE); if (p.getBoolean("guided", false)) return false; p.edit().putBoolean("guided", true).apply(); return true }        // the guide opens by itself once
    override fun buzz() { panel.performHapticFeedback(HapticFeedbackConstants.VIRTUAL_KEY) }

    // the FM-1's firmware: the one in this app, or a file the user chose
    private var file: Fw? = null; private var slow = false
    private val inside by lazy { try { Fw(assets.open("next8.fwsc").use { it.readBytes() }) } catch (_: Exception) { null } }
    private val label by lazy { inside?.product?.takeLast(6)?.chunked(2)?.joinToString(".", "NEXT-8 ") { it.toInt().toString() } ?: "" }
    override fun bundled() = label
    override fun install() { val fw = file ?: inside; if (fw == null) { panel.firmware("THERE IS NO FIRMWARE IN THIS APP. CHOOSE A FILE", 0, false, true); return }; if (panel.fwRun) return; sound.record(false); sound.monitor(false); panel.firmware("LOOKING FOR THE FM-1", 0, true)
        if (link.status?.dirty == true) store("LAST " + Pattern.name(link.pat), synchronized(link) { link.pat.copyOf() }, true)
        Thread({ usb.lend(true); val c = UsbCable(this); val ins = Installer(c, slow = slow) { s, n -> panel.firmware(s, n, true) }
            try { val id = ins.install(fw); slow = false; panel.firmware(if (fw === inside) "DONE. THE FM-1 RUNS $label" else "DONE. THE FM-1 RUNS $id", 100, false) }
            catch (e: Fault) { if (ins.fast) slow = true; panel.firmware(e.message ?: "", panel.fwPct.coerceAtMost(99), false, true) }                      // a phone that loses long messages gets short ones the next time
            catch (e: Exception) { if (ins.fast) slow = true; panel.firmware("THE CABLE CAME OUT. PLUG IT IN AND PRESS INSTALL AGAIN", panel.fwPct.coerceAtMost(99), false, true) }
            finally { c.stop(); usb.lend(false) } }, "install").start() }
    override fun pickFirmware() { if (file != null) { file = null; panel.fwName = ""; panel.firmware("", 0, false); panel.refresh(); return }; pick(3) }
    private fun pick(n: Int) { try { startActivityForResult(Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*"), n) } catch (e: ActivityNotFoundException) { panel.say("NO FILE PICKER ON THIS PHONE") } }

    // patterns kept on the phone, a file each
    private val lib get() = File(filesDir, "patterns").also { it.mkdirs() }
    private fun store(name: String, b: ByteArray, over: Boolean = false): String { val n = name.replace(Regex("[^A-Za-z0-9 _-]"), "").trim().ifBlank { "PATTERN" }; var s = n; var i = 2; while (!over && File(lib, "$s.nx8").exists()) s = "$n ${i++}"; File(lib, "$s.nx8").writeBytes(b); return s }
    override fun kept() = lib.list()?.filter { it.endsWith(".nx8") }?.map { it.removeSuffix(".nx8") }?.sorted() ?: emptyList()
    override fun keep() { val d = synchronized(link) { link.pat.copyOf() }; try { panel.say("KEPT AS " + store(Pattern.name(d), d)) } catch (e: java.io.IOException) { panel.say("COULD NOT KEEP IT") } }
    override fun fetch(name: String): ByteArray? = try { File(lib, "$name.nx8").readBytes().takeIf { Pattern.ok(it) } } catch (e: java.io.IOException) { null } ?: run { panel.say("COULD NOT READ IT"); null }
    override fun forget(name: String) { File(lib, "$name.nx8").delete() }
    override fun importFile() = pick(1)
    override fun exportFile() { try { startActivityForResult(Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("application/octet-stream").putExtra(Intent.EXTRA_TITLE, Pattern.name(link.pat).ifEmpty { "pattern" } + ".nx8"), 2) } catch (e: ActivityNotFoundException) { panel.say("NO FILE PICKER ON THIS PHONE") } }
    @Deprecated("") override fun onActivityResult(q: Int, r: Int, d: Intent?) { @Suppress("DEPRECATION") super.onActivityResult(q, r, d); val u = d?.data ?: return; if (r != RESULT_OK) return
        try { when (q) {
            1 -> { val b = contentResolver.openInputStream(u)!!.use { it.readBytes() }; if (Pattern.ok(b)) { panel.say("KEPT AS " + store(Pattern.name(b), b)); link.next(b); panel.refresh() } else panel.say("NOT A NEXT-8 PATTERN") }
            2 -> { contentResolver.openOutputStream(u)!!.use { it.write(synchronized(link) { link.pat.copyOf() }) }; panel.say("WRITTEN") }
            3 -> try { val f = Fw(contentResolver.openInputStream(u)!!.use { it.readBytes() }); file = f; panel.fwName = f.product + (if (f.stock) "  M-VAVE'S OWN" else ""); panel.firmware("PRESS INSTALL TO PUT IT ON THE FM-1", 0, false); panel.refresh() } catch (e: Fault) { panel.firmware(e.message ?: "", 0, false, true) }
        } } catch (e: Exception) { panel.say("COULD NOT READ OR WRITE THAT FILE") } }
    override fun rename() { val e = EditText(this).apply { setText(Pattern.name(link.pat)); setSelection(text.length); filters = arrayOf(InputFilter.LengthFilter(8)); inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS; imeOptions = android.view.inputmethod.EditorInfo.IME_FLAG_NO_EXTRACT_UI }
        AlertDialog.Builder(this).setTitle("Pattern name").setView(e).setPositiveButton("OK") { _, _ -> synchronized(link) { Pattern.setName(link.pat, e.text.toString()) }; panel.invalidate() }.setNegativeButton("Cancel", null).setOnDismissListener { hide() }.show() }
    private fun withMic(f: () -> Unit) { val need = mutableListOf(Manifest.permission.RECORD_AUDIO); if (Build.VERSION.SDK_INT < 29) need += Manifest.permission.WRITE_EXTERNAL_STORAGE; if (need.all { checkSelfPermission(it) == PackageManager.PERMISSION_GRANTED }) f() else { after = f; requestPermissions(need.toTypedArray(), 7) } }
    override fun onRequestPermissionsResult(q: Int, p: Array<out String>, g: IntArray) { if (q == 7) { if (g.isNotEmpty() && g.all { it == PackageManager.PERMISSION_GRANTED }) after?.invoke() else panel.say("ANDROID CALLS USB SOUND A MICROPHONE: ALLOW IT TO HEAR THE FM-1"); after = null } }
    override fun monitor(on: Boolean) { if (on) withMic { sound.monitor(true) } else sound.monitor(false) }
    override fun record(on: Boolean) { if (on) withMic { sound.record(true) } else sound.record(false) }
}
