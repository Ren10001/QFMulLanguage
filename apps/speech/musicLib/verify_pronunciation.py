"""Record local ASR evidence for a generated file, its reference and an older result.

Language tags and CER are diagnostics, not a certification of Cantonese tones.
"""

import argparse
from datetime import datetime
from pathlib import Path

from engine import cer
from library import ASR, OUTPUTS, configure, lock, read_json, reference, voice, write_json


def verify(report_path, baseline=None):
    configure()
    import librosa
    import torch
    from funasr import AutoModel
    from funasr.utils.postprocess_utils import rich_transcription_postprocess

    row = read_json(report_path)["rows"][0]
    sources = [("new", report_path.parent / row["file"], row["text"]),
               ("reference", reference(voice(row["voice_id"])), voice(row["voice_id"])["ref_text"])]
    if baseline:
        old = read_json(baseline)["rows"][0]
        sources.append(("old", baseline.parent / old["file"], old["text"]))
    with lock(OUTPUTS / ".engine.lock"):
        torch.set_num_threads(4)
        model = AutoModel(model=str(ASR), device="cpu", disable_update=True, disable_pbar=True,
                          disable_log=True, ncpu=4)
        results = []
        for name, path, text in sources:
            signal, _ = librosa.load(path, sr=16000, mono=True)
            output = model.generate(input=signal, cache={}, language="auto", use_itn=False)
            raw = output[0]["text"]
            recognized = rich_transcription_postprocess(raw)
            result = {"source": name, "file": str(path), "expected": text,
                      "asr_request_language": "auto", "asr_raw": raw, "recognized": recognized}
            if text:
                error_rate, errors, count = cer(text, recognized)
                result.update(cer=error_rate, errors=errors, reference_chars=count)
            results.append(result)
            print(result, flush=True)
    target = OUTPUTS / f"发音核验-{datetime.now():%Y%m%d-%H%M%S}" / "asr-evidence.json"
    write_json(target, {"generated_report": str(report_path), "results": results,
                        "limit": "ASR language tags and character error rates do not verify every Cantonese tone."})
    print(target, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--baseline", type=Path)
    args = parser.parse_args()
    verify(args.report, args.baseline)
