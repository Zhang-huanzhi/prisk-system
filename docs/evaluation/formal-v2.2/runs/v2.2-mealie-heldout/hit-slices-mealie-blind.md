# Prisk 真实 PR 命中 (`Hit`) 代码切片透明审阅清单

> 本文件直接汇总真实隔离开源 PR 批跑中 **57 条活跃规则** 触发的 `Hit` 告警与代码切片，用于直观核查哪些告警是高价值复核信号、哪些属于机械误报或高频噪音，并作为误报收敛与案例核验的透明依据。

- 统计口径：`research_only = True`
- 触发规则数：`15` 条
- 真实 `Hit` 总条目数：`124` 条

## 1. 触发规则分布速览

| Rule ID | 阵营 | 命中条目数 | 涉及 PR 数 | 队列分布 |
| :--- | :--- | :---: | :---: | :--- |
| `workflow.test_collaboration_gap` | `breaking_impact` | 27 | 27 | `mealie_random`: 20, `mealie_targeted`: 7 |
| `api.fastapi_route_contract_changed` | `breaking_impact` | 16 | 6 | `mealie_random`: 14, `mealie_targeted`: 2 |
| `api.pydantic_field_removed_or_type_changed` | `breaking_impact` | 16 | 7 | `mealie_random`: 16 |
| `data.sqlalchemy_non_null_tightened` | `breaking_impact` | 15 | 7 | `mealie_random`: 9, `mealie_targeted`: 6 |
| `api.pydantic_required_field_added` | `breaking_impact` | 12 | 10 | `mealie_random`: 9, `mealie_targeted`: 3 |
| `code.deep_control_flow` | `code_smell` | 9 | 5 | `mealie_random`: 7, `mealie_targeted`: 2 |
| `code.global_mutable_state` | `code_smell` | 9 | 7 | `mealie_random`: 8, `mealie_targeted`: 1 |
| `code.swallowed_exception` | `code_smell` | 6 | 5 | `mealie_random`: 4, `mealie_targeted`: 2 |
| `api.fastapi_router_or_middleware_removed` | `breaking_impact` | 4 | 4 | `mealie_random`: 3, `mealie_targeted`: 1 |
| `data.alembic_raw_sql_or_unique_lock` | `breaking_impact` | 4 | 3 | `mealie_random`: 4 |
| `data.alembic_irreversible_migration` | `breaking_impact` | 2 | 2 | `mealie_random`: 2 |
| `api.pydantic_validator_removed_or_weakened` | `backend_contract` | 1 | 1 | `mealie_random`: 1 |
| `code.unmanaged_open` | `code_smell` | 1 | 1 | `mealie_random`: 1 |
| `data.alembic_destructive_migration` | `breaking_impact` | 1 | 1 | `mealie_random`: 1 |
| `data.alembic_non_null_constraint_tightened` | `breaking_impact` | 1 | 1 | `mealie_targeted`: 1 |

## 2. 逐规则真实命中切片明细

### `workflow.test_collaboration_gap` (`breaking_impact` · 27 条 / 27 PR)

1. **[mealie-recipes/mealie#2832](https://github.com/mealie-recipes/mealie/pull/2832)** (`mealie_random`) — `dev/code-generation/gen_ts_locales.py:2`
   - PR 标题：feat: RTL Support for RTL Languages (Hebrew, Arabic)
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
2. **[mealie-recipes/mealie#2960](https://github.com/mealie-recipes/mealie/pull/2960)** (`mealie_random`) — `mealie/app.py:3`
   - PR 标题：fix (dev): Cors middleware
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
3. **[mealie-recipes/mealie#3422](https://github.com/mealie-recipes/mealie/pull/3422)** (`mealie_random`) — `mealie/core/security/providers/openid_provider.py:37`
   - PR 标题：feat: Add OIDC_USER_CLAIM
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
4. **[mealie-recipes/mealie#3475](https://github.com/mealie-recipes/mealie/pull/3475)** (`mealie_random`) — `mealie/db/models/recipe/recipe.py:263`
   - PR 标题：fix: Bad Recipe Rating Calc Preventing App Startup
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
5. **[mealie-recipes/mealie#3856](https://github.com/mealie-recipes/mealie/pull/3856)** (`mealie_random`) — `mealie/app.py:20`
   - PR 标题：docs: Update API Docs
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
6. **[mealie-recipes/mealie#3872](https://github.com/mealie-recipes/mealie/pull/3872)** (`mealie_random`) — `mealie/core/security/providers/openid_provider.py:41`
   - PR 标题：fix: Add a default value of list when a user's group is None
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
7. **[mealie-recipes/mealie#3875](https://github.com/mealie-recipes/mealie/pull/3875)** (`mealie_random`) — `mealie/services/scraper/scraper_strategies.py:47`
   - PR 标题：fix: Follow redirects during scraping
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
8. **[mealie-recipes/mealie#3882](https://github.com/mealie-recipes/mealie/pull/3882)** (`mealie_random`) — `mealie/services/backups_v2/alchemy_exporter.py:2`
   - PR 标题：fix: Use env variable to get alembic config file in exporter
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
9. **[mealie-recipes/mealie#4325](https://github.com/mealie-recipes/mealie/pull/4325)** (`mealie_random`) — `mealie/db/fixes/fix_migration_data.py:4`
   - PR 标题：fix: Handle Data With Invalid User
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
10. **[mealie-recipes/mealie#4328](https://github.com/mealie-recipes/mealie/pull/4328)** (`mealie_random`) — `mealie/schema/openai/recipe_ingredient.py:2`
   - PR 标题：fix: More Fault Tolerance with OpenAI Schemas
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
11. **[mealie-recipes/mealie#4803](https://github.com/mealie-recipes/mealie/pull/4803)** (`mealie_random`) — `mealie/pkgs/img/minify.py:6`
   - PR 标题：fix: Preserve orientation when converting to .webp
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
12. **[mealie-recipes/mealie#4853](https://github.com/mealie-recipes/mealie/pull/4853)** (`mealie_random`) — `mealie/scripts/make_admin.py:1`
   - PR 标题：feat: add make_admin script
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
13. **[mealie-recipes/mealie#5342](https://github.com/mealie-recipes/mealie/pull/5342)** (`mealie_random`) — `mealie/schema/recipe/recipe.py:41`
   - PR 标题：fix: Add missing group_id to RecipeTag and TagBase schemas
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
14. **[mealie-recipes/mealie#5619](https://github.com/mealie-recipes/mealie/pull/5619)** (`mealie_random`) — `mealie/services/recipe/recipe_service.py:407`
   - PR 标题：fix: Remove redundant get_one call in patch_one method
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
15. **[mealie-recipes/mealie#5630](https://github.com/mealie-recipes/mealie/pull/5630)** (`mealie_random`) — `dev/code-generation/gen_ts_locales.py:26`
   - PR 标题：chore: automatic crowdin sync via gh actions
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
16. **[mealie-recipes/mealie#5635](https://github.com/mealie-recipes/mealie/pull/5635)** (`mealie_random`) — `dev/code-generation/gen_ts_locales.py:1`
   - PR 标题：fix: load from env if available vs file
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
17. **[mealie-recipes/mealie#5644](https://github.com/mealie-recipes/mealie/pull/5644)** (`mealie_random`) — `dev/code-generation/gen_ts_locales.py:79`
   - PR 标题：fix: lint error from locale sync
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
18. **[mealie-recipes/mealie#6822](https://github.com/mealie-recipes/mealie/pull/6822)** (`mealie_random`) — `mealie/scripts/reprocess_images.py:7`
   - PR 标题：fix: Exception handling for recipe image reprocessing
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
19. **[mealie-recipes/mealie#7344](https://github.com/mealie-recipes/mealie/pull/7344)** (`mealie_random`) — `mealie/routes/spa/__init__.py:36`
   - PR 标题：fix: prevent stale SPA shell after container rebuild
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
20. **[mealie-recipes/mealie#7416](https://github.com/mealie-recipes/mealie/pull/7416)** (`mealie_random`) — `mealie/services/backups_v2/backup_v2.py:9`
   - PR 标题：feat: Added version info to backup file
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
21. **[mealie-recipes/mealie#3102](https://github.com/mealie-recipes/mealie/pull/3102)** (`mealie_targeted`) — `mealie/db/init_db.py:1`
   - PR 标题：Allow overriding of some absolute paths using environment variables
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
22. **[mealie-recipes/mealie#3311](https://github.com/mealie-recipes/mealie/pull/3311)** (`mealie_targeted`) — `mealie/app.py:1`
   - PR 标题：fix: remove deprecated lifecycle and consolidate startup actions
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
23. **[mealie-recipes/mealie#5038](https://github.com/mealie-recipes/mealie/pull/5038)** (`mealie_targeted`) — `mealie/db/init_db.py:72`
   - PR 标题：fix: Only run migration data fixes on migrations
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
24. **[mealie-recipes/mealie#5045](https://github.com/mealie-recipes/mealie/pull/5045)** (`mealie_targeted`) — `mealie/db/models/_model_base.py:21`
   - PR 标题：fix: Shorten Indexes
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
25. **[mealie-recipes/mealie#7474](https://github.com/mealie-recipes/mealie/pull/7474)** (`mealie_targeted`) — `mealie/routes/admin/admin_backups.py:22`
   - PR 标题：fix: path traversal vulnerabilities in migration image imports and media routes
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
26. **[mealie-recipes/mealie#8226](https://github.com/mealie-recipes/mealie/pull/8226)** (`mealie_targeted`) — `mealie/db/models/recipe/labels.py:28`
   - PR 标题：fix: correct MultiPurposeLabel.foods/shopping_list_items relationship cardinality
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*
27. **[mealie-recipes/mealie#8537](https://github.com/mealie-recipes/mealie/pull/8537)** (`mealie_targeted`) — `mealie/db/models/household/webhooks.py:1`
   - PR 标题：fix: restore nullable webhook scheduled_time under Python 3.14
   - 提示：同一变更中至少有一个生产代码文件发生了有行数证据的新增、修改或删除，且没有测试文件发生新增、修改、删除或重命名。这是复核提示，不说明测试缺失、覆盖不足、回归、外部破坏或缺陷。
   - 代码切片：*(无单行代码切片，属文件/协同级信号)*

### `api.fastapi_route_contract_changed` (`breaking_impact` · 16 条 / 6 PR)

1. **[mealie-recipes/mealie#3104](https://github.com/mealie-recipes/mealie/pull/3104)** (`mealie_random`) — `mealie/routes/admin/admin_log.py:10`
   - PR 标题：rewrite logger to support custom config files
   - 提示：FastAPI 路由端点 get_log 被删除或移除了路由装饰器（原契约 [('/{num}', 'GET')]），可能破坏既有调用方。
   ```python
   async def get_log(num: int):
       """Doc Str"""
       with open(LOGGER_FILE, "rb") as f:
           log_text = tail(f, num)
       return log_text
   ```
2. **[mealie-recipes/mealie#3104](https://github.com/mealie-recipes/mealie/pull/3104)** (`mealie_random`) — `mealie/routes/admin/admin_log.py:18`
   - PR 标题：rewrite logger to support custom config files
   - 提示：FastAPI 路由端点 get_log_file 被删除或移除了路由装饰器（原契约 [('', 'GET')]），可能破坏既有调用方。
   ```python
   async def get_log_file():
       """Returns a token to download a file"""
       return {"fileToken": create_file_token(LOGGER_FILE)}
   ```
3. **[mealie-recipes/mealie#3104](https://github.com/mealie-recipes/mealie/pull/3104)** (`mealie_random`) — `mealie/routes/admin/admin_maintenance.py:135`
   - PR 标题：rewrite logger to support custom config files
   - 提示：FastAPI 路由端点 AdminMaintenanceController.clean_logs 被删除或移除了路由装饰器（原契约 [('/clean/logs', 'POST')]），可能破坏既有调用方。
   ```python
   def clean_logs(self):
           """
           Purges the logs
           """
           try:
               with contextlib.suppress(FileNotFoundError):
                   os.remove(LOGGER_FILE)
                   LOGGER_FILE.touch()
               return SuccessResponse.respond("Logs cleaned")
           except Exception as e:
               raise HTTPException(status_code=500, detail=ErrorResponse.respond("Failed to clean logs")) from e
   ```
4. **[mealie-recipes/mealie#3104](https://github.com/mealie-recipes/mealie/pull/3104)** (`mealie_random`) — `mealie/routes/admin/admin_maintenance.py:87`
   - PR 标题：rewrite logger to support custom config files
   - 提示：FastAPI 路由端点 AdminMaintenanceController.get_logs 被删除或移除了路由装饰器（原契约 [('/logs', 'GET')]），可能破坏既有调用方。
   ```python
   def get_logs(self, lines: int = 200):
           return MaintenanceLogs(logs=tail_log(LOGGER_FILE, lines))
   ```
5. **[mealie-recipes/mealie#3345](https://github.com/mealie-recipes/mealie/pull/3345)** (`mealie_random`) — `mealie/routes/users/favorites.py:19`
   - PR 标题：feat: User-specific Recipe Ratings
   - 提示：FastAPI 路由端点 UserFavoritesController.add_favorite 被删除或移除了路由装饰器（原契约 [('/{id}/favorites/{slug}', 'POST')]），可能破坏既有调用方。
   ```python
   def add_favorite(self, id: UUID4, slug: str):
           """Adds a Recipe to the users favorites"""
           assert_user_change_allowed(id, self.user)
   
           if not self.user.favorite_recipes:
               self.user.favorite_recipes = []
   
           self.user.favorite_recipes.append(slug)
           self.repos.users.update(self.user.id, self.user)
   ```
6. **[mealie-recipes/mealie#3345](https://github.com/mealie-recipes/mealie/pull/3345)** (`mealie_random`) — `mealie/routes/users/favorites.py:14`
   - PR 标题：feat: User-specific Recipe Ratings
   - 提示：FastAPI 路由端点 UserFavoritesController.get_favorites 被删除或移除了路由装饰器（原契约 [('/{id}/favorites', 'GET')]），可能破坏既有调用方。
   ```python
   async def get_favorites(self, id: UUID4):
           """Get user's favorite recipes"""
           return self.repos.users.get_one(id, override_schema=UserFavorites)
   ```
7. **[mealie-recipes/mealie#3345](https://github.com/mealie-recipes/mealie/pull/3345)** (`mealie_random`) — `mealie/routes/users/favorites.py:30`
   - PR 标题：feat: User-specific Recipe Ratings
   - 提示：FastAPI 路由端点 UserFavoritesController.remove_favorite 被删除或移除了路由装饰器（原契约 [('/{id}/favorites/{slug}', 'DELETE')]），可能破坏既有调用方。
   ```python
   def remove_favorite(self, id: UUID4, slug: str):
           """Adds a Recipe to the users favorites"""
           assert_user_change_allowed(id, self.user)
   
           if not self.user.favorite_recipes:
               self.user.favorite_recipes = []
   
           self.user.favorite_recipes = [x for x in self.user.favorite_recipes if x != slug]
           self.repos.users.update(self.user.id, self.user)
           return
   ```
8. **[mealie-recipes/mealie#4252](https://github.com/mealie-recipes/mealie/pull/4252)** (`mealie_random`) — `mealie/routes/households/controller_invitations.py:27`
   - PR 标题：feat: Groups/households custom invitations
   - 提示：FastAPI 路由端点 GroupInvitationsController.create_invite_token 发生接口契约破坏性变更：删除既有参数 ['uses']；新增无默认必填参数 ['body']。
   ```python
   def create_invite_token(self, body: CreateInviteToken):
           if not self.user.can_invite:
               raise HTTPException(
                   status.HTTP_403_FORBIDDEN,
                   detail="User is not allowed to create invite tokens",
               )
   
           body.group_id = body.group_id or self.group_id
           body.household_id = body.household_id or self.household_id
   
           if not self.user.admin and (body.group_id != self.group_id or body.household_id != self.househo
   ... (truncated)
   ```
9. **[mealie-recipes/mealie#5050](https://github.com/mealie-recipes/mealie/pull/5050)** (`mealie_random`) — `mealie/routes/users/crud.py:39`
   - PR 标题：feat: Consolidate Admin User APIs
   - 提示：FastAPI 路由端点 AdminUserController.create_user 被删除或移除了路由装饰器（原契约 [('', 'POST')]），可能破坏既有调用方。
   ```python
   def create_user(self, new_user: UserIn):
           new_user.password = hash_password(new_user.password)
           return self.mixins.create_one(new_user)
   ```
10. **[mealie-recipes/mealie#5050](https://github.com/mealie-recipes/mealie/pull/5050)** (`mealie_random`) — `mealie/routes/users/crud.py:48`
   - PR 标题：feat: Consolidate Admin User APIs
   - 提示：FastAPI 路由端点 AdminUserController.delete_user 被删除或移除了路由装饰器（原契约 [('/{item_id}', 'DELETE')]），可能破坏既有调用方。
   ```python
   def delete_user(self, item_id: UUID4):
           self.mixins.delete_one(item_id)
   ```
11. **[mealie-recipes/mealie#5050](https://github.com/mealie-recipes/mealie/pull/5050)** (`mealie_random`) — `mealie/routes/users/crud.py:27`
   - PR 标题：feat: Consolidate Admin User APIs
   - 提示：FastAPI 路由端点 AdminUserController.get_all 被删除或移除了路由装饰器（原契约 [('', 'GET')]），可能破坏既有调用方。
   ```python
   def get_all(self, q: PaginationQuery = Depends(PaginationQuery)):
           """Returns all users from all groups"""
   
           response = self.repos.users.page_all(
               pagination=q,
               override=UserOut,
           )
   
           response.set_pagination_guides(admin_router.url_path_for("get_all"), q.model_dump())
           return response
   ```
12. **[mealie-recipes/mealie#5050](https://github.com/mealie-recipes/mealie/pull/5050)** (`mealie_random`) — `mealie/routes/users/crud.py:44`
   - PR 标题：feat: Consolidate Admin User APIs
   - 提示：FastAPI 路由端点 AdminUserController.get_user 被删除或移除了路由装饰器（原契约 [('/{item_id}', 'GET')]），可能破坏既有调用方。
   ```python
   def get_user(self, item_id: UUID4):
           return self.mixins.get_one(item_id)
   ```
13. **[mealie-recipes/mealie#6170](https://github.com/mealie-recipes/mealie/pull/6170)** (`mealie_random`) — `mealie/routes/recipe/exports.py:58`
   - PR 标题：fix: Refactor Recipe Zip File Flow
   - 提示：FastAPI 路由端点 RecipeExportController.get_recipe_as_zip 被删除或移除了路由装饰器（原契约 [('/{slug}/exports/zip', 'GET')]），可能破坏既有调用方。
   ```python
   def get_recipe_as_zip(self, slug: str, token: str):
           """Get a Recipe and Its Original Image as a Zip File"""
           with get_temporary_zip_path(auto_unlink=False) as temp_path:
               validated_slug = validate_recipe_token(token)
   
               if validated_slug != slug:
                   raise HTTPException(status_code=400, detail="Invalid Slug")
   
               recipe: Recipe = self.mixins.get_one(validated_slug)
               image_asset = recipe.image_dir.joinpath(Rec
   ... (truncated)
   ```
14. **[mealie-recipes/mealie#6170](https://github.com/mealie-recipes/mealie/pull/6170)** (`mealie_random`) — `mealie/routes/recipe/exports.py:39`
   - PR 标题：fix: Refactor Recipe Zip File Flow
   - 提示：FastAPI 路由端点 RecipeExportController.get_recipe_zip_token 被删除或移除了路由装饰器（原契约 [('/{slug}/exports', 'POST')]），可能破坏既有调用方。
   ```python
   def get_recipe_zip_token(self, slug: str):
           """Generates a recipe zip token to be used to download a recipe as a zip file"""
           return RecipeZipTokenResponse(token=create_recipe_slug_token(slug))
   ```
15. **[mealie-recipes/mealie#3592](https://github.com/mealie-recipes/mealie/pull/3592)** (`mealie_targeted`) — `mealie/routes/admin/admin_server_tasks.py:25`
   - PR 标题：chore: Remove Server Tasks
   - 提示：FastAPI 路由端点 AdminServerTasksController.create_test_tasks 被删除或移除了路由装饰器（原契约 [('/server-tasks', 'POST')]），可能破坏既有调用方。
   ```python
   def create_test_tasks(self, bg_tasks: BackgroundTasks):
           bg_executor = BackgroundExecutor(self.group.id, self.repos, bg_tasks)
           return bg_executor.dispatch(ServerTaskNames.default, test_executor_func)
   ```
16. **[mealie-recipes/mealie#3592](https://github.com/mealie-recipes/mealie/pull/3592)** (`mealie_targeted`) — `mealie/routes/admin/admin_server_tasks.py:15`
   - PR 标题：chore: Remove Server Tasks
   - 提示：FastAPI 路由端点 AdminServerTasksController.get_all 被删除或移除了路由装饰器（原契约 [('/server-tasks', 'GET')]），可能破坏既有调用方。
   ```python
   def get_all(self, q: PaginationQuery = Depends(PaginationQuery)):
           response = self.repos.server_tasks.page_all(
               pagination=q,
               override=ServerTask,
           )
   
           response.set_pagination_guides(router.url_path_for("get_all"), q.model_dump())
           return response
   ```

### `api.pydantic_field_removed_or_type_changed` (`breaking_impact` · 16 条 / 7 PR)

1. **[mealie-recipes/mealie#3104](https://github.com/mealie-recipes/mealie/pull/3104)** (`mealie_random`) — `mealie/schema/admin/maintenance.py:6`
   - PR 标题：rewrite logger to support custom config files
   - 提示：Pydantic 模型 MaintenanceSummary 发生破坏性结构变更：删除既有字段 ['log_file_size']。
   ```python
   class MaintenanceSummary(MealieModel):
       data_dir_size: str
       log_file_size: str
       cleanable_images: int
       cleanable_dirs: int
   ```
2. **[mealie-recipes/mealie#3345](https://github.com/mealie-recipes/mealie/pull/3345)** (`mealie_random`) — `mealie/schema/recipe/recipe.py:102`
   - PR 标题：feat: User-specific Recipe Ratings
   - 提示：Pydantic 模型 RecipeSummary 发生破坏性结构变更：字段类型变更 (rating: int | None → float | None)。
   ```python
   class RecipeSummary(MealieModel):
       id: UUID4 | None = None
       _normalize_search: ClassVar[bool] = True
   
       user_id: UUID4 = Field(default_factory=uuid4, validate_default=True)
       group_id: UUID4 = Field(default_factory=uuid4, validate_default=True)
   
       name: str | None = None
       slug: Annotated[str, Field(validate_default=True)] = ""
       image: Any | None = None
       recipe_yield: str | None = None
   
       total_time: str | None = None
       prep_time: str | None = None
   ... (truncated)
   ```
3. **[mealie-recipes/mealie#3345](https://github.com/mealie-recipes/mealie/pull/3345)** (`mealie_random`) — `mealie/schema/user/user.py:148`
   - PR 标题：feat: User-specific Recipe Ratings
   - 提示：Pydantic 模型 UserOut 发生破坏性结构变更：删除既有字段 ['favorite_recipes']。
   ```python
   class UserOut(UserBase):
       id: UUID4
       group: str
       group_id: UUID4
       group_slug: str
       tokens: list[LongLiveTokenOut] | None = None
       cache_key: str
       model_config = ConfigDict(from_attributes=True)
   
       @property
       def is_default_user(self) -> bool:
           return self.email == settings._DEFAULT_EMAIL.strip().lower()
   
       @classmethod
       def loader_options(cls) -> list[LoaderOption]:
           return [joinedload(User.group), joinedload(User.tokens)]
   ```
4. **[mealie-recipes/mealie#3345](https://github.com/mealie-recipes/mealie/pull/3345)** (`mealie_random`) — `mealie/schema/user/user.py:70`
   - PR 标题：feat: User-specific Recipe Ratings
   - 提示：Pydantic 模型 UserBase 发生破坏性结构变更：删除既有字段 ['favorite_recipes']。
   ```python
   class UserBase(MealieModel):
       id: UUID4 | None = None
       username: str | None = None
       full_name: str | None = None
       email: Annotated[str, StringConstraints(to_lower=True, strip_whitespace=True)]  # type: ignore
       auth_method: AuthMethod = AuthMethod.MEALIE
       admin: bool = False
       group: str | None = None
       advanced: bool = False
       favorite_recipes: list[str] | None = []
   
       can_invite: bool = False
       can_manage: bool = False
       can_organize: bool = Fal
   ... (truncated)
   ```
5. **[mealie-recipes/mealie#3857](https://github.com/mealie-recipes/mealie/pull/3857)** (`mealie_random`) — `mealie/services/event_bus_service/event_types.py:182`
   - PR 标题：fix: Restore Webhook Test Functionality
   - 提示：Pydantic 模型 Event 发生破坏性结构变更：字段类型变更 (document_data: EventDocumentDataBase → SerializeAsAny[EventDocumentDataBase])。
   ```python
   class Event(MealieModel):
       message: EventBusMessage
       event_type: EventTypes
       integration_id: str
       document_data: SerializeAsAny[EventDocumentDataBase]
   
       # set at instantiation
       event_id: UUID4 | None = None
       timestamp: datetime | None = None
   
       def __init__(self, *args, **kwargs) -> None:
           super().__init__(*args, **kwargs)
           self.event_id = uuid.uuid4()
           self.timestamp = datetime.now()
   ```
6. **[mealie-recipes/mealie#4346](https://github.com/mealie-recipes/mealie/pull/4346)** (`mealie_random`) — `mealie/schema/cookbook/cookbook.py:23`
   - PR 标题：feat: Query Filter Builder for Cookbooks and Meal Plans
   - 提示：Pydantic 模型 CreateCookBook 发生破坏性结构变更：删除既有字段 ['categories', 'require_all_categories', 'require_all_tags', 'require_all_tools', 'tags', 'tools']。
   ```python
   class CreateCookBook(MealieModel):
       name: str
       description: str = ""
       slug: Annotated[str | None, Field(validate_default=True)] = None
       position: int = 1
       public: Annotated[bool, Field(validate_default=True)] = False
       query_filter_string: str = ""
   
       @field_validator("public", mode="before")
       def validate_public(public: bool | None) -> bool:
           return False if public is None else public
   
       @field_validator("name")
       def validate_name(name: str)
   ... (truncated)
   ```
7. **[mealie-recipes/mealie#4346](https://github.com/mealie-recipes/mealie/pull/4346)** (`mealie_random`) — `mealie/schema/cookbook/cookbook.py:65`
   - PR 标题：feat: Query Filter Builder for Cookbooks and Meal Plans
   - 提示：Pydantic 模型 ReadCookBook 发生破坏性结构变更：删除既有字段 ['categories', 'group_id', 'household_id']。
   ```python
   class ReadCookBook(UpdateCookBook):
       query_filter: Annotated[QueryFilterJSON, Field(validate_default=True)] = None  # type: ignore
   
       model_config = ConfigDict(from_attributes=True)
   
       @field_validator("query_filter_string")
       def validate_query_filter_string(value: str) -> str:
           # Skip validation since we are not updating the query filter string
           return value
   
       @field_validator("query_filter", mode="before")
       def validate_query_filter(cls, _, inf
   ... (truncated)
   ```
8. **[mealie-recipes/mealie#4346](https://github.com/mealie-recipes/mealie/pull/4346)** (`mealie_random`) — `mealie/schema/meal_plan/plan_rules.py:47`
   - PR 标题：feat: Query Filter Builder for Cookbooks and Meal Plans
   - 提示：Pydantic 模型 PlanRulesCreate 发生破坏性结构变更：删除既有字段 ['categories', 'households', 'tags']。
   ```python
   class PlanRulesCreate(MealieModel):
       day: PlanRulesDay = PlanRulesDay.unset
       entry_type: PlanRulesType = PlanRulesType.unset
       query_filter_string: str = ""
   
       @field_validator("query_filter_string")
       def validate_query_filter_string(cls, value: str) -> str:
           # The query filter builder does additional validations while building the
           # database query, so we make sure constructing the query is successful
           builder = QueryFilterBuilder(value)
   ... (truncated)
   ```
9. **[mealie-recipes/mealie#4616](https://github.com/mealie-recipes/mealie/pull/4616)** (`mealie_random`) — `mealie/schema/recipe/recipe.py:62`
   - PR 标题：feat: Move "on hand" and "last made" to household
   - 提示：Pydantic 模型 RecipeTool 发生破坏性结构变更：删除既有字段 ['on_hand']。
   ```python
   class RecipeTool(RecipeTag):
       id: UUID4
       households_with_tool: list[str] = []
   
       @field_validator("households_with_tool", mode="before")
       def convert_households_to_slugs(cls, v):
           if not v:
               return []
   
           try:
               return [household.slug for household in v]
           except AttributeError:
               return v
   ```
10. **[mealie-recipes/mealie#4616](https://github.com/mealie-recipes/mealie/pull/4616)** (`mealie_random`) — `mealie/schema/recipe/recipe_ingredient.py:40`
   - PR 标题：feat: Move "on hand" and "last made" to household
   - 提示：Pydantic 模型 UnitFoodBase 发生破坏性结构变更：删除既有字段 ['on_hand']。
   ```python
   class UnitFoodBase(MealieModel):
       id: UUID4 | None = None
       name: str
       plural_name: str | None = None
       description: str = ""
       extras: dict | None = {}
       on_hand: bool = False
   
       @field_validator("id", mode="before")
       def convert_empty_id_to_none(cls, v):
           # sometimes the frontend will give us an empty string instead of null, so we convert it to None,
           # otherwise Pydantic will try to convert it to a UUID and fail
           if not v:
   ... (truncated)
   ```
11. **[mealie-recipes/mealie#4616](https://github.com/mealie-recipes/mealie/pull/4616)** (`mealie_random`) — `mealie/schema/recipe/recipe_tool.py:11`
   - PR 标题：feat: Move "on hand" and "last made" to household
   - 提示：Pydantic 模型 RecipeToolCreate 发生破坏性结构变更：删除既有字段 ['on_hand']。
   ```python
   class RecipeToolCreate(MealieModel):
       name: str
       households_with_tool: list[str] = []
   ```
12. **[mealie-recipes/mealie#5631](https://github.com/mealie-recipes/mealie/pull/5631)** (`mealie_random`) — `mealie/routes/recipe/_base.py:35`
   - PR 标题：chore: remove unused jinja export option
   - 提示：Pydantic 模型 FormatResponse 发生破坏性结构变更：删除既有字段 ['jinja2']。
   ```python
   class FormatResponse(BaseModel):
       jjson: list[str] = Field(..., alias="json")
       zip: list[str]
       jinja2: list[str]
   ```
13. **[mealie-recipes/mealie#5684](https://github.com/mealie-recipes/mealie/pull/5684)** (`mealie_random`) — `mealie/schema/household/group_shopping_list.py:69`
   - PR 标题：feat: Remove "Is Food" and "Disable Amounts" Flags
   - 提示：Pydantic 模型 ShoppingListItemBase 发生破坏性结构变更：删除既有字段 ['is_food']。
   ```python
   class ShoppingListItemBase(RecipeIngredientBase):
       shopping_list_id: UUID4
       checked: bool = False
       position: int = 0
   
       quantity: float = 1
   
       food_id: UUID4 | None = None
       label_id: UUID4 | None = None
       unit_id: UUID4 | None = None
   
       is_food: bool = False
       extras: dict | None = {}
   
       @field_validator("extras", mode="before")
       def convert_extras_to_dict(cls, v):
           if isinstance(v, dict):
               return v
   
           return {x.key_name: x.v
   ... (truncated)
   ```
14. **[mealie-recipes/mealie#5684](https://github.com/mealie-recipes/mealie/pull/5684)** (`mealie_random`) — `mealie/schema/household/household_preferences.py:21`
   - PR 标题：feat: Remove "Is Food" and "Disable Amounts" Flags
   - 提示：Pydantic 模型 UpdateHouseholdPreferences 发生破坏性结构变更：删除既有字段 ['recipe_disable_amount']。
   ```python
   class UpdateHouseholdPreferences(MealieModel):
       private_household: bool = True
       lock_recipe_edits_from_other_households: bool = True
       first_day_of_week: int = 0
   
       # Recipe Defaults
       recipe_public: bool = True
       recipe_show_nutrition: bool = False
       recipe_show_assets: bool = False
       recipe_landscape_view: bool = False
       recipe_disable_comments: bool = False
       recipe_disable_amount: bool = True
   ```
15. **[mealie-recipes/mealie#5684](https://github.com/mealie-recipes/mealie/pull/5684)** (`mealie_random`) — `mealie/schema/recipe/recipe_ingredient.py:302`
   - PR 标题：feat: Remove "Is Food" and "Disable Amounts" Flags
   - 提示：Pydantic 模型 RecipeIngredient 发生破坏性结构变更：删除既有字段 ['disable_amount']。
   ```python
   class RecipeIngredient(RecipeIngredientBase):
       title: str | None = None
       original_text: str | None = None
       disable_amount: bool = True
   
       # Ref is used as a way to distinguish between an individual ingredient on the frontend
       # It is required for the reorder and section titles to function properly because of how
       # Vue handles reactivity. ref may serve another purpose in the future.
       reference_id: UUID = Field(default_factory=uuid4)
       model_config = Conf
   ... (truncated)
   ```
16. **[mealie-recipes/mealie#5684](https://github.com/mealie-recipes/mealie/pull/5684)** (`mealie_random`) — `mealie/schema/recipe/recipe_settings.py:12`
   - PR 标题：feat: Remove "Is Food" and "Disable Amounts" Flags
   - 提示：Pydantic 模型 RecipeSettings 发生破坏性结构变更：删除既有字段 ['disable_amount']。
   ```python
   class RecipeSettings(MealieModel):
       public: bool = False
       show_nutrition: bool = False
       show_assets: bool = False
       landscape_view: bool = False
       disable_comments: bool = True
       disable_amount: bool = True
       locked: bool = False
       model_config = ConfigDict(from_attributes=True)
   ```

### `data.sqlalchemy_non_null_tightened` (`breaking_impact` · 15 条 / 7 PR)

1. **[mealie-recipes/mealie#4346](https://github.com/mealie-recipes/mealie/pull/4346)** (`mealie_random`) — `mealie/db/models/household/cookbook.py:36`
   - PR 标题：feat: Query Filter Builder for Cookbooks and Meal Plans
   - 提示：SQLAlchemy 模型 CookBook.query_filter_string 新增无 server_default 的非空列，对已有数据表执行迁移时可能因历史 NULL 值失败。
   ```python
   query_filter_string: Mapped[str] = mapped_column(String, nullable=False, default="")
   ```
2. **[mealie-recipes/mealie#4346](https://github.com/mealie-recipes/mealie/pull/4346)** (`mealie_random`) — `mealie/db/models/household/mealplan.py:43`
   - PR 标题：feat: Query Filter Builder for Cookbooks and Meal Plans
   - 提示：SQLAlchemy 模型 GroupMealPlanRules.query_filter_string 新增无 server_default 的非空列，对已有数据表执行迁移时可能因历史 NULL 值失败。
   ```python
   query_filter_string: Mapped[str] = mapped_column(String, nullable=False, default="")
   ```
3. **[mealie-recipes/mealie#7431](https://github.com/mealie-recipes/mealie/pull/7431)** (`mealie_random`) — `mealie/db/models/group/preferences.py:23`
   - PR 标题：feat: Announcements
   - 提示：SQLAlchemy 模型 GroupPreferencesModel.show_announcements 新增无 server_default 的非空列，对已有数据表执行迁移时可能因历史 NULL 值失败。
   ```python
   show_announcements: Mapped[bool] = mapped_column(sa.Boolean, default=True)
   ```
4. **[mealie-recipes/mealie#7431](https://github.com/mealie-recipes/mealie/pull/7431)** (`mealie_random`) — `mealie/db/models/household/preferences.py:25`
   - PR 标题：feat: Announcements
   - 提示：SQLAlchemy 模型 HouseholdPreferencesModel.show_announcements 新增无 server_default 的非空列，对已有数据表执行迁移时可能因历史 NULL 值失败。
   ```python
   show_announcements: Mapped[bool] = mapped_column(sa.Boolean, default=True)
   ```
5. **[mealie-recipes/mealie#7431](https://github.com/mealie-recipes/mealie/pull/7431)** (`mealie_random`) — `mealie/db/models/users/users.py:72`
   - PR 标题：feat: Announcements
   - 提示：SQLAlchemy 模型 User.show_announcements 新增无 server_default 的非空列，对已有数据表执行迁移时可能因历史 NULL 值失败。
   ```python
   show_announcements: Mapped[bool] = mapped_column(Boolean, default=True)
   ```
6. **[mealie-recipes/mealie#7829](https://github.com/mealie-recipes/mealie/pull/7829)** (`mealie_random`) — `mealie/db/models/recipe/category.py:64`
   - PR 标题：feat: organizer improvements — recipeCount, merge endpoint, delete unused UI
   - 提示：SQLAlchemy 模型 Category.recipe_count 新增无 server_default 的非空列，对已有数据表执行迁移时可能因历史 NULL 值失败。
   ```python
   recipe_count: Mapped[int] = query_expression(default_expr=literal(0))
   ```
7. **[mealie-recipes/mealie#7829](https://github.com/mealie-recipes/mealie/pull/7829)** (`mealie_random`) — `mealie/db/models/recipe/tag.py:58`
   - PR 标题：feat: organizer improvements — recipeCount, merge endpoint, delete unused UI
   - 提示：SQLAlchemy 模型 Tag.recipe_count 新增无 server_default 的非空列，对已有数据表执行迁移时可能因历史 NULL 值失败。
   ```python
   recipe_count: Mapped[int] = query_expression(default_expr=literal(0))
   ```
8. **[mealie-recipes/mealie#8225](https://github.com/mealie-recipes/mealie/pull/8225)** (`mealie_random`) — `mealie/db/models/recipe/ingredient.py:226`
   - PR 标题：feat: organizer improvements for foods, tools, and labels
   - 提示：SQLAlchemy 模型 IngredientFoodModel.recipe_count 新增无 server_default 的非空列，对已有数据表执行迁移时可能因历史 NULL 值失败。
   ```python
   recipe_count: Mapped[int] = query_expression(default_expr=literal(0))
   ```
9. **[mealie-recipes/mealie#8225](https://github.com/mealie-recipes/mealie/pull/8225)** (`mealie_random`) — `mealie/db/models/recipe/tool.py:53`
   - PR 标题：feat: organizer improvements for foods, tools, and labels
   - 提示：SQLAlchemy 模型 Tool.recipe_count 新增无 server_default 的非空列，对已有数据表执行迁移时可能因历史 NULL 值失败。
   ```python
   recipe_count: Mapped[int] = query_expression(default_expr=literal(0))
   ```
10. **[mealie-recipes/mealie#3213](https://github.com/mealie-recipes/mealie/pull/3213)** (`mealie_targeted`) — `mealie/db/models/group/shopping_list.py:126`
   - PR 标题：feat: Filter Out Shopping Lists That Aren't Yours
   - 提示：SQLAlchemy 模型 ShoppingList.user_id 新增无 server_default 的非空列，对已有数据表执行迁移时可能因历史 NULL 值失败。
   ```python
   user_id: Mapped[GUID] = mapped_column(GUID, ForeignKey("users.id"), nullable=False, index=True)
   ```
11. **[mealie-recipes/mealie#5879](https://github.com/mealie-recipes/mealie/pull/5879)** (`mealie_targeted`) — `mealie/db/models/household/events.py:49`
   - PR 标题：feat: Add label notifier
   - 提示：SQLAlchemy 模型 GroupEventNotifierOptionsModel.label_created 新增无 server_default 的非空列，对已有数据表执行迁移时可能因历史 NULL 值失败。
   ```python
   label_created: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
   ```
12. **[mealie-recipes/mealie#5879](https://github.com/mealie-recipes/mealie/pull/5879)** (`mealie_targeted`) — `mealie/db/models/household/events.py:51`
   - PR 标题：feat: Add label notifier
   - 提示：SQLAlchemy 模型 GroupEventNotifierOptionsModel.label_deleted 新增无 server_default 的非空列，对已有数据表执行迁移时可能因历史 NULL 值失败。
   ```python
   label_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
   ```
13. **[mealie-recipes/mealie#5879](https://github.com/mealie-recipes/mealie/pull/5879)** (`mealie_targeted`) — `mealie/db/models/household/events.py:50`
   - PR 标题：feat: Add label notifier
   - 提示：SQLAlchemy 模型 GroupEventNotifierOptionsModel.label_updated 新增无 server_default 的非空列，对已有数据表执行迁移时可能因历史 NULL 值失败。
   ```python
   label_updated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
   ```
14. **[mealie-recipes/mealie#7015](https://github.com/mealie-recipes/mealie/pull/7015)** (`mealie_targeted`) — `mealie/db/models/household/events.py:33`
   - PR 标题：fix: publish all mealplan create, update, and delete events
   - 提示：SQLAlchemy 模型 GroupEventNotifierOptionsModel.mealplan_entry_deleted 新增无 server_default 的非空列，对已有数据表执行迁移时可能因历史 NULL 值失败。
   ```python
   mealplan_entry_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
   ```
15. **[mealie-recipes/mealie#7015](https://github.com/mealie-recipes/mealie/pull/7015)** (`mealie_targeted`) — `mealie/db/models/household/events.py:32`
   - PR 标题：fix: publish all mealplan create, update, and delete events
   - 提示：SQLAlchemy 模型 GroupEventNotifierOptionsModel.mealplan_entry_updated 新增无 server_default 的非空列，对已有数据表执行迁移时可能因历史 NULL 值失败。
   ```python
   mealplan_entry_updated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
   ```

### `api.pydantic_required_field_added` (`breaking_impact` · 12 条 / 10 PR)

1. **[mealie-recipes/mealie#2832](https://github.com/mealie-recipes/mealie/pull/2832)** (`mealie_random`) — `dev/code-generation/gen_ts_locales.py:76`
   - PR 标题：feat: RTL Support for RTL Languages (Hebrew, Arabic)
   - 提示：Pydantic 模型 TargetLanguage 新增必填字段 ['dir']，可能导致未传该字段的既有请求校验失败。
   ```python
   class TargetLanguage(MealieModel):
       id: str
       name: str
       locale: str
       dir: str
       threeLettersCode: str
       twoLettersCode: str
       progress: float = 0.0
   
       class Config:
           extra = Extra.allow
   ```
2. **[mealie-recipes/mealie#4355](https://github.com/mealie-recipes/mealie/pull/4355)** (`mealie_random`) — `mealie/schema/user/user.py:183`
   - PR 标题：feat: Change Recipe Owner
   - 提示：Pydantic 模型 UserSummary 新增必填字段 ['group_id', 'household_id']，可能导致未传该字段的既有请求校验失败。
   ```python
   class UserSummary(MealieModel):
       id: UUID4
       group_id: UUID4
       household_id: UUID4
       username: str
       full_name: str
       model_config = ConfigDict(from_attributes=True)
   ```
3. **[mealie-recipes/mealie#4943](https://github.com/mealie-recipes/mealie/pull/4943)** (`mealie_random`) — `mealie/schema/admin/about.py:18`
   - PR 标题：feat: setting to hide password login
   - 提示：Pydantic 模型 AppInfo 新增必填字段 ['allow_password_login']，可能导致未传该字段的既有请求校验失败。
   ```python
   class AppInfo(MealieModel):
       production: bool
       version: str
       demo_status: bool
       allow_signup: bool
       allow_password_login: bool
       default_group_slug: str | None = None
       default_household_slug: str | None = None
       enable_oidc: bool
       oidc_redirect: bool
       oidc_provider_name: str
       enable_openai: bool
       enable_openai_image_services: bool
   ```
4. **[mealie-recipes/mealie#5340](https://github.com/mealie-recipes/mealie/pull/5340)** (`mealie_random`) — `mealie/schema/household/group_recipe_action.py:47`
   - PR 标题：feat: add the selected recipe servings and yields in the content of the recipe post action
   - 提示：Pydantic 模型 GroupRecipeActionPayload 新增必填字段 ['scaled_amount']，可能导致未传该字段的既有请求校验失败。
   ```python
   class GroupRecipeActionPayload(MealieModel):
       action: GroupRecipeActionOut
       content: Any
       scaled_amount: float
   ```
5. **[mealie-recipes/mealie#5342](https://github.com/mealie-recipes/mealie/pull/5342)** (`mealie_random`) — `mealie/schema/recipe/recipe_tool.py:20`
   - PR 标题：fix: Add missing group_id to RecipeTag and TagBase schemas
   - 提示：Pydantic 模型 RecipeToolOut 新增必填字段 ['group_id']，可能导致未传该字段的既有请求校验失败。
   ```python
   class RecipeToolOut(RecipeToolCreate):
       id: UUID4
       group_id: UUID4
       slug: str
   
       model_config = ConfigDict(from_attributes=True)
   
       @field_validator("households_with_tool", mode="before")
       def convert_households_to_slugs(cls, v):
           if not v:
               return []
   
           try:
               return [household.slug for household in v]
           except AttributeError:
               return v
   
       def is_on_hand(self, household_slug: str) -> bool:
           return ho
   ... (truncated)
   ```
6. **[mealie-recipes/mealie#6764](https://github.com/mealie-recipes/mealie/pull/6764)** (`mealie_random`) — `mealie/schema/admin/about.py:26`
   - PR 标题：feat: Add social media video import (YouTube, TikTok, Instagram)
   - 提示：Pydantic 模型 AppInfo 新增必填字段 ['enable_openai_transcription_services']，可能导致未传该字段的既有请求校验失败。
   ```python
   class AppInfo(MealieModel):
       production: bool
       version: str
       demo_status: bool
       allow_signup: bool
       allow_password_login: bool
       default_group_slug: str | None = None
       default_household_slug: str | None = None
       enable_oidc: bool
       oidc_redirect: bool
       oidc_provider_name: str
       enable_openai: bool
       enable_openai_image_services: bool
       enable_openai_transcription_services: bool
       token_time: int
   ```
7. **[mealie-recipes/mealie#7434](https://github.com/mealie-recipes/mealie/pull/7434)** (`mealie_random`) — `mealie/schema/admin/about.py:72`
   - PR 标题：feat: Added support for disable services
   - 提示：Pydantic 模型 CheckAppConfig 新增必填字段 ['ldap_disabled', 'oidc_disabled']，可能导致未传该字段的既有请求校验失败。
   ```python
   class CheckAppConfig(MealieModel):
       email_ready: bool
       ldap_ready: bool
       ldap_disabled: bool
       oidc_ready: bool
       oidc_disabled: bool
       base_url_set: bool
       is_up_to_date: bool
   ```
8. **[mealie-recipes/mealie#8183](https://github.com/mealie-recipes/mealie/pull/8183)** (`mealie_random`) — `mealie/schema/admin/about.py:24`
   - PR 标题：feat: reverse proxy auth
   - 提示：Pydantic 模型 AppInfo 新增必填字段 ['enable_reverse_proxy_auth']，可能导致未传该字段的既有请求校验失败。
   ```python
   class AppInfo(MealieModel):
       production: bool
       version: str
       demo_status: bool
       allow_signup: bool
       allow_password_login: bool
       default_group_slug: str | None = None
       default_household_slug: str | None = None
       enable_oidc: bool
       oidc_redirect: bool
       oidc_provider_name: str
       enable_reverse_proxy_auth: bool
       token_time: int
       allowed_iframe_hosts: list[str] = []
   ```
9. **[mealie-recipes/mealie#8183](https://github.com/mealie-recipes/mealie/pull/8183)** (`mealie_random`) — `mealie/schema/admin/about.py:76`
   - PR 标题：feat: reverse proxy auth
   - 提示：Pydantic 模型 CheckAppConfig 新增必填字段 ['reverse_proxy_auth_disabled', 'reverse_proxy_auth_ready']，可能导致未传该字段的既有请求校验失败。
   ```python
   class CheckAppConfig(MealieModel):
       email_ready: bool
       ldap_ready: bool
       ldap_disabled: bool
       oidc_ready: bool
       oidc_disabled: bool
       reverse_proxy_auth_ready: bool
       reverse_proxy_auth_disabled: bool
       base_url_set: bool
       is_up_to_date: bool
   ```
10. **[mealie-recipes/mealie#3204](https://github.com/mealie-recipes/mealie/pull/3204)** (`mealie_targeted`) — `mealie/schema/admin/about.py:49`
   - PR 标题：feat: First Time Setup Wizard
   - 提示：Pydantic 模型 AppStartupInfo 新增必填字段 ['is_demo']，可能导致未传该字段的既有请求校验失败。
   ```python
   class AppStartupInfo(MealieModel):
       is_first_login: bool
       """
       The applications best guess that a user hasn't logged in. Currently, it really
       on indicates that the 'changeme@example.com' user is still in the database. Once
       it is removed, this will always return False.
       """
   
       is_demo: bool
   ```
11. **[mealie-recipes/mealie#3204](https://github.com/mealie-recipes/mealie/pull/3204)** (`mealie_targeted`) — `mealie/schema/user/registration.py:13`
   - PR 标题：feat: First Time Setup Wizard
   - 提示：Pydantic 模型 CreateUserRegistration 新增必填字段 ['full_name']，可能导致未传该字段的既有请求校验失败。
   ```python
   class CreateUserRegistration(MealieModel):
       group: str | None = None
       group_token: Annotated[str | None, Field(validate_default=True)] = None
       email: Annotated[str, StringConstraints(to_lower=True, strip_whitespace=True)]
       username: Annotated[str, StringConstraints(to_lower=True, strip_whitespace=True)]
       full_name: Annotated[str, StringConstraints(strip_whitespace=True)]
       password: str
       password_confirm: str
       advanced: bool = False
       private: bool =
   ... (truncated)
   ```
12. **[mealie-recipes/mealie#3213](https://github.com/mealie-recipes/mealie/pull/3213)** (`mealie_targeted`) — `mealie/schema/group/group_shopping_list.py:193`
   - PR 标题：feat: Filter Out Shopping Lists That Aren't Yours
   - 提示：Pydantic 模型 ShoppingListSave 新增必填字段 ['user_id']，可能导致未传该字段的既有请求校验失败。
   ```python
   class ShoppingListSave(ShoppingListCreate):
       group_id: UUID4
       user_id: UUID4
   ```

### `code.deep_control_flow` (`code_smell` · 9 条 / 5 PR)

1. **[mealie-recipes/mealie#2859](https://github.com/mealie-recipes/mealie/pull/2859)** (`mealie_random`) — `tests/unit_tests/services_tests/backup_v2_tests/test_backup_v2.py:123`
   - PR 标题：fix: More Backup Restore Fixes
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if ingredient.note:
                           assert ingredient.note_normalized
   ```
2. **[mealie-recipes/mealie#2859](https://github.com/mealie-recipes/mealie/pull/2859)** (`mealie_random`) — `tests/unit_tests/services_tests/backup_v2_tests/test_backup_v2.py:125`
   - PR 标题：fix: More Backup Restore Fixes
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if ingredient.original_text:
                           assert ingredient.original_text_normalized
   ```
3. **[mealie-recipes/mealie#4616](https://github.com/mealie-recipes/mealie/pull/4616)** (`mealie_random`) — `tests/unit_tests/services_tests/backup_v2_tests/test_backup_v2.py:261`
   - PR 标题：feat: Move "on hand" and "last made" to household
   - 提示：控制流 try 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   try:
                           migration_func(session)
                       except Exception as e:
                           session.rollback()
                           raise Exception(
                               f'Migration "{migration_func.__name__}" failed on backup "{backup_path}"'
                           ) from e
   ```
4. **[mealie-recipes/mealie#5085](https://github.com/mealie-recipes/mealie/pull/5085)** (`mealie_random`) — `mealie/services/migrations/cookn.py:397`
   - PR 标题：feat: Add new migration for DVO Cook'n
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if recipe.image:
                               self.import_image(slug, recipe.image, recipe_id)
   ```
5. **[mealie-recipes/mealie#5085](https://github.com/mealie-recipes/mealie/pull/5085)** (`mealie_random`) — `mealie/services/migrations/cookn.py:415`
   - PR 标题：feat: Add new migration for DVO Cook'n
   - 提示：控制流 with 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   with zipfile.ZipFile(file) as zip_file2:
                               zip_file2.extractall(tmpdir2)
   ```
6. **[mealie-recipes/mealie#6663](https://github.com/mealie-recipes/mealie/pull/6663)** (`mealie_random`) — `mealie/db/models/_model_utils/auto_init.py:174`
   - PR 标题：fix: sub-recipes in multi group setup (#6652)
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if "id" in val and val["id"] is not None:
                                   lookup_attr = "id"
                                   val = val["id"]
                               else:
                                   val = val.get(get_attr)
   ```
7. **[mealie-recipes/mealie#6663](https://github.com/mealie-recipes/mealie/pull/6663)** (`mealie_random`) — `mealie/db/models/_model_utils/auto_init.py:181`
   - PR 标题：fix: sub-recipes in multi group setup (#6652)
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if val is None:
                                   raise ValueError(f"Expected '{lookup_attr}' to be provided for {key}")
   ```
8. **[mealie-recipes/mealie#7474](https://github.com/mealie-recipes/mealie/pull/7474)** (`mealie_targeted`) — `mealie/services/migrations/chowdown.py:63`
   - PR 标题：fix: path traversal vulnerabilities in migration image imports and media routes
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if r.image:
                               cd_image = safe_local_path(image_dir.joinpath(r.image), image_dir)
                           else:
                               cd_image = None
   ```
9. **[mealie-recipes/mealie#7474](https://github.com/mealie-recipes/mealie/pull/7474)** (`mealie_targeted`) — `mealie/services/migrations/cookn.py:404`
   - PR 标题：fix: path traversal vulnerabilities in migration image imports and media routes
   - 提示：控制流 if 的记录的嵌套深度为 5，超过固定阈值 4。计入深度的语句是 if、for、async for、while、with、async with 和 try。此线索只要求复核可读性，不判断缺陷。
   ```python
   if recipe.image:
                               self.import_image(slug, recipe.image, recipe_id, extraction_root=db.directory)
   ```

### `code.global_mutable_state` (`code_smell` · 9 条 / 7 PR)

1. **[mealie-recipes/mealie#2832](https://github.com/mealie-recipes/mealie/pull/2832)** (`mealie_random`) — `dev/code-generation/gen_ts_locales.py:25`
   - PR 标题：feat: RTL Support for RTL Languages (Hebrew, Arabic)
   - 提示：模块或类体把 LOCALE_DATA 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   LOCALE_DATA: dict[str, LocaleData] = {
       "en-US": LocaleData(name="American English"),
       "en-GB": LocaleData(name="British English"),
       "af-ZA": LocaleData(name="Afrikaans (Afrikaans)"),
       "ar-SA": LocaleData(name="العربية (Arabic)", dir="rtl"),
       "ca-ES": LocaleData(name="Català (Catalan)"),
       "cs-CZ": LocaleData(name="Čeština (Czech)"),
       "da-DK": LocaleData(name="Dansk (Danish)"),
       "de-DE": LocaleData(name="Deutsch (German)"),
       "el-GR": LocaleData(name=
   ... (truncated)
   ```
2. **[mealie-recipes/mealie#2960](https://github.com/mealie-recipes/mealie/pull/2960)** (`mealie_random`) — `mealie/app.py:53`
   - PR 标题：fix (dev): Cors middleware
   - 提示：模块或类体把 allowed_origins 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   allowed_origins = ["http://localhost:3000"]
   ```
3. **[mealie-recipes/mealie#3104](https://github.com/mealie-recipes/mealie/pull/3104)** (`mealie_random`) — `mealie/core/logger/config.py:52`
   - PR 标题：rewrite logger to support custom config files
   - 提示：函数体内的 global 语句声明了 __conf。此线索只表示重新绑定模块级名字，不要求随后的值是可变对象，也不判断已经发生串扰。
   ```python
   global __conf
   ```
4. **[mealie-recipes/mealie#3104](https://github.com/mealie-recipes/mealie/pull/3104)** (`mealie_random`) — `mealie/core/root_logger.py:18`
   - PR 标题：rewrite logger to support custom config files
   - 提示：函数体内的 global 语句声明了 __root_logger。此线索只表示重新绑定模块级名字，不要求随后的值是可变对象，也不判断已经发生串扰。
   ```python
   global __root_logger
   ```
5. **[mealie-recipes/mealie#5630](https://github.com/mealie-recipes/mealie/pull/5630)** (`mealie_random`) — `dev/code-generation/gen_ts_locales.py:28`
   - PR 标题：chore: automatic crowdin sync via gh actions
   - 提示：模块或类体把 LOCALE_DATA 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   LOCALE_DATA: dict[str, LocaleData] = {
       "af-ZA": LocaleData(name="Afrikaans (Afrikaans)"),
       "ar-SA": LocaleData(name="العربية (Arabic)", dir="rtl"),
       "bg-BG": LocaleData(name="Български (Bulgarian)"),
       "ca-ES": LocaleData(name="Català (Catalan)"),
       "cs-CZ": LocaleData(name="Čeština (Czech)"),
       "da-DK": LocaleData(name="Dansk (Danish)"),
       "de-DE": LocaleData(name="Deutsch (German)"),
       "el-GR": LocaleData(name="Ελληνικά (Greek)"),
       "en-GB": LocaleData
   ... (truncated)
   ```
6. **[mealie-recipes/mealie#6764](https://github.com/mealie-recipes/mealie/pull/6764)** (`mealie_random`) — `mealie/services/scraper/recipe_scraper.py:18`
   - PR 标题：feat: Add social media video import (YouTube, TikTok, Instagram)
   - 提示：模块或类体把 DEFAULT_SCRAPER_STRATEGIES 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   DEFAULT_SCRAPER_STRATEGIES: list[type[ABCScraperStrategy]] = [
       RecipeScraperPackage,
       RecipeScraperOpenAITranscription,
       RecipeScraperOpenAI,
       RecipeScraperOpenGraph,
   ]
   ```
7. **[mealie-recipes/mealie#6764](https://github.com/mealie-recipes/mealie/pull/6764)** (`mealie_random`) — `mealie/services/scraper/scraper_strategies.py:390`
   - PR 标题：feat: Add social media video import (YouTube, TikTok, Instagram)
   - 提示：模块或类体把 SUBTITLE_LANGS 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   SUBTITLE_LANGS = ["en", "fr", "es", "de", "it"]
   ```
8. **[mealie-recipes/mealie#8536](https://github.com/mealie-recipes/mealie/pull/8536)** (`mealie_random`) — `mealie/services/recipe/document_text_extraction.py:101`
   - PR 标题：feat: import recipes from PDF, Word, ODT, and text documents
   - 提示：模块或类体把 _EXTRACTORS 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   _EXTRACTORS = {
       "pdf": _extract_pdf,
       "docx": _extract_docx,
       "odt": _extract_odt,
       "md": _extract_plain_text,
       "txt": _extract_plain_text,
       "rtf": _extract_rtf,
       "html": _extract_html,
   }
   ```
9. **[mealie-recipes/mealie#7121](https://github.com/mealie-recipes/mealie/pull/7121)** (`mealie_targeted`) — `mealie/lang/locale_config.py:25`
   - PR 标题：feat: Unit standardization / conversion
   - 提示：模块或类体把 LOCALE_CONFIG 绑定到可变容器。此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。
   ```python
   LOCALE_CONFIG: dict[str, LocaleConfig] = {
       "af-ZA": LocaleConfig(key="af-ZA", name="Afrikaans (Afrikaans)"),
       "ar-SA": LocaleConfig(key="ar-SA", name="العربية (Arabic)", dir=LocaleTextDirection.RTL),
       "bg-BG": LocaleConfig(key="bg-BG", name="Български (Bulgarian)"),
       "ca-ES": LocaleConfig(key="ca-ES", name="Català (Catalan)"),
       "cs-CZ": LocaleConfig(key="cs-CZ", name="Čeština (Czech)"),
       "da-DK": LocaleConfig(key="da-DK", name="Dansk (Danish)"),
       "de-DE"
   ... (truncated)
   ```

### `code.swallowed_exception` (`code_smell` · 6 条 / 5 PR)

1. **[mealie-recipes/mealie#3345](https://github.com/mealie-recipes/mealie/pull/3345)** (`mealie_random`) — `mealie/routes/users/ratings.py:22`
   - PR 标题：feat: User-specific Recipe Ratings
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except ValueError:
                   pass
   ```
2. **[mealie-recipes/mealie#3345](https://github.com/mealie-recipes/mealie/pull/3345)** (`mealie_random`) — `tests/integration_tests/user_recipe_tests/test_recipe_ratings.py:39`
   - PR 标题：feat: User-specific Recipe Ratings
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except Exception:
               pass
   ```
3. **[mealie-recipes/mealie#6822](https://github.com/mealie-recipes/mealie/pull/6822)** (`mealie_random`) — `mealie/scripts/reprocess_images.py:89`
   - PR 标题：fix: Exception handling for recipe image reprocessing
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except UnidentifiedImageError:
           pass
   ```
4. **[mealie-recipes/mealie#8536](https://github.com/mealie-recipes/mealie/pull/8536)** (`mealie_random`) — `mealie/services/recipe/ai_recipe_service.py:157`
   - PR 标题：feat: import recipes from PDF, Word, ODT, and text documents
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except EmptyPdfTextError:
               pass
   ```
5. **[mealie-recipes/mealie#7474](https://github.com/mealie-recipes/mealie/pull/7474)** (`mealie_targeted`) — `mealie/services/migrations/utils/migration_helpers.py:118`
   - PR 标题：fix: path traversal vulnerabilities in migration image imports and media routes
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except (OSError, ValueError):
           pass
   ```
6. **[mealie-recipes/mealie#7622](https://github.com/mealie-recipes/mealie/pull/7622)** (`mealie_targeted`) — `mealie/services/migrations/plantoeat.py:133`
   - PR 标题：fix: support CSV/TXT upload and add validation for Plan to Eat import (#6360)
   - 提示：异常处理分支的处理体只有 pass。此线索只要求复核是否有意忽略异常，不判断故障是否发生。
   ```python
   except UnicodeDecodeError:
               pass
   ```

### `api.fastapi_router_or_middleware_removed` (`breaking_impact` · 4 条 / 4 PR)

1. **[mealie-recipes/mealie#3104](https://github.com/mealie-recipes/mealie/pull/3104)** (`mealie_random`) — `mealie/routes/admin/__init__.py:18`
   - PR 标题：rewrite logger to support custom config files
   - 提示：FastAPI 路由挂载 include_router（admin_log.router）被移除，可能导致下挂接口不可达或全局中间件保护缺失。
   ```python
   router.include_router(admin_log.router, tags=["Admin: Log"])
   ```
2. **[mealie-recipes/mealie#3345](https://github.com/mealie-recipes/mealie/pull/3345)** (`mealie_random`) — `mealie/routes/users/__init__.py:16`
   - PR 标题：feat: User-specific Recipe Ratings
   - 提示：FastAPI 路由挂载 include_router（favorites.router）被移除，可能导致下挂接口不可达或全局中间件保护缺失。
   ```python
   router.include_router(favorites.router, prefix=user_prefix, tags=["Users: Favorites"])
   ```
3. **[mealie-recipes/mealie#5050](https://github.com/mealie-recipes/mealie/pull/5050)** (`mealie_random`) — `mealie/routes/users/__init__.py:12`
   - PR 标题：feat: Consolidate Admin User APIs
   - 提示：FastAPI 路由挂载 include_router（crud.admin_router）被移除，可能导致下挂接口不可达或全局中间件保护缺失。
   ```python
   router.include_router(crud.admin_router)
   ```
4. **[mealie-recipes/mealie#3592](https://github.com/mealie-recipes/mealie/pull/3592)** (`mealie_targeted`) — `mealie/routes/admin/__init__.py:20`
   - PR 标题：chore: Remove Server Tasks
   - 提示：FastAPI 路由挂载 include_router（admin_server_tasks.router）被移除，可能导致下挂接口不可达或全局中间件保护缺失。
   ```python
   router.include_router(admin_server_tasks.router, tags=["Admin: Server Tasks"])
   ```

### `data.alembic_raw_sql_or_unique_lock` (`breaking_impact` · 4 条 / 3 PR)

1. **[mealie-recipes/mealie#3345](https://github.com/mealie-recipes/mealie/pull/3345)** (`mealie_random`) — `alembic/versions/2024-03-18-02.28.15_d7c6efd2de42_migrate_favorites_and_ratings_to_user_.py:188`
   - PR 标题：feat: User-specific Recipe Ratings
   - 提示：Alembic 迁移 upgrade() 执行原生 SQL（op.execute），绕过类型化迁移原语且可能带来锁表、数据变更与回滚风险。
   ```python
   op.execute("DROP INDEX IF EXISTS ix_users_to_favorites_recipe_id")
   ```
2. **[mealie-recipes/mealie#3345](https://github.com/mealie-recipes/mealie/pull/3345)** (`mealie_random`) — `alembic/versions/2024-03-18-02.28.15_d7c6efd2de42_migrate_favorites_and_ratings_to_user_.py:189`
   - PR 标题：feat: User-specific Recipe Ratings
   - 提示：Alembic 迁移 upgrade() 执行原生 SQL（op.execute），绕过类型化迁移原语且可能带来锁表、数据变更与回滚风险。
   ```python
   op.execute("DROP INDEX IF EXISTS ix_users_to_favorites_user_id")
   ```
3. **[mealie-recipes/mealie#5684](https://github.com/mealie-recipes/mealie/pull/5684)** (`mealie_random`) — `mealie/alembic/versions/2025-07-11-20.17.10_d7b3ce6fa31a_empty_migration_to_fix_food_flag_data.py:27`
   - PR 标题：feat: Remove "Is Food" and "Disable Amounts" Flags
   - 提示：Alembic 迁移 upgrade() 执行原生 SQL（op.execute），绕过类型化迁移原语且可能带来锁表、数据变更与回滚风险。
   ```python
   op.execute(
           dedent(
               f"""
                   UPDATE recipes_ingredients
                   SET quantity = 0
                   WHERE quantity = 1
                   AND recipe_id IN (
                       SELECT r.id
                       FROM recipes r
                       JOIN recipe_settings rs ON r.id = rs.recipe_id
                       WHERE rs.disable_amount = {"true" if is_postgres() else "1"}
                   )
               """
           )
       )
   ```
4. **[mealie-recipes/mealie#8183](https://github.com/mealie-recipes/mealie/pull/8183)** (`mealie_random`) — `mealie/alembic/versions/2026-10-14-00.00.00_f3a8b6c1d2e4_add_reverse_proxy_auth_method.py:24`
   - PR 标题：feat: reverse proxy auth
   - 提示：Alembic 迁移 upgrade() 执行原生 SQL（op.execute），绕过类型化迁移原语且可能带来锁表、数据变更与回滚风险。
   ```python
   op.execute("ALTER TYPE authmethod ADD VALUE IF NOT EXISTS 'REVERSE_PROXY'")
   ```

### `data.alembic_irreversible_migration` (`breaking_impact` · 2 条 / 2 PR)

1. **[mealie-recipes/mealie#5684](https://github.com/mealie-recipes/mealie/pull/5684)** (`mealie_random`) — `mealie/alembic/versions/2025-07-11-20.17.10_d7b3ce6fa31a_empty_migration_to_fix_food_flag_data.py:44`
   - PR 标题：feat: Remove "Is Food" and "Disable Amounts" Flags
   - 提示：Alembic 迁移 downgrade() 函数体为空/pass，发布异常时无法通过标准降级脚本安全回滚。
   ```python
   def downgrade():
       pass
   ```
2. **[mealie-recipes/mealie#8183](https://github.com/mealie-recipes/mealie/pull/8183)** (`mealie_random`) — `mealie/alembic/versions/2026-10-14-00.00.00_f3a8b6c1d2e4_add_reverse_proxy_auth_method.py:27`
   - PR 标题：feat: reverse proxy auth
   - 提示：Alembic 迁移 downgrade() 函数体为空/pass，发布异常时无法通过标准降级脚本安全回滚。
   ```python
   def downgrade():
       pass
   ```

### `api.pydantic_validator_removed_or_weakened` (`backend_contract` · 1 条 / 1 PR)

1. **[mealie-recipes/mealie#3345](https://github.com/mealie-recipes/mealie/pull/3345)** (`mealie_random`) — `mealie/schema/user/user.py:148`
   - PR 标题：feat: User-specific Recipe Ratings
   - 提示：Pydantic 模型 UserOut 的输入校验约束被移除或放宽：移除校验方法 @field_validator convert_favorite_recipes_to_slugs。
   ```python
   class UserOut(UserBase):
       id: UUID4
       group: str
       group_id: UUID4
       group_slug: str
       tokens: list[LongLiveTokenOut] | None = None
       cache_key: str
       model_config = ConfigDict(from_attributes=True)
   
       @property
       def is_default_user(self) -> bool:
           return self.email == settings._DEFAULT_EMAIL.strip().lower()
   
       @classmethod
       def loader_options(cls) -> list[LoaderOption]:
           return [joinedload(User.group), joinedload(User.tokens)]
   ```

### `code.unmanaged_open` (`code_smell` · 1 条 / 1 PR)

1. **[mealie-recipes/mealie#8536](https://github.com/mealie-recipes/mealie/pull/8536)** (`mealie_random`) — `tests/integration_tests/user_recipe_tests/test_recipe_create_from_ai.py:557`
   - PR 标题：feat: import recipes from PDF, Word, ODT, and text documents
   - 提示：直接调用 open，且该调用不是 with 或 async with 的上下文表达式。此线索只要求复核资源关闭路径，不判断泄漏已经发生。io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。
   ```python
   open(path, "rb")
   ```

### `data.alembic_destructive_migration` (`breaking_impact` · 1 条 / 1 PR)

1. **[mealie-recipes/mealie#3345](https://github.com/mealie-recipes/mealie/pull/3345)** (`mealie_random`) — `alembic/versions/2024-03-18-02.28.15_d7c6efd2de42_migrate_favorites_and_ratings_to_user_.py:193`
   - PR 标题：feat: User-specific Recipe Ratings
   - 提示：Alembic 迁移 upgrade() 包含破坏性操作 op.drop_table，上线后可能导致数据不可逆丢失或旧版本服务查询失败。
   ```python
   op.drop_table("users_to_favorites")
   ```

### `data.alembic_non_null_constraint_tightened` (`breaking_impact` · 1 条 / 1 PR)

1. **[mealie-recipes/mealie#3213](https://github.com/mealie-recipes/mealie/pull/3213)** (`mealie_targeted`) — `alembic/versions/2024-02-23-16.15.07_2298bb460ffd_added_user_to_shopping_list.py:77`
   - PR 标题：feat: Filter Out Shopping Lists That Aren't Yours
   - 提示：Alembic 迁移 alter_column 将列收紧为 nullable=False 且未设置 server_default，存量 NULL 行会导致迁移失败。
   ```python
   batch_op.alter_column("user_id", nullable=False)
   ```
