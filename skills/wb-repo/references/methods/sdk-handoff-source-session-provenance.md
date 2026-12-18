<!-- sn-method {"schema_version":"MethodMetadata/v1","category":"investigation","topic":"sdk-handoff-source-session-provenance","scope":"global","repo":null,"basis":[],"body_hash":"25404baeab3b63425e8cfad96671d9378221566c551ab89e1b65036595160f01","recorded_at":"2026-11-03T13:31:36.415Z","sources":[{"host":"import","session_id":"hermes:hermes-investigation/references/sdk-handoff-source-session-provenance.md"}]} -->
# 区分 HANDOFF_MISSING 的模型中断、工具拒绝和来源会话缺失

业务 result success 后报 HANDOFF_MISSING 时，沿 Worker 工具事件、模型终态、handoffSource 和 Controller 错误优先级定位；区分模型 HTTP 500 未及调用与 persisted source session file 拒绝。

## When to Use
pi-expert 步骤收尾出现缺少必需的上下文交接，尤其业务结果已保存成功但整个 Attempt 失败时。

## When Not to Use
不用于跳过交接门禁、补造 checkpoint、修改控制状态或自动继续；不把历史 SDK 会话缺失结论套用于所有同名错误。

## Preconditions
- 明确 taskId 与只读诊断范围；能读该 Attempt 的 request/result、对应 Worker 日志以及实际加载版本源码。
- 遵守当前 Workspace 的 state/projection 读取限制；可从 request 的 attemptId 在本项目执行器元数据定位 Worker，不扫描全部会话或泄露控制凭据。

## Procedure
1. 以 request/result 的 taskId、attemptId 和目录绑定原执行，记录 result 是否仅 saved 而尚未 accepted。
2. 在当前项目的执行器元数据按唯一 attemptId 定位对应 run，读取其 events、会话尾部和 terminal；不要用当前诊断对话的检索命中作独立故障证据。
3. 统计真实 tool_execution_start 中的 handoff_checkpoint 次数及失败工具；出现零次调用时检查最后成功工具后的模型 errorMessage、stopReason、durationMs 和 willRetry。若模型 HTTP 500 后直接终止，应判定交接前模型中断而非工具拒绝。
4. 若存在 handoff 工具调用，读取对应 toolResult，区分结构校验拒绝、来源会话拒绝与成功持久化但未传递。源会话拒绝时才核对 pi-handoff 的 child root/parent session ID/file 规则、child header parentSession 和宿主 SessionManager 构造方式。
5. 沿 terminal.results[0].handoffSource → terminalObservation → Controller 接纳顺序查错误是否被覆盖。已有 result success 时，HANDOFF_MISSING 分支可能优先于模型失败原因，不能据展示标题判断最初故障。
6. 核对实际安装路径与源码哈希，形成按时间排序的因果链；只说明本地可证明的模型服务报错，不把通用网络错误推断成客户端断网或服务端内部具体故障。

## Pitfalls
- 业务 result success、子进程退出和 Task 接纳是独立事实；saved=true/accepted=false 不能说步骤完成。
- 没有 handoff 调用时，父会话缺失、格式错误或采集丢失都不是已证实原因。
- Worker 自己的持久会话不能替代工具要求的 root/parent 来源；只有实际来源拒绝证据才能沿旧 SDK 故障继续调查。
- 模型请求持续约三分钟不独立证明超时阈值；多模型候选不代表实际尝试了所有候选。
- 会话可能包含隐藏推理和无关资料；只引用工具回执、错误与必要执行事实。

## Verification
1. 关联 request/result、执行器 run 和会话工具回执的 Attempt 身份，确认事件流已结束。
2. 以真实 handoff 调用次数、最后成功工具回执、模型终态或 handoff toolResult 支撑分类；没有证据的部分显式留空。
3. 核对当前实际加载 Controller 的错误优先级，并与用户看到的错误一致；不执行模型、任务恢复或业务外部动作。

## Evidence
- 2026-10-22 只读案例：source-prepare result success，但 handoff toolResult 为 Subagent handoff requires a persisted source session file；当时 HTTP SDK 使用 SessionManager.inMemory，child 无 parentSession，定位为源会话持久化缺失。
- 2026-11-03 只读案例：source-prepare 第二次执行 expert_submit 返回 saved=true/accepted=false；其后 zai-coding-cn/glm-5.3 模型请求持续 180506ms 后返回 HTTP 500/code 1234。events 中 handoff 调用为零、失败工具为空，terminal 保留模型错误且无 handoffSource。
- 2026-11-03 核对 pi-expert 安装副本与源码 controller.ts 哈希一致：result 校验 catch 只在 DEPENDENCY_UNSUPPORTED/RESULT_MISSING 时优先展示 observation.error；成功 Result 后的约 891 行交接检查直接返回 HANDOFF_MISSING，解释了错误展示未突出模型故障。
