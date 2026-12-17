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
PLAN = ROOT / "assets/scene-wardrobe-plan.json"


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

    def test_plan_cli_reuses_ids_but_not_scene_decisions(self):
        result = subprocess.run([sys.executable, "-B", ROOT / "scripts/scene_wardrobe.py", SCRIPT,
                                 "--start", "18", "--plan", PLAN], capture_output=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stderr)
        draft = json.loads(result.stdout)
        plan = json.loads(PLAN.read_text(encoding="utf-8"))
        self.assertNotIn("scenes", plan)
        self.assertEqual(draft["plan_version"], self.book["plan_version"])
        self.assertEqual(draft["characters"]["C002"], plan["characters"]["C002"])
        for key, scene in draft["scenes"].items():
            final = self.scenes[key]
            self.assertEqual(scene["location_id"], final["location_id"])
            for name, person in scene["cast"].items():
                self.assertEqual(person["entity_id"], final["cast"][name]["entity_id"])
                self.assertIsNone(person["presence"])
                self.assertIsNone(person["appearance_variant"])
                self.assertIsNone(person["in"])
        self.assertFalse(sw.check(draft, self.book)["issues"])

    def test_reuse_previous_batch_keeps_archive_independent(self):
        text = "第二十集\n20-1 梨子照相馆柜台 夜 内\n出场人物：罗桂兰\n△罗桂兰关灯。\n（本集完）"
        draft = sw.draft(text, 20, self.book)
        self.assertEqual(list(draft["scenes"]), ["20-1"])
        self.assertEqual(draft["scenes"]["20-1"]["location_id"], "L001")
        self.assertIsNone(draft["scope"])
        self.assertIsNone(draft["version"])
        draft["characters"]["C002"]["looks"].clear()
        self.assertIn("L-shop", self.book["characters"]["C002"]["looks"])
        self.assertIn("19-1", self.book["scenes"])

    def test_ambiguous_names_and_reserved_ids(self):
        plan = dict(version="v1", scope="前两集", locations={"C001": {"names": ["门厅"]}},
                    characters={"C002": {"names": ["甲", "小林"]}, "L001": {"names": ["乙", "小林"]}})
        text = "第一集\n1-1 新店 日 内\n出场人物：小林，店主\n△店主开门。\n（本集完）"
        draft = sw.draft(text, plan=plan)
        scene = draft["scenes"]["1-1"]
        self.assertIsNone(scene["cast"]["小林"]["entity_id"])
        self.assertIn("小林", draft["pending"][0])
        self.assertEqual(scene["cast"]["店主"]["entity_id"], "C003")
        self.assertEqual(scene["location_id"], "L002")

    def test_bad_plan_is_not_silently_discarded(self):
        for bad in ({"characters": None}, {"characters": {"C1": {"names": "甲"}}},
                    {"characters": {"C1": {"names": ["甲"], "looks": []}}},
                    {"locations": {"C001": {"names": ["门厅"]}}}, {"version": None}):
            with self.subTest(plan=bad), self.assertRaises(ValueError):
                sw.draft(self.text, 18, {**self.book, **bad})

    def test_planning_keywords_find_the_same_guide(self):
        guide = (ROOT / "references/scene-wardrobe.md").read_text(encoding="utf-8").strip()
        for term in ("场景规划", "人物服装规划", "人物服装清单", "服装接戏"):
            self.assertEqual(find_cases.search(term), guide)

    def test_invalid_format_is_not_a_partial_register(self):
        with self.assertRaises(ValueError):
            sw.draft(self.text, start=1)
        with self.assertRaises(ValueError):
            sw.draft(self.text.replace("出场人物：", "出场：", 1), start=18)


if __name__ == "__main__":
    unittest.main()
