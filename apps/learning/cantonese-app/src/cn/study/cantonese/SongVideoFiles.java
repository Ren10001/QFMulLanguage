package cn.study.cantonese;

import android.content.Context;

import java.io.File;
import java.io.FileNotFoundException;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.util.zip.CRC32;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;

final class SongVideoFiles {
    static String filename(String name) {
        if ("qianqian".equals(name)) return "千千阕歌-黑胶版.mp4";
        if ("lost-song".equals(name)) return "夏韶声-迷失的歌-1080P.mp4";
        return null;
    }

    static File original(Context context, String name) throws IOException {
        return materialize(context.getApplicationInfo().sourceDir, "android-original/" + name + ".mp4", prepared(context, name));
    }

    static File compatibility(Context context, String name) throws IOException {
        if (filename(name) == null) throw new FileNotFoundException("Unknown song");
        File target = new File(context.getCacheDir(), "compatible-video-v2-" + name + ".webm");
        return materialize(context.getApplicationInfo().sourceDir, "android-video/" + name + ".webm", target);
    }

    // Read the exact ZIP entry from the installed base APK. The build writes
    // Android-style paths with forward slashes on every host.
    static synchronized File materialize(String apkPath, String asset, File target) throws IOException {
        try (ZipFile apk = new ZipFile(apkPath)) {
            ZipEntry entry = apk.getEntry("assets/" + asset);
            if (entry == null || entry.isDirectory() || entry.getSize() <= 0) {
                throw new FileNotFoundException("APK entry missing: " + asset);
            }
            if (target.isFile() && target.length() == entry.getSize()) return target;
            File directory = target.getParentFile();
            if (!directory.isDirectory() && !directory.mkdirs() && !directory.isDirectory()) {
                throw new IOException("Could not create song video directory");
            }
            File staging = File.createTempFile("song-video-", ".tmp", directory);
            try {
                CRC32 crc = new CRC32();
                try (InputStream input = apk.getInputStream(entry);
                     FileOutputStream output = new FileOutputStream(staging)) {
                    byte[] bytes = new byte[65536];
                    int count;
                    while ((count = input.read(bytes)) != -1) {
                        output.write(bytes, 0, count);
                        crc.update(bytes, 0, count);
                    }
                }
                if (staging.length() != entry.getSize() || crc.getValue() != entry.getCrc()) {
                    throw new IOException("APK video integrity check failed: " + asset);
                }
                Files.move(staging.toPath(), target.toPath(), StandardCopyOption.REPLACE_EXISTING);
                return target;
            } finally {
                staging.delete();
            }
        }
    }

    static File prepared(Context context, String name) throws FileNotFoundException {
        String filename = filename(name);
        if (filename == null) throw new FileNotFoundException("Unknown song");
        return new File(new File(context.getCacheDir(), "original-videos-v3"), name + ".mp4");
    }
}
