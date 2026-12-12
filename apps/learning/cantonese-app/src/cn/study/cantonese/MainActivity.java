package cn.study.cantonese;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.content.res.AssetFileDescriptor;
import android.graphics.Color;
import android.graphics.Insets;
import android.media.AudioAttributes;
import android.media.AudioManager;
import android.media.MediaPlayer;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.util.Base64;
import android.util.Log;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.webkit.JavascriptInterface;
import android.webkit.WebResourceRequest;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.Toast;
import org.json.JSONObject;

import java.io.ByteArrayInputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.RandomAccessFile;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;

public final class MainActivity extends Activity {
    private static final String START_URL = "file:///android_asset/index.html";
    private static final String TAG = "YueAudio";
    private static final int PICK_SONG_VIDEO = 4401;
    private SharedPreferences preferences;
    private WebView web;
    private LinearLayout content;
    private SongVideoPane videoPane;
    private int videoSession;
    private int externalVideoRequest;
    private int currentSongSession;
    private String currentSong;
    private Uri selectedSongVideo;
    private int videoPickSession;
    private PcmPlayer pcm;
    private MediaPlayer player;
    private MicrosoftSpeech.Request onlineRequest;
    private int onlineSession;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        preferences = getSharedPreferences("yuechuang", MODE_PRIVATE);
        pcm = new PcmPlayer();
        FrameLayout frame = new FrameLayout(this);
        frame.setBackgroundColor(Color.rgb(246, 248, 243));
        web = new WebView(this);
        web.setBackgroundColor(Color.rgb(246, 248, 243));
        web.getSettings().setJavaScriptEnabled(true);
        web.getSettings().setMediaPlaybackRequiresUserGesture(false);
        web.getSettings().setAllowFileAccess(false);
        web.getSettings().setAllowContentAccess(false);
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                return !START_URL.equals(request.getUrl().toString());
            }

        });
        web.addJavascriptInterface(new Bridge(), "YueNative");
        content = new LinearLayout(this);
        content.setOrientation(LinearLayout.VERTICAL);
        content.addView(web, new LinearLayout.LayoutParams(-1, 0, 1));
        frame.addView(content, new FrameLayout.LayoutParams(-1, -1));
        setContentView(frame);
        if (Build.VERSION.SDK_INT >= 30) {
            getWindow().setDecorFitsSystemWindows(false);
            getWindow().setStatusBarColor(Color.TRANSPARENT);
            getWindow().setNavigationBarColor(Color.TRANSPARENT);
            int lightBars = WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS
                    | WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS;
            WindowInsetsController controller = getWindow().getInsetsController();
            if (controller != null) controller.setSystemBarsAppearance(lightBars, lightBars);
            frame.setOnApplyWindowInsetsListener((view, insets) -> {
                Insets bars = insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
                frame.setPadding(bars.left, bars.top, bars.right, bars.bottom);
                return WindowInsets.CONSUMED;
            });
            frame.requestApplyInsets();
        }
        web.loadUrl(START_URL);
    }

    private void eval(String script) {
        if (web != null) web.evaluateJavascript(script, null);
    }

    private boolean mediaMuted() {
        AudioManager audio = getSystemService(AudioManager.class);
        return audio != null && (audio.isStreamMute(AudioManager.STREAM_MUSIC)
                || audio.getStreamVolume(AudioManager.STREAM_MUSIC) == 0);
    }

    private void playPcm(PcmPlayer.Source source, boolean muLaw, Runnable finished, Runnable failed) {
        if (web == null) return;
        stopAudio();
        if (mediaMuted()) {
            Toast.makeText(this, "媒体已静音，请按音量加键调高。", Toast.LENGTH_SHORT).show();
        }
        pcm.play(source, muLaw, finished, failed);
    }

    private void testAudio() {
        int frames = PcmPlayer.RATE / 2;
        ByteBuffer tone = ByteBuffer.allocate(frames * 2).order(ByteOrder.LITTLE_ENDIAN);
        for (int frame = 0; frame < frames; frame++) {
            double fade = Math.min(1, Math.min(frame, frames - 1 - frame) / (PcmPlayer.RATE * 0.02));
            tone.putShort((short) (9000 * fade * Math.sin(2 * Math.PI * 523.25 * frame / PcmPlayer.RATE)));
        }
        playPcm(() -> new ByteArrayInputStream(tone.array()), false, () -> {
            if (!mediaMuted()) {
                AudioManager audio = getSystemService(AudioManager.class);
                String message = "测试音已播放";
                if (audio != null) {
                    message += " · 媒体音量 " + audio.getStreamVolume(AudioManager.STREAM_MUSIC)
                            + "/" + audio.getStreamMaxVolume(AudioManager.STREAM_MUSIC);
                }
                Toast.makeText(this, message, Toast.LENGTH_SHORT).show();
            }
        }, () -> Toast.makeText(this, "系统未能播放测试音。", Toast.LENGTH_SHORT).show());
    }

    private void playAudio(String cardId, boolean fromCache) {
        if (web == null) return;
        stopAudio();
        try {
            MediaPlayer clip = new MediaPlayer();
            player = clip;
            clip.setAudioAttributes(new AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_MEDIA)
                    .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                    .build());
            String asset = "audio/" + cardId + ".mp3";
            if (fromCache) {
                File cached = new File(getCacheDir(), "current-yue-audio.mp3");
                try (InputStream input = getAssets().open(asset); FileOutputStream output = new FileOutputStream(cached)) {
                    byte[] buffer = new byte[8192];
                    int count;
                    while ((count = input.read(buffer)) != -1) output.write(buffer, 0, count);
                }
                try (FileInputStream input = new FileInputStream(cached)) {
                    clip.setDataSource(input.getFD());
                }
            } else {
                try (AssetFileDescriptor file = getAssets().openFd(asset)) {
                    clip.setDataSource(file.getFileDescriptor(), file.getStartOffset(), file.getLength());
                }
            }
            clip.setOnPreparedListener(ready -> {
                if (player == ready) {
                    try {
                        ready.start();
                    } catch (IllegalStateException error) {
                        Log.w(TAG, "Unable to start " + cardId, error);
                        audioError(cardId, fromCache);
                    }
                }
            });
            clip.setOnCompletionListener(done -> {
                if (player == done) stopAudio();
            });
            clip.setOnErrorListener((failed, what, extra) -> {
                if (player == failed) {
                    Log.w(TAG, "Playback failed for " + cardId + " (" + what + ", " + extra + ")");
                    audioError(cardId, fromCache);
                }
                return true;
            });
            clip.prepareAsync();
        } catch (IOException | RuntimeException error) {
            Log.w(TAG, "Unable to load " + cardId, error);
            audioError(cardId, fromCache);
        }
    }

    private void audioError(String cardId, boolean fromCache) {
        stopAudio();
        if (fromCache) eval("window.yueAudioFailed && window.yueAudioFailed('" + cardId + "')");
        else playAudio(cardId, true);
    }

    private void stopAudio() {
        if (onlineRequest != null) {
            onlineRequest.cancel();
            onlineRequest = null;
        }
        onlineSession++;
        pcm.stop();
        MediaPlayer clip = player;
        player = null;
        if (clip != null) clip.release();
    }

    private void onlineResult(int requestId, boolean success, String message, boolean cached) {
        eval("window.yueMicrosoftResult && window.yueMicrosoftResult(" + requestId + "," + success
                + "," + JSONObject.quote(message) + "," + cached + ")");
    }

    private void playMicrosoft(int requestId, String text, String voice, String speed) {
        if (web == null) return;
        stopAudio();
        final int session = onlineSession;
        final MicrosoftSpeech.Request request = new MicrosoftSpeech.Request();
        onlineRequest = request;
        new Thread(() -> {
            try {
                MicrosoftSpeech.Result result = MicrosoftSpeech.synthesize(
                        new File(getCacheDir(), "microsoft-speech"), text, voice, speed, request);
                runOnUiThread(() -> {
                    if (web == null || session != onlineSession || request.cancelled) return;
                    onlineRequest = null;
                    try {
                        MediaPlayer clip = new MediaPlayer();
                        player = clip;
                        clip.setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA)
                                .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build());
                        clip.setDataSource(result.file.getAbsolutePath());
                        clip.setOnPreparedListener(prepared -> {
                            if (player != prepared || session != onlineSession) return;
                            prepared.start();
                            onlineResult(requestId, true, "", result.cached);
                        });
                        clip.setOnCompletionListener(done -> {
                            if (player == done) { player = null; done.release(); }
                        });
                        clip.setOnErrorListener((failed, what, extra) -> {
                            if (player == failed && session == onlineSession) {
                                player = null; failed.release(); result.file.delete();
                                onlineResult(requestId, false, "在线音频无法播放，请重试。", false);
                            }
                            return true;
                        });
                        clip.prepareAsync();
                    } catch (IOException | RuntimeException error) {
                        stopAudio();
                        onlineResult(requestId, false, "手机无法播放在线语音，请重试。", false);
                    }
                });
            } catch (Exception error) {
                Log.w(TAG, "Microsoft synthesis failed", error);
                runOnUiThread(() -> {
                    if (web == null || session != onlineSession || request.cancelled) return;
                    onlineRequest = null;
                    onlineResult(requestId, false, error.getMessage() == null ? "在线合成失败，请检查网络。" : error.getMessage(), false);
                });
            }
        }, "YueMicrosoft").start();
    }

    private void closeSongVideo() {
        if (videoPane == null) return;
        videoPane.close();
        content.removeView(videoPane);
        videoPane = null;
        videoSession = 0;
    }

    @Override protected void onPause() {
        externalVideoRequest = 0;
        stopAudio();
        if (videoPane != null) videoPane.pause();
        if (web != null) web.onPause();
        super.onPause();
    }

    @Override protected void onResume() {
        super.onResume();
        setVolumeControlStream(AudioManager.STREAM_MUSIC);
        if (web != null) web.onResume();
    }

    @Override public void onBackPressed() {
        eval("window.yueBack ? window.yueBack() : YueNative.closeApp()");
    }

    @Override protected void onDestroy() {
        externalVideoRequest = 0;
        stopAudio();
        closeSongVideo();
        if (web != null) {
            web.removeJavascriptInterface("YueNative");
            web.destroy();
            web = null;
        }
        super.onDestroy();
    }

    @Override protected void onActivityResult(int request, int result, Intent data) {
        super.onActivityResult(request, result, data);
        if (request != PICK_SONG_VIDEO) return;
        int session = videoPickSession;
        videoPickSession = 0;
        if (web == null || session == 0 || session != currentSongSession) return;
        Uri uri = data == null ? null : data.getData();
        if (result != RESULT_OK || uri == null) {
            songPickerResult(session, false, "");
            return;
        }
        if (!"content".equals(uri.getScheme())) {
            songPickerResult(session, false, "请选择手机中的 MP4 文件。");
            return;
        }
        selectedSongVideo = uri;
        songPickerResult(session, true, "");
        showSongVideo(session, currentSong, uri);
    }

    private void showSongVideo(int session, String name, Uri source) {
        closeSongVideo();
        stopAudio();
        videoSession = session;
        videoPane = new SongVideoPane(this, name, source, (duration, position, event, detail) -> {
            if (videoSession != session) return;
            eval("window.yueSongVideoUpdate && window.yueSongVideoUpdate(" + session
                    + "," + duration + "," + position + ",'" + event + "'," + JSONObject.quote(detail) + ")");
        });
        content.addView(videoPane, 0, new LinearLayout.LayoutParams(-1, -2));
    }

    private void songPickerResult(int session, boolean selected, String message) {
        eval("window.yueSongPickerResult && window.yueSongPickerResult(" + session
                + "," + selected + "," + JSONObject.quote(message) + ")");
    }

    public final class Bridge {
        @JavascriptInterface public void speakMicrosoft(int requestId, String text, String voice, String speed) {
            if (requestId <= 0 || text == null || text.length() > 1200) return;
            runOnUiThread(() -> playMicrosoft(requestId, text, voice, speed));
        }

        @JavascriptInterface public void cancelMicrosoft() {
            runOnUiThread(MainActivity.this::stopAudio);
        }

        @JavascriptInterface public void pickSongVideo(int session, String name) {
            runOnUiThread(() -> {
                if (web == null || videoPickSession != 0 || session != currentSongSession
                        || !java.util.Objects.equals(name, currentSong)) return;
                Intent picker = new Intent(Intent.ACTION_OPEN_DOCUMENT).setType("video/mp4");
                picker.addCategory(Intent.CATEGORY_OPENABLE);
                picker.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                try {
                    videoPickSession = session;
                    startActivityForResult(picker, PICK_SONG_VIDEO);
                } catch (ActivityNotFoundException | SecurityException error) {
                    videoPickSession = 0;
                    songPickerResult(session, false, "手机无法打开文件选择器。");
                }
            });
        }

        @JavascriptInterface public void openSongInPhonePlayer(int session, String name) {
            if (session <= 0 || SongVideoFiles.filename(name) == null) return;
            runOnUiThread(() -> {
                if (web == null || externalVideoRequest == session) return;
                externalVideoRequest = session;
                stopAudio();
                if (videoPane != null) videoPane.pause();
                if (currentSongSession == session && selectedSongVideo != null) {
                    launchPhonePlayer(session, name, selectedSongVideo);
                    return;
                }
                new Thread(() -> {
                    try {
                        SongVideoFiles.original(MainActivity.this, name);
                        runOnUiThread(() -> launchPhonePlayer(session, name, SongVideoProvider.uri(MainActivity.this, name)));
                    } catch (IOException | RuntimeException error) {
                        Log.w("YueVideo", "Could not prepare the original file for the phone player", error);
                        runOnUiThread(() -> {
                            if (externalVideoRequest != session) return;
                            externalVideoRequest = 0;
                            phonePlayerResult(session, "无法读取包内原始视频（"
                                    + error.getClass().getSimpleName() + "）。可选择手机里的 MP4。");
                        });
                    }
                }, "YuePhonePlayer").start();
            });
        }

        @JavascriptInterface public void cancelPhonePlayer(int session) {
            runOnUiThread(() -> {
                if (externalVideoRequest == session) externalVideoRequest = 0;
                if (currentSongSession == session) {
                    currentSongSession = 0;
                    currentSong = null;
                    selectedSongVideo = null;
                }
            });
        }

        @JavascriptInterface public String readSongVideo(String name, int offset) {
            if (offset < 0 || !("qianqian".equals(name) || "lost-song".equals(name))) return null;
            try (RandomAccessFile file = new RandomAccessFile(SongVideoFiles.compatibility(MainActivity.this, name), "r")) {
                long size = file.length();
                if (offset >= size) return "";
                byte[] bytes = new byte[(int) Math.min(256 * 1024, size - offset)];
                file.seek(offset);
                file.readFully(bytes);
                return Base64.encodeToString(bytes, Base64.NO_WRAP);
            } catch (IOException | RuntimeException error) {
                Log.w("YueVideo", "Could not read compatibility video " + name, error);
                return null;
            }
        }

        @JavascriptInterface public boolean openSongVideo(int session, String name) {
            if (session <= 0 || !("qianqian".equals(name) || "lost-song".equals(name))) return false;
            runOnUiThread(() -> {
                if (web == null) return;
                currentSongSession = session;
                currentSong = name;
                selectedSongVideo = null;
                showSongVideo(session, name, null);
            });
            return true;
        }

        @JavascriptInterface public void seekSongVideo(int session, int millis) {
            runOnUiThread(() -> {
                if (videoPane != null && session == videoSession) videoPane.seek(millis, true);
            });
        }

        @JavascriptInterface public void closeSongVideo(int session) {
            runOnUiThread(() -> {
                if (videoPane != null && session == videoSession) MainActivity.this.closeSongVideo();
            });
        }

        @JavascriptInterface public String appVersion() {
            try {
                return getPackageManager().getPackageInfo(getPackageName(), 0).versionName;
            } catch (PackageManager.NameNotFoundException error) {
                return "";
            }
        }

        @JavascriptInterface public String readProgress() {
            return preferences.getString("progress", "{}");
        }

        @JavascriptInterface public boolean saveProgress(String value) {
            return preferences.edit().putString("progress", value).commit();
        }

        @JavascriptInterface public void playAudio(String cardId) {
            if (cardId != null && cardId.matches("[a-z0-9-]{1,48}")) {
                runOnUiThread(() -> playPcm(() -> getAssets().open("pcm/" + cardId + ".ulaw"), true,
                        null, () -> MainActivity.this.playAudio(cardId, false)));
            }
        }

        @JavascriptInterface public boolean playReading(int requestId, String samples) {
            if (requestId <= 0 || samples == null || samples.isEmpty() || samples.length() > 64_000_000) return false;
            String callback = "window.yueReadingEnded && window.yueReadingEnded(" + requestId;
            runOnUiThread(() -> playPcm(() -> new ByteArrayInputStream(Base64.decode(samples, Base64.NO_WRAP)), false,
                    () -> eval(callback + ", true)"), () -> eval(callback + ", false)")));
            return true;
        }

        @JavascriptInterface public void testAudio() {
            runOnUiThread(MainActivity.this::testAudio);
        }

        @JavascriptInterface public void stopAudio() {
            runOnUiThread(MainActivity.this::stopAudio);
        }

        @JavascriptInterface public void closeApp() {
            runOnUiThread(MainActivity.this::finish);
        }
    }

    private void launchPhonePlayer(int session, String name, Uri uri) {
        if (web == null || externalVideoRequest != session) return;
        externalVideoRequest = 0;
        Intent intent = new Intent(Intent.ACTION_VIEW).setDataAndType(uri, "video/mp4");
        intent.setClipData(ClipData.newRawUri(SongVideoFiles.filename(name), uri));
        intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
        try {
            startActivity(intent);
            phonePlayerResult(session, "");
        } catch (ActivityNotFoundException | SecurityException error) {
            Log.w("YueVideo", "Could not open the phone video player", error);
            phonePlayerResult(session, "手机没有可从应用打开 MP4 的播放器。");
        }
    }

    private void phonePlayerResult(int session, String error) {
        eval("window.yuePhonePlayerResult && window.yuePhonePlayerResult(" + session
                + "," + JSONObject.quote(error) + ")");
    }
}
