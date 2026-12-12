"""Settings for the bundled clear, steady male Cantonese preset."""

from pathlib import Path


REFERENCE = Path(__file__).with_name("soft-male-reference.wav")
# This is the exact spoken content in the trimmed reference segment.  The
# source sample is Mandarin; GPT-SoVITS uses it for timbre while the target
# text remains verified Cantonese Jyutping.
TRANSCRIPT = "子宫癸水在其中，丑癸辛金己土同。"
PRESET = "沉稳清晰男声"
TEMPO = 0.97
CLARITY_FILTERS = "highpass=f=60,equalizer=f=2500:t=o:w=1.2:g=1.1,equalizer=f=6200:t=o:w=1.1:g=-1.0"
SYNTHESIS_OPTIONS = {"top_k": 10, "top_p": 0.85, "temperature": 0.78}
