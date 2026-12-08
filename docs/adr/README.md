# Prisk-System 架构决策记录

ADR 只记录影响多个模块、双仓库边界、长期兼容、数据契约或安全边界的决定。普通功能选择写在对应迭代文档。

| 编号 | 决策主题 | 状态 | 关联任务 | 记录日期 |
| :--- | :--- | :---: | :---: | :---: |
| [ADR-0001](0001-v14-validation-strategy.md) | `v1.4.0` 实证有效性路线（方案 III）、剔除历史 5 条演示规则、G2a/G2b 单因子消融及分拆 G3a（`saleor/saleor` 非 DRF 退避）/ G3b（待选 DRF 同栈迁移） | `Superseded` | [032](../versions/v1.4.0/tasks/032-v14-validation-strategy.md) | 2026-11-13 |
| [ADR-0002](0002-v14-pragmatic-validation-plan.md) | `v1.4.0` 四步务实有效性验证闭环、暂不做 GitHub 弱标签，正式确立双层外部对照仓 `saleor/saleor`（非 DRF 退避）与 `DefectDojo/django-DefectDojo`（真实 DRF 迁移） | `Accepted` | [033](../versions/v1.4.0/tasks/033-v14-validation-alignment-and-golden-benchmark.md) | 2026-11-30 |
