"""Flag openings and scenes without dialogue. Only speech intervals establish durations."""
from bisect import bisect_left, bisect_right
from decimal import Decimal
import math


if __package__:
    from .speech_timing import gap_summary, opening, position
else:
    from speech_timing import gap_summary, opening, position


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

    return dict(source=info["source"], **gap_summary(duration, ordered))


def review(number, events, info, first_cue=None):
    result = dict(candidates=candidates(events), timeline=timeline(number, info))
    if result["timeline"] and bool(info["speech_intervals"]) != any(e[2] for e in events):
        result["check_source"] = "正文与时间轴对整集是否有人物台词记录不一致，核对版本和覆盖范围。"
    result["opening"] = opening(number, first_cue, info, "check_source" in result)
    return result
