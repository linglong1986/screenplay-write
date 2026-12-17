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


class ProductionDialogueTest(unittest.TestCase):
    def test_turn_spans_actions_technical_marks_and_effects(self):
        text = script(1, """甲（看表）：这个时候。你听我说完！
△乙皱眉。
【字幕：星期六】
【VO】雨声。
甲（停顿）：【近景】还有一件事。
乙（低声）：行。
甲（低声）：真行？""")
        ep = density.analyze(text)["episodes"][0]
        self.assertEqual([t["han"] for t in ep["turn_details"]], [14, 1, 2])
        self.assertEqual(ep["spoken"]["longest"]["han"], 9)
        self.assertEqual(ep["spoken"]["longest_sentence_approx"]["part"], 2)
        self.assertEqual(ep["spoken"]["longest_sentence_approx"]["han"], 5)
        turn = ep["dialogue"]["longest_turn"]
        self.assertEqual((turn["first_line"], turn["last_line"], turn["entries"]), (4, 8, 2))
        self.assertEqual(turn["han"], 14)
        self.assertEqual(ep["scenes"][0]["subtitles"]["han"], 3)
        self.assertEqual(ep["scenes"][0]["sound_rows"], 1)
        self.assertNotIn("还有一件事", str(ep))

    def test_scene_or_channel_breaks_a_turn_and_silence_survives(self):
        text = script(8, """甲（OS）：走。
甲（小声）：开门。
【VO】甲（录音）：回来。
8-2 门外 日 外
出场人物：甲
【VO】甲（录音）：回来吧。
8-3 门口 日 外
出场人物：甲
△甲犹豫了一下。""")
        ep = density.analyze(text, start=8)["episodes"][0]
        self.assertEqual([s["scene"] for s in ep["scenes"]], ["8-1", "8-2", "8-3"])
        self.assertEqual([s["spoken"]["han"] for s in ep["scenes"]], [5, 3, 0])
        self.assertIsNone(ep["scenes"][2]["longest"])
        self.assertEqual(ep["scenes"][0]["longest"]["channel"], "dialogue")
        self.assertEqual(ep["vo"]["longest_turn"]["scene"], "8-2")
        self.assertEqual([t["channel"] for t in ep["turn_details"]], ["os", "dialogue", "vo", "vo"])
        self.assertEqual(ep["spoken"]["turns"], 4)
        self.assertEqual(ep["spoken"]["longest_turn"]["han"], 3)

    def test_turn_review_is_optional_and_inclusive_only_at_forty(self):
        for n, label in [(25, None), (26, "检查接话点"), (39, "检查接话点"), (40, "重点复核")]:
            with self.subTest(n=n):
                body = '甲（OS）：' + '甲' * 15 + '。\n△乙举手。\n甲（OS）：' + '乙' * (n - 15)
                text = script(1, body)
                report = density.analyze(text)
                self.assertNotIn("turn_review", report)
                self.assertNotIn("attention", report["episodes"][0]["turn_details"][0])
                report = density.analyze(text, review_turns=True)
                self.assertFalse(report["issues"])
                turn = report["episodes"][0]["turn_details"][0]
                self.assertEqual(turn["han"], n)
                self.assertEqual(turn.get("attention"), label)

    def test_budget_is_an_estimate_and_includes_all_three_channels(self):
        text = script(1, "甲（OS）：想想。\n乙（低声）：可以。\n【VO】甲（电话）：一定回来。")
        ctx = dict(target_seconds=3, reserve_seconds=1.5, han_per_second=4)
        ep = density.analyze(text, context={"1": ctx})["episodes"][0]
        self.assertEqual(ep["budget_estimate"], dict(available_seconds=1.5, budget_han=6,
                          delta_han=2, speech_seconds=2, total_seconds=3.5))
        self.assertNotIn("per_minute", ep["spoken"])
        self.assertNotIn("measured_delta_seconds", ep)
        for source in ("estimate", "cut", "readthrough"):
            ep = density.analyze(text, context={"1": dict(ctx, source=source, seconds=2.75)})["episodes"][0]
            self.assertEqual(ep["budget_estimate"]["delta_han"], 2)
            if source == "estimate":
                self.assertNotIn("measured_delta_seconds", ep)
            else:
                self.assertEqual(ep["measured_delta_seconds"], -0.25)

    def test_decimal_budget_and_silent_scene(self):
        text = script(1, "△甲打开门。")
        ctx = dict(target_seconds=120, reserve_seconds=10, han_per_second=2.3)
        ep = density.analyze(text, context={"1": ctx})["episodes"][0]
        self.assertEqual(ep["budget_estimate"]["budget_han"], 253)
        self.assertEqual(ep["budget_estimate"]["speech_seconds"], 0)
        self.assertEqual(ep["turn_details"], [])
        self.assertIsNone(ep["spoken"]["longest_turn"])
        self.assertIsNone(ep["spoken"]["longest_sentence_approx"])
        other = density.analyze(text, context={"1": {"target_seconds": 90}})["episodes"][0]
        self.assertNotIn("budget_estimate", other)

    def test_partial_or_invalid_budget_is_rejected(self):
        ctx = dict(target_seconds=60, reserve_seconds=15, han_per_second=4)
        bad = [{k: v for k, v in ctx.items() if k != missing} for missing in ctx]
        for k, values in [("reserve_seconds", (-1, False, "15", 61, float("nan"))),
                          ("han_per_second", (0, True, None, float("inf"), -1))]:
            bad.extend({**ctx, k: value} for value in values)
        for context in bad:
            with self.subTest(context=context), self.assertRaises(ValueError):
                density.analyze(script(1, "△甲举手。"), context={"1": context})

    def test_production_guide_reproducible_cli_example(self):
        args = [sys.executable, "-B", "scripts/analyze_dialogue.py", "assets/hongguo-original.txt",
                "--expected-episodes", "3", "--context", "assets/dialogue-budget-example.json",
                "--review-turns"]
        report = json.loads(subprocess.check_output(args, cwd=ROOT))
        eps = report["episodes"]
        self.assertEqual([x["budget_estimate"]["budget_han"] for x in eps], [180, 228, 280])
        self.assertEqual([x["spoken"]["han"] for x in eps], [93, 83, 60])
        self.assertEqual([[s["spoken"]["han"] for s in ep["scenes"]] for ep in eps],
                         [[31, 62], [45, 38], [26, 34]])
        self.assertEqual([x["vo"]["longest_turn"]["entries"] for x in eps], [1, 1, 3])
        for ep in eps:
            for key in (*density.CHANNELS, "spoken"):
                self.assertEqual(ep[key]["han"], sum(s[key]["han"] for s in ep["scenes"]))
            self.assertEqual(ep["spoken"]["han"], sum(t["han"] for t in ep["turn_details"]))
        marks = [(t["first_line"], t["last_line"], t["han"]) for ep in eps
                 for t in ep["turn_details"] if "attention" in t]
        self.assertEqual(marks, [(55, 55, 27), (71, 76, 26), (83, 88, 27)])
