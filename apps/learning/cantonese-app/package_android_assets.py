"""Append Android assets with portable ZIP paths before alignment and signing."""

from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile


def package(apk_path, asset_root):
    assets = {
        f"assets/{file.relative_to(asset_root).as_posix()}": file
        for file in sorted(asset_root.rglob("*")) if file.is_file()
    }
    with ZipFile(apk_path, "a") as apk:
        if any(entry.orig_filename.startswith("assets/") for entry in apk.infolist()):
            raise ValueError("The APK already contains assets")
        for name, file in assets.items():
            compression = ZIP_STORED if file.suffix.lower() in {".mp3", ".mp4", ".webm"} else ZIP_DEFLATED
            apk.write(file, arcname=name, compress_type=compression)

    with ZipFile(apk_path) as apk:
        entries = [entry.orig_filename for entry in apk.infolist()]
        if any("\\" in name for name in entries) or len(entries) != len(set(entries)):
            raise ValueError("Invalid or duplicate APK entry paths")
        if not assets.keys() <= set(entries):
            raise ValueError("Missing packaged assets")


if __name__ == "__main__":
    package(Path(sys.argv[1]), Path(sys.argv[2]))
