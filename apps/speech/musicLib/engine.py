"""CPU synthesis and local SenseVoice QC for the PC workflow."""

from hashlib import sha256
import json
import sys
from time import perf_counter

from library import ASR, DEMO, MODEL, available_gib, configure, reference
from text_yue import TEXT_PIPELINE_VERSION, YUE_INSTRUCT, annotated, normalize


MIN_MEMORY_GIB = 4.4
DELIVERY = {"classroom": 24000, "slides": 44100, "video": 48000}
PRESETS = ("natural", "warm", "flat")


def preflight():
    missing = [str(path) for path in (
        DEMO / "cv3_core.py", DEMO / "post.py", MODEL / "cosyvoice3.yaml", MODEL / "llm.pt",
        MODEL / "flow.pt", MODEL / "hift.pt", ASR / "model.pt") if not path.is_file()]
    memory = available_gib()
    return {"available_gib": round(memory, 3), "minimum_gib": MIN_MEMORY_GIB, "missing": missing,
            "synthesis_ready": not missing and memory >= MIN_MEMORY_GIB}


def signature(text, entry, seed, split, preset, delivery):
    values = [TEXT_PIPELINE_VERSION, normalize(text), entry["id"], YUE_INSTRUCT, seed, split, preset, delivery,
              sha256(reference(entry).read_bytes()).hexdigest()]
    return sha256(json.dumps(values, ensure_ascii=False).encode()).hexdigest()


class Synthesizer:
    def __init__(self, progress=None):
        self.progress = progress

    def report_progress(self, value, stage, detail=""):
        if self.progress:
            self.progress(value, stage, detail)

    def __enter__(self):
        self.report_progress(.05, "正在检查本地模型运行条件", "核对本地模型文件与可用内存。")
        configure()
        status = preflight()
        if status["missing"]:
            raise RuntimeError("缺少本地资源：" + ", ".join(status["missing"]))
        if not status["synthesis_ready"]:
            raise MemoryError(f"可用内存 {status['available_gib']:.2f} GiB，低于启动门槛 {MIN_MEMORY_GIB} GiB。")
        # Local preprocessing supplies text and numbers. Do not auto-download wetext.
        sys.modules.setdefault("wetext", None)
        self.report_progress(.10, "正在加载本地模型", "模型加载完成前进度保持不变，请稍候。")
        import cv3_core
        self.core = cv3_core
        self.model = cv3_core.load_model()
        self.report_progress(.22, "本地模型已加载", "准备分段合成文稿。")
        return self

    def __exit__(self, *_):
        self.model = None
        self.core.free_model()

    def generate(self, text, entry, seed, split, preset, delivery, destination):
        import librosa
        import numpy as np
        import post
        import soundfile as sf
        import torch
        from audio import measurements

        start = perf_counter()
        if entry.get("lang") != "yue":
            raise ValueError("请选择粤语音色，当前音色未标记为粤语。")
        text = normalize(text)
        if not text or not any(token["jyutping"] for token in annotated(text)):
            raise ValueError("文稿没有可朗读的粤语汉字。")
        rate = self.model.sample_rate
        # Match the shipped CosyVoice3 example's Cantonese dialect instruction.
        # The generic Chinese frontend must not rewrite our checked manuscript.
        parts = self.core.split_text(text) if split else [text]
        total_characters = max(1, sum(len(part) for part in parts))
        completed_characters = 0
        chunks = []
        for position, part in enumerate(parts, 1):
            self.report_progress(.25 + .58 * completed_characters / total_characters, "正在本地合成",
                                 f"正在生成第 {position}/{len(parts)} 段，已完成 {position - 1}/{len(parts)} 段。")
            torch.manual_seed(seed)
            generated = list(self.model.inference_instruct2(
                part, YUE_INSTRUCT, str(reference(entry)), stream=False, speed=1.0, text_frontend=False))
            if not generated:
                raise ValueError("模型没有返回语音片段。")
            if chunks:
                chunks.append(torch.zeros(1, round(rate * .25)))
            chunks.extend(item["tts_speech"].detach().cpu() for item in generated)
            completed_characters += len(part)
            self.report_progress(.25 + .58 * completed_characters / total_characters, "正在本地合成",
                                 f"已完成 {position}/{len(parts)} 段。")
        self.report_progress(.86, "本地语音已生成", "正在拼接分段并处理音频。")
        tensor = torch.cat(chunks, dim=1)
        signal = tensor.detach().cpu().numpy().reshape(-1)
        if not np.isfinite(signal).all() or not len(signal) or np.max(np.abs(signal)) < .001:
            raise ValueError("合成返回无效或无声音频。")
        del tensor
        signal = post.process(signal, rate, preset=preset, target=-20, warm=entry.get("post_preset", {}).get("warm_db")
                              if preset == "natural" else None)
        target = DELIVERY[delivery]
        if target != rate:
            signal = librosa.resample(signal, orig_sr=rate, target_sr=target)
        if delivery == "video":
            signal = np.pad(signal, (round(target * .3), 0))
        signal = post.limit(signal, -1.01)
        self.report_progress(.92, "正在保存本地 WAV", "写入所选交付格式。")
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary = destination.with_suffix(".wav.part")
        sf.write(temporary, signal, target, format="WAV", subtype="PCM_16")
        self.report_progress(.95, "WAV 已写入，正在检查音频", "分析音高、电平和停顿。")
        stats = measurements(signal, target)
        temporary.replace(destination)
        return {**stats, "elapsed_s": round(perf_counter() - start, 2),
                "synthesis_text": text, "language": "yue", "instruct": YUE_INSTRUCT,
                "synthesis_mode": "dialect",
                "text_frontend": False, "text_pipeline": TEXT_PIPELINE_VERSION,
                "jyutping": annotated(text), "pronunciation_control": "dialect_instruction",
                "jyutping_forced": False}


def cer(ref, hyp):
    from text_yue import traditional
    def chars(text):
        return [letter for letter in traditional().convert(text).casefold() if letter.isalnum()]
    expected, recognized = chars(ref), chars(hyp)
    if not expected:
        raise ValueError("参考文稿没有可比较字符。")
    previous = list(range(len(recognized) + 1))
    for i, a in enumerate(expected, 1):
        current = [i]
        for j, b in enumerate(recognized, 1):
            current.append(min(current[-1] + 1, previous[j] + 1, previous[j-1] + (a != b)))
        previous = current
    return previous[-1] / len(expected), previous[-1], len(expected)


def qc(records, language="yue"):
    configure()
    if not (ASR / "model.pt").is_file():
        raise RuntimeError("找不到本地 SenseVoiceSmall 模型。")
    import librosa
    import torch
    from funasr import AutoModel
    from funasr.utils.postprocess_utils import rich_transcription_postprocess
    torch.set_num_threads(4)
    model = AutoModel(model=str(ASR), device="cpu", disable_update=True, disable_pbar=True,
                      disable_log=True, ncpu=4)
    for item, path in records:
        samples, _ = librosa.load(path, sr=16000, mono=True)
        used = language
        try:
            output = model.generate(input=samples, cache={}, language=used, use_itn=False)
        except (ValueError, KeyError, NotImplementedError):
            if used != "yue":
                raise
            used = "zh"
            output = model.generate(input=samples, cache={}, language=used, use_itn=False)
        transcript = rich_transcription_postprocess(output[0]["text"])
        rate, errors, total = cer(item["text"], transcript)
        item.update(cer=round(rate, 5), errors=errors, reference_chars=total, recognized=transcript, asr_lang=used,
                    status="checked", delivery_passed=(rate < .20 and -21 <= item["rms_dbfs"] <= -19
                                                       and item["peak_dbfs"] <= -1 and item["clip_samples"] == 0))
