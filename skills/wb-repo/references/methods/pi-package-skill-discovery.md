<!-- sn-method {"schema_version":"MethodMetadata/v1","category":"investigation","topic":"pi-package-skill-discovery","scope":"global","repo":null,"basis":[],"body_hash":"6bfe89041e7753f3313f136d3b9ea8eaaf1c3634d6eb893fd2c6d71089c38e87","recorded_at":"2026-11-19T14:04:27.583Z","sources":[{"host":"import","session_id":"hermes:hermes-investigation/references/pi-package-skill-discovery.md"}]} -->
# 核对 Pi 包的 Skill 发现与加载边界

按安装范围、资源声明、过滤及按需读取分层核对 Skill 可用性，区分静态配置成立与实际加载成功。

## When to Use
用户询问 pi install 后哪些 Skill 可用、是否跨项目生效，或需要定位 Skill 未被发现的原因。

## When Not to Use
不用于证明 Skill 业务执行成功、依赖就绪或模型必然自动选用；不直接套用于其他宿主。

## Preconditions
- 能够核对目标 Pi 版本的包与 Skill 文档，以及目标包的资源声明。
- 若要确认当前实际可用，还需对应 profile 的有效配置和加载诊断；仅有仓库文件时限于静态结论。

## Procedure
1. 先区分安装范围：个人安装与带 -l 的项目安装不同；确认当前 agent 目录或 profile，项目资源还受信任状态影响。
2. 读取 package.json 的 pi 资源声明。明确列出的 Skill 目录不能解释为扫描整个仓库；无 pi 清单时再按当前版本的约定目录发现规则判断。
3. 核对声明路径下的 SKILL.md，并检查描述、解析错误、名称冲突及 disable-model-invocation 等影响发现或自动选择的条件。
4. 核对 settings 中的包级资源过滤：省略类型字段与空数组含义不同；过滤不能扩展包允许暴露的资源。遇到清单缺字段或过滤组合等边界时，定向核对当前实现，不凭简化规则推断。
5. 交付时分别说明资源是否已声明、是否已实际发现、是否已读取完整 Skill、是否已执行业务。Pi 通常先提供名称、描述和路径，任务匹配后才读取完整内容，不能把发现等同自动执行。

## Pitfalls
- pi-package 关键词用于包目录发现，不是 Skill 加载开关。
- 个人安装不等于所有 profile 或所有系统用户共享。
- 安装成功不证明 Python、CLI 等业务依赖就绪；项目特有准备步骤不能推广成所有包的默认要求。
- 模型可能没有自动选择相关 Skill；显式调用也不替代业务结果验证。
- 不要为确认发现规则而擅自安装、改配置、授权项目信任或重载运行实例。

## Verification
1. 静态核对以当前文档、目标资源声明及必要实现片段一致为完成依据，并明确尚未验证的运行态。
2. 如确需证明实际发现，在获准的目标会话检查启动诊断及对应 Skill 入口；只对缺失或冲突项继续调查。
3. 只有实际执行及对应业务结果才能支持业务完成结论，不将加载检查当作业务复用成功。

## Evidence
- 读取 Pi packages.md，观察到个人与项目安装范围、显式 pi 清单、约定目录发现及资源过滤规则。
- 读取 Pi skills.md，确认启动时提供 Skill 元信息、完整指令按需读取，并记录无描述、名称冲突及禁止自动选择等边界。
- 读取 package-manager.js 的 collectPackageResources 等实现片段，观察到清单、过滤及约定目录的不同分支，空过滤数组明确禁用该类型资源。
- 读取目标包 package.json，观察到五个逐项声明的 Skill 路径；目录查询返回对应五个 SKILL.md。该操作支持静态声明与文件存在结论，不证明当前 profile 已加载或业务执行成功。
