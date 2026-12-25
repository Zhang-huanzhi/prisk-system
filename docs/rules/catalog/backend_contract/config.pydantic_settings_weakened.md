# 规则说明卡片：`config.pydantic_settings_weakened`

> 本卡片同时服务于工程登记和研究追溯。生命周期为 `implemented`（Task 060 通过 `PackManifest` 接入 `pydantic` 规则包、单元测试与端到端闭集黄金基准，待公开 FastAPI 仓库实证后评估晋升 `validated`）。

## 1. 基础信息

| 字段 | 内容 |
| --- | --- |
| 规则 ID | `config.pydantic_settings_weakened` |
| 规则名称 | Pydantic BaseSettings 安全配置默认值放宽 |
| 版本 | `v1` |
| 规则阵营 | `backend_contract` |
| 生命周期 | `implemented` |
| 负责人 | `Prisk-System` |

## 2. 分类标签

| 字段 | 内容 |
| --- | --- |
| 风险性质 | `external_impact` |
| 适用范围 | Python、Pydantic、pydantic-settings（Rule Pack：`pydantic`；质量属性：`security`；破坏性：`none`） |
| 依赖层级 | `framework` |
| 分析目标层 | `ast_syntax`，`diff_delta` |
| 证据呈现形态 | `code_slice`，`symbol_pair` |
| 严重度 | `High` |
| 一票抬升 | `false` |
| 一票抬升条件 | `null` |

## 3. 为什么制定

### 观察到的工程问题

在 Pydantic BaseSettings 子类中放宽安全敏感配置项的默认值（如开启 debug=True、关闭 cookie_secure=False、app_env 由 prod 回退为 dev、CORS 允许 '*' 或为 secret_key 添加硬编码默认值）。

### 为什么值得检测

FastAPI 项目普遍通过 pydantic-settings 的 BaseSettings 定义全局运行时配置，不安全的类级默认值会在生产环境漏配环境变量时直接生效。

### 现有规则为什么不能覆盖

既有 Django 敏感配置规则仅扫描模块顶层大写常量，不解析 BaseSettings 类的类型注解与 Field(default=...) 字段。

### 研究或工程价值

在 pydantic-settings 配置体系补齐方向敏感（仅放宽触发、收紧放行）的安全默认值审查。

## 4. 检测定义

### 比较单位

Pydantic BaseSettings 子类中的单个安全敏感字段及其默认值（含 Field(default=...)）。

### 适用性

适用范围：Python、Pydantic、pydantic-settings。归属规则包 `pydantic`（依赖层级 `framework`），仅在激活 `pydantic` 规则包时参与评估，未激活时归入 `excluded_by_stack` 而非 `Unanalyzed`。

### 闭集

基类闭集 BaseSettings（含跨文件解析）；配置项闭集覆盖 debug/testing/allow_insecure*/skip_auth*/disable_auth*（True 触发）、cookie_secure/cookie_httponly/verify_ssl/tls_verify/https_only/csrf_enabled/auth_enabled（False 触发）、app_env/env/environment（生产→开发回退）、cors_allow_origins/allowed_origins/allowed_hosts（含 '*'）、secret_key/jwt_secret/signing_key（新增硬编码默认字符串）。

### 触发条件

BaseSettings 新增或变更安全敏感配置默认值为不安全态（debug/skip_auth=True、cookie_secure/verify_ssl=False、env 从生产态回退开发态、origins 含 '*'、secret_key 新增硬编码默认字符串）时触发 Hit。

### 触发特征

- `pydantic_settings_resolved`：`source` 为 变更类直接或跨文件继承自 BaseSettings；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。
- `security_default_weakened`：`source` 为 敏感配置项默认值朝不安全方向放宽；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。

### 不触发条件

收紧方向（如 debug: True → False、cookie_secure: False → True）、保持必填无默认值、普通非安全配置项或测试文件。

### 输入

base/head Python AST、跨文件基类解析、三点 Diff。

### Finding

config.pydantic_settings_weakened Finding，包含配置类名、被放宽配置明细、严重度 High 与证据切片。

### 证据位置

file path、class node、changed lines。

### 上下文切片

展示 BaseSettings 类定义切片。

### 影响类型

`external_impact`。

### 规则终态

- **Hit**：满足触发闭集且与 Diff 变更行相交，输出结构化 Finding 与完整证据切片；
- **NotFound**：上下文适用且完整检查闭集对象后未命中风险条件（包括显式安全形态、收紧方向或排除路径）；
- **Unanalyzed**：未解析自定义框架基类记 `missing_framework_context`；动态变量、解包或切片截断记 `unsupported_structure_details`；变更未触及适用上下文记 `context_not_established`。

### 构造样例

- **正例 / 反例 / 退避边界**：已固化至端到端闭集黄金基准 `backend/prisk/evaluation/golden_benchmark.py`（`config.pydantic_settings_weakened.positive` / `.negative` / `.unanalyzed`）与单元测试 `backend/tests/domain/rules/test_pydantic_pack.py`。

## 5. 理论与项目依据

- Pydantic Settings Documentation: BaseSettings & Environment Variable Precedence
- OWASP API Security Top 10:2023 API8 Security Misconfiguration
- MITRE CWE-1188: Initialization of a Resource with an Insecure Default

## 6. 限制与反例

- 可能误报：专用于本地开发环境的 DevSettings 子类若未通过测试路径隔离仍会触发复核线索。
- 可能漏报：在 .env 部署文件、Docker Compose 或运行期覆盖环境变量导致的配置弱化不在 Python 源码 AST 范围内。
- Python 动态特性限制：安全配置默认值使用动态函数调用或外部表达式无法静态求值时记为 Unanalyzed。
- 规则不判断：不读取生产部署环境的实际环境变量覆盖情况。
- 必须人工复核的上下文：需确认生产部署是否强制注入安全环境变量，以及默认值是否应保持 Fail-Closed（安全收紧或必填无默认）。

## 7. 有效性计划

| 字段 | 内容 |
| --- | --- |
| 验证义务 | `literature_inherited` |
| 验证方法 | Task 060 单元测试与端到端闭集黄金基准（正例/反例/退避）。 |
| 数据集 | Task 060 闭集黄金基准测试套件与 Pydantic 规则包单元测试。 |
| 判定依据 | 规则卡片三态定义与黄金基准预期。 |
| 指标 | 闭集黄金基准通过率、证据切片完整率 |
| 验收标准 | 正例/反例/Unanalyzed 全部通过且三方契约一致。 |
| 未解决问题 | 真实 FastAPI 仓库中 BaseSettings 本地默认值的合理区分策略待实证评估。 |
