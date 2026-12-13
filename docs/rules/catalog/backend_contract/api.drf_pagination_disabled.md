# 规则说明卡片：`api.drf_pagination_disabled`

> 本卡片同时服务于工程登记和研究追溯。生命周期为 `validated`（Task 044 接入检测器与闭集黄金测试；Task 046 在 240 条隔离 DRF PR 上达成 0 误报，并在 DefectDojo 与 InvenTree 6 笔真实历史提交中完成真阳性切片实证）。

## 1. 基础信息

| 字段 | 内容 |
| --- | --- |
| 规则 ID | `api.drf_pagination_disabled` |
| 规则名称 | DRF 列表视图显式关闭分页 |
| 版本 | `v1` |
| 规则阵营 | `backend_contract` |
| 生命周期 | `validated` |
| 负责人 | `Prisk-System` |

## 2. 分类标签

| 字段 | 内容 |
| --- | --- |
| 风险性质 | `pr_intrinsic` |
| 适用范围 | Python、Django REST Framework |
| 依赖层级 | `framework` |
| 分析目标层 | `ast_syntax`，`diff_delta` |
| 证据呈现形态 | `code_slice`，`symbol_pair` |
| 严重度 | `Medium` |
| 一票抬升 | `false` |
| 一票抬升条件 | `null` |

## 3. 为什么制定

### 观察到的工程问题

在支持列表查询的 DRF 视图或 ViewSet 中显式设置 pagination_class = None，绕过全局分页保护。

### 为什么值得检测

随着数据表记录增长，未分页列表接口会一次性序列化全部记录，易引发响应超时、数据库负载飙升或 Worker OOM。

### 现有规则为什么不能覆盖

既有 API 规则聚焦路由与参数兼容，未覆盖 DRF 列表视图分页关闭的资源稳定性契约。

### 研究或工程价值

结合 Task 043 分层列表视图基类解析，零误报拦截显式 pagination_class = None 变更。

## 4. 检测定义

### 比较单位

经基类解析属于 NATIVE_LIST_VIEW_BASES 的 DRF 视图类体内的 pagination_class 赋值。

### 适用性

适用范围：Python、Django REST Framework。依赖层级 `framework`，结合 Task 043 零配置基类解析或严格局部 AST 闭集判定，不依赖类名后缀猜测。

### 闭集

触发特征与闭集枚举详见下方「触发特征」，闭集之外的动态表达式或未解析基类按三态原则退避为 `Unanalyzed`。

### 触发条件

新增或修改后的 pagination_class 为字面量 None（且 base 不是 None）时触发 Hit。

### 触发特征

- `list_view_base`：`source` 为类节点经基类解析命中 ModelViewSet/ReadOnlyModelViewSet/GenericViewSet/GenericAPIView/ListAPIView/ListCreateAPIView；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。
- `pagination_set_none`：`source` 为head pagination_class 右侧为 None 且 base 非 None；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。

### 不触发条件

设置为具体分页类；从 None 恢复为分页类；base 原本为 None；非列表视图（如 RetrieveAPIView/APIView）。

### 输入

base/head Python AST（含预解析基类）、三点 Diff。

### Finding

api.drf_pagination_disabled Finding，包含视图类名、分页变更状态与证据切片。

### 证据位置

file path、pagination_class field node、added lines。

### 上下文切片

展示视图类中的 pagination_class = None 声明。

### 影响类型

`pr_intrinsic_risk`。

### 规则终态

- **Hit**：满足触发闭集且与 Diff 变更行相交，输出结构化 Finding 与完整证据切片；
- **NotFound**：上下文适用且完整检查闭集对象后未命中风险条件（包括显式安全形态、收紧方向或排除路径）；
- **Unanalyzed**：未解析自定义框架基类或适用上下文缺失时记 `missing_framework_context`；动态变量、解包或切片截断时记 `unsupported_structure_details`；无相关节点时记 `context_not_established`。

### 构造样例

- **正例 / 反例 / 退避边界**：已固化至端到端闭集黄金基准 `backend/prisk/evaluation/golden_benchmark.py`（`api.drf_pagination_disabled.positive` / `.negative` / `.unanalyzed`）与单元测试 `backend/tests/domain/rules/test_drf_expansion_rules.py`。

## 5. 理论与项目依据

- OWASP API Security Top 10:2023 API4 Unrestricted Resource Consumption
- Django REST Framework Documentation: Pagination - Setting pagination per-view
- MITRE CWE-770: Allocation of Resources Without Limits or Throttling

## 6. 限制与反例

- 可能误报：数据量天然受限的静态枚举或小配置表视图可能有合理理由禁用分页。
- 可能漏报：通过重写 paginate_queryset() 返回 None 或覆盖 list() 不调用分页逻辑不会命中。
- Python 动态特性限制：pagination_class 指向函数调用或条件表达式时记为 Unanalyzed。
- 规则不判断：不估算生产表行数，也不判定接口必然发生 OOM。
- 必须人工复核的上下文：需结合目标表数据规模、过滤条件与调用频率确认是否需要恢复分页或限制返回上限。

## 7. 有效性计划

| 字段 | 内容 |
| --- | --- |
| 验证义务 | `literature_inherited` |
| 验证方法 | Task 044 单元测试与端到端闭集黄金基准（正例/反例/退避）。 |
| 数据集 | Task 044 闭集黄金基准测试套件。 |
| 判定依据 | 规则卡片三态定义与黄金基准预期。 |
| 指标 | 闭集黄金基准通过率、证据切片完整率 |
| 验收标准 | 正例/反例/Unanalyzed 全部通过且三方契约一致。 |
| 未解决问题 | 真实项目触发率与小表白名单需求待后续实证观察。 |
