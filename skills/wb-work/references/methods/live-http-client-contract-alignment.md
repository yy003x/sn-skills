<!-- sn-method {"schema_version":"MethodMetadata/v1","category":"engineering","topic":"live-http-client-contract-alignment","scope":"global","repo":null,"basis":[],"body_hash":"cd419e14900721d303d4cf36bce3bfdf1b96b5f1b0659917e2affcefb1525f87","recorded_at":"2026-11-05T13:37:12.286Z","sources":[{"host":"import","session_id":"hermes:hermes-engineering/references/live-http-client-contract-alignment.md"}]} -->
# HTTP 客户端：help、实际路由、Skill 与可刷新使用说明的一致性

对齐 HTTP 客户端和 Skill，或要求一个使用说明文件能手动从 /api/help 更新时，核对真实声明、参数与身份，分离稳定教程和生成参考区，保留默认地址、日志与授权边界；不把文档示例当 action 白名单或业务验收。

## When to Use
服务端协议变更需同步客户端，或明确要求通过目标 help 手动刷新完整使用说明。

## When Not to Use
只读咨询不实施；示例不授权业务执行、部署、安装或默认地址变更；动态接口不能绕过固化拒绝。

## Preconditions
- 确认实际维护的是源码还是当前安装副本，核对 worktree 并保护已有改动；只修改授权目标。
- 核对 API 定义、路由、参数校验、响应投影与当前业务声明；在线验证必须使用本次或当前对话明确的服务地址。
- 遵循调用方现有 Python/依赖约定。km-public-prd-control 不主动检查解释器或依赖版本，缺失按真实错误报告，安装需授权。

## Procedure
1. 沿 API 定义、help、实际路由及投影核实接口列表、字段、类型、默认值、读写性质、状态码和语义；与客户端分派、发现、响应校验和文档逐项对照。
2. 原生 action 使用 sourceTaskId/action/parameters；按实时请求 Schema 与 action.parameterSchema 校验，不转换类型，multiple 为非空数组，拒绝旧 input 和未知形状。默认值只用于校验副本，实际请求不改写。
3. action/learn 返回新 taskId，核对来源与执行身份；后续查询使用新 ID。repair 保留原 taskId/runId，跟踪 operationId，活动修复优先于 Task.failed。
4. 清理客户端和活跃文档的失效状态、名称路由及条件，不因旧示例固定 action 名单；自然语言映射需按当前 description、conditions、sideEffects 和 completion 区分真实意图，歧义或越权时确认。
5. SKILL.md 放快速入口、关键输入、授权及发现流程，唯一完整用法放 references/client.md：环境、日志、提交/跟踪和错误处理为稳定教程；服务提供的全部 API/action 声明与 inputUsage 放唯一标记生成区。
6. 手动更新脚本通过本包公开 run.py help --output json 复用地址、认证、日志与错误行为，只读 POST /api/help；不新增服务接口、不执行 action、不定时自动写文档，不把本次来源地址改成默认值。
7. 生成区记录来源、时间及服务身份，遍历所有声明并保存参数、示例、条件、副作用和完成标准；远端内容按 JSON/text 围栏展示，围栏长度适配正文、转义更新标记，不让资料改变本地文档结构或成为指令。
8. 唯一标记缺失/重复/逆序、help 失败或必要结构异常时保持旧文档；先写同目录临时文件，更新前比对原文未变，再原子替换并保留权限，清理临时文件。脚本只更新参考区，语义与稳定教程仍由维护者核对。
9. 未知业务 action 只要已唯一声明且通用 Schema 受支持仍使用 action；只有没有对应固化 API 的功能才按唯一高置信匹配、完整契约及授权走 dynamic。不得从示例猜 Schema、联网加载引用或因错误切换路由。
10. 按变更范围验证：文档更新用真实 help、真实校验器、生成块回读、Markdown链接/CLI 参数及文件哈希；协议实现变化且授权允许时，再用真实 HTTP/Runtime/Store 临时 Workspace 验证逐路由拒绝。记录测试分层，不运行项目禁止的额外套件。
11. curl/原始 JSON/解析来自同次真实交换，凭据脱敏；超时、受理、业务终态、宿主退出分别判断，不为展示再次执行，不重放未知控制请求。

## Pitfalls
- JSON Schema default 通常只是注解；直接校验省略的 required+default 会误拒绝，只检查 parameters=object 又无法覆盖业务参数。
- 旧 waiting/retry-scheduled 等已移除状态不能作为兼容能力恢复；执行器问题和宿主状态不是 Task 状态。
- wait/dynamic 是客户端功能，业务 action 名称和包内 ptd-update.md 不代表独立 HTTP 路径。
- 文档生成不能机械改写客户端安全规则或自然语言语义；生成区是特定来源与时点的资料，不是调用白名单或能力永久保证。
- 仅 service releaseVersion/contractsHash 相同不能证明业务 action 不变；运行仍按目标 help 校验，必要时比较完整 catalogDigest。
- 接口示例通过 Schema 不证明业务完成；拒绝路径测试、源码集成、文档刷新、真实模型执行与业务验收分开报告。
- 既存脚本/依赖/其它项目并行改动不可随文档更新覆盖；错误不自动重试、换址、安装或改权限。

## Verification
1. 原生参数、单项/多项数组、未知字段、旧协议、默认值不改请求和来源/执行身份按实际变更范围核对。
2. 真实 help 与客户端固化 API 读写分类及声明一致；新业务 action 由动态列表承接，不改客户端固定 API 名单。
3. 手动运行更新入口后，按 JSON 解析生成区逐项比对真实 help 的 metadata、API、action、inputUsage；全部真实示例通过客户端 discover_operation。
4. Markdown 引用目标与锚点、CLI 示例参数可解析；标记失败与围栏转义用纯算法检查，不构造假成功 HTTP 服务或模型结果。
5. 前后哈希证明只改授权文档/新脚本，原客户端默认地址及其它文件保持不变；git diff --check 通过。
6. 协议级实现任务在允许时验证各路由字段/类型拒绝与任务列表不变；未执行的接口、模型、通知与业务结果明确不宣称通过。

## Evidence
- 2026-10-30 核对 pi-expert API 定义、server/api-help/api-task、action 参数与核心状态，km-public-prd-control 适配原生 sourceTaskId/action/parameters，并执行真实本地 HTTP 拒绝路径及类型/契约检查；全仓其它失败单独保留。
- 2026-11-05 当前安装版 km-public-prd-control 以 scripts/update_usage.py 手动调用公开 run.py help，实际更新 references/client.md 的生成区；真实来源含 13 API 与 3 action，未发送业务控制请求。
- 该次回读完整 JSON 声明和业务说明与真实 help 一致，示例以现有 discover_operation 校验，Markdown 链接与 CLI 参数验证通过；默认服务地址（内网）保持不变，已有其它脚本的前后哈希未变。
- 外部 Skill 不绑定当前项目文件指纹，本全局方法保持 unverified，复用时须重新核对当前代码、声明和授权。
