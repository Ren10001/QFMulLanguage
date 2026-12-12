"""Voice selection, creation and completed-audio history for the PC studio."""

from html import escape
from pathlib import Path
from uuid import uuid4

import gradio as gr

from build_voice import admit
from library import BANK, OUTPUTS, index, read_json, reference, voice
from text_yue import TEXT_PIPELINE_VERSION


STATUS = {"draft": "待质检", "active": "正式", "retired": "退役"}
GENDER = {"male": "男声", "female": "女声", "unknown": "未标性别"}
ROLES = {"teacher": "讲课", "narrator": "旁白", "alert": "提醒", "other": "其他"}


def voice_list(search="", gender="all", status="all"):
    query = (search or "").casefold().strip()
    result = []
    for item in index()["voices"]:
        if item["status"] == "retired":
            continue
        if gender != "all" and item.get("gender", "unknown") != gender:
            continue
        if status != "all" and item["status"] != status:
            continue
        title = item["name"]
        if query and query not in (title + " " + item["id"]).casefold():
            continue
        detail = " · ".join([GENDER.get(item.get("gender"), "未标性别"),
                             ROLES.get(item.get("role"), "其他"), STATUS[item["status"]]])
        result.append((f"{title}\n{detail}　/　{item['id']}", item["id"]))
    return result


def select_info(voice_id):
    if not voice_id:
        return None, "选择声音后可试听参考录音。"
    item = voice(voice_id)
    path = reference(item)
    label = f"**{escape(item['name'])}**　{STATUS[item['status']]}"
    if item["status"] == "draft":
        label += "\n\n可试生成，完成入库与回归质检后用于正式课件。"
    return str(path), label


def filtered_voices(search, gender, status):
    options = voice_list(search, gender, status)
    selected = options[0][1] if options else None
    return gr.update(choices=options, value=selected), *select_info(selected), (
        f"找到 {len(options)} 个声音。" if options else "没有匹配的声音，可以调整筛选或创建声音。")


def character_count(text):
    return f"{len(text or '')} / 1,000 字"


def create_voice(audio, title, transcript, license_text, voice_id, gender, role, room, keep_draft):
    if not audio:
        raise ValueError("先上传一段录音，或使用麦克风录制。")
    if not title.strip():
        raise ValueError("请给声音起个名字。")
    if not transcript.strip() or not license_text.strip():
        raise ValueError("请填写与录音对应的文字，以及录音使用授权。")
    identifier = voice_id.strip() or f"yue_custom_{uuid4().hex[:10]}"
    report = admit(identifier, title.strip(), role, gender, [Path(audio)], transcript,
                   license_text, Path(room) if room else None, force=keep_draft)
    if not report.get("saved"):
        return report, gr.update(), gr.update(), "入库检查未通过。查看检查结果后重录，或选择保存为待质检草稿。"
    options = voice_list()
    speaker_choices = [(item["name"], item["id"]) for item in index()["voices"] if item["status"] != "retired"]
    return (report, gr.update(choices=speaker_choices, value=identifier),
            gr.update(choices=options, value=identifier), "声音已保存。点击「使用此声音」回到文稿开始试生成。")


def history():
    rows = []
    for report in sorted(OUTPUTS.glob("*/report.json"), reverse=True):
        try:
            data = read_json(report)
            for item in data.get("rows", []):
                filename = item.get("file")
                if not isinstance(filename, str):
                    continue
                path = (report.parent / filename).resolve()
                if path.parent != report.parent.resolve() or not path.is_file() or path.suffix != ".wav":
                    continue
                key = path.relative_to(OUTPUTS.resolve()).as_posix()
                text = item.get("text", "")
                legacy = item.get("text_pipeline") != TEXT_PIPELINE_VERSION
                label = f"{'旧流程 · ' if legacy else ''}{report.parent.name}　·　{text[:28]}"
                rows.append({"key": key, "label": label, "audio": str(path),
                             "report": str(report), "item": item, "legacy": legacy})
        except (OSError, ValueError, TypeError):
            continue
    return rows[:100]


def history_choices():
    return [(item["label"], item["key"]) for item in history()]


def history_result(key):
    item = next((item for item in history() if item["key"] == key), None)
    if not item:
        raise ValueError("这条成品已移动或不存在，请刷新生成历史。")
    note = ("这是旧流程生成的音频。请载入文稿后重新生成，才会应用当前发音修正。"
            if item["legacy"] else "已打开本地历史成品。")
    return item["audio"], item["item"], item["report"], note, item["item"].get("text", "")
