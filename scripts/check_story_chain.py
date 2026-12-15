"""只读检查 P02 方案的七句接线与结局因果，不判定剧情是否成立。"""
import argparse
import re
from pathlib import Path


LABELS = tuple(f"{i}→{i + 1}" for i in range(1, 8)) + ("结局因果",)
HEADING = re.compile(r"^#{1,6}\s+")
SECTION = re.compile(r"^#{1,6}\s+(?:二、\s*)?七句接线与结局因果\s*$")
FENCE = re.compile(r"^(`{3,}|~{3,})")
ENTRY = re.compile(r"^\s*-\s+(\d+\s*→\s*\d+|结局因果)(?=[\s：:]|$)\s*[：:]?(.*)$")
SENTENCE = re.compile(r"因为上一段里，(.+?)，所以这一段(.+?)不得不(.+)。")
PLACEHOLDER = re.compile(r"[【】]|待填|待核|待补|占位符|TODO|TBD|XXXX|[〈<]填写|…|\.{3}|_{2,}", re.I)
REVIEW_TERMS = (
    "成长 救赎 领悟 释怀 放下 学会 明白 懂得 觉醒 勇气 希望 爱 梦想 坚持 自我 人性 内心 升华 内核"
).split()
EXPLANATIONS = (
    "从某种意义上说 可以理解为 整体上还是成立 体现了 象征着 意味着 暗含了 传递了 表达了 升华了 "
    "让观众感受到 在精神层面"
).split()


def event_lines(text):
    """优先读模板小节，兼容旧稿和单独粘贴的八行。跳过代码示例。"""
    rows = []
    fence = None
    in_section = False
    found_section = False
    for line_no, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if fence:
            if line.startswith(fence) and not line.strip(fence[0]):
                fence = None
            continue
        start = FENCE.match(line)
        if start:
            fence = start[1]
            continue
        if HEADING.match(line):
            in_section = bool(SECTION.fullmatch(line))
            if in_section and not found_section:
                rows.clear()
                found_section = True
            continue
        if in_section or not found_section:
            match = ENTRY.match(line)
            if match:
                rows.append((line_no, match.groups()))
    return rows


def check(text, *, warnings=None):
    """Return blocking format issues. Optionally collect words needing a contextual review."""
    issues = []
    labels = []
    for line_no, parts in event_lines(text):
        label, body = (re.sub(r"\s+", "", part) for part in parts)
        labels.append(label)
        prefix = f"第 {line_no} 行（{label}）"
        sentence = SENTENCE.fullmatch(body) if label != "结局因果" else None
        fields = sentence.groups() if sentence else (body,)
        placeholder = PLACEHOLDER.search(body)
        if placeholder or any(not any(map(str.isalnum, field)) for field in fields):
            issues.append(prefix + "还缺具体内容。")
        elif label != "结局因果" and not sentence:
            issues.append(prefix + "请按「因为上一段里，…，所以这一段…不得不…。」补写。")
        elif not body.endswith("。") or re.search(r"[。！？]", body[:-1]):
            issues.append(prefix + "请写成一个完整陈述句。")
        hits = [term for term in EXPLANATIONS if term in body]
        if hits:
            issues.append(prefix + "请改写为具体事件，命中「" + "、".join(hits) + "」。")
        terms = [term for term in REVIEW_TERMS if term in body]
        if terms and warnings is not None:
            warnings.append(prefix + "请复核「" + "、".join(terms) + "」是否用结论代替了动作。姓名和具体动作可保留。")
    if tuple(labels) != LABELS:
        issues.insert(0, "应依次写 " + "、".join(LABELS) + "。实际找到 " +
                      ("、".join(labels) or "零行，请使用 T04 模板的项目符号格式") + "。")
    return issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path, help="含 T04 接线小节或仅含八行的 UTF-8 文件")
    args = parser.parse_args()
    warnings = []
    try:
        issues = check(args.plan.read_text(encoding="utf-8-sig"), warnings=warnings)
    except (OSError, UnicodeError) as exc:
        parser.error(str(exc))
    for warning in warnings:
        print("提醒　" + warning)
    if issues:
        print("\n".join(issues))
        return 1
    print("八行格式检查通过。请结合实际事件复核三项测试和结局证据。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
