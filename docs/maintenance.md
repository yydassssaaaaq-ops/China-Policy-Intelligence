# 增量录入与复核手册

## 每日研究流程

每天北京时间 21:00 由维护端发起一次联网研究。GitHub Actions 仍只承担校验与部署，定时研究需要运行设备、联网能力和 Git 推送权限。

1. 先核对远端 main 和工作区。以最新远端为起点，记下完整提交 SHA。有用户未提交或未推送的工作时使用独立工作树，不能一并发布。先读研究协议、交接清单、信号与结论，运行 `python policy.py check`、`python policy.py audit` 和 `python policy.py evaluate`。对所有 needs_review 为真的预测回到原判据复核。
2. 首次覆盖近七天。此后从上次成功检索的截止时间向前重叠至少 48 小时。读取本机忽略目录 `.local/research-progress.json` 中的上次截止时间、来源缺口与待办。若无进度且已知停机或漏跑，按最后可确认的成功记录继续补查。按来源记录失败区间，切勿把检索失败当成当日没有政策。
3. 联网查原始文件、公开数据和政策前兆，按 AGENTS.md 复核历史候选、产业与地区传导、竞争解释及反证。先预演再录入。对已有结论明确维持、加强、削弱或证伪的理由，只有实质变化才追加版本。核对来源家族和时点，尽量请独立复核者检查关键推断。
4. 重建并校验。以起始 SHA 执行 `python policy.py check --base <SHA>`，运行全套单元测试和图谱脚本语法检查。复核暂存差异，仅提交本轮已核实的研究和派生记录，正常推送到 origin/main。远端前移时先重新核实差异，严禁强推。随后核对远端 SHA、对应 Actions 和 Pages，区分推送成功与发布成功。
5. 将检索截止点、漏查区间、待发布批次和复查事项写回原工作目录的本机进度文件，不存凭据。发布失败时保留待办，下轮先补办。无实质增量只记本机进度，不制造空提交。用简体中文报告新增证据、结论变化、预测状态、未覆盖范围和发布结果。

## 一次安全的接手演练

在克隆目录用 Python 3.11+ 操作。以下命令重投同一真实文件，应显示 unchanged，不增加记录。PowerShell 输出中文乱码时先执行 `$env:PYTHONUTF8='1'`，并使用 UTF-8 终端。

```sh
python policy.py check
python policy.py ingest events/pol-tax31.json --dry-run
python policy.py ingest events/pol-tax31.json
python policy.py related pol-tax31
python policy.py audit
python policy.py snapshot 2026-12-14T09:00:00+08:00
python policy.py evaluate
python -m unittest discover -s tests -v
git diff --exit-code
```

**新增操作**。从下表选同类记录复制到忽略的 inbox 目录，完整替换为核实后的信息。每个输入文件为一个 JSON 对象，或含来源、业务记录和关系的数组，UTF-8 编码。所有引用可在同一批次，不依赖文件顺序。先录直接来源、再生成业务记录、最后建边，时间戳须相容。事件 date 取公开日，统计观测期另列，未公布的将来事项写在 effective 或预测窗口。自然日无时区后缀，统一 Asia/Shanghai，精度按 YYYY、YYYY-MM、YYYY-MM-DD，未知填 null 并写 uncertainty。时间点取真实值，如用 `python -c "from datetime import datetime; print(datetime.now().astimezone().isoformat())"` 读取。不要补造零点。

| 对象 | 最接近的有效样本 | 核心约束 |
|---|---|---|
| 证据 | [答问](../sources/src-tax-qa.json) | sources 为空，附 url、publisher、locator、origin。转载共用 origin。日期存疑用 available_from 给最早可信日期，已知精确公开时间可给 released_at |
| 政策、事件、信号 | [公告](../events/pol-tax31.json)、[前兆](../signals/sig-budget.json) | 统一文号须含发文机关及年份，无文号才填 null。首次发现与核实以研究时钟为准 |
| 数值 | [土地](../macro/fis-land.json) | metrics 每项给 name、scope、period、unit、数值 value。使用相同统计口径，范围中说明是否含特定地域、合并主体、币种或细项 |
| 产业、企业、地区 | [产业](../industries/ind-auto.json)、[公司](../companies/co-daya.json)、[地区](../regions/reg-hubei.json) | 企业 industry 指向产业，业务敞口和市场反应均需证据。未披露时写清楚 |
| 假设、结论 | [假设](../hypotheses/hyp-pressure.json)、[结论](../conclusions/con-retail.json) | events 是原事件，chain 是步骤，support 与 counter 是节点 ID，basis 逐项给出解释。未找到反例写 counter_search。limits 指出限制外推的反例，conflicts 保留冲突结论 |
| 人工边 | [行业到公司](../knowledge-graph/edge-ind-auto-co-zhongsheng.json) | from、to 从依据到下游，区分事实、统计关联、推论、因果假设。边用 created 取代 recorded。来源引用、论证和修订边已自动生成，勿另建同一条 |
| 预测与判定 | [预测](../forecasts/pred-share-q1.json)、[判定流程](../verification/README.md) | 预测 evidence 与 sources 锁定同一组原始证据，proposed 前须已公开并入库。窗口首日须晚于登记日。结果保存在验证节点 |

字段目录与枚举看 [contract.json](../schemas/contract.json)，实质约束在 [records.py](../inference/records.py)。ID 以小写字母开头，只用小写字母、数字及分段短横线。根目录一条一文件，路径由 type 和 id 推导。grade 在事件外可空。映射日期的最新状态以新版本为准，原始 JSON 不改。

## 外部任务的输入与输出

```sh
python policy.py ingest inbox/batch.json --dry-run
python policy.py ingest inbox/batch.json
python policy.py check
python -m unittest discover -s tests
git status --short
git diff --check
```

成功时标准输出为 JSON，其中 added 为待新增或已新增 ID，unchanged 为幂等重放，review 为复核队列。失败时进程返回非零，错误写入标准错误。导入先全批校验，写入时独占 .ingest.lock，单文件暂存后替换，普通异常回滚新增记录。进程中断或断电不能保证跨文件事务，先检查锁与 git status，确认没有写入者后再恢复。不要并行操作同一工作树。新批次应经审查后提交，自动更新不自动批准研究命题。

同 ID 不同内容拒收。同文号归一化匹配，无文号按机构、时间及标题比对，别名和转载仍需人工核实。变更时另取 ID，保留原记录，以 revises、revision_reason 和新的 recorded 指向当前版本。结论或假设还要 change_kind。加强需新支持，削弱或证伪需新增反证，证伪设 status 为已证伪。保留相互冲突的主张。若旧边依据失效，追加反驳或已证伪关系，说明原边 ID 和新证据，勿删除旧边。禁止修改旧 JSON 以消除冲突。

## 哪些环节可交给程序

- search 是普通全文检索。related 按标准化实体 entities、共同指标、政策机制 outputs 对 inputs、同源与主题、适用地域和时间顺序提名。priority 仅用于复核排序。全国与地方标签不同标为跨范围，需核对覆盖关系。跨行业可通过同一机制名或实体衔接。只改标题不会产生因果关系。
- 对已审业务边，direct 表示直接相邻，via 给出两跳中间节点。例如从 pol-tax31 可经 ind-auto 找到 co-zhongsheng。这里双向遍历用于复核，不改变原图箭头。共引一个网址不会形成这类路径。
- 三段链要求三个严格有先后的公开或研究日、连续机制接口和至少两个来源家族，新增节点可以位于任意一段。首案可召回 pol-share → sig-budget → pol-tax31。入库时只产生研究问题，必须由人或 AI 查看原文、替代机制和反例，才能升级成正式边或结论。
- 图谱为结论和假设推导首次提出时间 first_proposed，并给被修订记录附上 superseded_by。索引里历史版本另有标记，详情可在前后版本间跳转。预测与验证分别展示，各自保留修订链。
- audit 对照同一指标名、范围、单位、期间的数值，以及 claims 中同名命题的不同文字。它能提示版本差或措辞差，无法自动裁定真伪。相同来源家族不多计，不同家族也需核对是否来自同一底表。
- snapshot 是公开可知资料的保守目录，只出原始来源元数据。粒度不足的期间要到下一日才进入，绝不把后见摘要和研究结论带回去。历史网页可能更新，回测仍须核对存档版本。预测另查入库时钟。check 检查离线结构、时间和引用，不能证明外链常年可达或数据一定为真。
- build 从权威 JSON 重建 graph-viewer/data.js、timeline/README.md 和 evaluations/status.json，禁止手改派生物。引用边由出处指向使用资料的记录，来源于仅表示引用，支持与反驳由显式论证给出。限定是反证的一种，表示不能外推。
- check 默认对当前 HEAD 校验历史。CI 对推送前或合并基线做同样比较，PR 无发布权限。旧记录保护依赖 Git 历史留存与代码审查，不是防管理员改史的独立公证。完整站点仅部署 graph-viewer，发布后可用 `python tests/viewer_smoke.py https://yydassssaaaaq-ops.github.io/China-Policy-Intelligence/` 验收。浏览器测试可选安装 `python -m pip install playwright` 及 `python -m playwright install chromium`。

每轮更新 docs/handover.md、结论索引和受影响的报告。新 AI 接手先重放已有事件测试幂等，然后再处理真数据。
