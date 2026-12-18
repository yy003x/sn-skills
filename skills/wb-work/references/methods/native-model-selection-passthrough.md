<!-- sn-method {"schema_version":"MethodMetadata/v1","category":"engineering","topic":"native-model-selection-passthrough","scope":"global","repo":null,"basis":[],"body_hash":"c8cd532da6bb5099dba10e17d3cacfcfdd663f377235a82972a38105e42bd5a9","recorded_at":"2026-11-03T12:38:40.601Z","sources":[{"host":"import","session_id":"hermes:hermes-engineering/references/native-model-selection-passthrough.md"}]} -->
# 模型策略归执行器统一实现，上层透传并保留配置来源与恢复身份

调整 pi-subagents 模型优先级、agentSettings、包内 agent 默认推理与隔离配置或合并模型配置时，保持文件和调用来源分层，用真实 Loader 与隔离测试验证，不向上层另加模型策略。

## When to Use
编排器需原样透传模型字段，或已授权统一执行器模型优先级、逐 Agent 设置、包内角色默认配置及配置文件。

## When Not to Use
未授权改变下层策略、实际用户配置或部署时不能扩大范围；不用于实现故障重试，不授权真实模型或业务请求。

## Preconditions
- 核对源码、实际加载目录、适用仓库规则和已有改动，区分源码完成与宿主生效。
- 读取 Agent 发现、配置来源、档位解析、菜单、profile、序列化与恢复逻辑；明确优先级和格式兼容授权。

## Procedure
1. 沿 Stage Agent→加载资产→runtime Agent→RPC launch 分离 Agent 文件 model 与冻结调用模型。上层原样透传 model/modelTier，不提升文件字段为调用覆盖，不另写选择 Prompt。
2. 在统一发现层落实调用 model > agentSettings.<name>.model > Agent 文件 model > 档位 > defaultModel/继承。逐 Agent model 对各来源统一生效；其它字段沿原归属，可信项目与用户层级保持。用 modelSource 保留设置/默认/档位来源，不能以字符串相等判定来源。
3. 审查包内角色时逐一核对职责、thinking、工具白名单、extensions、子代理专用扩展、项目规则和 Skills 继承、fresh/replace 及 acceptanceRole。默认推理按职责选择，不宣称为模型质量最优；显式模型 thinking 后缀可覆盖默认。固定注入 Skill 的角色可不继承全部 Skills，但要保留独立调用的正文读取路径。只改获授权的配置层，不顺便改个人模型映射。
4. 合并全局模型配置时，让读写、菜单与发现共同读取 config/pi-subagents.json；复用配置锁和原子写入，保存档位保留其它字段并检测并发档位变更。同步 config/policy 拆合与 profile 的 agentSettings 字段。按授权移除旧路径读取，不另建兼容或迁移入口。
5. profile 在同一配置更新中替换模型路由，保留业务 policy 与其它运行字段，不再进行第二文件档位停用。保留项目配置支持而不擅自创建实际项目配置。
6. 单 Agent 模型菜单只写设置，不修改 Agent Markdown；具体型号即 pin，即使等于现有值。清除设置后恢复文件模型，再按档位/默认/继承处理。删除不可达的文件模型写入分支。其它文件字段编辑应使用原始文件基线，不固化发现后的有效模型。
7. 同步 README、诊断显示、配置与消费方文档、业务 Skill、定向测试。检索旧配置字段/独立路径，区分 Pi 自身 models.json 和 provider catalog，避免误删无关能力。
8. 正式隔离测试覆盖发现、存储、profile、并发与算法；用真实 Pi SDK 原生菜单验证保存/清除和文件不变，私有临时 Workspace 用真实 Loader→discoverAgents→解析函数验证分层与冻结恢复。包内角色覆盖全部角色的默认值、实际发现结果、无配置继承及显式后缀反向覆盖。
9. 回读 diff 与工作区，报告源码、实际配置、宿主重载和 Provider 请求各自状态；不覆盖途中出现的并行修改。

## Pitfalls
- Agent 文件 model 不能提升为 launch.model；历史冻结调用模型仍最高优先。
- 解析后的 Agent 不可直接作为编辑基线；设置值恰好等于默认也仍是显式 pin。
- 修改配置路径后，临时验证程序中的整对象替换会删除同一主配置里的档位；需要按真实写入语义保留无关字段。
- 手动固定档位要求真实可用注册表；无注册表的隔离 Loader 检查只能证明字段传递，不能假造模型可用。
- 公开 /subagents 只接受 Agent 名；真实菜单测试应打开命令再选择 Change model。
- 离线原生菜单与配置解析不证明 Provider 或业务执行成功；配置合并不授权修改个人配置。
- SDK YAML 解析与子代理内部 frontmatter 解析可能返回不同类型；以真实解析结果断言布尔及空 extensions，再用 discoverAgents 验证最终配置。acceptanceRole 仅用于验收推断，不是权限或系统沙箱。

## Verification
1. 覆盖调用、设置、文件、手动/自动档位、默认、inherit、同值 pin、清除设置、其它字段编辑不固化以及用户/项目/runtime 来源。
2. 检查统一路径、保存其它字段不丢失、冲突拒绝、profile 保留角色策略和项目能力。
3. 按变更范围运行 agent/models/storage/config 定向测试及 check-sub-models-runtime；涉及 pi-expert 时运行 typecheck、contracts-workspace/adapter；相关仓库 diff --check。
4. 真实 Loader 验证 assets.agentModel/assets.model 分层、新任务不产生调用覆盖、冻结调用在设置变化后不变，以及执行器原生非法档位拒绝。
5. 仅调整包内角色时，验证所有角色真实发现、工具及继承边界、模型后缀覆盖；命令固定注入 Skill 的行为通过真实 SDK 验证，不需要触发真实业务写入。

## Evidence
- 2026-11-02：pi-subagents 的 agent/models/storage/config 36 项通过；真实 Pi 原生菜单 9 项通过，覆盖统一文件和自定义 Agent 文件字节不变，无模型请求。
- 2026-11-02：pi-expert 类型检查及 contracts-workspace/adapter 28 项通过；本次只同步其优先级说明，未加模型策略。
- 真实隔离联动 /tmp/pi-unified-model-config.9XNnQf/check.mjs 验证 Loader、设置优先级、热读与冻结调用；临时脚本不保证长期存在。实现依据为 pi-subagents 的 src/agents/agents.ts、src/models/settings.ts、src/extension/config-store.ts、src/profiles/profiles.ts 和 src/slash/subagents-admin.ts。
- pi-review 包内角色配置审查：test/agents.test.ts、test/commit.test.ts、test/diagnostics.test.ts 共 11 项定向用例最终通过，使用隔离 profile 与真实 SDK；覆盖五角色默认配置、显式后缀覆盖、提交 Skill 注入及锁保护，未运行付费模型或真实业务提交。
