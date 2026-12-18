<!-- sn-method {"schema_version":"MethodMetadata/v1","category":"investigation","topic":"sdk-runner-startup-error-unmasking","scope":"global","repo":null,"basis":[],"body_hash":"b8587982d75a3a9a259f83aefe40baf4f2609f5c36ce53b6ba063adadf3b264a","recorded_at":"2026-10-22T07:37:50.528Z","sources":[{"host":"import","session_id":"hermes:hermes-investigation/references/sdk-runner-startup-error-unmasking.md"}]} -->
# 追溯 SDK/HTTP 宿主的 Runner 早退与被覆盖的环境错误

HTTP api/start 显示 DEPENDENCY_UNSUPPORTED 或 terminal Skill resolution attestation is missing 时，沿任务事件定位 Runner 原始 stderr，区分启动模块解析失败和业务依赖问题。

## When to Use
Pi SDK/HTTP 启动任务后立即失败，终态缺少 Skill 证明或业务 result，需只读确认根因。

## When Not to Use
已有明确业务脚本失败回执；不用于自动安装依赖、修改外部包或重试任务。

## Preconditions
- 能读取目标任务事件及其明确关联的 Runner 目录和当前宿主源码；先确认实际进程入口，不假定源码安装位置。

## Procedure
1. 读取目标 task 状态与 events，限定目标 Attempt；仅提取时间、错误和 asyncDir，不输出 controlToken 或完整控制记录。
2. 读取关联目录的 terminal.json、runner-exit.json 与 runner.stderr.log；before-worker-launch 表示业务 Worker 尚未启动，外层缺少证明可能只是后果。
3. 检查 Controller 校验顺序：是否先检查 Skill 证明再读取 result；核对终态适配是否丢弃原始 error。
4. 沿 HTTP process-manager、SDK 会话初始化、子代理 spawn 和模块解析函数追踪实际入口与环境传递。
5. 特别核对依赖定位是否只从 process.argv[1] 向上寻找 Pi package：TUI 入口位于 Pi 包内，而 SDK task-host 入口通常在业务包内；核对异步进程是否仅在找到包根时注入 JITI_ALIAS。
6. 用实际 stderr 和代码形成起因、Runner 早退、缺失证明、外层错误的因果链；分别说明已确认的本次失败和未复验的其它启动通道。

## Pitfalls
- 父 SDK 能导入 Pi 不代表新建 jiti/Node 子进程能解析同一包，扩展加载器别名不会自动跨进程继承。
- DEPENDENCY_UNSUPPORTED 不等于 Python、Lark 或 Hetu 依赖缺失；先看最早失败点。
- 不要为诊断重放 api/start/continue，不读取无关任务或泄露凭据。

## Verification
1. 至少用两个关联证据确认失败阶段：原始 stderr 与 runner-exit/terminal。
2. 路径定位原因必须核对实际宿主入口、包根查找和 spawn 环境三处源码；缺少任一处时降低确定性。
3. 重复失败须逐次核对日志，不能把同类报错推定为相同根因；不宣称未执行的修复或 TUI 对照已验证。

## Evidence
- 2026-10-22 在 prd-split-agent 的目标任务两次 Attempt 均读到 MODULE_NOT_FOUND @earendil-works/pi-coding-agent，terminal 标记 before-worker-launch。
- 当前 pi-expert app/http/process-manager.ts 用 node 启动 task-host.ts；pi-subagents src/runs/shared/pi-spawn.ts 的 resolvePiPackageRoot 仅检查 argv[1]；async-execution.ts 仅在找到包根时注入 Pi JITI_ALIAS。
- 当前 pi-expert src/runtime/controller.ts verifySkill 在结果读取前报告缺少证明，解释外层错误为何未呈现原始模块导入失败。
