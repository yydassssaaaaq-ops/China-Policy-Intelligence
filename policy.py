"""公开研究账本命令行。Python 3.11+，只使用标准库。"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import date, datetime
from pathlib import Path

from inference.engine import audit, candidates, evaluation, graph
from inference.records import (CN, EVENTS, FOLDERS, ROOT, instant, known_by, load, path_for,
                               read_json, require, stamp, validate)


def encode(o):
    return json.dumps(o, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n"


def history(root, base):
    """对比整个工作树及 Git 基线，防止删除、改写或重命名历史。"""
    if not (root / ".git").exists() and not base:
        return

    def git(*args):
        return subprocess.run(["git", "-C", str(root), *args], text=True, capture_output=True,
                              encoding="utf-8", check=False)
    if not base and git("rev-parse", "--verify", "HEAD").returncode:
        return
    require(base is None or re.fullmatch(r"[0-9a-f]{40}|HEAD(?:~\d+)?", base), "基线需为提交 SHA 或 HEAD")
    changed = git("diff","--name-only","--no-renames","--diff-filter=MDT", base or "HEAD", "--",
                  *(f"{d}/*.json" for d in sorted(set(FOLDERS.values()))))
    require(changed.returncode == 0, "无法核对基线，请获取完整 Git 历史")
    require(not changed.stdout, "旧记录不可改写，请追加版本\n" + changed.stdout)


def artifacts(db):
    g = graph(db)
    rows = ["# 研究时间轴", "", "按原始公开日或研究日排列，生效日单列。时间采用北京时间，空缺不补。", "",
            "|日期|类型|记录|生效日|","|---|---|---|---|"]
    for r in sorted(g["nodes"], key=lambda n: (n["date"] or "9999", n["id"])):
        if r["type"] == "证据":
            continue
        title = r["title"].replace("|", "｜").replace("\n", " ")
        rows.append(f'|{r["date"] or "未知"}|{r["type"]}|[{title}](../{r["path"]})|{r.get("effective") or "—"}|')
    # 离线可打开，JSON.parse 避免将键解释为对象字面量的原型设置。
    data = json.dumps(g, ensure_ascii=False, sort_keys=True, separators=(",",":"), allow_nan=False)
    return {"graph-viewer/data.js": "window.GRAPH = JSON.parse(" + json.dumps(data, ensure_ascii=False).replace("<", "\\u003c") + ");\n",
            "timeline/README.md": "\n".join(rows) + "\n",
            "evaluations/status.json": encode({"as_of":g["updated"],"forecasts":list(evaluation(db,g["updated"][:10])),
                                                "conflicts": list(audit(db))})}


def atomic(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False, encoding="utf-8",
                                     suffix=".tmp", newline="\n") as tmp:
        tmp.write(content)
    try:
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def build(root, db, check=False):
    for name, content in artifacts(db).items():
        path = root / name
        if check:
            require(path.exists() and path.read_text(encoding="utf-8") == content, f"请重新 build · {name}")
        else:
            atomic(path, content)


def ingest(root, payload, dry=False):
    records = payload if isinstance(payload, list) else [payload]
    require(records, "空批次")
    lock = root / ".ingest.lock"
    with lock.open("x", encoding="utf-8") as handle:
        handle.write(str(os.getpid()))
    try:
        db = load(root)
        pending, skipped = [], []
        for r in records:
            path_for(r)
            key = r["id"]
            if key in db:
                require(encode(r) == encode(db[key]), f"{key} 不可覆盖，请用新 ID 与 revises")
                skipped.append(key)
                continue
            db[key] = r
            pending.append(key)
        validate(db)
        reviews = [candidates(db,k) for k in pending if db[k]["type"] not in {"证据","关系"}]
        if not dry:
            written = []
            try:
                for k in pending:
                    path = root / path_for(db[k])
                    require(not path.exists(), f"{k} 目标已存在")
                    atomic(path, encode(db[k]))
                    written.append(path)
                build(root, db)
            except Exception:
                for path in written:
                    path.unlink(missing_ok=True)
                if len(db) > len(pending):
                    build(root, {k:v for k,v in db.items() if k not in pending})
                raise
        return {"dry_run":dry,"added":pending,"unchanged":skipped,"review":reviews}
    finally:
        lock.unlink(missing_ok=True)


def snapshot(db, cutoff):
    """只返回当时已公开的原始材料，不把事后研究结论带回过去。"""
    return [{"id":r["id"],"title":r["title"],"date":r["date"],"url":r["url"],"origin":r["origin"]}
            for _, r in sorted(db.items()) if r["type"] == "证据" and known_by(r,cutoff)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_subparsers(dest="cmd",required=True)
    cmd.add_parser("check", help="校验账本、历史和派生物").add_argument("--base")
    cmd.add_parser("build", help="从已审记录重建时间轴、评估及静态图谱")
    add = cmd.add_parser("ingest", help="录入一个 JSON 对象或数组，输出关联线索")
    add.add_argument("file",type=Path)
    add.add_argument("--dry-run",action="store_true")
    cmd.add_parser("related", help="找跨事件关联及机制链").add_argument("id")
    cmd.add_parser("search", help="按 ID、标题、文号或内容检索").add_argument("query")
    cmd.add_parser("snapshot", help="历史上可公开获得的证据目录").add_argument("cutoff", type=instant)
    cmd.add_parser("evaluate", help="按北京时间查询全部预测状态")
    cmd.add_parser("audit", help="查看同口径分歧及命题冲突")
    args = parser.parse_args()
    history(ROOT, getattr(args,"base",None))
    if args.cmd == "ingest":
        print(encode(ingest(ROOT, read_json(args.file), args.dry_run)))
        return
    db = validate(load())
    if args.cmd in ("build","check"):
        build(ROOT,db,args.cmd=="check")
        g = graph(db)
        print(f'通过 · {len(g["nodes"])} 节点，{len(g["edges"])} 关系，{sum(n["type"]=="证据" for n in g["nodes"])} 来源页')
    elif args.cmd == "related":
        require(args.id in db and db[args.id]["type"] not in ("关系","证据"),"请指定业务节点 ID")
        print(encode(candidates(db,args.id)))
    elif args.cmd == "search":
        print(encode([[k,r["title"]] for k,r in sorted(db.items())
                      if r["type"]!="关系" and args.query.casefold() in encode(r).casefold()]))
    elif args.cmd == "snapshot":
        print(encode(snapshot(db,args.cutoff)))
    elif args.cmd == "evaluate":
        print(encode(list(evaluation(db, datetime.now(CN).date().isoformat()))))
    else:
        print(encode(list(audit(db))))


if __name__ == "__main__":
    for stream in (sys.stdout,sys.stderr):
        stream.reconfigure(encoding="utf-8")
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, OverflowError) as exc:
        sys.exit(f"校验失败 · {exc}")
