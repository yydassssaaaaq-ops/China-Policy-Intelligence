"""记录契约、保守时点与全库参照完整性。"""
import json
import math
import re
import unicodedata
from calendar import monthrange
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
CN = timezone(timedelta(hours=8))
SPEC = json.loads((ROOT / "schemas/contract.json").read_text(encoding="utf-8"))
FOLDERS = SPEC["folders"]
EVENTS = {"政策", "事件", "信号"}
RESEARCH = {"假设", "结论"}
ID = re.compile("[a-z][a-z0-9]*(?:-[a-z0-9]+)*")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read_json(path):
    def unique(pairs):
        obj = dict(pairs)
        require(len(obj) == len(pairs), f"{path} 存在重复键")
        return obj
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique,
                      parse_constant=lambda s: require(False, f"非法数值 {s}"))


def instant(s):
    require(isinstance(s, str) and re.fullmatch(
        r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d:\d\d)", s),
        f"须提供带时区的 ISO 时间 {s}")
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(CN)


def bounds(s):
    """自然年月日的最早与最晚日。无精度时不造出午夜。"""
    require(isinstance(s, str) and re.fullmatch(r"\d{4}(-\d\d(-\d\d)?)?", s), f"日期无效 {s}")
    parts = list(map(int, s.split("-")))
    start = date(*(parts + [1] * (3 - len(parts))))
    if len(parts) == 3:
        return start, start
    end_month = parts[1] if len(parts) == 2 else 12
    return start, date(parts[0], end_month, monthrange(parts[0], end_month)[1])


def known_by(source, at):
    # 回测采用截至时点，不在日期精度不足时猜测当天是否已上线。
    if source.get("available_from") and bounds(source["available_from"])[1] >= at.date():
        return False
    if source.get("released_at"):
        return instant(source["released_at"]) <= at
    return bool(source["date"]) and bounds(source["date"])[1] < at.date()


def stamp(r):
    return instant(r["created"] if r["type"] == "关系" else r["recorded"])


def path_for(r):
    require(isinstance(r, dict) and isinstance(r.get("id"), str)
            and ID.fullmatch(r["id"]) and len(r["id"]) <= 100, "ID 无效")
    require(r.get("type") in FOLDERS, f'{r["id"]} 节点类型无效')
    return Path(FOLDERS[r["type"]]) / (r["id"] + ".json")


def load(root=ROOT):
    db = {}
    for folder in sorted(set(FOLDERS.values())):
        for p in sorted((root / folder).rglob("*.json")):
            r = read_json(p)
            require(p.relative_to(root) == path_for(r), f"记录路径错误 {p}")
            require(r["id"] not in db, f'ID 重复 {r["id"]}')
            db[r["id"]] = r
    return db


def clean(s):
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", s).casefold())


def identity(n):
    if n["type"] in EVENTS:
        if n["document"]:
            return ("文号", clean(n["document"]))
        return ("事件", clean(n["issuer"]), n["occurred"] or n["date"], clean(n["title"]))
    if n["type"] == "证据":
        return ("来源", n["url"].split("#")[0])
    if n["type"] == "关系":
        return ("关系", n["from"], n["to"], n["relation"], n["kind"])
    if n["type"] == "验证":
        return ("验证", n["target"])
    return ("节点", n["type"], clean(n["title"]), n["date"])


def strings(seq):
    return isinstance(seq, list) and all(isinstance(s, str) and s.strip() for s in seq)


def validate_one(r, db):
    k, t = r["id"], r["type"]

    def check(ok, why):
        require(ok, f"{k} · {why}")

    def refs(ids, types=None):
        check(strings(ids) and len(ids) == len(set(ids)), "引用需为不重复的 ID 列表")
        for i in ids:
            check(i in db and i != k and db[i]["type"] != "关系", f"悬空或自引用 {i}")
            if types:
                check(db[i]["type"] in types, f"引用类型错误 {i}")

    fields = SPEC["required"].get(t, "").split()
    if t != "关系":
        fields += SPEC["base"].split()
    if t in EVENTS:
        fields += SPEC["event"].split()
    if t in RESEARCH:
        fields += SPEC["research"].split()
    nullable = {"document", "formed", "effective", "occurred", "published", "grade", "date"}
    lists = {"sources","regions","tags","support","events","counter","alternatives","chain","evidence"}
    for f in fields:
        check(f in r, f"缺字段 {f}")
        if f in lists:
            check(strings(r[f]) and (r[f] or f == "counter" or (f == "sources" and t == "证据")),
                  f"{f} 需要文字列表")
        elif f != "metrics" and not (f in nullable and r[f] is None):
            check(isinstance(r[f], str) and r[f].strip(), f"{f} 必须为文字")
        if f in ("strength","certainty","level","kind","relation","confidence","outcome"):
            check(r[f] in SPEC[f], f"{f} 枚举错误")
    recorded = stamp(r)
    check(recorded <= datetime.now(CN), "入库时点在未来")
    refs(r["sources"], {"证据"})
    for i in r["sources"]:
        s = db[i]
        check(stamp(s) <= recorded, f"{i} 尚未入库")
        check(not s["date"] or bounds(s["date"])[0] <= recorded.date(), f"{i} 尚未公开")
        if s.get("released_at"):
            check(instant(s["released_at"]) <= recorded, f"{i} 尚未公开")
    if t == "关系":
        check("revises" not in r, "关系不可替换节点，请用新证据和显式相反关系保留分歧")
        refs([r["from"], r["to"]])
        check(max(stamp(db[r[f]]) for f in ["from","to"]) <= recorded, "建边早于节点")
        check(r["relation"] != "可能导致" or r["kind"] != "事实", "潜在因果不能标成事实")
        if r["relation"] == "时间先后":
            a, b = db[r["from"]], db[r["to"]]
            check(a["date"] and b["date"] and bounds(a["date"])[1] < bounds(b["date"])[0],
                  "日期无法证明先后")
        return
    check(r["grade"] in (None, "S", "A", "B", "C"), "影响分级错误")
    if r["date"] is not None:
        check(bounds(r["date"])[0] <= recorded.date(), "公开日或研究日在入库后")
    else:
        check(r.get("uncertainty"), "未知日期需说明")
    claims = r.get("claims", {})
    check(isinstance(claims, dict) and strings(list(claims)) and strings(list(claims.values())),
          "命题需为文字到文字的映射")
    for f in ("entities", "inputs", "outputs"):
        check(strings(r.get(f, [])), f"{f} 需为字符串列表")
    if t == "证据":
        url = urlsplit(r["url"])
        check(url.scheme in ("https","http") and url.hostname and not url.username and not url.password,
              "需无凭据的公开网页")
        check(not r["sources"], "证据节点不能循环依赖")
        if r.get("available_from"):
            check(bounds(r["date"])[0] <= bounds(r["available_from"])[0], "可用日早于标注日")
        if r.get("released_at"):
            d = instant(r["released_at"])
            check(d.date().isoformat() == r["date"] and d <= recorded, "来源发布时间不符")
    if t in EVENTS:
        check(r["grade"] and r["date"] == r["published"], "事件需分级并按公开日索引")
        check(instant(r["discovered"]) <= instant(r["checked"]) <= recorded, "核实顺序异常")
        for f in ("formed", "published", "occurred", "effective"):
            if r[f] is not None:
                bounds(r[f])
        if r["formed"] and r["published"]:
            check(bounds(r["formed"])[0] <= bounds(r["published"])[1], "成文晚于发布")
        if r["published"]:
            check(bounds(r["published"])[0] <= instant(r["checked"]).date(), "核实时间早于公开日")
    if t == "企业":
        refs([r["industry"]], {"产业"})
    if t in {"财政数据", "宏观数据"} or "metrics" in r:
        check(isinstance(r["metrics"], list) and r["metrics"], "缺少指标")
        metric_keys = set()
        for m in r["metrics"]:
            check(isinstance(m, dict) and strings([m.get(i) for i in ("name","scope","period","unit")])
                  and type(m.get("value")) in (int,float) and math.isfinite(m["value"]), "指标口径或数值错误")
            key = tuple(m[i] for i in ("name","scope","unit","period"))
            check(key not in metric_keys, "同一记录内指标口径重复")
            metric_keys.add(key)
    if t in RESEARCH:
        refs(r["events"], EVENTS)
        refs(r["support"] + r["counter"])
        check(strings(r.get("limits", [])) and set(r.get("limits", [])) <= set(r["counter"]),
              "限定项必须属于反面证据")
        check(all(stamp(db[i]) <= recorded for i in r["support"]+r["counter"]+r["events"]), "论据晚于研究")
        check(isinstance(r.get("basis", {}), dict) and strings(list(r.get("basis", {}).values())),
              "关系依据应为文字映射")
        if t == "结论":
            check(len(r["events"]) >= 2 and len(r["chain"]) >= 2, "综合结论至少关联两个事件和两步推导")
        if not r["counter"]:
            check(r.get("counter_search"), "未发现反证时须记录搜索范围")
        if "conflicts" in r:
            refs(r["conflicts"], RESEARCH)
            check(not set(r["conflicts"]) & set(r["support"] + r["counter"]), "冲突引用重复")
    else:
        check(not {"support","counter","conflicts","events"} & r.keys(), "推导字段仅用于结论或假设")
    if t == "预测":
        proposal = instant(r["proposed"])
        check(proposal <= recorded and r["date"] == proposal.date().isoformat(), "提出时点不符")
        check(recorded.date() < date.fromisoformat(r["start"]) <= date.fromisoformat(r["end"]),
              "预测窗口必须在提出之后")
        refs(r["evidence"], {"证据"})
        check(set(r["sources"]) == set(r["evidence"]), "证据快照不一致")
        for i in r["evidence"]:
            check(known_by(db[i], proposal) and stamp(db[i]) <= proposal, f"预测使用未来或未入库证据 {i}")
    if t == "验证":
        refs([r["target"]], {"预测"})
        p = db[r["target"]]
        check(date.fromisoformat(p["end"]) < date.fromisoformat(r["date"]) <= recorded.date(),
              "验证窗口尚未结束")
        cutoff = min(recorded, datetime.combine(date.fromisoformat(r["date"]), datetime.max.time(), CN))
        for i in r["sources"]:
            check(known_by(db[i], cutoff) and stamp(db[i]) <= cutoff, "结果使用未来证据")
        if r["outcome"] != "证据不足，无法判断":
            check(any(db[i]["date"] and bounds(db[i]["date"])[0] >= date.fromisoformat(p["start"])
                      for i in r["sources"]), "缺少结果期证据")
    if "revises" in r:
        prev = r["revises"]
        refs([prev], {t})
        old = db[prev]
        check(stamp(old) < recorded and r.get("revision_reason"), "修订必须晚于原版且说明理由")
        if t == "预测":
            check(instant(old["proposed"]) < instant(r["proposed"]), "预测修正须重设提出时间")
        if t == "验证":
            check(old["target"] == r["target"], "验证对象改变")
        if t in RESEARCH:
            check(r.get("change_kind") in SPEC["change_kind"], "缺少修订方向")
            field = "counter" if r["change_kind"] in ("削弱", "证伪") else "support"
            if r["change_kind"] != "修正":
                check(set(r[field]) - set(old[field]), f"缺少新增{field}依据")
            check(set(old["counter"]) <= set(r["counter"]), "修订不能丢弃已列反证")
            if r["change_kind"] == "证伪":
                check(r["status"] == "已证伪", "证伪状态不一致")


def validate(db):
    keys, replaced = {}, set()
    for k, r in sorted(db.items(), key=lambda item: stamp(item[1])):
        path_for(r)
        validate_one(r, db)
        key = identity(r)
        if "revises" in r:
            prev = r["revises"]
            require(prev not in replaced, f"{prev} 已有后继，请从最新版修订")
            replaced.add(prev)
        if key in keys:
            require(keys[key] == r.get("revises"), f"{k} 重复记录 {keys[key]}，请显式修订")
        keys[key] = k
    visiting, seen = set(), set()

    def visit(k):
        if k in seen:
            return
        require(k not in visiting, f"{k} 推导环路")
        visiting.add(k)
        for child in db[k].get("support", []) + db[k].get("counter", []):
            visit(child)
        visiting.remove(k)
        seen.add(k)
    for k in db:
        visit(k)
    return db
