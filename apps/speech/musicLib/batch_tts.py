"""Generate classroom audio from CSV with a resumable local report."""

import argparse
import csv
from pathlib import Path
import re

from engine import DELIVERY, PRESETS, Synthesizer, qc, signature
from library import OUTPUTS, bootstrap, lock, read_json, voice, write_json
from text_yue import normalize


COLUMNS = ("line", "subject", "voice_id", "text", "seed", "split")


class DraftVoiceRequired(ValueError):
    def __init__(self, name):
        self.name = name
        super().__init__(f"「{name}」尚未通过质检，当前是草稿音色。命令行试用可加 --allow-draft。")


def read_lesson(source, limit=None):
    with source.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if tuple(reader.fieldnames or []) != COLUMNS:
            raise ValueError("CSV 表头须为 line,subject,voice_id,text,seed,split。")
        rows = list(reader)
    numbered = set()
    result = []
    for row in rows:
        if None in row or any(value is None for value in row.values()):
            raise ValueError("CSV 列数异常，请给含逗号的字段加双引号。")
        number = int(row["line"])
        if number < 1 or number in numbered:
            raise ValueError("课件行号须为不重复的正整数。")
        numbered.add(number)
        value = row["split"].strip().lower()
        if value not in {"true", "false", "", "0", "1"}:
            raise ValueError(f"第 {number} 行的 split 须为 true 或 false。")
        seed = int(row["seed"]) if row["seed"].strip() else None
        if seed is not None and not 0 <= seed < 2 ** 32:
            raise ValueError(f"第 {number} 行的种子超出范围。")
        text = normalize(row["text"])
        if not text or len(text) > 1000:
            raise ValueError(f"第 {number} 行文本为空或超过 1000 字。")
        subject = row["subject"].strip() or "课堂"
        filename = re.sub(r"[^\w\-]", "_", subject)[:24]
        result.append({"line": number, "subject": subject, "voice_id": row["voice_id"].strip(),
                       "text": text, "seed": seed, "split": value in {"true", "1"},
                       "file": f"{number:03d}_{filename}.wav"})
    if not result:
        raise ValueError("CSV 没有课件行。")
    if limit is not None and limit < 1:
        raise ValueError("--limit 需要正整数。")
    return result[:limit] if limit else result


def saved_audio_valid(path, record):
    import soundfile as sf
    try:
        info = sf.info(path)
        return (info.channels == 1 and info.subtype == "PCM_16" and info.samplerate == record["sr"]
                and abs(info.duration - record["dur_s"]) < .002)
    except (OSError, RuntimeError, KeyError):
        return False


def run_batch(rows, out, preset="natural", delivery="classroom", resume=False, allow_draft=False,
              with_qc=True, progress=None):
    bootstrap()
    out = out.resolve()
    report_path = out / "report.json"
    with lock(out / ".batch.lock"), lock(OUTPUTS / ".engine.lock"):
        previous = read_json(report_path)["rows"] if report_path.exists() else []
        existing = {entry["file"]: entry for entry in previous}
        results, pending = [], []
        for row in rows:
            entry = voice(row["voice_id"])
            if entry["status"] == "draft" and not allow_draft:
                raise DraftVoiceRequired(entry["name"])
            if entry["status"] not in {"draft", "active"}:
                raise ValueError(f"「{entry['name']}」当前不可用于合成，请选择其他音色。")
            seed = row["seed"] if row["seed"] is not None else entry.get("preferred_seeds", [0])[0]
            record = {**row, "seed": seed, "reference": entry["ref_wav"], "status": "pending", "cer": None}
            record["signature"] = signature(row["text"], entry, seed, row["split"], preset, delivery)
            path = out / row["file"]
            prior = existing.get(row["file"])
            if path.exists():
                if not (resume and prior and prior.get("signature") == record["signature"] and saved_audio_valid(path, prior)):
                    raise FileExistsError(f"{path.name} 已存在且不能复用。请用新输出目录保留原文件。")
                record.update(prior)
            else:
                pending.append((record, path, entry))
            results.append(record)

        def checkpoint():
            merged = {**existing, **{record["file"]: record for record in results}}
            write_json(report_path, {"preset": preset, "delivery": delivery,
                                    "rows": sorted(merged.values(), key=lambda record: record["line"])})

        checkpoint()
        if pending:
            with Synthesizer(progress=progress) as engine:
                for record, path, entry in pending:
                    print(f"正在合成第 {record['line']} 行", flush=True)
                    record.update(engine.generate(record["text"], entry, record["seed"], record["split"],
                                                  preset, delivery, path), status="generated")
                    checkpoint()

        outstanding = [(record, out / record["file"]) for record in results if record.get("cer") is None]
        if with_qc and outstanding:
            try:
                qc(outstanding)
            finally:
                checkpoint()
    return report_path, results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--post", choices=PRESETS, default="natural")
    parser.add_argument("--delivery", choices=DELIVERY, default="classroom")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--allow-draft", action="store_true")
    args = parser.parse_args()
    report, rows = run_batch(read_lesson(args.csv, args.limit), args.out, args.post, args.delivery,
                             args.resume, args.allow_draft)
    print(f"已处理 {len(rows)} 条。报告：{report}")


if __name__ == "__main__":
    main()
