package cn.study.cantonese;

import android.content.ContentProvider;
import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.database.MatrixCursor;
import android.net.Uri;
import android.os.ParcelFileDescriptor;
import android.provider.OpenableColumns;

import java.io.File;
import java.io.FileNotFoundException;

/** Read-only content URIs for the two bundled original song videos. */
public final class SongVideoProvider extends ContentProvider {
    static Uri uri(Context context, String name) {
        return new Uri.Builder().scheme("content").authority(context.getPackageName() + ".songs")
                .appendPath(name + ".mp4").build();
    }

    private static String song(Uri uri) {
        String path = uri.getEncodedPath();
        if ("/qianqian.mp4".equals(path)) return "qianqian";
        if ("/lost-song.mp4".equals(path)) return "lost-song";
        return null;
    }

    @Override public boolean onCreate() { return true; }
    @Override public String getType(Uri uri) { return song(uri) == null ? null : "video/mp4"; }

    @Override public ParcelFileDescriptor openFile(Uri uri, String mode) throws FileNotFoundException {
        if (!"r".equals(mode)) throw new FileNotFoundException("Read-only video");
        File file = SongVideoFiles.prepared(getContext(), song(uri));
        return ParcelFileDescriptor.open(file, ParcelFileDescriptor.MODE_READ_ONLY);
    }

    @Override public Cursor query(Uri uri, String[] projection, String selection,
            String[] selectionArgs, String sortOrder) {
        String[] columns = projection == null
                ? new String[] {OpenableColumns.DISPLAY_NAME, OpenableColumns.SIZE} : projection;
        MatrixCursor result = new MatrixCursor(columns, 1);
        try {
            File file = SongVideoFiles.prepared(getContext(), song(uri));
            if (file.isFile()) {
                Object[] values = new Object[columns.length];
                for (int i = 0; i < columns.length; i++) {
                    if (OpenableColumns.DISPLAY_NAME.equals(columns[i])) values[i] = SongVideoFiles.filename(song(uri));
                    else if (OpenableColumns.SIZE.equals(columns[i])) values[i] = file.length();
                }
                result.addRow(values);
            }
        } catch (FileNotFoundException ignored) {
            // Return an empty cursor for unknown paths.
        }
        return result;
    }

    @Override public Uri insert(Uri uri, ContentValues values) { throw new UnsupportedOperationException(); }
    @Override public int update(Uri uri, ContentValues values, String selection, String[] args) {
        throw new UnsupportedOperationException();
    }
    @Override public int delete(Uri uri, String selection, String[] args) { throw new UnsupportedOperationException(); }
}
