"""Every episode gets a text scan. Only a complete timeline can supply gap lengths."""
import json
from pathlib import Path
import re
import unittest

from scripts import analyze_dialogue, check_script


ROOT = Path(__file__).resolve().parents[1]


def script(body, n=1):
    return (f"第{check_script.chinese(n)}集\n{n}-1 室内 日 内\n"
            f"出场人物：甲，乙\n{body}\n（本集完）\n")


def review(body, **info):
    report = analyze_dialogue.analyze(script(body), context={"1": info})
    if not report["episodes"]:
        raise AssertionError(report["issues"])
    return report["episodes"][0]["voice_gaps"]


class VoiceGapsTest(unittest.TestCase):
    def test_scene_cuts_effects_subtitles_and_ellipsis_do_not_restart_clock(self):
        body = """△甲独处。
甲（OS）：A
△甲起身。
【VO】音乐起。
1-2 车内 日 内
出场人物：甲，乙
【字幕：路上】
甲（停顿）：……
△车子驶出。
【VO】乙（电话）：B
△甲回头。
甲（轻声）：C
【VO】风声。"""
        result = review(body, seconds=90, source="cut")
        self.assertIsNone(result["timeline"])
        spans = result["candidates"]
        self.assertEqual([(g["position"], g["first_line"], g["last_line"]) for g in spans],
                         [("开场", 4, 4), ("中段", 6, 12), ("中段", 14, 14), ("集尾", 16, 16)])
        self.assertEqual((spans[1]["first_scene"], spans[1]["last_scene"]), ("1-1", "1-2"))
        self.assertEqual((spans[1]["previous_voice_line"], spans[1]["next_voice_line"]), (5, 13))
        self.assertNotIn("seconds", spans[1])

    def test_missing_intervals_and_explicitly_unvoiced_episodes_differ(self):
        text = script("△甲独处。", 18) + script("【VO】雷声。", 19)
        context = {"19": dict(seconds=12, source="cut", speech_intervals=[])}
        a, b = analyze_dialogue.analyze(text, 18, 2, context)["episodes"]
        self.assertIsNone(a["voice_gaps"]["timeline"])
        self.assertEqual(b["voice_gaps"]["candidates"][0]["position"], "全集")
        self.assertEqual(b["voice_gaps"]["timeline"]["gaps"], [
            dict(start=0, end=12, seconds=12, position="全集", attention="重点复核")])
        self.assertNotIn("check_source", b["voice_gaps"])
        self.assertIn("check_source", review("甲（OS）：A", **context["19"]))

    def test_documented_example_with_overlap_and_two_thresholds(self):
        guide = (ROOT / "references/voice-gaps.md").read_text(encoding="utf-8")
        example = json.loads(re.search(r'```json\n(.*?)\n```', guide, re.S)[1])
        result = review("甲（OS）：A\n【VO】乙（电话）：B\n甲（低声）：C", **example["1"])
        self.assertEqual(result["candidates"], [])
        timeline = result["timeline"]
        self.assertEqual(timeline["source"], "estimate")
        self.assertEqual([g["seconds"] for g in timeline["gaps"]], [3, 5, 5.5])
        self.assertEqual([g["attention"] for g in timeline["gaps"]], ["复核", "复核", "重点复核"])
        self.assertEqual((timeline["longest_seconds"], timeline["review_count"],
                          timeline["priority_count"]), (5.5, 3, 1))

    def test_unsorted_nested_and_adjacent_voice_including_cross_scene_audio(self):
        body = "甲（OS）：A\n1-2 车内 日 内\n出场人物：甲\n△车停。"
        result = review(body, source="readthrough", seconds=9,
                        speech_intervals=[[6, 9], [1, 2], [0, 6], [0, 6]])
        self.assertTrue(result["candidates"])
        self.assertEqual(result["timeline"]["gaps"], [])
        self.assertEqual(result["timeline"]["longest_seconds"], 0)

    def test_short_and_fractional_gaps_keep_precision(self):
        result = review("甲（OS）：A", source="cut", seconds=13,
                        speech_intervals=[[2.999, 3.2], [6.2, 7.9], [12.901, 13]])
        gaps = result["timeline"]["gaps"]
        self.assertEqual([g["seconds"] for g in gaps], [2.999, 3, 5.001])
        self.assertEqual([g.get("attention") for g in gaps], [None, "复核", "重点复核"])

    def test_bad_or_partial_timelines_are_not_silently_used(self):
        with self.assertRaises(ValueError):
            review("甲（OS）：A", speech_intervals=[])
        for val in (None, {}, [1, 2], [[2]], [[True, 2]], [[0, "3"]], [[-1, 0]],
                    [[1, 1]], [[2, 1]], [[1, 11]], [[1, float("nan")]], [[1, float("inf")]]):
            with self.subTest(val=val), self.assertRaises(ValueError):
                review("甲（OS）：A", seconds=10, source="estimate", speech_intervals=val)
