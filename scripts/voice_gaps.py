"""Flag openings and scenes without dialogue. Only speech intervals establish durations."""
from bisect import bisect_left, bisect_right
from decimal import Decimal
import math


def position(first, last):
    if first and last:
        return "全集"
    return "开场" if first else "集尾" if last else "中段"


def zero_dialogue_scenes(scenes, events):
    """One finding per scene even when several scenes share one continuous gap."""
    voices = [row for row, _, spoken in events if spoken]
    ends = {scene: row for row, scene, _ in events}
    findings = []
    for scene in scenes:
        cues = scene["voice_cues"]
        if cues["dialogue"]:
            continue
        start = scene["header_line"]
        end = ends[scene["scene"]]
        left, right = bisect_left(voices, start), bisect_right(voices, end)
        # For OS/VO-only scenes, both neighbours must still be outside the scene.
        voiced = bool(cues["os"] or cues["vo"])
        findings.append(dict(
            scene=scene["scene"], header_line=start, last_line=end,
            kind="os_vo_only" if voiced else "no_speech",
            previous_voice_line=voices[left - 1] if left else None,
            next_voice_line=voices[right] if right < len(voices) else None,
            attention=("仅有 OS 或人物 VO，核声源、作用和现场回应" if voiced else
                       "整场未写人物台词，核跨场发声、连续时长和保留理由")))
    return findings


def candidates(events):
    """Scene changes and effects do not end a stretch. No timing from row counts."""
    spans = []
    previous = pending = None
    for row, scene, spoken in events:
        if spoken:
            if pending:
                pending.update(next_voice_line=row, position=position(previous is None, False))
                pending = None
            previous = row
        else:
            if pending is None:
                pending = dict(first_line=row, first_scene=scene, previous_voice_line=previous)
                spans.append(pending)
            pending.update(last_line=row, last_scene=scene)
    if pending:
        pending.update(next_voice_line=None, position=position(previous is None, True))
    return spans


def timeline(number, info):
    """Complement the union of all speech intervals on the same episode clock."""
    if "speech_intervals" not in info:
        return None
    intervals = info["speech_intervals"]
    if "seconds" not in info or not isinstance(intervals, list):
        raise ValueError(f"第{number}集 speech_intervals 须为整集发声区间列表，另填 seconds 与 source")
    duration = Decimal(str(info["seconds"]))
    ordered = []
    for index, pair in enumerate(intervals, 1):
        if (not isinstance(pair, list) or len(pair) != 2
                or any(type(t) not in (int, float) or not math.isfinite(t) for t in pair)
                or not 0 <= pair[0] < pair[1] <= info["seconds"]):
            raise ValueError(f"第{number}集 speech_intervals 第{index}段须满足 0 ≤ 起点 < 终点 ≤ 整集秒数")
        ordered.append(tuple(Decimal(str(t)) for t in pair))

    gaps = []
    cursor = Decimal(0)
    # The final boundary also handles the explicit all-silent case.
    for start, end in sorted(ordered) + [(duration, duration)]:
        if start > cursor:
            length = start - cursor
            gap = dict(position=position(cursor == 0, start == duration),
                       start=float(cursor), end=float(start), seconds=float(length))
            if length >= 3:
                gap["attention"] = "重点复核" if length > 5 else "复核"
            gaps.append(gap)
        cursor = max(cursor, end)
    return dict(source=info["source"], gaps=gaps,
                longest_seconds=max((g["seconds"] for g in gaps), default=0),
                review_count=sum("attention" in g for g in gaps),
                priority_count=sum(g.get("attention") == "重点复核" for g in gaps))


def opening_attention(seconds):
    """Editorial checks, never a verdict on the dramatic value of a pause."""
    if seconds > 5:
        return "原则上退修，特殊情绪留白须单独论证并复验"
    if seconds >= 3:
        return "试前移或同步，逐集说明保留理由，无必要戏剧价值则退修"
    if seconds > 2:
        return "必查首句能否前移或与动作同步"
    if seconds > 1:
        return "核对能否在首秒自然开口"
    return "核实首秒人声是否有效"


def opening(number, first_cue, info, conflict):
    """Distinguish a text cue, audible speech and an editor-confirmed effective line."""
    intervals = info.get("speech_intervals")
    first = min((start for start, _ in intervals or []), default=None)
    item = dict(first_cue=first_cue, first_voice_seconds=first, source=None,
                review_range=None, basis="待核", attention="待核首句作用及起声时间")

    def valid(value):
        return type(value) in (int, float) and math.isfinite(value) and value >= 0

    if "opening_estimate" in info:
        span = info["opening_estimate"]
        if (intervals is not None or "effective_start" in info or first_cue is None
                or not isinstance(span, list) or len(span) != 2
                or not all(valid(t) for t in span) or span[0] > span[1]):
            raise ValueError(f"第{number}集 opening_estimate 仅用于有台词且无时间轴的纸稿，须填 [最早秒, 最晚秒]，0 ≤ 最早 ≤ 最晚")
        item.update(source="estimate", basis="首句有效人声估时", review_range=span)
    elif "effective_start" in info:
        start = info["effective_start"]
        if not valid(start) or not any(a <= start < b for a, b in intervals or []):
            raise ValueError(f"第{number}集 effective_start 必须落在已提供的人物发声区间内")
        item.update(source=info["source"], basis="人工定位首句有效人声", review_range=[start, start])
    elif intervals is not None:
        seconds = first if first is not None else info["seconds"]
        item.update(source=info["source"], basis="首声候选" if first is not None else "全程无台词",
                    review_range=[seconds, seconds])
    if conflict:
        item.update(basis="待核", review_range=None, attention="正文与时间轴不符，先核对版本和声源")
    elif intervals == []:
        item["attention"] = ("全程无台词，按全长论证必要性。"
                             + (opening_attention(info["seconds"]) if info["seconds"] > 5 else "核对是否需调整声画关系"))
    elif item["review_range"] is not None:
        item["attention"] = opening_attention(item["review_range"][1])
    elif first_cue is None:
        item["attention"] = "正文未找到人物台词，待核覆盖范围、片长和留白理由"
    return item


def review(number, events, info, first_cue=None):
    result = dict(candidates=candidates(events), timeline=timeline(number, info))
    if result["timeline"] and bool(info["speech_intervals"]) != any(e[2] for e in events):
        result["check_source"] = "正文与时间轴对整集是否有人物台词记录不一致，核对版本和覆盖范围。"
    result["opening"] = opening(number, first_cue, info, "check_source" in result)
    return result
