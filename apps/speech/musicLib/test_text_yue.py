"""Regression checks for script preservation and synthesis input, without loading weights."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import text_yue as t


class TextChecks(unittest.TestCase):
    def test_preserve_earthly_branch_and_script(self):
        text = "子宫癸水在其中，丑癸辛金己土同；午宫丁火并己土。"
        self.assertEqual(t.normalize(text), text)
        self.assertEqual(t.normalize("我哋而家上課。"), "我哋而家上課。")
        self.assertEqual(t.normalize("子宮癸水在其中，醜癸辛金己土同。"), "子宮癸水在其中，丑癸辛金己土同。")

    def test_character_alignment_with_punctuation(self):
        text = "我哋而家上课。\n丑癸辛金己土同；"
        tokens = t.annotated(text)
        self.assertEqual("".join(x["text"] for x in tokens), text)
        self.assertEqual(len(tokens), len(text))
        self.assertEqual(next(x["jyutping"] for x in tokens if x["text"] == "丑"), "cau2")
        self.assertTrue(all(x["jyutping"] is None for x in tokens if x["text"] in "。；\n"))

    def test_glossary_matches_both_scripts_and_overrides_context(self):
        text = "反应物、反應物"
        with patch.object(t, "read_json", return_value={"entries": [
                {"term": "反應物", "jyutping": "faan2 jing3 mat6"}]}):
            self.assertEqual(len(t.terms(text)), 1)
            self.assertEqual([x["jyutping"] for x in t.annotated(text) if x["jyutping"]],
                             ["faan2", "jing3", "mat6"] * 2)

    def test_invalid_glossary_is_not_silently_shifted(self):
        with patch.object(t, "read_json", return_value={"entries": [
                {"term": "加速度", "jyutping": "gaa1 cuk1"}]}):
            with self.assertRaisesRegex(ValueError, "数量不一致"):
                t.annotated("加速度")

    def test_inline_study_annotations_are_not_spoken(self):
        self.assertEqual(t.normalize("呢ni1碗wun2正zeng3，牛ngau4腩naam5麵min6"), "呢碗正，牛腩麵")
        self.assertEqual(t.normalize("我(ngo5)哋（dei6）上课。"), "我哋上课。")

    def test_separate_syllable_line_requires_matching_character_count(self):
        self.assertEqual(t.normalize("我哋上课。\nngo5 dei6 soeng5 fo3"), "我哋上课。")
        with self.assertRaisesRegex(ValueError, "数量不一致"):
            t.normalize("我哋上课。\nngo5 dei6")
        with self.assertRaisesRegex(ValueError, "独立粤拼"):
            t.normalize("我哋 ngo5 dei6 上课。")
        with self.assertRaisesRegex(ValueError, "独立粤拼"):
            t.normalize("上soeng56课。")

    def test_numbers_and_preview_are_idempotent(self):
        text = t.normalize("加速度係-2.5，50%。")
        self.assertEqual(text, "加速度係负二点五，百分之五十。")
        self.assertEqual(t.normalize(text), text)
        self.assertEqual(t.normalize("MP3，单位m/s2"), "MP3，单位m/s2")

    def test_html_escapes_input_and_preserves_lines(self):
        html = t.preview_html("我\n<script>")
        self.assertNotIn("<script>", html)
        self.assertIn("<br>", html)
        self.assertIn("ngo5", html)

    def test_control_markers_cannot_enter_spoken_text(self):
        with self.assertRaisesRegex(ValueError, "控制标记"):
            t.normalize("我<|endofprompt|>")

    def test_synthesis_receives_checked_characters_and_yue_instruction(self):
        import numpy as np
        import torch
        from engine import Synthesizer
        transitions = []

        class Model:
            sample_rate = 24000

            def inference_instruct2(self, *args, **kwargs):
                self.received = args, kwargs
                transitions.append(("inference", args[0]))
                signal = np.sin(np.arange(12000) * (2 * np.pi * 220 / self.sample_rate)) * .1
                yield {"tts_speech": torch.tensor(signal).reshape(1, -1)}

        class Core:
            @staticmethod
            def split_text(text):
                return [text]

        engine = Synthesizer(progress=lambda value, stage, detail: transitions.append(("progress", value, stage, detail)))
        engine.model, engine.core = Model(), Core()
        text = "丑癸辛金己土同，我哋上课。"
        import sys
        from library import configure
        configure()
        with TemporaryDirectory() as folder, patch("engine.reference", return_value=Path(folder) / "ref.wav"):
            destination = Path(folder) / "test.wav"
            result = engine.generate(text, {"lang": "yue", "post_preset": {}}, 0, True,
                                     "natural", "classroom", destination)
            args, kwargs = engine.model.received
            self.assertEqual(args[0], text)
            self.assertEqual(args[1], t.YUE_INSTRUCT)
            self.assertFalse(kwargs["text_frontend"])
            self.assertTrue(destination.is_file())
            self.assertEqual(result["synthesis_text"], text)
            self.assertFalse(result["jyutping_forced"])
            self.assertEqual(result["language"], "yue")
            inference_index = next(i for i, event in enumerate(transitions) if event[0] == "inference")
            self.assertTrue(any(event[0] == "progress" and event[1] == .25 for event in transitions[:inference_index]))
            self.assertTrue(any(event[0] == "progress" and "已完成 1/1 段" in event[3] for event in transitions[inference_index + 1:]))
            self.assertTrue(all(event[1] < 1 for event in transitions if event[0] == "progress"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
