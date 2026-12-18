<!-- sn-method {"schema_version":"MethodMetadata/v1","category":"investigation","topic":"jiti-ajv-json-root-default","scope":"global","repo":null,"basis":[],"body_hash":"38a5bd77e3738f9d25a23a2d528004a8e358ed56ae359f4ad9fdcb7b162804a3","recorded_at":"2026-11-13T12:53:54.819Z","sources":[{"host":"import","session_id":"hermes:hermes-investigation/references/jiti-ajv-json-root-default.md"}]} -->
# 定位 Jiti JSON 导入触发 Ajv 根 default 错误

Pi Worker 扩展加载报 strict mode: default is ignored in the schema root 时，区分业务失败与启动失败，核对 JSON 模块互操作属性并交接保留严格校验的修复。

## When to Use
扩展初始化时报 Ajv schema root default，尤其原生 Node 与 Pi/Jiti 行为不同，或刚把 JSON.parse 改为静态 JSON import。

## When Not to Use
模型执行后的业务失败；未核实加载器就将所有 default 错误归因于 Jiti。本方法不授权修改、测试、重跑或部署。

## Preconditions
- 可读取指定 Attempt、提供方 terminal、实际扩展路径及本机加载器实现；实施修复和验证须另有授权。

## Procedure
1. 读取指定 Attempt 的时间、terminalOutcome、metrics，定位原 terminal；以 delivery=not-started 等持久证据判断未投递，不能仅凭缺文件判断。
2. 核对 consumerWorker.extension/extensions 和 Request execution.extensions，确认底座与 Workspace 的责任边界。
3. 追踪静态导入至 Ajv strict/useDefaults 和 schema 编译点；当前 diff、mtime 仅支持时序推断，不代替历史快照。
4. 核对实际 Pi loader 和 Jiti JSON 分支。已观察 Jiti 给无 default 的 JSON 对象附加非枚举 default 指回自身；Ajv 直接读取 schema.default，因此报根默认值错误。
5. 检查原始 schema 根是否声明 default，区分兼容属性与真实定义；工具检查未完成和终态 Skill 证明缺失分别作为次生诊断解释。
6. 向实施方交接最小修复：保留静态导入与纯校验，在 Ajv.addSchema 前用对象展开浅复制 Schema 根，仅携带可枚举声明字段，不修改导入对象或删除合法默认值。
7. 获授权后通过实际 Pi DefaultResourceLoader 加载正式 Worker，断言无扩展错误且固定工具已注册；该回归无需创建 Session 或调用模型。再选择已有默认值、非法字段拒绝测试与类型检查；项目有契约清单时使用正式生成/校验入口。
8. 分别报告启动回归、业务验收和既有无关失败；不将源码修复当原任务恢复，不自动重跑。

## Pitfalls
- 不关闭 Ajv strict/useDefaults、不删除 Schema 合法默认值，不以恢复 IO 读取破坏纯契约边界。
- 非枚举 default 通常不出现在 JSON 序列化结果，不能以原文件无 default 排除加载器注入。
- 原生 Node import 不能代替 Pi/Jiti 扩展加载验证；静态导入对象可能被共享，避免原地 delete。

## Verification
1. 诊断由未投递证据、扩展绑定、Ajv 触发条件及安装加载器行为相互印证。
2. 修复验收以真实加载器无错误、固定工具注册成功及嵌套默认值/非法字段拒绝保留为准，不声称模型或业务完成。

## Evidence
- 2026-11-13 pi-expert-runtime 的 ptd-author 真实失败：terminal delivery=not-started、turns=0，绑定底座 subagents-extension.ts；本机 Jiti .json 分支附加非枚举 self default，Ajv checkNoDefault 直接读取该值。
- 授权修复在 contracts/validator.ts 使用 ajv.addSchema({...schema})，补充 tests/subagents-worker.test.mjs 的真实 Pi 加载器回归；类型/协议校验通过，Subagents 集成 9 通过、3 跨包未启用。Workspace 默认值与拒绝用例通过；状态枚举用例既有 starting 断言不一致未修改。
