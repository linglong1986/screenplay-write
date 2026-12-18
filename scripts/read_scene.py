#!/usr/bin/env python3
"""按原行号分读动作、声音或遮名台词。只筛选纸稿标记，不推断表演、听者或时长。"""
import argparse
from pathlib import Path
import sys

if __package__:
    from . import analyze_dialogue as dialogue
    from . import check_script as fmt
else:
    import analyze_dialogue as dialogue
    import check_script as fmt


def extract(line, view):
    """Separate explicit cues. Words and names spoken in the scene remain intact."""
    if view == "action":
        if line.startswith(("△", "【特写】")):
            return line
        return " ".join(f"【字幕：{s}】" for s in dialogue.SUBTITLE.findall(line))
    if line.startswith("△"):
        return ""
    if fmt.SOUND_RE.fullmatch(line):
        return "音效　" + line[len("【VO】"):]
    match = fmt.DIALOGUE_RE.fullmatch(line)
    if not match:
        return ""
    vo, speaker, cue, words = match.groups()
    words = dialogue.MARK.sub("", words).strip()
    if not words:
        return ""
    if vo:
        channel = "回忆VO" if fmt.is_recall(match) else "VO"
    else:
        channel = "OS" if cue == "OS" else "现场"
    if view == "blind":
        return f"{channel}　{words}"
    source = f"（{cue}）" if vo else ""
    return f"{channel}　{speaker}{source}：{words}"


def read_scene(text, view, scenes=(), start=1, input_format="o2"):
    """Check the whole input before selecting scenes in script order."""
    if view not in ("action", "sound", "blind"):
        raise ValueError("只支持 action、sound、blind")
    report = fmt.check(text, start=start, input_format=input_format)
    for issue in report["issues"]:
        if issue["level"] == "ERROR" or issue["rule"] == "UNKNOWN":
            raise ValueError(f'第 {issue["line"]} 行 {issue["rule"]}　{issue["message"]}')
    wanted = set(scenes)
    selected = {}
    current = None
    for number, raw in enumerate(fmt.prepare(text, input_format).splitlines(), 1):
        line = raw.strip()
        header = fmt.SCENE_RE.fullmatch(line)
        if header:
            key = f"{header[1]}-{header[2]}"
            current = selected.setdefault(key, []) if not wanted or key in wanted else None
        elif line == "（本集完）":
            current = None
        elif current is not None and line and not line.startswith("出场人物："):
            content = extract(line, view)
            if content:
                current.append(f"{number}　{content}")
    missing = wanted - selected.keys()
    if missing:
        raise ValueError("未找到场号 " + "、".join(sorted(missing)))
    return "\n\n".join(key + "\n" + ("\n".join(rows) or "（本场无对应行）")
                       for key, rows in selected.items())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--view", required=True, choices=("action", "sound", "blind"),
                        help="动作、特写与字幕 / 人物声音与音效 / 隐去发言人和提示的声音")
    parser.add_argument("--scene", action="append", default=[], help="如 1-2，可重复，默认全部")
    parser.add_argument("--start", type=fmt.positive, default=1, help="文件的首集编号")
    fmt.add_format_argument(parser)
    args = parser.parse_args()
    try:
        result = read_scene(args.file.read_text(encoding="utf-8-sig"), args.view,
                            args.scene, args.start, args.input_format)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(result)


if __name__ == "__main__":
    main()
