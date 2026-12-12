"""Gradio studio bound to the current Windows PC."""

import argparse
from datetime import datetime
from functools import partial, wraps
import inspect
from pathlib import Path

from library import BANK, OUTPUTS, ROOT, bootstrap, index, lock, reference, voice, write_json

bootstrap()
import gradio as gr

from batch_tts import DraftVoiceRequired, read_lesson, run_batch
from build_voice import admit
from engine import DELIVERY, PRESETS, preflight, qc
from text_yue import normalize, terms, preview_html, simplified
from voice_test import regression, seeds
from synthesis_progress import events as synthesis_events, progress_html


STATUS = {"active": "正式", "draft": "草稿", "retired": "退役"}
PROFILES = {"classroom": "课堂 WAV · 24 kHz", "slides": "PPT WAV · 44.1 kHz", "video": "视频 WAV · 48 kHz"}


def stamp(label):
    return OUTPUTS / f"{label}-{datetime.now():%Y%m%d-%H%M%S-%f}"


def choices():
    return [(f"{v['name']} · {STATUS[v['status']]}", v["id"]) for v in index()["voices"] if v["status"] != "retired"]


def table():
    values = index()["voices"]
    return [[v["id"], v["name"], STATUS[v["status"]], Path(v["ref_wav"]).name,
             v.get("test", {}).get("verdict", "pending"), v.get("license", "")] for v in values]


def health(provider="local"):
    if provider == "microsoft":
        return "**当前：在线合成 · Microsoft**　可选择粤语男女声。新文稿首次合成需联网，命中缓存后本地读取；不加载本地语音模型。"
    state = preflight()
    availability = "本地模型文件已就位" if not state["missing"] else "模型文件不全"
    readiness = "可启动合成" if state["synthesis_ready"] else "暂未达到合成启动条件"
    return (f"**当前：本地合成 · {availability} · {readiness}**　当前可用内存 {state['available_gib']:.2f} GiB，"
            f"本地模型启动门槛 {state['minimum_gib']:.1f} GiB。需要联网合成时，可选择下方「在线合成」。")


def preview(voice_id):
    if not voice_id:
        return None, "请选择音色。", None
    entry = voice(voice_id)
    status = entry["status"]
    label = f"**{STATUS[status]}** · {entry.get('license', '')}"
    if status == "draft":
        label += "\n\n此参考音尚未通过质检，可点击「用草稿生成试听」试用。"
    return str(reference(entry)), label, status


def preview_controls(voice_id, provider="local"):
    sample, label, status = preview(voice_id)
    if provider == "microsoft":
        return sample, "**Microsoft 在线合成** · 无需参考录音及本机大模型；新文字会发送至微软服务，成品保存在本地。", gr.update(visible=True), gr.update(visible=False)
    return sample, label, gr.update(visible=status == "active"), gr.update(visible=status == "draft")


def clean_text(value):
    cleaned = normalize(value)
    known = "\n".join(f"- {simplified().convert(item['term'])}　`{item['jyutping']}`" for item in terms(cleaned))
    notice = ("保留原文字形；上方粤拼与下方汉字逐字对应。仅整理数字和明确的拼音注释，不自动翻译措辞。\n\n"
              "粤拼用于核对。本地模型通过广东话指令合成；Microsoft 在线合成使用粤语音色，两者均不能按这里的粤拼强制每个字的声调。成品请试听确认。\n\n")
    return cleaned, notice + (known or "本句未命中术语表。"), preview_html(cleaned)


def synthesize(text, voice_id, seed, split, preset, delivery, *, draft=False, progress_callback=None):
    text = normalize(text)
    if not text or not voice_id:
        raise gr.Error("先填写要朗读的粤语文字并选择音色。")
    if len(text) > 1000:
        raise gr.Error("一条最多 1000 字，较长课件请拆为多行导入 CSV。")
    row = {"line": 1, "subject": "试听", "voice_id": voice_id, "text": text, "seed": int(seed),
           "split": split, "file": "001_试听.wav"}
    out = stamp("试听")
    try:
        report, results = run_batch([row], out, preset, delivery, allow_draft=draft, with_qc=False,
                                    progress=progress_callback)
    except DraftVoiceRequired as error:
        raise gr.Error(f"「{error.name}」是草稿。请刷新音色，点击「用草稿试生成 WAV」。") from error
    return str(out / row["file"]), results[0], str(report)


def import_recordings(files, room, voice_id, title, role, gender, transcript, license_text, draft):
    if not files:
        raise gr.Error("请选择对应文稿的录音。")
    result = admit(voice_id.strip(), title.strip(), role, gender, [Path(file) for file in files],
                   transcript, license_text, Path(room) if room else None, force=draft)
    return result


def run_lesson(source, name, limit, preset, delivery, resume, draft):
    import re
    if not source:
        raise gr.Error("请选择课件 CSV。")
    if not re.fullmatch(r"[\w-]{1,48}", name) or name in {".", ".."}:
        raise gr.Error("输出名称请使用字母、汉字、数字、下划线或连字符。")
    out = OUTPUTS / name
    try:
        report, results = run_batch(read_lesson(Path(source), int(limit) or None), out, preset, delivery, resume, draft)
    except DraftVoiceRequired as error:
        raise gr.Error(f"「{error.name}」是草稿。在本页勾选「允许草稿音色试运行」，或在 CSV 中使用正式音色。") from error
    return [str(out / item["file"]) for item in results], str(report), results


def test_voice(voice_id, seed_text, preset):
    if not voice_id:
        raise gr.Error("请选择待测试的参考音色。")
    report, result = regression(voice_id, seeds(seed_text), preset)
    return result, str(report)


def inspect_audio(path, text):
    if not path or not text.strip():
        raise gr.Error("请选择音频并填写对应原文。")
    from audio import load, measurements
    path = Path(path)
    samples, rate = load(path)
    if len(samples) > rate * 120:
        raise gr.Error("单条质检请上传 2 分钟以内的音频。")
    item = {"text": normalize(text), **measurements(samples, rate)}
    with lock(OUTPUTS / ".engine.lock"):
        qc([(item, path)])
    report = stamp("文件质检") / "report.json"
    write_json(report, item)
    return item, str(report)


def ui_call(function):
    if inspect.isgeneratorfunction(function):
        @wraps(function)
        def streamed(*args):
            try:
                yield from function(*args)
            except (OSError, ValueError, RuntimeError, MemoryError) as error:
                raise gr.Error(str(error)) from error
        return streamed
    @wraps(function)
    def wrapped(*args):
        try:
            return function(*args)
        except (OSError, ValueError, RuntimeError, MemoryError) as error:
            raise gr.Error(str(error)) from error
    return wrapped


def studio():
    from studio_session import browser_head, revision
    from studio_workflow import (character_count, create_voice, filtered_voices, history_choices,
                                 history_result, select_info, voice_list)
    initial = choices()
    default = initial[-1][1] if initial else None
    initial_sample, initial_label, initial_status = preview(default)
    css = (ROOT / "studio.css").read_text(encoding="utf-8")
    theme = gr.themes.Base(primary_hue="emerald", neutral_hue="slate", font=["Microsoft YaHei", "Segoe UI", "sans-serif"])
    theme.set(
        body_background_fill="#101617", body_background_fill_dark="#101617",
        body_text_color="#e4eee8", body_text_color_dark="#e4eee8",
        body_text_color_subdued="#9eb2aa", body_text_color_subdued_dark="#9eb2aa",
        background_fill_primary="#172022", background_fill_primary_dark="#172022",
        background_fill_secondary="#1c2829", background_fill_secondary_dark="#1c2829",
        block_background_fill="#172022", block_background_fill_dark="#172022",
        block_border_color="#30423c", block_border_color_dark="#30423c",
        block_label_text_color="#a9c0b5", block_label_text_color_dark="#a9c0b5",
        input_background_fill="#202e2e", input_background_fill_dark="#202e2e",
        input_border_color="#3c5048", input_border_color_dark="#3c5048",
        input_placeholder_color="#7e9991", input_placeholder_color_dark="#7e9991",
        button_primary_background_fill="#a6f0cf", button_primary_background_fill_dark="#a6f0cf",
        button_primary_text_color="#15392b", button_primary_text_color_dark="#15392b",
        border_color_primary="#344940", border_color_primary_dark="#344940"
    )
    with gr.Blocks(title="粤语配音工作台", theme=theme, css=css, head=browser_head(revision()), analytics_enabled=False) as app:
        with gr.Row(elem_id="masthead"):
            with gr.Column(scale=5, min_width=280):
                gr.Markdown("# 粤语配音工作台\n为课堂、讲解与旁白，创建自己的声音。")
            with gr.Column(scale=4, min_width=260):
                state = gr.Markdown(health(), elem_id="health")
            refresh = gr.Button("↻", elem_id="refresh", size="sm", scale=0)
        with gr.Group(elem_id="synthesis-mode"):
            provider = gr.Radio([("在线合成 · Microsoft", "microsoft"), ("本地合成 · 自定义音色", "local")],
                                value="local", label="合成方式", elem_id="speech-provider")
            gr.Markdown("在线：微软粤语男女声，首次生成需联网。　本地：使用本机模型和参考录音，可离线生成。", elem_classes="quiet")
        with gr.Tabs(elem_id="main-tabs", selected="compose") as navigation:
            with gr.Tab("文本配音", id="compose"):
                with gr.Row(elem_id="workspace"):
                    with gr.Column(scale=8, min_width=420, elem_id="editor-column"):
                        with gr.Group(elem_id="script-card"):
                            gr.Markdown("## 朗读文稿")
                            text = gr.Textbox(label="粤语朗读稿", show_label=False, lines=9,
                                placeholder="输入实际要朗读的粤语汉字，保留简体或繁体；不要粘贴独立的粤拼。", value="我哋而家上课。", elem_id="script")
                            with gr.Row(elem_id="script-footer"):
                                count = gr.Markdown(character_count(text.value), elem_id="word-count")
                                prepare = gr.Button("预览文本和术语", size="sm", elem_id="prepare")
                            with gr.Accordion("逐字粤拼与术语核对", open=True):
                                reading = gr.HTML(preview_html(text.value), elem_id="reading-preview")
                                glossary = gr.Markdown("保留输入字形。点击预览检查数字及逐字粤拼；修改文稿后请重新预览。")
                    with gr.Column(scale=4, min_width=290, elem_id="settings-card"):
                        with gr.Tabs():
                            with gr.Tab("生成设置"):
                                gr.Markdown("## 声音")
                                ms_voice = gr.Dropdown([("WanLung · 粤语男声", "msMale"), ("HiuMaan · 粤语女声", "msFemale")],
                                    value="msFemale", label="Microsoft 音色", visible=False, elem_id="microsoft-voice")
                                ms_rate = gr.Dropdown([("慢速 · 0.75×", "slow"), ("正常 · 1×", "normal"), ("快速 · 1.25×", "fast")],
                                    value="normal", label="Microsoft 语速", visible=False, elem_id="microsoft-rate")
                                gr.Markdown("Microsoft：新文字需联网，重复生成读取本地缓存；不使用参考录音、随机种子或母带风格。", elem_classes="quiet")
                                speaker = gr.Dropdown(initial, value=default, label="选择声音")
                                voice_status = gr.Markdown(initial_label, elem_id="speaker-info")
                                with gr.Row(elem_id="voice-actions"):
                                    browse = gr.Button("声音库", size="sm")
                                    new_voice = gr.Button("＋ 创建声音", size="sm")
                                with gr.Accordion("试听参考录音", open=False):
                                    sample = gr.Audio(label="参考音频", value=initial_sample, interactive=False, show_label=False)
                                gr.Markdown("## 输出")
                                preset = gr.Dropdown([("自然 · natural", "natural"), ("温暖 · warm", "warm"), ("平直 · flat", "flat")],
                                                     value="natural", label="母带风格")
                                delivery = gr.Dropdown([(title, key) for key, title in PROFILES.items()], value="classroom", label="交付格式")
                                with gr.Accordion("高级设置", open=False):
                                    seed = gr.Number(value=0, precision=0, minimum=0, maximum=2 ** 32 - 1, label="随机种子",
                                                     info="保持其他设置相同，换种子比较朗读效果。")
                                    split = gr.Checkbox(label="按标点分句", value=True)
                                generate = gr.Button("生成语音", variant="primary", visible=initial_status == "active", elem_id="generate")
                                generate_draft = gr.Button("用草稿生成试听", variant="primary", visible=initial_status == "draft", elem_id="generate-draft")
                            with gr.Tab("生成历史"):
                                history_refresh = gr.Button("刷新历史", size="sm")
                                previous = gr.Dropdown(history_choices(), label="选择本地成品", filterable=True, elem_id="history-select")
                                load_previous = gr.Button("打开成品", variant="primary", elem_id="load-history-result")
                                previous_text = gr.Textbox(label="当时的文稿", lines=5, interactive=False)
                                reuse = gr.Button("载入这段文稿", size="sm")
                                gr.Markdown("成品和报告保存在项目 outputs 目录。", elem_classes="quiet")

                with gr.Group(elem_id="result-card"):
                    gr.Markdown("## 成品试听")
                    task_progress = gr.HTML(progress_html(), elem_id="synthesis-progress")
                    result_note = gr.Markdown("生成后在这里播放和下载本地 WAV，也可从「生成历史」打开已有成品。", elem_id="result-note")
                    sound = gr.Audio(label="生成音频", show_label=True, interactive=False,
                        show_download_button=True, elem_id="result-player",
                        waveform_options={"show_controls": True})
                    with gr.Accordion("音频指标与报告", open=False, elem_id="result-details"):
                        sound_report = gr.File(label="下载生成报告", elem_id="result-report")
                        sound_stats = gr.JSON(label="本次生成的完整记录", elem_id="result-stats")

            with gr.Tab("声音库", id="voices"):
                with gr.Tabs(selected="choose") as library_tabs:
                    with gr.Tab("Microsoft 预设声音", id="microsoft"):
                        gr.Markdown("## Microsoft 粤语音色\n联网生成新文稿，成品缓存在本地。不使用参考录音，也不需要加载本地模型。")
                        library_ms_voice = gr.Radio([("WanLung · 粤语男声", "msMale"), ("HiuMaan · 粤语女声", "msFemale")],
                                                    value="msFemale", label="预设声音")
                        use_ms_voice = gr.Button("使用 Microsoft 音色", variant="primary")
                    with gr.Tab("我的声音", id="choose"):
                        with gr.Row():
                            search = gr.Textbox(label="搜索声音", placeholder="输入名称或 ID", scale=3)
                            filter_gender = gr.Dropdown([("全部性别", "all"), ("女声", "female"), ("男声", "male"), ("未标性别", "unknown")],
                                                        value="all", label="性别", scale=1)
                            filter_status = gr.Dropdown([("全部状态", "all"), ("正式", "active"), ("待质检", "draft")],
                                                        value="all", label="状态", scale=1)
                        with gr.Row():
                            with gr.Column(scale=7):
                                library_voices = gr.Radio(voice_list(), value=default, label="可用声音", elem_id="voice-library")
                                empty_note = gr.Markdown(f"已收录 {len(initial)} 个声音。", elem_classes="quiet")
                            with gr.Column(scale=4, elem_classes="surface"):
                                library_note = gr.Markdown(select_info(default)[1])
                                library_sample = gr.Audio(value=initial_sample, label="参考试听", interactive=False)
                                use_voice = gr.Button("使用此声音", variant="primary")
                                create_from_library = gr.Button("＋ 创建声音")
                        with gr.Accordion("版本与授权清单", open=False):
                            voices = gr.Dataframe(value=table(), headers=["ID", "名称", "状态", "版本", "回归结果", "授权"], interactive=False)
                    with gr.Tab("创建声音", id="create"):
                        with gr.Column(elem_id="create-card", elem_classes="surface"):
                            gr.Markdown("## 创建你的声音")
                            gr.Markdown("上传或录制一段清晰的粤语音频，填写实际朗读内容。保存后即可试生成。", elem_classes="description")
                            title = gr.Textbox(label="声音名称", placeholder="例如 清晰讲课女声")
                            recording = gr.Audio(sources=["upload", "microphone"], type="filepath", label="参考音频", format="wav")
                            transcript = gr.Textbox(label="录音对应的文字", placeholder="请逐字填写录音里实际念出的内容。", lines=3)
                            license_text = gr.Textbox(label="录音使用授权", placeholder="例如 本人录音，仅校内教学")
                            with gr.Accordion("入库与版本设置", open=False):
                                gr.Markdown("正式入库以当前检查报告为准，可上传房间底噪补齐环境测量。相同 ID 将新增参考版本。", elem_classes="quiet")
                                with gr.Row():
                                    voice_id = gr.Textbox(label="音色 ID（留空自动生成）", placeholder="yue_teach_f01")
                                    role = gr.Dropdown([("讲课", "teacher"), ("旁白", "narrator"), ("提醒", "alert"), ("其他", "other")], value="teacher", label="用途")
                                    gender = gr.Dropdown([("女声", "female"), ("男声", "male"), ("未知", "unknown")], value="unknown", label="性别")
                                room = gr.File(label="房间底噪录音（可选）", file_types=["audio"])
                                keep_draft = gr.Checkbox(label="检查未通过时，保存为待质检草稿", value=True)
                                gr.DownloadButton("下载粤语试读稿", value=str(BANK / "scripts" / "ref_text.txt"))
                            with gr.Row(elem_id="create-actions"):
                                cancel_create = gr.Button("返回声音库")
                                admit_button = gr.Button("创建声音", variant="primary")
                            create_note = gr.Markdown("", elem_id="create-note")
                            with gr.Accordion("入库检查结果", open=False):
                                intake = gr.JSON(label="检查报告")

            with gr.Tab("课件批量", id="batch"):
                gr.Markdown("## 课件批量合成\n上传课件 CSV，先生成少量句子试听，再继续完成全课。")
                with gr.Row():
                    with gr.Column(scale=6, elem_classes="surface"):
                        csv_file = gr.File(label="课件 CSV", file_types=[".csv"])
                        gr.DownloadButton("下载 CSV 示例", value=str(ROOT / "lesson01.csv"))
                        batch_name = gr.Textbox(label="输出目录名称", value="lesson01")
                        with gr.Row():
                            limit = gr.Number(label="先试几条（0 表示全部）", value=3, minimum=0, precision=0)
                            batch_preset = gr.Dropdown(PRESETS, value="natural", label="母带")
                        batch_delivery = gr.Dropdown([(title, key) for key, title in PROFILES.items()], value="classroom", label="交付格式")
                        resume = gr.Checkbox(label="断点续跑", value=True)
                        batch_draft = gr.Checkbox(label="允许草稿音色试运行")
                        batch_button = gr.Button("合成并逐条质检", variant="primary")
                    with gr.Column(scale=6, elem_classes="surface"):
                        batch_audio = gr.File(label="下载 WAV", file_count="multiple")
                        batch_report = gr.File(label="下载批量报告")
                        batch_stats = gr.JSON(label="逐条结果")
            with gr.Tab("手机连接", id="mobile"):
                gr.Markdown("## 安卓 App 连接电脑本地模型\n手机的 Microsoft 在线合成可独立使用。要使用电脑上的自定义音色和本地模型，请让手机与电脑连接同一可信局域网，再开启此服务。默认关闭，仅持有配对码的设备可以调用。")
                mobile_status = gr.Markdown("手机连接尚未开启。")
                mobile_address = gr.Textbox(label="电脑连接地址", interactive=False, lines=2, show_copy_button=True)
                mobile_pairing = gr.Textbox(label="配对码（只分享给自己的手机）", interactive=False, show_copy_button=True)
                with gr.Row():
                    mobile_enable = gr.Button("开启手机连接", variant="primary")
                    mobile_disable = gr.Button("关闭手机连接")
                gr.Markdown("在手机 App 选择「电脑本地模型」，填写上方地址和配对码，点击连接电脑。电脑本地合成仍执行原有模型和内存检查。关闭连接不会删除已有成品。")
            with gr.Tab("质量检查", id="quality"):
                gr.Markdown("## 声音与成品质检\n回归结果写入音色库，单条文件质检单独保存报告。")
                with gr.Row():
                    with gr.Column(elem_classes="surface"):
                        gr.Markdown("### 音色回归")
                        test_speaker = gr.Dropdown(initial, value=default, label="待测试音色")
                        with gr.Row():
                            test_seed = gr.Textbox(value="0-3", label="种子范围")
                            test_preset = gr.Dropdown(PRESETS, value="natural", label="母带")
                        test_button = gr.Button("运行固定回归集", variant="primary")
                        test_result = gr.JSON(label="回归结果")
                        test_file = gr.File(label="下载回归报告")
                    with gr.Column(elem_classes="surface"):
                        gr.Markdown("### 检查已有音频")
                        check_file = gr.File(label="本地音频", file_types=["audio"])
                        check_text = gr.Textbox(label="对应的标准原文", lines=3)
                        inspect = gr.Button("检查 CER 与声学指标")
                        inspection = gr.JSON(label="文件质检结果")
                        inspection_report = gr.File(label="下载质检报告")

        def reload(current, test_current, selected_provider):
            options = choices()
            ids = [value for _, value in options]
            selected = current if current in ids else next(iter(ids), None)
            test_selected = test_current if test_current in ids else next(iter(ids), None)
            return (health(selected_provider), table(), gr.update(choices=options, value=selected),
                    gr.update(choices=options, value=test_selected), *preview_controls(selected, selected_provider),
                    gr.update(choices=history_choices()))

        def preview_settings(value, selected_provider):
            return preview_controls(value, selected_provider)

        def use_selected(value):
            if not value:
                raise ValueError("请先选择一个声音。")
            voice(value)
            return gr.update(value=value), gr.update(selected="compose")

        def open_library():
            return gr.update(selected="voices"), gr.update(selected="choose")

        def open_create():
            return gr.update(selected="voices"), gr.update(selected="create")

        def generate_result(text_value, selected, seed_value, split_value, preset_value, format_value,
                            selected_provider, microsoft_voice, microsoft_rate, report_progress, draft=False):
            if selected_provider == "microsoft":
                from microsoft_tts import generate as generate_microsoft
                cleaned = normalize(text_value)
                out = stamp("Microsoft试听")
                audio = out / "001_试听.wav"
                metrics = generate_microsoft(cleaned, microsoft_voice, microsoft_rate, format_value, audio,
                                             progress=report_progress)
                report = out / "report.json"
                write_json(report, {"provider": "microsoft-online", "rows": [metrics]})
                note = "已读取本地缓存并导出 WAV。" if metrics["cache_hit"] else "Microsoft 语音已生成并缓存，可播放或下载 WAV。"
                return str(audio), metrics, str(report), note + " 发音仍需试听核对。", gr.update(choices=history_choices())
            report_progress(.02, "正在检查本地合成设置", "验证文稿和参考音色。")
            audio, metrics, report = synthesize(text_value, selected, seed_value, split_value, preset_value, format_value,
                                               draft=draft, progress_callback=report_progress)
            return audio, metrics, report, "本次语音已保存，可播放或下载。", gr.update(choices=history_choices())

        def generation(text_value, selected, seed_value, split_value, preset_value, format_value,
                       selected_provider, microsoft_voice, microsoft_rate, draft=False):
            def work(report_progress):
                return generate_result(text_value, selected, seed_value, split_value, preset_value, format_value,
                                       selected_provider, microsoft_voice, microsoft_rate, report_progress, draft)
            percent = 0
            for kind, data, elapsed in synthesis_events(work):
                if kind == "progress":
                    percent, stage, detail = data
                    yield (*[gr.skip() for _ in range(5)], progress_html(percent, stage, detail, elapsed=elapsed))
                elif kind == "result":
                    yield (*data, progress_html(100, "合成完成", "音频和报告已保存，可以试听或下载。", elapsed=elapsed))
                else:
                    message = str(data)
                    yield (gr.skip(), gr.skip(), gr.skip(), "本次生成未完成。" + message, gr.skip(),
                           progress_html(percent, "生成未完成", message, elapsed=elapsed, failed=True))
                    raise gr.Error(message)

        def create_and_notice(*args):
            result = create_voice(*args)
            if result[0].get("saved"):
                gr.Info("声音已入库，可在声音库试听或开始生成。")
            return result

        preview_outputs = [sample, voice_status, generate, generate_draft]
        reload_outputs = [state, voices, speaker, test_speaker, *preview_outputs, previous]
        refresh.click(reload, [speaker, test_speaker, provider], reload_outputs, queue=False)
        app.load(reload, [speaker, test_speaker, provider], reload_outputs, queue=False,
                 js="(...values) => { window.musiclibRestoreDraft?.(); return values; }")
        speaker.change(ui_call(preview_settings), [speaker, provider], preview_outputs, queue=False)
        def change_provider(value, selected):
            online = value == "microsoft"
            sample_value, label, normal_button, draft_button = preview_controls(selected, value)
            return (gr.update(visible=online), gr.update(visible=online),
                    gr.update(interactive=not online), gr.update(interactive=not online),
                    gr.update(interactive=not online), gr.update(interactive=not online),
                    gr.update(value=sample_value, visible=not online), label, normal_button, draft_button, health(value))
        provider.change(change_provider, [provider, speaker],
                        [ms_voice, ms_rate, speaker, preset, seed, split, *preview_outputs, state], queue=False)
        use_ms_voice.click(lambda value: ("microsoft", value, gr.update(selected="compose")),
                           library_ms_voice, [provider, ms_voice, navigation], queue=False)
        def changed_text(value):
            return character_count(value), "<p>文稿已修改，请点击「预览文本和术语」重新核对。</p>"

        text.input(changed_text, text, [count, reading], queue=False)
        prepare.click(ui_call(clean_text), text, [text, glossary, reading], queue=False).then(
            lambda value: (character_count(value), preview_html(value)), text, [count, reading], queue=False)
        synthesis_inputs = [text, speaker, seed, split, preset, delivery, provider, ms_voice, ms_rate]
        synthesis_outputs = [sound, sound_stats, sound_report, result_note, previous, task_progress]

        def generation_started(value):
            label = "正在读取缓存或连接 Microsoft 生成语音" if value == "microsoft" else "正在本机生成语音"
            return (label + "，请稍候。完成后会在下方显示新的成品；上一次的音频仍可试听。",
                    progress_html(0, "正在提交生成任务", "等待开始处理。"))

        def generation_finished(note):
            if note.startswith("正在本机生成语音") or note.startswith("正在读取缓存或连接 Microsoft"):
                return "本次生成未完成，请查看错误提示后重试。上一次的成品仍然保留。"
            return gr.skip()

        for button, function in ((generate, generation), (generate_draft, partial(generation, draft=True))):
            button.click(generation_started, provider, [result_note, task_progress], queue=False,
                         show_progress="hidden", scroll_to_output=True).then(
                ui_call(function), synthesis_inputs, synthesis_outputs,
                show_progress="hidden").then(
                    generation_finished, result_note, result_note, queue=False, show_progress="hidden")
        browse.click(open_library, None, [navigation, library_tabs], queue=False)
        new_voice.click(open_create, None, [navigation, library_tabs], queue=False)
        create_from_library.click(open_create, None, [navigation, library_tabs], queue=False)
        cancel_create.click(lambda: gr.update(selected="choose"), None, library_tabs, queue=False)
        library_voices.change(ui_call(select_info), library_voices, [library_sample, library_note], queue=False)
        for control in (search, filter_gender, filter_status):
            control.change(ui_call(filtered_voices), [search, filter_gender, filter_status],
                           [library_voices, library_sample, library_note, empty_note], queue=False)
        use_voice.click(lambda value: (*use_selected(value), "local"), library_voices,
                        [speaker, navigation, provider], queue=False)
        admit_button.click(ui_call(create_and_notice),
            [recording, title, transcript, license_text, voice_id, gender, role, room, keep_draft],
            [intake, speaker, library_voices, create_note]
        ).success(reload, [speaker, test_speaker, provider], reload_outputs)
        history_refresh.click(lambda: gr.update(choices=history_choices()), None, previous, queue=False)
        load_previous.click(ui_call(history_result), previous,
                            [sound, sound_stats, sound_report, result_note, previous_text], queue=False)
        reuse.click(lambda value: value, previous_text, text, queue=False).then(changed_text, text, [count, reading], queue=False)
        batch_button.click(ui_call(run_lesson), [csv_file, batch_name, limit, batch_preset, batch_delivery, resume, batch_draft],
                           [batch_audio, batch_report, batch_stats]).success(
                               lambda: gr.update(choices=history_choices()), None, previous)
        test_button.click(ui_call(test_voice), [test_speaker, test_seed, test_preset], [test_result, test_file]
                          ).success(reload, [speaker, test_speaker, provider], reload_outputs)
        inspect.click(ui_call(inspect_audio), [check_file, check_text], [inspection, inspection_report])
        from mobile_server import enable as enable_mobile, disable as disable_mobile
        mobile_enable.click(ui_call(enable_mobile), None, [mobile_status, mobile_address, mobile_pairing], queue=False)
        mobile_disable.click(disable_mobile, None, [mobile_status, mobile_address, mobile_pairing], queue=False)
    return app

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=7860)
    args = parser.parse_args()
    from starlette.middleware import Middleware
    from studio_session import UIVersionMiddleware, revision
    from microsoft_server import start_bridge
    try:
        microsoft_bridge = start_bridge()
    except OSError:
        print("桌面学习 App 的在线语音端口已占用；配音工作台仍可直接在线合成。", flush=True)
    studio().queue(default_concurrency_limit=1).launch(server_name="127.0.0.1", server_port=args.port,
        share=False, quiet=False, allowed_paths=[str(BANK / "refs"), str(BANK / "tests"), str(OUTPUTS)],
        blocked_paths=[str(BANK / "raw"), str(BANK / "voices.json"), str(ROOT / "runtime" / "microsoft-session.json")],
        app_kwargs={"middleware": [Middleware(UIVersionMiddleware, version=revision())]})
