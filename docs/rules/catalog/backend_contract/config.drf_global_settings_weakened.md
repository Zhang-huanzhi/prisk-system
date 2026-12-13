# 规则说明卡片：`config.drf_global_settings_weakened`

> 本卡片同时服务于工程登记和研究追溯。生命周期为 `validated`（Task 044 接入检测器与闭集黄金测试；Task 046 在 240 条隔离 DRF PR 上达成 0 误报，并在 InvenTree 真实历史提交 `39672d4e` 中完成 `CORS_ORIGIN_ALLOW_ALL = True` 真阳性切片实证）。

## 1. 基础信息

| 字段 | 内容 |
| --- | --- |
| 规则 ID | `config.drf_global_settings_weakened` |
| 规则名称 | DRF 全局与跨域安全配置放宽 |
| 版本 | `v1` |
| 规则阵营 | `backend_contract` |
| 生命周期 | `validated` |
| 负责人 | `Prisk-System` |

## 2. 分类标签

| 字段 | 内容 |
| --- | --- |
| 风险性质 | `external_impact` |
| 适用范围 | Python、Django、Django REST Framework |
| 依赖层级 | `framework` |
| 分析目标层 | `ast_syntax`，`diff_delta` |
| 证据呈现形态 | `code_slice`，`symbol_pair` |
| 严重度 | `Critical` |
| 一票抬升 | `true` |
| 一票抬升条件 | `REST_FRAMEWORK 中 DEFAULT_PERMISSION_CLASSES 改为包含 AllowAny、空列表/空元组或从已有配置中被移除（证据 gatekeeper_eligible=true）` |

## 3. 为什么制定

### 观察到的工程问题

在 settings 模块中放宽 DRF 全局字典 REST_FRAMEWORK 的默认权限/认证/限流/分页配置，或将 CORS_ALLOW_ALL_ORIGINS / CORS_ORIGIN_ALLOW_ALL 设为 True。

### 为什么值得检测

全局配置影响全站所有未显式覆写的 API 视图；尤其是移除或降级 DEFAULT_PERMISSION_CLASSES（DRF 自身默认为 AllowAny）会瞬间使未单独声明权限的接口全部匿名暴露。

### 现有规则为什么不能覆盖

config.django_sensitive_settings_changed 仅覆盖 Django 7 项传统部署设置，完全未覆盖 DRF 全局设置与 CORS 放宽。

### 研究或工程价值

补齐 DRF 全局配置方向性检测，并对全局默认权限降级实施精准条件门控的 Gatekeeper 一票抬升。

## 4. 检测定义

### 比较单位

模块顶层 REST_FRAMEWORK 字典赋值、REST_FRAMEWORK['...'] 下标赋值，以及模块顶层 CORS_ALLOW_ALL_ORIGINS / CORS_ORIGIN_ALLOW_ALL 赋值。

### 适用性

适用范围：Python、Django、Django REST Framework。依赖层级 `framework`，结合 Task 043 零配置基类解析或严格局部 AST 闭集判定，不依赖类名后缀猜测。

### 闭集

触发特征与闭集枚举详见下方「触发特征」，闭集之外的动态表达式或未解析基类按三态原则退避为 `Unanalyzed`。

### 触发条件

受控项向放宽/关闭方向变更时触发 Hit：① DEFAULT_PERMISSION_CLASSES 含 AllowAny、为空或被移除（触发 Gatekeeper）；② DEFAULT_AUTHENTICATION_CLASSES 为空或被移除；③ DEFAULT_THROTTLE_CLASSES 为空或被移除；④ DEFAULT_PAGINATION_CLASS 为 None 或被移除；⑤ CORS_ALLOW_ALL_ORIGINS / CORS_ORIGIN_ALLOW_ALL 变为 True。

### 触发特征

- `drf_or_cors_setting`：`source` 为模块顶层 REST_FRAMEWORK 四个受控键或 CORS_ALLOW_ALL_ORIGINS / CORS_ORIGIN_ALLOW_ALL；`value_type` 为 `enum`；`operator` 为 `contains`；`threshold` 为 `['DEFAULT_PERMISSION_CLASSES', 'DEFAULT_AUTHENTICATION_CLASSES', 'DEFAULT_THROTTLE_CLASSES', 'DEFAULT_PAGINATION_CLASS', 'CORS_ALLOW_ALL_ORIGINS', 'CORS_ORIGIN_ALLOW_ALL']`；`required` 为 `true`。
- `weakened_direction`：`source` 为base/head 方向对比呈放宽、清空或移除；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。

### 不触发条件

向收紧方向修改（如启用 IsAuthenticated、配置分页/限流、CORS 设为 False）；修改无关 DRF 键（如 DATETIME_FORMAT）。

### 输入

base/head Python AST（含大字典未截断切片与 setting_subscript 节点）、三点 Diff。

### Finding

config.drf_global_settings_weakened Finding，包含设置名、受控键、方向与 gatekeeper_eligible 标记。

### 证据位置

file path、field or setting_subscript node、changed lines。

### 上下文切片

展示 REST_FRAMEWORK 或 CORS 配置变更切片。

### 影响类型

`external_impact`。

### 规则终态

- **Hit**：满足触发闭集且与 Diff 变更行相交，输出结构化 Finding 与完整证据切片；
- **NotFound**：上下文适用且完整检查闭集对象后未命中风险条件（包括显式安全形态、收紧方向或排除路径）；
- **Unanalyzed**：未解析自定义框架基类或适用上下文缺失时记 `missing_framework_context`；动态变量、解包或切片截断时记 `unsupported_structure_details`；无相关节点时记 `context_not_established`。

### 构造样例

- **正例 / 反例 / 退避边界**：已固化至端到端闭集黄金基准 `backend/prisk/evaluation/golden_benchmark.py`（`config.drf_global_settings_weakened.positive` / `.negative` / `.unanalyzed`）与单元测试 `backend/tests/domain/rules/test_drf_expansion_rules.py`。

## 5. 理论与项目依据

- Django REST Framework Documentation: Settings - DEFAULT_PERMISSION_CLASSES, DEFAULT_AUTHENTICATION_CLASSES, DEFAULT_THROTTLE_CLASSES, DEFAULT_PAGINATION_CLASS
- OWASP API Security Top 10:2023 API8 Security Misconfiguration
- django-cors-headers Documentation: CORS_ALLOW_ALL_ORIGINS

## 6. 限制与反例

- 可能误报：仅用于本地开发或测试环境的独立 settings_dev.py 可能有意放宽配置。
- 可能漏报：通过环境变量拼装字典、REST_FRAMEWORK.update(...) 或跨文件动态合并不会命中。
- Python 动态特性限制：字典含 **解包、动态键名或非字面量值时记为 Unanalyzed。
- 规则不判断：不判断当前配置文件是否作为生产 DJANGO_SETTINGS_MODULE 加载。
- 必须人工复核的上下文：需确认配置所属部署环境，并核查权限/认证/限流/分页/CORS 放宽是否符合安全基线。

## 7. 有效性计划

| 字段 | 内容 |
| --- | --- |
| 验证义务 | `literature_inherited` |
| 验证方法 | Task 044 单元测试与端到端闭集黄金基准（含 Gatekeeper 精准门控用例）。 |
| 数据集 | Task 044 闭集黄金基准测试套件。 |
| 判定依据 | 规则卡片三态定义与黄金基准预期。 |
| 指标 | 闭集黄金基准通过率、Gatekeeper 条件门控准确率 |
| 验收标准 | 正例/反例/Unanalyzed 与 Gatekeeper 用例全部通过且三方契约一致。 |
| 未解决问题 | 多环境 settings 路径区分策略待后续实证评估。 |
