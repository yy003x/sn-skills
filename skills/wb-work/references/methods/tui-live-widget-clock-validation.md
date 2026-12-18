<!-- sn-method {"schema_version":"MethodMetadata/v1","category":"engineering","topic":"tui-live-widget-clock-validation","scope":"global","repo":null,"basis":[],"body_hash":"28510b7e3bd085d0d6b8c4bc252fa1268ea3a2b13d1215afd0dd2d541b05628a","recorded_at":"2026-10-30T06:20:28.968Z","sources":[{"host":"import","session_id":"hermes:hermes-engineering/references/tui-live-widget-clock-validation.md"}]} -->
# 修复并验证 Pi 状态面板的独立动画与实时计时

状态面板的旋转图标或耗时只随子任务事件跳变时，分离展示时钟与业务快照，并用真实 Pi TUI、真实计时器验证刷新和释放。

## When to Use
已授权修复 Pi widget 在等待模型、没有新工具事件时冻结的图标与耗时；现有诊断已经定位到快照渲染。

## When Not to Use
任务实际停止、网络故障或心跳失联的诊断；不把动画当作任务活跃证明，不自动重跑任务或重载用户会话。

## Preconditions
- 核对当前 SDK 的 setWidget、requestRender 与组件 dispose 契约，并检查目标仓库既有修改。
- 测试使用真实 SDK/TUI；隔离 HOME/TMPDIR 和凭据，不依赖真实模型调用。

## Procedure
1. 追踪显示行对应的 widget 工厂、图标选择、耗时来源和更新事件，区分业务状态变化与重绘请求。
2. 将展示帧绑定独立时钟，由可见运行中组件的单一定时器调用注入的 tui.requestRender；保留组件实例与布局位置。
3. 总耗时从当前时刻减开始时间计算；子任务优先使用自身开始时间，无该字段时在已记录耗时上追加快照后的时间。终态保持已记录值。
4. 不为推进 UI 改写 updatedAt、lastActivityAt、进度快照或持久任务状态；动画不作为心跳。
5. 更新时同步定时器是否需要存在，完成、暂停、清空、隐藏、重载和组件 dispose 时幂等清理，计时器 unref。
6. 定向单测以同一输入快照经过真实时间后比较图标与时间，并断言输入不变、已完成子任务耗时不变。
7. 真实 InteractiveMode 中通过正式展示事件建立 widget，验证没有后续事件仍重绘、折叠展开均更新、重复更新只保留一个计时器，以及停止、隐藏、清空、重载后的释放。

## Pitfalls
- 仅每秒调用 requestRender 不够：图标和耗时若仍只读快照字段，重绘也不会改变内容。
- 终端高度不足会触发精简布局并隐藏子任务行；验证子行前设置测试终端尺寸，不把布局裁剪误判成渲染失败。
- formatDuration 可能输出小数秒或分钟，断言须使用实际格式，不能把 4.0s 的末尾 0 当作秒数。
- 读取错误或状态未知不能通过持续动画伪装为可靠业务活动；当前已加载进程不会自动采用磁盘新源码。

## Verification
1. 无新业务更新时，真实 TUI 的重绘时间推进；总行和运行中子行的图标均变化。
2. 运行中总耗时、子任务耗时和当前工具耗时推进，终态耗时固定，输入快照深度相等。
3. 通过真实 async_hooks 观察定时器，无重复计时器，终态、隐藏、清空和重载后释放。
4. 定向渲染测试与真实宿主检查通过，并回读 git diff --check。

## Evidence
- 在本地 pi-subagents 的 src/tui/render.ts 修复展示时钟和组件定时器；test/render.test.ts 的 4 项定向测试通过。
- node test/run-tests.mjs --runtime check-subagent-view-runtime.ts 的 5 项真实宿主检查通过，包含包加载、视图先于核心、仅核心、仅视图和禁用面板；未调用真实模型。
- 此方法为跨项目验证方法，不将相邻 pi-subagents 仓库文件错误绑定到当前 pi-review 项目。
