"""Regression checks for script formatting and scope-preserving revisions."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts import check_revision, check_script

ROOT = Path(__file__).resolve().parents[1]


class RevisionTest(unittest.TestCase):
    def test_timed_dialogue_keeps_speaker_cue_and_time(self):
        original = "00:01:02 甲（低声）：我在。"
        for after, rule in [
            ("00:01:02 乙（高声）：我在。", "SPEAKER_OR_VOICE"),
            ("00:01:02 甲（OS）：我在。", "SPEAKER_OR_VOICE"),
            ("00:01:02 甲（高声）：我在。", "CUE"),
            ("00:09:02 甲（低声）：我在。", "CUE"),
            ("00:01:02 甲（低声）：", "MISSING_TEXT"),
            ("00:01:02 甲（低声）：我在。00:02:01", "TIMECODE"),
        ]:
            with self.subTest(after=after):
                report = check_revision.compare(original, after, "dialogue")
                self.assertIn(rule, {e["rule"] for e in report["errors"]})

    def test_speaker_filter_accepts_only_text_edits(self):
        for stamp in ("", "00:01:02 ", "[00:02:03.400] ", "【01:03】", "00:02:01,230 "):
            with self.subTest(stamp=stamp):
                original = stamp + "【VO】甲（电话里）：我在。"
                edited = original.replace("我在。", "在呢。")
                report = check_revision.compare(original, edited, "dialogue", "甲")
                self.assertFalse(report["errors"])

    def test_metadata_and_subtitle_timing_are_protected(self):
        for line in ("字幕：上海", "标题：上海", "00:00:03 字幕：上海", "【字幕：上海】",
                     "00:00:03,000 --> 00:00:08,000", "00:01:02 △甲开门。", "00:01:02 【VO】门铃响。"):
            with self.subTest(line=line):
                after = line.replace("上海", "成都").replace("00:00:03", "00:00:05").replace("01:02", "01:03")
                self.assertTrue(check_revision.compare(line, after)["errors"])

    def test_revision_cli_rejects_a_speaker_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            files = [Path(tmp) / name for name in ("before.txt", "after.txt")]
            for path, name in zip(files, ("甲", "乙")):
                path.write_text(f"00:01:02 {name}（低声）：我在。", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-B", ROOT / "scripts/check_revision.py", *files, "--scope", "dialogue"],
                capture_output=True, encoding="utf-8",
            )
            self.assertEqual(result.returncode, 1)
            self.assertTrue(json.loads(result.stdout)["errors"])


class ScriptTest(unittest.TestCase):
    def check_line(self, line):
        return check_script.check(f"第一集\n1-1 小屋 日 内\n出场人物：甲\n△甲看向门外。\n{line}\n（本集完）")

    def test_invalid_voice_is_not_a_sound_effect(self):
        for line, rule in [
            ("【VO】乙:我来。", "DIALOGUE"),
            ("【VO】乙(电话里):我来。", "DIALOGUE"),
            ("【VO】乙（电话里）：我来。", "SPEAKER"),
            ("甲（低声）:我来。", "DIALOGUE"),
            ("甲（ ）：我来。", "CUE"),
            ("甲（低声）：**我来。**", "ASTERISK"),
            ("△*开门。*", "ASTERISK"),
            ("【内部说明】删掉这行。", "NOT_BODY"),
        ]:
            with self.subTest(line=line):
                result = self.check_line(line)
                self.assertIn(rule, {e["rule"] for e in result["issues"] if e["level"] == "ERROR"})

    def test_valid_cues_and_sound(self):
        for line in ("【VO】门铃响。", "【VO】甲（电话里）：我来。", "甲（OS）：我来。", "【特写】屏幕亮起。"):
            with self.subTest(line=line):
                self.assertFalse(self.check_line(line)["issues"])

    def test_bundled_scripts(self):
        for path in (ROOT / "assets").glob("*.txt"):
            with self.subTest(file=path.name):
                start = 18 if path.name == "serial-original.txt" else 1
                result = check_script.check(path.read_text(encoding="utf-8-sig"), start=start)
                self.assertFalse(result["issues"])


if __name__ == "__main__":
    unittest.main()
