"""只读检查八段式故事卡的七句接线与结局因果，不判定剧情是否成立。"""
import argparse
import re
from pathlib import Path


LABELS = tuple(f"{i}→{i + 1}" for i in range(1, 8)) + ("结局因果",)
ENTRY = re.compile(r"^\s*-\s+(\d+\s*→\s*\d+|结局因果)\s*(.*)$")
SENTENCE = re.compile(r"因为上一段里，.+，所以这一段.+不得不.+。")
FORBIDDEN = (
    "成长 救赎 领悟 释怀 放下 学会 明白 懂得 觉醒 勇气 希望 爱 梦想 坚持 自我 人性 内心 升华 内核"
).split()
EXPLANATIONS = (
    "从某种意义上说 可以理解为 整体上还是成立 体现了 象征着 意味着 暗含了 传递了 表达了 升华了 "
    "让观众感受到 在精神层面"
).split()


def check(text):
    issues = []
    labels = []
    for line_no, line in enumerate(text.splitlines(), 1):
        match = ENTRY.match(line)
        if not match:
            continue
        label, body = (re.sub(r"\s+", "", part) for part in match.groups())
        labels.append(label)
        prefix = f"第 {line_no} 行（{label}）"
        if not body.strip("，。！？、…") or re.search(r"[【】]|待填|待核|…|\.{3}|_{2,}", body):
            issues.append(prefix + "还缺具体内容。")
        elif label != "结局因果" and not SENTENCE.fullmatch(body):
            issues.append(prefix + "请按「因为上一段里，…，所以这一段…不得不…。」补写。")
        elif not body.endswith("。") or re.search(r"[。！？]", body[:-1]):
            issues.append(prefix + "请写成一个完整陈述句。")
        hits = [term for term in FORBIDDEN + EXPLANATIONS if term in body]
        if hits:
            issues.append(prefix + "请改写为具体事件，命中「" + "、".join(hits) + "」。")
    if tuple(labels) != LABELS:
        issues.insert(0, "应依次写 " + "、".join(LABELS) + "。实际找到 " +
                      ("、".join(labels) or "零行，请使用故事卡的项目符号格式") + "。")
    return issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("card", type=Path, help="按 assets/story-card.md 填写的 UTF-8 文件")
    args = parser.parse_args()
    try:
        issues = check(args.card.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError) as exc:
        parser.error(str(exc))
    if issues:
        print("\n".join(issues))
        return 1
    print("八行格式检查通过。请另核三道测试、结局证据和用户确认。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
