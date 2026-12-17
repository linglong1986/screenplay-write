"""SOP 1.8 checks. Fixtures are fictional and contain no private project files."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

from scripts import check_progress, check_script, check_revision, scene_wardrobe
from scripts import analyze_dialogue as ad

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "assets/drafts/example.txt"
DEMO = PATH.read_text(encoding="utf-8")


def single(body, cast="甲", header="第一集《合影》"):
    return f"{header}\n\n1-1 店内 日 内\n\n出场人物：{cast}\n\n{body}\n（本集完）"


def analyze(body, **kwargs):
    return ad.analyze(body, input_format="draft", **kwargs)


class DraftTest(unittest.TestCase):
    def test_strict_stays_strict(self):
        self.assertFalse(ad.analyze(DEMO)["episodes"])
        self.assertEqual(check_script.check(DEMO, input_format="draft")["errors"], 0)
        self.assertTrue(check_script.check(single("乙：来了。"), input_format="draft")["errors"])
        with self.assertRaises(ValueError):
            ad.analyze(DEMO, input_format="guess")

    def test_scene_order_and_ending_still_checked(self):
        for s in (DEMO.replace("2-1 ", "2-2 "), DEMO.replace("（本集完）","",1),
                  DEMO.replace("第一集", "第三集"), DEMO.replace("出场人物：", "", 1)):
            self.assertFalse(analyze(s)["episodes"])

    def test_lines_channels_and_continuation(self):
        one,two=analyze(DEMO)["episodes"]
        self.assertEqual([d["line"] for d in one["entry_details"]],[9,11,13])
        self.assertEqual(one["os"]["entries"],2)
        self.assertEqual(one["os"]["turns"],1)
        self.assertEqual(two["vo"]["entries"],2)
        self.assertEqual(two["dialogue"]["entries"],1)
        self.assertEqual(two["recall_checks"][0]["candidates"][0]["match"],"截取")
        self.assertEqual(two["recall_checks"][0]["candidates"][0]["line"],9)
        self.assertEqual(two["voice_gaps"]["candidates"][0]["first_line"],25)

    def test_draft_only_allows_unlisted_memory(self):
        for cue in ("（OS）", "（画外）", "", "（低声）"):
            self.assertFalse(analyze(single(f"乙{cue}：别急。"))["episodes"])
        src=single("乙（回忆VO）：别急。\n乙（回忆VO）：等一下。")
        r=analyze(src)
        self.assertEqual(r["voice_only_candidates"],{"1-1":["乙"]})
        self.assertEqual(r["episodes"][0]["recall_checks"][0]["candidates"],[])
        d=scene_wardrobe.draft(src,input_format="draft")
        self.assertEqual(d["scenes"]["1-1"]["cast"]["乙"]["presence"],"仅声音")
        self.assertIsNone(d["scenes"]["1-1"]["cast"]["乙"]["appearance_variant"])
        self.assertEqual(len(d["pending"]),1)

    def test_same_actor_in_frame_and_recalled(self):
        src=single("甲：小心。\n甲（回忆VO）：小心。","甲（含回忆声音）")
        result=scene_wardrobe.draft(src,input_format="draft")
        self.assertEqual(list(result["scenes"]["1-1"]["cast"]),["甲"])
        self.assertIsNone(result["scenes"]["1-1"]["cast"]["甲"]["presence"])
        self.assertEqual(analyze(src)["episodes"][0]["recall_checks"][0]["candidates"][0]["match"],"全文")

    def test_prior_same_speaker_and_punctuation(self):
        src=single("甲：小心。\n乙（回忆VO）：小心。\n甲（回忆VO）：小心！\n乙：小心。","甲，乙")
        rows=analyze(src)["episodes"][0]["recall_checks"]
        self.assertEqual([c["candidates"] for c in rows],[[],[]])

    def test_distinguish_recall_from_repeated_dialogue(self):
        phrase="窗台上那只老闹钟昨天夜里就已经停了。"
        for cue,expected in (("（回忆VO）","RECALL"),("","REPEAT")):
            r=analyze(single(f"甲：{phrase}\n甲{cue}：{phrase}"))
            self.assertEqual([i["rule"] for i in r["issues"]],[expected])

    def test_different_actor_cannot_confirm_prior_quote(self):
        line="大巴车明早六点十分准时从广场北边出发。"
        r=analyze(single(f"甲：{line}\n乙（回忆VO）：{line}", "甲，乙"))
        self.assertIn("REPEAT",[x["rule"] for x in r["issues"]])
        self.assertFalse(r["episodes"][0]["recall_checks"][0]["candidates"])

    def test_source_hash_preserves_cue(self):
        def digest(cue):
            return scene_wardrobe.draft(single(f"甲{cue}：好。"),input_format="draft")["scenes"]["1-1"]["sha256"]
        self.assertNotEqual(digest(""),digest("（现场）"))

    def test_long_continuous_os_and_gaps(self):
        voice="甲（OS）："+("灯"*11)+"。"
        ep=analyze(single(("\n△ 钟摆一顿。\n").join([voice]*5)),review_turns=True)["episodes"][0]
        self.assertEqual(ep["os"]["longest"]["han"],11)
        self.assertEqual(ep["os"]["longest_turn"]["han"],55)
        self.assertEqual(ep["turn_details"][0]["attention"],"重点复核")
        self.assertIsNone(ep["voice_gaps"]["timeline"])

    def test_no_accidental_promotion_to_speech(self):
        ep=analyze(single("△ 桌上贴着纸条：明天见。\n【VO】开门声\n甲：……"))["episodes"][0]
        self.assertEqual(ep["spoken"]["han"],0)
        self.assertEqual(ep["voice_gaps"]["candidates"][0]["position"],"全集")

    def test_revision_recognizes_cues(self):
        self.assertEqual(check_revision.parse("甲（OS）（续）：别去。")[2],("甲","OS"))
        self.assertEqual(check_revision.parse("甲（回忆VO）：别去。")[2],("甲","VO"))
        self.assertEqual(check_revision.parse("甲（画外）：别去。")[2],("甲","VO"))

    def test_cli_roundtrip_and_no_write(self):
        original=PATH.read_bytes()
        for tool in ("analyze_dialogue","check_script","scene_wardrobe"):
            p=subprocess.run([sys.executable,"-B",str(ROOT/"scripts"/(tool+".py")),
                              str(PATH),"--format","draft"],capture_output=True,text=True)
            self.assertEqual(p.returncode,0,p.stderr+p.stdout[:150])
            self.assertIn("2-1",json.loads(p.stdout)["voice_only_candidates"])
        self.assertEqual(PATH.read_bytes(),original)


class ProgressTest(unittest.TestCase):
    def test_old_checkpoint_with_stale_index(self):
        state={"current_stage":"P03","next_action":"只写 EP02"}
        res=check_progress.inspect(DEMO,state,{"README":"当前交接到 EP02。","旧任务":"现在接 EP02《纸袋》。"},
                                   {"scenes":{}})
        self.assertEqual(res["current_stage"],"P03")
        self.assertIsNone(res["recorded"]["user_confirmed"])
        self.assertEqual(res["missing_scenes"],["1-1","2-1"])
        self.assertEqual(sum(i["rule"]=="HANDOFF" for i in res["findings"]),3)
        self.assertNotIn("episode_tracking",state)

    def test_independent_status_and_hash(self):
        record={"written":[1,2,3],"editor_passed":[1,2],"user_confirmed":[1],"registered":[1],
                "revision_open":[3],"archive_verified":[1,2],"next_assignment":3,
                "archive_sha256":hashlib.sha256(DEMO.encode()).hexdigest()}
        state={"episode_tracking":record}
        self.assertFalse(check_progress.inspect(DEMO,state)["findings"])
        changed=check_progress.inspect(DEMO.replace("店里","铺里"),state)
        self.assertEqual(changed["findings"][0]["rule"],"ARCHIVE_HASH")

    def test_normalized_legacy_digest_is_identified(self):
        raw=single("甲：来吧。")
        old=scene_wardrobe.draft(check_script.prepare(raw,"draft"),input_format="draft")
        old["normalized_sha256"]="legacy"
        args={"state":{"episode_tracking":{}},"register":old}
        self.assertEqual(check_progress.inspect(raw,**args)["adapted_matches_only"],["1-1"])
        self.assertEqual(check_progress.inspect(raw.replace("来","走"),**args)["findings"][0]["rule"],"SCENE_VERSION")

    def test_unknown_and_invalid(self):
        self.assertIsNone(check_progress.inspect(DEMO,{})["missing_scenes"])
        for x in (True,"2",[0],[False]):
            with self.assertRaises(ValueError):
                check_progress.inspect(DEMO,{"episode_tracking":{"written":x}})
