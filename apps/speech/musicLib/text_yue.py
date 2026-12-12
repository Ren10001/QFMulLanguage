"""Normalize the written input while keeping Cantonese and subject terminology."""

import argparse
from functools import lru_cache
from html import escape
from pathlib import Path
import re
import unicodedata

from library import BANK, read_json


DIGITS = "零一二三四五六七八九"
CJK = r"[\u3400-\u9fff\U00020000-\U0003134f]"
SYLLABLE_BASE = r"(?:(?:gw|kw|ng|[bpmfdtnlgkhwzcsj])?(?:(?:aa|a|e|i|o|u)(?:ng|[iumnptk])?|oe(?:ng|n|t|k)?|eoi|eon|eot|yu(?:n|t)?)|m|ng)"
SYLLABLE = SYLLABLE_BASE + r"[1-6]"
YUE_INSTRUCT = "You are a helpful assistant. 请用广东话表达。<|endofprompt|>"
TEXT_PIPELINE_VERSION = "yue-preserve-script-4"


def spoken_number(token):
    whole, point, fraction = token.partition(".")
    if len(whole) > 4 or (len(whole) > 1 and whole.startswith("0")):
        result = "".join(DIGITS[int(i)] for i in whole)
    else:
        result = ""
        units = ("", "十", "百", "千")
        zero = False
        for index, digit in enumerate(whole):
            place = len(whole) - index - 1
            if digit == "0":
                zero = bool(result)
                continue
            if zero:
                result += "零"
            result += ("" if place == 1 and digit == "1" and not result else DIGITS[int(digit)]) + units[place]
            zero = False
        result = result or "零"
    return result + ("点" + "".join(DIGITS[int(i)] for i in fraction) if point else "")


@lru_cache(maxsize=1)
def traditional():
    from opencc import OpenCC
    return OpenCC("s2t")


@lru_cache(maxsize=1)
def simplified():
    from opencc import OpenCC
    return OpenCC("t2s")


def strip_annotations(text):
    """Remove clearly attached study notes; never turn tone digits into spoken numbers."""
    # 我(ngo5) / 我ngo5. Latin syllables separated from a character by a space
    # are deliberately left for validation, since their intent is ambiguous.
    text = re.sub(rf"({CJK})[（(]\s*{SYLLABLE}\s*[）)]", r"\1", text, flags=re.I)
    text = re.sub(rf"({CJK}){SYLLABLE}(?![a-z0-9])", r"\1", text, flags=re.I)
    lines = []
    for line in text.splitlines():
        syllables = re.findall(SYLLABLE, line, flags=re.I)
        rest = re.sub(SYLLABLE, "", line, flags=re.I)
        if syllables and not re.search(r"[\w]", rest):
            previous = next((value for value in reversed(lines) if value.strip()), "")
            if len(syllables) != len(re.findall(CJK, previous)):
                raise ValueError("独立粤拼行与上一行汉字数量不一致，请核对后只保留朗读汉字。")
            continue
        lines.append(line)
    text = "\n".join(lines)
    if re.search(rf"(?<![A-Za-z]){SYLLABLE_BASE}[0-9]+(?![A-Za-z0-9])", text, flags=re.I):
        raise ValueError("文稿中仍有独立粤拼，请只保留朗读汉字；不要将粤拼字母交给语音模型朗读。")
    if "<|" in text or "|>" in text:
        raise ValueError("朗读文稿不能包含模型控制标记。")
    return text


def normalize(text):
    text = strip_annotations(text)
    # Repair the known branch-name corruption in manuscripts reused from old history.
    text = text.replace("醜癸", "丑癸")
    text = "".join(unicodedata.normalize("NFKC", ch) if "\uff01" <= ch <= "\uff5e" and ch.isalnum()
                   else ch for ch in text)
    text = re.sub(r"[ \t]+", " ", text).strip()
    text = re.sub(r"(?<![\w.])[-−](?=[0-9])|(?<=係)[-−](?=[0-9])", "负", text)
    text = re.sub(r"(?<![A-Za-z0-9.])[0-9]+(?:\.[0-9]+)?(?![A-Za-z0-9.])",
                  lambda match: spoken_number(match[0]), text)
    text = re.sub(r"([零一二三四五六七八九十百千点]+)\s*[%％]", r"百分之\1", text)
    return text


def terms(text):
    entries = read_json(BANK / "glossary.json")["entries"]
    canonical = simplified().convert(text)
    return [entry for entry in entries if simplified().convert(entry["term"]) in canonical]


def converter():
    # Ship the project's existing pure-Python dictionary; no pip/network required.
    from vendor import ToJyutping
    entries = {}
    for entry in read_json(BANK / "glossary.json")["entries"]:
        word, reading = entry["term"], entry["jyutping"]
        if len(re.findall(CJK, word)) != len(reading.split()) or not re.fullmatch(rf"{SYLLABLE}(?: {SYLLABLE})*", reading):
            raise ValueError(f"术语「{word}」的汉字和粤拼数量不一致，或粤拼格式无效。")
        # A traditional lookup key is only an alias; never rewrite the manuscript.
        for variant in (word, simplified().convert(word), traditional().convert(word)):
            entries[variant] = reading
    return ToJyutping.customize(entries)


def annotated(text):
    """Return one display token per original character, preserving punctuation."""
    result = []
    for word, reading in converter().get_jyutping_list(text):
        syllables = reading.split() if reading else []
        if syllables and len(syllables) != len(word):
            raise ValueError(f"「{word}」的粤拼不能逐字对齐，请检查术语表。")
        result.extend({"text": ch, "jyutping": syllables[i] if syllables else None}
                      for i, ch in enumerate(word))
    if "".join(token["text"] for token in result) != text:
        raise ValueError("粤拼标注改变了原文，已停止预览。")
    return result


def preview_html(text):
    pieces = []
    for token in annotated(text):
        ch, reading = token["text"], token["jyutping"]
        if reading:
            pieces.append(f"<ruby>{escape(ch)}<rt>{escape(reading)}</rt></ruby>")
        elif ch == "\n":
            pieces.append("<br>")
        elif re.fullmatch(CJK, ch):
            pieces.append(f'<ruby class="unknown">{escape(ch)}<rt>待核对</rt></ruby>')
        else:
            pieces.append(f"<span>{escape(ch)}</span>")
    return '<div class="jyutping-preview">' + "".join(pieces) + "</div>"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    text = normalize(args.source.read_text(encoding="utf-8-sig"))
    if args.out:
        with args.out.open("x", encoding="utf-8") as stream:
            stream.write(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
