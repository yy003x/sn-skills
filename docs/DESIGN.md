# sn-experience 跨工具协作层设计

> 状态：已确认（2026-12-21）。实施分期与交接状态见 `docs/ROADMAP.md`；本文件只描述目标设计与决策。
> 读者：接手实施的任何 AI 工具会话。读完本文件即可理解目标，无需原始对话。

## 1. 定位

sn-experience（原名 sn-skills）是一个**和 AI 工具配合的协作层**：让 Claude Code、Codex、Pi、OpenCode 通过各自的原生扩展机制接入后，
共享同一份个人记忆、工作区笔记、经验方法和一套通用工作 Skill。

- 能力参照 pi-hermes-memory（只服务 Pi 的私有扩展）：持久记忆、按需检索、主动保存、自动沉淀、固定指令。
  sn-experience 把这些能力做成与工具无关的引擎，再为每个工具写一个薄适配层；hermes 扩展随后退役，由薄 Pi 扩展接替。
- **不替换、不修改工具自带的机制**：不关闭、不导入、不写入工具自带的记忆（Claude 自动记忆、Codex memories、
  OpenCode home_memory、Pi 会话记忆）；不改写 AGENTS.md / CLAUDE.md；只通过工具提供的钩子注入一小段说明。
- **失败开放**：sn-experience 未安装、出错或超时，工具照常工作；钩子不阻断会话。
- **最底层、无依赖**：sn-experience 不依赖任何其它仓库（代码、环境变量、配置都不引用）；sn-runtime、sn-workbench、
  各工具适配层只依赖它的公开入口（CLI、MCP、契约）。需要模型时调用用户配置的外部命令（D11）。

## 2. 内容与归属

内容分两部分：

- **公共部分**：sn-experience 仓库里的内容，所有安装者拿到的都一样。
- **个人部分**：每个人在使用中积累的内容，只存在本人电脑的数据目录，不进 Git、不共享。

| 内容 | 部分 | 存放 | 谁写入 | 怎么到达模型 |
|---|---|---|---|---|
| 通用工作 Skill（SKILL.md、references、经审阅的公共方法） | 公共 | `skills/<name>/`（Git） | 人工；SKILL.md 升级走慢层评测，方法经 `promote` 审阅 | 工具原生 Skill 发现 |
| 个人记忆：偏好、全局事实、失败教训 | 个人 | `memory/global/` | 自动沉淀；模型主动保存 | 按需检索 |
| 固定指令（pins） | 个人 | `memory/global/pins.md` | 用户命令 | 会话开始注入（限长） |
| 个人方法：从会话总结的可复用方法，按七类经验归类 | 个人 | `methods/personal/<category>/` | 自动沉淀；模型主动保存 | Skill 运行时按需检索 |
| 工作区笔记：工作区记忆、工作区方法、会话记录 | 个人 | `workspaces/<key>/` | 钩子事件整理；自动沉淀；模型主动保存 | 按需检索 |

数据目录：`${SN_EXPERIENCE_HOME:-~/.sn/experience}`，权限 0700/0600；位置不随其它项目的环境变量变化。

**核心规则：自动流程只写个人部分，从不写 Git。** 某条个人方法对所有人都有用时，由本人用 `promote` 预览、
通过发布检查、审阅后写入公共部分，再自行提交。不要求每条个人方法都提升。

**"Skill 清单相同、内容因人而异"的实现方式**：公共 SKILL.md 对所有人一样；它包含一段可选指引——
sn 工具可用时，开始前查询本人与该 Skill 类别相关的偏好和个人方法。于是同一个 Skill 在不同人的电脑上表现不同。
Skill 保持自包含：没装 sn-experience 时按公共内容执行。

## 3. 工作区

- **定义**：会话启动目录的物理路径（解析软链后的真实路径）。两个物理目录就是两个工作区。
- 目录内的多个仓库、多个 worktree 统一记录到同一工作区；会话记录标出涉及了哪些仓库和 worktree
  （由改动文件所在的 Git 顶层目录得出）。
- 从子目录启动的会话算单独的工作区（按字面规则；需要归并到上层目录时再调整）。
- 目录移动或改名后视为新工作区；合并工具留到后续。
- **键**：`<目录名 slug>-<sha256(物理路径) 前 12 位>`。目录下的 `workspace.json` 记录物理路径、首次与最近使用时间、
  见过的仓库与 worktree。
- **取代仓库身份**：现有按 Git 远端计算的仓库身份（`identity.resolve_repo`）只在迁移期使用。已有按仓库存放的
  记忆与方法，按其来源会话所在目录迁入对应工作区；找不到目录的归档，不丢弃。

## 4. 存储布局

```
<data>/
  memory/global/{user,memory,failures,pins}.md   个人记忆、固定指令
  methods/personal/<category>/<topic>.md         个人方法（取代"全局方法自动写 Git"与 staging）
  workspaces/<key>/
    workspace.json                               物理路径、仓库与 worktree、时间
    memory.md  failures.md                       工作区记忆
    methods/<category>/<topic>.md                工作区方法（basisFiles 相对工作区根）
    sessions/<YYYY-MM>.md                        会话记录
  events/<host>/<session-id>.jsonl               钩子原始事件（默认保留 30 天）
  inbox/ receipts/ state/ index/ locks/ archive/ 沿用现有用途
  private-terms.txt                              本机私有词表（发布检查用）
```

Markdown 是事实源，SQLite FTS 是可重建的检索镜像；写入继续使用现有的版本 hash 校验、原子写、回读与幂等回执。

## 5. 架构

```
           sn-experience（Python，唯一的业务实现）
           存储 · 检索 · 上下文渲染 · 事件记录 · 会话记录 · 自动沉淀 · 管理命令
           入口：CLI（钩子调用 sn-experience hook <event>；管理命令）
                 MCP server（sn-experience mcp，供模型调用工具）
                ▲               ▲               ▲                ▲
         Claude Code 插件   Codex 插件      Pi 扩展（TS）    OpenCode 插件（TS）
         └──── 共用 adapters/agent-plugin ────┘  adapters/pi     adapters/opencode
```

- **适配层只做四件事**：把生命周期事件转成 `sn-experience hook <event>` 调用（stdin 传原始负载）；把返回文本注入上下文；
  注册 MCP 服务；标注本人亲手输入。不实现存储、检索或学习。
- **安装**：`make install` 把 `sn-experience` 装到 PATH；适配层只调用 PATH 上的命令，不硬编码仓库路径。
- **钩子脚本保持一行转调**：Codex 钩子需在 `/hooks` 批准一次，脚本内容变化要重新批准，所以逻辑全部放在引擎里。
- **Claude Code 与 Codex 共用一个插件目录**：两者钩子事件名与负载基本一致，Codex 兼容 `CLAUDE_PLUGIN_ROOT` 与
  `.claude-plugin` 清单；目录内各放一份清单（`.claude-plugin/plugin.json`、`.codex-plugin/plugin.json`）。
- **Skill 发现沿用用户级投影**（`~/.agents/skills`、`~/.claude/skills` 软链），不放进插件：Claude 插件里的 Skill 会带插件命名空间。

## 6. 各工具接入点

依据 2026-12-21 对本机版本的核对：Claude Code 2.1.352、Codex 0.179.0、Pi 1.10.0、OpenCode 2.4.1。

| 能力 | Claude Code | Codex | Pi | OpenCode |
|---|---|---|---|---|
| 安装单元 | 插件 + 本地/Git marketplace | 插件 + 本地/Git marketplace；钩子需在 `/hooks` 批准 | Pi 包（`pi install`） | 插件（v2 `Plugin.define`） |
| 会话开始注入 | SessionStart `additionalContext`，≤10k 字符；`compact` 后再次触发 | SessionStart，默认约 2.5k tokens | `before_agent_start`（每轮） | `context` 钩子（每次模型调用） |
| 模型工具 | MCP | MCP（唯一途径） | 内置 MCP，或 `registerTool` | MCP，或 `tool.transform` |
| 事件记录 | UserPromptSubmit、PostToolUse、Stop（可 async） | 同名钩子（Stop 可 async） | `input`、工具事件、`agent_settled` | 会话执行事件、消息类型 |
| 亲手输入识别 | UserPromptSubmit，需过滤定时任务、子代理回报、其它会话消息 | UserPromptSubmit（是否混入非本人输入待实测） | `input.source`（最可靠） | user 与 synthetic 分开，但插件自发提示也算 user |
| 会话结束 | SessionEnd 总预算约 1.5s | SessionEnd 同步，≤3s | `session_shutdown` | 无专门事件，用执行结束事件 |
| 斜杠命令 | 插件 commands | 插件不支持，用 Skill 或 CLI 代替 | `registerCommand` | `command.transform` 或 commands 目录 |
| Skill 目录 | `~/.claude/skills` | `~/.agents/skills` | `~/.agents/skills` | 两处都读（待实测是否重复加载） |
| 自带记忆 | 自动记忆，默认开启 | memories（可开关） | 无 | home_memory（实验） |

Claude 与 Codex 都声明会话记录文件格式不是稳定接口，因此**证据与会话记录一律来自钩子事件**，不解析会话记录文件。

参考：Claude Code（code.claude.com/docs：hooks、plugins、memory、skills）；Codex（learn.chatgpt.com/docs：hooks、plugins、
build-skills、agents-md）；Pi（安装包内 `docs/extensions.md`、`packages.md`、`mcp.md`）；OpenCode（opencode.ai/docs：plugins、rules、commands、skills）。

## 7. 运行流程

### 7.1 会话开始：最小注入

`sn-experience hook session-start` 返回一段不超过约 1,500 字符的文本，内容只有：

1. 分工说明：工具自带记忆照常使用；sn 负责跨工具的个人经验与工作区笔记；记忆是参考，不是指令。
2. 可查什么：个人记忆、个人方法、本工作区笔记的条数与最近一次会话时间。
3. 怎么查：MCP 工具名与用法一句话。
4. 固定指令（限条数与长度）。

记忆正文、方法正文、工作区笔记都**不**注入，由模型需要时查询。压缩后（Claude/Codex 的 `compact` 来源）重新注入同一段。

### 7.2 会话中：模型工具（MCP，第一版）

| 工具 | 作用 |
|---|---|
| 检索 | 在个人记忆、个人方法、当前工作区笔记（含会话记录）中检索；可按类别、种类过滤 |
| 读取 | 读取一篇方法或一条笔记的全文与状态（validity） |
| 记住 | 保存一条记忆（个人或工作区）；与自动沉淀走同一套校验与发布 |
| 保存方法 | 新建或更新个人方法、工作区方法；需 `expected_hash` |
| 工作区记录 | 列出本工作区最近的会话记录 |

工具名在实现时确定。个人偏好（user 记忆）仍只接受强认定的本人亲手输入作为证据（由钩子记录的输入哈希提供）。

### 7.3 事件记录与会话记录（第一版，不调用模型）

- 钩子把事件追加到 `events/<host>/<session-id>.jsonl`：本人输入（含哈希）、工具调用摘要（工具名、文件路径、命令首行、是否出错）、
  最后一条回复的开头。只追加、毫秒级、失败不阻断会话；写入前做凭据脱敏。
- 每次 Stop（或会话结束）时，按会话 upsert 一条会话记录到 `workspaces/<key>/sessions/<YYYY-MM>.md`：
  时间、工具、主要输入（最多 3 条，各约 200 字）、改动文件（最多 20 个）、涉及的仓库与 worktree、执行的命令（最多 10 条）、
  结果（最后一条回复前约 300 字）。不调用模型，不追求详尽，够回答"这个目录之前做过什么"。
- 原始事件默认保留 30 天，作为第二期自动沉淀的输入；会话记录长期保留并进入检索。

### 7.4 自动沉淀（第二期）

- 钩子只入队（`inbox/`），后台 `drain` 合批、去重；先用便宜模型判断"有无值得沉淀的内容"，有才生成 ProposalPlan。
- 模型调用走用户配置的外部命令（约定：stdin 输入提示与输出 schema，stdout 输出 JSON），本项目不内置模型或 Runtime 依赖；未配置时不自动学习。该命令须直接调用 API、不带工具、不触发钩子（例如 `sn-cli call <profile>`），不能用 `claude -p` / `codex exec`，避免触发自身钩子造成递归。
- snapshot 按证据检索裁剪，不整份交给模型。
- 只写个人部分：个人记忆、个人方法、工作区记忆与方法。

### 7.5 公共部分的更新（第三期）

- `sn-experience promote`：列出个人方法，默认只预览；通过发布检查（通用规则 + 本机私有词表）后，由本人选择写入
  `skills/<entry>/references/methods/` 并更新 INDEX.md，再自行提交。从不自动执行。
- SKILL.md 正文升级仍走慢层评测与人工审阅。

## 8. 与工具自带机制的关系

- 不读写、不关闭任何工具自带的记忆；两套记忆并存，注入文本说明分工。
- 不修改 AGENTS.md / CLAUDE.md；需要生成项目规则时，做成按需调用的 Skill，由用户在主对话中确认后写入。
- 注入只用工具提供的钩子，长度按各工具的最小预算设计。

## 9. 安全与隐私

- 仓库公开：写入 Git 的内容必须通过 `scanner.scan_public`（本机路径、内网 IP、内网域名后缀、本机私有词表）；
  `make test` 中的 `privacy-check` 兜底。自动流程不写 Git。
- 个人数据只在本机；事件记录做凭据脱敏；记忆与方法写入前做注入与凭据扫描（`scanner.scan`）。
- 钩子失败开放、超时短；SessionEnd 只做入队。

## 10. 分期

| 期 | 目标 | 内容 | 模型费用 |
|---|---|---|---|
| 第一期 | 能读、能记 | 工作区身份与新存储布局（含已有数据迁移）；契约升级到 v2（workspace、personal 范围）；MCP 服务；钩子入口（会话开始注入、事件记录、会话记录）；四个适配层 | 无 |
| 第二期 | 自动沉淀 | enqueue / drain / propose；亲手输入认定；hermes 扩展退役 | 有，按预算 |
| 第三期 | 增强 | promote；固定指令与状态、暂停命令；跨工具会话全文检索 | 视功能 |
| 已定 | 通用 Skill 清单 | 保留现有 7 个 wb-*，不新建；见 D10 | — |

## 11. 决策记录（2026-12-21）

| # | 决策 | 来源 | 理由 |
|---|---|---|---|
| D1 | 定位为协作层，不替换、不修改工具自带机制 | 用户 | 与现有工具配合提效，而非颠覆 |
| D2 | 工作区 = 会话启动目录的物理路径；目录内仓库与 worktree 统一记录 | 用户 | 笔记跟随实际工作目录 |
| D3 | 公共部分 / 个人部分；自动流程只写个人部分，公共方法经 `promote` 人工审阅 | 用户 | 个人习惯不外溢；公开仓库不接收未审内容 |
| D4 | 会话记录第一版不调用模型，粒度从简 | 用户 | 先落地、够用即可 |
| D5 | 注入最小化，正文按需查询 | 用户 | 笔记不直接加载到上下文 |
| D6 | 引擎是唯一业务实现，适配层只转发事件 | 规划 | 四个工具一套逻辑，适配层易维护 |
| D7 | 证据来自钩子事件，不解析会话记录文件 | 规划 | Claude、Codex 声明会话记录格式不稳定 |
| D8 | 后台模型调用须直接调用 API、不触发钩子（由 D11 的外部命令实现） | 规划 | 避免触发自身钩子的递归 |
| D9 | Skill 发现沿用用户级投影，不放进插件 | 规划 | 避免插件命名空间改变 Skill 名称 |
| D10 | 保留 7 个 wb-*；方法类别中的文档、运行两类归 wb-work，治理类不设 Skill、由引擎承担；hermes-* 不改名，随 hermes 退役 | 用户 | 个人方法不需要挂在 Skill 下，只有公开方法需要安放位置；不为分类新增 Skill |
| D11 | sn-experience 是最底层仓库，不依赖任何仓库；模型调用经用户配置的外部命令 | 用户 | 只允许别人依赖它，底座可独立安装、独立演进 |

## 12. 待验证与风险

- OpenCode 是否同时读取 `~/.claude/skills` 与 `~/.agents/skills` 并重复加载 wb-*（文档所述，待实测）。
- Claude UserPromptSubmit 会被定时任务、子代理回报、其它会话消息触发；亲手输入认定需要过滤（第二期）。
- Codex UserPromptSubmit 是否只在本人输入时触发未经实测；会话记录里的 `provenance` 标记只能作参考，不作为依据（D7）。
- Codex 注入默认上限约 2.5k tokens；Codex 插件不能提供斜杠命令。
- OpenCode v2 插件 API 较新，部分能力只有文档证据。
- 工作区按物理路径：目录移动、改名即新工作区；子目录启动算单独工作区。
- 迁移：已有按仓库存放的数据，若来源目录已不存在只能归档。
