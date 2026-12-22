# wb-work 经验方法索引

<!-- 由 sn-experience 生成（类别 engineering, documentation, operations），不要手改；按 When to Use 只读取相关条目。 -->

- [修复分类缺失导致静默过滤与空集合误通过](classification-before-filtering.md)：分类字段缺失或非法导致必要条目消失，实际集合和预期集合复用同一错误分类器后同时变空，最终检查误报成功。
- [仓库图片压缩：先确认引用，再按保真要求验收](compress-repository-images.md)：需要减小仓库图片体积，尤其是准备更换格式、删除旧图，或希望压缩能实际改善文档加载时。
- [分离跨宿主停止与执行接续，并以真实进程验证退出](cross-host-task-control-and-real-exit-verification.md)：已授权修改同机多入口任务控制；目标有明确任务身份、单 Writer 和宿主记录，需要跨入口停止并在指定进程接续。
- [独立 Worker 启动诊断与只读进展探测](detached-worker-startup-and-health.md)：调度宿主仍存活，Worker 执行/活动回执缺失，或界面仅按 running 声称执行中；已获授权修复独立 Node Worker 启动和监控展示。
- [外部 Skill 与报告接入、内部数据对外开放及独立客户端的验证边界](external-integration-and-public-api-projection.md)：已授权在项目中接入外部 Skill、从外部报告提取结构化结论、把内部运行数据开放为对外 API，或交付独立 HTTP 客户端、可分发 Skill 时。
- [HTTP 客户端：help、实际路由、Skill 与可刷新使用说明的一致性](live-http-client-contract-alignment.md)：服务端协议变更需同步客户端，或明确要求通过目标 help 手动刷新完整使用说明。
- [展示本机IPv4服务地址并分离首选地址策略](local-ipv4-service-urls.md)：已授权在Node服务status、概览或示例中展示本机IPv4调用地址。
- [本机进程身份不依赖可变主机名](local-process-identity-hostname.md)：已证明本机进程记录与当前身份只在 hostname 上不一致，且用户授权修改本机进程身份规则。
- [模型策略归执行器统一实现，上层透传并保留配置来源与恢复身份](native-model-selection-passthrough.md)：编排器需原样透传模型字段，或已授权统一执行器模型优先级、逐 Agent 设置、包内角色默认配置及配置文件。
- [Pi 当前交互取消、会话切换与终态事件](pi-current-call-ui-cancellation.md)：Pi 扩展中的选择→确认→执行→再次选择需要在当前调用闭合，且取消、超时、会话切换/结束不得留下问题或批准。
- [Pi 扩展在不使用个人凭据的条件下验证 SDK 与真实 TUI](pi-extension-isolated-sdk-tui-verification.md)：已授权的本地 Pi 扩展开发或验证，要求不读取个人凭据、不调用付费模型、不修改当前安装，同时需要验证 SDK 和真实终端行为。
- [Pi 扩展、宿主与 Provider 集成](pi-extension.md)：当前任务涉及Pi 扩展、宿主与 Provider 集成，需要选择完整方法和必要验证时。
- [保持 JPEG 编码参数修复 Pillow 优化编码缓冲不足](pillow-optimized-jpeg-buffer.md)：已授权实现或修复 JPEG 压缩，真实复现优化编码失败，且需保持原质量、4:4:4 和尺寸。
- [流水线输入选择、步骤改名合并、生成器接入与生成固化的边界](pipeline-input-rename-merge-and-generator-boundaries.md)：已授权修改流水线：给步骤增加共享资料、调整发布或子文档交接、改名或合并 Stage/Step、拆分结果文件、接入外部生成器，或把一次高质量生成固化进生产流程时。
- [恢复被 Git 包更新重置覆盖的本地功能](recover-reset-managed-git-packages.md)：用户明确授权找回受管理 Git 安装目录被更新重置覆盖的本地功能；本地 reflog 或历史提交仍可核对。
- [仓库图片压缩：先确认实际引用对象，再按无损或有损标准验证替换文件](repository-image-compression.md)：评估、准备或实施仓库静态图片压缩与替换，需要判断替换本地文件是否影响文档展示、打包分发等消费者，并验证体积收益与画质约束时。
- [统一资源身份并分离解析成功与传输成功](resource-identity-and-download-integrity.md)：连接器同时接受资源token及官方文件URL，或素材下载成功回执与实际文件不一致。
- [精简发布门禁：按目标范围和分步证据恢复](scope-aware-publication-guards.md)：已授权精简外部发布库的误拦截路径，且可查看目标准备、选址、持久回执及实际消费者。
- [受限修改与分层验证](scoped-change-validation.md)：当前任务涉及受限修改与分层验证，需要选择完整方法和必要验证时。
- [修复 SDK 宿主的异步 Runner 包解析并无业务验证](sdk-detached-runner-resolution.md)：已有真实 Runner stderr 证明模块解析失败，且已授权修改 pi-subagents/pi-expert；SDK 入口位于 Pi 包之外。
- [持久状态、准入与真实副作用](state-and-concurrency.md)：已授权修改状态持久化、并发准入、恢复或副作用实现；日志、小文件、完整检查点明显膨胀，或需将随机身份目录改为确定性序号。
- [用真实层级响应修正 Mermaid 画板节点数量、类型和平铺假设](structured-node-validation-from-real-responses.md)：已授权修复结构化资源更新前的误判；单一逻辑对象实际包含多种渲染节点或多层级，创建可用而更新被拒绝时。
- [多阶段审查的结构化闭环与隔离真实验收](structured-review-closure-validation.md)：实现或验证由独立 reader、汇总、单一 writer、验证及最终复审组成的本地审查流程，且已有固定 JSON 解析与委派底座时。
- [分离写入成功与资源身份补全，沿原回执恢复而不重放](successful-write-missing-resource-identity.md)：多步骤发布在真实成功响应后因缺少新资源 ID 中断，后续步骤或输出仍需要该身份，且有稳定真实锚点与原回执。
- [收紧命令参数、协议升级与有上限增量批处理的验证方法](tightened-input-protocol-upgrade-and-bounded-batch-validation.md)：已授权修改命令参数校验、升级依赖或核心协议、或实现有上限的增量批处理任务，需要设计对应验证时。
- [修复并验证 Pi 状态面板的独立动画与实时计时](tui-live-widget-clock-validation.md)：已授权修复 Pi widget 在等待模型、没有新工具事件时冻结的图标与耗时；现有诊断已经定位到快照渲染。
- [先核对图片引用，再验证压缩或格式替换](verify-image-consumers-before-format-conversion.md)：需要判断压缩本地图片能否改善文档加载、能否保留原格式缩小文件，或改扩展名后哪些引用需要同步更新。
- [减少 Worker 的命令猜测与输入提取往返](worker-input-discovery-reduction.md)：真实执行记录显示模型在寻找 prepare/finish/validate 入口、反复试错工具参数或手写服务输入提取脚本；已有加载器能够校验并完整展开固定输入。
