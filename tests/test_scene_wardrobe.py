"""编剧登记从同版正文提取，按集场、人物和服装核对。"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts import find_cases, scene_wardrobe as sw


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "assets/serial-original.txt"
EXAMPLE = ROOT / "assets/scene-wardrobe-example.json"


class SceneWardrobeTest(unittest.TestCase):
    def setUp(self):
        self.text = SCRIPT.read_text(encoding="utf-8")
        self.draft = sw.draft(self.text, 18)
        self.book = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        self.scenes = self.book["scenes"]

    def rules(self):
        return {(item["where"], item["rule"]) for item in sw.check(self.draft, self.book)["issues"]}

    def test_draft_keeps_the_whole_list_without_inventing_clothes(self):
        scenes = self.draft["scenes"]
        self.assertEqual(list(scenes), ["18-1", "18-2", "19-1", "19-2"])
        self.assertEqual(scenes["18-2"]["location_id"], scenes["19-1"]["location_id"])
        self.assertIn("团员们", scenes["19-2"]["cast"])
        self.assertIsNone(scenes["19-1"]["cast"]["梁叔"]["presence"])
        self.assertTrue(all(not c["looks"] for c in self.draft["characters"].values()))
        self.assertTrue(sw.check(self.draft, self.draft)["issues"])

    def test_example_resolves_locations_and_carries_the_apron_change(self):
        self.assertFalse(self.rules())
        self.assertEqual(len(self.book["locations"]), 2)
        self.assertEqual(self.scenes["19-1"]["cast"]["罗桂兰"]["in"], "未系围裙")
        self.assertEqual(self.scenes["19-1"]["cast"]["梁叔"]["presence"], "仅声音")
        guide = (ROOT / "references/scene-wardrobe.md").read_text(encoding="utf-8")
        self.assertEqual(find_cases.search("人物服装登记"), guide.strip())

    def test_empty_shot_and_time_of_day(self):
        text = "第一集\n1-1 北门 日 外\n出场人物：无\n△门开。\n1-2 北门 夜 外\n出场人物：无\n△门关。\n（本集完）"
        result = sw.draft(text)
        self.assertEqual(len(result["locations"]), 1)
        self.assertEqual(result["scenes"]["1-2"]["time"], "夜")
        self.assertFalse(result["characters"])

    def test_missing_scene_cast_or_location_and_stale_entries(self):
        self.scenes["20-1"] = self.scenes.pop("18-1")
        self.scenes["18-2"]["location_id"] = "L003"
        cast = self.scenes["19-2"]["cast"]
        cast["旧名"] = cast.pop("团员们")
        self.assertTrue({("18-1", "SCENE"), ("20-1", "EXTRA_SCENE"), ("18-2", "LOCATION"),
                         ("19-2 团员们", "CAST"), ("19-2 旧名", "EXTRA_CAST")} <= self.rules())

    def test_silent_cast_needs_a_look_and_voice_only_needs_evidence(self):
        self.scenes["19-2"]["cast"]["团员们"]["appearance_variant"] = None
        self.scenes["19-1"]["cast"]["梁叔"].pop("source")
        self.assertIn(("19-2 团员们", "LOOK"), self.rules())
        self.assertIn(("19-1 梁叔", "VOICE"), self.rules())

    def test_wrong_person_and_borrowed_look(self):
        self.scenes["18-1"]["cast"]["方梨"]["entity_id"] = "C002"
        self.scenes["19-2"]["cast"]["罗桂兰"]["appearance_variant"] = "J-hall"
        self.assertIn(("18-1 方梨", "CHARACTER"), self.rules())
        self.assertIn(("19-2 罗桂兰", "LOOK"), self.rules())

    def test_unexplained_state_change_time_jump_and_bad_direct_cut(self):
        self.scenes["18-2"]["cast"]["罗桂兰"].pop("change_ref")
        self.scenes["19-1"]["cast"]["罗桂兰"]["in"] = "系围裙"
        self.scenes["19-2"]["cast"]["金阿姨"].pop("gap_ref")
        self.assertTrue({("18-2 罗桂兰", "CHANGE"), ("19-1 罗桂兰", "CONTINUITY"),
                         ("19-2 金阿姨", "GAP")} <= self.rules())

    def test_change_of_whole_outfit_is_checked_on_exit(self):
        self.scenes["18-2"]["cast"]["罗桂兰"]["out_variant"] = "L-hall"
        self.assertIn(("19-1 罗桂兰", "CONTINUITY"), self.rules())
        self.scenes["19-1"]["cast"]["罗桂兰"]["appearance_variant"] = "L-hall"
        self.assertFalse(self.rules())

    def test_action_only_revision_is_local_and_whitespace_is_ignored(self):
        self.assertEqual(self.draft, sw.draft(self.text.replace("\n\n", "\n\n\n").replace("\n", "  \r\n"), 18))
        self.draft = sw.draft(self.text.replace("摘下围裙", "系好围裙"), 18)
        self.assertEqual(self.rules(), {("18-2", "REVISION")})

    def test_cli_read_only_round_trip_and_duplicate_key(self):
        def run(*args):
            return subprocess.run([sys.executable, "-B", ROOT / "scripts/scene_wardrobe.py",
                                   SCRIPT, "--start", "18", *args], capture_output=True, encoding="utf-8")
        self.assertEqual(run("--check", EXAMPLE).returncode, 0)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "draft.json"
            raw = run().stdout
            path.write_text(raw, encoding="utf-8")
            result = run("--check", path)
            self.assertEqual(result.returncode, 1)
            self.assertTrue(json.loads(result.stdout)["issues"])
            self.assertEqual(path.read_text(encoding="utf-8"), raw)
            path.write_text('{"scenes": {}, "scenes": {}}', encoding="utf-8")
            self.assertEqual(run("--check", path).returncode, 2)

    def test_invalid_format_is_not_a_partial_register(self):
        with self.assertRaises(ValueError):
            sw.draft(self.text, start=1)
        with self.assertRaises(ValueError):
            sw.draft(self.text.replace("出场人物：", "出场：", 1), start=18)


if __name__ == "__main__":
    unittest.main()
