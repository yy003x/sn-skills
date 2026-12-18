<!-- sn-method {"schema_version":"MethodMetadata/v1","category":"investigation","topic":"lark-title-readback-reference-type-diagnosis","scope":"global","repo":null,"basis":[],"body_hash":"7e2ccf37ecd66f0974e8cf9337d4848583bd5f5b179bc5b329dd5fd5cb876d1a","recorded_at":"2026-10-31T05:07:36.938Z","sources":[{"host":"import","session_id":"hermes:hermes-investigation/references/lark-title-readback-reference-type-diagnosis.md"}]} -->
# 只读区分 Lark 标题回读失败中的 Wiki 节点与 Docx 对象混用

发布报 document title readback missing、正文可读但标题为空时，核对真实 --doc、node_token/obj_token 映射与标题 fallback 类型，并用同身份三组 inspect 只读对照确认，不误判版本升级或权限失败。

## When to Use
Lark 发布在写前标题回读失败，尤其正文 fetch 成功、Wiki node 查询有标题但发布报 missing。

## When Not to Use
明确权限拒绝、正文变更冲突、写后标题不匹配或 Mermaid 降级；不据本方法自动恢复或发布。

## Preconditions
- 已有失败 invocation/stderr 与目标节点映射，拥有该对象只读诊断授权。
- 完整读取当前安装的管理和发布 Skill，使用其公开只读入口，不假定安装位置或实现未变。

## Procedure
1. 从实际 invocation 提取 --doc、CLI 来源、身份及 profile，不以计划替代实际参数。
2. 读取节点映射，区分 Wiki node_token 与 Docx obj_token；检查 Publisher._title 和 Documents.inspect 当前实现是否将裸 token 固定为 docx。
3. 沿 serial snapshot/overwrite 调用顺序确认错误在写前还是写后，不把缺回执单独视为无写入。
4. 同身份和来源分别 inspect node_token/type=docx、obj_token/type=docx、node_token/type=wiki，只查询元数据；禁止为复现错误重跑 overwrite。
5. 对比 title 与解析后的 token；仅错误类型返回空标题、另外两组有同一标题时，可确认标识类型错配。
6. 结论说明版本规则、输入标识及工具处理边界，保留远端是否已变更与未来发布是否可成功的区分。

## Pitfalls
- 正文可读不代表同一裸 token 可直接用于 Drive 元数据查询。
- inspect 的 ok=true 不保证 title 非空，必须检查业务字段。
- 不能用删除 baseline/expected-title 绕过身份和人工修改保护。
- 当前只读复现证明类型错配，不证明已经成功升级版本；业务失败通知另行归因。

## Verification
1. 真实失败 argv 与节点映射能确认参数属于 node_token 还是 obj_token。
2. 三组公开 inspect 查询保持身份与 CLI 来源相同，结果只在类型/标识变化后恢复标题。
3. 源码路径和运行日志共同证明标题失败发生于写入前，未执行发布或恢复。

## Evidence
- PRD Split 的一次实际失败中，overwrite 传入 Wiki node_token；外部 publication.py:145 对裸 token 使用 resource_type=docx，:148 因空标题抛错。
- 对同一目标进行真实只读对照：node_token/type=docx 得到 ok=true/title为空，obj_token/type=docx 与 node_token/type=wiki 均得到原 V2 标题及正确 Docx token。
- serial_publication.py snapshot 在 Journal 和首次正文更新前读取标题；失败原始 stderr 为 document title readback missing。外部包依据不属于当前项目，复用时必须重读核对。
