# 规则说明卡片：`code.fastapi_blocking_call_in_async_route`

> 本卡片同时服务于工程登记和研究追溯。生命周期为 `validated`（Task 060 接入 `fastapi` 规则包与闭集黄金基准，Task 064 在公开 FastAPI 全栈仓 `mealie-recipes/mealie` 主干历史探针中获 2 笔真实异步路由阻塞 I/O 切片实证并晋升 `validated`）。

## 1. 基础信息

| 字段 | 内容 |
| --- | --- |
| 规则 ID | `code.fastapi_blocking_call_in_async_route` |
| 规则名称 | FastAPI 异步路由内同步阻塞调用 |
| 版本 | `v1` |
| 规则阵营 | `code_smell` |
| 生命周期 | `validated` |
| 负责人 | `Prisk-System` |

## 2. 分类标签

| 字段 | 内容 |
| --- | --- |
| 风险性质 | `pr_intrinsic` |
| 适用范围 | Python、FastAPI（Rule Pack：`fastapi`；质量属性：`reliability`；破坏性：`none`） |
| 依赖层级 | `framework` |
| 分析目标层 | `ast_syntax`，`diff_delta` |
| 证据呈现形态 | `code_slice` |
| 严重度 | `High` |
| 一票抬升 | `false` |
| 一票抬升条件 | `null` |

## 3. 为什么制定

### 观察到的工程问题

在 FastAPI 的 async def 路由端点直接函数体中调用了同步阻塞 I/O 或休眠函数（requests.*、time.sleep、urllib.request.urlopen、同步 open）。

### 为什么值得检测

FastAPI 会在主 asyncio 事件循环直接运行 async def 端点，任何同步阻塞调用都会冻结整个工作进程的事件循环，拖垮所有并发请求。

### 现有规则为什么不能覆盖

通用 Python 规则不区分同步函数与 FastAPI 异步事件循环路由上下文，无法精准捕捉此类框架并发陷阱。

### 研究或工程价值

严格限定在 async def 路由直接体内触发，自动放行 FastAPI 会放入线程池执行的同步 def 路由与嵌套同步辅助函数。

## 4. 检测定义

### 比较单位

FastAPI async def 路由端点直接函数体内的单条 ast.Call 语句。

### 适用性

适用范围：Python、FastAPI。归属规则包 `fastapi`（依赖层级 `framework`），仅在激活 `fastapi` 规则包时参与评估，未激活时归入 `excluded_by_stack` 而非 `Unanalyzed`。

### 闭集

requests.{get,post,put,delete,patch,head,options,request}、urllib.request.urlopen/urlopen、time.sleep、内置 open(...) 与 pathlib.Path(...).open(...)；排除 aiofiles.open 及同步 def 路由。

### 触发条件

带 FastAPI 路由装饰器的 async def 函数直接体内（enclosing_function_kind == 'async_function'）出现同步阻塞调用闭集且与变更行相交时触发 Hit。

### 触发特征

- `async_route_enclosing`：`source` 为 调用直接位于 async def FastAPI 路由函数体；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。
- `blocking_call_in_closed_set`：`source` 为 调用属于 requests.*/time.sleep/urllib.request.urlopen/open/Path.open 闭集；`value_type` 为 `boolean`；`operator` 为 `eq`；`threshold` 为 `True`；`required` 为 `true`。

### 不触发条件

同步 def 路由端点（由线程池运行）、使用 httpx.AsyncClient/asyncio.sleep/aiofiles.open、位于嵌套同步 def 辅助函数内或仅变更测试文件。

### 输入

head Python AST、三点 Diff 新增行。

### Finding

code.fastapi_blocking_call_in_async_route Finding，包含端点名、阻塞调用类型、严重度 High 与证据切片。

### 证据位置

file path、call node、changed lines。

### 上下文切片

展示异步路由内阻塞调用切片。

### 影响类型

`pr_intrinsic_risk`。

### 规则终态

- **Hit**：满足触发闭集且与 Diff 变更行相交，输出结构化 Finding 与完整证据切片；
- **NotFound**：上下文适用且完整检查闭集对象后未命中风险条件（包括显式安全形态、收紧方向或排除路径）；
- **Unanalyzed**：未解析自定义框架基类记 `missing_framework_context`；动态变量、解包或切片截断记 `unsupported_structure_details`；变更未触及适用上下文记 `context_not_established`。

### 构造样例

- **正例 / 反例 / 退避边界**：已固化至端到端闭集黄金基准 `backend/prisk/evaluation/golden_benchmark.py`（`code.fastapi_blocking_call_in_async_route.positive` / `.negative` / `.unanalyzed`）与单元测试 `backend/tests/domain/rules/test_fastapi_pack.py`。

## 5. 理论与项目依据

- FastAPI Documentation: Concurrency and async / await - Technical Details (def vs async def)
- Python asyncio Documentation: Running Blocking Code
- Ruff ASYNC210/ASYNC221/ASYNC230/ASYNC251 (blocking-http-call / blocking-open-call / blocking-sleep-in-async-function)

## 6. 限制与反例

- 可能误报：读取极小本地只读静态文件或经由 run_in_threadpool 间接包裹但字面展开的调用可能被标记为复核线索。
- 可能漏报：跨函数调用的同步阻塞辅助函数、同步数据库驱动调用（如未包装的同步 ORM 查询）不在本单文件直接调用闭集内。
- Python 动态特性限制：通过别名重命名模块（如 import requests as r）或间接 getattr 调用不会命中当前闭集。
- 规则不判断：不评估单次阻塞 I/O 的实际耗时与线上并发 QPS。
- 必须人工复核的上下文：需确认是否应改为异步客户端/asyncio.sleep/anyio.to_thread，或直接将路由改为同步 def。

## 7. 有效性计划

| 字段 | 内容 |
| --- | --- |
| 验证义务 | `literature_inherited` |
| 验证方法 | Task 060 单元测试与端到端闭集黄金基准（正例/反例/退避）。 |
| 数据集 | Task 060 闭集黄金基准测试套件与 FastAPI 规则包单元测试。 |
| 判定依据 | 规则卡片三态定义与黄金基准预期。 |
| 指标 | 闭集黄金基准通过率、证据切片完整率 |
| 验收标准 | 正例/反例/Unanalyzed 全部通过且三方契约一致。 |
| 未解决问题 | 是否扩展同步 httpx.get/post 等阻塞调用留待真实仓评估后决定。 |
