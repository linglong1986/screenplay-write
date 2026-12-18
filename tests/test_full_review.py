"""Keep the full review guide, T12 records and offline lookup in sync."""
import json
import re
import unittest

from scripts import analyze_dialogue, find_cases, read_scene


ROOT = find_cases.ROOT.parent
GUIDE = find_cases.ROOT / "full-review.md"


def read(path):
    return path.read_text(encoding="utf-8")


class FullReviewTest(unittest.TestCase):
    def test_default_skill_and_project_templates_agree(self):
        entry = read(ROOT / "SKILL.md")
        agent = read(ROOT / "agents/openai.yaml").split("default_prompt:", 1)[1]
        version = re.search(r"SOP ([\d.]+)", read(GUIDE))[1]
        for text in (entry, agent):
            self.assertIn("默认运用编剧五书", text)
            self.assertIn("创作指令", text)
            self.assertIn("修改指令", text)
            self.assertIn("SOP " + version, text)
        for name in ("state.json", "experience.json"):
            template = json.loads(read(ROOT / "assets" / name))
            self.assertTrue(template["template_only"])
            self.assertEqual(template["sop_version"], version)

    def test_instruction_queries_keep_the_example_and_scope_rules_together(self):
        editor = read(GUIDE.parent / "editorial.md").strip()
        for term in ("创作指令", "修改指令", "总编协作", "Gemini 创作指令", "Gemini 修改指令"):
            self.assertEqual(find_cases.search(term, 1), editor)
        for filename in ("editorial.md", "workflow.md", "full-review.md"):
            page = read(GUIDE.parent / filename)
            self.assertIn("](craft.md)", page)
        self.assertIn("](full-review.md)", editor)
        self.assertIn("](editorial.md)", read(GUIDE))

    def test_creation_brief_covers_both_scenes_without_scripting_dialogue(self):
        guide = find_cases.search("创作指令")
        brief = guide.split("```text\n", 1)[1].split("```", 1)[0]
        script = read(ROOT / "assets/serial-original.txt")
        self.assertEqual(re.findall(r"^19-\d+", brief, re.M),
                         re.findall(r"^19-\d+", script, re.M))
        self.assertIn("只交本集正文", brief)
        self.assertIn("验收", brief)
        self.assertNotRegex(brief, r"(?m)^△|^(方梨|罗桂兰|金阿姨)：|CW\d{2}|HG\d{2}")

    def test_review_evidence_follows_the_actual_turn_and_silent_ending(self):
        script = read(ROOT / "assets/serial-original.txt")
        evidence = find_cases.search("全维度审查").split("## 六、")[1]
        objection = re.search(r"罗桂兰问「([^」]+)」", evidence)[1]
        sound = read_scene.read_scene(script, "sound", ["19-1"], start=18)
        action = read_scene.read_scene(script, "action", ["19-1"], start=18)

        def line_number(rows, token):
            return next(int(row.split("　", 1)[0]) for row in rows.splitlines() if token in row)

        turns = [line_number(action, "租机 300"), line_number(sound, "罗桂兰：" + objection),
                 line_number(action, "租机费划掉"), line_number(sound, "一百五。行。")]
        self.assertEqual(turns, sorted(set(turns)))
        ending = read_scene.read_scene(script, "action", ["19-2"], start=18)
        self.assertIn("腾出半把椅子", ending)
        self.assertTrue(ending.endswith("解下相机带，递了出去。"))
        self.assertIn("试删", evidence)
        self.assertIn("保留这段无对白动作", evidence)

    def test_full_review_queries_return_all_sections_even_with_a_case_limit(self):
        for term in ("全维度审核", "全维度审查", "全方位审查", "严格全方位审查", "全审", "逐集审稿", "逐集终审"):
            with self.subTest(term=term):
                self.assertEqual(find_cases.search(f" {term} ", 1), read(GUIDE).strip())
        for term, name in (("单集独立入戏", "episode-entry.md"), ("爆款诊断", "hit-review.md")):
            self.assertEqual(find_cases.search(term), read(GUIDE.parent / name).strip())

    def test_entry_points_and_guide_links(self):
        for name in ("SKILL.md", "README.md", "assets/workbook.md", "references/editorial.md",
                     "references/episode.md", "references/review.md", "references/workflow.md"):
            path = ROOT / name
            links = re.findall(r"\]\(([^)#]+)", read(path))
            self.assertIn(GUIDE, [(path.parent / p).resolve() for p in links if "://" not in p], name)
        for link in re.findall(r"\]\(([^)#]+)", read(GUIDE)):
            if "://" not in link:
                self.assertTrue((GUIDE.parent / link).is_file(), link)

    def test_t12_has_every_episode_and_batch_check_once_in_order(self):
        guide = read(GUIDE)
        card = read(ROOT / "assets/workbook.md").split("## T12 ")[1].split("## T13 ")[0]
        dimensions = re.findall(r"^\| (\d{2}) \| ([^|]+) \|", guide, re.M)
        self.assertEqual([n for n, _ in dimensions], [f"{n:02d}" for n in range(1, 19)])
        self.assertEqual(dimensions, re.findall(r"^(\d{2}) (.+)$", card, re.M))
        batch = guide.split("## 四、")[1].split("## 五、")[0]
        items = re.findall(r"^(\d+)\. \*\*(.+?)\*\*", batch, re.M)
        self.assertEqual([n for n, _ in items], list("12345678"))
        self.assertEqual(items, re.findall(r"^(\d) ([^（\n]+)", card, re.M))
        self.assertEqual(sorted(set(re.findall(r"HG\d{2}", batch))),
                         sorted(find_cases.sections("hongguo")))

    def test_guidance_for_editor_and_instruction_only_output(self):
        guide = read(GUIDE)
        for phrase in ("通过，建议锁稿", "局部修改后复审", "重大修改后复审",
                       "必须修改", "可选优化", "制作端处理", "只给 Gemini 修改指令"):
            self.assertIn(phrase, guide)
        example = guide.split("```text\n")[-1].split("```")[0]
        self.assertIn("验收", example)
        self.assertNotRegex(example, r"建议锁稿|复审|审核过程|制作端处理")

    def test_worked_example_uses_spoken_vo_and_preserves_unknown_gap_lengths(self):
        script = read(ROOT / "assets/serial-original.txt")
        report = analyze_dialogue.analyze(script, start=18, expected=2, review_turns=True, details=True)
        episode = report["episodes"][1]
        guide = read(GUIDE)
        for channel, label in (("dialogue", "现场"), ("os", "OS"), ("vo", "电话 VO"), ("spoken", "合计")):
            self.assertIn(f"{label} {episode[channel]['han']} 字", guide)
        self.assertIn(f"纯发声 {episode['spoken']['han'] / 4} 秒", guide)
        self.assertIsNone(episode["voice_gaps"]["timeline"])
        self.assertTrue(any((gap["first_scene"], gap["last_scene"]) == ("19-1", "19-2")
                            for gap in episode["voice_gaps"]["candidates"]))
