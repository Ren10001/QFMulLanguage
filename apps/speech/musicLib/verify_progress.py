"""Verify real online generator events and failure reporting without loading weights."""
import json
from pathlib import Path
import re
import sys
import time

from gradio_client import Client

base = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:7862/"
client = Client(base, verbose=False)
text = "进度验证，我哋一齊慢慢學廣東話。"
job = client.submit(text, "yue_nv_001", 0, True, "natural", "classroom", "microsoft", "msFemale", "slow", api_name="/generation")
captured = []
for output in job:
    if not isinstance(output, (tuple, list)) or len(output) != 6 or not isinstance(output[5], str):
        continue
    match = re.search(r'<progress[^>]*value="(\d+)"', output[5])
    if match:
        captured.append(int(match.group(1)))
assert captured and captured[-1] == 100, captured
assert any(0 < number < 100 for number in captured), captured
assert captured == sorted(captured), captured
result = job.result()
assert result[1]["provider"] == "microsoft-online", result[1]
assert Path(result[0]).is_file() and Path(result[2]).is_file()
from synthesis_progress import events, progress_html
def fail(report):
    report(.35, "正在接收语音", "测试失败保留进度")
    raise RuntimeError("连接失败测试")
failure_events = list(events(fail))
assert failure_events[-1][0] == "error"
assert all(event[1][0] < 100 for event in failure_events if event[0] == "progress")
report = {"online_percentages": captured, "generated_wav": result[0], "report": result[2],
          "failure_not_marked_complete": True, "local_full_model_run": False}
Path("runtime/synthesis-progress-verification.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(report, ensure_ascii=False))
