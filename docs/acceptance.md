# 验收记录 · 2026-12-28

## 本地可复现部分

Python 3.14、Git 2.56、独立 Chromium。核心包只用标准库。首案基线 61 个节点，其中 33 个来源页、28 个研究与业务节点。135 条有向关系包括引用和推导，不能解释为 135 个因果关系。

| 验收问题 | 检查与结果 |
|---|---|
| 事件落盘与重投 | 隔离副本预演、录入、重新加载和原样重放通过。换 ID 但规范化文号相同、同 ID 不同内容、悬空引用与越界路径均拒绝 |
| 新材料激活旧链 | 输入新节点触发历史事件、区域比较及现有结论复核。真实样本由 pol-share 经 sig-budget 到 pol-tax31 提出问题。单纯同标题不会触发 |
| 真实多事件结论与图谱 | 对照政策、底表与人工边，验证从资料到主结论、到预测和三个行业到公司的可达路径。反转读入顺序后生成物相同 |
| 反证与独立复核 | 隔离追加新反证削弱假设，原版保留。独立审查复现了纯引用被画成支持、同口径值覆盖、检索时间泄漏和边跨类型替换等问题，修复并加入回归 |
| 预测和评估 | 另存修订、窗口内禁判、晚公开或晚入库证据拒绝、不同结果分列、Git 对比拒绝修改和删除。真实预测未到期，未用模拟成绩充数 |
| 界面 | Chromium 在 1440×900、390×844 实测图谱和原始记录、来源、搜索、三级筛选、时间、缩放、反证、历史关联、上溯和下游。另按 7 种宽度抽查布局。长标题和来源较多时需放大阅读 |
| 复算 | 对照财政 10 个数据节点与 16 个来源页，复算 12 项有同期数值的同比。三家公司对照交易所行情和分部披露。网页存在动态更新与访问限制 |

本地运行 `python policy.py check`、`python -m unittest discover -s tests -v`、`node --check graph-viewer/viewer.js`、`python tests/viewer_smoke.py`。首轮 24 项核心测试通过。测试中的异常和预测结果只在内存或临时目录中，未加入正式图谱。

## 公开入口

[仓库](https://github.com/yydassssaaaaq-ops/China-Policy-Intelligence) · [构建历史](https://github.com/yydassssaaaaq-ops/China-Policy-Intelligence/actions/workflows/research.yml) · [图谱](https://yydassssaaaaq-ops.github.io/China-Policy-Intelligence/)

复核者应从公开仓库克隆空白副本，按[接手手册](maintenance.md)复现幂等和校验，再对 Pages 地址执行同一浏览器验收。外链可用性会变化，自动化只检验资料结构和引用闭合。税务网站对部分直连请求有限制，原文及同源转载可互校。
