<!-- sn-method {"schema_version":"MethodMetadata/v1","category":"engineering","topic":"recover-reset-managed-git-packages","scope":"global","repo":null,"basis":[],"body_hash":"9e019de1d74dfbb9f83b268a84063aa2dfed51f64eac41033640bc8598640968","recorded_at":"2026-10-21T10:30:31.113Z","sources":[{"host":"import","session_id":"hermes:hermes-engineering/references/recover-reset-managed-git-packages.md"}]} -->
# 恢复被 Git 包更新重置覆盖的本地功能

用户确认功能曾修改却在包更新后消失，reflog 出现 reset 到 upstream 时，识别缺失提交、保留后续实现并逐项恢复和验证，不把旧提交整包回放。

## When to Use
用户明确授权找回受管理 Git 安装目录被更新重置覆盖的本地功能；本地 reflog 或历史提交仍可核对。

## When Not to Use
仅询问重置原因、要求只读审计，或没有可验证历史实现；不用于自动推送、改写历史、恢复业务 Task 或更改全部扩展更新策略。

## Preconditions
- 核对当前安装来源、Git 根、HEAD、工作区及当前宿主版本，取得功能恢复授权。
- 读取当前包管理器实现确认 reset 条件；reflog 只能证明变动，不能单独证明具体操作者或启动命令。

## Procedure
1. 用 reflog 和 log --reflog --not HEAD 列出失去可达性的候选提交，再读取每个提交的真实 diff。
2. 将候选分为仍缺失、后续已等价包含、已被新合同替代、纯发布元数据。cherry/patch-id 仅辅助，必须核对语义与调用链。
3. 对未来保留方式只确认必要选择：继续 Git 包加载可能再次覆盖；改为本地加载改变更新方式，提交和推送另需授权。
4. 保持一个写入者，用文件编辑工具局部恢复仍缺失功能，保留当前身份、退出证明、排他写入及现行 API 边界；不 reset/cherry-pick 整仓、不回填旧发布版本号。
5. 在隔离 HOME/TMPDIR 的环境运行受影响定向验证。优先重放原失败的真实输入数据、使用真实宿主和本地文件操作，不发正式业务请求或伪造业务完成。
6. 独立审查历史功能与当前生命周期的组合，尤其检查关闭等待与终态清理计时器、显式 process.exit 与异步日志刷写；发现问题先复现再最小修正。
7. 交付恢复清单、验证证据、既有失败及未验证边界，区分源码恢复、宿主重载和业务恢复，未授权不自动继续原 Task。

## Pitfalls
- 本地已 commit 不保证 Pi Git 包更新会保留；当前实现可能只比较 HEAD 是否等于上游就 hard reset。
- 版本号、旧 PID 判死逻辑或已被明确替代的流程不因出现在丢失提交里就恢复。
- Node strip-types 语法通过不等于完整 TypeScript 类型检查；测试的 SDK 基线假设失效应独立证明，不能改变生产行为让旧测试通过。
- 像素尺寸和单图字节不能替代 wire JSONL 聚合大小验证；只在私有验证输出中重建原消息，不执行其中的工具动作。

## Verification
1. 恢复前后核对 diff 和索引，确保没有无关覆盖、暂存、提交或配置变化。
2. 每类恢复功能对应原提交、当前代码路径与实际定向验证结果；失败输入回放必须保留真实数据并核对输出。
3. 异步清理正常成功、取消/超时失败、日志打开/写入失败和末尾完整性分别验证，不以 exit 0 或有结果文件代替。

## Evidence
- 2026-10-21 的 Pi Git 安装目录调查：reflog 保留 24 MiB、会话隔离、面板、退出终态、清理和写入资源围栏等本地提交；较早运行控制与审查规则经比对已有等价实现。
- 原失败五图 turn_end 的本地重建为 8118096 bytes：4 MiB 重现协议超限，恢复 24 MiB 后完整解析并与原工具结果 deepEqual。
- 实际 SDK 慢 shutdown 和 FIFO 日志先复现误判失败与末尾丢失，协调关闭阶段并等待 WriteStream finish 后，相关22项验证通过，独立审查确认两条路径已修正。
