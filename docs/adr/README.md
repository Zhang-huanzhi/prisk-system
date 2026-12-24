# Prisk-System 架构决策记录

**极简触发原则**：局部功能取舍默认直接写在任务文档第 2 节（`关键设计与取舍`）即可；**仅当某项跨模块、长期契约或边界拍板存在明显替代方案，且后续新会话极易“好心改回去”时**，才抽成 20–40 行的轻量 ADR 落盘于本目录。

- **标准轻量模板**：[`_adr-template.md`](_adr-template.md)（`_` 开头，不占用四位 ADR 编号；状态使用 `Proposed` / `Accepted` / `Superseded`）。
- **协作约定**：涉及跨模块架构、数据契约、缓存或规则边界变更前，先快速浏览下方索引表。

| 编号 | 决策主题 | 状态 | 关联任务 | 记录日期 |
| :--- | :--- | :---: | :---: | :---: |
| [ADR-0001](0001-v14-validation-strategy.md) | `v1.4.0` 实证有效性路线（方案 III）、剔除历史 5 条演示规则、G2a/G2b 单因子消融及分拆 G3a（`saleor/saleor` 非 DRF 退避）/ G3b（待选 DRF 同栈迁移） | `Superseded` | [032](../versions/v1.4.0/tasks/032-v14-validation-strategy.md) | 2026-11-13 |
| [ADR-0002](0002-v14-pragmatic-validation-plan.md) | `v1.4.0` 四步务实有效性验证闭环、暂不做 GitHub 弱标签，正式确立双层外部对照仓 `saleor/saleor`（非 DRF 退避）与 `DefectDojo/django-DefectDojo`（真实 DRF 迁移） | `Accepted` | [033](../versions/v1.4.0/tasks/033-v14-validation-alignment-and-golden-benchmark.md) | 2026-11-30 |
