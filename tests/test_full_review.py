"""Keep the full review guide, T12 records and offline lookup in sync."""
import re
import unittest

from scripts import analyze_dialogue, find_cases


ROOT = find_cases.ROOT.parent
GUIDE = find_cases.ROOT / "full-review.md"


def read(path):
    return path.read_text(encoding="utf-8")


class FullReviewTest(unittest.TestCase):
    def test_full_review_queries_return_all_sections_even_with_a_case_limit(self):
        for term in ("全维度审核", "全方位审查", "严格全方位审查", "全审", "逐集审稿", "逐集终审"):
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
