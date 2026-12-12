"""Real online synthesis and offline cache verification, with saved measurements."""
import json
from pathlib import Path
import sys

from library import OUTPUTS, write_json
import microsoft_tts as speech

out = OUTPUTS / "microsoft-verification"
out.mkdir(exist_ok=True)
rows = []
for voice in speech.VOICES:
    for speed in speech.RATES:
        row = speech.generate("你好，我哋一齊學廣東話。", voice, speed, "classroom", out / f"{voice}-{speed}.wav")
        assert row["dur_s"] > 0 and row["clip_samples"] == 0
        rows.append(row)

async def network_forbidden(*_):
    raise AssertionError("Cached audio attempted a network request")

speech.download = network_forbidden
for voice in speech.VOICES:
    for speed in speech.RATES:
        _, cached = speech.mp3("你好，我哋一齊學廣東話。", voice, speed)
        assert cached
for voice in speech.VOICES:
    durations = {row["speed"]: row["dur_s"] for row in rows if row["voice_id"] == voice}
    assert durations["slow"] > durations["normal"] > durations["fast"], durations
assert not any(name in sys.modules for name in ("torch", "cv3_core", "cosyvoice"))
for text, voice, speed in (("", "msMale", "normal"), ("你好", "female", "normal"), ("你好", "msMale", "invalid")):
    try:
        speech.settings(text, voice, speed)
    except ValueError:
        pass
    else:
        raise AssertionError("Invalid input accepted")
write_json(out / "verification.json", {"rows": rows, "offline_cache_verified": True,
    "speed_order_verified": True, "local_model_loaded": False, "pronunciation_reviewed": False})
print(json.dumps({"cases":len(rows), "offline_cache_verified":True, "local_model_loaded":False},ensure_ascii=False))
