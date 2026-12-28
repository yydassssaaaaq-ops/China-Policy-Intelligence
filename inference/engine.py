"""结构化召回和表间冲突检测。程序只提问，结论由研究者签入。"""
from itertools import combinations
from .records import EVENTS, RESEARCH, bounds, path_for, stamp


def origins(db, r):
    ids = [r["id"]] if r["type"] == "证据" else r["sources"]
    return sorted({db[i]["origin"] for i in ids})


def graph(db):
    nodes, edges = [], []
    successors = {r["revises"]: r["id"] for r in db.values() if "revises" in r}
    first = {}
    for r in sorted(db.values(), key=stamp):
        first[r["id"]] = first[r["revises"]] if "revises" in r else r["id"]
    for k, r in sorted(db.items()):
        if r["type"] == "关系":
            edges.append(r)
            continue
        node = dict(r, path=path_for(r).as_posix(), origins=origins(db, r))
        if r["type"] in RESEARCH:
            node["first_proposed"] = db[first[k]]["recorded"]
        if k in successors:
            node["superseded_by"] = successors[k]
        nodes.append(node)

        def connect(i, relation, kind, basis, sources):
            edges.append({"id": f"{i}:{relation}:{k}", "from": i, "to": k,
                          "relation": relation, "kind": kind, "basis": basis,
                          "sources": sources, "created": r["recorded"],
                          "strength": db[i]["strength"] if db[i]["type"] == "证据" else r["strength"]})
        argued = set(r.get("support", []) + r.get("counter", []))
        for i in r["sources"]:
            if i not in argued:
                connect(i, "来源于", "事实", "下游记录引自" + db[i]["locator"] + "。仅标明引用。", [i])
        for i in r.get("events", []):
            if i not in argued:
                connect(i, "关联", "推论", "推导采用的原始事件，详见研究链路。", db[i]["sources"])
        for f, rel in (("support","支持"), ("counter","反驳"), ("conflicts","反驳")):
            for i in r.get(f, []):
                sources = [i] if db[i]["type"] == "证据" else db[i]["sources"]
                connect(i, rel, "推论", r.get("basis", {}).get(i, r["reason"]), sources)
                if i in r.get("limits", []):
                    edges[-1]["qualifier"] = "限定"
        if r["type"] == "验证":
            rel = {"验证成功":"已验证","预测失败":"已证伪"}.get(r["outcome"], "关联")
            connect(r["target"], rel, "推论", r["outcome"] + " · " + r["method"], r["sources"])
        if "revises" in r:
            connect(r["revises"], "关联", "事实", "修订沿革 · " + r["revision_reason"],
                    r["sources"] or [k])
    focus = "con-retail" if "con-retail" in db else next((n["id"] for n in nodes if n["type"] in RESEARCH), None)
    while focus in successors:
        focus = successors[focus]
    return {"nodes": nodes, "edges": edges, "focus": focus or nodes[0]["id"],
            "caseTitle": db.get(focus, {}).get("case_title", ""),
            "updated": max(map(stamp, db.values())).isoformat(), "timezone":"Asia/Shanghai"}


def measurements(r):
    return {(m["name"], m["scope"], m["unit"], m["period"]): m["value"] for m in r.get("metrics", [])}


def conflicts(a, b):
    left, right = measurements(a), measurements(b)
    out = [{"metric": list(k), "values": [left[k], right[k]]}
           for k in sorted(left.keys() & right.keys()) if left[k] != right[k]]
    for key in sorted(a.get("claims", {}).keys() & b.get("claims", {}).keys()):
        if a["claims"][key] != b["claims"][key]:
            out.append({"proposition":key, "values":[a["claims"][key], b["claims"][key]]})
    return out


def audit(db):
    records = [r for _, r in sorted(db.items()) if "metrics" in r or "claims" in r]
    for a, b in combinations(records, 2):
        for diff in conflicts(a, b):
            yield {"ids":[a["id"], b["id"]], "review":"核对口径、版本及适用边界", **diff}


def earlier(a, b):
    return bool(a["date"] and b["date"]) and bounds(a["date"])[1] < bounds(b["date"])[0]


def flow(a, b):
    return sorted(set(a.get("outputs", [])) & set(b.get("inputs", [])))


def candidates(db, key):
    """不读取标题或正文。实体、已审路径、同口径观测或可连接的机制是主要触发条件。"""
    x = db[key]
    others = [y for i, y in sorted(db.items()) if i != key and y["type"] not in ("证据","关系")]
    # 只使用已登记业务关系扩展两跳。共引一个网址不在这里制造路径。
    neighbors = {}
    for r in db.values():
        if r["type"] == "关系":
            pairs = [(r["from"],r["to"])]
        else:
            pairs = [(r["id"], i) for field in ("events","support","counter","conflicts")
                     for i in r.get(field, [])]
        for a, b in pairs:
            if "证据" not in (db[a]["type"], db[b]["type"]):
                neighbors.setdefault(a, set()).add(b)
                neighbors.setdefault(b, set()).add(a)
    adjacent = neighbors.get(key, set())
    ranked = []
    for y in others:
        i = y["id"]
        shared = sorted(set(x["tags"]) & set(y["tags"]))
        entities = sorted(set(x.get("entities", [])) & set(y.get("entities", [])))
        overlap = sorted({k[:3] for k in measurements(x)} & {k[:3] for k in measurements(y)})
        paths = flow(x, y) + flow(y, x)
        diffs = conflicts(x, y)
        direct = i in adjacent
        via = sorted(adjacent & neighbors.get(i, set()))
        reused = set(origins(db,x)) & set(origins(db,y))
        geo = set(x["regions"]) & set(y["regions"])
        # 两个受控主题加上时序或地域条件可召回背景，不赋予方向。
        background = len(shared) >= 2 and (earlier(x,y) or earlier(y,x) or not geo)
        if not (direct or via or entities or paths or overlap or diffs or background or (reused and shared)):
            continue
        score = 10*bool(diffs) + 6*bool(paths) + 5*direct + 4*bool(overlap) + 3*bool(entities)
        score += min(3,len(shared)) + bool(geo) + bool(earlier(y,x)) + 2*bool(via)
        ranked.append({"id":i, "title":y["title"], "priority":score, "mechanisms":paths,
                       "entities":entities, "facets":shared, "metrics":overlap, "conflicts":diffs,
                       "time":"在先" if earlier(y,x) else "在后" if earlier(x,y) else "重叠或不明",
                       "region":"范围相交" if geo else "跨范围核查",
                       "shared_origins":sorted(reused), "direct":direct, "via":via,
                       "review":"复核旧结论" if y["type"] in RESEARCH else "核对适用范围及反例"})
    # 探索任一位置含本次输入的两段机制链，旧节点可被新中介重新激活。
    linked = [x, *others]
    drafts = []
    for middle in linked:
        if not middle.get("inputs") or not middle.get("outputs"):
            continue
        lefts = [a for a in linked if earlier(a,middle) and flow(a,middle)]
        rights = [c for c in linked if earlier(middle,c) and flow(middle,c)]
        for a in lefts:
            for c in rights:
                chain = [a,middle,c]
                ids = [n["id"] for n in chain]
                families = sorted({o for n in chain for o in origins(db,n)})
                if key not in ids or len(families) < 2:
                    continue
                one, two = "、".join(flow(a,middle)), "、".join(flow(middle,c))
                drafts.append({"chain":ids, "origins":families,
                    "question":f"「{a['title']}」中的{one}是否经「{middle['title']}」的{two}传递到「{c['title']}」？",
                    "check":"排除共同上游、反向解释与适用地域错位。查原文或分组数据，未核验不得入图。"})
    return {"id":key, "review_only":True, "candidates":sorted(ranked, key=lambda a:-a["priority"]),
            "questions":drafts}


def evaluation(db, day):
    forecasts = [r for r in db.values() if r["type"] == "预测" and stamp(r).date().isoformat() <= day]
    eligible = [r for r in db.values() if r["type"] == "验证" and stamp(r).date().isoformat() <= day]
    results = {r["target"]:r for r in sorted(eligible, key=stamp)}
    for r in sorted(forecasts, key=lambda n:(n["end"], n["id"])):
        answer = results.get(r["id"])
        due = day > r["end"]
        outcome = answer["outcome"] if answer else ("证据不足，无法判断" if due else "尚未到达验证时间")
        yield {"id":r["id"],"end":r["end"],"version_of":r.get("revises"),
               "outcome":outcome, "actual":answer["actual"] if answer else None,
               "needs_review":due and outcome == "证据不足，无法判断"}
