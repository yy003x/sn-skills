<!-- sn-method {"schema_version":"MethodMetadata/v1","category":"engineering","topic":"local-process-identity-hostname","scope":"global","repo":null,"basis":[],"body_hash":"27e2cf66f60d320d14d740d3f6d24b9c4500f1abfd7fbcbdd06cc68de6258428","recorded_at":"2026-11-16T03:15:07.720Z","sources":[{"host":"import","session_id":"hermes:hermes-engineering/references/local-process-identity-hostname.md"}]} -->
# 本机进程身份不依赖可变主机名

manager/Writer 因 hostname 变化误报身份不明时，统一 boot/PID/start 比较，保留历史诊断字段、控制令牌与退出证明；区分运行仓修改和常驻进程更新。

## When to Use
已证明本机进程记录与当前身份只在 hostname 上不一致，且用户授权修改本机进程身份规则。

## When Not to Use
分布式或跨机器共享锁；无法证明记录属于本机环境；未经授权修改服务、锁文件或任务历史。

## Preconditions
- 核实实际加载仓、干净程度和修改授权；运行仓与开发仓版本可能不同，不直接整仓同步。
- 明确本机记录不能复制到其它机器用来接管；保留 boot UUID、PID、start、token/session、进程组及退出证明。

## Procedure
1. 先用只读证据比对记录身份与 OS 身份，分清模型故障、进程身份准入与任务恢复三个问题。
2. 在既有核心契约位置提供统一身份比较，仅比较 boot/PID/start；host 字段仍保存供诊断，解析及历史记录不迁移。
3. 定位所有身份入口：manager、Writer、宿主启动/控制、来源占用、Worker 健康、后代归属、进程组及发信号、repair。去除 hostname 条件和包含 host 的整对象身份深比较；非身份的不可变证据/快照一致性检查不能盲目删除。
4. 退出仍需同来源稳定 boot UUID 的重启证据或本机 ESRCH；不以启动时间不同就判旧 PID 已退出，不凭裸 PGID 归属后代。
5. 通过正式生成入口更新契约派生清单并同步本机适用边界文档。
6. 以临时目录真实文件和 OS 子进程覆盖 hostname 漂移的判活/停止、历史记录零重写，以及 token/session/boot/PID/start 不匹配拒绝；执行定向类型、协议与测试验证。
7. 交付说明只修改源码不等于更新已加载常驻进程；服务重启、任务继续、历史记录变更和提交均需各自授权。

## Pitfalls
- 不能为了移除 host 判断而降低身份到只有 PID，也不能将缺失身份视为相同。
- 整对象比较可能维护不可变记录而非判定 OS 进程，应按语义区分。
- 已有常驻 manager 可能继续使用旧规则；不要通过编辑 manager.json 或删除锁伪造生效。

## Verification
1. hostname 单独变化仍匹配；boot/PID/start 任意变化不匹配。
2. 真实子进程可在记录旧 hostname 的情况下被观测并安全停止；相同 PID 不同 start 仍不能发信号。
3. 锁的 token/session 保护、未知退出、组成员及历史数据保护回归通过。

## Evidence
- 2026-11-16 在 ~/mycode/pi-expert-runtime 实施；contracts/task-lock.ts 统一比较，src/store 与 src/runtime/commands 消费。
- npm run typecheck、npm run verify:protocol、64 项 contracts-control/store-state/store-regression、35 项 native-process/task-manager/task-source-admission 均通过；git diff --check 通过。
- 方法存储时当前绑定项目为 test-prd-split，未将另一个运行仓的文件作为本项目依据；复用前需重读目标仓现状。
