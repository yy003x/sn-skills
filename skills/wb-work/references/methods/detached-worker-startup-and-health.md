<!-- sn-method {"schema_version":"MethodMetadata/v1","category":"engineering","topic":"detached-worker-startup-and-health","scope":"global","repo":null,"basis":[],"body_hash":"890b730b939db69b105d052c3d732349b3a21c8f7181aff81e7e962aebe29ffe","recorded_at":"2026-11-10T09:49:54.401Z","sources":[{"host":"import","session_id":"hermes:hermes-engineering/references/detached-worker-startup-and-health.md"}]} -->
# 独立 Worker 启动诊断与只读进展探测

Worker 无活动记录、任务一直 running 但无执行进程时，区分宿主与 Worker、原生依赖加载与业务执行；在动态加载前捕获错误，并用已授权的周期只读探测分级展示，不把静默当失败或授权重放。

## When to Use
调度宿主仍存活，Worker 执行/活动回执缺失，或界面仅按 running 声称执行中；已获授权修复独立 Node Worker 启动和监控展示。

## When Not to Use
不是任务恢复、重启、依赖安装或模型调用授权；不把历史项目错误当成当前根因，不以活动快照替代执行终态。

## Preconditions
- 核对源码、安装副本、实际进程来源及其规则，git status 确认单一写入者。
- 只读取得指定任务的当前 Attempt、不可变派发意图、执行观测及回执路径；周期和静默提示口径须由用户确认。

## Procedure
1. 先区分 Task Writer 存活、Worker 回执/身份存在、最近活动和可靠终态；只定位当前 Attempt，不扫描全量历史。
2. 沿独立 Node 的完整静态导入链核对运行依赖。Pi 扩展别名或源码 devDependencies 可使开发加载成功，却不保证独立进程/生产安装成功；实际运行需要的库声明为 dependencies。
3. 轻量引导入口先验证私有控制与写入绑定，再动态加载可能失败的 Worker 实现。保存有界、脱敏、绑定 Attempt/请求摘要的首个错误；父进程补记缺回执时的 OS 退出观察，不覆盖具体错误、不创建伪终态。
4. 在 RPC 初始化前记录真实 starting 快照。展示层按已授权周期只读核对全部活动分支、执行回执、未决观测、本机进程身份及最近活动；未知/退出/缺回执、存活但静默、读取失败分别提示。
5. 共用主对话与面板探测结果，快速 UI 刷新复用缓存；Task/run/状态变化使缓存失效，关闭或切换使用代际隔离。告警停动画，后续新活动可解除静默提示；权威状态、恢复权限及不重放规则不变。
6. 用实际 Node 和临时目录验证入口加载、已知缺失依赖、已有停止意图及诊断绑定；使用既有存储夹具验证静默阈值、进展恢复、只读性和展示一致。无模型测试必须在 RPC/Prompt 前有可证明的拒绝点，不能假设删除未被启动路径读取的配置就能阻断执行。

## Pitfalls
- 只改“旧 Worker”文案不能修复启动失败；static import 在模块执行前失败，模块末尾 try/catch 捕获不到。
- Writer 活着不证明 Worker 推进；模型长推理或工具长运行没有新事件时只能提示未观察到进展，不自动失败、停止或重试。
- 派发意图已存在而没有 PID/回执仍不得重发；错误诊断和 OS 退出观察不自动授予恢复权限。
- 测试 Controller 的 launch 出现不等于观测已持久化；等待具体观测条件，避免把夹具竞态当产品缺陷。
- 新包验证若会执行 npm ci，先核对安装授权；未执行打包/部署/真实业务验收须明确区分。

## Verification
1. 定向测试覆盖缺依赖加载失败留存、诊断脱敏/首错保留/身份拒绝、真实停止前不启动模型。
2. 覆盖阈值前后、活动恢复、已退出/异地主机/执行未决、主对话与面板一致、关闭面板仍探测、快速刷新不重复探测及状态不变。
3. 类型检查与受影响 diff；成功后不无条件扩大套件或重跑业务。

## Evidence
- 2026-11-10 在 ~/mycode/pi-expert 的 tests/native-worker-host.test.mjs 通过实际生产源码缺 typebox 的临时加载验证，错误为 ERR_MODULE_NOT_FOUND，并保留绑定诊断。
- 同仓 adapter、commands、native-worker-host 定向测试 44 项通过；worker-activity 7 项通过；类型检查通过。业务任务及安装副本未因此更新，结果不代表线上任务恢复。
