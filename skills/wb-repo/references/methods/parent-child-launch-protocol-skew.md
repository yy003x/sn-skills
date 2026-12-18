<!-- sn-method {"schema_version":"MethodMetadata/v1","category":"investigation","topic":"parent-child-launch-protocol-skew","scope":"global","repo":null,"basis":[],"body_hash":"dddef30da44446bfc1756acfc490ae803b01d15be4dd9bddee067fd70afc64ae","recorded_at":"2026-11-13T13:05:40.864Z","sources":[{"host":"import","session_id":"hermes:hermes-investigation/references/parent-child-launch-protocol-skew.md"}]} -->
# 父子进程启动协议混版的只读诊断

源码更新后任务停留 starting、执行状态无法确认或 Task launch was not authorized 时，核对旧常驻父进程与新子进程的启动握手是否兼容。

## When to Use
任务尚未进入业务步骤，子进程在启动许可或身份登记时退出，且运行器源码近期修改。

## When Not to Use
已有明确业务步骤错误、模型请求失败或权限服务拒绝时不直接套用；不自动重启服务、重派任务或修改控制记录。

## Preconditions
- 获准只读调查指定任务及其实际运行器；能定位私有进程日志、登记记录与实际加载路径。

## Procedure
1. 从错误标题定位错误码，再读指定任务日志、宿主登记与任务投影，区分业务执行失败和启动前失败；避免输出 token。
2. 沿父启动器与子入口核对 stdio、许可消息、身份持久化顺序及拒绝条件，比较工作树改动前后协议。
3. 只读核对相关常驻服务启动时间和源码修改时间；结合缺失的新协议字段判断是否旧父进程启动新磁盘代码。
4. 串联首个错误、子进程退出、身份缺失、上层超时或无法确认的证据；时间先后只作支持，不单独证明内存版本。
5. 交付责任层及可信度，区分重启加载新代码与既有卡住任务收尾；恢复需另外授权。

## Pitfalls
- 启动许可是内部父子协议，不等于用户权限、飞书授权或模型认证。
- 源码已更新不代表常驻进程重新加载；新启动子进程可能读取最新磁盘代码。
- identity=null 不能直接证明任意运行器无副作用；必须结合退出位置及业务步骤记录。

## Verification
1. 日志拒绝条件与父子协议差异吻合，并有启动登记字段或时序佐证。
2. 确认受影响任务步骤尚未派发；不为复现而再 start，不修改历史 task/state。

## Evidence
- 2026-11-13 只读案例：指定 Task 子日志在 task-host.ts:24 报 Task launch was not authorized；登记 identity=null 且无 launchOwner，全部步骤 pending。当前子入口要求 stdin 许可，旧父启动器 stdio=ignore，新父启动器改为 pipe 并登记身份。相关 HTTP 服务启动于20:13，文件于20:32修改，任务于21:03启动；支持父旧子新混版判断，未执行恢复。
