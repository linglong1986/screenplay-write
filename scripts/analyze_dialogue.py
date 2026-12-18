#!/usr/bin/env python3
"""按集、场统计 O2 投稿稿或创作稿，定位零对白场、连续发言和连续无台词段。只读本地文件，输出 JSON。"""
import argparse
from decimal import Decimal
import json
import math
from pathlib import Path
import re
from statistics import median
import sys

if __package__:
    from . import check_script as fmt
    from . import voice_gaps
else:
    import check_script as fmt
    import voice_gaps


CHANNELS = ("dialogue", "os", "vo")
SUBTITLE = re.compile(r"【字幕[：:]([^】]*)】")
MARK = re.compile(r"【[^】]*】")
END = re.compile(r'[。！？!?…]+[”’」』）"\']*')
MEASURED = ("readthrough", "cut")
BUDGET_KEYS = {"reserve_seconds", "han_per_second"}
CONTEXT_KEYS = {"kind", "target_seconds", "seconds", "source", "speech_intervals",
                "opening_estimate", "effective_start"} | BUDGET_KEYS


def counts():
    return dict(entries=0, han=0, characters=0)


def speech():
    return dict(**counts(), sentences_approx=0, turns=0, longest=None,
                longest_sentence_approx=None, longest_turn=None)


def episode(number, context):
    segment = "first" if number == 1 else "opening" if number <= 3 else "later"
    return dict(episode=number, segment=segment, context=context,
                **{key: speech() for key in (*CHANNELS, "spoken")},
                speakers={}, action_rows=0, sound_rows=0, subtitles=counts(),
                scenes=[], turn_details=[])


def scene_stats(scene, row):
    return dict(scene=scene, header_line=row, voice_cues=dict.fromkeys(CHANNELS, 0),
                **{key: counts() for key in (*CHANNELS, "spoken")},
                longest=None, action_rows=0, sound_rows=0, subtitles=counts())


def add(counter, value):
    counter["entries"] += 1
    for key in ("han", "characters"):
        counter[key] += value[key]


def length(text):
    return dict(han=len(fmt.HAN_RE.findall(text)), characters=len("".join(text.split())))


def keep_longest(stats, key, item):
    if stats[key] is None or item["han"] > stats[key]["han"]:
        stats[key] = item


def record(ep, match, scene, row):
    vo, speaker, cue, payload = match.groups()
    channel = "vo" if vo else "os" if cue == "OS" else "dialogue"
    payload = MARK.sub("", payload).strip()
    if not payload:
        return
    size = length(payload)
    where = dict(speaker=speaker, channel=channel, scene=scene["scene"])
    entry = dict(**size, **where, line=row)
    keep_longest(scene, "longest", entry)
    turns = ep["turn_details"]
    new_turn = not turns or any(turns[-1][k] != v for k, v in where.items())
    if new_turn:
        turns.append(dict(**where, **counts(), first_line=row))
    turn = turns[-1]
    add(turn, size)
    turn["last_line"] = row
    for key in (channel, "spoken"):
        add(scene[key], size)
    parts = [part for part in END.split(payload) if part.strip()]
    for index, part in enumerate(parts, 1):
        sentence = dict(**length(part), **where, line=row, part=index)
        for stats in (ep[channel], ep["spoken"]):
            keep_longest(stats, "longest_sentence_approx", sentence)
    for stats in (ep[channel], ep["spoken"]):
        add(stats, size)
        stats["sentences_approx"] += len(parts)
        stats["turns"] += int(new_turn)
        keep_longest(stats, "longest", entry)
        keep_longest(stats, "longest_turn", turn)
    person = ep["speakers"].setdefault(speaker, {})
    for key in (channel, "spoken"):
        add(person.setdefault(key, counts()), size)
    # Keep historical entry counts, but do not let punctuation stand in for speech.
    if any(c.isalnum() for c in payload):
        scene["voice_cues"][channel] += 1
        return channel


def trace_recall(match, seen, scene, row):
    """Only earlier lines count. Matches are candidates, not proof of hearing."""
    speaker, words = match[2], match[4]
    matches = []
    for who, source, where, index, channel in seen.get(speaker, ()):
        if words in source:
            matches.append(dict(scene=where, line=index, speaker=who, channel=channel,
                                match="全文" if words == source else "截取"))
    return dict(scene=scene, line=row, speaker=speaker, candidates=matches,
                review="核对来源、在场和可听范围" if matches else "本批未找到同人前文，核对原文与前批")


def parse_episodes(text, start, context, *, details=False):
    """格式检查通过后才调用，保留原行号和场号。"""
    episodes = []
    seen = {}
    for row, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        if fmt.EPISODE_RE.fullmatch(line):
            number = start + len(episodes)
            ep = episode(number, context.get(str(number), {}))
            events = []
            first_cue = None
            if details:
                ep.update(entry_details=[], recall_checks=[])
            episodes.append(ep)
            continue
        header = fmt.SCENE_RE.fullmatch(line)
        if header:
            scene = scene_stats(header[1] + "-" + header[2], row)
            if ep["scenes"]:
                events.append((row, scene["scene"], False))
            ep["scenes"].append(scene)
            continue
        if line == "（本集完）":
            ep["voice_gaps"] = voice_gaps.review(number, events, ep["context"], first_cue)
            ep["voice_gaps"]["zero_dialogue_scenes"] = voice_gaps.zero_dialogue_scenes(ep["scenes"], events)
            continue
        if line.startswith("出场人物："):
            continue
        spoken = False
        for caption in SUBTITLE.findall(line):
            add(ep["subtitles"], length(caption))
            add(scene["subtitles"], length(caption))
        if line.startswith("△"):
            ep["action_rows"] += 1
            scene["action_rows"] += 1
        elif fmt.SOUND_RE.fullmatch(line):
            ep["sound_rows"] += 1
            scene["sound_rows"] += 1
        else:
            match = fmt.DIALOGUE_RE.fullmatch(line)
            if match:
                voice_channel = record(ep, match, scene, row)
                if details and MARK.sub("", match[4]).strip():
                    channel = ep["turn_details"][-1]["channel"]
                    ep["entry_details"].append(dict(
                        scene=scene["scene"], line=row, speaker=match[2], channel=channel,
                        **length(MARK.sub("", match[4]))))
                    if fmt.is_recall(match):
                        ep["recall_checks"].append(trace_recall(match, seen, scene["scene"], row))
                    else:
                        seen.setdefault(match[2], []).append(
                            (match[2], match[4], scene["scene"], row, channel))
                spoken = voice_channel is not None
                if spoken and first_cue is None:
                    first_cue = dict(scene=scene["scene"], line=row, speaker=match[2],
                                     channel=voice_channel)
        events.append((row, scene["scene"], spoken))
    return episodes


def validate_context(context, start, count):
    if not isinstance(context, dict):
        raise ValueError("分集资料应为以实际集号为键的 JSON 对象")
    known = {str(i) for i in range(start, start + count)}
    for number, info in context.items():
        if number not in known or not isinstance(info, dict):
            raise ValueError("分集资料需对应本批实际集号，每集填写一个对象")
        if set(info) - CONTEXT_KEYS:
            raise ValueError(f"第{number}集有未知字段，请核对分集资料")
        if "kind" in info and (not isinstance(info["kind"], str) or not info["kind"].strip()):
            raise ValueError(f"第{number}集 kind 应为非空文本")
        for key in ("target_seconds", "seconds", "han_per_second"):
            if key in info:
                value = info[key]
                if type(value) not in (float, int) or not math.isfinite(value) or value <= 0:
                    raise ValueError(f"第{number}集 {key} 应为有限正数")
        if BUDGET_KEYS.intersection(info):
            if not (BUDGET_KEYS | {"target_seconds"}).issubset(info):
                raise ValueError(f"第{number}集试算需同时提供 target_seconds、reserve_seconds 和 han_per_second")
            reserve = info["reserve_seconds"]
            if type(reserve) not in (float, int) or not 0 <= reserve <= info["target_seconds"]:
                raise ValueError(f"第{number}集 reserve_seconds 应在零与目标时长之间")
        if "seconds" in info or "source" in info:
            if "seconds" not in info or info.get("source") not in (*MEASURED, "estimate"):
                raise ValueError(f"第{number}集 seconds 与 source 必须成对，来源为 readthrough、cut 或 estimate")


def review_band(entries):
    # 我爱剧本公开的四分位点为 9 和 17。更高的分段仅为人工复核提示。
    if entries <= 8:
        return "0–8", "查动作和静默是否交付了关键信息，保留有效留白"
    if entries <= 17:
        return "9–17", "查单条长度与听者回应，条数居中也可能超时"
    if entries <= 25:
        return "18–25", "区分短促接招、解释和画面复述"
    if entries <= 35:
        return "26–35", "按场查换招、抢话和反应时间"
    return "36+", "连读全段，核分行口径、实测时长与重复信息"


def comparable_groups(episodes):
    """同一输入稿内，按集段、集型、目标时长比较，保留样本集号。"""
    groups = {}
    for ep in episodes:
        info = ep["context"]
        if "kind" in info and "target_seconds" in info:
            key = ep["segment"], info["kind"], info["target_seconds"]
            groups.setdefault(key, []).append(ep)
    results = []
    for (segment, kind, target), rows in groups.items():
        if len(rows) < 2:
            continue
        medians = {}
        for key in ("dialogue", "spoken"):
            medians[key] = {field: median(ep[key][field] for ep in rows)
                            for field in ("entries", "han")}
        for ep in rows:
            ep["delta_from_median"] = {
                key: {field: ep[key][field] - value for field, value in values.items()}
                for key, values in medians.items()
            }
        results.append(dict(segment=segment, kind=kind, target_seconds=target,
                            episodes=[ep["episode"] for ep in rows], medians=medians))
    return results


def estimate_budget(info, han):
    """用非重叠的预留时间试算。输入语速只用于估计，不参与实测密度。"""
    # 先按输入的十进制精度算整字数，避免 110 × 2.3 浮点取整少一字。
    reserve = Decimal(str(info["reserve_seconds"]))
    rate = Decimal(str(info["han_per_second"]))
    available = Decimal(str(info["target_seconds"])) - reserve
    budget = math.floor(available * rate)
    speech_seconds = han / rate
    return dict(available_seconds=float(available), budget_han=budget, delta_han=han - budget,
                speech_seconds=round(float(speech_seconds), 2),
                total_seconds=round(float(speech_seconds + reserve), 2))


def summarize(episodes, reference, review_turns=False):
    for ep in episodes:
        info = ep["context"]
        if review_turns:
            for turn in ep["turn_details"]:
                if turn["han"] > 25:
                    turn["attention"] = "重点复核" if turn["han"] >= 40 else "检查接话点"
        if "reserve_seconds" in info:
            ep["budget_estimate"] = estimate_budget(info, ep["spoken"]["han"])
        if info.get("source") in MEASURED and "target_seconds" in info:
            ep["measured_delta_seconds"] = round(info["seconds"] - info["target_seconds"], 2)
        for key in (*CHANNELS, "spoken"):
            stats = ep[key]
            n = stats["entries"]
            stats["mean_han"] = round(stats["han"] / n, 2) if n else None
            if info.get("source") in MEASURED:
                stats["per_minute"] = {k: round(stats[k] * 60 / info["seconds"], 2)
                                       for k in ("entries", "han")}
        if reference:
            band, hint = review_band(ep[reference]["entries"])
            ep["review"] = dict(basis=reference, band=band, hint=hint)
    return comparable_groups(episodes)


def analyze(text, start=1, expected=None, context=None, reference=None, review_turns=False,
            input_format="o2", details=False):
    checked = fmt.check(text, start, expected, input_format=input_format)
    report = dict(scope="仅作定位。条数、动作行及完全相同的长句不能判定时长、回应质量或信息重复。",
                  issues=checked["issues"], zero_dialogue_review=None, episodes=[], groups=[])
    if checked["errors"] or any(x["rule"] == "UNKNOWN" for x in checked["issues"]):
        report["status"] = "请先核对纯正文格式或未识别行，未统计"
        return report
    if context is None:
        context = {}
    validate_context(context, start, checked["episode_count"])
    if reference not in (None, "dialogue", "spoken"):
        raise ValueError("对照口径仅支持 dialogue 或 spoken")
    if input_format == "draft":
        report["voice_only_candidates"] = checked["voice_only_candidates"]
    report["episodes"] = parse_episodes(fmt.prepare(text, input_format), start, context,
                                        details=details or input_format == "draft")
    summary = dict(scenes_checked=sum(len(ep["scenes"]) for ep in report["episodes"]),
                   no_speech=[], os_vo_only=[],
                   attention="逐场零对白检查。场号按正文列出，逐场核实跨场人声与留白价值，漏查或待核不得通过。")
    for ep in report["episodes"]:
        for item in ep["voice_gaps"]["zero_dialogue_scenes"]:
            summary[item["kind"]].append(item["scene"])
    report["zero_dialogue_review"] = summary
    report["voice_gap_review"] = ("逐集必查 opening，核实第一帧到首句有效人声。首声候选须人工辨别，漏查或待核不得通过。"
                                  "优先在首秒开口，超过2秒试前移或同步，满3秒说明必要性，超过5秒原则上退修。"
                                  "candidates 只定位纸稿，须人工核对停顿和跨画面人声。"
                                  "timeline 仅按所给整集发声区间计算，缺资料为 null。"
                                  "满3秒复核，超过5秒重点复核，保留有戏剧价值的沉默。")
    report["groups"] = summarize(report["episodes"], reference, review_turns)
    if review_turns:
        report["turn_review"] = "编辑提示。连续发言超过25个汉字检查接话点，达到40个重点复核。非平台限制，保留定词。"
    if reference:
        report["reference"] = "我爱剧本 https://52juben.com/show/stats/dialogue/ 仅供参考，18 条以上细分为本工具试拟"
    report["status"] = "已统计"
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--start", type=fmt.positive, default=1, help="本批首集编号")
    parser.add_argument("--expected-episodes", type=fmt.positive, help="本批应有集数")
    parser.add_argument("--context", type=Path, help="可选，集型、时长、发声预算、opening_estimate 或整集 speech_intervals 等资料 JSON")
    parser.add_argument("--review-turns", action="store_true",
                        help="按连续发言提示超过25字和达到40字的位置，仅供编辑复核")
    parser.add_argument("--reference", choices=("dialogue", "spoken"),
                        help="仅在已核对可比口径后启用条数提示，默认关闭")
    fmt.add_format_argument(parser)
    parser.add_argument("--details", action="store_true", help="列发声行和回忆原声候选。draft 模式默认列出")
    args = parser.parse_args()
    try:
        context = {}
        if args.context:
            context = json.loads(args.context.read_text(encoding="utf-8-sig"))
            if not isinstance(context, dict):
                raise ValueError("分集资料应为 JSON 对象")
        report = analyze(args.file.read_text(encoding="utf-8-sig"), args.start,
                         args.expected_episodes, context, args.reference, args.review_turns,
                         args.input_format, args.details)
        output = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
    except (OSError, ValueError, OverflowError) as exc:
        parser.error(str(exc))
    print(output)
    return 0 if report["episodes"] else 1


if __name__ == "__main__":
    sys.exit(main())
