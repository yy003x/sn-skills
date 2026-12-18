<!-- sn-method {"schema_version":"MethodMetadata/v1","category":"engineering","topic":"pi-current-call-ui-cancellation","scope":"global","repo":null,"basis":[],"body_hash":"c203b4bde6c2b1da8acaac214013dd108d5891b44b63871e275b694a9d3a51ec","recorded_at":"2026-11-09T14:25:01.252Z","sources":[{"host":"import","session_id":"hermes:hermes-engineering/references/pi-current-call-ui-cancellation.md"}]} -->
# Pi 当前交互取消、会话切换与终态事件

交互流程仅在当前工具调用内处理、移除问题存储，或会话切换时报 This extension ctx is stale、旧窗口迟到答复和事件计数异常时，核对运行时失效与订阅生命周期。

## When to Use
Pi 扩展中的选择→确认→执行→再次选择需要在当前调用闭合，且取消、超时、会话切换/结束不得留下问题或批准。

## When Not to Use
不用于删除正常会话历史或Runner证据，不将此方法当作自动恢复/跨任务复用批准的授权。

## Preconditions
- 读取当前宿主 ExtensionAPI 和 runtime invalidate 实现，确认 pi.on 的退订返回值、UI signal 支持及旧 API 失效时机；不依赖旧版经验。
- 核对用户对当前调用与持久待办的决定，区分授权状态和执行证据。

## Procedure
1. 将临时问题及补证保持在单次调用局部变量；移除专用存储、管理命令、回接参数和相应打包入口，不清理私人历史。
2. 合并工具取消、总预算与 session_shutdown/session_before_switch/session_before_fork/session_before_tree 的AbortSignal；finally清理计时器与监听。
3. 内部多轮展示抑制中间回答事件，实验入口不能广播为候选批准；仅最终选择返回原调用方。
4. 最终取消交付一次既有取消事件。会话切换事件需在旧上下文仍有效的生命周期回调内交付，再abort；不要等旧窗口异步返回后调用旧 pi.events。用调用局部标记去重。
5. RPC测试使用真实宿主和原生对话框，覆盖取消、超时、风险确认、真实失败补证、会话切换、迟到答复和shutdown；无模型授权时使用真实准入失败，不伪造Runner。
6. 会话替换后旧event bus订阅会被解绑，事件计数只能覆盖该订阅生命周期；新会话用withSession提供的新上下文。

## Pitfalls
- triggerTurn:false 不代表没有上下文写入；临时UI流程不得借sendMessage保存待办。
- 返回取消不证明Runner子进程已经完全退出；保留终止/产物采集证据，不自动重放。
- 旧API失效后的emit会抛stale异常；原会话订阅也不能用于断言新会话事件数量。

## Verification
1. 实际RPC核对每次取消仅一个终态事件、实验入口无answered事件、原问题未生成独立状态目录。
2. 验证旧窗口迟到回答不批准新会话，普通问题选项对应保持不变。
3. 定向检查打包清单和跨包schema无存储/回接残余，不用旧测试结果覆盖新修改。

## Evidence
- 2026-11-09 pi-ask-user实际离线RPC experiment-flow检查通过：普通答复、取消/abort/timeout、风险确认、脏基线真实失败补证、会话切换/shutdown及迟到答复拒收；未派发模型/实验业务、未生成问题目录。
- 实际排查验证：切换后旧pi.events.emit触发stale错误；提前在生命周期事件中报告并去重解决。宿主loader createExtensionRuntime.invalidate会解绑eventBusUnsubscribers，因此旧会话计数不能包含新会话shutdown。
- 代码依据在本次兄弟仓pi-ask-user的experiment-flow.ts和test/smoke/experiment-flow.mjs，非当前项目basisFiles；全局方法无绑定文件，复用前按当前SDK核验。
