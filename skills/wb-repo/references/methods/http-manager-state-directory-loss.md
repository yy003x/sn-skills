<!-- sn-method {"schema_version":"MethodMetadata/v1","category":"investigation","topic":"http-manager-state-directory-loss","scope":"global","repo":null,"basis":[],"body_hash":"848eddbc93035264283d784e51aac14438f6a9528f181ad34014e1bb4cae5155","recorded_at":"2026-10-22T08:55:11.969Z","sources":[{"host":"import","session_id":"hermes:hermes-investigation/references/http-manager-state-directory-loss.md"}]} -->
# 只读定位 HTTP 管理进程存活但运行状态目录丢失

api/start 返回 EXECUTION_INDETERMINATE、status 返回 TASK_NOT_FOUND 时，核对实际宿主、管理锁与私有状态目录，区分 HTTP 运行状态故障和业务配置失败。

## When to Use
HTTP 能响应但任务创建结果不明，且尚无业务步骤日志。

## When Not to Use
已有任务 Attempt 明确失败时优先追踪对应 Runner/业务回执；不用于重启服务、删除锁或重放请求。

## Preconditions
- 用户授权只读诊断；可读取服务实际进程信息、相关运行目录、日志和对应源码。

## Procedure
1. 先读 help/status；通过网络接口和进程参数确认目标 IP 是否本机、实际 Workspace 与源码入口，用 lsof 定位 stdout/stderr 日志。
2. 核对管理目录及锁是否存在、属主权限和时间；不输出锁 token 或进程控制凭据。记录进程 PID 与观察时间，避免并发重启混淆证据。
3. 沿 start 的 Workspace 加载、输入解析、管理锁 assertOwner、进程登记、宿主派发追踪；核对普通 ENOENT 是否被包装成 EXECUTION_INDETERMINATE。
4. 仅调用已检查为只读的配置加载和输入解析，验证当前契约 hash、Workflow 资源与 resolver；命令行旧 resolver 可能被专家声明覆盖，必须查真实优先级。
5. 用原始文件缺失观察、日志和代码闭合因果链；若没有原请求关联日志，只将原请求归因标为高度可能，不宣称确定删除者或时刻。

## Pitfalls
- help/health 正常不证明管理锁仍有效；运行目录被删除后常驻进程仍可能监听端口。
- 不要把累计日志中的旧故障当成本次故障；只读排查期间其它操作可能重启服务。
- 重建目录和服务重新监听不证明完整业务链恢复；不得用 start 重放来验证只读诊断。

## Verification
1. 确认实际服务路径、目录状态及错误映射三项相互支持。
2. 区分已确认运行状态故障、原请求推断和未验证的模型/外部依赖。

## Evidence
- 2026-10-22 只读观察到本机 HTTP 管理进程运行时，目标 Workspace .pi/http-processes 不存在；其退出日志出现 mkdir .writer-gate ENOENT。
- 核对 pi-expert process-manager.ts serialized 在派发前调用 TaskLock.assertOwner；task-lock.ts 读取 .writer.json，普通错误经 asExpertError 包装为 EXECUTION_INDETERMINATE。
- 同轮只读 WorkspaceLoader.load 和输入 resolver 成功，声明 hash 与 HTTP 底座 hash 一致；期间由其它操作重启服务并重建目录，未重放原任务。
