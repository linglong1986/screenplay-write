"""Locate script stretches to check and time gaps only from a supplied speech timeline."""
from decimal import Decimal
import math


def position(first, last):
    if first and last:
        return "全集"
    return "开场" if first else "集尾" if last else "中段"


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


def review(number, events, info):
    result = dict(candidates=candidates(events), timeline=timeline(number, info))
    if result["timeline"] and bool(info["speech_intervals"]) != any(e[2] for e in events):
        result["check_source"] = "正文与时间轴对整集是否有人物台词记录不一致，核对版本和覆盖范围。"
    return result
