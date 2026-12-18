<!-- sn-method {"schema_version":"MethodMetadata/v1","category":"engineering","topic":"resource-identity-and-download-integrity","scope":"global","repo":null,"basis":[],"body_hash":"cf1c3a9ec0b1d2a3e805dddf656c224b5d7cf92b60a66b2fad1b7b971f350918","recorded_at":"2026-11-07T11:20:32.078Z","sources":[{"host":"import","session_id":"hermes:hermes-engineering/references/resource-identity-and-download-integrity.md"}]} -->
# 统一资源身份并分离解析成功与传输成功

归并Lark图片URL/token不一致和CLI成功但空文件两类相关教训；记录完整方法，不写死历史下载端点或当前已修复状态。

## When to Use
连接器同时接受资源token及官方文件URL，或素材下载成功回执与实际文件不一致。

## When Not to Use
不允许任意外链抓取，不绕过导出权限，不修改vendor或业务原文来迎合解析器。

## Preconditions
- 核对当前共享下载owner、受信域名/路径合同、CLI版本和实际加载来源；真实资源下载须获授权。

## Procedure
1. 在共享连接器统一解析纯token与受信官方URL，标准URL解析后取得唯一资源身份；拒绝外部及歧义表示。
2. 下载、去重编号、正文视图替换和manifest校验共用该身份，不只修下载入口。
3. 区分本地解析拒绝、实际请求、成功回执和有效文件；先核对真实字节数、回执大小与图片解码。
4. 对成功但空文件保留原回执和版本证据，不直接归因无图、无权限或CLI内部缺陷。
5. 确需替代传输时仍走当前官方受控入口并保留权限、完整性、原图及等比预览；不照抄历史绕行命令。
6. 分别验证单资源下载、完整文档包和恢复复用，报告各自范围。

## Pitfalls
- 完整URL不是纯token。
- ok:true或size_bytes字段不能替代实际文件。
- 历史同资源替代路径成功不证明所有版本或资源均适用。

## Verification
1. 本地规范化正反例与真实文件完整性检查；线上下载、权限和恢复验证仅由后续获授权任务执行。

## Evidence
- 现用lark-documents覆盖读取与资源层级，scripted-source-preparation覆盖公开预检，但未保留跨下载/去重/视图/包校验的统一身份和成功空文件方法。历史lark-ability有多个源码根，未确定统一项目身份，因此建议先保留不绑定特定旧根的通用方法。
- 历史多次真实下载记录归并；不声称当前外部实现或线上链路已重新验证。
