"""Check the offline writing guides and their original three-episode example."""
import re
import unittest

from scripts import analyze_dialogue, check_script, find_cases


ROOT = find_cases.ROOT.parent


def ids(result):
    return re.findall(r'^HG[0-9]{2}　', result, re.M)


class HongguoTest(unittest.TestCase):
    def test_directory_and_limits(self):
        expected = [f'HG{n:02d}　' for n in range(1, 11)]
        for term in ('红果', '红果十讲', '红果课程', '红果 目录'):
            self.assertEqual(ids(find_cases.search(term)), expected)
            self.assertEqual(ids(find_cases.search(term, 2)), expected[:2])
        self.assertEqual(len(ids(find_cases.search('红果 观众'))), 1)
        self.assertEqual(len(ids(find_cases.search('红果 观众', 3))), 3)

    def test_each_method_has_its_own_source_and_workbook_entry(self):
        links = set()
        for n in range(1, 11):
            with self.subTest(n=n):
                item = find_cases.search(f'HG{n:02d}')
                self.assertEqual(ids(item), [f'HG{n:02d}　'])
                self.assertEqual(item, find_cases.search(f'红果 第{n}讲'))
                self.assertEqual(item, find_cases.search(f'hg{n}'))
                self.assertRegex(item, r'P0[1-8]')
                self.assertRegex(item, r'T[0-2][0-9]')
                urls = re.findall(r'https://mp\.weixin\.qq\.com/s/[\w-]+', item)
                self.assertEqual(len(urls), 1)
                links.update(urls)
        self.assertEqual(len(links), 10)

    def test_writing_problems_match_methods_before_incidental_mentions(self):
        words = ['拉片', '选题', '开场', '主线', '节奏',
                 '信息差', '爽点', '过稿', '台词', '改编']
        for n, word in enumerate(words, 1):
            with self.subTest(word=word):
                self.assertEqual(find_cases.search('红果：' + word),
                                 find_cases.search(f'HG{n}'))
        self.assertEqual(find_cases.search('红果 ip'), find_cases.search('HG02'))
        self.assertEqual(re.findall(r'^B[0-9]{2}　', find_cases.search('爽点设计'), re.M), ['B03　'])
        self.assertTrue(find_cases.search('首集 预演').startswith('F01'))
        for term in ('红果 99', 'HG00', 'hg11', '红果 查无此项'):
            self.assertFalse(find_cases.search(term))

    def test_guide_and_practice_queries(self):
        for name, queries in [
            ('hit-review', ('爆款诊断', '爆款潜力诊断', '红果 爆款')),
            ('hongguo-rally', ('红果 逆袭练习', '红果 妈，往我正手喂')),
            ('hongguo-practice', ('红果练习', '红果 实战', '红果 我外婆是那场雨')),
        ]:
            expected = (find_cases.ROOT / (name + '.md')).read_text(encoding='utf-8')
            for term in queries:
                self.assertEqual(find_cases.search(term), expected.strip())

    def test_installed_guides_link_to_existing_resources(self):
        for page in ('SKILL.md', 'assets/workbook.md', 'references/hit-review.md',
                     'references/hongguo.md', 'references/hongguo-practice.md',
                     'references/hongguo-rally.md'):
            path = ROOT / page
            for link in re.findall(r'\]\(([^)]+)\)', path.read_text(encoding='utf-8')):
                if '://' not in link and not link.startswith('#'):
                    self.assertTrue((path.parent / link.split('#')[0]).is_file(), (page, link))

    def test_three_episodes_can_be_checked_as_a_script(self):
        text = (ROOT / 'assets/hongguo-original.txt').read_text(encoding='utf-8')
        report = check_script.check(text, expected=3)
        self.assertEqual(report['issues'], [])
        self.assertEqual(report['scene_count'], 6)
        speech = analyze_dialogue.analyze(text, expected=3)
        self.assertEqual(speech['issues'], [])
        self.assertEqual([x['episode'] for x in speech['episodes']], [1, 2, 3])
        for episode in speech['episodes']:
            self.assertGreater(episode['vo']['entries'], 0)
            self.assertEqual(episode['os']['entries'], 0)


if __name__ == '__main__':
    unittest.main()
