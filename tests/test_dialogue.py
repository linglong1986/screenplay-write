"""台词统计与格式、改稿范围的回归检查。"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts import analyze_dialogue as density, check_revision, check_script

ROOT = Path(__file__).resolve().parents[1]


def script(number, body):
    return (f"第{check_script.chinese(number)}集\n{number}-1 店里 日 内\n"
            f"出场人物：甲，乙\n{body}\n（本集完）\n")


class DialogueTest(unittest.TestCase):
    def test_channels_captions_actions_and_sound(self):
        sample = (ROOT / "assets/sample-original.txt").read_text(encoding="utf-8")
        ep = density.analyze(sample)["episodes"][0]
        self.assertEqual([ep[key]["entries"] for key in (*density.CHANNELS, "spoken")], [10, 0, 3, 13])
        self.assertEqual((ep["action_rows"], ep["sound_rows"], ep["subtitles"]["entries"]), (13, 4, 2))
        self.assertEqual(ep["speakers"]["苏妈"]["vo"]["entries"], 3)
        self.assertEqual(ep["dialogue"]["mean_han"], 11)
        self.assertEqual(ep["dialogue"]["longest"]["line"], 12)
        self.assertNotIn("review", ep)
        self.assertNotIn("per_minute", ep["spoken"])

    def test_sentences_entries_and_turns_differ(self):
        body = """甲（OS）：一。二！三？四。
△甲站定。
【VO】音乐起。
甲（OS）：五
甲（低声）：你好？！
甲（看表）：走。
乙（点头）：好。
【VO】乙（电话）：喂？
1-2 门口 日 外
出场人物：乙
【VO】乙（电话）：听见了。"""
        ep = density.analyze(script(1, body))["episodes"][0]
        self.assertEqual([ep["os"][k] for k in ("entries", "sentences_approx", "turns")], [2, 5, 1])
        self.assertEqual(ep["dialogue"]["turns"], 2)
        self.assertEqual(ep["vo"]["turns"], 2)
        self.assertEqual(ep["spoken"]["turns"], 5)
        self.assertEqual(ep["spoken"]["sentences_approx"], 10)
        self.assertEqual(ep["speakers"]["甲"]["spoken"]["entries"], 4)

    def test_length_ignores_marks_and_captions(self):
        text = script(1, "【字幕：店名】\n甲（低声）：【字幕：下午】去 A3 吗？【特写】\n乙（笑）：「我去！」")
        ep = density.analyze(text)["episodes"][0]
        self.assertEqual(ep["subtitles"], dict(entries=2, han=4, characters=4))
        self.assertEqual(ep["dialogue"]["han"], 4)
        self.assertEqual(ep["dialogue"]["characters"], 10)
        self.assertEqual(ep["dialogue"]["sentences_approx"], 2)
        self.assertEqual(ep["dialogue"]["longest"]["scene"], "1-1")
        self.assertEqual(ep["dialogue"]["longest"]["line"], 5)

    def test_silent_pause_and_leading_ellipsis_do_not_add_sentences(self):
        body = "甲（轻声）：……你说。\n乙（犹豫）：……"
        stats = density.analyze(script(1, body))["episodes"][0]["dialogue"]
        self.assertEqual((stats["entries"], stats["sentences_approx"]), (2, 1))

    def test_valid_zero_and_missing_are_different(self):
        ep = density.analyze(script(1, "△甲开门。"))["episodes"][0]
        self.assertEqual(ep["spoken"]["entries"], 0)
        self.assertIsNone(ep["dialogue"]["mean_han"])
        self.assertIsNone(ep["spoken"]["longest"])
        for bad in ("", "第一集大纲\n去买菜。", script(1, "△甲开门。\n甲说你好"),
                    script(1, "甲：你好。"), script(1, "甲（OS）：你好。").replace("（本集完）", "")):
            with self.subTest(bad=bad):
                report = density.analyze(bad)
                self.assertTrue(report["issues"])
                self.assertEqual(report["episodes"], [])
        self.assertEqual(density.analyze(script(1, "△开门。"), expected=2)["episodes"], [])

    def test_batch_uses_actual_numbers_and_measured_time_only(self):
        text = (ROOT / "assets/serial-original.txt").read_text(encoding="utf-8")
        context = {"18": dict(kind="推进", target_seconds=90, source="readthrough", seconds=75),
                   "19": dict(kind="推进", target_seconds=90, source="estimate", seconds=84)}
        report = density.analyze(text, 18, 2, context)
        a, b = report["episodes"]
        self.assertEqual(a["spoken"]["per_minute"]["entries"], 12)
        self.assertEqual(a["spoken"]["per_minute"]["han"], round(a["spoken"]["han"] * 0.8, 2))
        self.assertNotIn("per_minute", b["spoken"])
        self.assertEqual(report["groups"][0]["episodes"], [18, 19])
        self.assertEqual(report["groups"][0]["medians"]["spoken"]["entries"], 13.5)
        self.assertEqual(a["delta_from_median"]["spoken"]["entries"], 1.5)
        self.assertEqual(b["delta_from_median"]["spoken"]["entries"], -1.5)

    def test_no_pooling_across_position_duration_or_function(self):
        text = "".join(script(i, f"甲（低声）：第{i}次。") for i in range(1, 8))
        context = {str(i): dict(kind="推进", target_seconds=90) for i in range(1, 7)}
        context["5"]["kind"] = "高潮"
        context["6"]["target_seconds"] = 60
        report = density.analyze(text, context=context)
        self.assertEqual([g["episodes"] for g in report["groups"]], [[2, 3]])
        self.assertNotIn("delta_from_median", report["episodes"][0])
        self.assertNotIn("per_minute", report["episodes"][0]["spoken"])

    def test_bad_timing_data_not_silently_used(self):
        text = script(1, "甲（低声）：走。")
        for bad in ([], {"2": {}}, {"1": None}, {"1": {"target_seconds": True}},
                    {"1": {"type": "推进"}}, {"1": {"kind": []}}, {"1": {"seconds": 60}},
                    {"1": {"source": "cut"}}, {"1": {"source": "unknown", "seconds": 10}},
                    {"1": {"source": "cut", "seconds": float("nan")}},
                    {"1": {"source": "cut", "seconds": 0}}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                density.analyze(text, context=bad)

    def test_reference_is_explicit_and_never_an_error(self):
        for band, limits in [("0–8", (0, 8)), ("9–17", (9, 17)), ("18–25", (18, 25)),
                             ("26–35", (26, 35)), ("36+", (36, 265))]:
            for n in limits:
                text = script(1, "△门开。\n" + "甲（低声）：好。\n" * n + "甲（OS）：走。")
                report = density.analyze(text, reference="dialogue")
                self.assertFalse(report["issues"])
                self.assertEqual(report["episodes"][0]["review"]["band"], band)
        report = density.analyze(script(1, "甲（OS）：是。\n" * 9), reference="spoken")
        self.assertEqual(report["episodes"][0]["review"]["band"], "9–17")

    def test_repeat_warning_does_not_erase_counts_or_print_lines(self):
        words = "这是测试完全相同的长句能不能保留位置。"
        text = script(1, f"甲（OS）：{words}\n乙（低声）：{words}")
        result = density.analyze(text)
        self.assertEqual(result["issues"][0]["rule"], "REPEAT")
        self.assertEqual(result["episodes"][0]["spoken"]["entries"], 2)
        self.assertNotIn(words, str(result))

    def test_keep_locked_words_and_voice_even_when_short(self):
        words = "一。二！三？四。"
        before = script(1, "甲（OS）：" + words)
        self.assertEqual(density.analyze(before)["episodes"][0]["os"]["sentences_approx"], 4)
        for after in (before.replace("！", "。"), before.replace("甲（OS）", "甲（笑）"),
                      before.replace("甲（OS）", "乙（OS）"), before.replace(words, "四。三？二！一。")):
            self.assertTrue(check_revision.compare(before, after, locks=[words])["errors"])

    def test_cli_is_read_only_and_reports_format_and_option_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "稿件.txt"
            data = script(1, "甲（轻声）：行。\n" * 44).encode("utf-8-sig")
            path.write_bytes(data)
            timing = Path(tmp) / "time.json"
            timing.write_text('{"1":{"source":"cut","seconds":120}}', encoding="utf-8")
            cmd = [sys.executable, "-B", str(ROOT / "scripts/analyze_dialogue.py"), str(path)]
            def run(*args):
                return subprocess.run(cmd + list(args), capture_output=True, cwd=tmp)
            proc = run("--context", str(timing), "--reference", "dialogue")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            ep = json.loads(proc.stdout)["episodes"][0]
            self.assertEqual(ep["dialogue"]["per_minute"]["entries"], 22)
            self.assertEqual(ep["review"]["band"], "36+")
            self.assertEqual(run("--expected-episodes", "2").returncode, 1)
            self.assertEqual(run("--start", "0").returncode, 2)
            self.assertEqual(run("--context", str(path)).returncode, 2)
            self.assertEqual(path.read_bytes(), data)
            self.assertEqual(set(Path(tmp).iterdir()), {path, timing})
