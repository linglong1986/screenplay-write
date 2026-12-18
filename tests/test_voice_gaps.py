"""Every episode gets a text scan. Only a complete timeline can supply gap lengths."""
import json
from pathlib import Path
import re
import unittest

from scripts import analyze_dialogue, check_script, find_cases


ROOT = Path(__file__).resolve().parents[1]


def script(body, n=1):
    return (f"第{check_script.chinese(n)}集\n{n}-1 室内 日 内\n"
            f"出场人物：甲，乙\n{body}\n（本集完）\n")


def review(body, **info):
    report = analyze_dialogue.analyze(script(body), context={"1": info})
    if not report["episodes"]:
        raise AssertionError(report["issues"])
    return report["episodes"][0]["voice_gaps"]


class OpeningTest(unittest.TestCase):
    def test_every_episode_including_immediate_dialogue_and_missing_voice(self):
        text = script("甲（低声）：别动。", 8) + script("△乙伸手。", 9)
        a, b = analyze_dialogue.analyze(text, start=8, expected=2)["episodes"]
        self.assertEqual(a["voice_gaps"]["candidates"], [])
        first = a["voice_gaps"]["opening"]
        self.assertEqual(first["first_cue"], dict(line=4, speaker="甲", scene="8-1", channel="dialogue"))
        self.assertIsNone(b["voice_gaps"]["opening"]["first_cue"])
        for ep in (a, b):
            item = ep["voice_gaps"]["opening"]
            self.assertEqual(item["basis"], "待核")
            self.assertIsNone(item["first_voice_seconds"])
            self.assertIsNone(item["review_range"])

    def test_draft_cue_after_effects_ellipsis_and_scene_change_keeps_original_row(self):
        text = script("【VO】雷声。\n甲：……\n1-2 门口 日 外\n出场人物：甲，乙\n【字幕：翌日】\n乙（画外）：住手！")
        ep = analyze_dialogue.analyze(text, input_format="draft")["episodes"][0]
        self.assertEqual(ep["voice_gaps"]["opening"]["first_cue"],
                         dict(line=9, speaker="乙", scene="1-2", channel="vo"))

    def test_timed_boundaries_even_with_no_leading_action_or_no_gap(self):
        cases = [(0, "核实首秒"), (1, "核实首秒"), (1.001, "核对能否"), (2, "核对能否"),
                 (2.001, "必查首句"), (2.999, "必查首句"), (3, "保留理由"),
                 (5, "保留理由"), (5.001, "原则上退修")]
        for start, check in cases:
            with self.subTest(start=start):
                item = review("甲（OS）：来不及了。", seconds=10, source="cut",
                              speech_intervals=[[8, 9], [start, 6]])["opening"]
                self.assertEqual(item["first_cue"]["channel"], "os")
                self.assertEqual(item["first_voice_seconds"], start)
                self.assertEqual(item["review_range"], [start, start])
                self.assertEqual(item["basis"], "首声候选")
                self.assertIn(check, item["attention"])

    def test_paper_upper_bound_cannot_generate_a_timeline(self):
        for upper, prompt in [(2.4, "前移"), (3, "保留理由"), (5.1, "原则上退修")]:
            result = review("△乙抬手。\n乙（急）：别走！", opening_estimate=[0.7, upper])
            self.assertIsNone(result["timeline"])
            item = result["opening"]
            self.assertIsNone(item["first_voice_seconds"])
            self.assertEqual(item["source"], "estimate")
            self.assertEqual(item["review_range"], [0.7, upper])
            self.assertIn(prompt, item["attention"])

    def test_filler_and_effective_line_use_separate_clocks(self):
        result = review("甲（低声）：呃。\n乙（急）：别动！", seconds=8, source="readthrough",
                        speech_intervals=[[0.4, 1], [3.2, 7]], effective_start=3.2)
        self.assertEqual(result["opening"]["first_voice_seconds"], 0.4)
        self.assertEqual(result["opening"]["review_range"], [3.2, 3.2])
        self.assertIn("保留理由", result["opening"]["attention"])
        self.assertEqual(result["timeline"]["review_count"], 0)

    def test_silent_episode_and_conflicting_sources(self):
        context = dict(seconds=12, source="cut", speech_intervals=[])
        item = review("△甲抬手。", **context)["opening"]
        self.assertIsNone(item["first_voice_seconds"])
        self.assertEqual(item["review_range"], [12, 12])
        self.assertIn("原则上退修", item["attention"])
        conflict = review("甲（OS）：快跑！", **context)["opening"]
        self.assertEqual(conflict["basis"], "待核")
        self.assertIsNone(conflict["review_range"])

    def test_invalid_estimates_and_effective_starts(self):
        timed = dict(seconds=9, source="cut", speech_intervals=[[1, 2], [4, 8]])
        bad = [dict(opening_estimate=x) for x in (None, [], [-1, 2], [2, 1], [True, 2], [1, float("inf")])]
        bad += [dict(timed, effective_start=t) for t in (True, 0, 2, 3, 8, "1")]
        bad += [dict(timed, opening_estimate=[1, 2]), dict(effective_start=1)]
        for info in bad:
            with self.subTest(info=info), self.assertRaises(ValueError):
                review("甲（OS）：快跑！", **info)

    def test_lookup_and_review_paths_require_opening_evidence(self):
        guide = (ROOT / "references/voice-gaps.md").read_text(encoding="utf-8").strip()
        for term in ("开场没台词", "开场无台词", "首句有效人声"):
            self.assertEqual(find_cases.search(term), guide)
        for term in ("HG03", "HG09", "严格审查", "Gemini 修改指令"):
            self.assertIn("开场首句有效人声", find_cases.search(term))
        book = (ROOT / "assets/workbook.md").read_text(encoding="utf-8")
        for n in (11, 12, 17):
            self.assertIn("开场首句有效人声", book.split(f"## T{n} ", 1)[1].split("\n## ", 1)[0])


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
