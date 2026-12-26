package dev.t540.listen;

import android.app.Activity;
import android.media.*;
import android.os.Bundle;
import android.view.Gravity;
import android.widget.*;
import java.util.concurrent.atomic.AtomicBoolean;

public final class Listen extends Activity {
    private static final int[] PEAKS = {3981, 7943, 15849};
    private static final String[] LABELS = {"Bisheriger Pegel", "Testsignal +6 dB", "Testsignal +12 dB"};
    private final Button[] buttons = new Button[3];
    private final AtomicBoolean busy = new AtomicBoolean();
    private volatile boolean cancelled;
    private AudioManager audio;
    private TextView status;
    private int unlocked;

    private TextView label(LinearLayout layout, String text, int size, int color) {
        TextView v = new TextView(this);
        v.setText(text);
        v.setTextSize(size);
        v.setTextColor(color);
        v.setGravity(Gravity.CENTER);
        v.setPadding(0, 14, 0, 14);
        layout.addView(v);
        return v;
    }

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        audio = getSystemService(AudioManager.class);
        ScrollView scroll = new ScrollView(this);
        scroll.setFillViewport(true);
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setGravity(Gravity.CENTER);
        l.setPadding(48, 48, 48, 48);
        l.setBackgroundColor(0xff102134);
        scroll.addView(l);
        label(l, "T540   /   Lautsprechertest", 27, 0xffffffff);
        label(l, "Zuerst links • 1.600 Hz    Dann rechts • 2.400 Hz", 18, 0xff81e6dd);
        label(l, "Tablet vom Ohr fernhalten. Nur bei Stille die nächste Stufe wählen.\nJeder Tipp spielt zwei kurze Töne ab.", 16, 0xffe1e9f2);
        for (int i = 0; i < buttons.length; ++i) {
            final int step = i;
            Button b = buttons[i] = new Button(this);
            b.setText(LABELS[i]);
            b.setAllCaps(false);
            b.setSoundEffectsEnabled(false);
            b.setOnClickListener(v -> start(step));
            l.addView(b, Math.min(850, getResources().getDisplayMetrics().widthPixels - 100), -2);
        }
        status = label(l, "Bereit • Medienlautstärke 8 von 15 verwenden", 17, 0xff81e6dd);
        enable();
        setContentView(scroll);
    }
    private void enable() {
        for (int i=0; i<buttons.length; i++) buttons[i].setEnabled(!busy.get() && i<=unlocked);
    }
    @Override public void onPause() {
        cancelled = true;
        super.onPause();
    }
    private void check(AudioTrack t) {
        if (cancelled || audio.getStreamMaxVolume(AudioManager.STREAM_MUSIC)!=15 ||
            audio.getStreamVolume(AudioManager.STREAM_MUSIC)!=8 || audio.isStreamMute(AudioManager.STREAM_MUSIC))
            throw new IllegalStateException("Abbruch • Medienlautstärke auf 8 von 15 stellen");
        if (t != null) {
            AudioDeviceInfo d = t.getRoutedDevice();
            if (d == null || d.getType()!=AudioDeviceInfo.TYPE_BUILTIN_SPEAKER)
                throw new IllegalStateException("Abbruch • Interne Lautsprecher auswählen");
        }
    }
    private void start(int step) {
        if (step > unlocked || !busy.compareAndSet(false,true)) return;
        cancelled = false;
        enable();
        status.setText("Test läuft …");
        new Thread(() -> {
            String result;
            boolean ok = false;
            try {
                check(null);
                play(step);
                ok = true;
                result = LABELS[step] + " • Test beendet";
            } catch (RuntimeException e) {
                result = "Test gestoppt. " + e.getMessage();
            }
            final boolean passed = ok;
            final String message = result;
            runOnUiThread(() -> {
                if (passed && !cancelled) unlocked = Math.max(unlocked,step+1);
                status.setText(message);
                busy.set(false);
                enable();
            });
        }).start();
    }
    private void play(int step) {
        AudioTrack track = new AudioTrack.Builder()
            .setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA)
                .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build())
            .setAudioFormat(new AudioFormat.Builder().setSampleRate(48000).setChannelMask(AudioFormat.CHANNEL_OUT_STEREO)
                .setEncoding(AudioFormat.ENCODING_PCM_16BIT).build())
            .setBufferSizeInBytes(24000).build();
        try {
            track.play();
            short[] pcm = new short[960];
            for (int b=0;b<260;b++) {
                if (cancelled) throw new IllegalStateException("Pausiert");
                java.util.Arrays.fill(pcm,(short)0);
                int channel = b < 145 ? 0 : 1;
                int t = b - 75 - channel*100;
                if (t>=0 && t<40) {
                    if (t%5==0) check(track);
                    for (int i=0;i<480;i++) {
                        int n = t*480+i;
                        double envelope = Math.min(1.0,Math.min(n,19199-n)/960.0);
                        pcm[2*i+channel]=(short)(PEAKS[step]*envelope*
                            Math.sin(2*Math.PI*(channel==0?1600:2400)*n/48000));
                    }
                }
                if (track.write(pcm,0,pcm.length)!=pcm.length) throw new IllegalStateException("Audiofehler");
            }
            android.os.SystemClock.sleep(130);
            if (track.getPlaybackHeadPosition()<215*480) throw new IllegalStateException("Wiedergabe unvollständig");
        } finally {
            track.release();
        }
    }
}
