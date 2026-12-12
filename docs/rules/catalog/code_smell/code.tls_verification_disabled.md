# 规则说明卡片：`code.tls_verification_disabled`

> 本卡片同时服务于工程登记和研究追溯。生命周期为 `implemented`（Task 044 接入检测器与闭集黄金测试）；未经过独立大规模真实 PR 实证前不标 `validated`。

## 1. 基础信息

| 字段 | 内容 |
| --- | --- |
| 规则 ID | `code.tls_verification_disabled` |
| 规则名称 | 显式禁用 TLS 证书校验 |
| 版本 | `v1` |
| 规则阵营 | `code_smell` |
| 生命周期 | `implemented` |
| 负责人 | `Prisk-System` |

## 2. 分类标签

| 字段 | 内容 |
| --- | --- |
| 风险性质 | `external_impact` |
| 适用范围 | Python |
| 依赖层级 | `language` |
| 分析目标层 | `ast_syntax`，`diff_delta` |
| 证据呈现形态 | `code_slice`，`symbol_pair` |
| 严重度 | `High` |
| 一票抬升 | `false` |
| 一票抬升条件 | `null` |

## 3. 为什么制定

### 观察到的工程问题

在生产代码中显式关闭 HTTPS / TLS 证书校验（requests/httpx verify=False、ssl._create_unverified_context()、check_hostname=False 或 verify_mode=CERT_NONE）。

### 为什么值得检测

联调测试环境自签证书时加入的 verify=False 常被遗漏带入生产代码，使通信暴露于中间人攻击（MITM）与凭据窃取风险。

### 现有规则为什么不能覆盖

既有配置规则仅关注 Cookie Secure 标志，不检测出站 HTTP/SSL 客户端禁用证书校验。

### 研究或工程价值

零误报捕获四类 Python TLS 证书校验关闭写法，补齐传输安全防线。

## 4. 检测定义

### 比较单位

非测试路径中 requests.*/httpx.* 调用的 verify 关键字、ssl._create_unverified_context() 调用，以及 check_hostname / verify_mode 属性赋值。

### 适用性

适用范围：Python。依赖层级 `language`，结合 Task 043 零配置基类解析或严格局部 AST 闭集判定，不依赖类名后缀猜测。

### 闭集

触发特征与闭集枚举详见下方「触发特征」，闭集之外的动态表达式或未解析基类按三态原则退避为 `Unanalyzed`。

### 触发条件

新增或修改的语句出现 verify=False、_create_unverified_context()、check_hostname=False 或 verify_mode=CERT_NONE 时触发 Hit。

### 触发特征

- `tls_disable_form`：`source` 为verify_false / unverified_context / check_hostname_false / cert_none；`value_type` 为 `enum`；`operator` 为 `contains`；`threshold` 为 `['verify_false', 'unverified_context', 'check_hostname_false', 'cert_none']`；`required` 为 `true`。
- `node_changed`：`source` 为节点行范围与三点 Diff 新增行相交且非测试路径；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。

### 不触发条件

verify=True 或 verify='/path/to/ca.pem'；check_hostname=True；verify_mode=CERT_REQUIRED/CERT_OPTIONAL；测试文件路径。

### 输入

head Python AST、路径分类、三点 Diff。

### Finding

code.tls_verification_disabled Finding，包含关闭形态、调用或属性名与证据切片。

### 证据位置

file path、call or attribute assignment node、added lines。

### 上下文切片

展示关闭 TLS 证书校验的调用或赋值语句。

### 影响类型

`external_impact`。

### 规则终态

- **Hit**：满足触发闭集且与 Diff 变更行相交，输出结构化 Finding 与完整证据切片；
- **NotFound**：上下文适用且完整检查闭集对象后未命中风险条件（包括显式安全形态、收紧方向或排除路径）；
- **Unanalyzed**：未解析自定义框架基类或适用上下文缺失时记 `missing_framework_context`；动态变量、解包或切片截断时记 `unsupported_structure_details`；无相关节点时记 `context_not_established`。

### 构造样例

- **正例 / 反例 / 退避边界**：已固化至端到端闭集黄金基准 `backend/prisk/evaluation/golden_benchmark.py`（`code.tls_verification_disabled.positive` / `.negative` / `.unanalyzed`）与单元测试 `backend/tests/domain/rules/test_drf_expansion_rules.py`。

## 5. 理论与项目依据

- MITRE CWE-295: Improper Certificate Validation
- OWASP Top 10:2021 A02 Cryptographic Failures
- Bandit B501: request_with_no_cert_validation & Python ssl Documentation

## 6. 限制与反例

- 可能误报：内网设备管理（如带外 BMC/自签硬件接口）可能有意提供关闭校验开关，需人工复核并优先配置自定义 CA。
- 可能漏报：通过环境变量 CURL_CA_BUNDLE 或封装实例 session.verify = False（非 check_hostname/verify_mode）不会命中。
- Python 动态特性限制：verify= 或 check_hostname= 绑定动态变量时记为 Unanalyzed。
- 规则不判断：不判断目标地址是否位于受控内网，也不确认中间人攻击已发生。
- 必须人工复核的上下文：需确认是否遗留调试代码，或应改为传入受信任 CA 证书路径。

## 7. 有效性计划

| 字段 | 内容 |
| --- | --- |
| 验证义务 | `literature_inherited` |
| 验证方法 | Task 044 单元测试与端到端闭集黄金基准（正例/反例/退避）。 |
| 数据集 | Task 044 闭集黄金基准测试套件。 |
| 判定依据 | 规则卡片三态定义与黄金基准预期。 |
| 指标 | 闭集黄金基准通过率、证据切片完整率 |
| 验收标准 | 正例/反例/Unanalyzed 全部通过且三方契约一致。 |
| 未解决问题 | 真实仓中硬件/内网客户端合理禁用校验的比例待实证统计。 |
