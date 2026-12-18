<!-- sn-method {"schema_version":"MethodMetadata/v1","category":"engineering","topic":"scope-aware-publication-guards","scope":"global","repo":null,"basis":[],"body_hash":"6938c4f929752eb48aa4725bf5905b503ae0d67b3af17170cf641352caa9464c","recorded_at":"2026-11-15T17:10:09.256Z","sources":[{"host":"import","session_id":"hermes:hermes-engineering/references/scope-aware-publication-guards.md"}]} -->
# 精简发布门禁：按目标范围和分步证据恢复

发布被固定标题格式、无关兄弟节点缺字段或一次恢复预算阻断时，区分目标发现与固定目标、候选相关性与完整性、恢复次数与真实写入状态；保留失败和未知写入保护。

## When to Use
已授权精简外部发布库的误拦截路径，且可查看目标准备、选址、持久回执及实际消费者。

## When Not to Use
只读分析不自动授权修改；不用于放宽权限、忽略真实失败、删除分块语义或图源保护、不自动重放真实业务。

## Preconditions
- 修改前检查仓库脏改和使用同一共享克隆的活动进程；有并发消费者时暂停或取得明确风险授权，不自动停止业务。
- 读取发布 Skill、准备/选址/恢复实现、调用者与既有测试；确认版本字段及成功回执契约。

## Procedure
1. 固定目标由节点身份定位，保留原标题；版本格式只约束需要版本选择或创建的路径。没有可解析版本返回 null，不编造 V1；固定计划仍要求已有节点与同一标题，不能借此新建/改名。
2. 分页完整性仍为全局要求。用绑定、排除、类型、标题及名称范围证明节点无关后，才豁免其它元数据要求；相关性未知、候选身份缺失/重复、父节点冲突继续阻断。候选补查与最终选择共用同一筛选逻辑。
3. 删除外层尝试次数和内层 Journal 重开次数上限，保留连续历史计数。恢复仍使用原身份、输入、目标、分块计划和精确材料；成功前缀直接复用，已保存成功响应只补确认，仅未开始步骤可继续。
4. 失败、部分成功、目标冲突、started/operation 无成功响应仍拒绝，不自动重试、不重放未知写入；完整已完成结果直接返回。
5. 同步现行契约、Skill、维护规则和版本声明；采用纯函数及持久回执测试，不 mock Client 或伪装远端成功。

## Pitfalls
- 缺字段不等于无候选；跳过未知相关节点可能错误创建重复文档。
- 移除恢复次数上限不等于授予步骤重发权限，也不应自动迁移旧版未完成回执。
- 固定标题中的版本是描述性信息，不能因调用者传入不同前缀而丢失实际可解析版本。
- macOS 系统临时目录可能通过 /var 符号链接；本地回执测试使用私有临时目录的 resolve 路径，不修改产品路径保护来迁就测试。

## Verification
1. 验证普通标题及现有版本标题的固定 prepare 保留原值，不产生创建/改名；父节点版本模式继续遵循原规则。
2. 验证无关缺字段节点不阻断，未知相关节点/不完整分页/候选冲突仍失败；显式绑定、排除和名称筛选一致。
3. 使用真实本地 Publisher 入口消费 v4 回执：在多次中断历史后仅确认已保存成功响应；operation 数不增加。重复恢复未知/失败/partial/错目标必须继续失败，输入漂移和材料缺失仍阻断。
4. 只跑受影响离线测试、必要原生 CLI dry-run 与 Skill 校验；不把离线结果或过去远端成功当本轮真实发布验证。

## Evidence
- lark-ability 0.10.2 本地改造涉及 lib/lark_ability/{preparation,titles,documents,publication,publishing,journal}.py 与发布契约。
- 相关测试总计 89 个不同用例通过，含 test_preparation、test_publication_titles、test_publishing、test_publication_recovery、test_receipt_publication、test_serial_publication 和 NativeContractTests；quick_validate.py 与 git diff --check 通过。
- 本轮未新增远端发布。实现仓不属于当前 test-prd-split 绑定仓，不能将外部文件冒充当前项目 basisFiles；方法保持 unverified，复用须核对现行实现。
