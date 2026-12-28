"""在首案深拷贝上制造异常，不联网、不写入研究记录。"""
from copy import deepcopy
from datetime import datetime, timedelta
from unittest import TestCase

from inference.engine import evaluation, graph, origins
from inference.records import CN, instant, known_by, load, stamp, validate


class IntegrityTests(TestCase):
    @classmethod
    def setUpClass(cls):
        # 只取首案及其依赖，今后对这些记录的正式修订不应与测试分支冲突。
        all_records = load()
        pending = ["co-daya", "con-retail", "pred-share-q1", "pol-car3", "src-tax31-tj"]
        cls.original = {}
        while pending:
            key = pending.pop()
            if key in cls.original:
                continue
            n = cls.original[key] = all_records[key]
            for field in ("sources", "support", "counter", "events", "conflicts"):
                pending.extend(n.get(field, []))
            if "industry" in n:
                pending.append(n["industry"])
        validate(cls.original)

    def setUp(self):
        self.db = deepcopy(self.original)

    def assert_rejected(self):
        with self.assertRaises(ValueError):
            validate(self.db)

    def test_claims_must_be_mapping_before_audit(self):
        self.db["pol-tax31"]["claims"] = ["无键断言"]
        self.assert_rejected()

    def test_same_measurement_cannot_silently_replace_value(self):
        rows = self.db["co-daya"]["metrics"]
        rows.append(dict(rows[0], value=rows[0]["value"] + 1))
        self.assert_rejected()

    def test_citation_is_not_automatically_support(self):
        con = self.db["con-retail"]
        con["support"].append("src-tax31")
        con["counter"].append("src-tax-qa")
        con["basis"].update({"src-tax31": "直接支持", "src-tax-qa": "限制外推"})
        edges = graph(validate(self.db))["edges"]
        self.assertEqual(len(edges), len({e["id"] for e in edges}))
        for src, relation in [("src-tax31", "支持"), ("src-tax-qa", "反驳"),
                              ("src-tax25", "来源于")]:
            with self.subTest(source=src):
                actual = [e["relation"] for e in edges
                          if e["from"] == src and e["to"] == con["id"]]
                self.assertEqual([relation], actual)

    def test_multiple_reprints_count_as_one_family(self):
        doc = {"type": "政策", "sources": ["src-tax31", "src-tax31-tj", "src-tax-qa"]}
        self.assertEqual(["tax31"], origins(self.db, doc))

    def edge(self):
        e = {"id": "edge-fixture", "type": "关系", "from": "pol-car3", "to": "pol-tax31",
             "kind": "推论", "relation": "依赖", "basis": "测试用关系",
             "sources": ["src-car3"], "strength": "官方原文",
             "created": datetime.now(CN).isoformat()}
        self.db[e["id"]] = e
        validate(self.db)
        return e

    def test_edge_cannot_replace_policy(self):
        self.edge().update(revises="pol-car3", revision_reason="跨类型覆盖")
        self.assert_rejected()

    def test_edge_must_not_predate_endpoint(self):
        e = self.edge()
        e["created"] = (stamp(self.db[e["to"]]) - timedelta(seconds=1)).isoformat()
        self.assert_rejected()

    def test_checked_date_is_not_discovery_date(self):
        r = self.db["pol-tax31"]
        r["discovered"] = "2026-12-01T11:00:00+08:00"
        validate(self.db)
        r["checked"] = "2026-12-02T11:00:00+08:00"
        self.assert_rejected()

    def test_relation_cannot_assert_unproved_causality(self):
        e = self.edge()
        e.update(kind="事实", relation="可能导致")
        self.assert_rejected()

    def test_reversed_time_order_is_rejected(self):
        e = self.edge()
        e["relation"] = "时间先后"
        validate(self.db)
        e["from"], e["to"] = e["to"], e["from"]
        self.assert_rejected()

    def test_revision_must_preserve_prior_counterevidence(self):
        old = self.db["con-retail"]
        new = deepcopy(old)
        new.update(id="con-revision-fixture", revises=old["id"], revision_reason="重估",
                   change_kind="修正", recorded=datetime.now(CN).isoformat())
        self.db[new["id"]] = new
        validate(self.db)
        new["basis"].pop(new["counter"].pop())
        self.assert_rejected()

    def test_date_precision_and_later_availability(self):
        src = self.db["src-tax31-tj"]
        self.assertEqual("2026-12-13", src["date"])
        self.assertFalse(known_by(src, instant("2026-12-14T15:59:59Z")))
        self.assertTrue(known_by(src, instant("2026-12-14T16:00:00Z")))
        for partial in ["2026", "2026-12", "2026-12-31"]:
            self.assertFalse(known_by({"date": partial}, instant("2026-12-31T23:59:59+08:00")))
            self.assertTrue(known_by({"date": partial}, instant("2027-01-01T00:00:00+08:00")))

    def test_exact_release_compares_absolute_instants(self):
        src = dict(date="2026-12-14", released_at="2026-12-14T09:30:00+08:00")
        self.assertFalse(known_by(src, instant("2026-12-14T01:29:59Z")))
        self.assertTrue(known_by(src, instant("2026-12-14T01:30:00Z")))

    def test_prediction_must_freeze_already_recorded_evidence(self):
        p = self.db["pred-share-q1"]
        later = (stamp(p) + timedelta(microseconds=1)).isoformat()
        # 给该预测单独一条来源，避免其他记录也因同一来源而先行报错。
        src = dict(self.db["src-share"], id="src-fixture", url="https://example.org/fixture",
                   recorded=p["proposed"])
        self.db[src["id"]] = src
        p.update(evidence=[src["id"]], sources=[src["id"]], recorded=later)
        validate(self.db)
        src["recorded"] = later
        self.assert_rejected()

    def backdated_fixture(self):
        # 用缩短的测试窗口隔离“提出日、入库日、结果日、判定日”四个时间概念。
        src = dict(self.db["src-share"], recorded="2026-12-01T12:00:00+08:00")
        p = dict(self.db["pred-share-q1"], proposed="2026-12-02T12:00:00+08:00",
                 recorded="2026-12-03T12:00:00+08:00", date="2026-12-02",
                 start="2026-12-04", end="2026-12-09", evidence=[src["id"]], sources=[src["id"]])
        result = dict(self.db["src-tax31"], recorded="2026-12-14T18:00:00+08:00")
        v = dict(id="verification-fixture", type="验证", title="历史时点测试",
                 summary="仅测试时点", grade=None, strength="官方原文", sources=[result["id"]],
                 regions=["全国"], tags=["消费税"], date="2026-12-15",
                 recorded="2026-12-16T12:00:00+08:00", target=p["id"],
                 outcome="部分成立", actual="测试结果", method="日期测试")
        self.db = {n["id"]: n for n in [src, p, result, v]}
        validate(self.db)
        return p, result, v

    def test_cannot_register_prediction_after_window_opens(self):
        p, _, _ = self.backdated_fixture()
        p["recorded"] = "2026-12-04T10:00:00+08:00"
        self.assert_rejected()

    def test_verdict_cannot_use_material_after_decision_day(self):
        _, _, v = self.backdated_fixture()
        v["date"] = "2026-12-12"
        self.assert_rejected()

    def test_evaluation_hides_not_yet_recorded_material(self):
        p, _, v = self.backdated_fixture()
        self.assertEqual([], list(evaluation(self.db, p["date"])))
        self.assertIsNone(next(evaluation(self.db, v["date"]))["actual"])
        self.assertEqual(v["actual"], next(evaluation(self.db, "2026-12-16"))["actual"])

    def test_daily_review_revisits_inconclusive_verdict_until_resolved(self):
        _, _, verdict = self.backdated_fixture()
        verdict.update(outcome="证据不足，无法判断", actual="缺少执行口径")
        self.db["test-updated-verdict"] = dict(
            verdict, id="test-updated-verdict", revises=verdict["id"],
            revision_reason="复核执行口径", outcome="部分成立", actual="仅部分范围成立",
            date="2026-12-17", recorded="2026-12-17T11:00:00+08:00")
        validate(self.db)
        pending = next(evaluation(self.db, "2026-12-16"))
        self.assertTrue(pending["needs_review"])
        self.assertEqual(pending["actual"], "缺少执行口径")
        resolved = list(evaluation(self.db, "2026-12-17"))
        self.assertEqual(len(resolved), 1)
        self.assertFalse(resolved[0]["needs_review"])
        self.assertEqual(resolved[0]["outcome"], "部分成立")
