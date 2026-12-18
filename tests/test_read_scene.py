"""Keep the paper readings tied to actual screenplay lines and speaker channels."""
from pathlib import Path
import unittest

from scripts.read_scene import read_scene


ASSETS = Path(__file__).resolve().parents[1] / "assets"
SAMPLE = """第一集
1-1 走廊 夜 内
出场人物：方玉，吴明

△方玉拿起电话。
【VO】铃响。
【VO】吴明（电话）：我到家了。【字幕：凌晨三点】
方玉（OS）：他又骗我。
方玉（对着电话）：吴明，你回头。
1-2 楼下 夜 外
出场人物：吴明
△吴明回头。
（本集完）
"""


class ReadSceneTest(unittest.TestCase):
    def test_action_keeps_subtitles_and_silent_scene(self):
        self.assertEqual(read_scene(SAMPLE, "action"),
                         "1-1\n5　△方玉拿起电话。\n7　【字幕：凌晨三点】\n\n1-2\n12　△吴明回头。")
        self.assertEqual(read_scene(SAMPLE, "sound", ["1-2"]), "1-2\n（本场无对应行）")

    def test_sound_separates_speech_and_effects_without_captions(self):
        self.assertEqual(read_scene(SAMPLE, "sound", ["1-1"]),
                         "1-1\n6　音效　铃响。\n7　VO　吴明（电话）：我到家了。\n"
                         "8　OS　方玉：他又骗我。\n9　现场　方玉：吴明，你回头。")

    def test_adaptation_keeps_visual_evidence_separate_from_private_thought(self):
        text = (ASSETS / "sample-adaptation.txt").read_text(encoding="utf-8")
        action = read_scene(text, "action")
        sound = read_scene(text, "sound")
        self.assertIn("【特写】调令上的两行字", action)
        self.assertNotIn("头一回我就看出来了", action)
        self.assertIn("OS　小安：头一回我就看出来了。", sound)
        self.assertNotIn("本周五报到", sound)

    def test_blind_keeps_every_spoken_word_but_not_labels_or_cues(self):
        self.assertEqual(read_scene(SAMPLE, "blind", ["1-1"]),
                         "1-1\n6　音效　铃响。\n7　VO　我到家了。\n"
                         "8　OS　他又骗我。\n9　现场　吴明，你回头。")

    def test_draft_keeps_blank_lines_in_position_and_identifies_recall(self):
        text = (ASSETS / "drafts/example.txt").read_text(encoding="utf-8")
        with self.assertRaises(ValueError):
            read_scene(text, "sound")
        out = read_scene(text, "blind", input_format="draft")
        for row in ("13　OS　他还要守着这家店？", "23　VO　袋子怎么没带出来？",
                    "27　回忆VO　底片还得留在店里。"):
            self.assertIn(row, out)
        self.assertNotIn("程师傅", out)

    def test_batch_in_script_order_and_missing_selection(self):
        text = (ASSETS / "serial-original.txt").read_text(encoding="utf-8")
        out = read_scene(text, "sound", ["19-1", "18-2", "19-1"], start=18)
        self.assertLess(out.index("18-2"), out.index("19-1"))
        self.assertNotIn("18-1", out)
        self.assertNotIn("19-2", out)
        self.assertEqual(out.count("19-1"), 1)
        self.assertIn("VO　梁叔（电话里）", out)
        with self.assertRaisesRegex(ValueError, "未找到场号 20-1"):
            read_scene(text, "sound", ["19-1", "20-1"], start=18)

    def test_invalid_or_unknown_lines_do_not_create_partial_readings(self):
        for bad, rule in (("吴明：走。", "DIALOGUE"), ("他回头。", "UNKNOWN")):
            with self.subTest(rule=rule), self.assertRaisesRegex(ValueError, "第 12 行 " + rule):
                read_scene(SAMPLE.replace("△吴明回头。", bad), "sound", ["1-1"])


if __name__ == "__main__":
    unittest.main()
