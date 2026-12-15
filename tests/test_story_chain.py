"""核对阶段、工作表、接线检查脚本与旧稿兼容性。"""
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

    def test_review_words_and_banned_explanations_on_both_kinds_of_line(self):
        terms = re.search(r"接线复核词\*\*　([^。]+)", GUIDE).group(1).split("、")
        phrases = re.findall("「([^」]+)」", GUIDE.split("判断因果时禁用")[1].split("。")[0])
        self.assertCountEqual(terms, chain.REVIEW_TERMS)
        self.assertCountEqual(phrases, chain.EXPLANATIONS)
        for term in terms + phrases:
            for index in (0, -1):
                with self.subTest(term=term, index=index):
                    rows = filled_lines()
                    rows[index] = rows[index].replace("小李", term)
                    warnings = []
                    issues = chain.check("\n".join(rows), warnings=warnings)
                    if term in phrases:
                        self.assertIn(term, issues[0])
                    else:
                        self.assertFalse(issues)
                        self.assertIn(term, warnings[0])

    def test_names_and_physical_actions_do_not_block_delivery(self):
        rows = filled_lines()
        rows[0] = rows[0].replace("小李", "李爱华")
        rows[-1] = "- 结局因果　李爱华放下钥匙，关门离开。"
        warnings = []
        self.assertEqual(chain.check("\n".join(rows), warnings=warnings), [])
        self.assertIn("第 1 行", warnings[0])
        self.assertIn("放下", warnings[1])

    def test_unfilled_content_fails_in_chain_and_ending(self):
        for marker in ("待补", "TODO", "todo", "TBD", "〈填写〉", "占位符", "xxxx"):
            for index in (0, -1):
                with self.subTest(marker=marker, index=index):
                    rows = filled_lines()
                    if index == -1:
                        rows[index] = f"- 结局因果　{marker}。"
                    else:
                        rows[index] = rows[index].replace("步行", marker)
                    self.assertIn("具体内容", chain.check("\n".join(rows))[0])

    def test_guide_and_form_share_the_same_eight_beats(self):
        headings = re.findall(r"^### ([1-8] .+)$", GUIDE, re.M)
        self.assertEqual(len(headings), 8)
        self.assertEqual(headings, re.findall(r"^\| ([1-8] [^|]+) \|", TEMPLATE, re.M))
        evidence = TEMPLATE.split("### 逐环核验")[1]
        labels = re.findall(r"^\| (\d→\d|结局因果) \|", evidence, re.M)
        self.assertEqual(tuple(labels), chain.LABELS)

    def test_plan_ignores_examples_and_other_sections(self):
        section = "## 二、七句接线与结局因果"
        before = ["# P02", "- 1→2 旧稿片段", "```md", section, *filled_lines(), "```"]
        rows = [*before, section, "~~~", *filled_lines(), "~~~", *filled_lines(),
                "- 结局因果补充说明", "### 逐环核验", "- 结局因果 待核"]
        self.assertEqual(chain.check("\n".join(rows)), [])
        self.assertTrue(chain.check("\n".join(before)))
        self.assertTrue(chain.check("\n".join([*filled_lines(), section, "### 自检"])))

    def test_punctuation_cannot_replace_an_actor_or_action(self):
        for field in ("小李退了票，没赶上车", "小李", "步行"):
            rows = filled_lines()
            rows[0] = rows[0].replace(field, "，")
            with self.subTest(field=field):
                self.assertIn("具体内容", chain.check("\n".join(rows))[0])
        rows = filled_lines()
        rows[-1] = "- 结局因果　——。"
        self.assertIn("具体内容", chain.check("\n".join(rows))[0])

    def test_embedded_template_preserves_line_numbers(self):
        text = TEMPLATE.replace("## 二、七句接线与结局因果", "#### 七句接线与结局因果")
        for row in filled_lines():
            prefix = row.split("　")[0]
            text = re.sub("^" + prefix + "　.*$", row, text, flags=re.M)
        self.assertEqual(chain.check(text), [])
        text = text.replace("- 3→4　因为", "- 3→4　待填，因为")
        line = next(i for i, s in enumerate(text.splitlines(), 1) if s.startswith("- 3→4"))
        self.assertIn(f"第 {line} 行（3→4）", chain.check(text)[0])

    def test_single_stage_checkpoint(self):
        state = json.loads((ROOT / "assets/state.json").read_text(encoding="utf-8"))
        workbook = (ROOT / "assets/workbook.md").read_text(encoding="utf-8")
        checkpoint = json.loads(workbook.split("## T14 ")[1].split("```json\n")[1].split("```")[0])
        self.assertEqual(state["current_stage"], "P01")
        self.assertEqual(state["workflow_mode"], "automatic_within_stage_confirm_between_stages")
        self.assertIsNone(checkpoint["approval_stage"])
        for key in ("current_version", "explicit_user_exceptions", "serial_review"):
            self.assertEqual(checkpoint[key], state[key])
        self.assertIn("awaiting_confirmation_version", checkpoint)
        self.assertIn("last_user_approved_version", checkpoint)
        for record in (state, checkpoint):
            self.assertNotIn("story_card", record)
            self.assertIn("open_dependencies", record)
            self.assertIn("next_action", record)

    def test_beats_belong_to_existing_stages(self):
        for doc, pattern in ((GUIDE, r"^### ([1-8]) "), (TEMPLATE, r"^\| ([1-8]) ")):
            first, second = re.split(r"^#{2,3} P02 ", doc, maxsplit=1, flags=re.M)
            self.assertIn("P01", first)
            self.assertIn("T03", first)
            self.assertIn("T04", second)
            self.assertEqual(re.findall(pattern, first, re.M), list("123"))
            self.assertEqual(re.findall(pattern, second, re.M), list("45678"))
        for name in ("SKILL.md", "README.md", "agents/openai.yaml", "references/workflow.md",
                     "references/eight-beats.md", "assets/story-card.md", "assets/workbook.md"):
            doc = (ROOT / name).read_text(encoding="utf-8")
            self.assertNotRegex(doc, r"awaiting_step|awaiting_card|confirmed_steps|整卡确认|逐段确认")


if __name__ == "__main__":
    unittest.main()
