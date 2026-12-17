#!/usr/bin/env python3
"""只读对照正文、状态、交接说明与逐场登记。不会认可、上传或更改稿件。"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

if __package__:
    from . import check_script as fmt, scene_wardrobe as wardrobe
else:
    import check_script as fmt
    import scene_wardrobe as wardrobe

# Match only an explicit handoff cue. A historical episode reference is insufficient.
NEXT = re.compile(r"(?:当前交接到|下一集(?:是|为)?|接写|只写|待写|交接至|现在接|进入创作)\s*[*]*\s*EP\s*0*(\d+)", re.I)
FIELDS = ("written", "editor_passed", "user_confirmed", "archive_verified",
          "registered", "revision_open")


def inspect(script, state, notes=None, register=None, start=1, input_format="draft"):
    """Compare one supplied script range. Outside-range state remains untouched."""
    raw = script if isinstance(script, bytes) else script.encode("utf-8")
    text = raw.decode("utf-8-sig")
    body = wardrobe.draft(text, start=start, input_format=input_format)
    scenes = body["scenes"]
    numbers = sorted({int(k.split("-")[0]) for k in scenes})
    actual = set(numbers)
    digest = hashlib.sha256(raw).hexdigest()
    if not isinstance(state, dict):
        raise ValueError("状态应为 JSON 对象")
    status = state.get("episode_tracking")
    flags = []
    def note(code, source, detail):
        flags.append(dict(rule=code, source=source, detail=detail))

    if status is None:
        status = {}
        note("LEGACY", "state", "旧状态没有逐集明细，保留已有审批，按原稿和确认记录分别补证。")
    if not isinstance(status, dict):
        raise ValueError("episode_tracking 应为对象")
    sets = {}
    for name in FIELDS:
        entries = status.get(name)
        if entries is None:
            continue
        if not isinstance(entries, list) or any(type(e) is not int or e <= 0 for e in entries):
            raise ValueError(f"{name} 应为正整数数组或 null")
        sets[name] = set(entries)
    if "written" in sets and actual - sets["written"]:
        note("WRITTEN", "state", sorted(actual - sets["written"]))
    for field in ("editor_passed", "user_confirmed", "archive_verified", "registered"):
        excess = sets.get(field, set()) - sets.get("written", sets.get(field, set()))
        if excess:
            note("RANGE",field, sorted(excess))
    both = sets.get("editor_passed", set()) & sets.get("revision_open", set())
    if both:
        note("REOPEN", "state", sorted(both))
    # A local script is not proof of a remote readback.
    archive = status.get("archive_sha256")
    if archive and sets.get("archive_verified") == actual and archive != digest:
        note("ARCHIVE_HASH", "state", "同范围登记的归档哈希与当前输入不同，核对版本和换行。")
    next_ep = status.get("next_assignment")
    if next_ep is not None:
        if type(next_ep) is not int or next_ep <= 0:
            raise ValueError("next_assignment 应为正整数或 null")
        if next_ep in actual and next_ep not in sets.get("revision_open", set()):
            note("NEXT", "state", f"EP{next_ep:02d} 已有正文，先核待审或重写范围。")
    sources = dict(notes or {})
    sources["state.next_action"] = str(state.get("next_action", ""))
    for src, value in sources.items():
        for ep in sorted({int(n) for n in NEXT.findall(value)}):
            if ep in actual or (next_ep and ep != next_ep):
                note("HANDOFF",src,f"指向 EP{ep:02d}，核对是否仍为当前任务或仅为历史说明。")

    legacy_matches = []
    missing = None
    if register is not None:
        if not isinstance(register, dict) or not isinstance(register.get("scenes"), dict):
            raise ValueError("登记文件缺 scenes 对象")
        records = register["scenes"]
        adapted = {}
        if input_format == "draft" and register.get("normalized_sha256"):
            # Older registrations hashed an O2 view. Report these explicitly.
            view = fmt.prepare(text, "draft")
            adapted = wardrobe.draft(view, start=start, input_format="draft")["scenes"]
        missing = [k for k in scenes if k not in records]
        if missing:
            note("MISSING_SCENES", "register", missing)
        for k in scenes:
            if k not in records:
                continue
            old_hash = records[k].get("sha256") if isinstance(records[k], dict) else None
            if old_hash == scenes[k]["sha256"]:
                continue
            if k in adapted and old_hash == adapted[k]["sha256"]:
                legacy_matches.append(k)
            else:
                note("SCENE_VERSION", k, "场次摘要不同或缺失，先核原稿与旧版格式适配。")
        for k in records:
            if re.fullmatch(r"\d+-\d+", k) and int(k.split("-")[0]) in actual and k not in scenes:
                note("EXTRA_SCENE", "register", k)
    return dict(scope="仅对照输入资料。提示需人工核实，不推定批准、同步或未提供范围。",
                episodes=numbers, scene_count=len(scenes), input_sha256=digest,
                current_stage=state.get("current_stage"), current_version=state.get("current_version"),
                recorded={key:status.get(key) for key in FIELDS}, next_assignment=next_ep,
                missing_scenes=missing, adapted_matches_only=legacy_matches, findings=flags)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("script",type=Path)
    parser.add_argument("--state",type=Path,required=True)
    parser.add_argument("--register",type=Path)
    parser.add_argument("--note",action="append",type=Path,default=[],help="可多次给出 README 或交接页")
    parser.add_argument("--start",type=fmt.positive,default=1)
    parser.add_argument("--format",choices=("draft","o2"),default="draft")
    args = parser.parse_args()
    try:
        result = inspect(args.script.read_bytes(), wardrobe.load_record(args.state),
                         {str(p):p.read_text(encoding="utf-8-sig") for p in args.note},
                         wardrobe.load_record(args.register) if args.register else None,
                         args.start,args.format)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 1 if result["findings"] else 0

if __name__ == "__main__":
    sys.exit(main())
