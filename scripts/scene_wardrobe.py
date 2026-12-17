#!/usr/bin/env python3
"""从 O2 正文提取场景和出场名单，或核对同范围的编剧登记。只读 UTF-8 文件。"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

if __package__:
    from . import check_script as fmt
else:
    import check_script as fmt


def draft(text, start=1):
    report = fmt.check(text, start=start)
    if report["errors"]:
        first = next(i for i in report["issues"] if i["level"] == "ERROR")
        raise ValueError(f'第{first["line"]}行 {first["message"]}，请先用 check_script.py 核对正文')

    locations, characters, scenes = {}, {}, {}
    places, people = {}, {}
    rows = [s.strip() for s in text.splitlines() if s.strip()]
    # 候选编号仅在这份底稿内有效。别名、同名异人、分区和实际入画由读稿者核实。
    heads = [(i, m) for i, s in enumerate(rows) if (m := fmt.SCENE_RE.fullmatch(s))]
    for n, (i, m) in enumerate(heads):
        ep, number, place, time, side = m.groups()
        stop = heads[n + 1][0] if n + 1 < len(heads) else len(rows)
        body = [s for s in rows[i:stop] if s != '（本集完）' and not fmt.EPISODE_RE.fullmatch(s)]
        digest = hashlib.sha256('\n'.join(body).encode('utf-8')).hexdigest()
        location = places.setdefault(place, f"L{len(places) + 1:03}")
        locations.setdefault(location, dict(names=[place], anchors=None))
        cast = {}
        names = rows[i + 1][5:].strip()
        if names not in ("无", "无人", "空镜"):
            for name in map(str.strip, names.split("，")):
                uid = people.setdefault(name, f"C{len(people) + 1:03}")
                characters.setdefault(uid, dict(names=[name], looks={}))
                cast[name] = {"entity_id": uid, "presence": None, "appearance_variant": None,
                              "in": None, "out": None}
        scenes[f"{ep}-{number}"] = dict(place=place, time=time, side=side, sha256=digest,
                                       location_id=location, area=None, space_version=None,
                                       space_state=None, story_time=None, cast=cast)
    return dict(version=None, scope=None, locations=locations, characters=characters, scenes=scenes, pending=[])


def filled(value):
    return isinstance(value, str) and value.strip() not in ("", "待填", "待定", "待核", "待补", "未知", "TODO")


def mapping(value):
    return value if isinstance(value, dict) else {}


def matches(index, uid, name):
    if not filled(uid):
        return False
    names = mapping(index.get(uid)).get("names")
    return isinstance(names, list) and name in names


def check(expected, register):
    """只验证本批的覆盖、引用和已声明的直接接戏，不推断故事顺序或外观。"""
    locations = mapping(register.get("locations"))
    characters = mapping(register.get("characters"))
    scenes = mapping(register.get("scenes"))
    issues = []
    exits = {}
    checked_looks = set()

    def issue(where, rule, detail):
        issues.append(dict(where=where, rule=rule, message=detail))

    for field in ("version", "scope"):
        if not filled(register.get(field)):
            issue("登记", "SCOPE", f"未注明 {field}")
    for uid in sorted(locations.keys() & characters.keys()):
        issue(uid, "ID", "场景和人物编号冲突")
    for key in sorted(scenes.keys() - expected["scenes"].keys()):
        issue(key, "EXTRA_SCENE", "本批正文没有此场")
    for key, original in expected["scenes"].items():
        scene = mapping(scenes.get(key))
        if not scene:
            issue(key, "SCENE", "缺本场登记")
            continue
        if any(scene.get(k) != original[k] for k in ("place", "time", "side", "sha256")):
            issue(key, "REVISION", "场头或正文变化，复核本场及后续接戏")
        loc = scene.get("location_id")
        if not matches(locations, loc, original["place"]):
            issue(key, "LOCATION", "场景编号或名称未对应到场景清单")
        elif not filled(locations[loc].get("anchors")):
            issue(key, "ANCHORS", "补空间特征或说明待设计范围")
        for field in ("space_version", "story_time"):
            if not filled(scene.get(field)):
                issue(key, "SETTING", f"未登记 {field}")
        cast = mapping(scene.get("cast"))
        for name in sorted(cast.keys() - original["cast"].keys()):
            issue(f"{key} {name}", "EXTRA_CAST", "核对出场名单与旧版残留")
        for name in original["cast"]:
            where = f"{key} {name}"
            row = mapping(cast.get(name))
            if not row:
                issue(where, "CAST", "漏登出场人物")
                continue
            uid = row.get("entity_id")
            if not matches(characters, uid, name):
                issue(where, "CHARACTER", "人物编号或别名不符")
                continue
            if row.get("presence") == "仅声音":
                clothing = ("appearance_variant", "out_variant", "in", "out")
                if not filled(row.get("source")) or any(row.get(k) is not None for k in clothing):
                    issue(where, "VOICE", "仅声音需写明依据，服装和穿着状态留空")
                continue
            if row.get("presence") != "入画":
                issue(where, "PRESENCE", "对照动作标明入画或仅声音")
                continue
            looks = mapping(characters[uid].get("looks"))
            before = row.get("appearance_variant")
            after = row.get("out_variant", before)
            variants = (before, after) if before != after else (before,)
            for variant in variants:
                if not filled(variant) or variant not in looks:
                    issue(where, "LOOK", "服装未登记在此人物名下")
                elif (uid, variant) not in checked_looks:
                    look = mapping(looks[variant])
                    checked_looks.add((uid, variant))
                    if not all(filled(look.get(k)) for k in ("clothes", "source")):
                        issue(where, "CLOTHES", f"{variant} 缺穿着说明或依据")
            entry, leave = (before, row.get("in")), (after, row.get("out"))
            if not filled(entry[1]) or not filled(leave[1]):
                issue(where, "STATE", "缺进场或离场穿着状态")
            elif entry != leave and not filled(row.get("change_ref")):
                issue(where, "CHANGE", "场内换装或状态改变缺依据")
            prev = row.get("continues")
            if filled(prev):
                if exits.get(uid, {}).get(prev) != entry:
                    issue(where, "CONTINUITY", f"未找到同人的 {prev} 离场记录，或服装、状态不接")
            elif uid in exits and not filled(row.get("gap_ref")):
                issue(where, "GAP", "再次入画需指明承接场次，或说明时空、服装变化依据")
            exits.setdefault(uid, {})[key] = leave

    return dict(scope="仅核本批登记结构和明示接续，入画、设计、剧情与参考图须另核",
                scene_count=len(expected["scenes"]), issues=issues)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"重复的登记键 {key}")
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--start", type=fmt.positive, default=1, help="首集编号，默认1")
    parser.add_argument("--check", type=Path, help="核对同一批次的 JSON 登记，省略时输出待补底稿")
    args = parser.parse_args()
    try:
        result = draft(args.file.read_text(encoding="utf-8-sig"), args.start)
        if args.check:
            register = json.loads(args.check.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object)
            if not isinstance(register, dict):
                raise ValueError("登记文件须为 JSON 对象")
            result = check(result, register)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result.get("issues") else 0


if __name__ == "__main__":
    sys.exit(main())
