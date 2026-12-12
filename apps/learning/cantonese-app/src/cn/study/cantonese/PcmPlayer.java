package cn.study.cantonese;

import android.media.AudioAttributes;
import android.media.AudioFormat;
import android.media.AudioTrack;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.util.Log;

import java.io.IOException;
import java.io.InputStream;
import java.util.Arrays;

final class PcmPlayer {
    static final int RATE = 24000;
    private static final int STALL_MS = 2000;
    private static final String TAG = "YueAudio";
    private final Handler main = new Handler(Looper.getMainLooper());
    private Thread current;

    interface Source {
        InputStream open() throws IOException;
    }

    // Playback requests and completion callbacks are serialized on the UI thread.
    void play(Source source, boolean muLaw, Runnable finished, Runnable failed) {
        stop();
        Thread job = new Thread(() -> {
            Thread worker = Thread.currentThread();
            Runnable result = finished;
            try (InputStream input = source.open()) {
                stream(input, muLaw);
            } catch (InterruptedException cancelled) {
                return;
            } catch (IOException | RuntimeException error) {
                Log.w(TAG, "PCM playback failed", error);
                result = failed;
            }
            Runnable callback = result;
            main.post(() -> {
                if (current != worker) return;
                current = null;
                if (callback != null) callback.run();
            });
        }, "YuePcmPlayer");
        current = job;
        job.start();
    }

    void stop() {
        if (current != null) {
            current.interrupt();
            current = null;
        }
    }

    private static void stream(InputStream input, boolean muLaw) throws IOException, InterruptedException {
        int minimum = AudioTrack.getMinBufferSize(RATE, AudioFormat.CHANNEL_OUT_MONO, AudioFormat.ENCODING_PCM_16BIT);
        if (minimum <= 0) throw new IOException("PCM output format unavailable");
        AudioTrack track = new AudioTrack.Builder()
                .setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA)
                        .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build())
                .setAudioFormat(new AudioFormat.Builder().setSampleRate(RATE)
                        .setChannelMask(AudioFormat.CHANNEL_OUT_MONO)
                        .setEncoding(AudioFormat.ENCODING_PCM_16BIT).build())
                .setTransferMode(AudioTrack.MODE_STREAM)
                .setBufferSizeInBytes(Math.max(minimum, RATE / 5))
                .build();
        try {
            if (track.getState() != AudioTrack.STATE_INITIALIZED) throw new IOException("PCM output not initialized");
            track.play();
            byte[] bytes = new byte[4096];
            short[] samples = new short[bytes.length];
            int frames = 0;
            int count;
            while ((count = input.read(bytes)) != -1) {
                int sampleCount = decode(input, bytes, count, samples, muLaw);
                write(track, samples, sampleCount);
                frames += sampleCount;
            }
            if (frames == 0) throw new IOException("Empty PCM clip");
            // Some output devices wait for a full buffer before starting a short clip.
            int padding = track.getBufferSizeInFrames() - frames;
            if (padding > 0) {
                Arrays.fill(samples, (short) 0);
                while (padding > 0) {
                    int countToWrite = Math.min(padding, samples.length);
                    write(track, samples, countToWrite);
                    frames += countToWrite;
                    padding -= countToWrite;
                }
            }
            int remaining = Math.max(0, frames - track.getPlaybackHeadPosition());
            long deadline = SystemClock.elapsedRealtime() + remaining * 1000L / RATE + STALL_MS;
            while (track.getPlaybackHeadPosition() < frames) {
                if (SystemClock.elapsedRealtime() >= deadline) throw new IOException("PCM output stalled");
                Thread.sleep(15);
            }
        } finally {
            track.release();
        }
    }

    private static int decode(InputStream input, byte[] bytes, int count, short[] samples, boolean muLaw)
            throws IOException {
        if (muLaw) {
            for (int index = 0; index < count; index++) {
                int bits = (bytes[index] & 255) ^ 255;
                int magnitude = (((bits & 15) << 3) + 132) << ((bits >> 4) & 7);
                samples[index] = (short) ((bits & 128) != 0 ? 132 - magnitude : magnitude - 132);
            }
            return count;
        }
        for (int index = 0; index < count / 2; index++) {
            samples[index] = (short) ((bytes[index * 2] & 255) | (bytes[index * 2 + 1] << 8));
        }
        if (count % 2 != 0) {
            int high = input.read();
            if (high == -1) throw new IOException("Incomplete PCM sample");
            samples[count / 2] = (short) ((bytes[count - 1] & 255) | (high << 8));
        }
        return (count + 1) / 2;
    }

    private static void write(AudioTrack track, short[] samples, int length) throws IOException, InterruptedException {
        int offset = 0;
        long deadline = SystemClock.elapsedRealtime() + STALL_MS;
        while (offset < length) {
            if (Thread.interrupted()) throw new InterruptedException();
            int count = track.write(samples, offset, length - offset, AudioTrack.WRITE_NON_BLOCKING);
            if (count < 0) throw new IOException("PCM output write error " + count);
            if (count == 0) {
                if (SystemClock.elapsedRealtime() >= deadline) throw new IOException("PCM output buffer stalled");
                Thread.sleep(10);
                continue;
            }
            offset += count;
            deadline = SystemClock.elapsedRealtime() + STALL_MS;
        }
    }
}
