"""Stream measured synthesis stages to a readable progress display."""

from html import escape
from queue import Empty, Queue
from threading import Thread
from time import monotonic


def progress_html(percent=0, stage="等待开始", detail="选择合成方式后，点击生成语音。", *, elapsed=0, failed=False):
    percent = max(0, min(100, int(percent)))
    seconds = max(0, int(elapsed))
    clock = f"{seconds // 60:02d}:{seconds % 60:02d}"
    return (f'<section class="synthesis-progress{" failed" if failed else ""}" aria-label="合成任务进度">'
            f'<div class="progress-heading"><strong>{escape(stage)}</strong><output>{percent}%</output></div>'
            f'<progress max="100" value="{percent}" aria-label="合成任务进度" aria-valuenow="{percent}">{percent}%</progress>'
            f'<div class="progress-caption"><span>{escape(detail)}</span><span>已用时 {clock}</span></div>'
            '<p class="progress-explanation">百分比按已完成阶段和分段计算，不代表剩余时间。模型加载或单段合成期间可能暂时不变。</p></section>')


def events(work):
    """Run blocking synthesis without hiding progress until the WAV finishes."""
    pending = Queue()
    started = monotonic()
    last_sent = [None, None, 0.0]

    def report(value, stage, detail=""):
        percent = max(0, min(99, round(value * 100)))
        now = monotonic()
        if (percent, stage) == tuple(last_sent[:2]) and now - last_sent[2] < .2:
            return
        last_sent[:] = [percent, stage, now]
        pending.put(("progress", (percent, stage, detail)))

    def run():
        try:
            pending.put(("result", work(report)))
        except Exception as error:
            pending.put(("error", error))

    Thread(target=run, daemon=True, name="StudioSynthesis").start()
    current = (0, "正在检查生成任务", "准备文稿和所选合成方式。")
    while True:
        try:
            kind, data = pending.get(timeout=1)
        except Empty:
            kind, data = "progress", current
        if kind == "progress":
            current = (max(current[0], data[0]), data[1], data[2])
            data = current
        yield kind, data, monotonic() - started
        if kind != "progress":
            return
