"""Regression checks for the Markdown indexes and the case lookup CLI."""
import re
import unittest
from unittest.mock import patch

from scripts import find_cases


def ids(result):
    return re.findall(r'^([FB]\d{2})　', result, re.M)


class FindCasesTest(unittest.TestCase):
    def test_episode_entry_queries_return_the_guide_without_first_episode_cards(self):
        guide = (find_cases.ROOT / 'episode-entry.md').read_text(encoding='utf-8').strip()
        for term in ('单集独立入戏', '单集独立观看', '单集独立观看测试', '前情依赖', '连看重复'):
            with self.subTest(term=term):
                self.assertEqual(find_cases.search(term), guide)
                self.assertEqual(find_cases.search(' ' + term + ' ', 1), guide)
        self.assertTrue(ids(find_cases.search('首集')))
        self.assertTrue(ids(find_cases.search('跨集')))

    def test_episode_entry_links_and_example_scenes(self):
        guide = find_cases.ROOT / 'episode-entry.md'
        for name in ('../SKILL.md', '../assets/workbook.md', 'workflow.md',
                     'episode.md', 'review.md', 'hit-review.md'):
            source = find_cases.ROOT / name
            links = re.findall(r'\]\(([^)#]+)', source.read_text(encoding='utf-8'))
            targets = [(source.parent / link).resolve() for link in links if '://' not in link]
            self.assertIn(guide.resolve(), targets, name)
        examples = re.findall(r'\[.*?(\d+-\d+)\]\(([^)]+\.txt)\)', guide.read_text(encoding='utf-8'))
        self.assertGreaterEqual(len(examples), 2)
        for scene, link in examples:
            script = (guide.parent / link).read_text(encoding='utf-8')
            self.assertRegex(script, rf'(?m)^{scene}\s')

    def test_one_case_by_default_and_comparison_on_request(self):
        self.assertEqual(ids(find_cases.search("爽点设计")), ["B03"])
        self.assertEqual(ids(find_cases.search("爽点设计", 2)), ["B03", "B07"])
        for query in ("照顾", "M01"):
            self.assertEqual(len(re.findall(r"^S\d{3}　", find_cases.search(query), re.M)), 1)
        self.assertEqual(len(find_cases.search("联读", 1).splitlines()), 1)
        self.assertEqual(len(find_cases.search("联读").splitlines()), 4)
        for query in ("首集", "跨集"):
            self.assertEqual(len(ids(find_cases.search(query, 2))), 2)
        self.assertEqual(len(re.findall(r"^.{1,2}　《", find_cases.search("同一", 1), re.M)), 1)

    def test_indexes_and_card_ids_agree(self):
        for query, book in [('首集', 'first-cases'), ('跨集', 'serial-cases')]:
            with self.subTest(query=query):
                cards = find_cases.sections(book)
                self.assertEqual(ids(find_cases.search(query)), list(cards))
                for key, entry in cards.items():
                    self.assertEqual(find_cases.search(key.lower()), entry)

    def test_new_problems_route_to_primary_card(self):
        for term, number in [('好心被辜负', 10), ('倒计时', 11), ('装傻', 12), ('护短', 13)]:
            for prefix, kind in [('首集', 'F'), ('连载', 'B')]:
                with self.subTest(prefix=prefix, term=term):
                    self.assertEqual(ids(find_cases.search(prefix + ' ' + term, 1)),
                                     [kind + str(number)])

    def test_pairs_by_partial_title_or_id(self):
        listing = find_cases.search('联读')
        for name, number in [('车场', 10), ('暴雨', 11), ('藏锋', 12), ('姐妹话事人', 13)]:
            keys = [f'F{number}', f'B{number}']
            self.assertIn(' + '.join(keys), listing)
            for term in (name, keys[0], keys[1].lower()):
                with self.subTest(term=term):
                    self.assertEqual(ids(find_cases.search('联读：' + term, 1)), keys)
        self.assertFalse(find_cases.search('联读 B01'))

    def test_recorded_cuts_are_adjacent_and_searchable(self):
        notes = find_cases.search('分集对照')
        self.assertIn('《加急》', notes)
        pairs = re.findall(r'^\| (\d+) → (\d+) \|', notes.split('## 逐处回看')[1], re.M)
        starts = [n for start in (1, 228, 454) for n in range(start, start + 9)]
        self.assertEqual(pairs, [(str(n), str(n + 1)) for n in starts])
        for n in starts:
            with self.subTest(n=n):
                hit = find_cases.search(f'分集对照 {n:03d}')
                self.assertIn(f'{n} → {n + 1}', hit)
                self.assertIn('下集头', hit)
                self.assertIn('写作判断', hit)
                self.assertEqual(hit.count(' → '), 1)
        self.assertIn('改口', find_cases.search('版本对照：233'))
        for n in (0, 10, 227, 237, 453, 463):
            with self.subTest(n=n):
                self.assertFalse(find_cases.search(f'分集对照 {n}'))

    def test_pairing_is_independent_of_number_and_order(self):
        books = {
            'first-cases': {'F01': 'F01　甲 ｜ 题一', 'F02': 'F02　乙 ｜ 题二'},
            'serial-cases': {'B01': 'B01　丙 ｜ 题三', 'B03': 'B03　乙 ｜ 题四'},
        }
        with patch.object(find_cases, 'sections', side_effect=books.__getitem__):
            self.assertEqual(find_cases.search('联读'), 'F02 + B03　乙')
            self.assertFalse(find_cases.search('联读 F01'))
            self.assertEqual(ids(find_cases.search('联读 乙')), ['F02', 'B03'])

    def test_legacy_and_practice_queries(self):
        self.assertEqual(ids(find_cases.search('首集 预演')), ['F01'])
        self.assertEqual(ids(find_cases.search('付费卡点', 1)), ['B05'])
        self.assertTrue(find_cases.search('S004').startswith('S004　'))
        self.assertIn('《末场》', find_cases.search('剧情驱动'))


if __name__ == '__main__':
    unittest.main()
