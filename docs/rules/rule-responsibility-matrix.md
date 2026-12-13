# 规则责任矩阵

“文献继承类”表示规则思想有可追溯的权威依据，不表示检测器实现免于测试，也不免除本项目的闭集验证与真实项目噪点体检。验证义务按具体规则确定，不与规则阵营一刀切绑定；文献或官方文档仅覆盖问题机制本身，不替本项目证明检测器代码写对或误报可控。

| 规则阵营 | 典型内容 | 危害/机制依据（论文责任） | 工程验证责任 |
| --- | --- | --- | --- |
| `code_smell`（文献继承类，12 条） | 吞异常、裸异常、动态执行、硬编码凭据、资源未释放、深层控制流、全局可变状态、生产断言、可变默认参数、外部请求缺超时、禁用 TLS 校验、危险子进程/反序列化 | 引用 CWE、OWASP、PEP、Python 官方文档或主流静态分析工具共识，说明问题本身为何值得关注 | 1. 端到端闭集黄金验证集证明检测器严格按卡片定义执行；<br/>2. 真实 PR 试跑排查刷屏噪点并验证阈值收敛（`max_depth`、`min_length`）与声明式属性白名单 |
| `backend_contract`（框架契约类，17 条） | DRF 公开参数、URL 路由、ViewSet 动作、Serializer 全字段暴露与只读放宽、分页/认证/限流禁用、权限装饰器与策略降级、原生 SQL、全局 DRF/CORS 与敏感配置、CSRF 豁免、QuerySet 范围、Signal 泄漏 | 引用 Django / DRF 官方文档阐明框架内置契约机制与静态识别边界 | 1. 端到端闭集黄金集验证契约正反例与 `Unanalyzed` 边界；<br/>2. 真实 PR 试跑三态体检与真实 `Hit` 切片透明审阅；<br/>3. 外部双仓验证：`saleor/saleor`（非 DRF 诚实退避）与 `DefectDojo/django-DefectDojo`（真实 DRF 跨仓迁移） |
| `breaking_impact`（变更冲击类，7 条） | 破坏性 Migration、不可逆迁移、新增唯一约束、外键降级 CASCADE、非空约束收紧、缺 `db_column` 字段改名、测试协同缺失 | 迁移类依据 Django Migration 机制说明兼容/数据风险；测试协同类明确界定为“提高审查优先级”，不直接断言存在缺陷 | 1. 端到端闭集黄金集验证正反边界与 Gatekeeper 一票抬升；<br/>2. 真实 PR 靶向/随机试跑校验高危捕获与权重敏感性，避免高频协同信号喧宾夺主 |

> 注：`v1.0.0` 时期用于流程演示的 5 条粗粒度历史规则已于 `v2.0.0`（Task 040）彻底移除出运行时与评估主体，历史对照记录封存于 `docs/versions/v1.4.0/`。

## 验证术语

- **规范与三方一致**：规则卡片 `.md`、`rule-registry.json` 与运行时代码（含 `severity`、`gatekeeper`、触发条件与参数描述）严格同步，权威依据齐全；
- **闭集实现忠实度**：通过独立保存、可一键重跑的端到端闭集黄金验证集（`eval_cli golden-bench`，走完整 `analyze_branches` 管线），逐条验证 `Hit / NotFound / Unanalyzed`（含原因码）、Gatekeeper 与可配阈值；
- **存在性与噪点体检**：在隔离真实 PR 样本上观测规则是否能稳定运行与命中、是否出现告警饱和；不要求低频高危规则“很常见”；
- **透明切片审阅**：对真实 PR 试跑产出的 `Hit` 代码切片进行公开可查的复核归类（有效复核线索 vs 机械误报），作为治噪、调权与论文案例展示的直接证据。

现行验证方案已固化于 [`ADR-0002`](../adr/0002-v14-pragmatic-validation-plan.md) 与 [`validation-strategy.md`](../evaluation/formal-v1.4/validation-strategy.md)（暂不将 GitHub 弱标签作为核心证明支柱）。

## 验证现状小结

- **已完成实证闭环并晋升验证态（`validated`，共 23 条）**：
  - 语言异味（8 条）：`code.swallowed_exception`、`code.bare_exception`、`code.dynamic_execution`、`code.unmanaged_open`、`code.deep_control_flow`、`code.hardcoded_secret`、`code.assert_in_production`、`code.mutable_default_argument`。
  - 变更冲击（4 条）：`workflow.test_collaboration_gap`、`data.django_destructive_migration`、`data.django_non_null_constraint_tightened`、`data.django_field_rename_without_db_column`。
  - 框架契约（11 条）：`api.drf_public_parameter_added`、`api.drf_public_parameter_removed`、`api.django_url_pattern_changed`、`api.drf_viewset_action_changed`、`auth.drf_permission_decorator_removed`、`auth.drf_permission_policy_downgrade`、`data.django_raw_sql_execution`、`config.django_sensitive_settings_changed`、`auth.django_csrf_exempt_added`、`auth.drf_queryset_scope_tighten_bypassed`、`data.django_signal_receiver_leak`。
  - *注：上述 23 条规则均已通过 Task `033` 三方规范对齐与 76/76 端到端闭集黄金集、Task `034` 四轨 76 条隔离真实 PR 体检，以及 Task `035` 权重与阈值校准（校准后 `balanced` 配置指纹 `f985c64093ce8ca9`）。*
- **已实现并纳入默认活跃目录、待独立大规模真实 PR 实证后评估晋升（`implemented`，共 13 条）**：
  - 治噪恢复默认启用（1 条）：`code.global_mutable_state`（Task `044` 落地 Django/DRF 声明式类属性、`Meta`、`Migration`、`urlpatterns`、`settings` 与测试路径结构化白名单后恢复默认启用）。
  - Task `044` 新增 DRF/Django/后端安全规则（12 条）：`api.drf_serializer_fields_all_exposed`、`api.drf_pagination_disabled`、`auth.drf_authentication_bypassed`、`auth.drf_throttle_bypassed`、`auth.drf_serializer_readonly_relaxed`、`config.drf_global_settings_weakened`、`data.django_irreversible_migration`、`data.django_unique_constraint_added`、`data.django_cascade_delete_introduced`、`code.http_request_without_timeout`、`code.tls_verification_disabled`、`code.unsafe_subprocess_or_deserialization`（均已通过 118/118 闭集黄金基准验证）。
- **设计草稿（`draft`，共 5 条）**：
  - 延后草稿卡片（2 条）：`data.django_transaction_boundary_changed`（语句级包含关系）、`workflow.large_change_scope`（项目动态阈值与模块映射）。
  - 暂不建卡排除项（3 条）：`code.dead_code_after_exit`、`auth.drf_object_permission_bypass`、`auth.django_permission_module_changed`。
  - 上述草稿不参与运行与统计，保持 `draft` 状态。
