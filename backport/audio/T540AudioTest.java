import android.media.AudioAttributes;
import android.media.AudioDeviceInfo;
import android.media.AudioFormat;
import android.media.AudioTrack;
import android.os.SystemClock;

// Android media path only. No stream volume changes, no mixer writes.
public final class T540AudioTest {
    private static final int RATE = 48000;

    public static void main(String[] args) throws Exception {
        if (args.length != 1 || !(args[0].equals("silence") || args[0].equals("stereo")
                || args[0].equals("stereo12") || args[0].equals("midband")))
            throw new IllegalArgumentException("silence, stereo, stereo12 or midband");
        boolean tones = !args[0].equals("silence");
        final boolean midband = args[0].equals("midband");
        final int peak = (midband || args[0].equals("stereo12")) ? 3981 : 1000;
        AudioTrack track = new AudioTrack.Builder()
            .setAudioAttributes(new AudioAttributes.Builder()
                .setUsage(AudioAttributes.USAGE_MEDIA).setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build())
            .setAudioFormat(new AudioFormat.Builder().setSampleRate(RATE)
                .setChannelMask(AudioFormat.CHANNEL_OUT_STEREO).setEncoding(AudioFormat.ENCODING_PCM_16BIT).build())
            .setBufferSizeInBytes(RATE / 2).setTransferMode(AudioTrack.MODE_STREAM).build();
        try {
            track.play();
            short[] pcm = new short[960];
            for (int block = 0; block < (tones ? 260 : 550); block++) {
                java.util.Arrays.fill(pcm, (short) 0);
                if (block == 50 || block == 145) {
                    AudioDeviceInfo device = track.getRoutedDevice();
                    if (device == null || device.getType() != AudioDeviceInfo.TYPE_BUILTIN_SPEAKER)
                        throw new IllegalStateException("no internal speaker route");
                    System.out.println("speaker frame=" + track.getPlaybackHeadPosition());
                }
                int channel = block >= 145 ? 1 : 0;
                int t = block - (channel == 0 ? 75 : 175);
                if (tones && t >= 0 && t < 40) {
                    int hz = midband ? (channel == 0 ? 1600 : 2400) : (channel == 0 ? 660 : 880);
                    for (int i = 0; i < 480; i++) {
                        int n = t * 480 + i;
                        double envelope = Math.min(1.0, Math.min(n, 19199 - n) / 960.0);
                        pcm[2*i+channel] = (short)(peak * envelope *
                            Math.sin(2 * Math.PI * hz * n / RATE));
                    }
                }
                if (track.write(pcm, 0, pcm.length) != pcm.length)
                    throw new IllegalStateException("short PCM write");
            }
            SystemClock.sleep(130);
            System.out.println("played frames=" + track.getPlaybackHeadPosition() +
                " underruns=" + track.getUnderrunCount());
            track.stop();
        } finally {
            track.release();
        }
        System.exit(0);
    }
}
