# 规则说明卡片：`auth.drf_authentication_bypassed`

> 本卡片同时服务于工程登记和研究追溯。生命周期为 `validated`（Task 044 接入检测器与闭集黄金测试；Task 046 在 240 条隔离 DRF PR 上达成 0 误报，并在 InvenTree 2 笔真实生产历史提交中完成真阳性切片实证，同时屏蔽测试路径误报）。

## 1. 基础信息

| 字段 | 内容 |
| --- | --- |
| 规则 ID | `auth.drf_authentication_bypassed` |
| 规则名称 | DRF 视图显式禁用认证 |
| 版本 | `v1` |
| 规则阵营 | `backend_contract` |
| 生命周期 | `validated` |
| 负责人 | `Prisk-System` |

## 2. 分类标签

| 字段 | 内容 |
| --- | --- |
| 风险性质 | `external_impact` |
| 适用范围 | Python、Django REST Framework |
| 依赖层级 | `framework` |
| 分析目标层 | `ast_syntax`，`diff_delta` |
| 证据呈现形态 | `code_slice`，`symbol_pair` |
| 严重度 | `High` |
| 一票抬升 | `false` |
| 一票抬升条件 | `null` |

## 3. 为什么制定

### 观察到的工程问题

在 DRF 视图类、函数视图装饰器或 @action 装饰器中将 authentication_classes 显式设为空列表或空元组。

### 为什么值得检测

开发者常为临时绕过 SessionAuthentication 的 CSRF 校验而清空 authentication_classes，导致整个接口跳过 DRF 认证管线、request.user 恒为匿名用户。

### 现有规则为什么不能覆盖

auth.drf_permission_policy_downgrade 仅检查 permission_classes，不检测 authentication_classes 清空。

### 研究或工程价值

覆盖类属性、@authentication_classes 与 @action 三类 DRF 认证声明面，补齐认证防线。

## 4. 检测定义

### 比较单位

authentication_classes 类属性、@authentication_classes(...) 装饰器及 @action(..., authentication_classes=...)。

### 适用性

适用范围：Python、Django REST Framework。依赖层级 `framework`，结合 Task 043 零配置基类解析或严格局部 AST 闭集判定，不依赖类名后缀猜测。

### 闭集

触发特征与闭集枚举详见下方「触发特征」，闭集之外的动态表达式或未解析基类按三态原则退避为 `Unanalyzed`。

### 触发条件

新增或修改后的 authentication_classes 为空列表 [] 或空元组 ()，且 base 不是空列表/元组时触发 Hit。

### 触发特征

- `authentication_surface`：`source` 为class_attribute / decorator / action_decorator；`value_type` 为 `enum`；`operator` 为 `contains`；`threshold` 为 `['class_attribute', 'decorator', 'action_decorator']`；`required` 为 `true`。
- `empty_policy_list`：`source` 为head 值 AST 为空 List/Tuple 且 base 非空；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。

### 不触发条件

配置非空认证类列表；从空列表恢复为具体认证类；base 原本即为空列表且未变更。

### 输入

base/head Python AST、三点 Diff。

### Finding

auth.drf_authentication_bypassed Finding，包含声明面、前后形态、严重度 High 与证据切片。

### 证据位置

file path、field or decorator node、added lines。

### 上下文切片

展示 authentication_classes 声明切片。

### 影响类型

`external_impact`。

### 规则终态

- **Hit**：满足触发闭集且与 Diff 变更行相交，输出结构化 Finding 与完整证据切片；
- **NotFound**：上下文适用且完整检查闭集对象后未命中风险条件（包括显式安全形态、收紧方向或排除路径）；
- **Unanalyzed**：未解析自定义框架基类或适用上下文缺失时记 `missing_framework_context`；动态变量、解包或切片截断时记 `unsupported_structure_details`；无相关节点时记 `context_not_established`。

### 构造样例

- **正例 / 反例 / 退避边界**：已固化至端到端闭集黄金基准 `backend/prisk/evaluation/golden_benchmark.py`（`auth.drf_authentication_bypassed.positive` / `.negative` / `.unanalyzed`）与单元测试 `backend/tests/domain/rules/test_drf_expansion_rules.py`。

## 5. 理论与项目依据

- OWASP API Security Top 10:2023 API2 Broken Authentication
- Django REST Framework Documentation: Authentication - Setting the authentication scheme
- MITRE CWE-306: Missing Authentication for Critical Function

## 6. 限制与反例

- 可能误报：公开登录、健康检查或 Webhook 验签接口可能有合理理由关闭默认认证。
- 可能漏报：通过自定义认证类始终返回固定用户或重写 get_authenticators() 返回空列表不会被捕获。
- Python 动态特性限制：认证类列表通过变量、函数调用或解包构造时记为 Unanalyzed。
- 规则不判断：不判断接口是否暴露于公网或存在替代鉴权逻辑。
- 必须人工复核的上下文：需确认接口是否确实应匿名访问、是否另有签名/Token 校验，以及是否误用空列表来规避 CSRF。

## 7. 有效性计划

| 字段 | 内容 |
| --- | --- |
| 验证义务 | `literature_inherited` |
| 验证方法 | Task 044 单元测试与端到端闭集黄金基准（正例/反例/退避）。 |
| 数据集 | Task 044 闭集黄金基准测试套件。 |
| 判定依据 | 规则卡片三态定义与黄金基准预期。 |
| 指标 | 闭集黄金基准通过率、证据切片完整率 |
| 验收标准 | 正例/反例/Unanalyzed 全部通过且三方契约一致。 |
| 未解决问题 | 真实仓中合法公开接口（如登录/Webhook）误报比例待实证统计。 |
