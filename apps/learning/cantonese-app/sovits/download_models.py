"""Download only the official V2 inference files from the upstream model ZIP."""

import argparse
import io
from pathlib import Path
import re
import time
from urllib.request import Request, urlopen
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile
import zlib


MODEL_ZIP = "https://www.modelscope.cn/models/XXXXRT/GPT-SoVITS-Pretrained/resolve/master/pretrained_models.zip"
FILES = (
    "chinese-hubert-base/config.json",
    "chinese-hubert-base/preprocessor_config.json",
    "chinese-hubert-base/pytorch_model.bin",
    "chinese-roberta-wwm-ext-large/config.json",
    "chinese-roberta-wwm-ext-large/tokenizer.json",
    "chinese-roberta-wwm-ext-large/pytorch_model.bin",
    "gsv-v2final-pretrained/s1bert25hz-5kh-longer-epoch=12-step=369668.ckpt",
    "gsv-v2final-pretrained/s2G2333k.pth",
)
CHUNK = 4 * 1024 * 1024


class ModelArchive(io.RawIOBase):
    def __init__(self):
        with urlopen(Request(MODEL_ZIP, headers={"Range": "bytes=0-0"}), timeout=25) as reply:
            match = re.fullmatch(r"bytes 0-0/(\d+)", reply.headers.get("Content-Range", ""))
            if reply.status != 206 or not match:
                raise OSError("The model mirror did not return a partial ZIP response")
            self.url = reply.url
            self.size = int(match[1])
        self.pos = 0

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        self.pos = (0, self.pos, self.size)[whence] + offset
        if self.pos < 0:
            raise OSError("Invalid model archive offset")
        return self.pos

    def read(self, size=-1):
        length = self.size - self.pos
        if size >= 0:
            length = min(size, length)
        if length <= 0:
            return b""
        end = self.pos + length - 1
        expected = f"bytes {self.pos}-{end}/{self.size}"
        for attempt in range(3):
            try:
                request = Request(self.url, headers={"Range": f"bytes={self.pos}-{end}"})
                with urlopen(request, timeout=60) as reply:
                    if reply.status != 206 or reply.headers.get("Content-Range") != expected:
                        raise OSError("The model mirror returned the wrong ZIP range")
                    data = reply.read()
                    if len(data) != length:
                        raise OSError("Incomplete model download")
                break
            except OSError:
                if attempt == 2:
                    raise
                time.sleep(2 ** attempt)
        self.pos += length
        return data


def install_file(archive, entry, target):
    if target.is_file() and target.stat().st_size == entry.file_size:
        return
    print(f"Downloading {target.name} ({entry.file_size / 1_000_000:.0f} MB)", flush=True)
    if entry.compress_type not in (ZIP_STORED, ZIP_DEFLATED) or entry.flag_bits & 1:
        raise ValueError(f"Unsupported ZIP member: {entry.filename}")
    archive.seek(entry.header_offset)
    header = archive.read(30)
    if not header.startswith(b"PK\x03\x04"):
        raise ValueError("Bad local ZIP header")
    name_size = int.from_bytes(header[26:28], "little")
    extra_size = int.from_bytes(header[28:30], "little")
    archive.seek(name_size + extra_size, 1)
    decoder = zlib.decompressobj(-15) if entry.compress_type == ZIP_DEFLATED else None
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(target.suffix + ".part")
    remaining = entry.compress_size
    crc = length = 0
    with partial.open("wb") as output:
        while remaining:
            block = archive.read(min(CHUNK, remaining))
            remaining -= len(block)
            while block:
                plain = decoder.decompress(block, CHUNK) if decoder else block
                output.write(plain)
                crc = zlib.crc32(plain, crc)
                length += len(plain)
                block = decoder.unconsumed_tail if decoder else b""
        if decoder and not decoder.eof:
            raise OSError("Incomplete compressed model data")
    if length != entry.file_size or crc != entry.CRC:
        raise OSError(f"ZIP checksum failed for {target.name}")
    partial.replace(target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    with ModelArchive() as archive, ZipFile(archive) as source:
        for name in FILES:
            entry = source.getinfo("pretrained_models/" + name)
            install_file(archive, entry, args.destination / name)
    print("GPT-SoVITS V2 model files are ready.", flush=True)


if __name__ == "__main__":
    main()
