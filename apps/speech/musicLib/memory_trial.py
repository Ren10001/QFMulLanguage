"""Run one cold-start synthesis trial without changing the workbench settings."""

import argparse
from contextlib import contextmanager
import ctypes
from datetime import datetime
from pathlib import Path
import subprocess
import sys
from time import perf_counter, sleep

from engine import Synthesizer, preflight
from library import OUTPUTS, configure, lock, voice, write_json


class MemoryStatus(ctypes.Structure):
    _fields_ = [("length", ctypes.c_uint32), ("load", ctypes.c_uint32),
                *[(name, ctypes.c_uint64) for name in (
                    "total_phys", "avail_phys", "total_commit", "avail_commit",
                    "total_virtual", "avail_virtual", "avail_extended")]]


def memory():
    info = MemoryStatus(length=ctypes.sizeof(MemoryStatus))
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(info)):
        raise ctypes.WinError()
    return {"available_gib": round(info.avail_phys / 2 ** 30, 3),
            "commit_remaining_gib": round(info.avail_commit / 2 ** 30, 3)}


@contextmanager
def controlled_start(threshold, enabled):
    if not enabled:
        yield 0
        return
    kernel = ctypes.windll.kernel32
    allocate = kernel.VirtualAlloc
    allocate.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint32, ctypes.c_uint32]
    allocate.restype = ctypes.c_void_p
    release = kernel.VirtualFree
    release.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint32]
    blocks = []
    block_size = 32 * 2 ** 20
    try:
        # Reserve only pageable memory in this supervisor, with a fixed upper bound.
        while len(blocks) < 128:
            state = memory()
            if state["available_gib"] <= threshold + .15:
                break
            if state["commit_remaining_gib"] < 8:
                raise RuntimeError("系统提交余量不足，未继续准备受控试验。")
            address = allocate(None, block_size, 0x3000, 0x04)
            if not address:
                raise ctypes.WinError()
            blocks.append(address)
            ctypes.memset(address, 0xA5, block_size)
        yield len(blocks) * block_size
    finally:
        for address in blocks:
            release(address, 0, 0x8000)


def synthesize_trial(threshold, directory, seed, language, near_threshold):
    configure()
    status = preflight()
    if status["missing"]:
        raise RuntimeError("缺少本地资源：" + ", ".join(status["missing"]))
    initial = memory()
    print("启动检查", initial, flush=True)
    if initial["available_gib"] < threshold:
        raise MemoryError(f"当前可用内存低于试验门槛 {threshold:g} GiB。")
    if near_threshold and initial["available_gib"] > threshold + .25:
        raise RuntimeError(f"冷启动可用内存 {initial['available_gib']:.3f} GiB 超出预设试验区间。")
    speaker = voice("yue_legacy_myref")
    with lock(OUTPUTS / ".engine.lock"):
        sys.modules.setdefault("wetext", None)
        import cv3_core
        engine = Synthesizer()
        engine.core = cv3_core
        print("构建模型前", memory(), flush=True)
        start = perf_counter()
        # Only this isolated trial bypasses the legacy inner 4.4 GiB guard.
        engine.model = cv3_core.CosyVoice3(cv3_core.MODEL_DIR, load_trt=False, fp16=False)
        cv3_core._sample_rate = engine.model.sample_rate
        loaded_seconds = round(perf_counter() - start, 2)
        print("模型已加载", loaded_seconds, "秒", memory(), flush=True)
        try:
            stats = engine.generate(language, speaker, seed, False, "natural", "classroom", directory / "试听.wav")
        finally:
            engine.__exit__(None, None, None)
        stats.update(text=language, voice=speaker["id"], seed=seed, loaded_seconds=loaded_seconds,
                     start_memory=initial, end_memory=memory())
        write_json(directory / "audio.json", stats)
        print("生成完成", stats, flush=True)


def trial(threshold, seed, language, near_threshold, reserved_bytes):
    initial = memory()
    print(f"试验门槛 {threshold:g} GiB；系统初始状态 {initial}", flush=True)
    if initial["available_gib"] < threshold:
        raise SystemExit("可用物理内存低于本轮试验门槛。")
    directory = OUTPUTS / f"内存试验-{threshold:g}GiB-{datetime.now():%Y%m%d-%H%M%S-%f}"
    directory.mkdir(parents=True)
    details = {"threshold_gib": threshold, "seed": seed, "text": language, "initial": initial,
               "reserved_bytes": reserved_bytes}
    write_json(directory / "trial.json", {**details, "outcome": "running"})
    program = [sys.executable, "-B", "-u", __file__, str(threshold), "--seed", str(seed),
               "--worker", str(directory), "--text", language]
    if near_threshold:
        program.append("--near-threshold")
    start = perf_counter()
    snapshot = initial.copy()
    stopped = None
    with (directory / "worker.log").open("wb") as log:
        worker = subprocess.Popen(program, stdout=log, stderr=subprocess.STDOUT)
        try:
            low_commit_samples = 0
            low_physical_samples = 0
            last_output = 0
            while worker.poll() is None:
                state = memory()
                for key in snapshot:
                    snapshot[key] = min(snapshot[key], state[key])
                low_commit_samples = low_commit_samples + 1 if state["commit_remaining_gib"] < .25 else 0
                low_physical_samples = low_physical_samples + 1 if state["available_gib"] < .15 else 0
                seconds = perf_counter() - start
                if seconds - last_output >= 20:
                    print(f"{seconds:.0f} 秒；系统当前 {state}", flush=True)
                    last_output = seconds
                if low_commit_samples >= 3:
                    stopped = "系统提交余量不足"
                elif near_threshold and low_physical_samples >= 10:
                    stopped = "物理内存余量持续偏低"
                elif seconds >= 420:
                    stopped = "达到本轮试验时限"
                if stopped:
                    worker.terminate()
                    worker.wait()
                    break
                sleep(.5)
        finally:
            if worker.poll() is None:
                worker.terminate()
                worker.wait()
            success = (worker.returncode == 0 and (directory / "audio.json").is_file()
                       and (directory / "试听.wav").is_file())
            result = {**details, "minimum_sample": snapshot,
                      "elapsed_seconds": round(perf_counter() - start, 2), "worker_exit": worker.returncode,
                      "outcome": "pass" if success else "fail", "stopped": stopped}
            write_json(directory / "trial.json", result)
            print(result, flush=True)
            print(directory, flush=True)
    return 0 if success else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("threshold", type=float, choices=[2, 3])
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--text", default="我哋而家上課。")
    parser.add_argument("--near-threshold", action="store_true",
                        help="Use temporary pageable memory to test within 0.25 GiB of the threshold")
    parser.add_argument("--worker", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not 0 <= args.seed < 2 ** 32:
        parser.error("seed must be an unsigned 32-bit integer")
    if args.worker:
        synthesize_trial(args.threshold, args.worker, args.seed, args.text, args.near_threshold)
    else:
        with controlled_start(args.threshold, args.near_threshold) as reserved:
            raise SystemExit(trial(args.threshold, args.seed, args.text, args.near_threshold, reserved))
