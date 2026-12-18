<!-- sn-method {"schema_version":"MethodMetadata/v1","category":"engineering","topic":"local-ipv4-service-urls","scope":"global","repo":null,"basis":[],"body_hash":"3911b406829359a1d29ad8a6cda766e1587edc4698d974db4e2543689a10421c","recorded_at":"2026-11-07T11:20:32.075Z","sources":[{"host":"import","session_id":"hermes:hermes-engineering/references/local-ipv4-service-urls.md"}]} -->
# 展示本机IPv4服务地址并分离首选地址策略

使用Node标准库发现全部非回环IPv4、结合真实端口展示候选URL；首选有线/Wi-Fi仅在明确需要的入口使用。

## When to Use
已授权在Node服务status、概览或示例中展示本机IPv4调用地址。

## When Not to Use
不用于扩大监听、网络配置、关闭鉴权、远端探测或证明路由可达。

## Preconditions
- 确认监听协议/地址、实际端口、status分支及当前最低运行时；保持既有健康与身份检查。

## Procedure
1. 通过node:os networkInterfaces收集全部非回环IPv4，去重排序，不按RFC1918或虚拟网卡猜测排除。
2. 逻辑放可导入且可独立运行的模块；导入不输出，入口判定兼容项目最低运行时。
3. 集中组合地址和实际端口，覆盖各status分支；无地址明确提示。
4. 若明确要求有线优先、Wi-Fi其次，用系统介质信息匹配网卡，不按en0或IP前缀猜测；首选策略不改变status全部地址展示。
5. 同步实际打包与测试复制清单，不固化动态IP。
6. 只运行与改动有关的现有检查；真实服务与网卡查询按必要性及授权选择，不因此重启用户服务。

## Pitfalls
- 0.0.0.0不是供远端调用的主机IP；IPv4监听不能宣称IPv6可用。
- internal=false不等于物理网卡；无匹配介质和系统查询失败是不同情况。
- 候选URL不证明防火墙、路由或业务依赖可用。

## Verification
1. 实现时将发现结果与真实网卡快照比较，确认去重及端口来源。
2. 模块分发或入口变化才核对相应包资源与定向测试。
3. 知识归并不执行服务测试，不无条件增加写后回读。

## Evidence
- 旧show-local-ipv4-service-urls/SKILL.md:9-32。
- 本轮本地实现观察：全部地址枚举、系统介质首选和status/API分离；这些是示例证据，不是全局项目basis。
