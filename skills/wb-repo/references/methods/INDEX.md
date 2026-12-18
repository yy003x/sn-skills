# wb-repo 经验方法索引

<!-- 由 sn-experience 生成（类别 investigation），不要手改；按 When to Use 只读取相关条目。 -->

- [全仓 Map 驱动的模块分析与保守优化](conservative-repository-cleanup.md)：用户要求全仓系统分析、建立 Map、按模块优化代码/配置/文档，且不确定内容保留；需要保护既有和并发修改、明确静态覆盖与实际业务验证边界。
- [区分 Git reset 移出的提交与当前缺失的功能](git-reset-history-and-feature-retention.md)：用户询问 reset 覆盖了多少本地提交或改动、某项功能是否被回退或仍然缺失，或是否值得恢复旧提交/旧改动时。
- [只读定位 HTTP 管理进程存活但运行状态目录丢失](http-manager-state-directory-loss.md)：HTTP 能响应但任务创建结果不明，且尚无业务步骤日志。
- [取消或中断的委派任务：实际写入事实核验](interrupted-worker-write-attribution.md)：含写入能力的委派任务被取消、失败、中断或未完整返回，运行汇总与文件变化存在矛盾，需要确认是否留下文件修改及其来源时。
- [定位 Jiti JSON 导入触发 Ajv 根 default 错误](jiti-ajv-json-root-default.md)：扩展初始化时报 Ajv schema root default，尤其原生 Node 与 Pi/Jiti 行为不同，或刚把 JSON.parse 改为静态 JSON import。
- [只读区分 Lark 标题回读失败中的 Wiki 节点与 Docx 对象混用](lark-title-readback-reference-type-diagnosis.md)：Lark 发布在写前标题回读失败，尤其正文 fetch 成功、Wiki node 查询有标题但发布报 missing。
- [只读定位 npm 双缓存目录与写入来源](npm-cache-writer-attribution.md)：用户询问多个 npm 缓存目录由谁写入、为何同时存在。
- [父子进程启动协议混版的只读诊断](parent-child-launch-protocol-skew.md)：任务尚未进入业务步骤，子进程在启动许可或身份登记时退出，且运行器源码近期修改。
- [核对 Pi 包的 Skill 发现与加载边界](pi-package-skill-discovery.md)：用户询问 pi install 后哪些 Skill 可用、是否跨项目生效，或需要定位 Skill 未被发现的原因。
- [运行、状态与耗时的只读调查](runtime-and-performance.md)：解释任务为什么慢、running/failed 是否真实、CPU/内存是否过高、某个 Step 消耗在哪里、是否值得复用进程；也用于实际宿主、会话路径和失败输入核验。
- [区分 HANDOFF_MISSING 的模型中断、工具拒绝和来源会话缺失](sdk-handoff-source-session-provenance.md)：pi-expert 步骤收尾出现缺少必需的上下文交接，尤其业务结果已保存成功但整个 Attempt 失败时。
- [追溯 SDK/HTTP 宿主的 Runner 早退与被覆盖的环境错误](sdk-runner-startup-error-unmasking.md)：Pi SDK/HTTP 启动任务后立即失败，终态缺少 Skill 证明或业务 result，需只读确认根因。
