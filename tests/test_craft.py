"""Exercise the five-book lookup and verify the worked example against its script."""
import re
import unittest

from scripts import analyze_dialogue, find_cases

ROOT = find_cases.ROOT.parent


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def ids(text):
    return re.findall(r"^(CW\d{2})　", text, re.M)


class CraftTest(unittest.TestCase):
    def test_directory_and_limits(self):
        expected = [f"CW{n:02d}" for n in range(1, 9)]
        for term in ("五书", "编剧五书", "五书共读", "编剧五书 目录"):
            with self.subTest(term=term):
                self.assertEqual(ids(find_cases.search(term)), expected)
                self.assertEqual(ids(find_cases.search(term, 3)), expected[:3])
        self.assertEqual(len(ids(find_cases.search("五书 麦基", 2))), 2)
        for term in ("CW00", "cw09", "五书 99", "五书 S004", "五书 查无此项"):
            self.assertFalse(find_cases.search(term), term)

    def test_methods_by_id_and_writing_problem(self):
        cards = find_cases.sections("craft")
        for n, term in enumerate(("取材", "调序", "对手戏", "人物", "对白", "视听", "结局", "改稿"), 1):
            with self.subTest(term=term):
                expected = cards[f"CW{n:02d}"]
                for query in (f"cw{n}", f"五书 CW{n:02d}", f"五书：{term}"):
                    self.assertEqual(find_cases.search(query), expected)
                self.assertRegex(expected, r"P0[1-8]")
                self.assertRegex(expected, r"T[0-2][0-9]")
        self.assertTrue(find_cases.search("红果 台词").startswith("HG09"))
        self.assertTrue(find_cases.search("S004").startswith("S004"))

    def test_practice_queries_and_links(self):
        practice = read("references/craft-practice.md").strip()
        for term in ("五书练习", "五书 笑早了", "五书 三稿"):
            self.assertEqual(find_cases.search(term), practice)
        for page in ("SKILL.md", "assets/workbook.md", "references/craft.md",
                     "references/craft-practice.md", "references/eight-beats.md",
                     "references/episode.md", "references/humanizer-drama.md",
                     "references/review.md", "references/full-review.md"):
            links = [(ROOT / page).parent / link for link in re.findall(
                r"\]\(([^)#]+)", read(page)) if "://" not in link]
            for link in links:
                self.assertTrue(link.is_file(), (page, link))
            if page != "references/craft.md":
                self.assertIn(find_cases.ROOT / "craft.md", [p.resolve() for p in links], page)

    def test_worked_example_keeps_reprise_and_turn_budget(self):
        text = read("assets/laugh-original.txt")
        practice = find_cases.search("五书练习")
        report = analyze_dialogue.analyze(text, expected=1, details=True, review_turns=True)
        self.assertFalse(report["issues"])
        ep = report["episodes"][0]
        self.assertEqual([s["scene"] for s in ep["scenes"]], ["1-1", "1-2"])
        first, second = map(int, re.search(r"第 (\d+)、(\d+) 行", practice).groups())
        a, b = [text.splitlines()[n - 1] for n in (first, second)]
        self.assertTrue(a.startswith("【VO】郑晓"))
        self.assertTrue(b.startswith("郑晓"))
        self.assertEqual(a.split("：")[1], b.split("：")[1])
        turn = ep["spoken"]["longest_turn"]
        self.assertIn(f'第 {turn["first_line"]}–{turn["last_line"]} 行'
                      f'{turn["speaker"]}连续发言 {turn["han"]} 个汉字', practice)
        for channel, label in (("dialogue", "现场"), ("vo", "人物 VO"), ("os", "OS")):
            self.assertIn(f'{label} {ep[channel]["han"]} 字', practice)
        self.assertIn(f'纯发声 {ep["spoken"]["han"] / 4} 秒', practice)
        self.assertIsNone(ep["voice_gaps"]["timeline"])


if __name__ == "__main__":
    unittest.main()
