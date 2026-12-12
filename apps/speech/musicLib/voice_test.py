"""Regression test a reference version with local synthesis and ASR."""

import argparse
from datetime import datetime

from batch_tts import run_batch
from engine import PRESETS
from library import BANK, REGRESSION, index, lock, save_index, voice, write_json
from text_yue import normalize


def seeds(value):
    values = set()
    for field in value.split(","):
        start, dash, end = field.strip().partition("-")
        low, high = int(start), int(end) if dash else int(start)
        if low < 0 or high < low or high >= 2 ** 32 or high - low > 15:
            raise ValueError("种子范围无效，单次最多 16 个。")
        values.update(range(low, high + 1))
    if not values or len(values) > 16:
        raise ValueError("单次需要 1–16 个种子。")
    return sorted(values)


def regression(voice_id, seed_list, preset="natural", text_file=REGRESSION):
    entry = voice(voice_id)
    texts = [normalize(line) for line in text_file.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    if not texts:
        raise ValueError("回归集为空。")
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    out = BANK / "tests" / voice_id / stamp
    rows = [{"line": i * len(texts) + j + 1, "subject": "回归", "voice_id": voice_id,
             "text": text, "seed": seed, "split": False, "file": f"seed-{seed}-line-{j + 1}.wav"}
            for i, seed in enumerate(seed_list) for j, text in enumerate(texts)]
    _, results = run_batch(rows, out, preset, allow_draft=True)
    best = []
    for j, text in enumerate(texts):
        candidates = results[j::len(texts)]
        for item in candidates:
            pitch = item.get("f0_std_hz")
            item["checks"] = {"cer": item["cer"] < .20, "pitch": pitch is not None and pitch < 40,
                              "pause": .20 <= item["pause_ratio"] <= .25}
        best.append(min(candidates, key=lambda item: (-sum(item["checks"].values()), item["cer"])))
    passed = all(all(item["checks"].values()) for item in best)
    admitted = entry.get("admission", {}).get("passed", False)
    payload = {"id": voice_id, "date": stamp, "reference": entry["ref_wav"], "seed_list": seed_list,
               "verdict": "pass" if passed else "fail", "admission_passed": admitted,
               "mean_cer": sum(item["cer"] for item in best) / len(best), "best": best, "candidates": results,
               "tip": "逐句核对 CER、F0 起伏及停顿，对未通过项更换种子或重录参考。"}
    report = out / f"{stamp}_test.json"
    write_json(report, payload)
    with lock(BANK / ".index.lock"):
        data = index()
        current = next(v for v in data["voices"] if v["id"] == voice_id)
        if current["ref_wav"] == entry["ref_wav"] and current["status"] != "retired":
            current["test"] = {key: payload[key] for key in ("date", "verdict", "mean_cer")}
            current["test"]["report"] = report.relative_to(BANK).as_posix()
            current["preferred_seeds"] = sorted({item["seed"] for item in best})
            current["status"] = "active" if passed and admitted else "draft"
            save_index(data)
    return report, payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--id", required=True)
    parser.add_argument("--seeds", default="0-3")
    parser.add_argument("--text-file", default=REGRESSION, type=type(REGRESSION))
    parser.add_argument("--post", choices=PRESETS, default="natural")
    args = parser.parse_args()
    report, result = regression(args.id, seeds(args.seeds), args.post, args.text_file)
    print(f"{result['verdict']}，平均 CER {result['mean_cer']:.1%}，报告 {report}")
    return 0 if result["verdict"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
