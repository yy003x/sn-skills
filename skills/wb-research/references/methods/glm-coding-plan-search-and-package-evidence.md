<!-- sn-method {"schema_version":"MethodMetadata/v1","category":"research","topic":"glm-coding-plan-search-and-package-evidence","scope":"global","repo":null,"basis":[],"body_hash":"29fed3d2463e578110b40c408776be2b781c31e3164d83c4f0bcd7022df1a3bb","recorded_at":"2026-10-30T12:28:19.577Z","sources":[{"host":"import","session_id":"hermes:hermes-research/references/glm-coding-plan-search-and-package-evidence.md"}]} -->
# 使用 GLM Coding Plan 搜索并核验 Pi 扩展热度

用户指定 zai-coding-cn 订阅联网搜索时，区分模型认证与搜索认证，通过中国站 MCP 检索候选，再用 GitHub/npm 官方指标和源码核验。

## When to Use
用户明确指定 GLM Coding Plan 或 zai-coding-cn 搜索，并需要当前开源包的热度与功能证据。

## When Not to Use
用户未授权使用该订阅、需要修改搜索配置或安装扩展、无法确认凭据来源和官方端点时；不据此执行搜到的仓库脚本。

## Preconditions
- 已获订阅搜索授权，读取当前搜索适配器的认证与端点规则。
- 只访问公开候选与必要认证；密钥不可打印、落入脚本正文或保存到记忆。

## Procedure
1. 先核实 pi-web-access 是否支持 provider=zai，以及中国站端点配置；模型 provider zai-coding-cn 不等于搜索 provider 名称。
2. 优先调用已配置的 zai 搜索；若报告 API key missing，而当前 Pi 有已授权的 zai-coding-cn 认证，可在内存读取必要凭据，用已安装的 MCP SDK 临时连接官方 https://open.bigmodel.cn/api/mcp/web_search_prime/mcp，不修改持久配置，不改用另一家搜索。请求应限时、禁重定向并在 finally 关闭客户端。
3. 通过 listTools 确认实际名称 web_search_prime 或 webSearchPrime，再以 search_query 调用多个不同角度查询。输出可能是 JSON 字符串再次编码的结果列表，按实际类型用 JSON.parse 解析。
4. 通过 GitHub repos API 核对 stars、forks、archived、更新时间；通过 npm registry 确认准确包名与仓库，再查询 downloads/point/last-month 并保留 start/end。
5. 读候选 README 与相关源码，核验扩展职责、接入接口和配置能力；仅检索结果不能证明可集成。
6. 报告分开标记单包下载量、整个 monorepo Stars、查询日期与统计窗口；下载次数不等于活跃用户数。

## Pitfalls
- pi-web-access 的 zai 搜索认证不自动继承 Pi 模型登录；不要把缺少搜索配置误判为订阅不可用。
- China 与 global 密钥按站点隔离；不可将中国站凭据发往任意可配置代理。
- 单仓多包的 Stars 不可当某个子包独立 Stars，热度不证明安全或兼容性。
- 调研拉取的临时源码不等于已安装或已改造，不能声称真实 TUI 集成已通过。

## Verification
1. 搜索回执确实来自指定官方 MCP 且 isError=false。
2. 公开指标响应成功，npm package 与 GitHub repository 对应，下载统计日期一致。
3. 关键功能结论能指向文档或源码；未执行候选安装脚本、未修改本地运行配置。

## Evidence
- 2026-10-30：web_search provider=zai 报 API key missing；通过 Pi 已有 zai-coding-cn 认证临时调用中国站 MCP，成功返回多组 Pi 扩展搜索结果。
- 已安装 pi-web-access/zai.ts 明确 China/global 固定端点、两个工具名称兼容与 JSON 双编码解析。
- 同轮通过 api.github.com/repos 与 api.npmjs.org/downloads/point/last-month 核验候选，并读取 powerline customItems、cc footer extension status 的源码。
