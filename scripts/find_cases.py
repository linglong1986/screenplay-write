"""Search the bundled Chinese screenplay notes locally, no dependencies."""
import argparse
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1] / 'references'
BOOKS = dict(S='scenes', M='mechanisms', R='risks', F='first-cases', B='serial-cases')
DEFAULT_CASES = 1


def sections(book):
    content = (ROOT / (book + '.md')).read_text(encoding='utf-8')
    return {s.split('　', 1)[0]: s.strip() for s in re.split('(?m)^## ', content)[1:]}


def paired_cases(term, limit):
    """Pair only cards with the same work title, never by matching numbers."""
    def title(entry):
        heading = entry.splitlines()[0]
        return heading.partition('　')[2].partition('｜')[0].strip()

    first = sections('first-cases')
    serials = sections('serial-cases')
    if term and limit is None:
        limit = DEFAULT_CASES
    by_title = {title(card): key for key, card in serials.items()}
    results = []
    for key, entry in first.items():
        name = title(entry)
        other = by_title.get(name)
        if not name or not other:
            continue
        if not term:
            results.append(f'{key} + {other}　{name}')
        elif term in name or term.upper() in (key, other):
            results.append(entry + '\n\n' + serials[other])
        if len(results) == limit:
            break
    return ('\n\n' if term else '\n').join(results)


def openings(term, limit, explicit=False):
    """Find first episodes by problem, title, or a literal scene detail."""
    table = (ROOT / 'first-episode.md').read_text(encoding='utf-8')
    rows = [[v.strip() for v in line.strip('|').split('|')]
            for line in table.splitlines() if re.search(r'\| F\d{2} \|', line)]
    if term in ('剧情推动', '剧情推进', '剧情推动方法', '推进剧情'):
        chapter = table.split('## 三、')[1].split('## 四、')[0].strip()
        return chapter
    if not term or term in ('开篇', '开场', '切入点', '开篇切入点', '开场切入点', '开篇切入点和剧情推动方法'):
        return '首集开篇与剧情推进 · 按问题查 F 编号\n' + '\n'.join(
            f'{k}　{label}　{action}' for label, k, action, warning in rows[:limit])
    cards = sections('first-cases')
    matches = [k for k, entry in cards.items()
               if term in entry.splitlines()[0].split('｜')[0]]
    if not matches:
        matches = [k for label, k, action, warning in rows if term in label.split('、')]
    if explicit and not matches:
        matches = [k for k, entry in cards.items() if term in entry]
    return '\n\n'.join(cards[k] for k in matches[:limit or DEFAULT_CASES])


def serial(term, routes, limit):
    """Use exact problem names, or an explicit 长篇 / 跨集 prefix."""
    prefix = re.match(r'^(?:跨集|长篇|连载)(?:[\s：:]+|$)', term)
    if prefix:
        term = term[prefix.end():].strip()
    rows = [[v.strip() for v in row.strip('|').split('|')]
            for row in routes.splitlines() if re.search(r'\| B\d{2} ', row)]
    cards = sections('serial-cases')
    if prefix and not term:
        return '\n'.join(v.splitlines()[0] for v in list(cards.values())[:limit])
    limit = limit or DEFAULT_CASES
    for labels, ids, action in rows:
        if term in labels.split('、'):
            out = [term + '　' + action]
            if '付费卡点' in labels:
                out.append((ROOT / 'serial.md').read_text(encoding='utf-8').split(
                    '## 付费卡点和免费追看', 1)[1].strip())
            out.extend(cards[k] for k in ids.split()[:limit])
            return '\n\n'.join(out)
    if prefix:
        matches = [v for v in cards.values() if term in v]
        matches.sort(key=lambda v: term not in v.splitlines()[0])
        return '\n\n'.join(matches[:limit])
    return None


def version_cuts(episode=None):
    """Select one recorded cut by the preceding episode, never across gaps."""
    notes = (ROOT / 'version-cuts.md').read_text(encoding='utf-8').strip()
    if episode is None:
        return notes
    start = int(episode)
    prefix = f'| {start} → {start + 1} |'
    for block in notes.split('\n### ')[1:]:
        heading, *lines = block.splitlines()
        for line in lines:
            if line.startswith(prefix):
                pair, ending, opening, lesson = line.strip('|').strip().split(' | ')
                return '\n'.join([
                    f'《姐妹话事人：我的婆婆我罩着》　{heading}',
                    f'{pair}　上集末　{ending}',
                    f'下集头　{opening}',
                    f'写作判断　{lesson}',
                ])
    return ''


def hongguo(query, limit):
    """Keep course notes separate from work titles and film evidence."""
    if query in ('爆款', '爆款诊断', '爆款潜力', '爆款潜力诊断'):
        return (ROOT / 'hit-review.md').read_text(encoding='utf-8').strip()
    if query in ('练习', '实战', '我外婆是那场雨'):
        return (ROOT / 'hongguo-practice.md').read_text(encoding='utf-8').strip()
    if query in ('逆袭练习', '妈，往我正手喂'):
        return (ROOT / 'hongguo-rally.md').read_text(encoding='utf-8').strip()
    cards = sections('hongguo')
    number = re.fullmatch(r'(?:HG|第)?([0-9]{1,2})(?:讲|期)?', query.upper())
    if number:
        return cards.get('HG' + number[1].zfill(2), '')
    return method_cards(cards, '' if query == '十讲' else query, limit)


def craft(query, limit):
    if query in ('练习', '三稿', '笑早了', '《笑早了》'):
        return (ROOT / 'craft-practice.md').read_text(encoding='utf-8').strip()
    cards = sections('craft')
    number = re.fullmatch(r'(?:CW)?([0-9]{1,2})', query.upper())
    if number:
        return cards.get('CW' + number[1].zfill(2), '')
    return method_cards(cards, query, limit)


def method_cards(cards, query, limit):
    """List a whole method index, or select by heading before full text."""
    if query in ('', '目录'):
        return '\n'.join(c.splitlines()[0] for c in list(cards.values())[:limit])
    key = query.casefold()
    # A heading match is more specific than a passing mention in another lesson.
    hits = [c for c in cards.values() if key in c.casefold()]
    hits.sort(key=lambda c: key not in c.splitlines()[0].casefold())
    return '\n\n'.join(hits[:limit or DEFAULT_CASES])


def full_review_query(term):
    """Match whole guide names and short requests, never a substring of a specialty."""
    query = re.sub(r'\s+', '', term).rstrip('。！？!?')
    query = re.sub(r'^(?:请)?(?:帮我)?(?:(?:严格)?按照?(?:锁定大纲)?)?', '', query)
    episodes = r'第?\d+(?:[-—–至到]\d+)?集'
    query = re.sub(rf'^{episodes}|{episodes}$', '', query)
    if query in ('审严一点', '严格一点，再审一遍'):
        return True
    query = re.sub(r'(?:一下|一遍)$', '', query)
    action = re.sub(r'^(?:严格|从严|全面|全维度|全维|全方位|逐集|总编|从头到尾|18项|18维){1,2}', '', query)
    return (action in ('审查', '审核', '审稿', '复审', '终审', '全审', '严审')
            or (action != query and action in ('检查', '把把关', '把关', '审')))


def search(term, limit=None):
    term = term.strip()
    if not term:
        return ''
    if term == '总编协作' or re.fullmatch(r'(?:Gemini\s*)?(?:创作|修改|修复)指令', term, re.I):
        return (ROOT / 'editorial.md').read_text(encoding='utf-8').strip()
    if full_review_query(term):
        return (ROOT / 'full-review.md').read_text(encoding='utf-8').strip()
    if term in ('场景规划', '服装规划', '人物服装规划', '场景与人物服装规划', '人物服装清单',
                '场景登记', '人物服装登记', '场景与人物服装', '场景与人物服装登记', '服装接戏'):
        return (ROOT / 'scene-wardrobe.md').read_text(encoding='utf-8').strip()
    if term in ('开场没台词', '开场无台词', '开场首句有效人声', '首句有效人声', '连续无台词时长', '声音分布',
                '逐场零对白检查', '零对白', '零对白场', '整场无台词', '整场没台词', '跨场无人声'):
        return (ROOT / 'voice-gaps.md').read_text(encoding='utf-8').strip()
    if term in ('单集独立入戏', '单集独立观看', '单集独立观看测试', '前情依赖', '连看重复'):
        return (ROOT / 'episode-entry.md').read_text(encoding='utf-8').strip()
    # Leave the limit unset for full directories. Specific problems open one case by default.
    count = limit or DEFAULT_CASES
    if re.fullmatch(r'CW[0-9]+', term.upper()):
        return craft(term, limit)
    if term == '五书练习':
        return craft('练习', limit)
    books = re.match(r'^(?:编剧)?五书(?:共读)?(?:[\s：:]+|$)', term)
    if books:
        return craft(term[books.end():].strip(), limit)
    if re.fullmatch(r'HG[0-9]+', term.upper()) or term in ('爆款诊断', '爆款潜力诊断'):
        return hongguo(term, limit)
    if term in ('红果十讲', '红果练习', '红果逆袭练习'):
        return hongguo(term[2:], limit)
    course = re.match(r'^红果(?:课程)?(?:[\s：:]+|$)', term)
    if course:
        return hongguo(term[course.end():].strip(), limit)
    pair = re.match(r'^联读(?:[\s：:]+|$)', term)
    if pair:
        return paired_cases(term[pair.end():].strip(), limit)
    cut = re.fullmatch(r'(?:分集对照|版本对照)(?:[\s：:]+(\d{1,3}))?', term)
    if cut:
        return version_cuts(cut[1])
    if term in ('剧情驱动', '同题三写'):
        return (ROOT / 'driver-practice.md').read_text(encoding='utf-8').strip()
    key = term.upper()
    # Only read selected sections into the response, preserve editor's ordering.
    if re.fullmatch(r'[BFSMR]\d{1,3}', key):
        key = key[0] + key[1:].zfill(3 if key[0] == 'S' else 2)
        item = sections(BOOKS[key[0]]).get(key)
        if not item:
            return ''
        if key[0] in 'BFS':
            return item
        scenes = sections('scenes')
        ids = re.findall(r'S\d{3}', item)
        if not ids:
            ids = [k for k, v in scenes.items() if key in v.splitlines()[2]]
        return '\n\n'.join([item] + [scenes[k] for k in ids[:count]])
    first = re.match(r'^(首集|第一集|第1集|开篇|开场)[\s：:]*', term)
    if first:
        found = openings(term[first.end():].strip(), limit, True)
        if found or first[1] in ('首集', '第一集', '第1集'):
            return found
    if term in ('切入点', '剧情推动', '剧情推进', '剧情推动方法', '推进剧情'):
        return openings(term, limit)
    routes = (ROOT / 'cases.md').read_text(encoding='utf-8')
    matched = serial(term, routes, limit)
    if matched is not None:
        return matched
    scenes = sections('scenes')
    rows = [[s.strip() for s in l.strip('|').split('|')]
            for l in routes.splitlines() if l.startswith('| ') and re.search(r'S\d{3}', l)]
    choices = [row for row in rows if term in row[0]]
    if choices:
        label, ids, use, test, warnings = choices[0]
        intro = f'{label}\n{use}\n复验　{test}\n风险　{warnings}'
        matches = re.findall(r'S\d{3}', ids)
        return '\n\n'.join([intro] + [scenes[k] for k in matches[:count]])
    # Include close readings when the user searches for a title or unique incident.
    deep = (ROOT / 'close-reading.md').read_text(encoding='utf-8')
    entries = re.split('(?m)^## ', deep)[1:]
    readings = [e.strip() for e in entries if term in e.splitlines()[0]]
    if readings:
        return '\n\n'.join(readings[:count])
    found = openings(term, limit)
    if found:
        return found
    matches = sorted((v for v in scenes.values() if key in v.upper()),
                     key=lambda v: key not in v.splitlines()[0].upper())
    return ('\n\n'.join(matches[:count]) or openings(term, limit, True)
            or serial('跨集 ' + term, routes, limit))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description='按稿件问题、作品简称或 CW/HG/B/F/S/M/R 编号找写法。')
    ap.add_argument('query', help='例如 五书、"五书 对手戏"、CW05、五书练习、创作指令、修改指令、全维度审核、严格审查、红果、"红果 信息差"、HG06、爆款诊断、红果练习、爽点设计、中后段、付费卡点、B03、首集、单集独立入戏、联读 暴雨、分集对照 233、剧情驱动、F09、S004 或 M27')
    ap.add_argument('--limit', type=int, help='最多返回的案例数，联读按作品计。默认取 1 个，目录默认列全')
    args = ap.parse_args()
    if args.limit is not None and args.limit < 1:
        ap.error('请给出大于零的案例数。')
    result = search(args.query, args.limit)
    if not result:
        ap.exit(1, '没有匹配。请缩短关键词，或查 references/cases.md、first-episode.md 或 close-reading.md。\n')
    print(result)
