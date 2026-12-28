# 预测如何结案

运行 `python policy.py evaluate` 查看今天的状态。构建快照 [status.json](../evaluations/status.json) 的截止时间取最新记录时间，适合 Git 比对，不会自己随日历刷新。

首条 [pred-share-q1](../forecasts/pred-share-q1.json) 观察 2027-01-01 至 03-31。4 月 1 日后核对中央文件及执行口径。只见重申未来方向、找不到办法或只有征管地变化均不自动计为成功。

1. 先查原预测的 condition、indicator、rubric、falsify 和当期 evidence，禁止补写或换指标。
2. 另录官方结果来源，核对发布时间与观察期。再按 [契约](../schemas/contract.json) 新增 type 为“验证”的节点。target 填被验证的预测版本 ID，outcome 取“验证成功”“部分成立”“预测失败”“证据不足，无法判断”。actual 写实际结果或明确未知，method 写检索范围、分母及匹配步骤，date 取作出判定的自然日。无结论时可引用已核实但不足以判定的资料，说明缺口。
3. 同版已有判定时，新增验证节点，填写 revises 指向上一判定，附 revision_reason。预测修改同样另建新版本，预先登记新窗口。不要把旧预测的结局分给新版。
4. 运行 ingest、evaluate 和测试。到期无判定时显示证据不足并标记 needs_review。结果截图或市场评论不能代替实际执行文件。估计命中率时报告版本数、首次预测数和未决数，成功与部分成立分列，不重复计入同版的多次判定。

首轮只有未到期的真实预测。测试在隔离数据中演示完整判定，真实目录不存模拟结果。
