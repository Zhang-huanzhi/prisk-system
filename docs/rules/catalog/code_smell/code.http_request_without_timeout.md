# 规则说明卡片：`code.http_request_without_timeout`

> 本卡片同时服务于工程登记和研究追溯。生命周期为 `validated`（Task 044 落地检测器与闭集黄金测试，Task 046 经三仓 240 条隔离真实 PR 切片实证 2 PR / 2 条命中零误报晋升）。

## 1. 基础信息

| 字段 | 内容 |
| --- | --- |
| 规则 ID | `code.http_request_without_timeout` |
| 规则名称 | 外部 HTTP 请求缺少超时配置 |
| 版本 | `v1` |
| 规则阵营 | `code_smell` |
| 生命周期 | `validated` |
| 负责人 | `Prisk-System` |

## 2. 分类标签

| 字段 | 内容 |
| --- | --- |
| 风险性质 | `pr_intrinsic` |
| 适用范围 | Python |
| 依赖层级 | `language` |
| 分析目标层 | `ast_syntax`，`diff_delta` |
| 证据呈现形态 | `code_slice`，`symbol_pair` |
| 严重度 | `High` |
| 一票抬升 | `false` |
| 一票抬升条件 | `null` |

## 3. 为什么制定

### 观察到的工程问题

在生产代码中调用 requests.* 或 urllib.request.urlopen 未传 timeout 参数（或显式 timeout=None），或 httpx.* 显式传入 timeout=None。

### 为什么值得检测

requests 与 urllib 默认无超时限制，外部服务抖动或网络黑洞会导致同步后端（Gunicorn/uWSGI）工作线程永久阻塞，迅速打满连接池引发级联 502 雪崩。

### 现有规则为什么不能覆盖

code.unmanaged_open 仅关注本地文件 open() 关闭，未覆盖外部网络请求无超时阻塞风险。

### 研究或工程价值

精准区分 requests/urllib（缺省即无超时）与 httpx（默认 5s，仅显式 timeout=None 报警），在日常 PR 中高价值且低误报。

## 4. 检测定义

### 比较单位

非测试路径中新增或修改的 requests.(get|post|put|patch|delete|head|options|request)、urllib.request.urlopen / urlopen 与 httpx.* 调用。

### 适用性

适用范围：Python。依赖层级 `language`，结合 Task 043 零配置基类解析或严格局部 AST 闭集判定，不依赖类名后缀猜测。

### 闭集

触发特征与闭集枚举详见下方「触发特征」，闭集之外的动态表达式或未解析基类按三态原则退避为 `Unanalyzed`。

### 触发条件

满足以下任一条件时触发 Hit：① requests.* / urlopen 未传 timeout 且无 **kwargs，或显式传 timeout=None；② httpx.* 显式传 timeout=None。

### 触发特征

- `http_client_callee`：`source` 为requests.* / httpx.* / urllib.request.urlopen / urlopen 调用闭集；`value_type` 为 `enum`；`operator` 为 `contains`；`threshold` 为 `['requests', 'httpx', 'urllib']`；`required` 为 `true`。
- `unbounded_timeout`：`source` 为missing（requests/urllib）或 explicit_none（全部客户端）；`value_type` 为 `enum`；`operator` 为 `contains`；`threshold` 为 `['missing', 'explicit_none']`；`required` 为 `true`。

### 不触发条件

传入有效 timeout 数值/元组/变量；httpx.* 省略 timeout（默认 5.0s）；测试文件路径。

### 输入

head Python AST、路径分类、三点 Diff。

### Finding

code.http_request_without_timeout Finding，包含调用名、客户端类型、超时状态与证据切片。

### 证据位置

file path、call node、added lines。

### 上下文切片

展示缺少超时或 timeout=None 的 HTTP 调用切片。

### 影响类型

`pr_intrinsic_risk`。

### 规则终态

- **Hit**：满足触发闭集且与 Diff 变更行相交，输出结构化 Finding 与完整证据切片；
- **NotFound**：上下文适用且完整检查闭集对象后未命中风险条件（包括显式安全形态、收紧方向或排除路径）；
- **Unanalyzed**：未解析自定义框架基类或适用上下文缺失时记 `missing_framework_context`；动态变量、解包或切片截断时记 `unsupported_structure_details`；无相关节点时记 `context_not_established`。

### 构造样例

- **正例 / 反例 / 退避边界**：已固化至端到端闭集黄金基准 `backend/prisk/evaluation/golden_benchmark.py`（`code.http_request_without_timeout.positive` / `.negative` / `.unanalyzed`）与单元测试 `backend/tests/domain/rules/test_drf_expansion_rules.py`。

## 5. 理论与项目依据

- Requests Official Documentation: Timeouts (Nearly all production code should use timeout)
- Python Standard Library Documentation: urllib.request.urlopen (timeout parameter)
- Bandit B113: request_without_timeout & MITRE CWE-400: Uncontrolled Resource Consumption

## 6. 限制与反例

- 可能误报：流式下载或长轮询任务可能有意设置无读取超时（但通常仍应配置连接超时）。
- 可能漏报：通过自定义封装 session 实例（如 self.client.get(url)）或 aiohttp 发起的请求不在本规则字面闭集内。
- Python 动态特性限制：使用 **kwargs 传递参数导致无法确认是否含 timeout 时记为 Unanalyzed。
- 规则不判断：不评估所填 timeout 数值是否过长，也不判断网络调用是否在异步队列中执行。
- 必须人工复核的上下文：需结合上游 SLA 为调用显式设置连接与读取超时（如 timeout=(3, 10)）。

## 7. 有效性计划

| 字段 | 内容 |
| --- | --- |
| 验证义务 | `literature_inherited` |
| 验证方法 | Task 044 单元测试与端到端闭集黄金基准（正例/反例/退避）。 |
| 数据集 | Task 044 闭集黄金基准测试套件。 |
| 判定依据 | 规则卡片三态定义与黄金基准预期。 |
| 指标 | 闭集黄金基准通过率、证据切片完整率 |
| 验收标准 | 正例/反例/Unanalyzed 全部通过且三方契约一致。 |
| 未解决问题 | 真实仓命中频次待后续实证统计。 |
