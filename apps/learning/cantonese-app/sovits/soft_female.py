"""Settings shared by the lightweight female preset and its offline course clips."""

from pathlib import Path


REFERENCE = Path(__file__).with_name("soft-female-reference.wav")
TRANSCRIPT = "子宫癸水在其中，丑癸辛金己土同。"
PRESET = "轻柔清晰预设"
TEMPO = 0.94
CLARITY_FILTERS = "highpass=f=65,equalizer=f=2800:t=o:w=1.3:g=1.25,equalizer=f=5500:t=o:w=1.1:g=-1.25"
SYNTHESIS_OPTIONS = {"top_k": 10, "top_p": 0.85, "temperature": 0.82}
