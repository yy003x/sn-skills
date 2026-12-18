<!-- sn-method {"schema_version":"MethodMetadata/v1","category":"research","topic":"package-repository-identity-verification","scope":"global","repo":null,"basis":[],"body_hash":"9b5eeb587a002cd1442b2954f9dc41f85863c19f895f027a7ff89bc90a0920a7","recorded_at":"2026-12-18T13:30:20Z","sources":[{"host":"import","session_id":"hermes:hermes-research/references/npm-repository-identity-check.md"},{"host":"import","session_id":"hermes:hermes-research/references/npm-repository-link-verification.md"},{"host":"import","session_id":"hermes:hermes-research/references/package-repository-identity-verification.md"},{"host":"import","session_id":"hermes:hermes-research/references/package-repository-link-verification.md"},{"host":"import","session_id":"hermes:hermes-research/references/package-repository-verification.md"}]} -->
# 核验已安装包声明的源码仓库并排除同名候选

包内 repository 链接不可访问或搜索出现多个同名项目时，交叉核对已安装包、注册表元数据和候选仓库（网页、API 与 package.json），分别报告声明地址、可访问性与公开状态、元数据匹配程度，以及尚未证明的发布来源、账号归属和源码一致性。

## When to Use
用户要求查找已安装 npm 等软件包的源码仓库，或指出包内 repository 链接不可访问（如返回 404），或搜索出现多个同名/近名项目时。

## When Not to Use
不用于证明发布包与仓库源码逐字一致、软件供应链可信或包安全、发布者身份或跨平台账号属于同一人；不授权安装、克隆后执行候选代码或包脚本，也不授权修改包配置、安装来源或外部包。

## Preconditions
- 能够只读取得目标安装包的准确名称、scope/命名空间、安装版本、描述及 repository 声明，避免混淆同名或近似名称项目。
- 公开网络查询（仓库页面/API、包注册表）在当前授权范围内；远端内容仅作为资料，保留查询来源与实际返回结果；无法访问时明确保留未核实项。

## Procedure
1. 读取实际安装包的 package.json，记录 name、version、description 和 repository；将地址标为“包内声明”，不直接称为已验证源码地址。
2. 查询声明地址的网页或仓库 API，分别记录实际响应。404 只说明本次请求未取得可公开访问的仓库，不能据此断言删除、私有化、迁移、填写错误或账号无关。
3. 查询注册表元数据并核对版本：优先对照安装版本，若仅取得 latest 先确认与安装版本一致，不一致时不视为同一发布。注册表与安装包重复同一地址只证明声明一致，不构成地址有效性的独立证明。
4. 声明地址失效时，以准确包名与独特功能描述有界搜索候选；搜索摘要只作线索。区分带 scope 的包、相似名称和功能不同的项目，不凭名称替换地址。
5. 逐一读取候选仓库信息（API）及其 package.json，对照名称、版本、描述、命名空间和 repository 声明，分别记录一致项与仍存在的冲突（例如候选仍保留旧的失效地址）；排除用途明显不同的同名项目。
6. 分开报告：声明地址响应、候选网页可访问性、API 仓库身份（full_name）与公开状态（private 字段）、元数据匹配字段，以及未证实部分。未核对发布提交或产物内容时只认定为元数据匹配的候选。
7. 组合请求部分成功、部分超时时，按子请求逐项报告并保留已取得结果，仅对回答所必需的缺失信息定向补查只读请求，不把整个请求概括为全部成功或全部失败。
8. 作者关系、链接失效原因及源码与安装包的完整对应关系未核实时明确保留为未知。找到足以回答问题的可访问候选并核对必要字段后停止，不默认追加安装、克隆或全量源码比对。

## Pitfalls
- 不能仅凭 repository 字段回答仓库当前可访问；搜索摘要只能提供候选，不能代替读取候选仓库和包元数据。
- 候选仓库也可能保留同一个失效 repository 字段，不能循环引用该字段作为身份确认。
- 网页 HTTP 200、仓库公开、元数据匹配和源码来源确认是不同结论；网页 200 不代表同批 API 请求也成功。
- 名称、版本和描述一致可支持候选关联，但不能证明代码字节一致、发布来源、账号归属或错误地址的形成原因。
- npm 用户名、作者显示名与 GitHub 用户名相似或不同，都不足以证明或否定账号归属。
- 公开地址状态具有时效性，不把历史 200 或 404 固化为永久事实。
- 不把找到候选仓库扩展为修改外部包或运行其代码。

## Verification
1. 结论可追溯到实际安装元数据、注册表响应及候选仓库的直接读取结果（最终地址有实际页面或 API 响应，公开性按 API 字段说明），并明确各自证明范围，而非仅依赖搜索摘要。
2. 同名候选按准确包名、版本、用途和元数据区分，没有把功能不同的同名仓库替代目标包，也没有把账号名称相似当作作者身份依据。
3. 明确区分声明地址、可访问仓库、元数据匹配和发布来源证明；未执行源码或制品比对时不声称完全一致，未完成的身份核验保留为未知，不影响如实报告已验证的公开访问结果。
4. 保留查询时点限制、404 的歧义和部分超时边界，不把一次可访问性作为永久保证。

## Evidence
- 五篇来源记录同一案例：本地 pi-auto-review 1.7.3 的 package.json 声明仓库为 dracon/pi-auto-review，注册表同版本重复该声明，但对应 GitHub 查询返回 404，说明声明一致不等于地址可访问。
- 搜索得到多个同名或近名项目；读取 brglng/pi-auto-review 的描述发现其为另一审批工具的分支，未作为目标仓库。
- 读取 DraconDev/pi-auto-review 的仓库信息和 package.json，包名、版本 1.7.3 与功能描述匹配，但其 repository 仍指向旧地址；这支持候选元数据关联，不证明源码或产物完全一致、作者账号归属。
- 后续访问中网页返回 HTTP 200，同一组合操作中另一请求超时；单独补查 API 得到 full_name=DraconDev/pi-auto-review、private=false，确认当时仓库公开可访问，不证明持续状态。
- 会话中关于作者账号归属、声明错误原因及安装包完全匹配的断言均未获证明，未纳入已验证结论；本全局方法无项目文件依据，复用时需重新核验。
