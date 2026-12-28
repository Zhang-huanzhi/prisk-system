# Prisk 真实 PR 命中 (`Hit`) 代码切片透明审阅清单

> 本文件直接汇总真实隔离开源 PR 批跑中 **57 条活跃规则** 触发的 `Hit` 告警与代码切片，用于直观核查哪些告警是高价值复核信号、哪些属于机械误报或高频噪音，并作为误报收敛与案例核验的透明依据。

- 统计口径：`research_only = True`
- 触发规则数：`19` 条
- 真实 `Hit` 总条目数：`202` 条

## 1. 触发规则分布速览

| Rule ID | 阵营 | 命中条目数 | 涉及 PR 数 | 队列分布 |
| :--- | :--- | :---: | :---: | :--- |
| `workflow.test_collaboration_gap` | `breaking_impact` | 80 | 80 | `dispatch_random`: 35, `dispatch_targeted`: 9, `polar_random`: 25, `polar_targeted`: 11 |
| `code.deep_control_flow` | `code_smell` | 33 | 10 | `dispatch_random`: 8, `dispatch_targeted`: 4, `polar_random`: 1, `polar_targeted`: 20 |
| `api.pydantic_field_removed_or_type_changed` | `breaking_impact` | 30 | 8 | `dispatch_random`: 25, `polar_random`: 4, `polar_targeted`: 1 |
| `api.pydantic_required_field_added` | `breaking_impact` | 16 | 11 | `dispatch_random`: 11, `dispatch_targeted`: 3, `polar_random`: 2 |
| `code.global_mutable_state` | `code_smell` | 10 | 6 | `dispatch_random`: 7, `polar_random`: 3 |
| `api.fastapi_route_contract_changed` | `breaking_impact` | 6 | 3 | `dispatch_random`: 5, `polar_targeted`: 1 |
| `data.alembic_raw_sql_or_unique_lock` | `breaking_impact` | 5 | 5 | `dispatch_targeted`: 2, `polar_random`: 2, `polar_targeted`: 1 |
| `data.alembic_destructive_migration` | `breaking_impact` | 3 | 3 | `dispatch_random`: 1, `dispatch_targeted`: 1, `polar_targeted`: 1 |
| `data.alembic_irreversible_migration` | `breaking_impact` | 3 | 3 | `dispatch_targeted`: 1, `polar_random`: 1, `polar_targeted`: 1 |
| `data.sqlalchemy_cascade_delete_introduced` | `breaking_impact` | 3 | 3 | `dispatch_random`: 3 |
| `data.sqlalchemy_column_removed_or_renamed` | `breaking_impact` | 3 | 3 | `dispatch_random`: 2, `polar_targeted`: 1 |
| `code.assert_in_production` | `code_smell` | 2 | 2 | `polar_random`: 1, `polar_targeted`: 1 |
| `code.swallowed_exception` | `code_smell` | 2 | 2 | `polar_random`: 2 |
| `api.fastapi_response_model_removed` | `backend_contract` | 1 | 1 | `dispatch_targeted`: 1 |
| `api.pydantic_validator_removed_or_weakened` | `backend_contract` | 1 | 1 | `dispatch_random`: 1 |
| `code.hardcoded_secret` | `code_smell` | 1 | 1 | `dispatch_random`: 1 |
| `code.mutable_default_argument` | `code_smell` | 1 | 1 | `dispatch_random`: 1 |
| `data.alembic_non_null_constraint_tightened` | `breaking_impact` | 1 | 1 | `polar_random`: 1 |
| `data.sqlalchemy_non_null_tightened` | `breaking_impact` | 1 | 1 | `polar_random`: 1 |

## 2. 逐规则真实命中切片明细

### `workflow.test_collaboration_gap` (`breaking_impact` · 80 条 / 80 PR)

1. **[Netflix/dispatch#1868](https://github.com/Netflix/dispatch/pull/1868)** (`dispatch_random`) — `src/dispatch/__init__.py:1`
   - PR 标题：Enhances the performance of the incident data model
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
2. **[Netflix/dispatch#1899](https://github.com/Netflix/dispatch/pull/1899)** (`dispatch_random`) — `src/dispatch/config.py:61`
   - PR 标题：Allows to define database engine pool size and max overflow values
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
3. **[Netflix/dispatch#1900](https://github.com/Netflix/dispatch/pull/1900)** (`dispatch_random`) — `src/dispatch/config.py:176`
   - PR 标题：Reduces database engine pool size value
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
4. **[Netflix/dispatch#1903](https://github.com/Netflix/dispatch/pull/1903)** (`dispatch_random`) — `utils/release_notes.py:31`
   - PR 标题：Adds a section for the tests label
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
5. **[Netflix/dispatch#1935](https://github.com/Netflix/dispatch/pull/1935)** (`dispatch_random`) — `src/dispatch/organization/models.py:56`
   - PR 标题：Disables the name field when editing an organization
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
6. **[Netflix/dispatch#2226](https://github.com/Netflix/dispatch/pull/2226)** (`dispatch_random`) — `src/dispatch/api.py:76`
   - PR 标题：Load user settings regardless of the auth provider used
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
7. **[Netflix/dispatch#2336](https://github.com/Netflix/dispatch/pull/2336)** (`dispatch_random`) — `src/dispatch/auth/models.py:24`
   - PR 标题：Fixes bugs impacting filtering users by organization and getting users' organization role
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
8. **[Netflix/dispatch#2345](https://github.com/Netflix/dispatch/pull/2345)** (`dispatch_random`) — `src/dispatch/cli.py:597`
   - PR 标题：Adds noqa to evergreen scheduled job import
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
9. **[Netflix/dispatch#2367](https://github.com/Netflix/dispatch/pull/2367)** (`dispatch_random`) — `src/dispatch/incident_priority/service.py:27`
   - PR 标题：Improves incident priority docstrings and error messages
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
10. **[Netflix/dispatch#2788](https://github.com/Netflix/dispatch/pull/2788)** (`dispatch_random`) — `src/dispatch/case/models.py:3`
   - PR 标题：Bugfix/incident-endpoint-performance
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
11. **[Netflix/dispatch#2819](https://github.com/Netflix/dispatch/pull/2819)** (`dispatch_random`) — `src/dispatch/case/models.py:159`
   - PR 标题：Fixes issues with ingestion
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
12. **[Netflix/dispatch#2830](https://github.com/Netflix/dispatch/pull/2830)** (`dispatch_random`) — `src/dispatch/case/models.py:195`
   - PR 标题：Adding read minimal duplcates and related
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
13. **[Netflix/dispatch#2836](https://github.com/Netflix/dispatch/pull/2836)** (`dispatch_random`) — `src/dispatch/plugins/dispatch_slack/incident/interactive.py:167`
   - PR 标题：Adding user context for restricted commands
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
14. **[Netflix/dispatch#2837](https://github.com/Netflix/dispatch/pull/2837)** (`dispatch_random`) — `src/dispatch/conversation/service.py:5`
   - PR 标题：Small tweaks and lots of timing log lines
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
15. **[Netflix/dispatch#2838](https://github.com/Netflix/dispatch/pull/2838)** (`dispatch_random`) — `src/dispatch/plugins/dispatch_slack/bolt.py:6`
   - PR 标题：add lazy error decorator, resolve tuple unpack exception, and minor type changes
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
16. **[Netflix/dispatch#2841](https://github.com/Netflix/dispatch/pull/2841)** (`dispatch_random`) — `src/dispatch/plugins/dispatch_slack/incident/interactive.py:186`
   - PR 标题：Fixes issue with timeline emoji not being recognized
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
17. **[Netflix/dispatch#2842](https://github.com/Netflix/dispatch/pull/2842)** (`dispatch_random`) — `src/dispatch/plugins/dispatch_slack/middleware.py:124`
   - PR 标题：Ignore's bot join events
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
18. **[Netflix/dispatch#3545](https://github.com/Netflix/dispatch/pull/3545)** (`dispatch_random`) — `src/dispatch/case/models.py:92`
   - PR 标题：Add's reporter to Case model and displays in UI
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
19. **[Netflix/dispatch#3587](https://github.com/Netflix/dispatch/pull/3587)** (`dispatch_random`) — `src/dispatch/auth/permissions.py:13`
   - PR 标题：Allows users with member role to update their individual contact info
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
20. **[Netflix/dispatch#3592](https://github.com/Netflix/dispatch/pull/3592)** (`dispatch_random`) — `src/dispatch/plugins/dispatch_slack/case/interactive.py:1571`
   - PR 标题：the engaged_user should be used in the updated message
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
21. **[Netflix/dispatch#3593](https://github.com/Netflix/dispatch/pull/3593)** (`dispatch_random`) — `src/dispatch/plugins/dispatch_duo/enums.py:10`
   - PR 标题：Do not raise an exception when the user cannot be found in MFA provider
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
22. **[Netflix/dispatch#3594](https://github.com/Netflix/dispatch/pull/3594)** (`dispatch_random`) — `src/dispatch/plugins/dispatch_slack/case/enums.py:17`
   - PR 标题：Fix bug where edit button submission would route to resolve submission submit function
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
23. **[Netflix/dispatch#3596](https://github.com/Netflix/dispatch/pull/3596)** (`dispatch_random`) — `src/dispatch/case/flows.py:392`
   - PR 标题：Check for existing case document in update flow
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
24. **[Netflix/dispatch#4151](https://github.com/Netflix/dispatch/pull/4151)** (`dispatch_random`) — `src/dispatch/__init__.py:64`
   - PR 标题：Adds custom incident forms
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
25. **[Netflix/dispatch#4158](https://github.com/Netflix/dispatch/pull/4158)** (`dispatch_random`) — `src/dispatch/plugins/dispatch_google/drive/drive.py:279`
   - PR 标题：Moves deleted documents to trash instead of immediately deleting them
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
26. **[Netflix/dispatch#4219](https://github.com/Netflix/dispatch/pull/4219)** (`dispatch_random`) — `src/dispatch/case/service.py:376`
   - PR 标题：Update case service to return only lists for get_participants
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
27. **[Netflix/dispatch#4225](https://github.com/Netflix/dispatch/pull/4225)** (`dispatch_random`) — `src/dispatch/cli.py:644`
   - PR 标题：Scheduler.stop() takes 1 positional argument but 3 were given
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
28. **[Netflix/dispatch#4907](https://github.com/Netflix/dispatch/pull/4907)** (`dispatch_random`) — `src/dispatch/auth/permissions.py:441`
   - PR 标题：feat: add self-join button and api to cases
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
29. **[Netflix/dispatch#4908](https://github.com/Netflix/dispatch/pull/4908)** (`dispatch_random`) — `src/dispatch/document/flows.py:35`
   - PR 标题：Provides option of an alternative folder structure
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
30. **[Netflix/dispatch#4931](https://github.com/Netflix/dispatch/pull/4931)** (`dispatch_random`) — `src/dispatch/plugins/dispatch_slack/case/interactive.py:1942`
   - PR 标题：chore: improve Duo user not found error messaging
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
31. **[Netflix/dispatch#4937](https://github.com/Netflix/dispatch/pull/4937)** (`dispatch_random`) — `src/dispatch/plugins/dispatch_slack/case/interactive.py:1517`
   - PR 标题：Resolving a case thread should update the other case resources.
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
32. **[Netflix/dispatch#4948](https://github.com/Netflix/dispatch/pull/4948)** (`dispatch_random`) — `src/dispatch/signal/service.py:20`
   - PR 标题：bugfix(signal): test signal process without with_locked()
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
33. **[Netflix/dispatch#5693](https://github.com/Netflix/dispatch/pull/5693)** (`dispatch_random`) — `src/dispatch/organization/views.py:54`
   - PR 标题：fix(org): disallow creation of org with same id
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
34. **[Netflix/dispatch#5694](https://github.com/Netflix/dispatch/pull/5694)** (`dispatch_random`) — `src/dispatch/auth/permissions.py:89`
   - PR 标题：fix(organization): disallow creation of org with existing slug
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
35. **[Netflix/dispatch#5704](https://github.com/Netflix/dispatch/pull/5704)** (`dispatch_random`) — `src/dispatch/incident/service.py:485`
   - PR 标题：feat(ai): tune prompt for incident summary
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
36. **[Netflix/dispatch#2472](https://github.com/Netflix/dispatch/pull/2472)** (`dispatch_targeted`) — `src/dispatch/case/views.py:157`
   - PR 标题：Sets response model to None for all delete endpoints to address breaking changes in FastAPI v0.80.0
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
37. **[Netflix/dispatch#2502](https://github.com/Netflix/dispatch/pull/2502)** (`dispatch_targeted`) — `setup.py:416`
   - PR 标题：Feature/signals
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
38. **[Netflix/dispatch#2666](https://github.com/Netflix/dispatch/pull/2666)** (`dispatch_targeted`) — `src/dispatch/cli.py:377`
   - PR 标题：Don't attempt to sync triggers automatically on database upgrade
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。这些生产代码变更的新增行数为 0，删除行数大于 0，记为 code_removal。行数不能区分死代码删除和功能下线。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
39. **[Netflix/dispatch#2913](https://github.com/Netflix/dispatch/pull/2913)** (`dispatch_targeted`) — `src/dispatch/case/flows.py:3`
   - PR 标题：Enhancement/case search filters
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
40. **[Netflix/dispatch#3116](https://github.com/Netflix/dispatch/pull/3116)** (`dispatch_targeted`) — `src/dispatch/signal/models.py:42`
   - PR 标题：Associate Signals w/ Workflows and add UI elements to bind them in Definition and run in Instance tab
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
   *(其余 40 条同规则命中已略去展示，完整条目见 `reports.jsonl`)*

### `code.deep_control_flow` (`code_smell` · 33 条 / 10 PR)

1. **[Netflix/dispatch#2767](https://github.com/Netflix/dispatch/pull/2767)** (`dispatch_random`) — `src/dispatch/plugins/dispatch_slack/incident/interactive.py:678`
   - PR 标题：Enhancement/slack bolt
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if participant_role.activity >= 10:  # ten messages sent to the incident channel
                           # we change the participant's role to the participant one
                           participant_role_service.renounce_role(
                               db_session=db_session, participant_role=participant_role
                           )
                           participant_role_service.add_role(
                               db_session=db_session,
                               part
   ... (truncated)
   ```
2. **[Netflix/dispatch#2767](https://github.com/Netflix/dispatch/pull/2767)** (`dispatch_random`) — `src/dispatch/plugins/dispatch_slack/incident/interactive.py:833`
   - PR 标题：Enhancement/slack bolt
   - 提示：控制流 for 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   for k, v in current_status.items():
                           status_text += f"*{k.title()}*:\n{v.title()}\n"
   ```
3. **[Netflix/dispatch#2767](https://github.com/Netflix/dispatch/pull/2767)** (`dispatch_random`) — `src/dispatch/plugins/dispatch_slack/messaging.py:78`
   - PR 标题：Enhancement/slack bolt
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if button.get("button_url"):
                           element = Button(
                               action_id=button["button_action"],
                               text=button["button_text"],
                               value=button["button_value"],
                               url=button["button_url"],
                           )
                       else:
                           element = Button(
                               action_id=button["button_action"],
   ... (truncated)
   ```
4. **[Netflix/dispatch#2767](https://github.com/Netflix/dispatch/pull/2767)** (`dispatch_random`) — `src/dispatch/plugins/dispatch_slack/middleware.py:174`
   - PR 标题：Enhancement/slack bolt
   - 提示：控制流 for 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   for selected in elem_key_value_pair["selected_options"]:
                           name = selected.get("text").get("text")
                           value = selected.get("value")
                           options.append({"name": name, "value": value})
   ```
5. **[Netflix/dispatch#4181](https://github.com/Netflix/dispatch/pull/4181)** (`dispatch_random`) — `src/dispatch/entity/service.py:282`
   - PR 标题：Adds new Entity Type Creation dialog on case page and minor page polish
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if isinstance(match.value, str):
                               yield EntityCreate(
                                   value=match.value,
                                   entity_type=entity_type,
                                   project=signal_instance.project,
                               )
   ```
6. **[Netflix/dispatch#4900](https://github.com/Netflix/dispatch/pull/4900)** (`dispatch_random`) — `src/dispatch/case_cost/scheduled.py:50`
   - PR 标题：Enable backend functionality of calculating case costs.
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if case_response_cost.updated_at > case.closed_at:
                           continue
   ```
7. **[Netflix/dispatch#4900](https://github.com/Netflix/dispatch/pull/4900)** (`dispatch_random`) — `src/dispatch/case_cost/scheduled.py:55`
   - PR 标题：Enable backend functionality of calculating case costs.
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if case_response_cost.updated_at > case.escalated_at:
                           continue
   ```
8. **[Netflix/dispatch#4948](https://github.com/Netflix/dispatch/pull/4948)** (`dispatch_random`) — `src/dispatch/signal/service.py:839`
   - PR 标题：bugfix(signal): test signal process without with_locked()
   - 提示：控制流 try 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   try:
                           process_organization_signals(organization.slug)
                       except Exception as e:
                           log.exception(
                               f"Error processing signals for organization {organization.slug}: {e}"
                           )
   ```
9. **[Netflix/dispatch#2913](https://github.com/Netflix/dispatch/pull/2913)** (`dispatch_targeted`) — `src/dispatch/plugins/dispatch_core/plugin.py:362`
   - PR 标题：Enhancement/case search filters
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if service.is_active:
                               individual_email = plugin_instance.instance.get(
                                   match.resource_state["external_id"]
                               )
   
                               individual = individual_service.get_or_create(
                                   db_session=db_session,
                                   email=individual_email,
                                   project=class_instance.project,
                               )
   ... (truncated)
   ```
10. **[Netflix/dispatch#2913](https://github.com/Netflix/dispatch/pull/2913)** (`dispatch_targeted`) — `src/dispatch/plugins/dispatch_slack/decorators.py:42`
   - PR 标题：Enhancement/case search filters
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if subject != subject_meta.type:
                               log.debug(
                                   f"Skipping dispatch function due to subject exclusion. ({f['name']})"
                               )
                               continue
   ```
11. **[Netflix/dispatch#6074](https://github.com/Netflix/dispatch/pull/6074)** (`dispatch_targeted`) — `src/dispatch/case_cost/scheduled.py:59`
   - PR 标题：feat(case): adds stable status to cases
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if case.stable_at and case_response_cost_classic.updated_at > case.stable_at:
                           continue
   ```
12. **[Netflix/dispatch#6116](https://github.com/Netflix/dispatch/pull/6116)** (`dispatch_targeted`) — `src/dispatch/plugins/dispatch_slack/service.py:645`
   - PR 标题：feat(ai): adds read-in summaries to case and incident channels for new participants
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if has_important_reaction(message, important_reaction):
                           message_text = f"IMPORTANT!: {message_text}"
   ```
13. **[polarsource/polar#4963](https://github.com/polarsource/polar/pull/4963)** (`polar_random`) — `server/scripts/platform_fees_migration.py:150`
   - PR 标题：server: bump dependencies
   - 提示：控制流 for 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   for outgoing_reversal, incoming_reversal in fees_reversal_balances:
                           outgoing_reversal.created_at = outgoing.created_at
                           incoming_reversal.created_at = incoming.created_at
   
                           outgoing_reversal.amount = -polar_fee
                           outgoing_reversal.account_amount = -polar_fee
                           outgoing_reversal.account_currency = payment.currency
                           incoming_reversal.amount =
   ... (truncated)
   ```
14. **[polarsource/polar#6883](https://github.com/polarsource/polar/pull/6883)** (`polar_targeted`) — `server/polar/web_backoffice/organizations/endpoints.py:1274`
   - PR 标题：feat(backoffice): create plain threads
   - 提示：控制流 with 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   with tag.div(classes="modal-box"):
                           with tag.h3(classes="font-bold text-lg text-success"):
                               text("✅ Thread Created Successfully!")
   
                           with tag.p(classes="py-4"):
                               text(
                                   "Your Plain thread has been created. Click the link below to open it:"
                               )
   
                           with tag.div(classes="modal-action"):
   ... (truncated)
   ```
15. **[polarsource/polar#6883](https://github.com/polarsource/polar/pull/6883)** (`polar_targeted`) — `server/polar/web_backoffice/organizations/endpoints.py:1275`
   - PR 标题：feat(backoffice): create plain threads
   - 提示：控制流 with 的记录的嵌套深度为 6，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   with tag.h3(classes="font-bold text-lg text-success"):
                               text("✅ Thread Created Successfully!")
   ```
16. **[polarsource/polar#6883](https://github.com/polarsource/polar/pull/6883)** (`polar_targeted`) — `server/polar/web_backoffice/organizations/endpoints.py:1278`
   - PR 标题：feat(backoffice): create plain threads
   - 提示：控制流 with 的记录的嵌套深度为 6，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   with tag.p(classes="py-4"):
                               text(
                                   "Your Plain thread has been created. Click the link below to open it:"
                               )
   ```
17. **[polarsource/polar#6883](https://github.com/polarsource/polar/pull/6883)** (`polar_targeted`) — `server/polar/web_backoffice/organizations/endpoints.py:1283`
   - PR 标题：feat(backoffice): create plain threads
   - 提示：控制流 with 的记录的嵌套深度为 6，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   with tag.div(classes="modal-action"):
                               with tag.a(
                                   href=thread_url,
                                   target="_blank",
                                   classes="btn btn-primary",
                               ):
                                   text("🔗 Open Plain Thread")
                               with tag.button(
                                   type="button",
                                   classes="btn",
   ... (truncated)
   ```
18. **[polarsource/polar#6883](https://github.com/polarsource/polar/pull/6883)** (`polar_targeted`) — `server/polar/web_backoffice/organizations/endpoints.py:1284`
   - PR 标题：feat(backoffice): create plain threads
   - 提示：控制流 with 的记录的嵌套深度为 7，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   with tag.a(
                                   href=thread_url,
                                   target="_blank",
                                   classes="btn btn-primary",
                               ):
                                   text("🔗 Open Plain Thread")
   ```
19. **[polarsource/polar#6883](https://github.com/polarsource/polar/pull/6883)** (`polar_targeted`) — `server/polar/web_backoffice/organizations/endpoints.py:1290`
   - PR 标题：feat(backoffice): create plain threads
   - 提示：控制流 with 的记录的嵌套深度为 7，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   with tag.button(
                                   type="button",
                                   classes="btn",
                                   hx_get=str(
                                       request.url_for(
                                           "organizations:clear_modal",
                                           id=organization.id,
                                       )
                                   ),
                                   hx_target="#modal",
   ... (truncated)
   ```
20. **[polarsource/polar#6883](https://github.com/polarsource/polar/pull/6883)** (`polar_targeted`) — `server/polar/web_backoffice/organizations/endpoints.py:1303`
   - PR 标题：feat(backoffice): create plain threads
   - 提示：控制流 with 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   with tag.div(
                           classes="modal-backdrop",
                           hx_get=str(
                               request.url_for(
                                   "organizations:clear_modal", id=organization.id
                               )
                           ),
                           hx_target="#modal",
                       ):
                           pass
   ```
21. **[polarsource/polar#6883](https://github.com/polarsource/polar/pull/6883)** (`polar_targeted`) — `server/polar/web_backoffice/organizations/endpoints.py:1814`
   - PR 标题：feat(backoffice): create plain threads
   - 提示：控制流 with 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   with tag.form(
                           id="create-thread-form",
                           hx_post=str(
                               request.url_for(
                                   "organizations:create_plain_thread", id=organization.id
                               )
                           ),
                           hx_target="#modal",
                       ):
                           with tag.div(classes="form-control w-full mt-4"):
                               with tag.label(class
   ... (truncated)
   ```
22. **[polarsource/polar#8558](https://github.com/polarsource/polar/pull/8558)** (`polar_targeted`) — `server/polar/backoffice/organizations_v2/views/modals/delete_stripe_modal.py:52`
   - PR 标题：feat/backoffice: add option to unlink stripe account
   - 提示：控制流 with 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   with tag.form(method="dialog"):
                               with button(ghost=True):
                                   text("Cancel")
   ```
23. **[polarsource/polar#8558](https://github.com/polarsource/polar/pull/8558)** (`polar_targeted`) — `server/polar/backoffice/organizations_v2/views/modals/delete_stripe_modal.py:53`
   - PR 标题：feat/backoffice: add option to unlink stripe account
   - 提示：控制流 with 的记录的嵌套深度为 6，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   with button(ghost=True):
                                   text("Cancel")
   ```
24. **[polarsource/polar#8558](https://github.com/polarsource/polar/pull/8558)** (`polar_targeted`) — `server/polar/backoffice/organizations_v2/views/modals/delete_stripe_modal.py:55`
   - PR 标题：feat/backoffice: add option to unlink stripe account
   - 提示：控制流 with 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   with button(type="submit", variant="error"):
                               text("Delete Stripe Account")
   ```
25. **[polarsource/polar#8558](https://github.com/polarsource/polar/pull/8558)** (`polar_targeted`) — `server/polar/backoffice/organizations_v2/views/modals/disconnect_stripe_modal.py:51`
   - PR 标题：feat/backoffice: add option to unlink stripe account
   - 提示：控制流 with 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   with tag.form(method="dialog"):
                               with button(ghost=True):
                                   text("Cancel")
   ```
26. **[polarsource/polar#8558](https://github.com/polarsource/polar/pull/8558)** (`polar_targeted`) — `server/polar/backoffice/organizations_v2/views/modals/disconnect_stripe_modal.py:52`
   - PR 标题：feat/backoffice: add option to unlink stripe account
   - 提示：控制流 with 的记录的嵌套深度为 6，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   with button(ghost=True):
                                   text("Cancel")
   ```
27. **[polarsource/polar#8558](https://github.com/polarsource/polar/pull/8558)** (`polar_targeted`) — `server/polar/backoffice/organizations_v2/views/modals/disconnect_stripe_modal.py:54`
   - PR 标题：feat/backoffice: add option to unlink stripe account
   - 提示：控制流 with 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   with button(type="submit", variant="warning"):
                               text("Disconnect Stripe Account")
   ```
28. **[polarsource/polar#8558](https://github.com/polarsource/polar/pull/8558)** (`polar_targeted`) — `server/polar/backoffice/organizations_v2/views/sections/account_section.py:138`
   - PR 标题：feat/backoffice: add option to unlink stripe account
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if (
                               account.account_type == AccountType.stripe
                               and account.stripe_id
                           ):
                               with tag.div(classes="pt-4 border-t border-base-300"):
                                   with tag.div(classes="text-sm font-semibold mb-3"):
                                       text("Account Actions")
   
                                   with tag.div(classes="flex flex-wrap gap-2"):
   ... (truncated)
   ```
29. **[polarsource/polar#8558](https://github.com/polarsource/polar/pull/8558)** (`polar_targeted`) — `server/polar/backoffice/organizations_v2/views/sections/account_section.py:142`
   - PR 标题：feat/backoffice: add option to unlink stripe account
   - 提示：控制流 with 的记录的嵌套深度为 6，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   with tag.div(classes="pt-4 border-t border-base-300"):
                                   with tag.div(classes="text-sm font-semibold mb-3"):
                                       text("Account Actions")
   
                                   with tag.div(classes="flex flex-wrap gap-2"):
                                       with button(
                                           variant="warning",
                                           size="sm",
                                           hx_
   ... (truncated)
   ```
30. **[polarsource/polar#8558](https://github.com/polarsource/polar/pull/8558)** (`polar_targeted`) — `server/polar/backoffice/organizations_v2/views/sections/account_section.py:143`
   - PR 标题：feat/backoffice: add option to unlink stripe account
   - 提示：控制流 with 的记录的嵌套深度为 7，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   with tag.div(classes="text-sm font-semibold mb-3"):
                                       text("Account Actions")
   ```
31. **[polarsource/polar#8558](https://github.com/polarsource/polar/pull/8558)** (`polar_targeted`) — `server/polar/backoffice/organizations_v2/views/sections/account_section.py:146`
   - PR 标题：feat/backoffice: add option to unlink stripe account
   - 提示：控制流 with 的记录的嵌套深度为 7，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   with tag.div(classes="flex flex-wrap gap-2"):
                                       with button(
                                           variant="warning",
                                           size="sm",
                                           hx_get=str(
                                               request.url_for(
                                                   "organizations-v2:disconnect_stripe_account",
                                                   organization_id=self
   ... (truncated)
   ```
32. **[polarsource/polar#8558](https://github.com/polarsource/polar/pull/8558)** (`polar_targeted`) — `server/polar/backoffice/organizations_v2/views/sections/account_section.py:147`
   - PR 标题：feat/backoffice: add option to unlink stripe account
   - 提示：控制流 with 的记录的嵌套深度为 8，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   with button(
                                           variant="warning",
                                           size="sm",
                                           hx_get=str(
                                               request.url_for(
                                                   "organizations-v2:disconnect_stripe_account",
                                                   organization_id=self.org.id,
                                               )
   ... (truncated)
   ```
33. **[polarsource/polar#8558](https://github.com/polarsource/polar/pull/8558)** (`polar_targeted`) — `server/polar/backoffice/organizations_v2/views/sections/account_section.py:160`
   - PR 标题：feat/backoffice: add option to unlink stripe account
   - 提示：控制流 with 的记录的嵌套深度为 8，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   with button(
                                           variant="error",
                                           size="sm",
                                           hx_get=str(
                                               request.url_for(
                                                   "organizations-v2:delete_stripe_account",
                                                   organization_id=self.org.id,
                                               )
   ... (truncated)
   ```

### `api.pydantic_field_removed_or_type_changed` (`breaking_impact` · 30 条 / 8 PR)

1. **[Netflix/dispatch#2700](https://github.com/Netflix/dispatch/pull/2700)** (`dispatch_random`) — `src/dispatch/case/models.py:246`
   - PR 标题：Enhancement/case notifications
   - 提示：Pydantic 模型 CaseUpdate 发生破坏性结构变更：字段类型变更 (case_priority: CasePriorityRead → CasePriorityBase | None, case_severity: CaseSeverityRead → CaseSeverityBase | None, case_type: CaseTypeRead → CaseTypeBase | None)。
   ```python
   class CaseUpdate(CaseBase):
       assignee: Optional[UserRead]
       case_priority: Optional[CasePriorityBase]
       case_severity: Optional[CaseSeverityBase]
       case_type: Optional[CaseTypeBase]
       duplicates: Optional[List[CaseRead]] = []
       related: Optional[List[CaseRead]] = []
       escalated_at: Optional[datetime] = None
       incidents: Optional[List[IncidentReadMinimal]] = []
       reported_at: Optional[datetime] = None
       tags: Optional[List[TagRead]] = []
       triage_at: Opt
   ... (truncated)
   ```
2. **[Netflix/dispatch#2700](https://github.com/Netflix/dispatch/pull/2700)** (`dispatch_random`) — `src/dispatch/search_filter/models.py:39`
   - PR 标题：Enhancement/case notifications
   - 提示：Pydantic 模型 SearchFilterBase 发生破坏性结构变更：删除既有字段 ['type']。
   ```python
   class SearchFilterBase(DispatchBase):
       expression: List[dict]
       name: NameStr
       type: Optional[str]
       description: Optional[str] = Field(None, nullable=True)
   ```
3. **[Netflix/dispatch#2788](https://github.com/Netflix/dispatch/pull/2788)** (`dispatch_random`) — `src/dispatch/case/models.py:264`
   - PR 标题：Bugfix/incident-endpoint-performance
   - 提示：Pydantic 模型 CasePagination 发生破坏性结构变更：字段类型变更 (items: list[CaseRead] → list[CaseReadMinimal])。
   ```python
   class CasePagination(DispatchBase):
       items: List[CaseReadMinimal] = []
       itemsPerPage: int
       page: int
       total: int
   ```
4. **[Netflix/dispatch#2788](https://github.com/Netflix/dispatch/pull/2788)** (`dispatch_random`) — `src/dispatch/case/models.py:216`
   - PR 标题：Bugfix/incident-endpoint-performance
   - 提示：Pydantic 模型 CaseRead 发生破坏性结构变更：字段类型变更 (duplicates: list[CaseReadNested] | None → list[CaseReadMinimal] | None, incidents: list[IncidentRead] | None → list[IncidentReadMinimal] | None, related: list[CaseReadNested] | None → list[CaseReadMinimal] | None)。
   ```python
   class CaseRead(CaseBase):
       id: PrimaryKey
       assignee: Optional[UserRead]
       case_priority: CasePriorityRead
       case_severity: CaseSeverityRead
       case_type: CaseTypeRead
       closed_at: Optional[datetime] = None
       created_at: Optional[datetime] = None
       documents: Optional[List[DocumentRead]] = []
       duplicates: Optional[List[CaseReadMinimal]] = []
       escalated_at: Optional[datetime] = None
       events: Optional[List[EventRead]] = []
       groups: Optional[List[Grou
   ... (truncated)
   ```
5. **[Netflix/dispatch#2788](https://github.com/Netflix/dispatch/pull/2788)** (`dispatch_random`) — `src/dispatch/case/models.py:241`
   - PR 标题：Bugfix/incident-endpoint-performance
   - 提示：Pydantic 模型 CaseUpdate 发生破坏性结构变更：字段类型变更 (incidents: list[IncidentRead] | None → list[IncidentReadMinimal] | None)。
   ```python
   class CaseUpdate(CaseBase):
       assignee: Optional[UserRead]
       case_priority: CasePriorityRead
       case_severity: CaseSeverityRead
       case_type: CaseTypeRead
       duplicates: Optional[List[CaseRead]] = []
       related: Optional[List[CaseRead]] = []
       escalated_at: Optional[datetime] = None
       incidents: Optional[List[IncidentReadMinimal]] = []
       reported_at: Optional[datetime] = None
       tags: Optional[List[TagRead]] = []
       triage_at: Optional[datetime] = None
   
       @v
   ... (truncated)
   ```
6. **[Netflix/dispatch#2788](https://github.com/Netflix/dispatch/pull/2788)** (`dispatch_random`) — `src/dispatch/data/source/models.py:122`
   - PR 标题：Bugfix/incident-endpoint-performance
   - 提示：Pydantic 模型 SourceBase 发生破坏性结构变更：字段类型变更 (queries: list[QueryReadNested] | None → list[QueryReadMinimal] | None)。
   ```python
   class SourceBase(DispatchBase):
       name: Optional[str] = Field(None, nullable=False)
       description: Optional[str] = Field(None, nullable=True)
       data_last_loaded_at: Optional[datetime] = Field(None, nullable=True, title="Last Loaded")
       sampling_rate: Optional[int] = Field(
           None,
           nullable=True,
           title="Sampling Rate",
           lt=101,
           gt=1,
           description="Rate at which data is sampled (as a percentage) 100% meaning all data is captur
   ... (truncated)
   ```
7. **[Netflix/dispatch#2788](https://github.com/Netflix/dispatch/pull/2788)** (`dispatch_random`) — `src/dispatch/feedback/models.py:45`
   - PR 标题：Bugfix/incident-endpoint-performance
   - 提示：Pydantic 模型 FeedbackBase 发生破坏性结构变更：字段类型变更 (incident: IncidentReadNested | None → IncidentReadMinimal | None)。
   ```python
   class FeedbackBase(DispatchBase):
       created_at: Optional[datetime]
       rating: FeedbackRating = FeedbackRating.very_satisfied
       feedback: Optional[str] = Field(None, nullable=True)
       incident: Optional[IncidentReadMinimal]
       participant: Optional[ParticipantRead]
   ```
8. **[Netflix/dispatch#2788](https://github.com/Netflix/dispatch/pull/2788)** (`dispatch_random`) — `src/dispatch/incident/models.py:351`
   - PR 标题：Bugfix/incident-endpoint-performance
   - 提示：Pydantic 模型 IncidentPagination 发生破坏性结构变更：字段类型变更 (items: list[IncidentRead] → list[IncidentReadMinimal])。
   ```python
   class IncidentPagination(DispatchBase):
       total: int
       itemsPerPage: int
       page: int
       items: List[IncidentReadMinimal] = []
   ```
9. **[Netflix/dispatch#2788](https://github.com/Netflix/dispatch/pull/2788)** (`dispatch_random`) — `src/dispatch/incident/models.py:276`
   - PR 标题：Bugfix/incident-endpoint-performance
   - 提示：Pydantic 模型 IncidentReadMinimal 发生破坏性结构变更：删除既有字段 ['cases', 'duplicates']；字段类型变更 (commander: ParticipantRead | None → ParticipantReadMinimal | None, incident_priority: IncidentPriorityRead → IncidentPriorityReadMinimal, incident_severity: IncidentSeverityRead → IncidentSeverityReadMinimal, incident_type: IncidentTypeRead → IncidentTypeReadMinimal, reporter: ParticipantRead | None → ParticipantReadMinimal | None, tags: list[TagRead] | None → list[TagReadMinimal] | None)。
   ```python
   class IncidentReadMinimal(IncidentBase):
       id: PrimaryKey
       closed_at: Optional[datetime] = None
       commander: Optional[ParticipantReadMinimal]
       commanders_location: Optional[str]
       created_at: Optional[datetime] = None
       incident_priority: IncidentPriorityReadMinimal
       incident_severity: IncidentSeverityReadMinimal
       incident_type: IncidentTypeReadMinimal
       name: Optional[NameStr]
       participants_location: Optional[str]
       participants_team: Optional[str]
   ... (truncated)
   ```
10. **[Netflix/dispatch#2788](https://github.com/Netflix/dispatch/pull/2788)** (`dispatch_random`) — `src/dispatch/incident/models.py:304`
   - PR 标题：Bugfix/incident-endpoint-performance
   - 提示：Pydantic 模型 IncidentUpdate 发生破坏性结构变更：字段类型变更 (duplicates: list[IncidentReadNested] | None → list[IncidentReadMinimal] | None)。
   ```python
   class IncidentUpdate(IncidentBase):
       cases: Optional[List[CaseRead]] = []
       commander: Optional[ParticipantUpdate]
       duplicates: Optional[List[IncidentReadMinimal]] = []
       incident_costs: Optional[List[IncidentCostUpdate]] = []
       incident_priority: IncidentPriorityBase
       incident_severity: IncidentSeverityBase
       incident_type: IncidentTypeBase
       reported_at: Optional[datetime] = None
       reporter: Optional[ParticipantUpdate]
       stable_at: Optional[datetime]
   ... (truncated)
   ```
11. **[Netflix/dispatch#2788](https://github.com/Netflix/dispatch/pull/2788)** (`dispatch_random`) — `src/dispatch/incident/priority/models.py:80`
   - PR 标题：Bugfix/incident-endpoint-performance
   - 提示：Pydantic 模型 IncidentPriorityPagination 发生破坏性结构变更：字段类型变更 (items: list[IncidentPriorityRead] → list[IncidentPriorityReadMinimal])。
   ```python
   class IncidentPriorityPagination(DispatchBase):
       total: int
       items: List[IncidentPriorityReadMinimal] = []
   ```
12. **[Netflix/dispatch#2788](https://github.com/Netflix/dispatch/pull/2788)** (`dispatch_random`) — `src/dispatch/incident/severity/models.py:74`
   - PR 标题：Bugfix/incident-endpoint-performance
   - 提示：Pydantic 模型 IncidentSeverityPagination 发生破坏性结构变更：字段类型变更 (items: list[IncidentSeverityRead] → list[IncidentSeverityReadMinimal])。
   ```python
   class IncidentSeverityPagination(DispatchBase):
       total: int
       items: List[IncidentSeverityReadMinimal] = []
   ```
13. **[Netflix/dispatch#2788](https://github.com/Netflix/dispatch/pull/2788)** (`dispatch_random`) — `src/dispatch/incident/type/models.py:126`
   - PR 标题：Bugfix/incident-endpoint-performance
   - 提示：Pydantic 模型 IncidentTypePagination 发生破坏性结构变更：字段类型变更 (items: list[IncidentTypeRead] → list[IncidentTypeReadMinimal])。
   ```python
   class IncidentTypePagination(DispatchBase):
       total: int
       items: List[IncidentTypeReadMinimal] = []
   ```
14. **[Netflix/dispatch#2788](https://github.com/Netflix/dispatch/pull/2788)** (`dispatch_random`) — `src/dispatch/individual/models.py:88`
   - PR 标题：Bugfix/incident-endpoint-performance
   - 提示：Pydantic 模型 IndividualContactPagination 发生破坏性结构变更：字段类型变更 (items: list[IndividualContactRead] → list[IndividualContactReadMinimal])。
   ```python
   class IndividualContactPagination(DispatchBase):
       total: int
       items: List[IndividualContactReadMinimal] = []
   ```
15. **[Netflix/dispatch#2788](https://github.com/Netflix/dispatch/pull/2788)** (`dispatch_random`) — `src/dispatch/participant_role/models.py:48`
   - PR 标题：Bugfix/incident-endpoint-performance
   - 提示：Pydantic 模型 ParticipantRolePagination 发生破坏性结构变更：字段类型变更 (items: list[ParticipantRoleRead] → list[ParticipantRoleReadMinimal])。
   ```python
   class ParticipantRolePagination(ParticipantRoleBase):
       total: int
       items: List[ParticipantRoleReadMinimal] = []
   ```
16. **[Netflix/dispatch#2788](https://github.com/Netflix/dispatch/pull/2788)** (`dispatch_random`) — `src/dispatch/tag/models.py:71`
   - PR 标题：Bugfix/incident-endpoint-performance
   - 提示：Pydantic 模型 TagPagination 发生破坏性结构变更：字段类型变更 (items: list[TagRead] → list[TagReadMinimal])。
   ```python
   class TagPagination(DispatchBase):
       items: List[TagReadMinimal]
       total: int
   ```
17. **[Netflix/dispatch#2788](https://github.com/Netflix/dispatch/pull/2788)** (`dispatch_random`) — `src/dispatch/tag_type/models.py:51`
   - PR 标题：Bugfix/incident-endpoint-performance
   - 提示：Pydantic 模型 TagTypePagination 发生破坏性结构变更：字段类型变更 (items: list[TagTypeRead] → list[TagTypeReadMinimal])。
   ```python
   class TagTypePagination(DispatchBase):
       items: List[TagTypeReadMinimal]
       total: int
   ```
18. **[Netflix/dispatch#2788](https://github.com/Netflix/dispatch/pull/2788)** (`dispatch_random`) — `src/dispatch/task/models.py:94`
   - PR 标题：Bugfix/incident-endpoint-performance
   - 提示：Pydantic 模型 TaskBase 发生破坏性结构变更：字段类型变更 (incident: IncidentReadNested → IncidentReadMinimal)。
   ```python
   class TaskBase(ResourceBase):
       assignees: List[Optional[ParticipantRead]] = []
       created_at: Optional[datetime]
       creator: Optional[ParticipantRead]
       description: Optional[str] = Field(None, nullable=True)
       incident: IncidentReadMinimal
       owner: Optional[ParticipantRead]
       priority: Optional[str] = Field(None, nullable=True)
       resolve_by: Optional[datetime]
       resolved_at: Optional[datetime]
       resource_id: Optional[str] = Field(None, nullable=True)
       s
   ... (truncated)
   ```
19. **[Netflix/dispatch#2800](https://github.com/Netflix/dispatch/pull/2800)** (`dispatch_random`) — `src/dispatch/case/models.py:202`
   - PR 标题：Add participants to the Case model and add Case permissions
   - 提示：Pydantic 模型 CaseCreate 发生破坏性结构变更：字段类型变更 (assignee: UserRead | None → ParticipantUpdate | None)。
   ```python
   class CaseCreate(CaseBase):
       assignee: Optional[ParticipantUpdate]
       case_priority: Optional[CasePriorityRead]
       case_severity: Optional[CaseSeverityRead]
       case_type: Optional[CaseTypeRead]
       project: Optional[ProjectRead]
       reporter: Optional[ParticipantUpdate]
       tags: Optional[List[TagRead]] = []
   ```
20. **[Netflix/dispatch#2800](https://github.com/Netflix/dispatch/pull/2800)** (`dispatch_random`) — `src/dispatch/case/models.py:237`
   - PR 标题：Add participants to the Case model and add Case permissions
   - 提示：Pydantic 模型 CaseRead 发生破坏性结构变更：字段类型变更 (assignee: UserRead | None → ParticipantRead | None)。
   ```python
   class CaseRead(CaseBase):
       id: PrimaryKey
       assignee: Optional[ParticipantRead]
       case_priority: CasePriorityRead
       case_severity: CaseSeverityRead
       case_type: CaseTypeRead
       closed_at: Optional[datetime] = None
       created_at: Optional[datetime] = None
       documents: Optional[List[DocumentRead]] = []
       duplicates: Optional[List[CaseReadMinimal]] = []
       escalated_at: Optional[datetime] = None
       events: Optional[List[EventRead]] = []
       groups: Optional[Li
   ... (truncated)
   ```
21. **[Netflix/dispatch#2800](https://github.com/Netflix/dispatch/pull/2800)** (`dispatch_random`) — `src/dispatch/case/models.py:216`
   - PR 标题：Add participants to the Case model and add Case permissions
   - 提示：Pydantic 模型 CaseReadMinimal 发生破坏性结构变更：字段类型变更 (assignee: UserRead | None → ParticipantReadMinimal | None)。
   ```python
   class CaseReadMinimal(CaseBase):
       id: PrimaryKey
       assignee: Optional[ParticipantReadMinimal]
       case_priority: CasePriorityRead
       case_severity: CaseSeverityRead
       case_type: CaseTypeRead
       duplicates: Optional[List[CaseReadMinimal]] = []
       incidents: Optional[List[IncidentReadMinimal]] = []
       related: Optional[List[CaseReadMinimal]] = []
       closed_at: Optional[datetime] = None
       created_at: Optional[datetime] = None
       escalated_at: Optional[datetime] =
   ... (truncated)
   ```
22. **[Netflix/dispatch#2800](https://github.com/Netflix/dispatch/pull/2800)** (`dispatch_random`) — `src/dispatch/case/models.py:263`
   - PR 标题：Add participants to the Case model and add Case permissions
   - 提示：Pydantic 模型 CaseUpdate 发生破坏性结构变更：字段类型变更 (assignee: UserRead | None → ParticipantUpdate | None)。
   ```python
   class CaseUpdate(CaseBase):
       assignee: Optional[ParticipantUpdate]
       case_priority: Optional[CasePriorityBase]
       case_severity: Optional[CaseSeverityBase]
       case_type: Optional[CaseTypeBase]
       duplicates: Optional[List[CaseRead]] = []
       related: Optional[List[CaseRead]] = []
       escalated_at: Optional[datetime] = None
       incidents: Optional[List[IncidentReadMinimal]] = []
       reported_at: Optional[datetime] = None
       tags: Optional[List[TagRead]] = []
       triag
   ... (truncated)
   ```
23. **[Netflix/dispatch#4900](https://github.com/Netflix/dispatch/pull/4900)** (`dispatch_random`) — `src/dispatch/case/models.py:296`
   - PR 标题：Enable backend functionality of calculating case costs.
   - 提示：Pydantic 模型 CaseRead 发生破坏性结构变更：字段类型变更 (case_costs: list[CaseCostRead] | None → list[CaseCostRead])。
   ```python
   class CaseRead(CaseBase):
       id: PrimaryKey
       assignee: Optional[ParticipantRead]
       case_costs: List[CaseCostRead] = []
       case_priority: CasePriorityRead
       case_severity: CaseSeverityRead
       case_type: CaseTypeRead
       closed_at: Optional[datetime] = None
       created_at: Optional[datetime] = None
       documents: Optional[List[DocumentRead]] = []
       duplicates: Optional[List[CaseReadMinimal]] = []
       escalated_at: Optional[datetime] = None
       events: Optional[List[
   ... (truncated)
   ```
24. **[Netflix/dispatch#4900](https://github.com/Netflix/dispatch/pull/4900)** (`dispatch_random`) — `src/dispatch/case/models.py:271`
   - PR 标题：Enable backend functionality of calculating case costs.
   - 提示：Pydantic 模型 CaseReadMinimal 发生破坏性结构变更：字段类型变更 (case_costs: list[CaseCostRead] | None → list[CaseCostRead])。
   ```python
   class CaseReadMinimal(CaseBase):
       id: PrimaryKey
       assignee: Optional[ParticipantReadMinimal]
       case_costs: List[CaseCostRead] = []
       case_priority: CasePriorityRead
       case_severity: CaseSeverityRead
       case_type: CaseTypeRead
       duplicates: Optional[List[CaseReadMinimal]] = []
       incidents: Optional[List[IncidentReadMinimal]] = []
       related: Optional[List[CaseReadMinimal]] = []
       closed_at: Optional[datetime] = None
       created_at: Optional[datetime] = None
   ... (truncated)
   ```
25. **[Netflix/dispatch#4900](https://github.com/Netflix/dispatch/pull/4900)** (`dispatch_random`) — `src/dispatch/case/models.py:327`
   - PR 标题：Enable backend functionality of calculating case costs.
   - 提示：Pydantic 模型 CaseUpdate 发生破坏性结构变更：字段类型变更 (case_costs: list[CaseCostUpdate] | None → list[CaseCostUpdate])。
   ```python
   class CaseUpdate(CaseBase):
       assignee: Optional[ParticipantUpdate]
       case_costs: List[CaseCostUpdate] = []
       case_priority: Optional[CasePriorityBase]
       case_severity: Optional[CaseSeverityBase]
       case_type: Optional[CaseTypeBase]
       closed_at: Optional[datetime] = None
       duplicates: Optional[List[CaseRead]] = []
       related: Optional[List[CaseRead]] = []
       reporter: Optional[ParticipantUpdate]
       escalated_at: Optional[datetime] = None
       incidents: Optiona
   ... (truncated)
   ```
26. **[polarsource/polar#2992](https://github.com/polarsource/polar/pull/2992)** (`polar_random`) — `server/polar/donation/schemas.py:64`
   - PR 标题：server/donations: list API
   - 提示：Pydantic 模型 DonationCreateStripePaymentIntent 发生破坏性结构变更：字段类型变更 (on_behalf_of_organization_id: UUID | None → UUID4 | None, to_organization_id: UUID → UUID4)。
   ```python
   class DonationCreateStripePaymentIntent(Schema):
       to_organization_id: UUID4
       email: str = Field(
           description="The donators email address. Receipts will be sent to this address."
       )
       amount: DonationCurrencyAmount
       setup_future_usage: Literal["on_session"] | None = Field(
           None, description="If the payment method should be saved for future usage."
       )
       on_behalf_of_organization_id: UUID4 | None = Field(
           None,
           description="The
   ... (truncated)
   ```
27. **[polarsource/polar#2992](https://github.com/polarsource/polar/pull/2992)** (`polar_random`) — `server/polar/donation/schemas.py:87`
   - PR 标题：server/donations: list API
   - 提示：Pydantic 模型 DonationUpdateStripePaymentIntent 发生破坏性结构变更：字段类型变更 (on_behalf_of_organization_id: UUID | None → UUID4 | None)。
   ```python
   class DonationUpdateStripePaymentIntent(Schema):
       email: str = Field(
           description="The donators email address. Receipts will be sent to this address."
       )
       amount: DonationCurrencyAmount
       setup_future_usage: Literal["on_session"] | None = Field(
           None, description="If the payment method should be saved for future usage."
       )
       on_behalf_of_organization_id: UUID4 | None = Field(
           None,
           description="The organization to give credit to
   ... (truncated)
   ```
28. **[polarsource/polar#2999](https://github.com/polarsource/polar/pull/2999)** (`polar_random`) — `server/polar/transaction/schemas.py:54`
   - PR 标题：Donations pages
   - 提示：Pydantic 模型 TransactionDonation 发生破坏性结构变更：删除既有字段 ['donor', 'message']。
   ```python
   class TransactionDonation(TimestampedSchema):
       id: UUID4
       to_organization: TransactionOrganization | None = None
       donor: TransactionOrganization | TransactionUser | None = None
       message: str | None = None
   ```
29. **[polarsource/polar#8183](https://github.com/polarsource/polar/pull/8183)** (`polar_random`) — `server/polar/notifications/notification.py:92`
   - PR 标题：Revert "Add more details to order email"
   - 提示：Pydantic 模型 MaintainerNewProductSaleNotificationPayload 发生破坏性结构变更：删除既有字段 ['billing_address_city', 'billing_address_country', 'billing_address_line1', 'billing_reason', 'customer_email', 'order_date', 'order_id', 'organization_slug', 'product_image_url']；字段类型变更 (customer_name: str | None → str)。
   ```python
   class MaintainerNewProductSaleNotificationPayload(NotificationPayloadBase):
       customer_name: str
       product_name: str
       product_price_amount: int
       organization_name: str
   
       @computed_field
       def formatted_price_amount(self) -> str:
           return format_currency(self.product_price_amount / 100, "USD", locale="en_US")
   
       def subject(self) -> str:
           return f"You've made a new sale ({self.formatted_price_amount})!"
   
       @classmethod
       def template_name(cls)
   ... (truncated)
   ```
30. **[polarsource/polar#1237](https://github.com/polarsource/polar/pull/1237)** (`polar_targeted`) — `server/polar/issue/schemas.py:294`
   - PR 标题：Rename default embed badge label
   - 提示：Pydantic 模型 IssueCreate 发生破坏性结构变更：删除既有字段 ['pledge_badge_currently_embedded']。
   ```python
   class IssueCreate(IssueAndPullRequestBase):
       external_lookup_key: str | None = None
       has_pledge_badge_label: bool = False
       pledge_badge_embedded_at: datetime | None = None
       positive_reactions_count: int = 0
       total_engagement_count: int = 0
   
       @classmethod
       def from_github(
           cls,
           data: Union[
               github.rest.Issue,
               github.webhooks.Issue,
               github.webhooks.IssuesOpenedPropIssue,
               github.webhooks.IssuesC
   ... (truncated)
   ```

### `api.pydantic_required_field_added` (`breaking_impact` · 16 条 / 11 PR)

1. **[Netflix/dispatch#1935](https://github.com/Netflix/dispatch/pull/1935)** (`dispatch_random`) — `src/dispatch/organization/models.py:56`
   - PR 标题：Disables the name field when editing an organization
   - 提示：Pydantic 模型 OrganizationUpdate 新增必填字段 ['id']，可能导致未传该字段的既有请求校验失败。
   ```python
   class OrganizationUpdate(DispatchBase):
       id: Optional[PrimaryKey]
       description: Optional[str] = Field(None, nullable=True)
       default: Optional[bool] = Field(False, nullable=True)
       banner_enabled: Optional[bool] = Field(False, nullable=True)
       banner_color: Optional[Color] = Field(None, nullable=True)
       banner_text: Optional[NameStr] = Field(None, nullable=True)
   ```
2. **[Netflix/dispatch#2700](https://github.com/Netflix/dispatch/pull/2700)** (`dispatch_random`) — `src/dispatch/case/type/models.py:85`
   - PR 标题：Enhancement/case notifications
   - 提示：Pydantic 模型 CaseTypeBase 新增必填字段 ['conversation_target']，可能导致未传该字段的既有请求校验失败。
   ```python
   class CaseTypeBase(DispatchBase):
       case_template_document: Optional[Document]
       conversation_target: Optional[str]
       default: Optional[bool] = False
       description: Optional[str] = Field(None, nullable=True)
       enabled: Optional[bool]
       exclude_from_metrics: Optional[bool] = False
       incident_type: Optional[IncidentType]
       name: NameStr
       oncall_service: Optional[Service]
       plugin_metadata: List[PluginMetadata] = []
       project: Optional[ProjectRead]
       vis
   ... (truncated)
   ```
3. **[Netflix/dispatch#2700](https://github.com/Netflix/dispatch/pull/2700)** (`dispatch_random`) — `src/dispatch/search_filter/models.py:48`
   - PR 标题：Enhancement/case notifications
   - 提示：Pydantic 模型 SearchFilterRead 新增必填字段 ['creator']，可能导致未传该字段的既有请求校验失败。
   ```python
   class SearchFilterRead(SearchFilterBase):
       id: PrimaryKey
       creator: UserRead
   ```
4. **[Netflix/dispatch#2800](https://github.com/Netflix/dispatch/pull/2800)** (`dispatch_random`) — `src/dispatch/case/models.py:202`
   - PR 标题：Add participants to the Case model and add Case permissions
   - 提示：Pydantic 模型 CaseCreate 新增必填字段 ['reporter']，可能导致未传该字段的既有请求校验失败。
   ```python
   class CaseCreate(CaseBase):
       assignee: Optional[ParticipantUpdate]
       case_priority: Optional[CasePriorityRead]
       case_severity: Optional[CaseSeverityRead]
       case_type: Optional[CaseTypeRead]
       project: Optional[ProjectRead]
       reporter: Optional[ParticipantUpdate]
       tags: Optional[List[TagRead]] = []
   ```
5. **[Netflix/dispatch#3545](https://github.com/Netflix/dispatch/pull/3545)** (`dispatch_random`) — `src/dispatch/case/models.py:262`
   - PR 标题：Add's reporter to Case model and displays in UI
   - 提示：Pydantic 模型 CaseRead 新增必填字段 ['reporter']，可能导致未传该字段的既有请求校验失败。
   ```python
   class CaseRead(CaseBase):
       id: PrimaryKey
       assignee: Optional[ParticipantRead]
       case_priority: CasePriorityRead
       case_severity: CaseSeverityRead
       case_type: CaseTypeRead
       closed_at: Optional[datetime] = None
       created_at: Optional[datetime] = None
       documents: Optional[List[DocumentRead]] = []
       duplicates: Optional[List[CaseReadMinimal]] = []
       escalated_at: Optional[datetime] = None
       events: Optional[List[EventRead]] = []
       groups: Optional[Li
   ... (truncated)
   ```
6. **[Netflix/dispatch#3545](https://github.com/Netflix/dispatch/pull/3545)** (`dispatch_random`) — `src/dispatch/case/models.py:237`
   - PR 标题：Add's reporter to Case model and displays in UI
   - 提示：Pydantic 模型 CaseReadMinimal 新增必填字段 ['reporter']，可能导致未传该字段的既有请求校验失败。
   ```python
   class CaseReadMinimal(CaseBase):
       id: PrimaryKey
       assignee: Optional[ParticipantReadMinimal]
       case_priority: CasePriorityRead
       case_severity: CaseSeverityRead
       case_type: CaseTypeRead
       duplicates: Optional[List[CaseReadMinimal]] = []
       incidents: Optional[List[IncidentReadMinimal]] = []
       related: Optional[List[CaseReadMinimal]] = []
       closed_at: Optional[datetime] = None
       created_at: Optional[datetime] = None
       escalated_at: Optional[datetime] =
   ... (truncated)
   ```
7. **[Netflix/dispatch#3545](https://github.com/Netflix/dispatch/pull/3545)** (`dispatch_random`) — `src/dispatch/case/models.py:280`
   - PR 标题：Add's reporter to Case model and displays in UI
   - 提示：Pydantic 模型 CaseUpdate 新增必填字段 ['reporter']，可能导致未传该字段的既有请求校验失败。
   ```python
   class CaseUpdate(CaseBase):
       assignee: Optional[ParticipantUpdate]
       case_priority: Optional[CasePriorityBase]
       case_severity: Optional[CaseSeverityBase]
       case_type: Optional[CaseTypeBase]
       duplicates: Optional[List[CaseRead]] = []
       related: Optional[List[CaseRead]] = []
       reporter: Optional[ParticipantUpdate]
       escalated_at: Optional[datetime] = None
       incidents: Optional[List[IncidentReadMinimal]] = []
       reported_at: Optional[datetime] = None
       ta
   ... (truncated)
   ```
8. **[Netflix/dispatch#4899](https://github.com/Netflix/dispatch/pull/4899)** (`dispatch_random`) — `src/dispatch/participant_activity/models.py:36`
   - PR 标题：Create case costs, case cost types, and case cost models
   - 提示：Pydantic 模型 ParticipantActivityBase 新增必填字段 ['case']、将可选字段收紧为必填 ['ended_at', 'started_at']，可能导致未传该字段的既有请求校验失败。
   ```python
   class ParticipantActivityBase(DispatchBase):
       plugin_event: PluginEventRead
       started_at: datetime | None
       ended_at: datetime | None
       participant: ParticipantRead
       incident: IncidentRead | None
       case: CaseRead | None
   ```
9. **[Netflix/dispatch#4900](https://github.com/Netflix/dispatch/pull/4900)** (`dispatch_random`) — `src/dispatch/case/models.py:296`
   - PR 标题：Enable backend functionality of calculating case costs.
   - 提示：Pydantic 模型 CaseRead 新增必填字段 ['total_cost']，可能导致未传该字段的既有请求校验失败。
   ```python
   class CaseRead(CaseBase):
       id: PrimaryKey
       assignee: Optional[ParticipantRead]
       case_costs: List[CaseCostRead] = []
       case_priority: CasePriorityRead
       case_severity: CaseSeverityRead
       case_type: CaseTypeRead
       closed_at: Optional[datetime] = None
       created_at: Optional[datetime] = None
       documents: Optional[List[DocumentRead]] = []
       duplicates: Optional[List[CaseReadMinimal]] = []
       escalated_at: Optional[datetime] = None
       events: Optional[List[
   ... (truncated)
   ```
10. **[Netflix/dispatch#4900](https://github.com/Netflix/dispatch/pull/4900)** (`dispatch_random`) — `src/dispatch/case/models.py:271`
   - PR 标题：Enable backend functionality of calculating case costs.
   - 提示：Pydantic 模型 CaseReadMinimal 新增必填字段 ['total_cost']，可能导致未传该字段的既有请求校验失败。
   ```python
   class CaseReadMinimal(CaseBase):
       id: PrimaryKey
       assignee: Optional[ParticipantReadMinimal]
       case_costs: List[CaseCostRead] = []
       case_priority: CasePriorityRead
       case_severity: CaseSeverityRead
       case_type: CaseTypeRead
       duplicates: Optional[List[CaseReadMinimal]] = []
       incidents: Optional[List[IncidentReadMinimal]] = []
       related: Optional[List[CaseReadMinimal]] = []
       closed_at: Optional[datetime] = None
       created_at: Optional[datetime] = None
   ... (truncated)
   ```
11. **[Netflix/dispatch#4907](https://github.com/Netflix/dispatch/pull/4907)** (`dispatch_random`) — `src/dispatch/case/models.py:285`
   - PR 标题：feat: add self-join button and api to cases
   - 提示：Pydantic 模型 CaseReadMinimal 新增必填字段 ['dedicated_channel']，可能导致未传该字段的既有请求校验失败。
   ```python
   class CaseReadMinimal(CaseBase):
       id: PrimaryKey
       assignee: Optional[ParticipantReadMinimal]
       case_costs: Optional[List[CaseCostRead]] = []
       case_priority: CasePriorityRead
       case_severity: CaseSeverityRead
       case_type: CaseTypeRead
       duplicates: Optional[List[CaseReadMinimal]] = []
       incidents: Optional[List[IncidentReadMinimal]] = []
       related: Optional[List[CaseReadMinimal]] = []
       closed_at: Optional[datetime] = None
       created_at: Optional[dateti
   ... (truncated)
   ```
12. **[Netflix/dispatch#5037](https://github.com/Netflix/dispatch/pull/5037)** (`dispatch_targeted`) — `src/dispatch/signal/models.py:315`
   - PR 标题：Adds detection lifecyle to signal model
   - 提示：Pydantic 模型 SignalBase 新增必填字段 ['lifecycle']，可能导致未传该字段的既有请求校验失败。
   ```python
   class SignalBase(DispatchBase):
       case_priority: Optional[CasePriorityRead]
       case_type: Optional[CaseTypeRead]
       conversation_target: Optional[str]
       create_case: Optional[bool] = True
       created_at: Optional[datetime] = None
       default: Optional[bool] = False
       description: Optional[str]
       enabled: Optional[bool] = False
       external_id: str
       external_url: Optional[str]
       name: str
       oncall_service: Optional[Service]
       owner: str
       project: ProjectR
   ... (truncated)
   ```
13. **[Netflix/dispatch#5616](https://github.com/Netflix/dispatch/pull/5616)** (`dispatch_targeted`) — `src/dispatch/case/models.py:233`
   - PR 标题：feat(ui): allow project to have a display name separate from its key
   - 提示：Pydantic 模型 ProjectRead 新增必填字段 ['display_name']，可能导致未传该字段的既有请求校验失败。
   ```python
   class ProjectRead(DispatchBase):
       id: Optional[PrimaryKey]
       name: NameStr
       display_name: Optional[str]
       color: Optional[str]
       allow_self_join: Optional[bool] = Field(True, nullable=True)
   ```
14. **[Netflix/dispatch#5616](https://github.com/Netflix/dispatch/pull/5616)** (`dispatch_targeted`) — `src/dispatch/incident/priority/models.py:41`
   - PR 标题：feat(ui): allow project to have a display name separate from its key
   - 提示：Pydantic 模型 ProjectRead 新增必填字段 ['display_name']，可能导致未传该字段的既有请求校验失败。
   ```python
   class ProjectRead(DispatchBase):
       id: Optional[PrimaryKey]
       name: NameStr
       display_name: Optional[str]
   ```
15. **[polarsource/polar#8173](https://github.com/polarsource/polar/pull/8173)** (`polar_random`) — `server/polar/notifications/notification.py:95`
   - PR 标题：Add more details to order email
   - 提示：Pydantic 模型 MaintainerNewProductSaleNotificationPayload 新增必填字段 ['billing_reason', 'customer_email', 'order_date', 'order_id', 'organization_slug']，可能导致未传该字段的既有请求校验失败。
   ```python
   class MaintainerNewProductSaleNotificationPayload(NotificationPayloadBase):
       customer_email: str
       customer_name: str | None = None
       billing_address_country: str | None = None
       billing_address_city: str | None = None
       billing_address_line1: str | None = None
       product_name: str
       product_price_amount: int
       product_image_url: str | None = None
       order_id: str
       order_date: str
       organization_name: str
       organization_slug: str
       billing_reason: Or
   ... (truncated)
   ```
16. **[polarsource/polar#8183](https://github.com/polarsource/polar/pull/8183)** (`polar_random`) — `server/polar/notifications/notification.py:92`
   - PR 标题：Revert "Add more details to order email"
   - 提示：Pydantic 模型 MaintainerNewProductSaleNotificationPayload 将可选字段收紧为必填 ['customer_name']，可能导致未传该字段的既有请求校验失败。
   ```python
   class MaintainerNewProductSaleNotificationPayload(NotificationPayloadBase):
       customer_name: str
       product_name: str
       product_price_amount: int
       organization_name: str
   
       @computed_field
       def formatted_price_amount(self) -> str:
           return format_currency(self.product_price_amount / 100, "USD", locale="en_US")
   
       def subject(self) -> str:
           return f"You've made a new sale ({self.formatted_price_amount})!"
   
       @classmethod
       def template_name(cls)
   ... (truncated)
   ```

### `code.global_mutable_state` (`code_smell` · 10 条 / 6 PR)

1. **[Netflix/dispatch#2767](https://github.com/Netflix/dispatch/pull/2767)** (`dispatch_random`) — `src/dispatch/plugins/dispatch_slack/decorators.py:10`
   - PR 标题：Enhancement/slack bolt
   - 提示：模块或类体把 registered_funcs 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   registered_funcs = []
   ```
2. **[Netflix/dispatch#3553](https://github.com/Netflix/dispatch/pull/3553)** (`dispatch_random`) — `src/dispatch/messaging/strings.py:14`
   - PR 标题：Adds ability to snooze Slack reminders for tactical and executive reports
   - 提示：模块或类体把 reminder_select_values 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   reminder_select_values = {
       "thirty": {"message": "30 minutes", "value": 0.5},
       "one_hour": {"message": "1 hour", "value": 1},
       "two_hours": {"message": "2 hours", "value": 2},
   }
   ```
3. **[Netflix/dispatch#4172](https://github.com/Netflix/dispatch/pull/4172)** (`dispatch_random`) — `src/dispatch/plugins/base/v1.py:71`
   - PR 标题：Updated Feature: Activity-based Incident Cost Model
   - 提示：模块或类体把 plugin_events 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   plugin_events: Optional[List[IPluginEvent]] = []
   ```
4. **[Netflix/dispatch#4172](https://github.com/Netflix/dispatch/pull/4172)** (`dispatch_random`) — `src/dispatch/plugins/dispatch_slack/plugin.py:71`
   - PR 标题：Updated Feature: Activity-based Incident Cost Model
   - 提示：模块或类体把 plugin_events 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   plugin_events = [ChannelActivityEvent, ThreadActivityEvent]
   ```
5. **[Netflix/dispatch#4172](https://github.com/Netflix/dispatch/pull/4172)** (`dispatch_random`) — `src/dispatch/plugins/dispatch_test/conversation.py:18`
   - PR 标题：Updated Feature: Activity-based Incident Cost Model
   - 提示：模块或类体把 configuration 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   configuration = {"api_bot_token": "123"}
   ```
6. **[Netflix/dispatch#4172](https://github.com/Netflix/dispatch/pull/4172)** (`dispatch_random`) — `src/dispatch/plugins/dispatch_test/conversation.py:20`
   - PR 标题：Updated Feature: Activity-based Incident Cost Model
   - 提示：模块或类体把 plugin_events 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   plugin_events = [ChannelActivityEvent]
   ```
7. **[Netflix/dispatch#4900](https://github.com/Netflix/dispatch/pull/4900)** (`dispatch_random`) — `src/dispatch/case_cost_type/config.py:1`
   - PR 标题：Enable backend functionality of calculating case costs.
   - 提示：模块或类体把 default_case_cost_type 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   default_case_cost_type = {
       "name": "Response Cost",
       "description": "Cost associated with handling a case.",
       "category": "Primary",
       "details": {},
       "default": True,
       "editable": False,
   }
   ```
8. **[polarsource/polar#4974](https://github.com/polarsource/polar/pull/4974)** (`polar_random`) — `server/polar/checkout/endpoints.py:49`
   - PR 标题：server/checkout: improve schema of checkout errors
   - 提示：模块或类体把 CheckoutPaymentError 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   CheckoutPaymentError = {
       "description": "The payment failed.",
       "model": PaymentError.schema(),
   }
   ```
9. **[polarsource/polar#4974](https://github.com/polarsource/polar/pull/4974)** (`polar_random`) — `server/polar/checkout/endpoints.py:53`
   - PR 标题：server/checkout: improve schema of checkout errors
   - 提示：模块或类体把 CheckoutForbiddenError 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   CheckoutForbiddenError = {
       "description": "The checkout is expired or the customer already has an active subscription.",
       "model": Annotated[
           AlreadyActiveSubscriptionError.schema() | NotOpenCheckout.schema(),
           SetSchemaReference("CheckoutForbiddenError"),
       ],
   }
   ```
10. **[polarsource/polar#8195](https://github.com/polarsource/polar/pull/8195)** (`polar_random`) — `server/load_tests/scenarios/event_ingestion.py:97`
   - PR 标题：test: add load test for ingestion
   - 提示：模块或类体把 tasks 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   tasks = [EventIngestionTaskSet]
   ```

### `api.fastapi_route_contract_changed` (`breaking_impact` · 6 条 / 3 PR)

1. **[Netflix/dispatch#2226](https://github.com/Netflix/dispatch/pull/2226)** (`dispatch_random`) — `src/dispatch/auth/views.py:130`
   - PR 标题：Load user settings regardless of the auth provider used
   - 提示：FastAPI 路由端点 get_me 发生接口契约破坏性变更：删除既有参数 ['organization']。
   ```python
   def get_me(
       *,
       db_session: Session = Depends(get_db),
       current_user: DispatchUser = Depends(get_current_user),
   ):
       return current_user
   ```
2. **[Netflix/dispatch#2767](https://github.com/Netflix/dispatch/pull/2767)** (`dispatch_random`) — `src/dispatch/plugins/dispatch_slack/views.py:173`
   - PR 标题：Enhancement/slack bolt
   - 提示：FastAPI 路由端点 handle_action 被删除或移除了路由装饰器（原契约 [('/slack/action', 'POST')]），可能破坏既有调用方。
   ```python
   async def handle_action(
       request: Request,
       response: Response,
       organization: str,
       background_tasks: BackgroundTasks,
       x_slack_request_timestamp: int = Header(...),
       x_slack_signature: str = Header(...),
   ):
       """Handle all incoming Slack actions."""
       raw_request_body = bytes.decode(await request.body())
       request_body_form = await request.form()
       try:
           request = json.loads(request_body_form.get("payload"))
       except Exception:
           ra
   ... (truncated)
   ```
3. **[Netflix/dispatch#2767](https://github.com/Netflix/dispatch/pull/2767)** (`dispatch_random`) — `src/dispatch/plugins/dispatch_slack/views.py:132`
   - PR 标题：Enhancement/slack bolt
   - 提示：FastAPI 路由端点 handle_command 被删除或移除了路由装饰器（原契约 [('/slack/command', 'POST')]），可能破坏既有调用方。
   ```python
   async def handle_command(
       request: Request,
       response: Response,
       organization: str,
       background_tasks: BackgroundTasks,
       x_slack_request_timestamp: int = Header(...),
       x_slack_signature: str = Header(...),
   ):
       """Handle all incoming Slack commands."""
       raw_request_body = bytes.decode(await request.body())
       request_body_form = await request.form()
       request = request_body_form._dict
   
       # We verify the timestamp
       verify_timestamp(x_slack_requ
   ... (truncated)
   ```
4. **[Netflix/dispatch#2767](https://github.com/Netflix/dispatch/pull/2767)** (`dispatch_random`) — `src/dispatch/plugins/dispatch_slack/views.py:88`
   - PR 标题：Enhancement/slack bolt
   - 提示：FastAPI 路由端点 handle_event 被删除或移除了路由装饰器（原契约 [('/slack/event', 'POST')]），可能破坏既有调用方。
   ```python
   async def handle_event(
       event: EventEnvelope,
       request: Request,
       response: Response,
       organization: str,
       background_tasks: BackgroundTasks,
       x_slack_request_timestamp: int = Header(...),
       x_slack_signature: str = Header(...),
   ):
       """Handle all incoming Slack events."""
       raw_request_body = bytes.decode(await request.body())
   
       # We verify the timestamp
       verify_timestamp(x_slack_request_timestamp)
   
       # We verify the signature
       current_con
   ... (truncated)
   ```
5. **[Netflix/dispatch#2767](https://github.com/Netflix/dispatch/pull/2767)** (`dispatch_random`) — `src/dispatch/plugins/dispatch_slack/views.py:216`
   - PR 标题：Enhancement/slack bolt
   - 提示：FastAPI 路由端点 handle_menu 被删除或移除了路由装饰器（原契约 [('/slack/menu', 'POST')]），可能破坏既有调用方。
   ```python
   async def handle_menu(
       request: Request,
       response: Response,
       organization: str,
       x_slack_request_timestamp: int = Header(...),
       x_slack_signature: str = Header(...),
   ):
       """Handle all incoming Slack actions."""
       raw_request_body = bytes.decode(await request.body())
       request_body_form = await request.form()
       try:
           request = json.loads(request_body_form.get("payload"))
       except Exception:
           raise HTTPException(status_code=400, detail
   ... (truncated)
   ```
6. **[polarsource/polar#11718](https://github.com/polarsource/polar/pull/11718)** (`polar_targeted`) — `server/polar/organization/endpoints.py:117`
   - PR 标题：feat: add org member role management capabilities to dashboard
   - 提示：FastAPI 路由端点 list 被删除或移除了路由装饰器（原契约 [('/', 'GET')]），可能破坏既有调用方。
   ```python
   async def list(
       auth_subject: auth.OrganizationsRead,
       pagination: PaginationParamsQuery,
       sorting: sorting.ListSorting,
       slug: str | None = Query(None, description="Filter by slug."),
       session: AsyncReadSession = Depends(get_db_read_session),
   ) -> ListResource[OrganizationSchema]:
       """List organizations."""
       results, count = await organization_service.list(
           session,
           auth_subject,
           slug=slug,
           pagination=pagination,
   ... (truncated)
   ```

### `data.alembic_raw_sql_or_unique_lock` (`breaking_impact` · 5 条 / 5 PR)

1. **[Netflix/dispatch#2913](https://github.com/Netflix/dispatch/pull/2913)** (`dispatch_targeted`) — `src/dispatch/database/revisions/tenant/versions/2023-01-30_941efd922446.py:22`
   - PR 标题：Enhancement/case search filters
   - 提示：Alembic 迁移 upgrade() 执行原生 SQL（op.execute），绕过类型化迁移原语且可能带来锁表、数据变更与回滚风险。
   ```python
   op.execute("UPDATE search_filter SET subject = 'incident' WHERE subject is null")
   ```
2. **[Netflix/dispatch#5616](https://github.com/Netflix/dispatch/pull/5616)** (`dispatch_targeted`) — `src/dispatch/database/revisions/tenant/versions/2024-12-12_2d9e4d392ea4.py:27`
   - PR 标题：feat(ui): allow project to have a display name separate from its key
   - 提示：Alembic 迁移 upgrade() 执行原生 SQL（op.execute），绕过类型化迁移原语且可能带来锁表、数据变更与回滚风险。
   ```python
   op.execute("UPDATE project SET display_name = name")
   ```
3. **[polarsource/polar#2988](https://github.com/polarsource/polar/pull/2988)** (`polar_random`) — `server/migrations/versions/2024-04-02-1112_organization_donations_enabled.py:25`
   - PR 标题：server/organization: add opt-in flag for donations
   - 提示：Alembic 迁移 upgrade() 执行原生 SQL（op.execute），绕过类型化迁移原语且可能带来锁表、数据变更与回滚风险。
   ```python
   op.execute("UPDATE organizations SET donations_enabled=FALSE")
   ```
4. **[polarsource/polar#4966](https://github.com/polarsource/polar/pull/4966)** (`polar_random`) — `server/migrations/versions/2025-02-06-0949_fix_organization_subscription_settings.py:22`
   - PR 标题：server/organization: fix organization creation when passing explicitly None subscription settings
   - 提示：Alembic 迁移 upgrade() 执行原生 SQL（op.execute），绕过类型化迁移原语且可能带来锁表、数据变更与回滚风险。
   ```python
   op.execute("""
           UPDATE organizations
           SET subscription_settings = '{"allow_multiple_subscriptions": true, "allow_customer_updates": true, "proration_behavior": "prorate"}'::jsonb
           WHERE subscription_settings = 'null'::jsonb
       """)
   ```
5. **[polarsource/polar#1380](https://github.com/polarsource/polar/pull/1380)** (`polar_targeted`) — `server/migrations/versions/2023-10-06_fix_needs_confirmation.py:24`
   - PR 标题：server/issuse: migration fix for needs_confirmation_solved
   - 提示：Alembic 迁移 upgrade() 执行原生 SQL（op.execute），绕过类型化迁移原语且可能带来锁表、数据变更与回滚风险。
   ```python
   op.execute(
           "update issues set needs_confirmation_solved = false where needs_confirmation_solved = true and pledged_amount_sum = 0"
       )
   ```

### `data.alembic_destructive_migration` (`breaking_impact` · 3 条 / 3 PR)

1. **[Netflix/dispatch#2800](https://github.com/Netflix/dispatch/pull/2800)** (`dispatch_random`) — `src/dispatch/database/revisions/tenant/versions/2023-01-30_e4b4991dddcd.py:150`
   - PR 标题：Add participants to the Case model and add Case permissions
   - 提示：Alembic 迁移 upgrade() 包含破坏性操作 op.drop_column，上线后可能导致数据不可逆丢失或旧版本服务查询失败。
   ```python
   op.drop_column("case", "assignee_id")
   ```
2. **[Netflix/dispatch#2913](https://github.com/Netflix/dispatch/pull/2913)** (`dispatch_targeted`) — `src/dispatch/database/revisions/tenant/versions/2023-01-30_941efd922446.py:23`
   - PR 标题：Enhancement/case search filters
   - 提示：Alembic 迁移 upgrade() 包含破坏性操作 op.drop_column，上线后可能导致数据不可逆丢失或旧版本服务查询失败。
   ```python
   op.drop_column("search_filter", "type")
   ```
3. **[polarsource/polar#1237](https://github.com/polarsource/polar/pull/1237)** (`polar_targeted`) — `server/migrations/versions/2023-09-25_remove_pledge_badge_currently_embedded_.py:23`
   - PR 标题：Rename default embed badge label
   - 提示：Alembic 迁移 upgrade() 包含破坏性操作 op.drop_column，上线后可能导致数据不可逆丢失或旧版本服务查询失败。
   ```python
   op.drop_column("issues", "pledge_badge_currently_embedded")
   ```

### `data.alembic_irreversible_migration` (`breaking_impact` · 3 条 / 3 PR)

1. **[Netflix/dispatch#6126](https://github.com/Netflix/dispatch/pull/6126)** (`dispatch_targeted`) — `src/dispatch/database/revisions/tenant/versions/2025-07-11_aa87efd3d6c1.py:100`
   - PR 标题：feat(slack): adds slash command for read-in summaries
   - 提示：Alembic 迁移 downgrade() 函数体为空/pass，发布异常时无法通过标准降级脚本安全回滚。
   ```python
   def downgrade():
       # ### commands auto generated by Alembic - please adjust! ###
       pass
   ```
2. **[polarsource/polar#4966](https://github.com/polarsource/polar/pull/4966)** (`polar_random`) — `server/migrations/versions/2025-02-06-0949_fix_organization_subscription_settings.py:29`
   - PR 标题：server/organization: fix organization creation when passing explicitly None subscription settings
   - 提示：Alembic 迁移 downgrade() 函数体为空/pass，发布异常时无法通过标准降级脚本安全回滚。
   ```python
   def downgrade() -> None:
       pass
   ```
3. **[polarsource/polar#1380](https://github.com/polarsource/polar/pull/1380)** (`polar_targeted`) — `server/migrations/versions/2023-10-06_fix_needs_confirmation.py:30`
   - PR 标题：server/issuse: migration fix for needs_confirmation_solved
   - 提示：Alembic 迁移 downgrade() 函数体为空/pass，发布异常时无法通过标准降级脚本安全回滚。
   ```python
   def downgrade() -> None:
       pass
   ```

### `data.sqlalchemy_cascade_delete_introduced` (`breaking_impact` · 3 条 / 3 PR)

1. **[Netflix/dispatch#2700](https://github.com/Netflix/dispatch/pull/2700)** (`dispatch_random`) — `src/dispatch/conversation/models.py:17`
   - PR 标题：Enhancement/case notifications
   - 提示：SQLAlchemy 模型 Conversation.case_id 在既有模型新增 ondelete='CASCADE' 外键，删除父表记录时将级联清除子表数据。
   ```python
   case_id = Column(Integer, ForeignKey("case.id", ondelete="CASCADE"))
   ```
2. **[Netflix/dispatch#2800](https://github.com/Netflix/dispatch/pull/2800)** (`dispatch_random`) — `src/dispatch/participant/models.py:37`
   - PR 标题：Add participants to the Case model and add Case permissions
   - 提示：SQLAlchemy 模型 Participant.case_id 在既有模型新增 ondelete='CASCADE' 外键，删除父表记录时将级联清除子表数据。
   ```python
   case_id = Column(Integer, ForeignKey("case.id", ondelete="CASCADE", use_alter=True))
   ```
3. **[Netflix/dispatch#3545](https://github.com/Netflix/dispatch/pull/3545)** (`dispatch_random`) — `src/dispatch/case/models.py:92`
   - PR 标题：Add's reporter to Case model and displays in UI
   - 提示：SQLAlchemy 模型 Case.reporter_id 在既有模型新增 ondelete='CASCADE' 外键，删除父表记录时将级联清除子表数据。
   ```python
   reporter_id = Column(Integer, ForeignKey("participant.id", ondelete="CASCADE"))
   ```

### `data.sqlalchemy_column_removed_or_renamed` (`breaking_impact` · 3 条 / 3 PR)

1. **[Netflix/dispatch#2700](https://github.com/Netflix/dispatch/pull/2700)** (`dispatch_random`) — `src/dispatch/search_filter/models.py:28`
   - PR 标题：Enhancement/case notifications
   - 提示：SQLAlchemy 模型 SearchFilter 发生破坏性列变更：删除既有列属性 ['type']，可能导致 Alembic 生成删列迁移或引发查询异常。
   ```python
   class SearchFilter(Base, ProjectMixin):
       __table_args__ = (UniqueConstraint("name", "project_id"),)
   
       id = Column(Integer, primary_key=True)
       name = Column(String)
       description = Column(String)
       expression = Column(JSON, nullable=False, default=[])
       creator_id = Column(Integer, ForeignKey(DispatchUser.id))
       creator = relationship("DispatchUser", backref="search_filters")
       type = Column(String)
   
       search_vector = Column(
           TSVectorType("name", "
   ... (truncated)
   ```
2. **[Netflix/dispatch#3195](https://github.com/Netflix/dispatch/pull/3195)** (`dispatch_random`) — `src/dispatch/feedback/incident/models.py:18`
   - PR 标题：Adds support for collecting oncall service-related health metrics 
   - 提示：SQLAlchemy 模型 Feedback 发生破坏性列变更：删除既有列属性 ['feedback', 'rating']，可能导致 Alembic 生成删列迁移或引发线上查询异常。
   ```python
   class Feedback(TimeStampMixin, FeedbackMixin, Base):
       # Columns
       id = Column(Integer, primary_key=True)
   
       # Relationships
       incident_id = Column(Integer, ForeignKey("incident.id", ondelete="CASCADE"))
       participant_id = Column(Integer, ForeignKey("participant.id"))
   
       search_vector = Column(
           TSVectorType(
               "feedback",
               "rating",
               regconfig="pg_catalog.simple",
           )
       )
   
       @hybrid_property
       def project(self):
   ... (truncated)
   ```
3. **[polarsource/polar#1237](https://github.com/polarsource/polar/pull/1237)** (`polar_targeted`) — `server/polar/models/issue.py:272`
   - PR 标题：Rename default embed badge label
   - 提示：SQLAlchemy 模型 Issue 发生破坏性列变更：删除既有列属性 ['pledge_badge_currently_embedded']，可能导致 Alembic 生成删列迁移或引发线上查询异常。
   ```python
   class Issue(IssueFields, RecordModel):
       __tablename__ = "issues"
       __table_args__ = (
           UniqueConstraint("external_id"),
           UniqueConstraint("platform", "external_lookup_key"),
           UniqueConstraint("organization_id", "repository_id", "number"),
           # Search index
           Index("idx_issues_title_tsv", "title_tsv", postgresql_using="gin"),
           Index(
               "idx_issues_id_closed_at",
               "id",
               "issue_closed_at",
           ),
   ... (truncated)
   ```

### `code.assert_in_production` (`code_smell` · 2 条 / 2 PR)

1. **[polarsource/polar#4963](https://github.com/polarsource/polar/pull/4963)** (`polar_random`) — `server/scripts/platform_fees_migration.py:150`
   - PR 标题：server: bump dependencies
   - 提示：生产代码路径 server/scripts/platform_fees_migration.py 中新增 assert 语句。在 python -O 优化模式下将被跳过。此线索不表示优化已开启。
   ```python
   assert actual_percentage == polar_fee_percentage, (
                               f"Nope: {actual_percentage} != {polar_fee_percentage}"
                           )
   ```
2. **[polarsource/polar#1115](https://github.com/polarsource/polar/pull/1115)** (`polar_targeted`) — `server/polar/integrations/github/service/issue.py:566`
   - PR 标题：Refactor sync_external_org_with_repo_and_issue
   - 提示：生产代码路径 server/polar/integrations/github/service/issue.py 中新增 assert 语句。在 python -O 优化模式下将被跳过。此线索不表示优化已开启。
   ```python
   assert issue is not None
   ```

### `code.swallowed_exception` (`code_smell` · 2 条 / 2 PR)

1. **[polarsource/polar#8173](https://github.com/polarsource/polar/pull/8173)** (`polar_random`) — `server/polar/order/service.py:1553`
   - PR 标题：Add more details to order email
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except Exception:
                   pass
   ```
2. **[polarsource/polar#8189](https://github.com/polarsource/polar/pull/8189)** (`polar_random`) — `server/polar/order/service.py:1553`
   - PR 标题：Add more details to order email
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except Exception:
                   pass
   ```

### `api.fastapi_response_model_removed` (`backend_contract` · 1 条 / 1 PR)

1. **[Netflix/dispatch#2472](https://github.com/Netflix/dispatch/pull/2472)** (`dispatch_targeted`) — `src/dispatch/incident/views.py:265`
   - PR 标题：Sets response model to None for all delete endpoints to address breaking changes in FastAPI v0.80.0
   - 提示：FastAPI 路由 delete_incident 的 response_model 被显式设为 None（base=['IncidentRead'] → head=[]），可能失去出参字段裁剪与敏感字段过滤保护。
   ```python
   router.delete(
       "/{incident_id}",
       response_model=None,
       summary="Delete an incident.",
       dependencies=[Depends(PermissionsDependency([IncidentEditPermission]))],
   )
   ```

### `api.pydantic_validator_removed_or_weakened` (`backend_contract` · 1 条 / 1 PR)

1. **[Netflix/dispatch#2700](https://github.com/Netflix/dispatch/pull/2700)** (`dispatch_random`) — `src/dispatch/conversation/models.py:34`
   - PR 标题：Enhancement/case notifications
   - 提示：Pydantic 模型 ConversationRead 的输入校验约束被移除或放宽：移除校验方法 @validator set_description。
   ```python
   class ConversationRead(ConversationBase):
       description: Optional[str] = Field(None, nullable=True)
   
       @validator("description", pre=True, always=True)
       def set_description(cls, v):
           """Sets the description"""
           return INCIDENT_CONVERSATION_DESCRIPTION
   ```

### `code.hardcoded_secret` (`code_smell` · 1 条 / 1 PR)

1. **[Netflix/dispatch#2767](https://github.com/Netflix/dispatch/pull/2767)** (`dispatch_random`) — `src/dispatch/plugins/dispatch_slack/bolt.py:26`
   - PR 标题：Enhancement/slack bolt
   - 提示：绑定 token（关键字参数）的值是长度为 10 的 str 字面量。此线索只要求复核它是示例、测试夹具还是仓库中的字面量，不表示秘密已经确认，也不表示存在漏洞。
   ```python
   token="xoxb-valid"
   ```

### `code.mutable_default_argument` (`code_smell` · 1 条 / 1 PR)

1. **[Netflix/dispatch#2767](https://github.com/Netflix/dispatch/pull/2767)** (`dispatch_random`) — `src/dispatch/plugins/dispatch_slack/fields.py:140`
   - PR 标题：Enhancement/slack bolt
   - 提示：函数 timezone_picker_input 参数 initial_option 使用可变对象 (dict_display) 作为默认值。此线索不表示已发生串扰。
   ```python
   def timezone_picker_input(
       action_id: str = DefaultActionIds.timezone_picker_input,
       block_id: str = DefaultBlockIds.timezone_picker_input,
       initial_option: dict = {
           "text": TimezoneOptions.local.value,
           "value": TimezoneOptions.local.value,
       },
       label: str = "Timezone",
       **kwargs,
   ):
       """Builds a timezone picker input."""
       return static_select_block(
           action_id=action_id,
           block_id=block_id,
           initial_option=initial
   ... (truncated)
   ```

### `data.alembic_non_null_constraint_tightened` (`breaking_impact` · 1 条 / 1 PR)

1. **[polarsource/polar#2988](https://github.com/polarsource/polar/pull/2988)** (`polar_random`) — `server/migrations/versions/2024-04-02-1112_organization_donations_enabled.py:26`
   - PR 标题：server/organization: add opt-in flag for donations
   - 提示：Alembic 迁移 alter_column 将列收紧为 nullable=False 且未设置 server_default，存量 NULL 行会导致迁移失败。
   ```python
   op.alter_column("organizations", "donations_enabled", nullable=False)
   ```

### `data.sqlalchemy_non_null_tightened` (`breaking_impact` · 1 条 / 1 PR)

1. **[polarsource/polar#2988](https://github.com/polarsource/polar/pull/2988)** (`polar_random`) — `server/polar/models/organization.py:160`
   - PR 标题：server/organization: add opt-in flag for donations
   - 提示：SQLAlchemy 模型 Organization.donations_enabled 新增无 server_default 的非空列，对已有数据表执行迁移时可能因历史 NULL 值失败。
   ```python
   donations_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
   ```
