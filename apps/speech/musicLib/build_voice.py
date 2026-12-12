"""Check recordings and append a versioned reference to the local voice library."""

import argparse
from pathlib import Path
import re
import shutil

from library import BANK, bootstrap, configure, index, lock, save_index, validate_id


def checks(raw, result, room):
    noise = room
    snr = round(raw["rms_dbfs"] - noise, 2) if noise is not None else None
    pitch = raw["f0_std_hz"]
    return [
        ("房间底噪 ≤ −60 dBFS", noise, noise is not None and noise <= -60),
        ("信噪比 ≥ 45 dB", snr, snr is not None and snr >= 45),
        ("处理后峰值 −3 至 −1 dBFS", result["peak_dbfs"], -3 <= result["peak_dbfs"] <= -1),
        ("8 kHz 以上能量 > 8%", raw["hf_ratio_8k"], raw["hf_ratio_8k"] > .08),
        ("F0 标准差 ≤ 35 Hz", pitch, pitch is not None and pitch <= 35),
        ("有效时长 12–20 秒", result["dur_s"], 12 <= result["dur_s"] <= 20),
        ("原音和处理后均无削顶", raw["clip_samples"] + result["clip_samples"],
         raw["clip_samples"] + result["clip_samples"] == 0),
    ]


def prepare(paths, transcript, room_path=None, pick="best", denoise=.35):
    configure()
    import librosa
    import post
    from audio import load, measurements, rms_db
    import numpy as np

    room_db = None
    if room_path:
        signal, rate = load(room_path)
        if len(signal) / rate < 2:
            raise ValueError("房间底噪录音至少需要 2 秒，建议录满方案要求的 10 秒。")
        room_db = round(rms_db(signal), 2)
    candidates = []
    for path in paths:
        signal, rate = load(path)
        trimmed = librosa.effects.trim(signal, top_db=30)[0]
        if len(trimmed) < rate * 2:
            raise ValueError(f"有效录音过短：{path.name}")
        if len(trimmed) > rate * 60:
            raise ValueError(f"请按自然停顿截取短参考，并提供截取后对应文稿：{path.name}")
        raw = measurements(trimmed, rate)
        raw["clip_samples"] = int(np.count_nonzero(np.abs(signal) >= .999))
        clean = post.high_pass(trimmed, rate, 50)
        if denoise:
            clean = post.spectral_denoise(clean, rate, denoise)
        clean = post.normalize_rms(clean, target_db=-20, ceiling_db=-1)
        result = measurements(clean, rate, pitch=False)
        gate = checks(raw, result, room_db)
        sidecar = path.with_suffix(".txt")
        exact = sidecar.read_text(encoding="utf-8-sig").strip() if sidecar.is_file() else transcript
        score = (sum(bool(row[2]) for row in gate), -abs(result["dur_s"] - 16),
                 -(raw["f0_std_hz"] if raw["f0_std_hz"] is not None else 1000))
        candidates.append((score, path, raw, result, gate, clean, rate, exact))
    if pick != "best":
        if not pick.isdecimal() or not 1 <= int(pick) <= len(candidates):
            raise ValueError("指定录音序号超出范围。")
        return candidates[int(pick) - 1], room_db
    return max(candidates, key=lambda item: item[0]), room_db


def admit(voice_id, title, role, gender, paths, transcript, license_text, room=None,
          pick="best", denoise=.35, force=False, dry_run=False):
    bootstrap()
    validate_id(voice_id)
    if not transcript.strip():
        raise ValueError("录音需要对应的原文。")
    selected, noise = prepare(paths, transcript, room, pick, denoise)
    _, file, raw, processed, gate, clean, rate, exact = selected
    passed = all(row[2] for row in gate)
    report = {"source_file": file.name, "passed": passed, "checks": [
        {"item": name, "measured": measured, "passed": bool(ok)} for name, measured, ok in gate]}
    if dry_run or (not passed and not force):
        return report
    if not license_text.strip() or not exact:
        raise ValueError("入库前须填写录音的使用授权和对应文稿。")

    import soundfile as sf
    with lock(BANK / ".index.lock"):
        data = index()
        directory = BANK / "refs" / voice_id
        directory.mkdir(parents=True, exist_ok=True)
        versions = [int(path.stem[1:]) for path in directory.glob("v*.wav") if re.fullmatch(r"v\d+", path.stem)]
        version = max(versions, default=0) + 1
        target = directory / f"v{version}.wav"
        temporary = target.with_suffix(".tmp")
        sf.write(temporary, clean, rate, format="WAV", subtype="PCM_16")
        temporary.replace(target)
        raw_directory = BANK / "raw" / voice_id / f"v{version}"
        raw_directory.mkdir(parents=True, exist_ok=True)
        for index_number, path in enumerate(paths, 1):
            shutil.copy2(path, raw_directory / f"take{index_number}{path.suffix.lower()}")
        if room:
            shutil.copy2(room, raw_directory / f"room{room.suffix.lower()}")
        (raw_directory / "selected-text.txt").write_text(exact + "\n", encoding="utf-8")
        entry = {"id": voice_id, "name": title or voice_id, "role": role, "gender": gender, "lang": "yue",
                 "license": license_text, "ref_wav": target.relative_to(BANK).as_posix(), "ref_text": exact,
                 "ref_metrics": {**processed, "f0_med_hz": raw["f0_med_hz"], "f0_std_hz": raw["f0_std_hz"],
                                 "noise_floor_dbfs": noise, "snr_db": gate[1][1]},
                 "admission": report.copy(), "status": "draft", "test": {"verdict": "pending"},
                 "preferred_seeds": [0], "instruct": "You are a helpful assistant. 请用广东话表达。<|endofprompt|>", "post_preset": {"preset": "natural", "warm_db": 2.0}}
        old = next((item for item in data["voices"] if item["id"] == voice_id), None)
        if old:
            entry["history"] = [*old.get("history", []), {key: value for key, value in old.items() if key != "history"}]
        data["voices"] = [item for item in data["voices"] if item["id"] != voice_id] + [entry]
        save_index(data)
        (BANK / "tests" / voice_id).mkdir(parents=True, exist_ok=True)
    return {**report, "saved": str(target), "status": "draft"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--id", required=True)
    parser.add_argument("--name", default="")
    parser.add_argument("--role", choices=["teacher", "narrator", "alert", "other"], default="teacher")
    parser.add_argument("--gender", choices=["female", "male", "unknown"], default="unknown")
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--room", type=Path)
    parser.add_argument("--text-file", type=Path, required=True)
    parser.add_argument("--license", default="")
    parser.add_argument("--pick", default="best")
    parser.add_argument("--force", action="store_true", help="Save a failed check as draft")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    paths = sorted(args.raw.glob("take*.wav")) if args.raw.is_dir() else [args.raw]
    room = args.room or (args.raw / "room.wav" if args.raw.is_dir() else None)
    if not paths:
        parser.error("录音目录未找到 take*.wav。")
    result = admit(args.id, args.name, args.role, args.gender, paths,
                   args.text_file.read_text(encoding="utf-8-sig"), args.license,
                   room if room and room.exists() else None, pick=args.pick, force=args.force, dry_run=args.dry_run)
    import json
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["passed"] or result.get("saved") else 1


if __name__ == "__main__":
    raise SystemExit(main())
