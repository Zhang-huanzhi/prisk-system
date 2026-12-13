# 规则说明卡片：`code.unsafe_subprocess_or_deserialization`

> 本卡片同时服务于工程登记和研究追溯。生命周期为 `validated`（Task 044 接入检测器与闭集黄金测试；Task 046 在 240 条隔离 DRF PR 上达成 0 误报，并在 NetBox、DefectDojo、InvenTree 4 笔真实历史提交中覆盖 `yaml.load`、`pickle.loads` 与 `subprocess.*(shell=True)` 全三类真阳性切片实证）。

## 1. 基础信息

| 字段 | 内容 |
| --- | --- |
| 规则 ID | `code.unsafe_subprocess_or_deserialization` |
| 规则名称 | 危险命令执行或不安全反序列化 |
| 版本 | `v1` |
| 规则阵营 | `code_smell` |
| 生命周期 | `validated` |
| 负责人 | `Prisk-System` |

## 2. 分类标签

| 字段 | 内容 |
| --- | --- |
| 风险性质 | `external_impact` |
| 适用范围 | Python |
| 依赖层级 | `language` |
| 分析目标层 | `ast_syntax`，`diff_delta` |
| 证据呈现形态 | `code_slice`，`symbol_pair` |
| 严重度 | `Critical` |
| 一票抬升 | `false` |
| 一票抬升条件 | `null` |

## 3. 为什么制定

### 观察到的工程问题

在生产代码中调用 subprocess.*(..., shell=True)、os.system/os.popen、pickle/marshal/shelve 反序列化，或未指定安全 Loader 的 yaml.load。

### 为什么值得检测

命令注入（CWE-78）与不安全反序列化（CWE-502）是 Python 后端最高危的两类远程代码执行（RCE）漏洞来源，在真实后端工程中比 eval/exec 更常见。

### 现有规则为什么不能覆盖

code.dynamic_execution 仅覆盖直接名称 eval/exec，不覆盖 Shell 命令执行与不安全反序列化原语。

### 研究或工程价值

补全 Python 后端高危 RCE 静态防线，同时排除安全用法（shell=False、yaml.safe_load、SafeLoader）与测试文件。

## 4. 检测定义

### 比较单位

非测试路径中新增或修改的 subprocess.*、os.system/os.popen、pickle/cPickle/marshal load(s)、shelve.open 与 yaml.load/load_all 调用。

### 适用性

适用范围：Python。依赖层级 `language`，结合 Task 043 零配置基类解析或严格局部 AST 闭集判定，不依赖类名后缀猜测。

### 闭集

触发特征与闭集枚举详见下方「触发特征」，闭集之外的动态表达式或未解析基类按三态原则退避为 `Unanalyzed`。

### 触发条件

满足以下任一条件时触发 Hit：① subprocess.(run|Popen|call|check_call|check_output) 传 shell=True；② os.system / os.popen；③ pickle/cPickle/_pickle/marshal 的 load/loads 或 shelve.open；④ yaml.load/load_all 缺少 Loader 或使用非安全 Loader（不在 SafeLoader/CSafeLoader/BaseLoader/CBaseLoader 中）。

### 触发特征

- `hazard_kind`：`source` 为subprocess_shell_true / os_shell_call / unsafe_deserialization / unsafe_yaml_load / unsafe_yaml_loader；`value_type` 为 `enum`；`operator` 为 `contains`；`threshold` 为 `['subprocess_shell_true', 'os_shell_call', 'unsafe_deserialization', 'unsafe_yaml_load', 'unsafe_yaml_loader']`；`required` 为 `true`。
- `call_changed`：`source` 为调用节点行范围与新增行相交且非测试路径；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。

### 不触发条件

subprocess.run([...])（省略 shell 或 shell=False）；yaml.safe_load / yaml.safe_load_all；yaml.load(..., Loader=SafeLoader/CSafeLoader/BaseLoader)；测试文件路径。

### 输入

head Python AST、路径分类、三点 Diff。

### Finding

code.unsafe_subprocess_or_deserialization Finding，包含调用名、hazard_kind、严重度 Critical 与证据切片。

### 证据位置

file path、call node、added lines。

### 上下文切片

展示危险命令执行或不安全反序列化调用切片。

### 影响类型

`external_impact`。

### 规则终态

- **Hit**：满足触发闭集且与 Diff 变更行相交，输出结构化 Finding 与完整证据切片；
- **NotFound**：上下文适用且完整检查闭集对象后未命中风险条件（包括显式安全形态、收紧方向或排除路径）；
- **Unanalyzed**：未解析自定义框架基类或适用上下文缺失时记 `missing_framework_context`；动态变量、解包或切片截断时记 `unsupported_structure_details`；无相关节点时记 `context_not_established`。

### 构造样例

- **正例 / 反例 / 退避边界**：已固化至端到端闭集黄金基准 `backend/prisk/evaluation/golden_benchmark.py`（`code.unsafe_subprocess_or_deserialization.positive` / `.negative` / `.unanalyzed`）与单元测试 `backend/tests/domain/rules/test_drf_expansion_rules.py`。

## 5. 理论与项目依据

- MITRE CWE-78: Improper Neutralization of Special Elements used in an OS Command
- MITRE CWE-502: Deserialization of Untrusted Data
- Python Standard Library Documentation: subprocess Security Considerations & pickle Warning
- Bandit B602/B605/B301/B506 (subprocess_popen_with_shell_equals_true, start_process_with_a_shell, pickle, yaml_load)

## 6. 限制与反例

- 可能误报：运维脚本执行硬编码固定命令或反序列化完全受信内部缓存文件仍会命中，需人工复核输入边界。
- 可能漏报：通过 from os import system 裸名导入、自定义别名包装或第三方反序列化库（如 dill/cloudpickle）不在当前模块前缀闭集内。
- Python 动态特性限制：subprocess 的 shell= 或 yaml.load 的 Loader= 传动态变量或 **kwargs 时记为 Unanalyzed。
- 规则不判断：不做跨函数污点分析，不判定输入是否来自不可信外部来源。
- 必须人工复核的上下文：需核查参数来源是否受外部输入控制，并优先替换为参数列表 subprocess(..., shell=False) 与 JSON / yaml.safe_load。

## 7. 有效性计划

| 字段 | 内容 |
| --- | --- |
| 验证义务 | `literature_inherited` |
| 验证方法 | Task 044 单元测试与端到端闭集黄金基准（正例/反例/退避）。 |
| 数据集 | Task 044 闭集黄金基准测试套件。 |
| 判定依据 | 规则卡片三态定义与黄金基准预期。 |
| 指标 | 闭集黄金基准通过率、证据切片完整率 |
| 验收标准 | 正例/反例/Unanalyzed 全部通过且三方契约一致。 |
| 未解决问题 | 是否将本规则进一步纳入 Gatekeeper 留待真实仓命中统计后复评。 |
