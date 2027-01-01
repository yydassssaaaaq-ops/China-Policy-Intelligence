# 中国政策情报与综合推演系统

[打开交互图谱](https://yydassssaaaaq-ops.github.io/China-Policy-Intelligence/)　·　[首案研究](docs/case-2026-12.md)　·　[结论中心](conclusions/README.md)　·　[时间轴](timeline/README.md)　·　[研究协议](AGENTS.md)

把中国大陆政策、宏观数据和公司披露放在同一条时间线上。每次新增材料都要重新检查历史记录，留下能被后来事实推翻的判断，并把验证结果写回图谱。

## 从一个问题进入

**消费税移到零售端，地方预算就能增加吗？** 2026 年 12 月的文件先改变五类商品的征收安排。三部门说明初期收入仍归中央，地方净增量要看后续划分与结算。[财政部答问第三问](https://szs.mof.gov.cn/zhengcejiedu/202612/t20261214_4006482.htm)

| 想核查的判断 | 从这里进入 |
|---|---|
| 11 月地方债发行减还本多 688 亿元，项目资金也多了吗 | [本金到期、湖北与山东、中国中铁](docs/debt-2026-11.md) · [图](https://yydassssaaaaq-ops.github.io/China-Policy-Intelligence/#con-debt-window) |
| 金融法施行前，网络营销就要签书面协议吗 | [旧规、委托边界与汽车渠道](docs/renew-2027.md#金融法与已有网络营销规则) · [图](https://yydassssaaaaq-ops.github.io/China-Policy-Intelligence/#con-fin-net) |
| 首批消费品资金少 36%，汽车要分到多少才能持平 | [三年批次与地方受理](docs/batches-2027.md) · [条件结论](https://yydassssaaaaq-ops.github.io/China-Policy-Intelligence/#con-batch-share) |
| 20 万元新能源车置换比新购多补多少 | [三档复算、贷款贴息与反例](docs/renew-2027.md) · [条件结论](https://yydassssaaaaq-ops.github.io/China-Policy-Intelligence/#con-renew-gap) |
| 1 月的补贴申请对应哪一年的车 | [北京、泰安、哈尔滨三地对照](docs/auto-2026-12.md) · [跨年结论](https://yydassssaaaaq-ops.github.io/China-Policy-Intelligence/#con-auto-cutoff) |
| 2019 年方案、2026 年公告与收入归属 | [主结论的证据链](https://yydassssaaaaq-ops.github.io/China-Policy-Intelligence/#con-retail) |
| 土地收入、地方债、AI 与基础设施支出 | [两本预算的对照与复算](docs/fiscal.md) |
| 对珠宝、新车、地板与三家上市公司的影响 | [政策传导图](https://yydassssaaaaq-ops.github.io/China-Policy-Intelligence/#pol-tax31) · [财报、行情与反例](docs/industries.md) |
| 改革是否因财政压力提速 | [低信心假设](hypotheses/hyp-pressure.json) |
| 一季度会不会开始直接分成 | [原始预测](forecasts/pred-share-q1.json) · [最近构建评估](evaluations/status.json) |

图谱默认聚焦一条结论。点节点读详情，切到「证据溯源」查看上游，选政策后用「影响传导」查下游。全局网络可切换全部来源。时间条按公开日或研究日筛选，研究日当天写入的后见分析不代表历史时点可知信息。

## 本地复现

下载或克隆后双击 `graph-viewer/index.html` 即可离线查看。命令行需要 Python 3.11 以上与 Git，核心无第三方依赖。在仓库根目录运行。

```sh
python policy.py check
python -m unittest discover -s tests -v
python policy.py search 消费税
python policy.py related pol-tax31
python policy.py snapshot 2026-12-14T09:00:00+08:00
python policy.py audit
python policy.py evaluate
```

## 接手与更新

1. 先读 [AGENTS.md](AGENTS.md) 和 [最近交接](docs/handover.md)，复核 [结论](conclusions/)、[信号](signals/) 与 [验证队列](verification/README.md)。
2. 读 [录入指南](docs/maintenance.md)。按 [契约](schemas/contract.json) 准备对象或数组，先执行 `python policy.py ingest inbox/batch.json --dry-run`。查看历史候选、同源材料、冲突及多步问题。
3. 核实后去掉 `--dry-run`。录入会更新静态图、时间轴与评估。人工或 AI 审核推断后另行追加研究节点。纯手工新增文件后用 `python policy.py build`。
4. 运行校验和测试，检查公开差异，再提交。主分支检查通过后自动部署静态站点。研究选题与查证由维护者或外部任务触发，GitHub 工作流负责验收和发布。

## 数据和决策边界

| 层 | 持久记录 |
|---|---|
| 原始资料与事实 | [来源](sources/) · [事件](events/) · [信号](signals/) · [财政和宏观](macro/) · [地区](regions/) |
| 实际传导 | [行业](industries/) · [企业](companies/) · [人工确认的边](knowledge-graph/) |
| 判断与纠错 | [假设](hypotheses/) · [综合结论](conclusions/) · [预测](forecasts/) · [结果](verification/) |
| 可重建输出 | [图谱](graph-viewer/) · [时间轴](timeline/) · [评估](evaluations/) |
| 工程 | [引擎](inference/) · [测试](tests/) · [设计审查](docs/design.md) · [验收记录](docs/acceptance.md) |

自动化负责约束、检索和生成待审问题。共现、资料来源数量、候选排序均不能证明因果。研究中的公司数据用于分析政策传导，不提供证券建议。
