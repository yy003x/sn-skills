<!-- sn-method {"schema_version":"MethodMetadata/v1","category":"investigation","topic":"git-reset-history-and-feature-retention","scope":"global","repo":null,"basis":[],"body_hash":"70b7f9b01f43ff4675223add4a977f787fec80963d04e20969efb7ab3a3e89d5","recorded_at":"2026-12-18T13:30:20Z","sources":[{"host":"import","session_id":"hermes:hermes-investigation/references/git-reset-history-and-feature-retention.md"},{"host":"import","session_id":"hermes:hermes-investigation/references/git-reset-impact.md"}]} -->
# 区分 Git reset 移出的提交与当前缺失的功能

用本地 reflog 还原每次 reset 前后的分支位置并检查提交可达性，回答“哪些旧提交仍不在目标分支”；再对照新旧实现按行为回答“哪些功能缺失、是否值得恢复”。两个问题分别取证。

## When to Use
用户询问 reset 覆盖了多少本地提交或改动、某项功能是否被回退或仍然缺失，或是否值得恢复旧提交/旧改动时。

## When Not to Use
只查询名称含 reset 的产品功能提交时，用提交日志检索即可。本方法不能盘点或找回从未提交的工作区改动，也不执行恢复。

## Preconditions
- 明确目标仓库和目标分支，记录作为比较基准的提交 SHA。
- 结论限于本地仍保留的 reflog 与可读取的提交对象；记录可见范围，缺失部分不计为零。

## Procedure
1. 先区分提交说明里的 reset 与 reflog 里的 reset 操作。在同一条未按关键词过滤的 reflog 中定位每次 reset：该条记录指向移动后的提交（new），相邻的上一状态给出移动前的提交（old）；确认所在分支，不要先过滤掉 checkout、merge 或 commit 记录再配对。
2. 对每次移动执行 `git rev-list <new>..<old>`（替换为实际 SHA），它只列出从旧端可达、从新端不可达、即当时从该引用移出的提交。范围为空也记为一次 reset 但不计移出提交；合并非空区间并按完整 SHA 去重。
3. 对每个候选用 `git merge-base --is-ancestor <候选> <目标SHA>` 复核，排除后来重新进入目标分支历史的原提交，再按改动内容区分功能、修复、文档与发布元数据。分开报告 reset 次数、仍不可达的原提交数，以及其中涉及功能或修复的提交数。
4. 需要恢复建议时，读取旧补丁，提取它改变的可观察行为和边界条件；用后续提交定位候选实现，再对照目标版本中的对应代码路径、调用点与测试断言/条件。允许多个旧提交由一个新提交承接。
5. 按行为区分已保留、部分保留、确认缺失和证据不足（待核实），只对仍有价值的缺口建议补回。

## Pitfalls
- reset 次数、移动当时退出历史的提交数、如今仍不可达的提交数及缺失功能数是不同口径，即使数字碰巧相同也不能互换。
- 旧 SHA 从目标分支不可达，不代表对象已删除，也不代表功能丢失；一个后续提交可以承接多个旧改动，一个旧提交也可以同时改变多项行为。
- 相似标题、重叠文件和 diff 统计只能帮助定位，不能证明行为等价；读到测试定义不等于测试已通过。
- reflog 已过期或对象不可读时，不宣称统计覆盖全部历史。
- 只读恢复评估不包含 reset、cherry-pick 或代码修改授权。

## Verification
1. 每个计入的旧提交都能追溯到至少一对 reset 前后位置，并有相对目标 SHA 的可达性判断（确认不是其祖先）；Git 命令报错不按“不可达”处理。
2. 每项恢复建议都指出旧行为、当前对应路径以及具体差异；只看过代码或断言就注明是静态核对，不能写成测试已通过。
3. 仅证实旧 SHA 缺失时，不建议整笔恢复；没有逐项核对行为时，只交付提交统计及候选实现，不给出功能丢失数。

## Evidence
- 两篇来源记录同一次本地调查：从 reflog 配对出 9 次 reset，其中 2 次的移出区间为空；另有一组 4 个被暂时移出的提交随后经快进合并重新进入历史。
- 与当时 HEAD 复核后得到 9 个仍不可达的原提交，其中 7 个涉及功能或修复，另 2 个分别是文档和发布元数据。
- 对照新旧提交的文件统计，发现后台任务（runner）终态持久化与任务面板控制原为两个提交，后续一个提交同时涉及这两组路径；这说明不能按旧提交数推算缺失功能数，该结果只定位了复核对象，未证明两项行为均完整保留。
