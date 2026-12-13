# Prisk v2.0 多 DRF 开源仓实证评估简报

- **实证规模**：`240` 条严格隔离真实 PR（`status == "ok"`：`240`，失败：`0`）
- **规则触发覆盖**：`23` / `36` 条活跃规则在真实 PR 中触发（0 命中规则 `13` 条）

## 1. 三仓隔离语料概览

| 仓库 (`repo`) | 总 PR | OK PR | 无偏随机 (`track_a_random`) | 靶向高危 (`track_b_targeted`) |
| :--- | :---: | :---: | :---: | :---: |
| `DefectDojo/django-DefectDojo` | 80 | 80 | 60 | 20 |
| `inventree/InvenTree` | 80 | 80 | 60 | 20 |
| `netbox-community/netbox` | 80 | 80 | 60 | 20 |

## 2. 零配置跨文件基类解析与盲区压降（A/B 消融对照）

### 2.1 各仓库类级解析分布（零配置默认 `max_depth=6`）

| 仓库 | 涉及类总数 | 原生直连 | 仓内自动解析 (`resolved_in_repo`) | 非框架类 | 未解析 (`unlisted`) | 自定义基类自动解析率 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `DefectDojo/django-DefectDojo` | 482 | 98 | 41 | 312 | 31 | 56.9% |
| `inventree/InvenTree` | 734 | 121 | 121 | 257 | 235 | 34.0% |
| `netbox-community/netbox` | 975 | 28 | 253 | 254 | 440 | 36.5% |
| **全集汇总** | 2191 | 247 | 415 | 823 | 706 | 37.0% |

### 2.2 控制变量 A/B：`max_depth=0`（单文件基线） vs 默认零配置（多跳解析）

| 仓库 | 配对 PR | 未解析类 (`unlisted`) 变化 | 类级盲区压降 | `missing_framework_context` 规则×PR 变化 | 规则盲区压降 | 盲区转 `Hit` / `NotFound` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `DefectDojo/django-DefectDojo` | 80 | 90 → 31 (−59) | **65.6%** | 106 → 68 (−38) | **35.9%** | `0` Hit / `2` NotFound |
| `inventree/InvenTree` | 80 | 334 → 235 (−99) | **29.6%** | 256 → 184 (−72) | **28.1%** | `0` Hit / `34` NotFound |
| `netbox-community/netbox` | 80 | 750 → 440 (−310) | **41.3%** | 262 → 221 (−41) | **15.7%** | `0` Hit / `10` NotFound |
| **全集汇总** | 240 | 1174 → 706 (−468) | **39.9%** | 624 → 473 (−151) | **24.2%** | `0` Hit / `46` NotFound |

### 2.3 高频自动追踪继承链路示例

| 静态追踪链路 | 出现次数 |
| :--- | :---: |
| `InvenTreeModelSerializer → serializers.ModelSerializer → ModelSerializer` | 31 |
| `PrefetchDojoModelViewSet → DojoModelViewSet → viewsets.ModelViewSet → ModelViewSet` | 14 |
| `ChangeLoggedModel → models.Model → Model` | 12 |
| `NetBoxModel → models.Model → Model` | 10 |
| `TaggitSerializer → serializers.Serializer → Serializer` | 10 |
| `PrimaryModel → NetBoxModel → models.Model → Model` | 9 |
| `DojoModelViewSet → viewsets.ModelViewSet → ModelViewSet` | 9 |
| `MetadataMixin → models.Model → Model` | 9 |
| `WritableNestedSerializer → BaseModelSerializer → serializers.ModelSerializer → ModelSerializer` | 7 |
| `OrganizationalModel → ChangeLoggingMixin → models.Model → Model` | 6 |

## 3. `exp_saturation_v1` 评分分布与分流区分度（`balanced` 默认预设）

- **全集分布（n=240）**：零分占比 `40.4%`、`Mean=11.72`、`P50=8.0`、`P75=15.0`、`P90=34.0`、`P95=49.0`、`Max=71`、偏度 `Skewness=1.694`
- **全集分流**：`Low 209 / Med 22 / High 9`（Gatekeeper 触发 `9` 条，独立净抬升 `8` 条）
- **靶向高危 vs 无偏随机**：`Med+High` 占比 `18.3%` (11/60) vs `11.1%` (20/180)，提升倍数 **`1.65×`**（双比例 z 检验 `z=1.445`, `p=0.148583`；Mann-Whitney U `z=1.77`, `p=0.076805`, Cliff's δ=`0.1457`）

| 仓库 | OK PR | Mean / P50 / P90 / Max | 随机 `Med+High` | 靶向 `Med+High` | 靶向提升 | Gatekeeper 净抬升 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `DefectDojo/django-DefectDojo` | 80 | 13.82 / 11.5 / 34.0 / 71 | 11.7% (7/60) | 20.0% (4/20) | 1.71× | 2 / 3 |
| `inventree/InvenTree` | 80 | 12.03 / 8.0 / 34.0 / 60 | 15.0% (9/60) | 25.0% (5/20) | 1.67× | 4 / 4 |
| `netbox-community/netbox` | 80 | 9.3 / 8.0 / 22.0 / 63 | 6.7% (4/60) | 10.0% (2/20) | 1.5× | 2 / 2 |

## 4. 四套 DRF 场景预设区分度检验

| 预设 ID | 启用规则数 | 阈值 (`med/high`) | Low / Med / High | `Med+High` 占比 | Mean / P90 / Max | Gatekeeper 抬升 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `balanced` | 36 | 30/65 | 209 / 22 / 9 | 12.9% | 11.72 / 34.0 / 71 | 9 |
| `security_focus` | 18 | 25/55 | 230 / 10 / 0 | 4.2% | 1.6 / 0.0 / 34 | 0 |
| `release_migration` | 16 | 30/60 | 219 / 12 / 9 | 8.8% | 5.21 / 28.0 / 66 | 9 |
| `daily_review` | 20 | 35/65 | 215 / 25 / 0 | 10.4% | 15.38 / 39.0 / 60 | 0 |

### 两两预设差异矩阵（全部 6 对）

| 预设对比 | 风险分级差异 PR（占比） | 得分变化 PR（占比） | 平均绝对分差 | 最大分差 |
| :--- | :---: | :---: | :---: | :---: |
| `balanced` vs `security_focus` | 26 (**10.8%**) | 140 (58.3%) | 10.22 | 71 |
| `balanced` vs `release_migration` | 12 (**5.0%**) | 137 (57.1%) | 7.07 | 39 |
| `balanced` vs `daily_review` | 25 (**10.4%**) | 138 (57.5%) | 8.46 | 49 |
| `security_focus` vs `release_migration` | 22 (**9.2%**) | 35 (14.6%) | 4.51 | 66 |
| `security_focus` vs `daily_review` | 25 (**10.4%**) | 135 (56.2%) | 14.65 | 60 |
| `release_migration` vs `daily_review` | 31 (**12.9%**) | 141 (58.8%) | 14.65 | 60 |

## 5. v2.0 新增 12 条规则与治噪规则专项体检

| Rule ID | 阵营 | 生命周期 | 全集 Hit PR（Findings） | 随机自然命中率 | 靶向 Hit PR | Unanalyzed PR | 分仓命中 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `code.global_mutable_state` | `code_smell` | `validated` | 11 (14) | 3.3% | 5 | 30 | django-DefectDojo:4, InvenTree:5, netbox:2 |
| `data.django_unique_constraint_added` | `breaking_impact` | `validated` | 8 (14) | 2.8% | 3 | 203 | django-DefectDojo:1, InvenTree:6, netbox:1 |
| `api.drf_serializer_fields_all_exposed` | `backend_contract` | `validated` | 5 (7) | 2.2% | 1 | 213 | django-DefectDojo:5 |
| `data.django_irreversible_migration` | `breaking_impact` | `validated` | 2 (3) | 0.0% | 2 | 229 | django-DefectDojo:1, netbox:1 |
| `code.http_request_without_timeout` | `code_smell` | `validated` | 2 (2) | 1.1% | 0 | 113 | InvenTree:1, netbox:1 |
| `api.drf_pagination_disabled` | `backend_contract` | `validated` | 0 (0) | 0.0% | 0 | 240 | — |
| `auth.drf_authentication_bypassed` | `backend_contract` | `validated` | 0 (0) | 0.0% | 0 | 240 | — |
| `auth.drf_serializer_readonly_relaxed` | `backend_contract` | `validated` | 0 (0) | 0.0% | 0 | 238 | — |
| `auth.drf_throttle_bypassed` | `backend_contract` | `implemented` | 0 (0) | 0.0% | 0 | 240 | — |
| `code.tls_verification_disabled` | `code_smell` | `implemented` | 0 (0) | 0.0% | 0 | 113 | — |
| `code.unsafe_subprocess_or_deserialization` | `code_smell` | `validated` | 0 (0) | 0.0% | 0 | 113 | — |
| `config.drf_global_settings_weakened` | `backend_contract` | `validated` | 0 (0) | 0.0% | 0 | 239 | — |
| `data.django_cascade_delete_introduced` | `breaking_impact` | `validated` | 0 (0) | 0.0% | 0 | 226 | — |

## 6. 全部 36 条活跃规则命中总览

| Rule ID | 阵营 | 新规则 | 全集 Hit PR | Findings | 随机命中率 | 靶向 Hit PR | Unanalyzed PR |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `workflow.test_collaboration_gap` | `breaking_impact` | — | 73 | 73 | 32.2% | 15 | 92 |
| `code.deep_control_flow` | `code_smell` | — | 27 | 107 | 10.6% | 8 | 63 |
| `code.swallowed_exception` | `code_smell` | — | 15 | 42 | 5.6% | 5 | 180 |
| `code.unmanaged_open` | `code_smell` | — | 15 | 38 | 6.7% | 3 | 31 |
| `code.global_mutable_state` | `code_smell` | — | 11 | 14 | 3.3% | 5 | 30 |
| `data.django_destructive_migration` | `breaking_impact` | — | 9 | 19 | 2.8% | 4 | 193 |
| `data.django_unique_constraint_added` | `breaking_impact` | v2.0 | 8 | 14 | 2.8% | 3 | 203 |
| `data.django_signal_receiver_leak` | `backend_contract` | — | 6 | 17 | 2.2% | 2 | 233 |
| `code.bare_exception` | `code_smell` | — | 6 | 13 | 2.8% | 1 | 180 |
| `api.drf_serializer_fields_all_exposed` | `backend_contract` | v2.0 | 5 | 7 | 2.2% | 1 | 213 |
| `api.django_url_pattern_changed` | `backend_contract` | — | 4 | 5 | 1.1% | 2 | 230 |
| `api.drf_viewset_action_changed` | `backend_contract` | — | 3 | 6 | 1.1% | 1 | 237 |
| `code.mutable_default_argument` | `code_smell` | — | 3 | 4 | 1.7% | 0 | 228 |
| `data.django_non_null_constraint_tightened` | `breaking_impact` | — | 3 | 3 | 1.1% | 1 | 168 |
| `data.django_irreversible_migration` | `breaking_impact` | v2.0 | 2 | 3 | 0.0% | 2 | 229 |
| `api.drf_public_parameter_removed` | `backend_contract` | — | 2 | 2 | 0.6% | 1 | 236 |
| `code.http_request_without_timeout` | `code_smell` | v2.0 | 2 | 2 | 1.1% | 0 | 113 |
| `data.django_field_rename_without_db_column` | `breaking_impact` | — | 2 | 2 | 0.6% | 1 | 229 |
| `data.django_raw_sql_execution` | `backend_contract` | — | 2 | 2 | 0.0% | 2 | 28 |
| `auth.drf_queryset_scope_tighten_bypassed` | `backend_contract` | — | 1 | 25 | 0.0% | 1 | 236 |
| `auth.drf_permission_decorator_removed` | `backend_contract` | — | 1 | 3 | 0.0% | 1 | 221 |
| `api.drf_public_parameter_added` | `backend_contract` | — | 1 | 1 | 0.6% | 0 | 188 |
| `auth.django_csrf_exempt_added` | `backend_contract` | — | 1 | 1 | 0.6% | 0 | 197 |
| `api.drf_pagination_disabled` | `backend_contract` | v2.0 | 0 | 0 | 0.0% | 0 | 240 |
| `auth.drf_authentication_bypassed` | `backend_contract` | v2.0 | 0 | 0 | 0.0% | 0 | 240 |
| `auth.drf_permission_policy_downgrade` | `backend_contract` | — | 0 | 0 | 0.0% | 0 | 231 |
| `auth.drf_serializer_readonly_relaxed` | `backend_contract` | v2.0 | 0 | 0 | 0.0% | 0 | 238 |
| `auth.drf_throttle_bypassed` | `backend_contract` | v2.0 | 0 | 0 | 0.0% | 0 | 240 |
| `code.assert_in_production` | `code_smell` | — | 0 | 0 | 0.0% | 0 | 239 |
| `code.dynamic_execution` | `code_smell` | — | 0 | 0 | 0.0% | 0 | 24 |
| `code.hardcoded_secret` | `code_smell` | — | 0 | 0 | 0.0% | 0 | 6 |
| `code.tls_verification_disabled` | `code_smell` | v2.0 | 0 | 0 | 0.0% | 0 | 113 |
| `code.unsafe_subprocess_or_deserialization` | `code_smell` | v2.0 | 0 | 0 | 0.0% | 0 | 113 |
| `config.django_sensitive_settings_changed` | `backend_contract` | — | 0 | 0 | 0.0% | 0 | 240 |
| `config.drf_global_settings_weakened` | `backend_contract` | v2.0 | 0 | 0 | 0.0% | 0 | 239 |
| `data.django_cascade_delete_introduced` | `breaking_impact` | v2.0 | 0 | 0 | 0.0% | 0 | 226 |

## 7. 稀缺高危新增规则历史提交存在性专项实证（独立于 240 PR 无偏池）

> **方法与口径**：针对上述 240 条隔离 PR 中自然 0 命中的 8 条稀缺高危 v2.0 新增规则，在三仓本地完整 `--bare` 克隆的主干历史（`--first-parent`，并严格剔除 NetBox 136 条永久排除清单）上执行独立的关键词定向存在性探测（[`rare-rules-existence-probe.json`](rare-rules-existence-probe.json)），对每笔命中提交执行全量三态分析并逐条人工审阅代码切片。该探测独立于 240 条无偏分布评估，不计入上文无偏命中率。

### 7.1 8 条稀缺规则真阳性存在性汇总

| 规则 ID | 三仓历史命中提交数（审核后） | 涉及仓库 | 代表性真实提交与代码切片 | 生命周期结论 |
| :--- | :---: | :--- | :--- | :---: |
| `api.drf_pagination_disabled` | **6** | DefectDojo (3), InvenTree (3) | `DefectDojo@dca7784b` (`dojo/user/api/views.py:102` `RevokeApiTokenView` `pagination_class = None`)；`InvenTree@7ca72ff2` (`generic/states/api.py:114` `AllStatusViews`) | `validated` |
| `auth.drf_authentication_bypassed` | **2** | InvenTree (2) | `InvenTree@4066fa6e` (`scim/views.py:149` SCIM 视图 4 处 `authentication_classes = []`)；`InvenTree@19de9a05` (`common/api.py:41` Webhook 视图 `authentication_classes = []`) | `validated` |
| `auth.drf_serializer_readonly_relaxed` | **5** | NetBox (5) | `NetBox@1c46215c` (`configcontexts.py:146` `ConfigContextSerializer.data_file` 撤销 `read_only=True`)；`NetBox@8863a312` (`serializers.py:474` `Meta.read_only_fields` 移除 `connected_console`)；`NetBox@3034da18` (`exporttemplates.py:24-25`)；`NetBox@8cc4548e` (`device_components.py:341`) | `validated` |
| `config.drf_global_settings_weakened` | **1** | InvenTree (1) | `InvenTree@39672d4e` (`InvenTree/settings.py:46` `CORS_ORIGIN_ALLOW_ALL = True`，`Merge pull request #252 from SchrodingersGat/cors`) | `validated` |
| `data.django_cascade_delete_introduced` | **1** | NetBox (1) | `NetBox@426805cd` (`netbox/extras/models/models.py:774` `Bookmark.user` `on_delete` 从 `PROTECT` 降级为 `CASCADE`，经零配置 `NetBoxModel → Model` 解析命中) | `validated` |
| `code.unsafe_subprocess_or_deserialization` | **4** | NetBox (1), DefectDojo (1), InvenTree (2) | `NetBox@a4d8b92c` (`extras/scripts.py:241` `yaml.load(datafile)`)；`DefectDojo@dd976c60` (`dojo/forms.py:2376` `pickle.loads(value)`)；`InvenTree@797a0c10` (`docs/main.py:145` `subprocess.call(..., shell=True)`)；`InvenTree@2259de7f` (`tasks.py:115` `subprocess.check_output(..., shell=True)`) | `validated` |
| `auth.drf_throttle_bypassed` | **0** | — | 三仓主干历史检索 `throttle_classes = [] / ()` 及 `@throttle_classes([])` 均无候选提交（0 出现、240 PR 0 误报，闭集黄金集通过） | `implemented` |
| `code.tls_verification_disabled` | **0** | — | 三仓主干历史无生产路径命中；历史上 `DefectDojo@76e99816` 中测试脚本 `tests/check_status.py` 的 `requests.get(..., verify=False)` 与 `NetBox@8863a312` 中被删除文件的 `hostkey_verify=False` 均被正确抑制（0 误报，闭集黄金集通过） | `implemented` |

### 7.2 切片审阅同步暴露并收敛的两类误报边界

本次历史提交探测首轮切片审阅额外暴露两类真实边缘误报，已同步在 `backend/prisk/domain/rules/drf_auth_rules.py` 中定向收敛并通过回归单测与重跑验证：

1. **测试路径中显式置空认证类**：`DefectDojo@7448b33e` 在单元测试文件 `unittests/test_deprecations.py:177` 定义测试桩 `authentication_classes = ()`；现已在 `_collect_empty_policy` 中按统一 `_is_test_file` 口径跳过测试路径（返回 `examined=0`，不制造虚假 `NotFound`），复验命中归零；
2. **DRF 原生固有只读字段重构**：`DefectDojo@8270f98c` 在 `dojo/api_v2/serializers.py:1763` 将 `read_only=True` 字段重构为 `serializers.SerializerMethodField()`；因 DRF 原生 `ReadOnlyField`、`SerializerMethodField`、`HiddenField` 默认即只读，现已在 `_field_read_only_state` 中显式识别上述原生只读字段类型，复验误报归零。

> 注：NetBox 提交 `646391c3` 中自定义字段 `RelatedObjectCountField(...)` 在子类 `__init__` 内部隐式硬编码 `read_only=True`，属项目私有运行期行为，遵循零硬编码原则不做特判，列为预期静态边界。
