---
plan_id: sn-experience-phase-1
plan_state: ready
complexity: deep
review_status: pass
blocking_questions: 0
decision_complete: true
execution_ready: true
source_of_truth: true
execution_policy: checkpoint
updated_at: 2026-12-21
scope: project
project_id: sn-experience
artifact_path: docs/plans/phase-1.md
---

# Plan: sn-experience 第一期：能读、能记

## Objective

让 Claude Code、Codex、Pi、OpenCode 通过各自的原生扩展机制接入 sn-experience，第一期达到「能读、能记」：

- 会话开始时注入一段很短的说明，告诉模型 sn 是什么、能查什么、怎么查。
- 会话中，模型可以通过 MCP 检索、读取和保存个人记忆、个人方法和本工作区笔记。
- 钩子把事件记到本机，并为每个会话写一条按工作区归档的会话记录。

同时把存储从「按 Git 远端算的仓库身份」改为「按会话启动目录算的工作区」，迁移已有数据；把方法归位；把契约和配置升级到 v2。第一期不调用模型，不产生模型费用。

设计依据：`docs/DESIGN.md` §3–§7.3（决策 D1–D11）、`docs/ROADMAP.md` 第 1 项。两份文档里的「已定决策」不在本计划中重新讨论。

## Background

- sn-experience 是最底层仓库。引擎（`sn_experience/`，Python）是唯一的业务实现；适配层只做四件事：转发生命周期事件、注入返回的文本、注册 MCP 服务、标注本人亲手输入。
- 内容分公共部分（本仓库 Git：Skill 与审阅过的公共方法）和个人部分（`~/.sn/experience/`）。自动流程只写个人部分。
- 本仓库公开：进 Git 的内容不得含本机绝对路径、内网主机或域名、凭据、人名；`make test` 里的 `privacy-check` 必须通过。

## Requirements

- R1：配置升级到 v2，按 D10 调整：文档、运行两类归 wb-work，治理类不设 Skill；删除未建的入口 wb-docs、wb-ops、sn-learning；wb-git 等专项 Skill 可以存放公共方法。
- R2：契约升级到 v2：`repo` 改为 `workspace`；记忆和方法的可写范围只有 `personal` 和 `workspace`；`apply` 结构上不能写 Git；保留读取 Git 中 v1 方法元数据的能力。
- R3：实现工作区身份（物理路径键）、`workspace.json` 和 DESIGN §4 的新存储布局，检索覆盖「个人 + 公共 + 当前工作区」。
- R4：迁移已有数据：默认只预览，`--allow-write` 才写；留回执；可以重复执行；找不到来源目录的归档、不丢弃；`methods/staging/` 并入 `methods/personal/`；Git 中的公共方法不经迁移改动。
- R5：钩子入口 `sn-experience hook <event> --host <h>`：会话开始最小注入、事件记录、会话记录 upsert；失败开放、时限短、不调用模型。
- R6：MCP 服务 `sn-experience mcp`，提供检索、读取、记住、保存方法、工作区记录五个工具。
- R7：三个适配层 `adapters/agent-plugin`（Claude Code 与 Codex 共用）、`adapters/pi`、`adapters/opencode`，附安装说明。
- R8：7 个 wb-* 的 SKILL.md 各补一句可选指引。
- R9：完成 ROADMAP 第 1 项列出的方法归位，并复查 46 篇公共方法（合并组 12 是否拆分、账号名匿名化）。
- R10：四个工具各跑一次真实会话验收；实测 OpenCode 是否重复加载 wb-*。

## Scope

### In Scope

- `configs/sn-experience.yaml`、`sn_experience/` 全部模块与测试、`sn_experience/conf/schemas/`、`sn_experience/conf/examples/`。
- 新模块：工作区（`workspaces.py`）、钩子（`hooks.py`）、工具定义（`tools.py`）、MCP 服务（`mcp.py`）、迁移（`migrations/workspaces.py`、`migrations/placement.py`）。
- `adapters/`（新建）：`.claude-plugin/marketplace.json`、`agent-plugin/`、`pi/`、`opencode/`、`README.md`。
- 7 个 `skills/wb-*/SKILL.md` 各一句可选指引；方法归位写入 `skills/*/references/methods/` 与 `skills/wb-work/assets/`。
- `~/.sn/experience/` 的数据迁移（真实数据只在检查点确认后执行）。
- 本机安装：`make install`、四个工具的插件或扩展安装、Pi 的 `skills` 设置调整（按 PD12）。
- 文档：`AGENTS.md`、`README.md`、`docs/DESIGN.md`（只修正事实）、`docs/ROADMAP.md`。

### Out of Scope

- 第二期的内容：enqueue / drain / propose、调用模型的自动沉淀、亲手输入的过滤规则（定时任务、子代理回报等）、hermes 退役。
- 第三期的内容：`promote`、固定指令与暂停命令、跨工具会话全文检索。
- 修改 pi-hermes-memory 的代码、数据或 `policy.json`（第二期之前保持冻结，只读）。
- 修改 sn-runtime、sn-workbench 或其它任何仓库。
- 读写、关闭工具自带的记忆；修改 AGENTS.md / CLAUDE.md 的自动加载行为；解析工具的会话记录文件。
- 对真实数据执行任何写 Git 的 `apply`（第一期起 `apply` 已无此能力）。
- `git commit` 与 `git push`：只在用户明确要求时由用户授权执行，本计划不包含。
- Workbench 侧清理（ROADMAP 第 6 项）、慢层（第 5 项）。

## Constraints

- D11 无依赖：不引用其它仓库的代码、环境变量或配置；可以用第三方库；只有别人能依赖 sn-experience。
- D3 只写个人部分：自动流程（钩子、MCP、迁移的数据部分）只写 `~/.sn/experience/`。只有 T13 这一步、经本人审阅后，由本人执行命令写 `skills/*/references/methods/`。
- 写命令默认只预览，`--allow-write` 才落盘；写入沿用版本 hash 校验、原子写、回读、幂等回执（`sn_experience/store.py`）。
- 钩子失败开放、时限短、不同步调用模型；钩子进程一律以退出码 0 结束（Claude 的退出码 2 会阻断 UserPromptSubmit 和 Stop）。
- D1：不碰工具自带的机制，只通过工具提供的钩子注入短文本。
- 公开仓库：进 Git 的新文件和改动都必须通过 `privacy-check`；`adapters/` 里不出现本机绝对路径和远端地址。
- 只暂存本任务文件，不用 `git add --all`；不提交、不推送，除非用户明确要求。

## Current State

以下事实均于 2026-12-21 在本机只读核对。

- 测试基线：`make test` 共 133 条通过（引擎 46 条，各 Skill 87 条），`methods-index --check` 与 `privacy-check` 通过。`sn-experience` 尚未装到 PATH（`make install` 未执行）。
- 引擎现状：
  - `identity.resolve_repo` 按 Git 远端算仓库身份。
  - `paths.LAYOUT` 含 `memory/repos`、`methods/repos`、`methods/staging`。
  - `paths.global_method_dir` 规定：active 入口的全局方法写进 Git，planned 入口写进 staging。
  - `store.Store.apply` 对 global + active 的方法置 `in_git=True` 并同步 Git 中的 INDEX.md。
  - `index` 的 FTS 表有 `repo_key` 列，检索条件是 `scope='global' OR repo_key=?`。
- 契约现状：`evidence-batch.v1`、`proposal-plan.v1`、`method.v1`、`write-receipt.v1`，scope 取值都是 `global` / `repo`。sn-runtime、sn-workbench 中没有任何文件引用这些契约或 `sn-experience` 的写命令，v1 可以直接被 v2 取代。
- 配置现状：7 类各有一个唯一主入口，`load_config` 禁止多个类别共用一个入口；documentation→wb-docs、operations→wb-ops、governance→sn-learning 都是 planned；`specialists` 把 wb-git、wb-instruction、wb-naming 挂在类别下。
- 数据目录 `~/.sn/experience/`：
  - `memory/global` 有 3 个文件。
  - `memory/repos` 有 15 个仓库 key，每个一个 `memory.md`。
  - `methods/repos` 有 12 个仓库 key、157 篇方法，其中 153 篇带 basis。
  - `methods/staging` 有 12 篇（documentation 4 篇，operations 8 篇），元数据 scope 都是 global。
  - `inbox`、`receipts`、`state` 为空。
  - `archive` 里有 hermes 快照、导入报告和 `design-input/` 6 篇。
- 15 个仓库 key 能否对上工作区目录：用 hermes 的 `sessions.db`（只读打开）中的会话 cwd，取真实路径后反算仓库 key。
  - 13 个 key 能找到仍然存在的目录。
  - 4 个 key 有多个候选目录，每个都有一个会话数明显占多的 Git 顶层目录。
  - 2 个 key 找不到任何目录，这 2 个只有记忆、没有方法。
- hermes 导入时跳过的不止 ROADMAP 写的 8 篇方法，实际是 15 项：8 篇方法加 7 个记忆文件。
  - 9 项来自 4 个仍存在的非 Git 目录。
  - 6 项来自 3 个已不存在的路径。
- 公共方法：Git 中 46 篇（wb-plan 2、wb-repo 12、wb-research 4、wb-work 28）加 4 个 INDEX.md。其中 4 篇含 npm scope 或 GitHub 账号形式的名称。
- 合并组 12（`install-pi-packages-with-resources-disabled`，由 3 篇合并）在 `methods/staging/operations/`，不在 Git。按 ROADMAP 它会转为个人方法。它的 When to Use 包含两个独立场景：安装时禁用资源（步骤 1–7）、规划只更新当前项目的包（步骤 8–10）。
- 个人方法 `legacy-project-memory-migration` 位于 hermes 仓库对应 key 的 `methods/repos/.../operations/`。
- 4 个 SKILL.md（wb-plan、wb-repo、wb-research、wb-work）已有一句「环境中有 `sn-experience` 时可用 CLI 检索」；wb-git、wb-instruction、wb-naming 还没有。

## Research Findings

各工具的扩展机制，由只读子任务核对本机版本得出。证据类型标为：实测、安装包文档或源码、官方网站、推断。

- 版本（实测）：Claude Code 2.1.352、Codex 0.179.0、Pi 1.10.0、OpenCode 2.4.1，与 DESIGN §6 一致。
- Claude Code：
  - 插件清单只有 `name` 必填；`hooks`、`mcpServers` 可以写路径，并会与默认的 `hooks/hooks.json`、`.mcp.json` **合并**（官方网站）。
  - 本地目录 marketplace 原地加载，下次会话生效。命令是 `claude plugin marketplace add <路径>` 和 `claude plugin install <插件>@<市场>`（实测 `--help`）。
  - SessionStart 用 stdout 或 `hookSpecificOutput.additionalContext` 注入，上限 1 万字符；`source` 取值 startup / resume / clear / compact / fork。
  - 钩子 `timeout` 单位是秒；支持 `"async": true`。
  - 所有 SessionEnd 钩子共用约 1.5 秒总预算，插件里的 timeout 抬不高这个预算。
  - 插件 MCP 工具名是 `mcp__plugin_<插件>_<服务>__<工具>`。
  - 带 `.codex-plugin/` 的测试插件跑 `claude plugin validate` 通过（实测）。
- Codex（GitHub openai/codex 的 rust-v0.179.0 源码，与本机同版本）：
  - 清单查找顺序是 `.codex-plugin/plugin.json` → `.claude-plugin/plugin.json`，所以两份清单可以并存。
  - 清单声明了 `hooks` 就不再读默认钩子文件。
  - marketplace 也认 `.claude-plugin/marketplace.json`。
  - 本地插件会被**复制**到 `~/.codex/plugins/cache/...` 再使用。
  - 钩子逐个 handler 批准，信任记录里有一项是整个已装插件目录的 sha256，插件里任何文件一改都要重新批准。
  - 钩子通过 `$SHELL -lc` 启动；钩子环境里有 `PLUGIN_ROOT` / `CLAUDE_PLUGIN_ROOT`。
  - SessionEnd 默认 1 秒、最多 3 秒，只能同步执行。注入上限默认 2,500 tokens。每个会话最多 8 个异步钩子并发。
  - stdio MCP 只接收白名单环境变量，要传 `SN_EXPERIENCE_HOME` 须在 MCP 配置里写 `env_vars`。
  - MCP 工具名是 `mcp__<服务>__<工具>`。
  - `codex debug prompt-input` 不会跑 SessionStart 钩子，验证不了注入（推断）。
- Pi（安装包内 `docs/extensions.md`、`packages.md`、`mcp.md`、类型定义）：
  - 包的 `package.json` 写 `"pi": {"extensions": ["./index.ts"]}`，默认导出 `function (pi: ExtensionAPI)`，用 jiti 加载，不需要编译。
  - `pi install <本地路径>` 不复制，记录到 `~/.pi/agent/settings.json` 的 `packages`。
  - 注入：在 `before_agent_start` 中设置 `event.systemPromptOptions.sections[...]`，每次用户提示触发一次。
  - `input` 事件的 `event.source` 取值为 interactive / rpc / extension；工具事件用 `tool_call` / `tool_execution_end`；会话事件有 `agent_settled`、`session_shutdown`。
  - 拿会话信息：`ctx.sessionManager.getSessionId()`、`ctx.cwd`。
  - MCP：`pi.registerMcpServer(name, {command, args, exposure: "direct"})`。默认 exposure 是 codemode，模型看不到工具，必须写 direct。
  - `pi.exec` 不能传 stdin，需要用 `node:child_process.spawn`。
- Pi 现在看不到 wb-*（实测）：`~/.pi/agent/settings.json` 的 `skills` 为 `["!<home>/.agents/skills/**"]`，`~/.pi/agent/skills` 为空。Pi 的资源数组支持 `!pattern` 排除、`+path` 精确加入、`-path` 精确排除（安装包内 `settings.md`、`packages.md`）。这与 ROADMAP「Pi 读 `~/.agents/skills`」的记录不符。
- OpenCode（二进制中的字符串、CHANGELOG、官方网站）：
  - 插件默认导出 `{id, setup(ctx)}`；`Plugin.define` 只是原样返回参数的函数。
  - 放进 `~/.config/opencode/plugins/<名>/`（目录或软链）即自动加载，入口按 `server`、`index` 的顺序找。
  - `ctx.session.hook("context")` 每次模型调用触发；`ctx.session.hook("prompt")` 只对 user 消息触发，synthetic 消息不触发。
  - 工具钩子用 `ctx.tool.hook("execute.after")`；会话事件订阅 `ctx.event.subscribe` 的 `session.idle`。
  - MCP：`ctx.mcp.transform(e => e.set(name, {type: "local", command: [...]}))`；兜底用 `ctx.tool.transform`。
  - 运行时是 Bun。
  - Skill 按目录名存入 Map，同名只保留一份。这只是源码证据，须实测。

## Decisions

本节编号 PD1–PD12，与 DESIGN 的 D1–D11 区分。PD1、PD11（匿名化与拆分）、PD12 原为待定问题 Q1–Q3，用户已于 2026-12-21 确认按推荐执行。以后若有改变，只重做受影响的任务。

### PD1: MCP 服务用标准库自行实现（已确认，原 Q2）

- Decision: 在 `sn_experience/mcp.py` 用标准库实现一个最小 stdio MCP 服务，传输为逐行 JSON-RPC 2.0。
  - 只实现 `initialize`、`notifications/initialized`、`ping`、`tools/list`、`tools/call`。
  - 协议版本：客户端请求的版本在支持列表内就原样回应，否则回应列表中最新的版本。
  - 日志只写 stderr。
  - 工具定义与处理函数统一放在 `sn_experience/tools.py`，MCP 和 CLI 桥 `sn-experience tool list|call` 共用这一份。
- Rationale: 分项如下。
  - 四个工具都只需要 tools 能力。
  - 不新增依赖，`pyproject.toml` 仍只有 PyYAML 和 jsonschema。
  - 冷启动约 50–80 毫秒（本机实测导入 `sn_experience.contracts`）。
  - 底座越薄，别人依赖它的成本越低。
- Alternatives: 分项如下。
  - 官方 `mcp` Python SDK（FastMCP）：协议跟进更省心，但会带入 pydantic、anyio、httpx、starlette、uvicorn 等约 10 个传递依赖，启动也更慢。
  - 对「无依赖」原则的影响：D11 约束的是对其它**仓库**的依赖，第三方库本身允许，所以引入 SDK 不违反 D11；代价是安装体积、启动时间，以及底座的依赖面扩大。
- Consequences: 分项如下。
  - 要自己写协议一致性测试（录制的 JSON-RPC 往返）。
  - 若 T15 实测某个工具不兼容、又无法在 `mcp.py` 内修复，换成官方 SDK，改动只限 `mcp.py`，`tools.py` 不动。
- Source: 本机核对与规划推荐。

### PD2: 工作区 key、`workspace.json` 与父子目录

- Decision: 分项如下。
  - `path = os.path.realpath(会话启动目录)`。
  - `key = <目录名 slug>-<sha256(path) 前 12 位>`。slug 复用 `identity._slug`（小写，`[a-z0-9._-]`，最长 80）；目录名为空（根目录）时 slug 为 `root`。
  - 主目录和非 Git 目录都按字面规则成为工作区。
  - 子目录与父目录是**相互独立**的两个工作区：不继承、不合并、检索不跨越。父子关系可以由 `path` 推导，不另外存储；合并工具留到以后。
  - `workspace.json`（`Workspace/v1`）字段：
    - `schema_version`、`key`、`name`、`path`、`created_at`、`last_seen_at`。
    - `sessions`：累计会话数。
    - `hosts`：工具名 → 最近一次使用的时间。
    - `repos`：每项包含 `root`（在工作区内时为相对路径，否则为绝对路径）、`remote`（规范化后的远端或 null）、`common_dir`、`worktree`（布尔）、`last_seen_at`；按最近使用保留，最多 50 项。
    - `migrated_from`：迁移来源的旧仓库 key 列表。
  - 会话的工作区在 session-start 时确定，记在 `state/sessions/<host>-<session-id>.json`。之后的事件即使负载里的 cwd 变了，也仍归这个工作区。如果没收到 session-start（例如会话中途才装上钩子），用第一个事件的 cwd。
- Rationale: D2 与 DESIGN §3 的字面规则；workspace.json 只放 DESIGN §3 要求的内容，外加迁移追溯。
- Alternatives: 子目录自动归到上层已有工作区。DESIGN 已定按字面规则，不采用。
- Consequences: 在 macOS 不区分大小写的文件系统上，大小写不同的同一路径会算成两个工作区（`realpath` 不规范化大小写），作为已知限制记录。
- Source: DESIGN §3、D2；规划细化。

### PD3: 配置 v2 的结构（按 D10）

- Decision: `configs/sn-experience.yaml` 改为 `schema_version: 2`。
  - `public_methods_dir: methods`（取代 `global_methods_dir`）。
  - `categories.<id>` 包含 `home`、`summary`、可选的 `hermes_legacy`：
    - planning→wb-plan，research→wb-research，engineering→wb-work，investigation→wb-repo。
    - documentation→wb-work，operations→wb-work。
    - governance→`null`，注明由引擎命令与慢层承担。
  - 新增 `skills` 登记表（Skill → 相关类别）：wb-plan:[planning]、wb-research:[research]、wb-work:[engineering, documentation, operations]、wb-repo:[investigation]、wb-git:[operations]、wb-instruction:[documentation]、wb-naming:[planning]。
  - 删除 `entry_status`、`entry`、`source`、`specialists`，以及 wb-docs、wb-ops、sn-learning 三个入口。
  - 校验规则：
    - 7 个类别恰好按序出现。
    - `home` 只能是 null 或已登记的 Skill，而且该类别必须出现在 `skills[home]` 里。
    - `skills/` 下每个目录都必须登记，每个 Skill 的类别列表非空且合法。
  - 公共方法可以放在任何已登记 Skill 的 `references/methods/` 下；`home` 只是默认位置，供第三期 promote 使用。
  - `skills` 登记表同时用于检索：按 Skill 名查询时，映射到它相关的类别。
- Rationale: D10 不再要求类别与入口一一对应；专项 Skill 可以经审阅存放公共方法（ROADMAP 已定决策）。
- Alternatives: 保留一一对应、给 wb-work 加别名。这会让 D10 的「多类归一个 Skill」无法表达，不采用。
- Consequences: `categories` 命令、Skill 目录规范测试、README 分类表、AGENTS.md「必须登记为主入口或专项 Skill」都要相应修改。
- Source: D10、ROADMAP 已定决策。

### PD4: 契约 v2 的取舍

- Decision: 分项如下。
  - 新增 `evidence-batch.v2`、`proposal-plan.v2`、`write-receipt.v2`，删除对应的 v1 文件；仓库外没有使用者。
  - `method.v2` 新增 `MethodMetadata/v2`：scope 取 `public` / `personal` / `workspace`；`workspace` 为 null 或 `{key, name}`；basis 相对工作区根，只允许 workspace 范围。
  - 保留 `method.v1.schema.json`，用于读取 Git 中 v1 元数据：v1 的 global 视为 public；v1 的 repo 只在迁移中出现。
  - 新增 `workspace.v1`（`workspace.json`）和 `hook-event.v1`（事件 JSONL 的每一行）。
  - ProposalPlan v2 的记忆与方法 scope 只能是 `personal` / `workspace`，user 记忆只能是 personal。
  - WriteReceipt v2 的 `source.repo_key` 改为 `workspace_key`；`model.transport` 改为 `external-command` / `host`，与 D11 一致。
- Rationale: v1 的 scope 语义（global 写 Git）与 D3 冲突，必须换掉；公共方法文件不为改元数据而批量改写。
- Alternatives: v1 和 v2 并存、双写。没有使用者，不需要。
- Consequences: `SCHEMAS` 映射、示例、契约测试一起更新；`validate` 命令只接受 v2，方法元数据例外。
- Source: ROADMAP 第 1 项、仓库外引用检查。

### PD5: 存储与检索的 v2 布局

- Decision: 分项如下。
  - `paths.LAYOUT` 改为 `memory/global`、`methods/personal`、`workspaces`、`events`、`inbox`、`receipts`、`state`、`index`、`locks`、`archive`。
  - 写入目标命名：
    - `memory:personal:{user,memory,failure}`
    - `memory:workspace:<key>:{memory,failure}`
    - `method:personal:<category>/<topic>.md`
    - `method:workspace:<key>/<category>/<topic>.md`
  - 公共方法是只读目标 `method:public:<skill>/<topic>.md`。`Store.apply` 和 `_write` 拒绝任何数据目录以外的路径，删除 `in_git` 分支和 INDEX.md 同步。
  - 检索库换新文件 `index/experience-v2.db`，因为列结构变了：
    - 列为 `id`、`kind`（memory / method / session）、`scope`（personal / workspace / public）、`workspace_key`、`category`、`skill`、`path`、`hash`、`title`、`body`。
    - 检索条件是 `scope IN ('personal','public') OR workspace_key = 当前工作区`。
  - `methods-index` 改为：给每个有公共方法的已登记 Skill 生成 `INDEX.md`，标题为「<skill> 经验方法索引」。这仍是手动命令，`make test` 用 `--check` 检查。
- Rationale: D3 结构上保证自动流程不写 Git；检索镜像可以重建，换文件比原地改表简单。
- Alternatives: 在旧库上 ALTER。FTS5 不支持改列，不采用。
- Consequences: 迁移完成后旧的 `experience.db` 随旧目录一起归档。
- Source: DESIGN §4、§7.2。

### PD6: 钩子入口的行为

- Decision: 分项如下。
  - 命令：`sn-experience hook <session-start|user-prompt|post-tool|stop|session-end> --host <claude|codex|pi|opencode>`。
  - 输入：
    - Claude / Codex 从 stdin 读原生负载。
    - Pi / OpenCode 的适配层发送统一的简化负载：`session_id`、`cwd`、`event`，按事件附带 `prompt`、`source`、`tool`、`paths`、`command`、`is_error`、`reply`、`reason`、`child`。
  - 输出：
    - session-start：Claude 输出 `{"hookSpecificOutput":{"hookEventName":"SessionStart","additionalContext":...}}`；Codex 按其文档的 SessionStart 输出格式（实现时核对，纯 stdout 作为备选）；Pi / OpenCode 输出纯文本。
    - 其它事件不输出。
  - 退出码一律为 0。异常追加到 `state/hook-errors.jsonl`，超过 1 MB 轮转。
  - 进程内时限：session-start 700 ms、user-prompt / post-tool 150 ms、stop 800 ms、session-end 300 ms。拿锁用非阻塞重试，到时限就放弃本次工作。
  - 钩子路径上不访问网络，只允许起 `git` 子进程（stop 时计算仓库顶层，按目录缓存，最多 20 次）。
- 注入内容（不超过 1,500 字符，按 DESIGN §7.1）：
  1. 分工说明：工具自带记忆照常使用，sn 是跨工具的参考，不是指令。
  2. 可查内容的条数：个人记忆、个人方法、公共方法、本工作区笔记与会话记录，以及最近一次会话的时间和工具。
  3. 怎么查：一句话说明 MCP 服务 `sn` 的 search / read / remember / save_method / recent_sessions。
  4. 固定指令：读 `memory/global/pins.md`，用同样的 `§` 格式，最多 5 条、每条 200 字、合计 600 字。
  - Claude / Codex 在 compact 后重新注入同一段。
- 事件记录：追加到 `events/<host>/<session-id>.jsonl`，每行符合 `HookEvent/v1`。
  - 本人输入：脱敏后的正文（最多 8,000 字符，带截断标记）、规范化全文的 sha256、`attestation`。Pi 的 interactive 记为 host-extension；Pi 的 rpc 记为 host-log；Pi 的 extension 不记录；Claude / Codex / OpenCode 的输入记为 hook-hash。
  - 工具调用：工具名、最多 8 个文件路径、命令首行（最多 200 字符）、是否出错。
  - 回复：最后一条回复的开头（最多 300 字符）。
  - 脱敏：新增 `scanner.redact`，复用 `_SECRETS` 规则，把命中处替换为 `[REDACTED:<规则>]`。
- 会话记录：stop 时按会话 upsert 到 `workspaces/<key>/sessions/<会话开始的年月>.md`。
  - 每个会话一节，用 `<!-- sn-session host=<h> id=<id> -->` 和 `<!-- /sn-session -->` 包住。
  - 内容：开始时间、工具、主要输入（首条加最近 2 条，各约 200 字）、改动文件（写类工具的路径，相对工作区，最多 20 个）、涉及的仓库与 worktree、执行的命令（最多 10 条，已脱敏）、结果（最后回复前约 300 字）。
  - 同时更新 `workspace.json` 的 `repos`，并在检索库里替换这一节（kind=session）。
  - 子会话（`child`）只记事件，不写会话记录。
- 保留期：session-start 每天最多执行一次清理，删除 30 天前的事件文件，单次最多删 200 个。
- Rationale: D4、D5、D7 与 DESIGN §7.1、§7.3；时限依据 Claude SessionEnd 共用 1.5 s、Codex SessionEnd 默认 1 s 的实测和源码证据。
- Alternatives: 在 PostToolUse 时就计算仓库顶层。每次工具调用都多一次 git 调用，不采用。
- Consequences: 会话中途 cd 不会改变工作区；会话记录是「够用即可」的粒度。
- Source: DESIGN §7；各工具接入点的核对结果。

### PD7: MCP 工具（服务名 `sn`）

- Decision: 服务名 `sn`；工具名分别是 `search`、`read`、`remember`、`save_method`、`recent_sessions`。实际看到的名字是 Claude `mcp__plugin_sn-experience_sn__search`、Codex `mcp__sn__search`，Pi / OpenCode 以实测为准。
  - `search(query, kind?, category?, skill?, limit≤20)`：在个人、公共、当前工作区中检索；传 `skill` 时按配置 v2 映射到相关类别。
  - `read(id)`：返回全文和 validity；方法用 `methods.inspect` 对照工作区根核验 basis。
  - `remember(content, target=memory|failure|user, scope=personal|workspace, category?, user_quote?)`：
    - 走 `Store.apply`。批次是合成的 EvidenceBatch v2，会话 id 为 `mcp-<pid>-<启动时间>`，游标为请求内容的 hash。
    - `target=user` 时，`user_quote` 必须是 24 小时内本工作区一条 hook-hash 或 host-extension 输入正文的子串（规范化后比较，至少 8 个字符），否则拒绝。
  - `save_method(scope, category, topic|path, method, expected_hash)`：新建用 `missing`；hash 不一致返回 conflict；workspace 范围的 basisFiles 相对工作区根。
  - `recent_sessions(limit≤10)`：读当前工作区的会话记录。
  - 工作区的确定顺序：工具参数 `cwd` → 环境变量 `SN_WORKSPACE_CWD` → MCP 进程的 cwd。每个工具上的实际行为在 T15 实测；如果某个工具用错了 cwd，由它的适配层设置 `SN_WORKSPACE_CWD`。
  - `sn-experience mcp --host <h>` 记录宿主，写入回执。
- Rationale: DESIGN §7.2 要求工具名在实现时确定；固定名字后，注入文本和 SKILL.md 指引才能引用。
- Alternatives: 每个工具各起一套名字。增加维护负担，不采用。
- Consequences: 第一期把 Claude / Codex / OpenCode 的输入一律当作强认定；它们的过滤规则在第二期补上（见 Risks）。
- Source: DESIGN §7.2；规划细化。

### PD8: Claude Code 与 Codex 共用插件目录的布局

- Decision: 分项如下。
  ```
  adapters/
    .claude-plugin/marketplace.json   市场名 sn；plugins: [{name: sn-experience, source: ./agent-plugin}]
    agent-plugin/
      .claude-plugin/plugin.json      name/version/description；hooks: ./hooks/claude.json；mcpServers: ./mcp/claude.json
      .codex-plugin/plugin.json       同上；hooks: ./hooks/codex.json；mcpServers: ./mcp/codex.json
      hooks/claude.json               5 个事件，command 写死 --host claude
      hooks/codex.json                5 个事件，command 写死 --host codex；SessionEnd 写 timeout: 3
      mcp/claude.json                 {"mcpServers":{"sn":{"command":"sn-experience","args":["mcp","--host","claude"]}}}
      mcp/codex.json                  同上，--host codex，并写 env_vars: ["SN_EXPERIENCE_HOME"]
    README.md                         安装、更新、卸载说明
  ```
  - 插件目录里**不放**默认文件名 `hooks/hooks.json` 和 `.mcp.json`：Claude 会把它们和清单里声明的合并，导致重复执行。
  - 插件目录里也不放 README：Codex 对整个插件目录取 hash，任何改动都要重新批准。
  - 钩子命令直接写在 JSON 里，例如 `sn-experience hook session-start --host claude 2>/dev/null || true`，不另放转调脚本，也不依赖插件根目录变量。`|| true` 保证命令不存在时也失败开放。
  - 异步与超时：SessionStart 同步，timeout 5；UserPromptSubmit、PostToolUse、Stop 写 `async: true`，timeout 5 / 5 / 10；SessionEnd 同步，Claude timeout 2，Codex timeout 3。
  - Claude 安装：`claude plugin marketplace add <仓库>/adapters`，然后 `claude plugin install sn-experience@sn`。
  - Codex 安装：`codex plugin marketplace add <仓库>/adapters`，然后 `codex plugin add sn-experience@sn`；开新会话后在 `/hooks` 批准 5 个 handler，由用户手动完成。
  - 更新：Claude 原地生效；Codex 要重新复制、重新批准，具体流程在 T14 实测后写进 README。
- Rationale: 两份清单可以并存，且已实测通过 Claude 校验；每边一份钩子和 MCP 配置，`--host` 写死在配置里，不依赖环境变量判断。
- Alternatives: 一份钩子文件，靠环境变量区分宿主。Codex 也会设置 `CLAUDE_PLUGIN_ROOT`，区分不可靠，不采用。
- Consequences: 插件文件一旦改动，Codex 要重新批准，所以插件目录要保持稳定和精简。
- Source: 本机核对与 Codex 源码。

### PD9: Pi 扩展与 OpenCode 插件的最小实现

- Decision（Pi）: 分项如下。
  - 文件：`adapters/pi/package.json`（`keywords: ["pi-package"]`、`pi.extensions: ["./index.ts"]`）和 `adapters/pi/index.ts`。
  - `session_start`：调用 `hook session-start` 并缓存文本。`before_agent_start`：把缓存的文本写入 `sections["sn-experience"]`。
  - `input`：source 为 extension 时跳过，其余调用 `hook user-prompt` 并附上 source。
  - 工具：在 `tool_call` 时缓存参数，在 `tool_execution_end` 时调用 `hook post-tool`。
  - `agent_settled` 调用 `hook stop`；`session_shutdown` 调用 `hook session-end`。
  - MCP：`pi.registerMcpServer("sn", {command: "sn-experience", args: ["mcp","--host","pi"], exposure: "direct"})`；这个 API 不可用时，退到 `registerTool`，经 `sn-experience tool list|call` 桥接。
  - 子进程用 `node:child_process.spawn` 写 stdin，超时就 kill（session-start 1,500 ms，其余 1,000 ms），一切错误都吞掉。
  - 安装：`pi install <仓库>/adapters/pi`。
- Decision（OpenCode）: 分项如下。
  - 文件：`adapters/opencode/package.json` 和 `adapters/opencode/server.ts`，默认导出 `{id: "sn-experience", setup(ctx)}`，不 import 任何包。
  - 注入：会话第一次 `prompt` 时调用 `hook session-start` 并按会话缓存；`session.hook("context")` 每次只追加缓存的文本，不起子进程。
  - `session.hook("prompt")` 调用 `hook user-prompt`；带 `parentID` 的会话标记为 child。
  - `tool.hook("execute.after")` 调用 `hook post-tool`；订阅 `session.idle`，调用 `hook stop`；`setup` 返回的 cleanup 调用 `hook session-end`（尽力而为）。
  - MCP：`ctx.mcp.transform` 注册 `sn`（`{type: "local", command: ["sn-experience","mcp","--host","opencode"]}`）；不生效时退到 `tool.transform` 桥接。
  - 安装：建软链 `~/.config/opencode/plugins/sn-experience` 指向 `<仓库>/adapters/opencode`。
- Rationale: 适配层只做四件事（D6），逻辑都在引擎里；注入优先用每轮稳定的 API。
- Alternatives: OpenCode 的 `instructions.entry`（experimental，持久）作为注入的备选，T15 里若 `context` 钩子行为不符合预期再用。
- Consequences: hermes 在 Pi 里继续生效，第一期 Pi 会话里会同时有 hermes 的注入和 sn 的注入，第二期退役 hermes 时消除。
- Source: 本机核对。

### PD10: 已有数据迁移的映射规则

- Decision: 命令 `sn-experience migrate-workspaces [--allow-write] [--decisions FILE] [--hermes-home DIR] [--out FILE]`，实现放在 `sn_experience/migrations/workspaces.py`。
  - **仓库 key 怎么映射到工作区**：
    - 候选目录：hermes `sessions.db` 中的会话 cwd，用 `mode=ro&immutable=1` 只读打开，取真实路径，只留仍存在、且 `resolve_repo(...).key` 等于该旧 key 的目录。
    - 选择：优先「是 Git 顶层的候选」，其中会话数最多的那个；没有顶层候选时，取会话数最多的候选；并列时标为 decide，必须由 decisions 文件指定。
    - decisions 文件（JSON）可以把某个 key 改派到指定目录或强制归档。
  - **工作区方法**：
    - 元数据 v1 repo 改写为 v2 workspace。
    - basis 路径从 Git 顶层换算到工作区根；按上面的规则两者相同，所以通常不变；落在工作区外的 basis 项删除，并记入回执。
    - 正文、`body_hash`、`recorded_at`、`sources` 不变。
    - `legacy-project-memory-migration` 归档，不迁移。
  - **记忆**：`memory/repos/<key>/{memory,failures}.md` 迁到 `workspaces/<wkey>/` 下；目标已存在时按规范化正文去重合并，保留最早的 created 和最近的 last。
  - **找不到来源目录**：整目录复制到 `archive/workspace-migration-<时间>/unresolved/<key>/`，回执记下原因，不丢弃。
  - **staging 并入 personal**：12 篇移到 `methods/personal/<category>/<topic>.md`，元数据 scope 改为 personal。同名目标已存在时：内容相同则跳过，不同则记为 conflict、停下。其中 5 篇在 T13 经审阅转为公共方法后，再把个人副本归档。
  - **hermes 跳过的 15 项**：来源目录仍存在的（4 个非 Git 目录，9 项）按目录迁入对应工作区；路径已不存在的（3 个，6 项）把原文复制到归档。hermes 目录只读。
  - **写入顺序**（`--allow-write`）：
    1. 把 `memory/`、`methods/`、`index/` 打包成 `archive/pre-workspace-<时间>.tar.gz`。
    2. 写 applying 回执 `receipts/migration-workspaces-<计划 hash 前 12 位>.json`，列出每一项。
    3. 逐项原子写入、回读 hash，并在回执里标记完成。
    4. 为每个工作区写 `workspace.json`（含 `migrated_from`）。
    5. 把旧的 `memory/repos`、`methods/repos`、`methods/staging`、`index/experience.db` 移到 `archive/pre-workspace-<时间>/`。
    6. 运行 v2 reindex。
    7. 回执标为 complete。
  - **重复执行**：回执已 complete 且旧目录已经不在时，报告 nothing-to-do。中断后重跑会跳过已完成的项；目标内容与预期不符时报 conflict 并停下，不覆盖。
- Rationale: 按「来源会话所在目录」迁移（DESIGN §3）；选 Git 顶层目录，basis 路径就不用换算；先打包再移动，可以完整回滚。
- Alternatives: 把一个 key 的数据复制到所有候选目录。会造成副本各自演化，不采用。
- Consequences: 根据核对结果，预计 13 个工作区，2 个 key 归档，156 篇方法迁入工作区，1 篇归档。精确数字以 T4 的真实数据预览为准。
- Source: 数据目录与 sessions.db 的只读核对。

### PD11: 方法归位的执行方式

- Decision: 分项如下。
  - 公共部分的写入用一次性命令 `sn-experience place-methods --decisions FILE [--allow-write]`，实现放在 `sn_experience/migrations/placement.py`。
    - 只按本人审阅确认过的 decisions 文件执行。
    - 写入的方法带 `MethodMetadata/v2`（scope public），并保留原 sources。
    - 写入前逐篇跑 `scanner.scan` 和 `scanner.scan_public`（含本机私有词表），命中就整体停止。
    - 写完重新生成受影响 Skill 的 INDEX.md。
    - 已转为公共方法的个人副本移入 `archive/placed-<时间>/`。
    - 留回执，可以重复执行。
  - 审阅包（含个人内容）写在数据目录 `archive/placement-review-<日期>.md`，不进 Git。
  - project-agents 的两个模板放到 `skills/wb-work/assets/project-agents/`；方法里用相对路径引用。
  - 匿名化规则（已确认，原 Q3）：个人或第三方的 npm scope、GitHub 账号和组织名替换为 `@<scope>/<package>`、`github.com/<owner>/<repo>` 这类占位符；四个工具自身官方包的名字（方法正是关于这些工具）保留。最终清单在审阅包中逐条列出。
  - 合并组 12（已确认，原 Q3）：拆成两篇个人方法，`install-pi-packages-with-resources-disabled`（安装时禁用资源）和 `pi-package-update-scope`（只更新本项目的包）。它已不进 Git，不需要匿名化。
- Rationale: D3 要求公共部分只经本人审阅更新；用命令写入，元数据 hash 才保持一致，`methods.inspect` 也不会把它判为「正文在受控写入之外被修改」。
- Alternatives: 手工改文件。会破坏 `body_hash`，也绕过发布检查，不采用。
- Consequences: `placement.py` 是一次性迁移代码，放在 `migrations/` 下，引擎的运行路径不依赖它。
- Source: ROADMAP 第 1 项「方法归位」、D3、补充决定。

### PD12: Pi 怎么看到 wb-*（已确认，原 Q1）

- Decision: 在 `~/.pi/agent/settings.json` 的 `skills` 数组里，保留现有的 `!<home>/.agents/skills/**`，再追加 7 条精确加入：`+<home>/.agents/skills/wb-plan` 等。这样 Pi 只多看到 7 个 wb-*，`~/.agents/skills` 里的其它条目仍然排除。这是用户配置改动，在 T14 由执行者完成（改前备份），并在 T15 实测。
- Rationale: 符合 D9（Skill 走用户级投影，不放进插件），也不扩大 Pi 加载的范围。
- Alternatives: 分项如下。
  - 删掉排除规则：Pi 会加载 `~/.agents/skills` 下的所有条目。
  - 增加投影目录 `~/.pi/agent/skills`：要改已定的投影目录清单。
  - 在 Pi 包里声明 `pi.skills`：违背 D9。
  - 第一期不处理：Pi 的验收不含 wb-* 可见。
- Consequences: 如果 `+path` 不能覆盖 `!` 的排除（T15 实测），退回让用户在上面的备选里选一个。
- Source: Pi 安装包文档与本机设置。

## Proposed Design

```
          工具会话
   ┌──────────┬──────────┬──────────┬──────────┐
 Claude     Codex       Pi        OpenCode
   └─ adapters/agent-plugin ─┘  adapters/pi  adapters/opencode
        钩子：sn-experience hook <event> --host <h>   （stdin 负载 → stdout 注入文本）
        MCP： sn-experience mcp --host <h>            （stdio JSON-RPC，工具来自 tools.py）
                         ▼
   sn_experience: identity/workspaces → paths → store(apply, 只写数据目录) → index(v2)
                  hooks(events, 会话记录, 注入)   tools/mcp   migrations(workspaces, placement)
                         ▼
   ~/.sn/experience: memory/global  methods/personal  workspaces/<key>/{workspace.json,
                     memory.md, failures.md, methods/, sessions/}  events/  receipts/  index/  archive/
   Git（只读，除 T13 审阅后由本人执行）：skills/<skill>/references/methods/*.md + INDEX.md
```

- 数据流：
  - 钩子把事件追加到 `events/`；stop 时汇总成会话记录，更新 `workspace.json` 和检索库。
  - MCP 的写入经 `Store.apply`（CAS、原子写、回读、回执）。
  - 检索读 v2 检索库；检索库可以由 Markdown 完全重建（`reindex --allow-write`）。
- 失败处理：
  - 钩子任何异常都静默，退出码为 0，异常记入 `state/hook-errors.jsonl`。
  - MCP 工具的错误以 `isError` 结果返回，服务本身不退出。
  - 迁移与归位按回执续行；真实迁移前有完整打包，可以回滚。
- 兼容：
  - 读：Git 中的 v1 方法元数据。
  - 写：只写 v2。
  - CLI：`identity` 改为输出工作区；旧仓库身份只留在迁移代码里（`identity.resolve_repo` 保留给迁移使用）。
  - `search --cwd` 改为按工作区，并增加 `--kind session`、`--category`、`--skill`。
- 回滚：
  - 代码：用 Git 还原（未提交时直接丢弃工作区改动）。
  - 数据：用 `archive/pre-workspace-<时间>.tar.gz` 还原 `memory/`、`methods/`、`index/`，并删除 `workspaces/`。
  - 工具：按 `adapters/README.md` 的卸载命令移除插件或扩展，并撤销 Pi 设置的那几行。

## Execution Plan

### T1: 配置 v2 与 D10 类别调整

- Objective: 配置改为 PD3 的 v2 结构，引擎读取和校验都按 v2 进行。
- Depends on: none
- Affected components: `configs/sn-experience.yaml`、`sn_experience/contracts.py`（`Category`、`ExperienceConfig`、`load_config`、`config_problems`）、`sn_experience/cli.py`（`categories`、`doctor`、`methods-index`）、`paths.py`、`methods.py`、`store.py`、`migrations/hermes.py`、相关测试，以及 `skills/wb-work/references/methods/INDEX.md` 的注释行。为了让测试在 T1 结束时保持全绿，配置的使用方要同步改：全局方法改按类别 home 定位（过渡做法，T3 改为个人方法）；公共方法的枚举和 INDEX.md 提前改为按 Skill 生成（PD5 的这部分在 T1 完成）；`ExperienceConfig.skills_root` 供测试改指临时目录。
- Changes: 分项如下。
  - 按 PD3 重写配置。
  - `ExperienceConfig` 提供 `skills`、`categories_for_skill`、`home_of`，删除 `category_for_entry`、`global_method_dir` 的 planned 分支和 staging 逻辑。
  - Skill 目录规范测试改为检查是否「在 `skills` 登记」。
  - `categories` 命令输出类别、`home`、相关 Skill。
  - 保留 `category_for_hermes`，供 `migrations/` 使用。
- Outputs: v2 配置文件；更新后的契约代码与测试。
- Side effects: none（只改仓库工作区文件，不提交）。
- Required authorization: 用户确认本计划后开始实施；只改上面列出的文件。
- Authorization provenance: not-granted-by-plan
- Preconditions: `git status --short` 干净，或只有本计划与 ROADMAP 的改动；`make test` 的基线是 133 条通过；已按 V12 记录约束基线（hermes 目录与 `policy.json` 的 hash、sn-runtime 与 sn-workbench 的 `git status`、工具自带记忆目录的文件清单），存到数据目录 `archive/`。
- Recovery/readback: `git diff` 回读；失败时 `git checkout -- <文件>` 还原。
- Completion evidence: `sn-experience categories` 显示 documentation、operations→wb-work，governance→无；新增的配置校验用例通过。
- Acceptance: AC1
- Verification: V1
- Parallelizable: yes（与 T2 并行）

### T2: 契约 v2

- Objective: 完成 PD4 的 schema 集合，引擎按 v2 校验，并能读取 v1 方法元数据。
- Depends on: none
- Affected components: `sn_experience/conf/schemas/`（新增 `evidence-batch.v2`、`proposal-plan.v2`、`method.v2`、`write-receipt.v2`、`workspace.v1`、`hook-event.v1`；`method.v1` 内联 repo_identity，不再引用 evidence-batch.v1）、`sn_experience/conf/examples/`（新增 v2 示例）、`contracts.py`（`SCHEMAS`、`validate_proposal_semantics` 按版本分派）、`cli.py`（`validate --batch` 支持 v2）、`tests/test_contracts.py`。顺序调整：store 在 T3 之前仍使用 v1，所以 T2 中 v2 以 `.v2` 后缀的键与 v1 并存；三个 v1 schema、v1 示例和 v1 语义校验在 T3 切换 store 时删除。
- Changes: 分项如下。
  - scope 改为 personal / workspace / public（public 只出现在方法元数据里）。
  - 语义校验：workspace 范围要求批次里有 workspace；basisFiles 只允许 workspace 范围；user 记忆只能是 personal 且要有强认定证据。
  - 示例改成工作区形式。
- Outputs: v2 schema 与示例；契约测试。
- Side effects: none
- Required authorization: 同 T1。
- Authorization provenance: not-granted-by-plan
- Preconditions: 无。
- Recovery/readback: `sn-experience validate` 逐个校验示例；失败时用 Git 还原。
- Completion evidence: v2 示例全部校验通过；scope 为 global 或 repo 的提案被拒；v1 方法元数据能被解析。
- Acceptance: AC2
- Verification: V2
- Parallelizable: yes（与 T1 并行）

### T3: 工作区身份、存储布局与检索 v2

- Objective: 按 PD2、PD5 让引擎以工作区为单位读写，`apply` 结构上无法写 Git。
- Depends on: T1, T2
- Affected components: `identity.py`（`resolve_workspace`，保留 `resolve_repo` 与 `normalize_remote`）、新建 `workspaces.py`（`workspace.json` 读写、repos 合并）、`paths.py`、`methods.py`、`memory.py`（不变或小改）、`store.py`、`index.py`、`cli.py`（`identity`、`search`、`reindex`、`methods-index`、`init`）、`tests/test_store.py` 及新的工作区测试。
- Changes: 分项如下。
  - 实现 PD2 的 key 与 `workspace.json`、PD5 的布局、目标命名和检索库。
  - `Store.apply` 只接受 personal / workspace 范围，改用 v2 契约。`SCHEMAS` 中 v2 改为无后缀键；删除 evidence-batch.v1、proposal-plan.v1、write-receipt.v1、v1 示例和 v1 语义分支；`method.v1` 改键为 `method.v1`，只用于读取旧元数据。
  - `methods-index` 按已登记 Skill 生成 INDEX.md，已在 T1 完成（只有 wb-work 的 INDEX.md 注释行变化）。T3 只需把公共方法的目标命名改为 `method:public:<skill>/<topic>.md`。
  - `search` 增加 `--kind session`、`--category`、`--skill`。
  - 实施记录（2026-12-21）：
    - `Store._write` 是唯一的正文写入口，拒绝数据目录之外和 Skill Source 之下的路径；`target_docs` 总由目标名推导文件路径，不信任暂存的路径。
    - `Store.reindex` 只重建检索库；INDEX.md 只由手动命令 `methods-index` 写入。
    - `apply` 与 `snapshot` 校验工作区 key 由路径算出，防止写入别的工作区；`settled` 缺失按未结束处理。
    - `recover` 跳过 v1 回执（报告 legacy）；真实数据目录中没有回执。
    - `doctor` 增加 `legacy_dirs`，在 T5 迁移完成之前列出旧布局目录。
    - `migrations/hermes.py` 的导入执行（`import-hermes --apply`）已移除：它写的是旧布局，并会把全局方法写进 Git，与 D3 冲突。导入已于第一期之前完成，跳过的 15 项由 T4 补导入。只读的 `--plan`（全局方法的目标改为 `personal:<category>/<topic>.md`）与 `--check` 保留。
- Outputs: 工作区模块、v2 存储与检索；测试。
- Side effects: none（测试用临时 `SN_EXPERIENCE_HOME`，不碰真实数据目录）。
- Required authorization: 同 T1。
- Authorization provenance: not-granted-by-plan
- Preconditions: T1、T2 的测试通过。
- Recovery/readback: 所有测试在临时数据目录中运行；回读写入文件的 hash 与回执。
- Completion evidence: 工作区测试覆盖软链、子目录、主目录、非 Git 目录；向 Git 路径写入的尝试被拒的测试通过；`make test` 通过。
- Acceptance: AC3
- Verification: V3
- Parallelizable: no

### T4: 数据迁移命令与真实数据预览

- Objective: 按 PD10 实现 `migrate-workspaces`，用构造的数据测通所有路径，再对真实数据只做预览。
- Depends on: T3
- Affected components: 新建 `sn_experience/migrations/workspaces.py`、`cli.py`（新子命令）、新建 `tests/test_migration_workspaces.py`（构造的数据目录与一个只读的假 sessions.db）。
- Changes: 分项如下。
  - 实现候选目录、选择规则、decisions 覆盖、元数据改写、记忆合并、staging 并入、15 项补导入、打包、回执、续行、nothing-to-do。
  - 预览输出只给汇总计数，明细写入 `--out` 指定的数据目录文件。
- Outputs: 迁移命令与测试；真实数据预览报告，写在 `~/.sn/experience/archive/` 下（不进 Git）。
- Side effects: 真实数据只读；只在数据目录 `archive/` 下写一份预览报告。
- Required authorization: 用户确认本计划；真实数据只允许预览，不带 `--allow-write`。
- Authorization provenance: not-granted-by-plan
- Preconditions: T3 完成；hermes 目录只读可访问。
- Recovery/readback: 预览不写数据，只需对比数据目录预览前后的文件清单与 hash。
- Completion evidence: 构造数据的测试覆盖预览不写、执行、重跑 nothing-to-do、中断续行、冲突停下；真实预览的计数与 Current State 相符（13 个工作区、2 个 key 归档、156 篇方法、12 篇 staging、15 项补导入、0 错误），有偏差时逐项说明。
- Acceptance: AC4
- Verification: V4
- Parallelizable: yes（与 T6、T7 并行）

### T5: 执行真实数据迁移（检查点）

- Objective: 在用户确认 T4 的预览后，对 `~/.sn/experience` 执行迁移并验证结果。
- Depends on: T4
- Affected components: `~/.sn/experience/` 下的 `memory/`、`methods/`、`workspaces/`、`index/`、`receipts/`、`archive/`。
- Changes: 执行 `sn-experience migrate-workspaces --allow-write`（如有 decisions 文件则一并传入），然后立即重跑一次确认 nothing-to-do。
- Outputs: 迁移后的数据目录、迁移回执、打包快照、归档目录。
- Side effects: 改写本机个人数据目录（有打包快照，可回滚）。
- Required authorization: 用户明确确认 T4 的预览结果并同意执行，确认内容包括多候选 key 的归属与归档清单。
- Authorization provenance: not-granted-by-plan
- Preconditions: 快照所需的磁盘空间足够；没有正在运行、且会写数据目录的 sn 进程；第一期的钩子此时还没安装。
- Recovery/readback: 分项如下。
  - 失败：按回执重跑续行。
  - 需要整体回滚：解开 `archive/pre-workspace-<时间>.tar.gz` 并删除 `workspaces/`。
  - 完成后用 `sn-experience search --cwd <某工作区目录>` 回读。
- Completion evidence: 回执 complete；重跑报告 nothing-to-do；`methods/repos`、`methods/staging`、`memory/repos` 已移入 archive；抽查 3 个工作区，检索能命中迁移过来的方法与记忆。
- Acceptance: AC4
- Verification: V4
- Parallelizable: no

### T6: 钩子入口

- Objective: 按 PD6 实现 `sn-experience hook`。
- Depends on: T3
- Affected components: 新建 `sn_experience/hooks.py`、`scanner.py`（新增 `redact`）、`cli.py`、新建 `tests/test_hooks.py`（固定负载样本放在 `tests/fixtures/hooks/<host>/`，样本中不含真实路径）。
- Changes: 分项如下。
  - 实现事件归一化（四个宿主）、注入文本（含固定指令的截断规则）、事件追加、会话记录 upsert、`workspace.json` 更新、检索库同步、保留期清理、时限、错误日志。
  - 钩子路径不导入网络相关模块，只起 git 子进程。
- Outputs: 钩子模块与测试。
- Side effects: none（测试用临时数据目录）。
- Required authorization: 同 T1。
- Authorization provenance: not-granted-by-plan
- Preconditions: T3 完成。
- Recovery/readback: 测试回读事件文件、会话记录、`workspace.json`。
- Completion evidence: 分项如下。
  - 失败开放用例全部退出码为 0：数据目录不可写、stdin 不是合法 JSON、锁被占用、超时。
  - 注入文本不超过 1,500 字符，且包含 DESIGN §7.1 的四部分。
  - 同一会话两次 stop 只留一节记录。
  - 凭据样本在事件文件里已被替换。
  - 本机测得 session-start 的 p95 小于 300 ms，其它事件小于 150 ms，数字记入测试输出。
- Acceptance: AC5
- Verification: V5
- Parallelizable: yes（与 T4 并行）

### T7: 工具层与 MCP 服务

- Objective: 按 PD1、PD7 实现 `tools.py`、`sn-experience mcp` 与 `sn-experience tool list|call`。
- Depends on: T3, T6
- Affected components: 新建 `sn_experience/tools.py`、`sn_experience/mcp.py`、`cli.py`、新建 `tests/test_tools.py`、`tests/test_mcp.py`（录制的 JSON-RPC 往返）。
- Changes: 分项如下。
  - 5 个工具的 inputSchema 与处理函数；协议握手与版本协商；错误码（-32601、-32602）；工具错误以 `isError` 返回。
  - `remember` 的 user 引文校验读取 T6 的事件文件。
  - CLI 桥 `tool call` 遵循写命令约定：默认只预览，`--allow-write` 才写。MCP 调用由模型发起，直接写入，与 DESIGN §7.2 一致。
  - 写入一律走 `Store.apply`。
- Outputs: MCP 服务与 CLI 桥；测试。
- Side effects: none（测试用临时数据目录）。
- Required authorization: 同 T1。
- Authorization provenance: not-granted-by-plan
- Preconditions: T3、T6 完成。
- Recovery/readback: 测试回读写入文件与回执。
- Completion evidence: 协议测试覆盖 initialize（含不支持的版本）、tools/list、tools/call 正常与错误、未知方法；5 个工具对构造数据的用例通过；`save_method` 的 hash 冲突返回 conflict；没有引文时 user 记忆被拒。
- Acceptance: AC6
- Verification: V6
- Parallelizable: no

### T8: Claude Code 与 Codex 共用插件

- Objective: 按 PD8 建好 `adapters/.claude-plugin/marketplace.json` 与 `adapters/agent-plugin/`，并写安装说明。
- Depends on: T6, T7
- Affected components: `adapters/.claude-plugin/marketplace.json`、`adapters/agent-plugin/**`、`adapters/README.md`、新建 `sn_experience/tests/test_adapters.py`（静态检查）。
- Changes: 分项如下。
  - 写两份清单、两份钩子文件、两份 MCP 配置。
  - 静态测试检查：JSON 合法；每条钩子命令都是 `sn-experience hook <event> --host <h>` 的一行调用；插件目录内没有 `hooks/hooks.json`、`.mcp.json`、README；不含绝对路径。
- Outputs: 插件目录、市场清单、README、静态测试。
- Side effects: none（不安装）。
- Required authorization: 同 T1。
- Authorization provenance: not-granted-by-plan
- Preconditions: T6、T7 的命令行接口已定型。
- Recovery/readback: `claude plugin validate adapters/agent-plugin` 只做读取校验。
- Completion evidence: `claude plugin validate` 通过；静态测试通过；`privacy-check` 通过。
- Acceptance: AC7
- Verification: V7
- Parallelizable: yes（与 T9、T10 并行）

### T9: Pi 扩展

- Objective: 按 PD9 建好 `adapters/pi`。
- Depends on: T6, T7
- Affected components: `adapters/pi/package.json`、`adapters/pi/index.ts`、`adapters/README.md`（Pi 一节）、`tests/test_adapters.py`（静态检查：只调用 `sn-experience`、超时与吞错存在、不含绝对路径）。
- Changes: 实现事件到 `hook` 的转发、sections 注入、`registerMcpServer` 及其兜底、本人输入的 source 标注。不引用 hermes 的任何文件，hermes 只作写法参考。
- Outputs: Pi 包目录与说明。
- Side effects: none（不安装）。
- Required authorization: 同 T1。
- Authorization provenance: not-granted-by-plan
- Preconditions: T6、T7 完成。
- Recovery/readback: 把 `SN_EXPERIENCE_HOME` 指向临时目录，用 `pi -e ./adapters/pi` 以不发提示的非交互方式（先看 `pi --help` 确认可用的模式，例如 RPC）临时加载，确认扩展没有加载错误。这一步不调用模型、不写 Pi 设置、不碰真实数据目录；找不到非交互方式时，加载验证顺延到 T14、T15。
- Completion evidence: 静态测试通过；临时加载没有报扩展错误，或已注明顺延到 T14。
- Acceptance: AC7
- Verification: V7
- Parallelizable: yes（与 T8、T10 并行）

### T10: OpenCode 插件

- Objective: 按 PD9 建好 `adapters/opencode`。
- Depends on: T6, T7
- Affected components: `adapters/opencode/package.json`、`adapters/opencode/server.ts`、`adapters/README.md`（OpenCode 一节）、`tests/test_adapters.py`。
- Changes: 实现会话级缓存的注入、prompt、工具和 idle 的转发、child 标注、`mcp.transform` 及其兜底。
- Outputs: OpenCode 插件目录与说明。
- Side effects: none（不安装）。
- Required authorization: 同 T1。
- Authorization provenance: not-granted-by-plan
- Preconditions: T6、T7 完成。
- Recovery/readback: 静态测试；加载验证放在 T14（安装）和 T15（真实会话）。
- Completion evidence: 静态测试与 `privacy-check` 通过。
- Acceptance: AC7
- Verification: V7
- Parallelizable: yes（与 T8、T9 并行）

### T11: wb-* SKILL.md 可选指引

- Objective: 7 个 SKILL.md 各有一句统一的可选指引。
- Depends on: T1, T7
- Affected components: `skills/wb-*/SKILL.md`（7 个）。
- Changes: 分项如下。
  - wb-plan、wb-repo、wb-research、wb-work：把现有那句里「可用 `sn-experience search ...`」的部分换成统一指引。
  - wb-git、wb-instruction、wb-naming：在引用或参考小节加同一句。
  - 指引大意：环境中有 sn 的 MCP 服务时，开始前用 `search` 按本 Skill 名检索本人偏好与相关个人方法；只有 CLI 时用 `sn-experience search --query <词> --skill <本 Skill>`；都没有就按公共内容执行；检索结果只是参考，不改变本 Skill 的流程契约。
  - 不改 frontmatter、流程、规则和权限。
- Outputs: 7 个 SKILL.md 的一句改动。
- Side effects: none
- Required authorization: 同 T1。这只是 ROADMAP 已列明的一句人工补充，不是 Skill 生命周期改动；要改别的内容，须转交 Skill 生命周期负责方。
- Authorization provenance: not-granted-by-plan
- Preconditions: T7 的工具名和 `--skill` 参数已定型。
- Recovery/readback: `git diff skills/*/SKILL.md` 应该只有这一句。
- Completion evidence: 7 个 Skill 各自的测试通过；`test_skill_layout` 通过；diff 每个文件只有 1–2 行。
- Acceptance: AC8
- Verification: V8
- Parallelizable: yes（与 T8–T10 并行）

### T12: 个人方法的归位

- Objective: 在数据目录内完成不涉及 Git 的归位：按 PD11 把合并组 12 拆成两篇，确认 7 篇个人方法与 15 项补导入的去向。
- Depends on: T5, T7
- Affected components: `~/.sn/experience/methods/personal/operations/`、`receipts/`。
- Changes: 分项如下。
  - 如果确认拆分：执行者从现有正文整理出两篇 Method JSON。原步骤 1–7 加相关陷阱，成为「安装时禁用资源」；原步骤 8–10 加相关陷阱，成为「只更新本项目的包」。
  - 写入方式：先用 `sn-experience tool call save_method --host import` 预览，确认后加 `--allow-write`；旧那篇用新内容更新（带 expected_hash），新那篇用 `missing` 新建。
  - 核对迁移回执：其余 6 篇已在 `methods/personal/`，`legacy-project-memory-migration` 已归档。
- Outputs: 个人方法的最终状态与回执。
- Side effects: 写本机个人数据目录（经回执，可以按 hash 回退）。
- Required authorization: 拆分已按 PD11 确认；用户在预览后同意写入。
- Authorization provenance: not-granted-by-plan
- Preconditions: T5 完成，T7 的 `save_method` 可用。
- Recovery/readback: `sn-experience read` 回读两篇的全文与 validity。
- Completion evidence: 两篇（或保持一篇）的 validity 正常；回执 complete。
- Acceptance: AC9
- Verification: V9
- Parallelizable: yes（与 T13 的审阅包准备并行）

### T13: 公共方法归位与复查（检查点，写 Git 工作区）

- Objective: 完成 ROADMAP 列出的公共方法归位，并按补充决定复查 46 篇公共方法。所有 Git 写入都经本人审阅。
- Depends on: T1, T3, T5
- Affected components: 新建 `sn_experience/migrations/placement.py` 与 `cli.py` 中的 `place-methods`、新建 `tests/test_placement.py`、`skills/wb-git/references/methods/`（新建）、`skills/wb-work/references/methods/`、`skills/wb-work/assets/project-agents/`（新建）、其它 Skill 的 `references/methods/`（复查后的匿名化或要点并入）、各 INDEX.md；数据目录 `archive/placement-review-<日期>.md`、`archive/placed-<时间>/`、`receipts/`。
- Changes: 分项如下。
  1. 实现 PD11 的命令与测试：构造数据覆盖预览、发布检查命中就停止、写入、重跑幂等、个人副本归档。
  2. 准备审阅包（在数据目录），包含：
     - `git-fast-forward-recovery`、`git-merge-preserve-local-commits`、`recover-managed-git-worktree-changes` 转为 wb-git 公共方法。
     - `execution-and-delivery` 转为 wb-work 公共方法，并入 hermes-operations 正文的要点。
     - `project-agents-template-and-generation` 改写成不依赖 `/hermes agents`、只在用户明确要求时生成或优化 AGENTS.md 的方法；两个模板从 hermes 包里只读复制并做扫描。
     - 把 hermes-documentation 正文整理成一篇 wb-work 方法。
     - hermes-planning、research、engineering、investigation 四份正文逐条列出仍然成立的要点，并给出拟并入的方法；原文取自 `archive/hermes-*.tar.gz`。
     - governance 只作设计参考，不入库。
     - 46 篇公共方法里的账号名清单：文件、行、原文、占位符。
  3. 用户审阅，产出 decisions 文件。
  4. `place-methods` 先预览、再 `--allow-write`。
  5. `make test`。
- Outputs: 公共方法与 INDEX.md 的改动（未提交）；审阅包、回执、归档。
- Side effects: 写仓库工作区里的 `skills/*/references/methods/`、`skills/wb-work/assets/`；写数据目录。不提交、不推送。
- Required authorization: 匿名化规则已按 PD11 确认；用户逐项确认审阅包中的具体清单，并同意执行 `--allow-write`。
- Authorization provenance: not-granted-by-plan
- Preconditions: T5 完成（staging 已在 `methods/personal/`）；`private-terms.txt` 已经包含所有已知的私有词；`git status` 中只有本任务的文件。
- Recovery/readback: 分项如下。
  - Git 部分：`git diff --stat` 回读，必要时 `git checkout -- skills/` 还原。
  - 数据部分：按回执把 `archive/placed-*` 移回。
- Completion evidence: 分项如下。
  - diff 只涉及已批准的文件。
  - `privacy-check`、`methods-index --check` 通过。
  - `methods.inspect` 对所有公共方法不报「正文在受控写入之外被修改」。
  - 被转为公共方法的个人副本已归档。
- Acceptance: AC9
- Verification: V9
- Parallelizable: no

### T14: 本机安装到四个工具（检查点）

- Objective: 把 sn-experience 与三个适配层装到本机四个工具，并让 Pi 能看到 wb-*。
- Depends on: T5, T8, T9, T10
- Affected components: 分项如下。
  - uv tool 环境（`make install`）。
  - Claude：插件与市场设置。
  - Codex：`~/.codex/config.toml` 的 marketplace、plugin、hooks 信任记录（由 Codex 自己写）。
  - Pi：`~/.pi/agent/settings.json` 的 `packages` 和 `skills`。
  - OpenCode：`~/.config/opencode/plugins/sn-experience` 软链。
- Changes: 分项如下。
  - 依次执行 `make install`；Claude 两条安装命令；Codex 两条安装命令；`pi install <仓库>/adapters/pi`；OpenCode 软链。
  - 按 PD12 修改 Pi 的 `skills`，改前备份原文件到数据目录 `archive/`。
  - 用户在 Codex 新会话的 `/hooks` 中批准 5 个 handler。
  - 实测 Codex 改动插件后的更新流程，写进 `adapters/README.md`。
- Outputs: 已安装状态；README 中的更新与卸载流程。
- Side effects: 修改用户在四个工具里的配置（可按 README 卸载撤销）。不碰工具自带的记忆，不碰 AGENTS.md / CLAUDE.md，不碰 hermes。
- Required authorization: 用户确认开始安装；Codex 钩子由用户本人批准。
- Authorization provenance: not-granted-by-plan
- Preconditions: T5 已完成，确保钩子写入的是新布局；`sn-experience doctor` 通过；`which sn-experience` 有结果。
- Recovery/readback: 分项如下。
  - 回读：`claude plugin list`、`codex plugin list`、`pi list`、`ls -l ~/.config/opencode/plugins/`。
  - 撤销：`claude plugin uninstall`、`codex plugin remove`、`pi remove`、删软链、还原 Pi 设置备份。
- Completion evidence: 四个列表命令都显示 sn-experience 已安装或已启用；Pi 设置的 diff 只有约定的那几行。
- Acceptance: AC10
- Verification: V10
- Parallelizable: no

### T15: 四个工具的真实会话验收

- Objective: 每个工具跑一次真实会话，按 AC10 逐项确认；实测 OpenCode 的 wb-* 去重与 Pi 的 wb-* 可见性。
- Depends on: T11, T14
- Affected components: 一个专用验收工作区，例如新建一个含 Git 仓库的临时目录，再在其中创建一个子目录；数据目录里的 `events/`、`workspaces/`、`receipts/`。
- Changes: 每个工具在验收工作区里依次做下面的事：
  1. 启动会话。
  2. 问模型「sn 注入说明里本工作区有几条笔记」，以此确认注入可见。
  3. 让模型调用 `search` 检索一个预先放好的个人记忆词，再调用 `remember` 存一条 workspace 记忆。
  4. 改一个文件并运行一条命令，然后结束会话。
  - 另外：在子目录启动一次 Claude 会话，确认生成的是独立工作区；在 OpenCode 中执行 `opencode api skill.list`，或在 TUI 输入 `/skills`（不发提示），统计 wb-* 的数量，再加上 `OPENCODE_DISABLE_CLAUDE_CODE_SKILLS=1` 对照一次，测完运行 `opencode service stop`；在 Pi 中查看启动诊断与 `/skill:` 列表。
- Outputs: 数据目录里的验收记录 `archive/acceptance-phase-1-<日期>.md`，写明每个工具实际看到的 MCP 工具名、注入是否可见、会话记录位置、耗时。
- Side effects: 产生模型调用，用的是用户自己的工具订阅；在验收工作区写文件；写数据目录。
- Required authorization: 用户同意运行四次真实会话。
- Authorization provenance: not-granted-by-plan
- Preconditions: T14 完成；Codex 钩子已批准；验收工作区里没有敏感内容。
- Recovery/readback: 分项如下。
  - 回读 `events/<host>/<session-id>.jsonl`、`workspaces/<key>/sessions/<年月>.md`、`workspace.json`、回执。
  - 有失败的工具时，在验收记录里写明原因，按 Plan correction 规则处理，不改设计。
- Completion evidence: 验收记录中四个工具的各项都有证据；OpenCode 里 wb-* 计数为 7；Pi 里 wb-* 可见；如果 `+path` 不能覆盖排除，按 PD12 的 Consequences 记录并请用户选备选方案。
- Acceptance: AC10, AC12
- Verification: V10, V12
- Parallelizable: no

### T16: 文档与 ROADMAP 收尾

- Objective: 让文档与实现一致，并更新交接状态。
- Depends on: T12, T13, T15
- Affected components: `AGENTS.md`、`README.md`、`docs/DESIGN.md`、`docs/ROADMAP.md`、`adapters/README.md`。
- Changes: 分项如下。
  - `AGENTS.md`：删除「过渡期 apply 写 Git」的说明；数据归属改为个人方法与工作区笔记；Skill 登记的说法改为 `skills` 登记表；适配层一行从「P2 起」改为现状。
  - `README.md`：组成、分类表、数据落点、写入流程、命令清单。
  - `DESIGN.md`：只修正事实，记入 §6 与 §12，不改决策：SessionEnd 时限、Codex 的复制与重新批准、两边的 MCP 工具名、每个宿主各一份钩子和 MCP 配置、Pi 的 skills 排除、OpenCode 去重的实测结果。
  - `ROADMAP.md`：第 1 项改为 ✅，附验证证据；提交号由用户提交后补；「当前状态」里「用户级投影」一行补上 Pi 的发现。
- Outputs: 文档改动（未提交）。
- Side effects: none
- Required authorization: 同 T1。
- Authorization provenance: not-granted-by-plan
- Preconditions: T12、T13、T15 完成。
- Recovery/readback: `git diff --stat`；`privacy-check`。
- Completion evidence: `make test` 通过；`git status --short` 只列出本任务的文件。
- Acceptance: AC11, AC12
- Verification: V11, V12
- Parallelizable: no

## Dependencies

```text
T1 ─┐
T2 ─┴─ T3 ─┬─ T4 ── T5 ─┬─ T12 (also T7)
           │            ├─ T13 (also T1, T3)
           │            └─ T14 (also T8, T9, T10) ── T15 (also T11) ─┐
           └─ T6 ── T7 ─┬─ T8 ┐                                      ├─ T16 (also T12, T13)
                        ├─ T9 ┼─ T14
                        ├─ T10┘
                        └─ T11 (also T1)
```

- 检查点：T5（真实迁移）、T12（改个人方法）、T13（写公共方法）、T14（改工具配置）、T15（真实会话）这五处，必须先回读证据并得到用户确认，才能执行有副作用的步骤。其余任务按依赖连续推进。
- 可以并行：T1 与 T2；T4 与 T6、T7；T8、T9、T10、T11；T12 与 T13 的审阅包准备。

## Acceptance Criteria

- AC1: 配置 v2 生效：documentation、operations 归 wb-work；governance 没有 Skill；wb-docs、wb-ops、sn-learning 不再出现在配置和代码中；7 个 wb-* 都已登记；Skill 目录规范测试通过。
- AC2: 契约 v2 生效：v2 示例校验通过；scope 为 global 或 repo 的提案被拒；Git 中 v1 元数据的公共方法可读；不存在任何能让 `apply` 写到数据目录以外的代码路径，有测试证明。
- AC3: 工作区：同一物理目录（含经软链进入）得到同一 key；不同目录、子目录得到不同 key；`workspace.json` 有 PD2 列出的字段并随会话更新；检索只返回个人、公共和当前工作区的内容。
- AC4: 迁移：构造数据测试覆盖预览不写、执行、重跑 nothing-to-do、中断续行、冲突停下；真实数据迁移的回执 complete，旧目录进了归档而不是被删除，打包快照存在；从迁移目标目录检索，能命中迁移过来的方法与记忆。
- AC5: 钩子：在所有失败场景下退出码为 0，并在时限内结束；注入不超过 1,500 字符且包含四部分；事件已脱敏；会话记录 upsert 幂等；钩子路径没有网络或模型调用。
- AC6: MCP：协议一致性测试通过；5 个工具在构造数据上行为正确；没有匹配引文的 user 记忆被拒；hash 不一致时返回 conflict；所有写入都留有回执且位于数据目录。
- AC7: 适配层：`claude plugin validate` 通过；静态测试证明钩子都是一行转调、插件目录里没有默认文件名、不含绝对路径；Pi 扩展与 OpenCode 插件加载时没有报错（临时加载，或在 T14 安装后检查）。
- AC8: 7 个 SKILL.md 各含一句可选指引，description 与流程未变，各 Skill 测试通过。
- AC9: 方法归位：
  - 公共部分的改动只限于审阅批准的清单；`privacy-check` 与 `methods-index --check` 通过；所有公共方法的 `body_hash` 一致。
  - staging 已清空，原内容已转为个人方法或公共方法，已转为公共方法的个人副本已归档。
  - 合并组 12 与匿名化都按确认的结论执行；15 项补导入按目录处理完毕。
- AC10: 四个工具的真实会话中，注入可见、MCP 的 search 和 remember 可以调用、会话记录写进对应工作区的会话文件；子目录启动的会话是独立工作区；OpenCode 中 wb-* 只出现 7 个；Pi 中 wb-* 可见（`+path` 不能覆盖排除时，按 PD12 的 Consequences 处理）。
- AC11: 文档与实现一致，`make test` 通过，`git status` 只含本任务的文件，没有任何提交或推送。
- AC12: 约束守住：
  - hermes 目录与 `policy.json` 未变。
  - sn-runtime、sn-workbench 的 `git status` 与开始前相同。
  - 工具自带的记忆文件，以及各仓库的 AGENTS.md / CLAUDE.md 都未被本项目写入。

## Verification Strategy

- V1 (AC1): `make test` 中的配置校验用例和 `test_skill_layout`；`sn-experience categories` 的输出；`grep -rn "wb-docs\|wb-ops\|sn-learning" configs sn_experience` 无结果。
- V2 (AC2): 契约测试（v2 示例正例、v1 scope 反例、读取 v1 方法元数据）；一条测试构造指向 `skills/` 的写入目标，断言 `ContractError`。
- V3 (AC3): 工作区单元测试（软链、子目录、主目录、非 Git 目录、`workspace.json` 字段）；检索测试在两个工作区中各放内容，断言互不可见。
- V4 (AC4): 
  - 迁移测试套件（构造数据目录加只读假 sessions.db）。
  - 真实执行后检查：回执状态；重跑输出；`ls archive/`；用 `sn-experience search --cwd` 抽查 3 个工作区；对比迁移前后 `find methods memory workspaces -name '*.md' | wc -l` 的总数守恒（迁入数 + 归档数 = 原数）。
- V5 (AC5): 钩子测试套件（各宿主的固定负载、失败开放、截断、脱敏、upsert）；性能测试循环 50 次，记录 p95；审查 `hooks.py` 的 import 清单。
- V6 (AC6): `tests/test_mcp.py` 的录制往返；`tests/test_tools.py` 的行为用例；回执 schema 校验。
- V7 (AC7): `claude plugin validate adapters/agent-plugin`；`tests/test_adapters.py`；按 T9 的方式临时加载 Pi 扩展（或在 T14 安装后检查加载诊断）。
- V8 (AC8): `git diff --stat skills/*/SKILL.md`；`make test` 中的各 Skill 测试。
- V9 (AC9): `tests/test_placement.py`；`place-methods` 的预览与回执；`make test`（`privacy-check`、`methods-index --check`）；脚本遍历公共方法，执行 `methods.inspect` 并断言没有 body 不一致；`ls ~/.sn/experience/methods/staging` 不存在或为空。
- V10 (AC10): T15 的验收记录，逐个工具列出：注入可见的问答截图或原文、MCP 调用的工具名与返回、`sessions/<年月>.md` 中对应 session id 那一节、`events/<host>/` 中的文件；OpenCode 的 skill 列表计数；Pi 的 `/skill:` 列表。
- V11 (AC11): `make test`；`git status --short`；`git log origin/main..HEAD` 为空（没有新提交）。
- V12 (AC12): 开始前和结束后各记一次：hermes 目录与 `policy.json` 的 `find ... -newer` 和 sha256；sn-runtime、sn-workbench 的 `git status --short`；`~/.claude/projects/*/memory`、`~/.codex/memories` 等工具自带记忆目录中由本项目写入的文件数为 0（按修改时间比对）。

## Risks

- Codex 插件任何文件改动都要重新批准钩子：插件目录保持精简稳定，说明文档放在插件目录外；T14 实测更新流程。
- `sn-experience` 不在钩子环境的 PATH 上（例如 Claude 桌面应用的环境变量和终端不同）：命令带 `|| true` 失败开放；T15 验证；README 写明排查办法。
- SessionEnd 预算很紧（Claude 共用 1.5 s；Codex 默认 1 s，又要先启动登录 shell）：session-end 只追加事件；会话记录在 stop 时就写好。
- OpenCode 的 `context` 钩子、`instructions.entry`、`experimental.idle` 只有源码证据，其中部分标为 experimental：先用文档里有的 `session.idle`，备选写进 PD9，T15 实测。
- Pi 的 `registerMcpServer` 必须设 `exposure: direct`，否则模型看不到工具：T15 确认；兜底用 `registerTool` 桥接。
- MCP 进程的 cwd 不一定等于会话目录：按 PD7 的顺序确定工作区，T15 记录每个工具的实际情况。
- 第一期把 Claude、Codex、OpenCode 的输入都当作强认定，定时任务、子代理回报可能混进来：只影响 `remember(target=user)`，而且需要模型主动引用原文；过滤规则在第二期补。
- Pi 中 hermes 和 sn 同时注入，有重复上下文：第一期接受，第二期退役 hermes 时消除。
- 迁移时多候选 key 选错目录：预览里列出每个 key 的候选和会话数，T5 由用户确认，decisions 文件可以改派。
- 大小写不同的路径会产生多个工作区（macOS）：作为已知限制记入 DESIGN §12。
- 公共方法的匿名化可能削弱方法的可读性：只替换账号和组织部分，工具官方包名保留，逐条审阅。

## Assumptions

- A1：Codex 的 SessionStart 输出格式与 Claude 的 `hookSpecificOutput.additionalContext` 兼容。如果不兼容，T6 按 Codex 文档调整输出分支，不影响其它任务。
- A2：OpenCode 的 Bun 运行时支持 `node:child_process.spawn`。如果不支持，T10 改用 `Bun.spawn`，接口不变。
- A3：hermes 的 `sessions.db` 可以用 `immutable=1` 只读打开，而且内容在 2026-12-18 冻结后不再变化。如果打不开，T4 改读 `archive/hermes-*.tar.gz` 快照里的同一个文件。

## Handoff

- Review status: PASS
- Start with: T1, T2（可以并行）
- Fixed decisions: DESIGN D1–D11；ROADMAP「已定决策」（含 2026-12-21 补充的两条：46 篇公共方法继续公开、wb-* 前缀不改）；本计划 PD1–PD12（其中 PD1、PD11、PD12 由用户于 2026-12-21 确认）。
- Remaining assumptions: A1, A2, A3
- Do not redesign: 分项如下。
  - 工作区按物理路径、父子目录相互独立。
  - 自动流程只写数据目录，`apply` 不写 Git。
  - 适配层只做四件事、钩子一行转调、Skill 不放进插件。
  - 证据只来自钩子事件。
  - 第一期不调用模型。
  - 公共方法只经 T13 的审阅流程写入。
  - 不改 hermes 和其它仓库。
  - 不提交、不推送。
- Plan correction: 实施中发现事实与本计划冲突时（例如某个工具的 API、负载或时限与 Research Findings 不符），停止受影响的任务，在数据目录或本计划中记下证据，回到规划阶段更新本计划，再从最早失效的任务继续。不得静默改变目标或绕过检查点。
