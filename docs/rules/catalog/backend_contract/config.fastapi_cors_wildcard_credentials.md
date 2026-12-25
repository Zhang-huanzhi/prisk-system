# 规则说明卡片：`config.fastapi_cors_wildcard_credentials`

> 本卡片同时服务于工程登记和研究追溯。生命周期为 `implemented`（Task 060 通过 `PackManifest` 接入 `fastapi` 规则包、单元测试与端到端闭集黄金基准，待公开 FastAPI 仓库实证后评估晋升 `validated`）。

## 1. 基础信息

| 字段 | 内容 |
| --- | --- |
| 规则 ID | `config.fastapi_cors_wildcard_credentials` |
| 规则名称 | FastAPI CORS 通配符源与凭据同时开启 |
| 版本 | `v1` |
| 规则阵营 | `backend_contract` |
| 生命周期 | `implemented` |
| 负责人 | `Prisk-System` |

## 2. 分类标签

| 字段 | 内容 |
| --- | --- |
| 风险性质 | `external_impact` |
| 适用范围 | Python、FastAPI、Starlette（Rule Pack：`fastapi`；质量属性：`security`；破坏性：`none`） |
| 依赖层级 | `framework` |
| 分析目标层 | `ast_syntax`，`diff_delta` |
| 证据呈现形态 | `code_slice` |
| 严重度 | `Critical` |
| 一票抬升 | `false` |
| 一票抬升条件 | `null` |

## 3. 为什么制定

### 观察到的工程问题

在 app.add_middleware(CORSMiddleware, ...) 或 CORSMiddleware(...) 中同时配置 allow_origins=['*'] 与 allow_credentials=True。

### 为什么值得检测

Starlette/FastAPI 的 CORSMiddleware 在通配符加 allow_credentials=True 组合下会动态回显任意请求 Origin 头并放行 Cookie/Authorization 凭据，等效于允许任意第三方站点代表已登录用户发起跨站认证请求。

### 现有规则为什么不能覆盖

既有 DRF CORS 规则仅检测 Django settings 中的 CORS_ALLOW_ALL_ORIGINS 变量，不覆盖 FastAPI/Starlette 中间件调用。

### 研究或工程价值

直接捕获高危跨域凭证泄露配置，对动态变量传入诚实退避为 Unanalyzed。

## 4. 检测定义

### 比较单位

单条 add_middleware(CORSMiddleware, ...) 或 CORSMiddleware(...) 调用语句。

### 适用性

适用范围：Python、FastAPI、Starlette。归属规则包 `fastapi`（依赖层级 `framework`），仅在激活 `fastapi` 规则包时参与评估，未激活时归入 `excluded_by_stack` 而非 `Unanalyzed`。

### 闭集

调用末段为 CORSMiddleware 或 add_middleware(CORSMiddleware, ...)；仅静态求值 allow_origins 字面量 '*' 与 allow_credentials 布尔字面量 True。

### 触发条件

新增或修改的 CORSMiddleware 配置同时满足 allow_origins 含字面量 '*' 且 allow_credentials 为字面量 True 时触发 Hit。

### 触发特征

- `cors_wildcard_origin`：`source` 为 allow_origins 为 '*' 或含 '*' 字面量的静态容器；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。
- `cors_allow_credentials_true`：`source` 为 allow_credentials 为字面量 True；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。

### 不触发条件

明确域名白名单搭配 allow_credentials=True，或 allow_origins=['*'] 搭配 allow_credentials=False/省略。

### 输入

head Python AST、三点 Diff 新增行。

### Finding

config.fastapi_cors_wildcard_credentials Finding，包含严重度 Critical 与中间件配置证据切片。

### 证据位置

file path、call node、changed lines。

### 上下文切片

展示 CORSMiddleware 注册调用切片。

### 影响类型

`external_impact`。

### 规则终态

- **Hit**：满足触发闭集且与 Diff 变更行相交，输出结构化 Finding 与完整证据切片；
- **NotFound**：上下文适用且完整检查闭集对象后未命中风险条件（包括显式安全形态、收紧方向或排除路径）；
- **Unanalyzed**：未解析自定义框架基类记 `missing_framework_context`；动态变量、解包或切片截断记 `unsupported_structure_details`；变更未触及适用上下文记 `context_not_established`。

### 构造样例

- **正例 / 反例 / 退避边界**：已固化至端到端闭集黄金基准 `backend/prisk/evaluation/golden_benchmark.py`（`config.fastapi_cors_wildcard_credentials.positive` / `.negative` / `.unanalyzed`）与单元测试 `backend/tests/domain/rules/test_fastapi_pack.py`。

## 5. 理论与项目依据

- FastAPI Documentation: CORS (Cross-Origin Resource Sharing) - Wildcards & allow_credentials Warning
- MITRE CWE-942: Permissive Cross-domain Policy with Untrusted Domains
- OWASP API Security Top 10:2023 API8 Security Misconfiguration

## 6. 限制与反例

- 可能误报：仅限本地开发启动脚本且不会部署到生产的 CORS 配置若未区分路径仍会触发复核线索。
- 可能漏报：通过 allow_origin_regex='.*' 搭配 allow_credentials=True 或通过环境变量在运行期注入 ['*'] 不会被静态字面量闭集命中。
- Python 动态特性限制：allow_origins 或 allow_credentials 为外部变量/配置属性表达式时记为 Unanalyzed。
- 规则不判断：不判断网关/反向代理是否已覆盖响应头或该应用是否使用 Cookie/Bearer 认证。
- 必须人工复核的上下文：需确认 allow_origins 是否应收紧为受控域名白名单，或在公开无鉴权接口中关闭 allow_credentials。

## 7. 有效性计划

| 字段 | 内容 |
| --- | --- |
| 验证义务 | `literature_inherited` |
| 验证方法 | Task 060 单元测试与端到端闭集黄金基准（正例/反例/退避）。 |
| 数据集 | Task 060 闭集黄金基准测试套件与 FastAPI 规则包单元测试。 |
| 判定依据 | 规则卡片三态定义与黄金基准预期。 |
| 指标 | 闭集黄金基准通过率、证据切片完整率 |
| 验收标准 | 正例/反例/Unanalyzed 全部通过且三方契约一致。 |
| 未解决问题 | 是否补充 allow_origin_regex='.*' 检测留待真实仓评估后决定。 |
