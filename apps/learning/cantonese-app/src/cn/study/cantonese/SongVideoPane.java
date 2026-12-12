package cn.study.cantonese;

import android.content.Context;
import android.graphics.Matrix;
import android.graphics.SurfaceTexture;
import android.media.AudioAttributes;
import android.media.MediaPlayer;
import android.net.Uri;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.view.Surface;
import android.view.TextureView;
import android.view.View;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.SeekBar;
import android.widget.TextView;

import java.io.IOException;
import java.io.File;
import java.io.FileInputStream;
import java.util.Locale;

/** Plays a regular local copy of the original MP4 and reports its position to the lyrics page. */
final class SongVideoPane extends LinearLayout implements TextureView.SurfaceTextureListener {
    interface Listener {
        void update(int duration, int position, String event, String detail);
    }

    private final String song;
    private final Uri chosenVideo;
    private final Listener listener;
    private final TextureView picture;
    private final Button toggle;
    private final SeekBar timeline;
    private final TextView clock;
    private final Handler main = new Handler(Looper.getMainLooper());
    private final Runnable tick = () -> updatePosition("time");
    private final Runnable prepareTimeout = () -> fail("准备超时", new IOException("Video preparation timed out"));
    private MediaPlayer player;
    private Surface surface;
    private boolean closed, ready, playRequested, dragging, seeking, ended;
    private int loadGeneration;
    private int duration, position, resumePosition, videoWidth, videoHeight;
    private int pendingSeek = -1;

    SongVideoPane(Context context, String song, Uri chosenVideo, Listener listener) {
        super(context);
        this.song = song;
        this.chosenVideo = chosenVideo;
        this.listener = listener;
        setOrientation(VERTICAL);

        FrameLayout stage = new FrameLayout(context) {
            @Override protected void onMeasure(int widthSpec, int heightSpec) {
                int width = View.MeasureSpec.getSize(widthSpec);
                int cap = dp(Math.max(75, getResources().getConfiguration().screenHeightDp * 38 / 100));
                int height = Math.min(width * 9 / 16, cap);
                super.onMeasure(widthSpec, View.MeasureSpec.makeMeasureSpec(height, View.MeasureSpec.EXACTLY));
            }
        };
        stage.setBackgroundColor(0xff101116);
        picture = new TextureView(context);
        picture.setSurfaceTextureListener(this);
        stage.addView(picture, new FrameLayout.LayoutParams(-1, -1));
        addView(stage, new LayoutParams(-1, -2));

        LinearLayout controls = new LinearLayout(context);
        controls.setGravity(android.view.Gravity.CENTER_VERTICAL);
        controls.setPadding(dp(8), 0, dp(12), 0);
        toggle = new Button(context);
        toggle.setText("准备中");
        toggle.setEnabled(false);
        toggle.setOnClickListener(view -> {
            if (playRequested) pause();
            else if (ended) seek(0, true);
            else {
                playRequested = true;
                if (!seeking) applyPlayback("time");
            }
        });
        controls.addView(toggle, new LayoutParams(-2, -2));
        clock = new TextView(context);
        clock.setText("00:00 / 00:00");
        timeline = new SeekBar(context);
        timeline.setContentDescription("视频进度");
        timeline.setEnabled(false);
        timeline.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
            @Override public void onStartTrackingTouch(SeekBar bar) { dragging = true; }
            @Override public void onStopTrackingTouch(SeekBar bar) {
                dragging = false;
                seek(bar.getProgress(), false);
            }
            @Override public void onProgressChanged(SeekBar bar, int value, boolean fromUser) {
                if (!fromUser) return;
                clock.setText(format(value) + " / " + format(duration));
                if (!dragging) seek(value, false);
            }
        });
        controls.addView(timeline, new LayoutParams(0, dp(48), 1));
        controls.addView(clock, new LayoutParams(-2, -2));
        addView(controls, new LayoutParams(-1, -2));
    }

    private int dp(int value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }

    private static String format(int millis) {
        int seconds = millis / 1000;
        return String.format(Locale.ROOT, "%02d:%02d", seconds / 60, seconds % 60);
    }

    @Override public void onSurfaceTextureAvailable(SurfaceTexture texture, int width, int height) {
        if (closed) return;
        toggle.setText("读取视频");
        surface = new Surface(texture);
        int generation = ++loadGeneration;
        new Thread(() -> {
            try {
                File file = chosenVideo == null ? SongVideoFiles.original(getContext(), song) : null;
                main.post(() -> {
                    if (!closed && generation == loadGeneration) prepare(file);
                });
            } catch (IOException | RuntimeException error) {
                main.post(() -> {
                        if (!closed && generation == loadGeneration) {
                            fail("包内视频读取失败（" + error.getClass().getSimpleName() + "）", error);
                        }
                });
            }
        }, "YueVideoFile").start();
    }

    private void prepare(File file) {
        try {
            MediaPlayer media = new MediaPlayer();
            player = media;
            media.setAudioAttributes(new AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_MEDIA)
                    .setContentType(AudioAttributes.CONTENT_TYPE_MUSIC)
                    .build());
            if (chosenVideo != null) {
                media.setDataSource(getContext(), chosenVideo);
            } else {
                try (FileInputStream input = new FileInputStream(file)) {
                    media.setDataSource(input.getFD());
                }
            }
            media.setSurface(surface);
            media.setOnVideoSizeChangedListener((source, w, h) -> {
                if (player != source) return;
                videoWidth = w;
                videoHeight = h;
                fitPicture();
            });
            media.setOnPreparedListener(source -> {
                if (player != source) return;
                main.removeCallbacks(prepareTimeout);
                duration = source.getDuration();
                ready = true;
                timeline.setMax(duration);
                timeline.setEnabled(true);
                toggle.setEnabled(true);
                toggle.setText("播放");
                listener.update(duration, resumePosition, "ready", "");
                if (resumePosition > 0) seek(resumePosition, playRequested);
                else applyPlayback("time");
            });
            media.setOnSeekCompleteListener(source -> {
                if (player != source) return;
                seeking = false;
                if (pendingSeek >= 0) startSeek();
                else applyPlayback("seek");
            });
            media.setOnCompletionListener(source -> {
                if (player != source || seeking) return;
                ended = true;
                playRequested = false;
                updatePosition("time");
            });
            media.setOnErrorListener((source, what, extra) -> {
                if (player == source) fail("系统播放器 " + what + "/" + extra,
                        new IOException("MediaPlayer error " + what + "/" + extra));
                return true;
            });
            media.prepareAsync();
            main.postDelayed(prepareTimeout, 12000);
        } catch (IOException | RuntimeException error) {
            fail((chosenVideo == null ? "包内视频" : "所选视频") + "读取失败（"
                    + error.getClass().getSimpleName() + "）", error);
        }
    }

    void seek(int millis, boolean play) {
        if (!ready) return;
        if (play) playRequested = true;
        pendingSeek = Math.max(0, Math.min(millis, duration));
        ended = false;
        if (!seeking) startSeek();
    }

    private void startSeek() {
        seeking = true;
        int target = pendingSeek;
        pendingSeek = -1;
        try {
            player.seekTo(target, MediaPlayer.SEEK_CLOSEST);
        } catch (RuntimeException error) {
            fail("视频跳转失败", error);
        }
    }

    void pause() {
        playRequested = false;
        if (ready) applyPlayback("time");
    }

    private void applyPlayback(String event) {
        try {
            boolean playing = player.isPlaying();
            if (playRequested && !playing && !seeking) player.start();
            else if (!playRequested && playing) player.pause();
            if (!seeking) updatePosition(event);
        } catch (RuntimeException error) {
            fail("系统播放失败", error);
        }
    }

    private void updatePosition(String event) {
        main.removeCallbacks(tick);
        if (!ready || seeking) return;
        try {
            position = ended ? duration : player.getCurrentPosition();
            boolean playing = player.isPlaying();
            toggle.setText(playRequested ? "暂停" : "播放");
            if (!dragging) {
                timeline.setProgress(position);
                clock.setText(format(position) + " / " + format(duration));
            }
            listener.update(duration, position, event, "");
            if (playing || playRequested) main.postDelayed(tick, 200);
        } catch (RuntimeException error) {
            fail("播放进度读取失败", error);
        }
    }

    private void fitPicture() {
        int width = picture.getWidth(), height = picture.getHeight();
        if (width == 0 || height == 0 || videoWidth == 0 || videoHeight == 0) return;
        float fit = Math.min(width / (float) videoWidth, height / (float) videoHeight);
        Matrix matrix = new Matrix();
        matrix.setScale(fit * videoWidth / width, fit * videoHeight / height, width / 2f, height / 2f);
        picture.setTransform(matrix);
    }

    @Override public void onSurfaceTextureSizeChanged(SurfaceTexture texture, int width, int height) { fitPicture(); }
    @Override public void onSurfaceTextureUpdated(SurfaceTexture texture) {}

    @Override public boolean onSurfaceTextureDestroyed(SurfaceTexture texture) {
        resumePosition = position;
        release();
        return true;
    }

    void close() {
        closed = true;
        release();
    }

    private void fail(String detail, Exception error) {
        Log.w("YueVideo", "Could not play " + song, error);
        if (closed) return;
        resumePosition = position;
        releasePlayer();
        toggle.setText("播放失败");
        listener.update(0, position, "error", detail);
    }

    private void release() {
        loadGeneration++;
        releasePlayer();
        if (surface != null) {
            surface.release();
            surface = null;
        }
    }

    private void releasePlayer() {
        main.removeCallbacks(tick);
        main.removeCallbacks(prepareTimeout);
        ready = playRequested = seeking = ended = dragging = false;
        pendingSeek = -1;
        toggle.setEnabled(false);
        timeline.setEnabled(false);
        MediaPlayer oldPlayer = player;
        player = null;
        if (oldPlayer != null) oldPlayer.release();
    }
}
