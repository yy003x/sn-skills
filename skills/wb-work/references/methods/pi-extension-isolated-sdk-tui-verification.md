<!-- sn-method {"schema_version":"MethodMetadata/v1","category":"engineering","topic":"pi-extension-isolated-sdk-tui-verification","scope":"global","repo":null,"basis":[],"body_hash":"4da08a0f0541129948188122fa811ce238b7d9976fe2b58ed8149d725679774d","recorded_at":"2026-10-31T13:53:35.674Z","sources":[{"host":"import","session_id":"hermes:hermes-engineering/references/pi-extension-isolated-sdk-tui-verification.md"}]} -->
# Pi 扩展在不使用个人凭据的条件下验证 SDK 与真实 TUI

开发或精简 Pi 扩展时，隔离 HOME 和 PI_CODING_AGENT_DIR，以真实 SDK 检查命令、事件与不干预 prompt 的边界，再用真实伪终端验证显示、目录切换和重载；区分宿主初始化、内存事件和模型全链路证据。

## When to Use
已授权的本地 Pi 扩展开发或验证，要求不读取个人凭据、不调用付费模型、不修改当前安装，同时需要验证 SDK 和真实终端行为。

## When Not to Use
不能替代真实 provider、在线订阅接口、完整自动重试或实际模型对话验证。不自动安装、发布、改个人配置，不用模拟宿主替代真实 SDK。

## Preconditions
- 核对工作区、当前 Pi/Node 版本、导出的类型、文档及授权边界；以当前功能清单确定正负验收，不恢复已删除功能。
- 测试独立 HOME 和 PI_CODING_AGENT_DIR；只替换 HOME 无法防止继承 agent 目录污染。
- 确认系统伪终端入口；macOS 使用 /usr/bin/script，其他平台另行验证。

## Procedure
1. 先测试纯函数与真实临时文件。用真实 SessionManager 建造测试数据，明确这些条目不是模型调用结果。
2. DefaultResourceLoader.extensionFactories 加载实际入口，关闭扩展、Skills、模板、主题和上下文自动发现；ModelRuntime 注入 SDK 内存凭据和模型存储，设置 modelsPath:null、refreshOnCreate:false、allowModelNetwork:false。
3. 使用内存 SettingsManager；按当前类型设置 retry/compaction 禁用以及 cacheWarming:'off'。未信任场景显式 setProjectTrusted(false)。createAgentSession 后 bindExtensions({mode:'print',onError})，收集并断言无错误。
4. 核对精确命令集合和不应注册的输入、prompt、Provider 请求、工具改写 hook。通过真实 runner 分发 agent_start、工具事件、agent_end、再次 start、agent_settled，验证连续运行、结束和重复 settled 幂等。使用专用 emitMessageEnd 并比较事件和会话前后快照；按当前要求验证写入或无写入，不假定统计必然需要落盘。
5. 真实 CLI 使用白名单环境、临时 HOME/agentDir、--offline、禁用自动发现与明确 -e 入口，只发送 slash/UI 命令。需要会话切换时使用临时持久化会话，不使用 --no-session。
6. macOS script 的 stdin 用 /bin/bash -c 'cat | "$@"' 转为系统管道，spawn 设置 detached。以本测试进程组为清理边界；成功 /quit 后关闭 stdin，失败回收整组。
7. 以每次新输出确认命令、重载和退出；不要只匹配旧画面。原生会话替换可能覆盖 withSession 内通知，使用宿主实际完成信号，并回读目标 cwd、源文件字节、模型可见消息和选中分支。先以源码核实宿主是否会初始化空 auth.json，再断言其不含凭据，不把文件存在本身当作泄漏。
8. /cd 场景同时覆盖新会话、已持久化会话和非磁盘最后分支。forkFrom 默认读取磁盘叶子；用真实 SessionManager 检查当前分支不被替换。若采用非模型 custom 元数据保存分支选择，验证 buildSessionProjection().messages 不变且源文件不变。
9. 运行受影响类型检查与测试；打包预检排除已删除功能。报告验证分层和未覆盖项目，不把手工事件、终端消息或内存写入当作线上模型和磁盘恢复证明。

## Pitfalls
- 上游测试可能继承个人 PI_CODING_AGENT_DIR；发生污染时只清理证据能归属本轮的文件，不批量删除未知数据。
- Pi 1.4 的 SettingsManager.inMemory 可能默认信任，初始会话也可能已有原生条目；应比较基线，不假定空历史。
- Pi CLI 可以正常创建内容为 {} 的 auth.json；读取个人认证与创建隔离空文件是不同事实。
- withSession 里的 UI 通知可能被随后宿主的 Resumed session 覆盖；不能凭看不到通知判定切换失败，也不能仅凭通知判定成功。
- forkFrom 复制完整磁盘历史不保证维持当前内存选择的叶子；必须验证非末尾和空分支。custom 与 custom_message 的模型可见性不同。
- 只杀 shell 父进程可能遗留 script 或 Pi；测试必须清理自己拥有的整个进程组。
- 旧 Provider.stream 夹具与当前 TranscriptContext 可能不同；先核对协议，不为测试改变生产语义。

## Verification
1. 实际入口只注册预期命令与观察事件；不改写的消息、系统 prompt 和会话内容与基线一致。
2. 真实 TUI 显示、只读命令、目录切换、重载和退出完成；目标会话回读正确，源文件受保护，隔离认证为空。
3. 类型检查、相关回归和包内容预检通过；说明实际平台、未执行的在线接口及模型生命周期验证。

## Evidence
- Pi 1.4.0 导出类型、SessionManager.forkFrom/branch 与 auth-storage.js 的实现，以及 custom-footer 官方示例。
- ~/mycode/pi-utils/tests/utils-host.test.ts 使用真实 SDK dispatcher 验证精确命令、无 prompt 改写 hook、message_end 不替换和统计无会话写入。
- ~/mycode/pi-utils/tests/cd-command.test.ts 使用真实 SessionManager 验证源文件、完整历史、当前非末尾分支和空分支；scripts/tui-smoke.mjs 在 macOS 真实 CLI 回读 /cd 后的目录、消息与源文件。
- 这些文件位于当前工具仓库之外，未绑定 basisFiles；方法保持 unverified，复用时重新读取当前实现。
