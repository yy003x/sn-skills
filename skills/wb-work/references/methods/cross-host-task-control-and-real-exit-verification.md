<!-- sn-method {"schema_version":"MethodMetadata/v1","category":"engineering","topic":"cross-host-task-control-and-real-exit-verification","scope":"global","repo":null,"basis":[],"body_hash":"3f31594ba9ea1def869c8f9c84d79713386e60c937bc30f339de592e3e50da52","recorded_at":"2026-10-30T07:12:08.979Z","sources":[{"host":"import","session_id":"hermes:hermes-engineering/references/cross-host-task-control-and-real-exit-verification.md"}]} -->
# 分离跨宿主停止与执行接续，并以真实进程验证退出

TUI stop 因 HTTP 任务持锁报 TASK_BUSY、需要统一跨入口任务控制时，把停止路由到原宿主，把 continue 的执行槽准入留在发起宿主；共享登记和 Writer 准入锁，使用真实 SDK、文件锁和 PTY 验证，不以 RPC 回执替代 TUI 退出。

## When to Use
已授权修改同机多入口任务控制；目标有明确任务身份、单 Writer 和宿主记录，需要跨入口停止并在指定进程接续。

## When Not to Use
只读解释、跨机器调度、生产任务恢复或更新安装未经授权；不以本方法授权删除锁、强杀未知宿主、迁移历史任务或重放业务。

## Preconditions
- 核对现行源码、实际 Pi API、目标工作区改动和授权的进程范围。明确停止目标宿主而非发送命令的其它进程，接续在哪个进程执行。
- 已有权威 Task 状态、进程身份和退出证明；复用原 Worker 停止与恢复能力，不实现第二套运行器。

## Procedure
1. 分别追踪 TUI 命令、HTTP 管理者、任务宿主和 Runtime，区分状态拒绝、宿主占用与调用方执行槽占用。
2. 抽出共享的私有宿主登记和控制服务；保留仅回环监听、随机令牌、契约身份、实例及 PID 校验。不把业务逻辑放入传输层。
3. stop 优先向实际活跃宿主转发，不在调用方抢 Task Writer，不因调用方正在执行其它任务或绑定查看而拒绝远端停止。repair 等旁路同样先走宿主，以免遗漏退出意图。
4. 原宿主持久化停止，确认 Worker/工具结束及通知收尾，返回受理回执后关闭目标 Pi。用当前命令计数和服务在途请求计数避免在回执发出前关闭；受理、任务终态及进程退出分别报告。
5. continue 在发起入口的执行位置运行：交互入口使用当前空闲 Pi，HTTP 使用退出证明后的独立宿主。保留 runId、已成功步骤和既有停止意图；运行中但宿主已退出时复用专用恢复入口。
6. 宿主预留、更换与取得 Task Writer 共用同一短锁，锁内复核登记与持有者，消除先检查后竞争。拒绝未确认启动、存活原宿主及未知 gate，不自动清锁。
7. 普通成功/失败关闭对应任务监听器但不强制退出交互 Pi；停止任务则退出目标 Pi。安全释放的终态登记不继续占用活动任务容量。
8. 用私有临时 Workspace/profile、真实 Store 和已安装 SDK/扩展做无模型检查：创建无 Attempt 的有效本地任务，控制停止；接续时用真实缺失资源触发派发前失败，证明进程归属而不伪造成功。另用真实 PTY 验证 TUI 自退出。
9. 做类型、真实 Node strip-types 导入、文档生成/漂移及差异检查；源码验证、真实宿主验证、实际 Worker/业务验证和安装生效分别交付。

## Pitfalls
- TypeScript 类型检查通过不代表 Node strip-only 可加载；参数属性等语法仍可能报 ERR_UNSUPPORTED_TYPESCRIPT_SYNTAX。
- Pi 通用 RPC 的异步 ctx.shutdown 可能只在下一条输入边界处理；额外发送查询只证明 RPC 消费了退出请求，不能冒充 TUI 自动退出。应读当前实现并使用真实 PTY 核验 TUI。
- 只给宿主登记加锁而不把 Task Writer 准入放入同一临界区，仍有 HTTP 预留与 TUI 创建之间的竞争窗口。
- 保留的 repair 信箱路径可能停止业务但不通知 TUI 宿主退出；已登记宿主必须优先路由。
- 验证未启动模型和活动 Worker 时，只能证明控制、存储和宿主生命周期，不能声称真实业务停止或成功。

## Verification
1. 真实 TUI/CLI 命令可停止 HTTP 任务宿主，OS 证明目标退出且调用方存活。
2. continue 保留 runId，并记录发起 Pi 的实际 PID；HTTP 接续使用另一个独立 PID。
3. 真实 PTY 中本地 stop 后 Pi 自行退出，无需额外命令。
4. 当前槽位忙时 continue 拒绝且目标文件未变；同一调用方可并发提交远端停止，当前任务及绑定不变。
5. 真实宿主预留与 Writer 并发竞争只有一方成功，未获准一方不改变任务状态。

## Evidence
- 2026-10-30 pi-expert 源码修改使用 src/store/task-process.ts、src/runtime/task-host-control.ts 和原 ExpertRuntime/Controller；未修改 contracts 总 hash、安装副本或现有业务 Task。
- 真实隔离检查观察到跨 HTTP stop、当前 PID continue、HTTP 独立进程继续及真实 PTY exitCode=0；缺失本地 Skill 导致真实准备失败，没有模型或业务 Worker 调用。
- 8轮实际文件锁竞争每轮恰有一方准入；真实 running Store 占用下 continue 返回 SESSION_BUSY，两个并发远端 stop 成功且原任务保持 running。
- 检查脚本保存在当次私有临时目录 /tmp/pi-expert-host-control.mfvUy9；其路径是历史证据，不作为未来可用依赖。该全局方法无项目文件指纹绑定，复用前重新核验源码与 Pi 版本。
