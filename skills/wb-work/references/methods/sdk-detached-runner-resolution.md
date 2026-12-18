<!-- sn-method {"schema_version":"MethodMetadata/v1","category":"engineering","topic":"sdk-detached-runner-resolution","scope":"global","repo":null,"basis":[],"body_hash":"332919677a814fc57f81637856cc200bcc703a6d4f3d0de72f1edcea42c0a1e7","recorded_at":"2026-11-07T12:07:55.122Z","sources":[{"host":"import","session_id":"hermes:hermes-engineering/references/sdk-detached-runner-resolution.md"}]} -->
# 修复 SDK 宿主的异步 Runner 包解析并无业务验证

Pi CLI 能运行而 HTTP/SDK 的 pi-subagents Runner 报 Cannot find module @earendil-works/pi-coding-agent 时，复用宿主加载器解析、保留原始终态错误，并用无凭据真实链路验证。

## When to Use
已有真实 Runner stderr 证明模块解析失败，且已授权修改 pi-subagents/pi-expert；SDK 入口位于 Pi 包之外。

## When Not to Use
纯诊断、业务依赖失败、权限或认证恢复；不得自动执行原 PRD、迁移历史任务、安装全局依赖或发布。

## Preconditions
- 核对源码、安装、实际加载路径及工作区改动；开发目录可能就是安装克隆。
- 结构和执行语义变化按正式合同核对；总hash不等本身不要求Workspace同步或认定历史Task不兼容。
- 验证业务副作用、实际安装来源切换和服务重启分别需授权；不得仅凭源码修改声称当前进程已生效。

## Procedure
1. 用实际 SDK 扩展加载器运行包根解析探针；对比 argv 入口查找和宿主加载器的 import.meta.resolve，不安装第二份 Pi。
2. 保留 CLI 入口解析；入口不在 Pi 包内时复用已存在的宿主包解析函数，让异步 spawn 沿用现有 Pi/TypeBox JITI_ALIAS 映射。
3. 对持有 ChildProcess close 证明的 Worker 启动前退出，有限读取普通、非符号链接 stderr，复用统一脱敏器提取首条错误；保留完整私有日志、退出证明及不可覆盖终态。
4. 在终态适配中保留有界错误字段，优先 top-level error，其次单 Worker result.error；仅失败终态携带并持久化。错误展示不能绕过 Skill 身份、结果文件及产物检查；已有合法业务 Result 保持原语义。
5. 结构/字段变化按正式生成入口更新必要清单与示例；不强制同步Workspace总hash、不补写旧Task，HTTP公开错误保持有界安全摘要。
6. 在私有临时目录建立独立 Workspace/profile，去掉凭据与秘密环境变量，运行真实 HTTP start→SDK→Runner→Worker；预期在模型解析或认证之前停止，核验 Skill provenance 和原始错误，不把此失败视为业务链路成功。
7. 另以真实 Runner 的缺失配置文件产生启动早退，核对错误保存、脱敏、重复观察不覆盖终态，以及身份/digest 校验。
8. 经授权对齐项目加载来源与 HTTP 使用源码并重启；若旧契约宿主登记阻断启动，核实全部 closed、safeToRelease 和 OS 进程退出后，再获准原样归档宿主登记目录，绝不忽略未知登记或迁移 runs。
9. 只在本次验收需要且已有授权时核对实际服务help/SDK能力及受影响差异；不默认回读原任务全目录摘要，源码、安装、宿主、模型及业务分层报告。

## Pitfalls
- 扩展在父 SDK 中可加载，不代表独立 jiti 子进程可解析宿主包；不要用本地安装另一份 peer 掩盖问题。
- 原始失败可能在 terminal.results[0].error，而不是 terminal.error。
- 新契约可能阻断 HTTP 管理器扫描旧宿主登记；不能未经验证直接删目录或放宽兼容检查。
- 隔离 profile 无凭据时模型解析失败是验证边界，不证明真实模型或 PRD 工作流已成功。

## Verification
1. 真实 SDK 入口在 Pi 包外时仍解析到宿主实际 Pi 包；Runner 不再报 MODULE_NOT_FOUND。
2. 真实隔离 HTTP 任务已有 Skill resolution 和 Worker 初始化证据，原始失败保存并显示 EXECUTION_FAILED；公开 API 保持隐私边界。
3. 真实早退错误、不可覆盖终态、错误脱敏与外来身份/digest 拒绝均核对。
4. 静态类型、契约生成/检查与 diff 检查通过；实际服务恢复且原任务摘要未变。

## Evidence
- 2026-10-22：SDK 探针修复前仅 installedRoot 有值，修复后 entryRoot 与 installedRoot 均为实际全局 Pi 包。
- 真实隔离 HTTP/SDK/Runner/Worker 在无凭据 profile 下到达 Skill resolution 和模型解析，原始 Model unknown/unknown not found 保存为 EXECUTION_FAILED；未调用模型或业务服务。
- 真实 jiti Runner 读取不存在配置文件后早退，terminal 保留 ENOENT，重复退出观察未改 digest；外来身份和无效 digest 被拒绝。
- pi-expert typecheck、协议和契约检查通过；当前 Workspace 改为相邻源码后，实际 SDK 能力查询及 4312 HTTP help 回读通过；原失败任务 13 个文件摘要未变。
- 当前总hash仅可选来源/安装完整性政策取代旧强制Workspace联动；宿主依赖解析、真实早退错误及不可覆盖终态知识保留，不声称旧实验重新执行。
