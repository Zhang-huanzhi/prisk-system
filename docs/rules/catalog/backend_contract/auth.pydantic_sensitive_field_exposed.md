# 规则说明卡片：`auth.pydantic_sensitive_field_exposed`

> 本卡片同时服务于工程登记和研究追溯。生命周期为 `implemented`（Task 060 通过 `PackManifest` 接入 `pydantic` 规则包、单元测试与端到端闭集黄金基准，待公开 FastAPI 仓库实证后评估晋升 `validated`）。

## 1. 基础信息

| 字段 | 内容 |
| --- | --- |
| 规则 ID | `auth.pydantic_sensitive_field_exposed` |
| 规则名称 | Pydantic 响应模型暴露敏感字段 |
| 版本 | `v1` |
| 规则阵营 | `backend_contract` |
| 生命周期 | `implemented` |
| 负责人 | `Prisk-System` |

## 2. 分类标签

| 字段 | 内容 |
| --- | --- |
| 风险性质 | `external_impact` |
| 适用范围 | Python、Pydantic（Rule Pack：`pydantic`；质量属性：`security`；破坏性：`none`） |
| 依赖层级 | `framework` |
| 分析目标层 | `ast_syntax`，`diff_delta` |
| 证据呈现形态 | `code_slice` |
| 严重度 | `High` |
| 一票抬升 | `false` |
| 一票抬升条件 | `null` |

## 3. 为什么制定

### 观察到的工程问题

被路由 response_model 引用或具有响应语义命名（*Response/*Out/*Public/*Read 等）的 Pydantic BaseModel 新增暴露了密码、哈希、密钥或 Token 等敏感字段，且未配置 Field(exclude=True)。

### 为什么值得检测

响应模型直接决定接口序列化输出内容，在出参模型中误加 hashed_password、secret_key 或 refresh_token 会将核心凭据直接下发给前端客户端。

### 现有规则为什么不能覆盖

既有硬编码密钥规则仅检测字面量赋值，无法识别响应模型 Schema 层面暴露敏感字段名的风险。

### 研究或工程价值

结合同文件 response_model 泛型引用（含 Page[UserOut]）与响应语义命名，同时自动放行请求入参模型（*Create/*Request）与 Field(exclude=True)。

## 4. 检测定义

### 比较单位

响应语义 Pydantic BaseModel 子类的单个字段声明。

### 适用性

适用范围：Python、Pydantic。归属规则包 `pydantic`（依赖层级 `framework`），仅在激活 `pydantic` 规则包时参与评估，未激活时归入 `excluded_by_stack` 而非 `Unanalyzed`。

### 闭集

响应语义闭集：同文件 response_model=... 表达式引用（含泛型解包）或后缀 {Response, Out, Output, DTO, Read, Public, View}；敏感字段闭集 {password, hashed_password, password_hash, passwd, pwd, secret, secret_key, api_secret, client_secret, private_key, access_token, refresh_token, auth_token, session_token, id_token, token, salt, ssn}（排除 has_/is_/count/type/expires 等安全修饰词）。

### 触发条件

响应语义 BaseModel 新增位于敏感字段名闭集（password/hashed_password/secret/private_key/token/salt/ssn 等）的字段，且未声明 Field(..., exclude=True) 时触发 Hit。

### 触发特征

- `response_semantic_model`：`source` 为 类被同文件 response_model 引用或类名以 Response/Out/Output/DTO/Read/Public/View 结尾；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。
- `sensitive_field_not_excluded`：`source` 为 新增敏感字段闭集字段且无 Field(exclude=True)；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。

### 不触发条件

请求入参模型（如 UserCreate/LoginRequest 且未被 response_model 引用）、已配置 Field(exclude=True)、状态标志/计数类安全字段（如 has_password/token_type/token_expires_at）。

### 输入

base/head Python AST、模块装饰器引用清单、三点 Diff。

### Finding

auth.pydantic_sensitive_field_exposed Finding，包含模型名、暴露敏感字段清单、严重度 High 与证据切片。

### 证据位置

file path、class node、changed lines。

### 上下文切片

展示响应 Pydantic 模型定义切片。

### 影响类型

`external_impact`。

### 规则终态

- **Hit**：满足触发闭集且与 Diff 变更行相交，输出结构化 Finding 与完整证据切片；
- **NotFound**：上下文适用且完整检查闭集对象后未命中风险条件（包括显式安全形态、收紧方向或排除路径）；
- **Unanalyzed**：未解析自定义框架基类记 `missing_framework_context`；动态变量、解包或切片截断记 `unsupported_structure_details`；变更未触及适用上下文记 `context_not_established`。

### 构造样例

- **正例 / 反例 / 退避边界**：已固化至端到端闭集黄金基准 `backend/prisk/evaluation/golden_benchmark.py`（`auth.pydantic_sensitive_field_exposed.positive` / `.negative` / `.unanalyzed`）与单元测试 `backend/tests/domain/rules/test_pydantic_pack.py`。

## 5. 理论与项目依据

- OWASP API Security Top 10:2023 API3 Broken Object Property Level Authorization
- Pydantic V2 Documentation: Serialization - Field(exclude=True)
- MITRE CWE-200: Exposure of Sensitive Information to an Unauthorized Actor

## 6. 限制与反例

- 可能误报：专门的 OAuth 登录换票接口响应模型（如 TokenResponse 返回 access_token）属于预期行为，需人工确认接口用途。
- 可能漏报：跨文件被 response_model 引用但类名不含响应后缀的模型（如 UserSchema 在另一文件被挂载为 response_model）不会被本单文件规则识别。
- Python 动态特性限制：未解析第三方自定义基类记为 Unanalyzed（missing_framework_context）；类切片截断记 unsupported_structure_details。
- 规则不判断：不判断该接口是否为合法的登录颁证端点。
- 必须人工复核的上下文：需确认敏感字段是否应从响应模型删除或通过 Field(exclude=True) 屏蔽序列化。

## 7. 有效性计划

| 字段 | 内容 |
| --- | --- |
| 验证义务 | `literature_inherited` |
| 验证方法 | Task 060 单元测试与端到端闭集黄金基准（正例/反例/退避）。 |
| 数据集 | Task 060 闭集黄金基准测试套件与 Pydantic 规则包单元测试。 |
| 判定依据 | 规则卡片三态定义与黄金基准预期。 |
| 指标 | 闭集黄金基准通过率、证据切片完整率 |
| 验收标准 | 正例/反例/Unanalyzed 全部通过且三方契约一致。 |
| 未解决问题 | 登录颁票类 TokenResponse 在真实仓中的提示频次待实证统计。 |
