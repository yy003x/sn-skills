<!-- sn-method {"schema_version":"MethodMetadata/v1","category":"engineering","topic":"pi-extension","scope":"global","repo":null,"basis":[],"body_hash":"5d6f24a8d75a63d4f9e11ddc7611ae810a4599daa56ea5d755ded13c9bb1a3c5","recorded_at":"2026-11-07T12:07:55.119Z","sources":[{"host":"import","session_id":"hermes:hermes-engineering/references/pi-extension.md"}]} -->
# Pi 扩展、宿主与 Provider 集成

Pi 扩展、宿主与 Provider 集成：按当前授权核对宿主、生产消费路径和真实结果，保留适用边界。

## When to Use
当前任务涉及Pi 扩展、宿主与 Provider 集成，需要选择完整方法和必要验证时。

## When Not to Use
不扩展读写授权，不恢复已退出机制，不把历史版本或测试结果当当前事实；知识治理本身不运行测试或业务。

## Preconditions
- 核对当前授权、正式owner、现行合同和同期改动。

## Procedure
1. **宿主依赖与配置**
- 定位开发源、实际安装来源和当前宿主版本；直接导入的宿主包按当前 Pi 规范声明 peerDependencies，本地编译所需开发依赖独立保留，锁文件经正式入口同步。
- 用户要求“完全移除宿主依赖”与只改成 peer 是不同目标；前者须消除实际导入、打包依赖和隐性加载，同时保留命令输出与宿主注入边界。
- 用实际包加载路径核对依赖警告。additionalExtensionPaths 等直接加载可能缺少 packageRoot，不能据此证明包级警告已修复。
- Node 原生 strip-types 不能代表 Pi 对 node_modules TypeScript 的加载；沿当前 jiti、真实 ESM exports 和宿主 aliases 验证。require.resolve 失败不一定是 import-only 包缺失，ESM 不保证使用 NODE_PATH。
- 扩展私有设置由自身配置拥有者管理，不与 Pi 原生 settings.json 双重维护。项目覆盖须匹配信任与路径规则，配置变化不自动影响已运行进程。
2. **子会话与父工具**
1. 使用已安装工具的真实注册路径和公开合同，不注册重复父 UI 或复制工具实现。TypeScript 入口按宿主加载器解析，而非原生动态导入。
2. Child 问题绑定精确父 Session、requestId、过期与取消；父 UI 串行处理，结果回到原调用。旧桥与新桥不能同时拥有通道，缺适配器时沿现行原生通道而非另造未授权 UI。
3. modelTier 与模型继承由子代理层裁决；session-local contextWindow 按实际最终模型及 fallback 的 registry 上限收敛，不修改全局 models.json。前后台、chain、append、nested、resume 的持久信息不能漏字段；历史已开始执行的选择不被新默认覆盖。
4. 前台 SDK 会话与后台 Node runner 分别管理生命周期，不能假定每个 Child 都是独立 Pi 进程。实际 peer 解析需在 detached runner 的真实加载环境验证。
5. UI/resolver 的模拟或纯组件通过不证明真实父子问答和取消生效。实际 TUI、RPC、宿主组件、模型业务分别报告范围。
3. **有界图片与事件协议**
- 区分模型上下文、工具 SDK 结果、wire JSONL 和聚合终态。像素缩放、逐图 Worker 或 token 窗口不直接保证协议行字节合规。
- content 与 structuredContent 可含同一图片。只在序列化前的 wire 副本中删除可完全重建且 data/MIME/note 一致、无额外元数据的重复项；不修改 SDK 原对象、模型输入或程序化结果。
- 普通消息与 agent_end/turn_end 各有实际预算，既保留合法 tool-only 完成，也保留真正超限的失败；不要只修单图帧却忽略聚合事件。
- 用当前真实 read 的授权图片验证字节、解析和原结果不变，再判断上限是否需要调整。上限从当前源码和用户决定核对，不固化旧 4 MiB 或其他历史数字。
4. **Provider 凭据、请求和配额**
- 订阅 OAuth 与公共 Platform API key 是不同合同；产品 provider 名称与内部 credential provider ID 分离，认证只发给经核对的官方 origin，不读取或输出 auth.json。
- hosted search、图片、Fast 等按当前官方实现核实 endpoint、模型范围、参数、配额信号与输出格式。service_tier 字段已发送或目录声称支持不证明服务端真正生效。
- 图片计费请求前检查输出路径及现有祖先，拒绝逃逸和悬挂软链；发生不确定计费或输出后不跨 Provider 静默重试。
- Fast 开关、重置额度消耗、用量读取是不同副作用。真实额度写入须相应授权，不用普通测试消费额度；列表失败不回退到泛化消耗选项。
- 冷却只辅助 Pi 自身重试，排除额度/认证/计费终止类错误，不在 wrapper 重放失败流。等待可取消，每次唤醒重读期限；reset/shutdown 取消全部等待者，防止旧请求恢复。
- 并发缓存和 UI 发布需要 generation fence，不能仅清空缓存后让旧在途响应重新覆盖。quota 刷新失败不应触发再次消耗。
5. **显示、统计与导出**
单一 footer owner，领域扩展发布状态或结构化事件。异步工作固定源 session/branch，完成后不能写入已切换会话。运行统计区分工具时长、模型时长和真正 settled；等待提醒采用当前批准的渠道并可靠清理计时器。

导出只处理已声明的可导出记录，不扫描原始私有历史。独占创建、现有祖先和软链检查都须在实际写入前；不能靠叶节点 O_NOFOLLOW 宣称所有路径竞态已解决。窄终端按真实可见宽度而非字符串长度验证，着色与宽字符不能越界。
6. **归并来源**
归并宿主依赖/移除依赖、配置隔离、父子工具桥接、contextWindow、图片去重与聚合终态、Provider 搜索/图片/Fast/容量恢复、footer/session 协作及对应项目 peer/UI 方法。具体私有路径与版本仅在相关项目核对，不把旧事故代码原样当当前补丁。

项目差异通过当前项目 list_references/read_reference 发现绑定方法，分别尊重pi-subagents、pi-ask-user、pi-handoff、pi-expert和业务Workspace各自owner，不直接引用未绑定旧摘要。
7. **Provider的计费、取消与有据搜索**
1. 在Provider节补充：目录HTTP 200但目标slug缺失或models为空不能证明支持；客户端版本和响应体积上限均须重新核对，局部cap不是官方限额。
2. 明确已知消耗结果与随后quota刷新是两个错误边界，刷新失败不能重新消耗；经授权重试同一操作时保留原幂等身份。
3. 自动provider序列惰性解析，显式provider不跨家fallback，取消立即终止；已取得图片bytes后本地转换或写入失败不触发再次计费。
4. 承诺有据搜索的接口必须取得真实来源；标准SSE按事件合并多个data行，来源限HTTP(S)并去重，遵守当前scoped模型范围。
5. 不迁入旧endpoint、型号、client_version、JWT字段组合或账号资格结论；后续真正接入时才查当前官方合同，本轮不联网、不查凭据、不新增mock或付费验证。
8. **严格协议与真实工具终止**
1. 补入严格解析验证矩阵：UTF-8分片、同chunk多帧、无末尾换行、缺失/乱序/新增消息、保留字段覆盖、非法Unicode空白、尾逗号和追加垃圾；不得用trim或删逗号修合法化。
2. 重复终态消息投影保留来源、顺序、数量和可核验证据；普通帧、聚合wire、metadata和诊断分别有界，短畸形帧不触发反复大历史序列化。
3. 生命周期覆盖willRetry、agent_settled、慢末帧和永久半帧；有限drain超时不能制造成功。
4. tool-only豁免必须绑定当前批次真实toolCall IDs、工具名、terminate=true和isError=false，并满足当前完整turn/settled及无待继续输入；新轮次、重试和后续输入清除旧依据。
5. 工具成功封存非成功业务outcome仍可能是正常载体结束；不豁免schema、acceptance、业务接纳或真实退出检查。
6. 只在以后实现受影响协议时选择既有最小用例，知识归并不执行测试、不恢复旧4MiB常量。
9. **真实宿主及环境代理边界**
1. hook throw是否使Child失败须沿当前宿主出口核对；defaultTools=[]只影响对应工具类别，不能推断扩展工具全部禁用。
2. 热加载检查完整传递依赖图，缓存开关或入口URL变化不证明原生传递缓存已隔离；不全局清缓存影响在途运行。
3. TUI空白行、高度和快捷键以真实组件render及当前类型为准；KeyId的pageUp/pageDown区分大小写。
4. process.env代理写入不得以Proxy为receiver间接定义原生不接受的数据描述符；父写入沿真实target，child overlay由AsyncLocalStorage隔离，描述符保持configurable/writable/enumerable。
5. resolve hook中不再次触发自身解析；需要的依赖入口在注册前解析缓存，hook只查缓存或nextResolve。ESM import-only入口不能以CJS解析失败判缺依赖。
6. 包内Agent发现核对manifest声明的是当前发现器接受的目录还是文件，并以实际发现结果判断；不把安装成功当角色可执行。
7. 查询SDK版本优先公开VERSION或当前宿主实际来源，不从扩展局部包解析失败推断宿主版本过旧。
8. 凭据按真实provider ID由认证owner读取，产品别名不证明共享登录；只核对必要脱敏元数据，不读出token，不凭历史openai/openai-codex关系要求重登录。
10. **字面文本、工具注册与逐项意图合同**
1. 字面显示先核对 Markdown renderer；需要文本围栏时长度超过输入最长同类围栏串，控制字符和需要区分的 tab 显式转义；持久原文不改。
2. 宽度按真实 render(width) 和可见列处理；真实组件验证标记、换行、tab、未闭合围栏与后续输出，不只断言字符串。
3. 关键启动失败不能假定 handler throw 会终止 Child；沿实际 runner 检查捕获行为，以显式可观察失败结果阻止执行。进程内 Child 不得通过 process.exit 终止父宿主。
4. 包装原生对象时核对 Proxy receiver/descriptor；process.env 等特殊对象不能机械 Reflect.set(target,key,value,proxyReceiver)，错误按真实调用定位，不归因字符串内容。
5. 不要替换 registerTool 为再次调用当前 registerTool 的自递归包装器；所需上下文放现有 execute/异步局部通道，同栈重入与跨调用并发隔离。
6. Provider 接管先核对当前 hook 能力与有效 Provider 对象，委托 OAuth、动态目录和公开属性/方法，不从静态默认重新造 Provider；保留同步启动、流迭代、取消与 generation 边界。
7. 意图/验收分类按真实任务语义和输出合同，覆盖中文否定、英文并列否定；核对并行/chain 的逐项参数传递，不能要求只读任务通过编辑满足错误推断。
11. **问答降级与来源范围**
普通TUI、RPC降级及无预设选项三条路径分别核对allowFreeform与真实候选校验；多选自定义值归selections、comment保持独立，参数不能在子代理桥接中丢失。历史漏洞不视为仍未修复，未来仅在受影响实现时核对原路径。
12. **额度窗口与异步footer**
仅用渠道正式数据源，不以本地token推算余额；按官方unit/number/时间语义区分窗口，不按额度大小猜周期，缺失、零和失败不混成100%。已过期不意味额度重置。保留单一footer owner、现有统计口径和窄屏布局；查询按generation隔离、单请求合并、退出取消清理，失败不沿用旧值，不保存完整账号响应。

## Pitfalls
- 历史接口、路径和测试计数仅作线索；适用条件与当前代码变化需重新核对。

## Verification
1. 按本次目标选择最少必要检查，采信职责内明确成功，不无条件回读、哈希或模型试跑。

## Evidence
- 同主题原有方法与本次旧资产独有知识语义归并；来源可追溯至本轮只读运行 f1592853 的对应输出，不声称重新执行历史验证。
- 本轮完整只读核对旧方法与去重正文，来源为pi-subagents运行 f1592853 的对应context-builder产物；仅归并独有安全边界，不恢复旧接口、默认测试矩阵或未授权动作。
- 旧pi-access订阅图片接口曾以xai/openai作为公开名、openai-codex作内部认证名，auto按xai→openai选择。这仅保留旧接口语义，不能当后继pi-sinan或当前服务支持/额度/名称的证明；后续需按实际版本及用户决定核对。不迁入旧非公开后端URL、具体型号或client_version作为现行事实。
- 退出的独立model-quota旧方法与当前已不存在的extensions/model-quota不再作为项目实现；GLM双窗口显示偏好归USER，通用认证/数据源/异步显示边界归本主题，不保留旧认证端点和实测余额。
