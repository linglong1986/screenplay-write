"""八段故事卡和检查脚本使用相同的接线顺序与禁词。"""
import json
from pathlib import Path
import re
import unittest

from scripts import check_story_chain as chain


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = (ROOT / "assets/story-card.md").read_text(encoding="utf-8")
GUIDE = (ROOT / "references/eight-beats.md").read_text(encoding="utf-8")


def filled_lines():
    # 故意重复同一事件。格式检查不得假装能评价剧情。
    return [f"- {n}→{n + 1}　因为上一段里，小李退了票，没赶上车，所以这一段小李不得不步行。"
            for n in range(1, 8)] + ["- 结局因果　小李交还了钥匙，门锁换了。"]


class StoryChainTest(unittest.TestCase):
    def test_template_requires_eight_concrete_lines(self):
        issues = chain.check(TEMPLATE)
        self.assertEqual(len(issues), 8)
        for label, issue in zip(chain.LABELS, issues):
            self.assertIn(label, issue)
            self.assertIn("具体内容", issue)

    def test_only_event_lines_are_scanned(self):
        text = "\n".join(["# 关于梦想和爱", *filled_lines(), "| 1→2 | 待核 |"])
        self.assertEqual(chain.check(text), [])

    def test_missing_extra_reversed_and_unfilled_lines(self):
        rows = filled_lines()
        for bad in ([], rows[:-1], rows + rows[-1:], rows[::-1],
                    [*rows[:-1], "- 结局因果　"], [rows[0].replace("不得不", "决定"), *rows[1:]],
                    [*rows[:-1], "- 结局因果　小李回来了。他进屋了。"]):
            with self.subTest(bad=bad):
                self.assertTrue(chain.check("\n".join(bad)))

    def test_banned_terms_on_both_kinds_of_line(self):
        terms = re.search(r"接线禁词\*\*　([^。]+)", GUIDE).group(1).split("、")
        phrases = re.findall("「([^」]+)」", GUIDE.split("判断因果时禁用")[1].split("。")[0])
        self.assertCountEqual(terms, chain.FORBIDDEN)
        self.assertCountEqual(phrases, chain.EXPLANATIONS)
        for term in terms + phrases:
            for index in (0, -1):
                with self.subTest(term=term, index=index):
                    rows = filled_lines()
                    rows[index] = rows[index].replace("小李", term)
                    self.assertIn(term, chain.check("\n".join(rows))[0])

    def test_guide_and_card_share_the_same_eight_beats(self):
        headings = re.findall(r"^### ([1-8] .+)$", GUIDE, re.M)
        self.assertEqual(len(headings), 8)
        self.assertEqual(headings, re.findall(r"^\| ([1-8] [^|]+) \|", TEMPLATE, re.M))
        evidence = TEMPLATE.split("### 逐环核验")[1]
        labels = re.findall(r"^\| (\d→\d|结局因果) \|", evidence, re.M)
        self.assertEqual(tuple(labels), chain.LABELS)

    def test_opt_in_checkpoint_does_not_replace_stage(self):
        state = json.loads((ROOT / "assets/state.json").read_text(encoding="utf-8"))
        self.assertIsNone(state["story_card"])
        self.assertEqual(state["current_stage"], "P01")
        workflow = (ROOT / "references/workflow.md").read_text(encoding="utf-8")
        workbook = (ROOT / "assets/workbook.md").read_text(encoding="utf-8")
        checkpoint = workbook.split("## T14 ")[1].split("```json\n")[1].split("```")[0]
        self.assertIsNone(json.loads(checkpoint)["story_card"])
        section = workflow.split("## 共创故事卡的保存与恢复")[1]
        example = json.loads(section.split("```json\n")[1].split("```")[0])
        card = example["story_card"]
        self.assertEqual(card["confirmed_steps"], list(range(1, card["step"])))
        self.assertIsNone(card["confirmed_version"])


if __name__ == "__main__":
    unittest.main()
