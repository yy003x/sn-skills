<!-- sn-method {"schema_version":"MethodMetadata/v1","category":"investigation","topic":"runtime-and-performance","scope":"global","repo":null,"basis":[],"body_hash":"746db6049d79608f116116c414af6da1f90ef2ede96eec46853594df270e4fdc","recorded_at":"2026-11-12T08:10:56.960Z","sources":[{"host":"import","session_id":"hermes:hermes-investigation/references/runtime-and-performance.md"}]} -->
# 运行、状态与耗时的只读调查

只读调查任务运行、资源消耗、模型用量、步骤耗时和恢复证据；区分进程启动、模型调用、工具、失败重试及等待，不把累计 token 或存活状态误当成本与成功。

## When to Use
解释任务为什么慢、running/failed 是否真实、CPU/内存是否过高、某个 Step 消耗在哪里、是否值得复用进程；也用于实际宿主、会话路径和失败输入核验。

## When Not to Use
不用于授权停止、重跑、修复、清锁、部署或写业务数据；不把历史案例当当前证据，不用性能判断替用户批准架构取舍。

## Preconditions
- 用户已指定调查对象与只读目标；先定位 Workspace、Task、Run、Attempt 及观测时间，同一 Task ID 可能存在多份不同运行。
- 已能读取必要的状态、私有执行回执、原生会话或进程信息；缺失证据保留未知，不启动真实业务或模型补证。

## Procedure
1. 固定 Workspace、Task/Run、实例和采样时点；核对服务 PID、实际启动命令、profile、加载路径和版本。开发源码、安装文件与进程已加载版本分别记录，旧 health 成功不证明新接口可用。
2. 沿 Task/Step/Attempt→执行回执→原生会话→业务产物→Controller 接纳追踪。外层 BLOCKED、RESULT_MISSING、RESOURCE_MISSING、STORE_CORRUPT 等不是根因；读取原始错误，区分首次失败与后续恢复错误。
3. 区分运行载体结束、工具退出、Result 文件存在、业务校验、状态接纳与远端完成。running、continue 受理、PID 存活、stale badge 或租约只提供有限观察，不产生控制授权；记录缺失或损坏不能据此判定已停止。
4. 性能先划分本机资源、模型用量和端到端耗时。由回执绑定 PID、进程启动时间、PPID/进程组，枚举当前真实后代，区分管理服务、Task 宿主、Pi Worker、扩展辅助进程和工具；不能把机器上所有 node/pi 归给目标任务。
5. 使用只读系统快照记录 CPU、累计 CPU 时间、内存和机器容量。macOS 压缩内存环境下 RSS 不代表完整占用，结合 top 的 MEM/footprint 口径；瞬时 CPU、累计 CPU 时间/存活时间与全机 CPU 比例分开。历史峰值与持续压力没有采样证据就不声称已知，系统内存紧张也不能直接归因于某任务。
6. 从每个 Attempt 的原生执行起止时间、preparedAt 和状态事件重建时间线。prepared→agent_start 是含准备开销的近似启动窗口，不冒充纯 spawn 测量；按 Task active 区间与失败后重新启动间隔区分执行和等待。events.jsonl 可能一行包含事件数组，先核对格式。
7. 按 Attempt 汇总用量且不重复合并 state 缓存、execution 回执与同一原生会话。活动 Attempt 的 state 可能落后，用绑定的执行回执/原生会话注明采样点；增长中的两个文件允许时点差，不立即判定统计错误。
8. 累计 token 必须拆 input、output、cacheRead/cacheWrite，核对提供方 totalTokens 口径；reasoning 可能已包含在 output，不能再加一次。累计反复携带的上下文不等于一次上下文长度，也不等于新生成字数；缓存用量与实际金额分开，未知价格或订阅结算不得估算确定费用。
9. 结合完成响应数、工具调用数、错误数、compaction 和逐轮输入上下文判断高用量来源。会话 assistant durationMs 不是纯 reasoning 或服务端排队；明确它是客户端模型调用区间。工具起止可用于区间分析，嵌套或并行工具不能直接累加为端到端关键路径。
10. 比较启动窗口与分钟级模型/工具时间，再判断进程复用是否命中瓶颈；只读观察不能宣称已测得未实现 SDK 改造的收益。首次冷读与同进程热缓存分开，最后活动时间也不是执行开始时间。
11. 检查业务语义与机器结果是否一致：合法 producer 输出不等于下游有效；文字计划、batches、服务数量、固定交接与实际接纳分别核对。发现矛盾只报告证据与影响，不修改运行中产物或代替 Worker 重放外部操作。
12. 图片或大响应分别核对工具结果、wire JSONL、聚合终态和上下文；磁盘最大行可能不包含被拒帧，不把 MiB 直接解释为 token 根因。提高限制、像素压缩与逐图策略解决不同问题，先看重复 Base64、serializer 和当前限额。
13. 文档与外部查询沿实际 transport、cwd、参数 schema 和消费链取证。Lark 相对图片路径不一定基于 --content 文件；Hetu 区分 pre-request、namespace、合法空命中和服务故障，调用次数不是 HTTP 次数，非空结果或包装码不是业务证据。
14. 核对创建前 capabilities、HTTP 存活、任务创建与业务执行阶段。核对实际 PI_CODING_AGENT_DIR、RPC 事件合同及运行时 Schema 加载方式，不跨 fork 比版本，不用重放 start 验证路由。管理展示脚本与常驻服务何时生效分别说明。
15. 重建失败时输入、修改行为和当前文件，不能凭当前可解析或 mtime 晚于失败归因竞态。仅在已有失败输入只读副本上分析；没有快照即保留未知。合法外部模板变体应由所属适配器处理，不能让 Worker 改报告伪造符合。
16. 会话路径从父 --session/--session-dir、PI_CODING_AGENT_SESSION_DIR、profile sessionDir、默认与单次覆盖逐层追踪，以实际回执 sessionFile 为准。fresh 与 fork 分开；恢复使用原会话，不能用新路径重建历史。append 成功不等于已持久化。
17. 模型 auto 配置不证明实际 SSE/WebSocket；持久错误可能丢失 cause/errno，不猜网络根因。当前成功可清除旧请求故障。Node spawn 不继承交互 alias 的临时环境；macOS getconf 缓存目录与 TMPDIR 分别判断。Skill collision 按当前解析器来源解释，不固定历史路径。
18. 交付结论、采样时间、关键证据、影响与未知。若问题转为修复或架构实施，明确该动作尚未授权；达到当前调查目标即停止，不自动加 profiling、实验、全仓扫描或真实模型验证。

## Pitfalls
- 停止确认、可靠退出、完整业务 Result 与成功接纳是不同证据，不能互相替代。未知副作用不因 task.json 缺失或当前进程不在而获准重发。
- 全机内存/CPU、Task 宿主与 Worker 消耗不可混为一谈；单次快照不能说明峰值或长期趋势。
- 缓存读取占比很高时，直接用总 token 描述计费或新内容规模会夸大；模型响应耗时也不能直接称为推理时间。
- 活动状态是不断变化的样本；注明时点，只有影响结论的真实异常才定向补查，不为保证新鲜无限轮询。
- 错误枚举、可达源码与真实日志是不同层级；静态搜到错误码不证明发生过，搜索不到汇总代码也不否定现场。
- 历史方法、旧版本号、旧 profile、旧订阅与路径只是线索，不能恢复已退出规则或据此改当前配置。

## Verification
1. 结论可追溯到当前目标身份、原始回执或会话和必要源码；核对运行与完成、事实与推断的边界。
2. 耗时、token 与进程统计说明范围、单位、时点、完整性，避免重复计算嵌套工具、缓存、reasoning 或并行区间。
3. 不启动新 Task/模型、不停止或修改现有运行、不清锁、不写业务资产；无法证明的峰值、成本、失败输入或 SDK 改造收益明确未知。

## Evidence
- 既有运行调查方法归并了服务/profile 不一致、创建前能力检查、会话路径、图片协议、失败后改稿与状态接纳等只读取证经验；历史案例本身不证明当前有效。
- 本轮只读实践使用已绑定 Attempt 的 execution/activity/state、原生 Pi JSONL、ps/top 与任务业务产物，验证可以区分缓存主导的模型累计、秒级启动窗口、宿主累计 CPU 与低 Worker 占用；不保存具体任务进度或未经实测的改造收益。
