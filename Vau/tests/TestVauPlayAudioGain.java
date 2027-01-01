import net.prototux.aare.vauplay.VauPlayAudioGain;

public final class TestVauPlayAudioGain {
    private static byte[] makeSine(int samples, int amplitude, double freqHz, int rate) {
        byte[] buf = new byte[samples * 2];
        for (int i = 0; i < samples; i++) {
            short s = (short) Math.round(amplitude * Math.sin(2.0 * Math.PI * freqHz * i / rate));
            buf[i * 2] = (byte) (s & 0xFF);
            buf[i * 2 + 1] = (byte) ((s >> 8) & 0xFF);
        }
        return buf;
    }

    private static int peakAbs(byte[] buf) {
        int m = 0;
        for (int i = 0; i + 1 < buf.length; i += 2) {
            int s = (short) ((buf[i] & 0xFF) | (buf[i + 1] << 8));
            int a = Math.abs(s);
            if (a > m) m = a;
        }
        return m;
    }

    private static void check(boolean cond, String msg) {
        if (!cond) {
            throw new AssertionError("FAIL: " + msg);
        }
        System.out.println("[PASS] " + msg);
    }

    public static void main(String[] args) {
        int rate = 48000;
        int n = 480; // 10ms chunk

        // 1. 0 dB must be bit-exact passthrough
        byte[] b0 = makeSine(n, 4000, 1000, rate);
        byte[] b0Copy = b0.clone();
        float[] env = new float[]{1.0f};
        float g0 = VauPlayAudioGain.processBuffer(b0, 0, b0.length, 0, env);
        check(g0 == 1.0f && java.util.Arrays.equals(b0, b0Copy), "0 dB is bit-exact passthrough");

        // 2. Silence stays silence (0 peak) even at +6 dB
        byte[] sil = new byte[n * 2];
        float[] envS = new float[]{1.0f};
        VauPlayAudioGain.processBuffer(sil, 0, sil.length, 6, envS);
        check(peakAbs(sil) == 0, "Silence stays strictly 0 at +6 dB");

        // 3. Quiet signal (amp=2000) settles to exact +3 dB (~1.4125x) and +6 dB (~1.9953x)
        float[] env3 = new float[]{1.0f};
        for (int k = 0; k < 60; k++) {
            byte[] q = makeSine(n, 2000, 1000, rate);
            VauPlayAudioGain.processBuffer(q, 0, q.length, 3, env3);
        }
        byte[] q3 = makeSine(n, 2000, 1000, rate);
        float g3 = VauPlayAudioGain.processBuffer(q3, 0, q3.length, 3, env3);
        double db3 = 20.0 * Math.log10(peakAbs(q3) / 2000.0);
        check(Math.abs(db3 - 3.0) < 0.1, String.format("+3 dB quiet boost exact: %.2f dB (gain=%.4f, peak=%d)", db3, g3, peakAbs(q3)));

        float[] env6 = new float[]{1.0f};
        for (int k = 0; k < 60; k++) {
            byte[] q = makeSine(n, 2000, 1000, rate);
            VauPlayAudioGain.processBuffer(q, 0, q.length, 6, env6);
        }
        byte[] q6 = makeSine(n, 2000, 1000, rate);
        float g6 = VauPlayAudioGain.processBuffer(q6, 0, q6.length, 6, env6);
        double db6 = 20.0 * Math.log10(peakAbs(q6) / 2000.0);
        check(Math.abs(db6 - 6.0) < 0.1, String.format("+6 dB quiet boost exact: %.2f dB (gain=%.4f, peak=%d)", db6, g6, peakAbs(q6)));

        // 4. Loud signal (amp=24000) auto-reduces boost immediately (instant attack!) and never clips
        byte[] loud = makeSine(n, 24000, 1000, rate);
        float gLoud = VauPlayAudioGain.processBuffer(loud, 0, loud.length, 6, env6);
        int pLoud = peakAbs(loud);
        check(gLoud < 1.25f && gLoud >= 1.0f, String.format("Auto-ducked on loud peak (24000): gain=%.4f (<1.25x)", gLoud));
        check(pLoud <= 29000, String.format("Loud peak stays under ceiling: %d <= 29000", pLoud));

        // 5. Full-scale signal (amp=32767) clamps safely at 0 dB gain with zero wrap-around
        byte[] full = makeSine(n, 32767, 1000, rate);
        float gFull = VauPlayAudioGain.processBuffer(full, 0, full.length, 6, env6);
        int pFull = peakAbs(full);
        check(gFull == 1.0f && pFull <= 32767 && pFull >= 27000, String.format("Full-scale safe (no attenuation below 0dB, no clip): gain=%.2f peak=%d", gFull, pFull));

        // 6. Smooth release after loud signal back toward +6 dB on quiet signal
        byte[] quietAfter = makeSine(n, 2000, 1000, rate);
        float gRec1 = VauPlayAudioGain.processBuffer(quietAfter, 0, quietAfter.length, 6, env6);
        check(gRec1 > 1.0f && gRec1 < 1.5f, String.format("Smooth release starts gently: gain=%.4f", gRec1));
        for (int k = 0; k < 50; k++) {
            byte[] q = makeSine(n, 2000, 1000, rate);
            gRec1 = VauPlayAudioGain.processBuffer(q, 0, q.length, 6, env6);
        }
        check(gRec1 > 1.98f, String.format("Smooth release recovers fully to +6 dB: gain=%.4f", gRec1));

        // 7. Extreme Short.MIN_VALUE (-32768) never overflows
        byte[] minBuf = new byte[]{(byte) 0x00, (byte) 0x80, (byte) 0xFF, (byte) 0x7F};
        VauPlayAudioGain.processBuffer(minBuf, 0, 4, 6, new float[]{1.995f});
        int s0 = (short) ((minBuf[0] & 0xFF) | (minBuf[1] << 8));
        int s1 = (short) ((minBuf[2] & 0xFF) | (minBuf[3] << 8));
        check(s0 < 0 && s1 > 0 && s0 >= -32768 && s1 <= 32767, "Short.MIN_VALUE / MAX_VALUE sign preserved, zero wrap-around");

        System.out.println("ALL DSP UNIT TESTS PASSED.");
    }
}
