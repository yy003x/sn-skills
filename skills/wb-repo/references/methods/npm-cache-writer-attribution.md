<!-- sn-method {"schema_version":"MethodMetadata/v1","category":"investigation","topic":"npm-cache-writer-attribution","scope":"global","repo":null,"basis":[],"body_hash":"25d864adc48e462b02ffedb53c6a3d68971efa2e4212ef4f1d042990a33301a7","recorded_at":"2026-10-30T08:26:10.816Z","sources":[{"host":"import","session_id":"hermes:hermes-investigation/references/npm-cache-writer-attribution.md"}]} -->
# 只读定位 npm 双缓存目录与写入来源

排查 ~/.npm 与 XDG 缓存同时增长，通过环境、日志和打开文件区分实际 npm 命令及上游调用者。

## When to Use
用户询问多个 npm 缓存目录由谁写入、为何同时存在。

## When Not to Use
不用于直接清理、迁移缓存或修改 shell/npm 配置；这些需要单独执行授权。

## Preconditions
- 可只读访问目录、shell 配置、已安装 npm 源码与进程信息。

## Procedure
1. 用 ls、du 确认目录是否独立、内容和体积；分别检查 _cacache、_logs、_npx、_prebuilds。
2. 检查当前环境 NPM_CONFIG_CACHE、npm_config_cache、XDG_CACHE_HOME，沿 shell source 链定位配置；仅筛选 .npmrc 的 cache 等相关键，避免泄露认证信息。
3. 读取两个 _logs 中已有日志的 cli、title、argv、cwd、logfile 与时间，区分 npm 版本、实际命令和使用目录。
4. 用 lsof 过滤目标目录、ps 核对 PID/PPID 和命令；打开的文件只能证明当时持有句柄，不能证明持续写入。
5. 读取已安装 @npmcli/config 的默认 cache 定义和环境加载实现，核对缺少环境覆盖时的默认路径。若需追查上游调用者，再有界核对匹配时间的调度配置或应用日志。
6. 报告已证实命令、配置因果与上游归属缺口；npm 日志通常没有父 PID，不能仅凭包名或 cwd 推断启动应用。

## Pitfalls
- 不要为只读诊断直接调用 npm config get cache：npm 自己可能创建日志、轮换旧日志，污染待调查目录。
- XDG_CACHE_HOME 本身不证明 npm 自动使用 XDG；必须核对 NPM_CONFIG_CACHE 或 npm 配置。
- 不要把 ~/.npm 判定为旧缓存，需先检查最新写入日志。
- 同一套 npm 可因进程环境不同使用多个缓存，不能按全局安装与项目安装简单划分。

## Verification
1. 日志中的 logfile 路径与实际目录一致；cli 和版本能判断是否同一套 npm。
2. shell 配置存在明确 cache 覆盖，默认值由当前已安装源码证实。
3. 将历史日志证据、当前打开文件和未确认的上游调用者分别陈述。

## Evidence
- 一次 macOS 只读检查中，同一 npm@11.20.0 的两组日志分别落在 ~/.npm 和 ~/.cache/npm；shell env.sh 显式导出 NPM_CONFIG_CACHE，而用户 .npmrc 无 cache 设置。
- lsof 捕获 npm exec 持有 ~/.cache/npm/_logs 文件，子进程从该目录的 _npx 启动；另组日志记录 AI CLI 的 npm view/install，但不能据此唯一确定上游应用。
- 已安装 npm 的 @npmcli/config/lib/definitions/definitions.js 使用 Posix ~/.npm 默认值。
