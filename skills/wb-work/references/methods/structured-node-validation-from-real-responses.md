<!-- sn-method {"schema_version":"MethodMetadata/v1","category":"engineering","topic":"structured-node-validation-from-real-responses","scope":"global","repo":null,"basis":[],"body_hash":"6474fc3f9a82893c5cd0f0fa8f94887a607057156afadde21e8cf491a3dffb1c","recorded_at":"2026-12-18T13:30:20Z","sources":[{"host":"import","session_id":"hermes:hermes-engineering/references/structured-node-validation-from-real-responses.md"}]} -->
# 用真实层级响应修正 Mermaid 画板节点数量、类型和平铺假设

单张 Mermaid 图在更新前被 single node 或 unmanaged Mermaid child node 校验拒绝（尤其时序图包含 life_line、combined_fragment）时，读取真实节点响应，按唯一源码根和完整双向归属树识别，不以节点数量、图形类型白名单或平铺假设误判人工画板。

## When to Use
已授权修复结构化资源更新前的误判；单一逻辑对象实际包含多种渲染节点或多层级，创建可用而更新被拒绝时。

## When Not to Use
不用于证明没有人工编辑、忽略外部或混合内容、重放未知写入或替代远端发布验收；不把某次 Mermaid 渲染出现的节点类型作为其它协议的通用白名单。

## Preconditions
- 明确实际加载的外部能力路径及工作区；修改安装副本须在授权范围内，不能假定开发目录和安装目录一致。
- 有完整真实节点响应和冻结的旧源码；缺响应时仅针对已授权画板执行公开只读 GET 并把材料保存在私有位置，确认失败位置和已有写入，已成功项不重发。

## Procedure
1. 沿校验函数和首次写入点核对真实错误。校验可能在 Journal 创建前失败，因此没有回执不等于没发过只读请求；也不能从整组失败推断此前成功项未执行。
2. 从真实响应提取 ID、syntax、children、parent_id 和节点类型。先识别具体误判点，不凭失败的图型推测；时序图的 life_line、combined_fragment 是已观察到的正常渲染类型。
3. 保留以下检查：响应完整、唯一 Mermaid syntax 根、与旧源码一致、ID 非空且唯一；各层 children 列表合法且不重复，引用的节点存在，子节点 parent_id 与父节点一致。
4. 从唯一根遍历全部后代，拒绝重复访问、循环、共享节点及根外节点；全部返回节点都必须可达。按归属而非固定类型白名单或直接子节点平铺来识别，既允许单根也允许完整子树。
5. 同步契约：结构与源码匹配只证明当前归属，不能证明图形未被人工修改；已知人工修改不得声称可通过重建保留。不改变目标配对、先新图成功再换源删旧板、回执与未知写入保护等既有保护。
6. 使用真实响应和实际安装模块做一次定向本地检查，复用已有成功图的 preflight；在内存副本中针对本次变更检查嵌套和错误归属，并明确这只是算法输入，不是额外远端证据。没有具体需要时不追加全量测试、重复回读或远端写入。
7. 按目标仓库的版本约定同步库版本与根包元数据，不安装依赖或更改 vendor；检查实际差异后交付，任务恢复、发布、提交和推送分别按授权执行。

## Pitfalls
- 只保留唯一 syntax 节点而忽略其它节点会漏掉独立内容；只查 parent_id 或只查 children 的单向检查不能确认完整归属。
- 固定的 composite_shape/connector 白名单曾拒绝工具自己导入的时序图。不要每遇到新图型就猜一个白名单，更不要因出现未知类型就断言人工编辑。
- 归属树检查仍无法识别全部附属于同一根的人工修改；不得把算法接受说成没有人工编辑或可以保留人工布局。
- 本地验证不需要替换真实画板，也不需要重新执行已成功的其它修改；真实失败材料不提交到公共仓库。

## Verification
1. 真实失败节点响应与冻结源码通过实际的 validate_nodes；已有成功流程图的原始 preflight 仍通过。
2. 对真实数据的内存副本检查受影响边界：嵌套归属可接受；错误源码、重复 ID、多根、独立节点、缺失引用、父子不一致和断开的循环仍被拒绝；只报告实际执行的检查项。
3. 确认修改仅涉及目标算法、契约和版本元数据，不修改业务材料与远端；无需为再次证明已成功结果追加测试层级。

## Evidence
- 来源记录早期实现曾要求 len(nodes)==1；一次真实 Mermaid 响应包含一个 syntax 根及 25 个图形/连线子节点，之后改为平铺类型白名单，该白名单已不再作为正确保护要求。
- 对两张失败画板执行公开 CLI 只读 GET，分别返回 22 和 23 个节点，均含 4 个 life_line 与 1 个 combined_fragment，且归属于唯一 Mermaid 根；原 validate_nodes 因只允许 composite_shape/connector 而拒绝。
- 新版本把 validate_nodes 改为完整双向归属树；临时检查脚本用两份真实时序图、一个已有 30 节点流程图的 preflight 及内存嵌套案例验证通过，7 项错误源码/身份/归属案例被拒绝，过程中远端写入为 0、未写任务文件；临时材料可能已被清理。
- 外部实现与更新契约位于对应能力库及发布文档 skill 的引用文档中；本全局方法不绑定具体项目文件指纹，复用前须核对实际加载的实现。
