package com.mixedmeter.songtronome

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.os.IBinder
import android.os.PowerManager
import android.media.AudioAttributes
import android.media.AudioDeviceInfo
import android.media.AudioFormat
import android.media.AudioTimestamp
import android.media.AudioTrack
import android.os.Process
import android.util.Base64
import org.json.JSONArray
import android.media.AudioManager
import android.os.Build
import android.os.Bundle
import android.webkit.JavascriptInterface
import android.webkit.WebView
import androidx.activity.enableEdgeToEdge
import org.json.JSONObject

// Songtronome: the build copies this over the generated MainActivity. It tells the page which speaker or headphones
// are playing (window.SongtronomeAudio.output()), so the Bluetooth/speaker delay can be remembered per device.
class MainActivity : TauriActivity() {
  override fun onCreate(savedInstanceState: Bundle?) {
    enableEdgeToEdge()
    super.onCreate(savedInstanceState)
    // the phone's volume buttons always set the media volume (the one the metronome plays at), even while the mic is on
    volumeControlStream = AudioManager.STREAM_MUSIC
  }

  private var web: WebView? = null

  override fun onWebViewCreate(webView: WebView) {
    super.onWebViewCreate(webView)
    web = webView
    webView.addJavascriptInterface(AudioRoute(applicationContext), "SongtronomeAudio")
    webView.addJavascriptInterface(BeatPlayer(), "SongtronomeBeat")
    // keep the page's renderer at full priority when the app is in the background, so the beat keeps its time
    if (Build.VERSION.SDK_INT >= 26) try { webView.setRendererPriorityPolicy(WebView.RENDERER_PRIORITY_IMPORTANT, false) } catch (e: Exception) {}
  }

  // a metronome that is playing must keep playing, and keep time, with the app minimized or the screen off
  override fun onPause() {
    super.onPause()
    if (PlaybackService.running) web?.let { it.onResume(); it.resumeTimers() }
  }
  override fun onStop() {
    super.onStop()
    if (PlaybackService.running) web?.let { it.onResume(); it.resumeTimers() }
    // tell the page it is in the background (document.hidden isn't reliable here), so Simple hands its beat to BeatPlayer
    web?.evaluateJavascript("window.stBackground && stBackground(true)", null)
  }
  override fun onStart() {
    super.onStart()
    web?.evaluateJavascript("window.stBackground && stBackground(false)", null)
  }
}

// While anything is playing, a foreground "Songtronome is playing" notification keeps Android from slowing the app down
// or stopping it in the background, and a partial wake lock keeps the processor running with the screen off.
class PlaybackService : Service() {
  companion object { @Volatile var running = false }
  private var lock: PowerManager.WakeLock? = null

  override fun onBind(intent: Intent?): IBinder? = null

  override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
    val nm = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
    if (Build.VERSION.SDK_INT >= 26) nm.createNotificationChannel(NotificationChannel("playing", "Playing", NotificationManager.IMPORTANCE_LOW).apply { setShowBadge(false) })
    val open = PendingIntent.getActivity(this, 0, Intent(this, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_REORDER_TO_FRONT),
      PendingIntent.FLAG_UPDATE_CURRENT or (if (Build.VERSION.SDK_INT >= 23) PendingIntent.FLAG_IMMUTABLE else 0))
    val b = if (Build.VERSION.SDK_INT >= 26) Notification.Builder(this, "playing") else @Suppress("DEPRECATION") Notification.Builder(this)
    val n = b.setContentTitle("Songtronome is playing").setContentText("Tap to open").setSmallIcon(android.R.drawable.ic_media_play)
      .setContentIntent(open).setOngoing(true).build()
    try {
      if (Build.VERSION.SDK_INT >= 29) startForeground(1, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK) else startForeground(1, n)
    } catch (e: Exception) { stopSelf(); return START_NOT_STICKY }
    if (lock == null) {
      lock = (getSystemService(Context.POWER_SERVICE) as PowerManager).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "songtronome:playing").apply { setReferenceCounted(false); acquire(6 * 60 * 60 * 1000L) }
    }
    running = true
    return START_NOT_STICKY
  }

  override fun onDestroy() {
    running = false
    try { lock?.release() } catch (e: Exception) {}
    lock = null
    super.onDestroy()
  }
}

class AudioRoute(private val ctx: Context) {
  // the page calls this when playing starts (true) and when everything has stopped (false)
  @JavascriptInterface
  fun keepAlive(on: Boolean): Boolean {
    return try {
      val i = Intent(ctx, PlaybackService::class.java)
      if (on) { if (Build.VERSION.SDK_INT >= 26) ctx.startForegroundService(i) else ctx.startService(i) } else ctx.stopService(i)
      true
    } catch (e: Exception) { false }
  }

  // Opening the microphone can put the phone in "call" mode: sound moves to the earpiece or a call channel and the
  // volume buttons start setting call volume. The tuner and the delay test call this to stay in normal media mode.
  @JavascriptInterface
  fun mediaMode(): Boolean {
    val am = ctx.getSystemService(Context.AUDIO_SERVICE) as AudioManager
    return try { if (am.mode != AudioManager.MODE_NORMAL) am.mode = AudioManager.MODE_NORMAL; true } catch (e: Exception) { false }
  }

  // Android plays media on the most recently connected headphones or Bluetooth device, else the phone's speaker
  @JavascriptInterface
  fun output(): String {
    val am = ctx.getSystemService(Context.AUDIO_SERVICE) as AudioManager
    fun kindOf(t: Int): String = when (t) {
      AudioDeviceInfo.TYPE_BLUETOOTH_A2DP, AudioDeviceInfo.TYPE_BLUETOOTH_SCO, AudioDeviceInfo.TYPE_HEARING_AID -> "bluetooth"
      AudioDeviceInfo.TYPE_WIRED_HEADPHONES, AudioDeviceInfo.TYPE_WIRED_HEADSET, AudioDeviceInfo.TYPE_LINE_ANALOG, AudioDeviceInfo.TYPE_AUX_LINE -> "wired"
      AudioDeviceInfo.TYPE_USB_HEADSET, AudioDeviceInfo.TYPE_USB_DEVICE, AudioDeviceInfo.TYPE_USB_ACCESSORY, AudioDeviceInfo.TYPE_DOCK -> "usb"
      AudioDeviceInfo.TYPE_HDMI, AudioDeviceInfo.TYPE_HDMI_ARC -> "hdmi"
      AudioDeviceInfo.TYPE_BUILTIN_SPEAKER, AudioDeviceInfo.TYPE_BUILTIN_EARPIECE -> "speaker"
      else -> if (Build.VERSION.SDK_INT >= 31 && (t == AudioDeviceInfo.TYPE_BLE_HEADSET || t == AudioDeviceInfo.TYPE_BLE_SPEAKER || (Build.VERSION.SDK_INT >= 33 && t == AudioDeviceInfo.TYPE_BLE_BROADCAST))) "bluetooth" else "other"
    }
    // Android 13 and later can say where media sound is going right now; earlier versions get the best guess from what's connected
    var best: AudioDeviceInfo? = null
    if (Build.VERSION.SDK_INT >= 33) {
      try {
        val attrs = android.media.AudioAttributes.Builder().setUsage(android.media.AudioAttributes.USAGE_MEDIA).build()
        best = am.getAudioDevicesForAttributes(attrs).firstNotNullOfOrNull { a -> am.getDevices(AudioManager.GET_DEVICES_OUTPUTS).firstOrNull { it.type == a.type && (a.address.isEmpty() || it.address == a.address) } }
      } catch (e: Exception) { best = null }
    }
    if (best == null) {
      val rank = mapOf("bluetooth" to 1, "wired" to 3, "usb" to 4, "hdmi" to 5, "speaker" to 9)
      best = am.getDevices(AudioManager.GET_DEVICES_OUTPUTS).filter { kindOf(it.type) != "other" && it.type != AudioDeviceInfo.TYPE_BUILTIN_EARPIECE }.minByOrNull { rank[kindOf(it.type)] ?: 99 }
    }
    val o = JSONObject()
    if (best == null || kindOf(best.type) == "speaker") { o.put("type", "speaker"); o.put("name", "Phone speaker"); return o.toString() }
    val kind = kindOf(best.type)
    o.put("type", kind); o.put("name", best.productName?.toString()?.takeIf { it.isNotBlank() } ?: kind); o.put("id", best.id)
    return o.toString()
  }
}

// The beat in the background. The page renders its sound (16-bit mono PCM, tails included) and queues it here: Simple a
// beat at a time in whole bars, the other players a second at a time. A high-priority thread plays it back to back with
// an AudioTrack, adding each piece's tail into the pieces after it, and mixes in the drone's loops. Nothing here waits
// for the page: if the queue runs dry Simple's last bar plays again (the others get silence), so the beat keeps exact
// time however slow the page gets. handBack() asks for a stop at the start of a piece (with drain, once the queue has
// played); poll() then says which piece and when it will be heard, and this plays the last tails and closes.
class BeatPlayer {
  private class Beat(val seq: Int, val adv: Int, val bar: Boolean, val last: Boolean, val pcm: FloatArray)
  private class Voice(val x: FloatArray, val gain: Float) { var pos = 0.0 }

  private class Run(val sr: Int, val firstMs: Double) : Thread("songtronome-beat") {
    val lock = Object()
    val queue = ArrayDeque<Beat>()
    var queued = 0L                  // frames waiting in the queue
    @Volatile var quit = false
    @Volatile var closing = false    // close(): fade the drone, then stop
    @Volatile var backMs = -1.0      // handBack: earliest stop, epoch ms
    @Volatile var drain = false
    @Volatile var result = ""
    @Volatile var voices: List<Voice> = emptyList()
    @Volatile var voiceStep = 1.0
    @Volatile var droneTarget = 0f
    private var droneGain = 0f
    private val droneK = 1f - Math.exp(-1.0 / (0.08 * sr)).toFloat()
    private var bar = ArrayList<Beat>()
    private var cur = ArrayList<Beat>()

    private fun again() {
      val a = if (cur.isNotEmpty() && cur[0].bar) cur else bar
      for (b in a) { queue.addLast(b); queued += b.adv }
    }
    // the next piece to play; if the page is behind, Simple's last complete bar plays again
    private fun next(): Beat? = synchronized(lock) {
      if (queue.isEmpty()) again()
      val b = queue.removeFirstOrNull() ?: return null
      queued -= b.adv
      if (b.bar) { if (cur.isNotEmpty() && cur[0].bar) bar = cur; cur = ArrayList(); cur.add(b) }
      else if (cur.isNotEmpty()) cur.add(b)
      b
    }
    private fun peek(): Beat? = synchronized(lock) { if (queue.isEmpty()) again(); queue.firstOrNull() }
    private fun empty(): Boolean = synchronized(lock) { queue.isEmpty() }

    private fun drone(): Float {
      if (droneGain == 0f && droneTarget == 0f) return 0f
      droneGain += (droneTarget - droneGain) * droneK
      if (droneTarget == 0f && droneGain < 1e-5f) { droneGain = 0f; return 0f }
      val vs = voices; val st = voiceStep
      var s = 0f
      for (v in vs) {
        val n = v.x.size; if (n == 0) continue
        val i = v.pos.toInt(); val f = (v.pos - i).toFloat()
        val a = v.x[i]; val b = v.x[if (i + 1 >= n) 0 else i + 1]
        s += (a + (b - a) * f) * v.gain
        v.pos += st; if (v.pos >= n) v.pos -= n
      }
      return s * droneGain
    }
    fun droneQuiet(): Boolean = droneTarget == 0f && droneGain == 0f

    override fun run() {
      try { Process.setThreadPriority(Process.THREAD_PRIORITY_URGENT_AUDIO) } catch (e: Exception) {}
      val minBuf = AudioTrack.getMinBufferSize(sr, AudioFormat.CHANNEL_OUT_MONO, AudioFormat.ENCODING_PCM_16BIT)
      val track = AudioTrack.Builder()
        .setAudioAttributes(AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA).setContentType(AudioAttributes.CONTENT_TYPE_MUSIC).build())
        .setAudioFormat(AudioFormat.Builder().setSampleRate(sr).setEncoding(AudioFormat.ENCODING_PCM_16BIT).setChannelMask(AudioFormat.CHANNEL_OUT_MONO).build())
        .setBufferSizeInBytes(maxOf(minBuf * 4, sr / 5 * 2)).setTransferMode(AudioTrack.MODE_STREAM).build()
      val block = maxOf(64, sr / 100)
      val out = ShortArray(block)
      val zero = FloatArray(block)
      var acc = FloatArray(sr * 4)
      var accLen = 0
      var written = 0L
      val ts = AudioTimestamp()
      var haveTs = false
      fun stamp() { if (track.getTimestamp(ts) && ts.framePosition > 0) haveTs = true }
      // when frame f of the stream will be heard, in epoch ms
      fun msOf(f: Long): Double {
        val now = System.nanoTime()
        val at = if (haveTs) ts.nanoTime + (f - ts.framePosition) * 1_000_000_000L / sr
                 else now + (f - track.playbackHeadPosition.toLong()) * 1_000_000_000L / sr
        return System.currentTimeMillis() + (at - now) / 1e6
      }
      fun put(src: FloatArray, from: Int, n: Int) {
        var i = 0
        while (i < n) {
          val m = minOf(block, n - i)
          for (j in 0 until m) {
            val v = (src[from + i + j] + drone()) * 32767f
            out[j] = (if (v > 32767f) 32767f else if (v < -32767f) -32767f else v).toInt().toShort()
          }
          track.write(out, 0, m); written += m; i += m
        }
      }
      fun silence(n: Long) { var left = n; while (left > 0 && !quit) { val m = minOf(block.toLong(), left).toInt(); put(zero, 0, m); left -= m } }
      try {
        track.play()
        // a little silence until the output says when it plays what, then line the first piece up with the page's clock
        val t0 = System.nanoTime()
        while (!quit && !haveTs && System.nanoTime() - t0 < 600_000_000L) { silence(block.toLong()); stamp() }
        val startF = written + ((firstMs - msOf(written)) * sr / 1000.0).toLong()
        var skip = 0L
        if (startF > written) silence(startF - written) else skip = written - startF
        var n = 0
        while (!quit) {
          if (++n % 8 == 0) stamp()
          if (closing && droneQuiet() && empty()) break
          if (backMs >= 0) {
            val at = msOf(written)
            if (at >= backMs && (!drain || empty())) {
              result = JSONObject().put("seq", (if (drain) null else peek())?.seq ?: -1).put("at", at).toString(); break
            }
          }
          val b = if (closing || (drain && backMs >= 0 && empty())) null else next()
          if (b == null) { silence(block.toLong()); continue }
          if (acc.size < b.pcm.size) acc = acc.copyOf(maxOf(b.pcm.size, acc.size * 2))
          for (i in b.pcm.indices) acc[i] += b.pcm[i]
          accLen = maxOf(accLen, b.pcm.size)
          // the piece itself (dropping its start only if the stream began late)
          val drop = minOf(skip, b.adv.toLong()).toInt(); skip -= drop
          put(acc, drop, b.adv - drop)
          System.arraycopy(acc, b.adv, acc, 0, accLen - b.adv)
          java.util.Arrays.fill(acc, accLen - b.adv, accLen, 0f)
          accLen -= b.adv
          if (b.last) { droneTarget = 0f; break }
        }
        // let the last sounds ring out (and the drone fade), then close once they have been heard
        if (!quit) { droneTarget = 0f; put(acc, 0, accLen); silence((sr / 4).toLong()) }
        val end = written
        val t1 = System.nanoTime()
        while (!quit && track.playbackHeadPosition.toLong() < end && System.nanoTime() - t1 < 4_000_000_000L) Thread.sleep(20)
      } catch (e: Exception) {
        if (result.isEmpty()) result = "dead"
      } finally {
        try { track.pause(); track.flush() } catch (e: Exception) {}
        track.release()
      }
    }
  }

  @Volatile private var run: Run? = null

  // start playing; the first piece queued will be heard at firstMs (epoch ms)
  @JavascriptInterface
  fun start(sr: Int, firstMs: Double): Boolean {
    run?.quit = true
    return try { val r = Run(sr, firstMs); run = r; r.start(); true } catch (e: Exception) { false }
  }

  // pieces as JSON: [{seq, adv (frames until the next piece), bar (first beat of a bar), last, pcm (base64 16-bit)}]
  @JavascriptInterface
  fun add(json: String) {
    val r = run ?: return
    val a = JSONArray(json)
    val list = ArrayList<Beat>()
    for (i in 0 until a.length()) {
      val o = a.getJSONObject(i)
      list.add(Beat(o.getInt("seq"), o.getInt("adv"), o.getBoolean("bar"), o.getBoolean("last"), pcmOf(o.getString("pcm"))))
    }
    synchronized(r.lock) { for (b in list) { r.queue.addLast(b); r.queued += b.adv } }
  }

  // the drone: {sr, gain, voices: [{gain, pcm}]} (each voice a loop), or "" to fade it out
  @JavascriptInterface
  fun drone(json: String) {
    val r = run ?: return
    if (json.isEmpty()) { r.droneTarget = 0f; return }
    val o = JSONObject(json)
    val a = o.getJSONArray("voices")
    val vs = ArrayList<Voice>()
    for (i in 0 until a.length()) { val v = a.getJSONObject(i); vs.add(Voice(pcmOf(v.getString("pcm")), v.getDouble("gain").toFloat())) }
    r.voiceStep = o.getInt("sr").toDouble() / r.sr
    r.voices = vs
    r.droneTarget = o.getDouble("gain").toFloat()
  }

  private fun pcmOf(b64: String): FloatArray {
    val bytes = Base64.decode(b64, Base64.DEFAULT)
    return FloatArray(bytes.size / 2) { j -> ((bytes[2 * j].toInt() and 0xff) or (bytes[2 * j + 1].toInt() shl 8)).toShort() / 32768f }
  }

  // seconds waiting to be played
  @JavascriptInterface
  fun queued(): Double { val r = run ?: return 0.0; return synchronized(r.lock) { r.queued.toDouble() / r.sr } }

  @JavascriptInterface
  fun handBack(minMs: Double, drain: Boolean) { val r = run ?: return; r.drain = drain; r.backMs = minMs }

  // "" until the stop is decided, then {"seq", "at"}: where the page carries on, and when that is heard
  @JavascriptInterface
  fun poll(): String { val r = run ?: return "dead"; val s = r.result; if (s.isNotEmpty()) run = null; return s }

  // fade out and finish (only a drone was playing)
  @JavascriptInterface
  fun close() { val r = run ?: return; r.droneTarget = 0f; r.closing = true; run = null }

  @JavascriptInterface
  fun stop() { run?.quit = true; run = null }
}
