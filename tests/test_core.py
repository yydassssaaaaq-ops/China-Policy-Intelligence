"""隔离试验只在内存和临时目录构造，绝不进真实图谱。"""
import json
import shutil
import subprocess
import tempfile
import unittest
from copy import deepcopy
from datetime import timedelta
from pathlib import Path

from inference.engine import audit, candidates, evaluation, graph, origins
from inference.records import ROOT, FOLDERS, instant, load, stamp, validate
from policy import artifacts, build, history, ingest, snapshot


class Research(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = validate(load())

    def clone(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        for folder in set(FOLDERS.values()):
            if (ROOT / folder).exists():
                shutil.copytree(ROOT / folder, root / folder)
        return root

    def test_ingest_replay_and_reactivate(self):
        root = self.clone()
        n = deepcopy(self.db["pol-tax31"])
        n.update(id="test-event", document="测试〔2026〕9号", title="离线流程测试", regions=["上海市"])
        self.assertTrue(ingest(root, n, dry=True)["dry_run"])
        self.assertNotIn(n["id"], load(root))
        report = ingest(root, n)
        db = validate(load(root))
        self.assertEqual(db[n["id"]], n)
        self.assertIn(n["id"], (root/"graph-viewer/data.js").read_text(encoding="utf-8"))
        q = report["review"][0]
        self.assertIn(["pol-share","sig-budget","test-event"], [r["chain"] for r in q["questions"]])
        self.assertTrue(any(x["region"] == "跨范围核查" for x in q["candidates"]))
        self.assertIn("con-retail",[r["id"] for r in q["candidates"]])
        self.assertEqual(ingest(root,n)["unchanged"],[n["id"]])
        build(root,db,check=True)
        with self.assertRaisesRegex(ValueError,"重复记录"):
            ingest(root,dict(n,id="test-other",document="测 试[2026]9号"))
        with self.assertRaisesRegex(ValueError,"不可覆盖"):
            ingest(root,dict(n,title="试图覆盖原记录"))
        self.assertEqual(len(load(root)), len(db))

    def test_batch_rollback(self):
        root = self.clone()
        n = dict(self.db["pol-tax31"],id="test-good",document="测试1")
        bad = dict(n,id="test-bad",document="测试2",sources=["missing"])
        with self.assertRaises(ValueError):
            ingest(root,[n,bad])
        self.assertNotIn(n["id"],load(root))
        with self.assertRaises(ValueError):
            ingest(root,dict(n,id="../escape"))
        self.assertFalse((root/".ingest.lock").exists())

    def test_history(self):
        root = self.clone()

        def git(*args):
            subprocess.run(["git", "-C", str(root), *args],check=True, capture_output=True)
        git("init","-q")
        git("add","forecasts")
        git("-c","user.name=Test","-c","user.email=test@example.invalid","commit","-qm","fixture")
        history(root,None)
        p = root/"forecasts/pred-share-q1.json"
        p.write_text("{}\n",encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"不可改写"):
            history(root,"HEAD")
        git("add","forecasts")
        git("-c","user.name=Test","-c","user.email=test@example.invalid","commit","-qm","tampered")
        with self.assertRaises(ValueError):
            history(root,"HEAD~1")
        p.unlink()
        with self.assertRaises(ValueError):
            history(root,"HEAD")

    def test_real_graph(self):
        g = graph(self.db)
        by_id = {x["id"]:x for x in g["nodes"]}
        self.assertTrue(all((ROOT/n["path"]).exists() for n in g["nodes"]))
        self.assertEqual(len(g["edges"]),len(set(e["id"] for e in g["edges"])))
        pairs = {(e["from"], e["to"]) for e in g["edges"]}
        for line in [
            ["src-share","pol-share","sig-budget","pol-tax31","con-retail","pred-share-q1"],
            ["pol-tax31","ind-jewelry","co-ctf","con-channels"],
            ["pol-tax31","ind-auto","co-zhongsheng","con-channels"],
            ["pol-tax31","ind-floor","co-daya","con-channels"],
            ["src-fis-2611","fis-land","con-fiscal"]]:
            for pair in zip(line,line[1:]):
                self.assertIn(pair,pairs)
        self.assertEqual(len(origins(self.db,{"type":"政策","sources":["src-tax31","src-tax31-tj","src-tax-qa"]})),1)
        for e in g["edges"]:
            self.assertTrue(e["basis"] and e["sources"] and instant(e["created"]))
            self.assertIn(e["from"], by_id)
            self.assertIn(e["to"], by_id)
        self.assertTrue(any(e["relation"]=="反驳" for e in g["edges"]))
        self.assertEqual(artifacts(self.db),artifacts(dict(reversed(list(self.db.items())))))

    def test_asof_and_conflicts(self):
        early = {n["id"] for n in snapshot(self.db,instant("2026-12-15T00:00:00+08:00"))}
        self.assertIn("src-tax31", early)
        self.assertIn("src-fis-2610",early)
        self.assertNotIn("src-fis-2611",early)
        self.assertNotIn("con-retail",early)
        self.assertTrue(any("5米" in diff.get("proposition","") for diff in audit(self.db)))
        a = deepcopy(self.db["fis-land"])
        b = deepcopy(a)
        b["metrics"][0]["value"] += 1
        self.assertEqual(len(list(audit({"a":a,"b":b}))),1)
        b["metrics"][0]["scope"] = "其他范围"
        self.assertFalse(list(audit({"a":a,"b":b})))

    def test_no_title_match_or_candidate_leak(self):
        old = self.db["pol-share"]
        item = dict(old, id="test-no-match", sources=["src-co-daya"], inputs=[],outputs=[],entities=[], tags=["测试"])
        db = dict(self.db,test=item)
        self.assertNotIn("pol-share",[r["id"] for r in candidates(db,"test")["candidates"]])
        self.assertTrue(candidates(self.db,"pol-tax31")["questions"])
        self.assertNotIn("questions",graph(self.db))

    def test_counter_revision(self):
        # 使用源的真实入库时点模拟先后两次研究，不向生产库写入。
        db = deepcopy({k:v for k,v in self.db.items() if stamp(v) <= stamp(self.db["hyp-pressure"])})
        old = db["hyp-pressure"]
        old["counter"].remove("fis-budget")
        old["recorded"] = (stamp(old)-timedelta(seconds=1)).isoformat()
        new = dict(self.db["hyp-pressure"],id="hyp-revision",revises=old["id"],change_kind="削弱",
                   revision_reason="增加地方一般公共预算本级增长反例",status="受削弱")
        db[new["id"]] = new
        g = graph(validate(db))
        nodes = {n["id"]:n for n in g["nodes"]}
        self.assertEqual(nodes[old["id"]]["superseded_by"],new["id"])
        self.assertEqual(nodes[new["id"]]["first_proposed"], old["recorded"])
        self.assertIn(("fis-budget",new["id"],"反驳"), [(e["from"],e["to"],e["relation"]) for e in g["edges"]])
        self.assertNotIn("fis-budget",old["counter"])
        new["counter"] = old["counter"]
        with self.assertRaisesRegex(ValueError,"新增"):
            validate(db)

    def test_review_follows_explicit_edges_without_promoting_them(self):
        report = candidates(self.db,"pol-tax31")
        hits = {r["id"]:r for r in report["candidates"]}
        self.assertTrue(hits["ind-auto"]["direct"])
        self.assertIn("ind-auto",hits["co-zhongsheng"]["via"])
        self.assertNotIn("src-tax31",hits["co-ctf"]["via"])
        self.assertTrue(report["review_only"])

    def test_forecast_and_outcomes(self):
        # 下列时间和结果仅用于测试多版本、到期和评分路径。
        db = {}
        base = deepcopy(self.db["src-share"])
        base.update(recorded="2020-01-01T12:00:00+08:00")
        db[base["id"]] = base
        result = dict(base,id="test-result",date="2020-03-02",url="https://example.invalid/result",
                      recorded="2020-03-03T08:00:00+08:00")
        db[result["id"]] = result
        p = deepcopy(self.db["pred-share-q1"])
        t = "2020-01-02T08:00:00+08:00"
        p.update(id="test-p",sources=[base["id"]],evidence=[base["id"]],proposed=t,recorded=t,
                 start="2020-02-01",end="2020-03-01",date=t[:10])
        db[p["id"]] = p
        later = "2020-01-03T15:00:00+08:00"
        v2 = dict(p,id="test-p2",proposed=later,recorded=later,date=later[:10],revises=p["id"],
                  revision_reason="测试修正",title="新版")
        db[v2["id"]] = v2
        validate(db)
        self.assertEqual(len(list(evaluation(db,"2020-02-10"))),2)
        self.assertEqual(next(evaluation(db,"2020-03-01"))["outcome"],"尚未到达验证时间")
        self.assertTrue(next(evaluation(db,"2020-03-02"))["needs_review"])
        for outcome in ("验证成功","部分成立","预测失败","证据不足，无法判断"):
            db["test-v"] = dict(id="test-v",type="验证",title="测试验证",date="2020-03-03",
                summary="模拟",grade=None,strength="官方原文",sources=["test-result"],tags=["测试"],
                regions=["全国"],recorded="2020-03-03T12:00:00+08:00",target="test-p",outcome=outcome,
                actual="合成值",method="按原规则测试")
            validate(db)
            self.assertEqual(next(evaluation(db,"2020-03-03"))["outcome"],outcome)
            self.assertIsNone(next(evaluation(db,"2020-03-02"))["actual"])
        v2.update(sources=["test-result"],evidence=["test-result"])
        with self.assertRaises(ValueError):
            validate(db)
