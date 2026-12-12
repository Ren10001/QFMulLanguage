"""Apply the app's phrase readings to the pinned local Cantonese frontend."""

import json
from pathlib import Path
import re
from unicodedata import name


RULES = Path(__file__).resolve().parents[1] / "assets" / "pronunciation.js"


def configure_cantonese():
    import ToJyutping
    from text import cantonese

    punctuation = re.compile("|".join(map(re.escape, cantonese.rep_map)))
    allowed = set(cantonese.punctuation) | {"〇"}

    def replace_punctuation(text):
        text = punctuation.sub(lambda match: cantonese.rep_map[match.group()], text)
        return "".join(character for character in text if character in allowed
                       or name(character, "").startswith(("CJK UNIFIED IDEOGRAPH", "CJK COMPATIBILITY IDEOGRAPH")))

    cantonese.replace_punctuation = replace_punctuation
    rules = json.loads(RULES.read_text(encoding="utf-8").strip().removeprefix("window.YueCourseReadings = ").removesuffix(";"))
    normalized = {cantonese.text_normalize(phrase): reading for phrase, reading in rules.items()}
    ToJyutping.get_jyutping_list = ToJyutping.customize(normalized).get_jyutping_list
