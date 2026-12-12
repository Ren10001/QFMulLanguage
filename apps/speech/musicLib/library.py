"""Local voice index, paths and atomic updates."""

from contextlib import contextmanager
from datetime import date
import json
import msvcrt
import os
from pathlib import Path
import re
import shutil
import sys
from tempfile import NamedTemporaryFile


ROOT = Path(__file__).resolve().parent
BANK = ROOT / "voicebank"
OUTPUTS = ROOT / "outputs"
INDEX = BANK / "voices.json"
DEMO = Path(os.environ.get("MUSICLIB_ENGINE", r"D:\cosyvoice-demo"))
MODEL = DEMO / "pretrained_models" / "Fun-CosyVoice3-0.5B"
ASR = DEMO / "pretrained_models" / "iic" / "SenseVoiceSmall"
REGRESSION = BANK / "scripts" / "regression.txt"


def configure():
    cache = ROOT / "runtime"
    cache.mkdir(exist_ok=True)
    for key in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "MODELSCOPE_OFFLINE"):
        os.environ[key] = "1"
    os.environ.setdefault("NUMBA_CACHE_DIR", str(cache / "numba"))
    os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")
    os.environ.setdefault("GRADIO_TEMP_DIR", str(cache / "uploads"))
    if str(DEMO) not in sys.path:
        sys.path.append(str(DEMO))


@contextmanager
def lock(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as stream:
        stream.seek(0)
        try:
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as error:
            raise RuntimeError("另一项任务正在使用此资源，请稍后重试。") from error
        try:
            yield
        finally:
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        json.dump(data, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")
    temp.replace(path)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def index():
    return read_json(INDEX) if INDEX.exists() else {"version": "1.0", "voices": []}


def voice(voice_id):
    for entry in index()["voices"]:
        if entry["id"] == voice_id:
            return entry
    raise ValueError(f"找不到音色 {voice_id}。")


def save_index(data):
    data["updated"] = date.today().isoformat()
    write_json(INDEX, data)


def validate_id(value):
    if not re.fullmatch(r"yue_[a-z][a-z0-9_]{0,40}", value):
        raise ValueError("音色 ID 请用 yue_ 开头的小写字母、数字或下划线。")
    return value


def reference(entry):
    path = (BANK / entry["ref_wav"]).resolve(strict=True)
    if not path.is_relative_to((BANK / "refs").resolve()) or path.suffix.lower() != ".wav":
        raise ValueError("参考音频路径不在本项目 refs 目录。")
    return path


def available_gib():
    import psutil
    return psutil.virtual_memory().available / 1024 ** 3


def bootstrap():
    configure()
    for folder in (BANK / "raw", BANK / "refs", BANK / "tests", OUTPUTS):
        folder.mkdir(parents=True, exist_ok=True)
    with lock(BANK / ".index.lock"):
        if INDEX.exists():
            return
        data = index()
        source_bank = DEMO / "voicebank"
        source_index = source_bank / "voices.json"
        if source_index.is_file():
            item = next((v for v in read_json(source_index)["voices"]
                         if v["id"] == "yue_legacy_myref" and v["status"] == "draft"), None)
            if item:
                relative = Path("refs/yue_legacy_myref/v1.wav")
                source = source_bank / relative
                if source.is_file():
                    target = BANK / relative
                    target.parent.mkdir(parents=True, exist_ok=True)
                    if not target.exists():
                        shutil.copyfile(source, target)
                    item.update(ref_wav=relative.as_posix(), imported=True,
                                admission={"passed": False, "reason": "旧录音仅作为试运行用草稿"},
                                test={"verdict": "pending"}, status="draft")
                    data["voices"].append(item)
        save_index(data)
