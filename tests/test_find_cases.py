"""Regression checks for the Markdown indexes and the case lookup CLI."""
import re
import unittest
from unittest.mock import patch

from scripts import find_cases


def ids(result):
    return re.findall(r'^([FB]\d{2})　', result, re.M)


class FindCasesTest(unittest.TestCase):
    def test_indexes_and_card_ids_agree(self):
        for query, book in [('首集', 'first-cases'), ('跨集', 'serial-cases')]:
            with self.subTest(query=query):
                cards = find_cases.sections(book)
                self.assertEqual(ids(find_cases.search(query)), list(cards))
                for key, entry in cards.items():
                    self.assertEqual(find_cases.search(key.lower()), entry)

    def test_new_problems_route_to_primary_card(self):
        for term, number in [('好心被辜负', 10), ('倒计时', 11), ('装傻', 12)]:
            for prefix, kind in [('首集', 'F'), ('连载', 'B')]:
                with self.subTest(prefix=prefix, term=term):
                    self.assertEqual(ids(find_cases.search(prefix + ' ' + term, 1)),
                                     [kind + str(number)])

    def test_pairs_by_partial_title_or_id(self):
        listing = find_cases.search('联读')
        for name, number in [('车场', 10), ('暴雨', 11), ('藏锋', 12)]:
            keys = [f'F{number}', f'B{number}']
            self.assertIn(' + '.join(keys), listing)
            for term in (name, keys[0], keys[1].lower()):
                with self.subTest(term=term):
                    self.assertEqual(ids(find_cases.search('联读：' + term, 1)), keys)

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
