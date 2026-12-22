# sn-experience 剩余落地计划（交接文档）

> 用途：任何 AI 工具的新会话读完本文件即可接着执行。先读 `AGENTS.md` 与 `docs/DESIGN.md`，再按下方顺序推进。
> 更新约定：每完成一项，在本文件把状态改为 ✅ 并写明提交号与验证证据；新增决策写进「已定决策」。

## 目标

Claude Code、Codex、Pi、OpenCode 通过各自的扩展机制接入同一个协作层，共享个人记忆、工作区笔记、个人方法和一套通用 wb Skill；
不替换、不修改工具自带机制。pi-hermes-memory 退役，由薄 Pi 扩展接替。sn-experience 是底座，sn-workbench 只做 UI 与 agent，作为消费方。
**目标设计见 `docs/DESIGN.md`**（2026-12-21 确认）；本文件只管分期、状态与交接。

## 当前状态（2026-12-21）

| 项 | 状态 | 证据 |
|---|---|---|
| 本仓库（原名 sn-skills）：wb-* Skill、`sn_experience` 引擎、schema、CLI | ✅ | 提交 d0cd4d7、06c8e5a；`make test` 128 条通过 |
| hermes 数据导入 | ✅ | 提交 2cada78；215 篇方法（46 篇全局进 Git），770 条记忆，0 错误 0 冲突；报告在 `~/.sn/experience/archive/hermes-import-*.json` |
| hermes 冻结 | ✅ | `~/.pi/agent/pi-hermes-memory/policy.json`：`reviewEnabled=false`、`memoryOverflowStrategy=reject`；快照 `~/.sn/experience/archive/hermes-*.tar.gz` |
| 用户级投影 | ✅ | `sn-experience project --allow-write`：`~/.agents/skills`、`~/.claude/skills` 各 7 个软链；Codex 经 `codex debug prompt-input` 实测可见，Pi / OpenCode 仅按源码核实发现目录 |
| sn-runtime 仓库改名 | ✅ | GitHub `yy003x/runtime` → `yy003x/sn-runtime`，本地 remote 已更新 |
| sn-runtime 收尾 | ✅ | 提交 584c1ba（仓库地址与 experience 目录归属）、6364eeb（归属改为 sn-experience，声明依赖方向），已推送 GitHub 与内网 GitLab |
| 仓库骨架整理 | ✅ | 提交 a69b67c、8c94b65、72f4f50：清除工作区中的内网信息并加发布检查（`scanner.scan_public`、`privacy-check`）；迁移代码移入 `sn_experience/migrations/`，`hermes_legacy` 改为可选；Skill 目录规范测试；Skill 测试改用独立解释器；`make install`；CI。`make test` 132 条通过 |
| 项目更名 | ✅ | sn-skills → sn-experience（与 CLI、包名、数据目录同名）；GitHub 仓库同步改名。远端：内网 GitLab 为主（拉取与推送），GitHub 只做同步推送；提交 8db3919 |
| 清除历史中的内网信息 | ✅ | 2026-12-21 改写全部历史（提交号已全部更新），所有历史版本与提交说明中内网域名、内网地址为 0；最新版本内容不变，已强制推送两个远端 |
| 跨工具协作层设计 | ✅ 已确认 | `docs/DESIGN.md`；四个工具的接入点按本机 Claude Code 2.1.352、Codex 0.179.0、Pi 1.10.0、OpenCode 2.4.1 核对 |

**关键缺口：还没有任何工具接入 sn-experience。** 只能手动 `sn-experience search` 检索。第一期完成后各工具能检索、主动保存并记录工作区会话；第二期完成后才自动沉淀。

## 已定决策（不要重新讨论）

- 定位为协作层：不读写、不关闭工具自带记忆（Claude 自动记忆、Codex memories、OpenCode home_memory、Pi 会话记忆），不改 AGENTS.md / CLAUDE.md，只经钩子注入短文本；sn-experience 不可用时工具照常工作（DESIGN D1）。
- 内容分**公共部分**（本仓库 Git：Skill 与经审阅的公共方法）和**个人部分**（`~/.sn/experience/`：个人记忆、个人方法、工作区笔记）。自动流程只写个人部分，从不写 Git；公共方法只经 `promote` 由本人审阅后进 Git（DESIGN D3，取代原「自动沉淀的全局方法直写 Git」）。
- 工作区 = 会话启动目录的物理路径；目录内的仓库与 worktree 统一记录；取代按 Git 远端计算的仓库身份（DESIGN D2）。
- 注入最小化：会话开始只注入说明、可查内容的条数与固定指令，正文按需查询（DESIGN D5）。
- 证据与会话记录来自钩子事件，不解析会话记录文件；Codex 用钩子（Stop 等），不用已被占用的 `notify`（DESIGN D7）。
- 命名 wb-*；sn-* 不进宿主发现，wb-* 做用户级投影，投影只写 `~/.agents/skills`（Pi、Codex 读）和 `~/.claude/skills`（Claude、OpenCode 读）；Skill 不放进插件（DESIGN D9）。
- `~/.sn/experience/` 归本项目；sn-runtime 不读写、不清理、不迁移它。
- hermes 由 `adapters/pi` 薄扩展接替，所有业务逻辑在 sn-experience；hermes-* 7 个 Skill 退役，数据已导入并归档。
- Skill 清单（DESIGN D10）：保留 7 个 wb-*，不新建 wb-docs、wb-ops 与治理 Skill。方法的文档、运行两类归 wb-work；治理类不设 Skill 入口，由 sn-experience 命令（promote、维护）与慢层承担；专项 Skill（如 wb-git）可经本人审阅存放公共方法。配置在第一期 v2 调整，删除未建的入口 wb-docs、wb-ops、sn-learning。
- hermes-* 不改名，第一期完成、hermes 退役时一并移除。
- sn-learning 不再是经验入口，与 sn-training（慢层）一起改为调用 sn-experience；sn-finalize 被取代（第二期 Claude 接入后退役）；sn-memory 代码并入引擎、Skill 退役。
- sn-model、sn-create-skill、sn-knowledge、sn-rules、sn-lifecycle、sn-cli-ops、sn-subagent 不变。
- ProposalPlan 只能改记忆和方法，不能改 SKILL.md；写入走 CAS + 原子写 + 回读 + 幂等回执（见 `sn_experience/store.py`）。
- 适配层统一调用 PATH 上的 `sn-experience`（`make install`，即 `uv tool install --editable`），不硬编码仓库路径；钩子脚本保持一行转调。
- sn-experience 是最底层仓库，不依赖任何仓库：不引用其它项目的代码、环境变量与配置，数据目录不跟随 `SN_CLI_HOME`；只允许别人依赖它的公开入口（DESIGN D11）。
- 钩子不同步调用模型；后台模型调用经用户配置的外部命令（直接调用 API、不触发钩子，如 `sn-cli call`），不用 `claude -p` / `codex exec`；未配置时不自动学习（DESIGN D8、D11）。
- 写入公开 Git 的内容必须通过发布检查（通用规则 + 本机 `private-terms.txt`）；仓库文件由 `make test` 中的 `privacy-check` 兜底。
- 已进 Git 的 46 篇公共方法继续保留为公共部分（2026-12-21）。方法归位时一并复查：合并组 12 是否拆分；公共方法中出现的公开 npm、GitHub 账号名倾向匿名化。
- wb-* 前缀不改（2026-12-21）。
- 第一期计划的三项待定问题按推荐确认（2026-12-21，详见 `docs/plans/phase-1.md` PD1、PD11、PD12）：
  - MCP 服务用标准库自行实现。
  - 合并组 12 拆为两篇个人方法；公共方法里个人或第三方的 npm scope、GitHub 账号替换为占位符，四个工具的官方包名保留。
  - Pi 保留对 `~/.agents/skills` 的排除，用 `+path` 精确加入 7 个 wb-*。

## 待办（按顺序）

### 0. 收尾 sn-runtime ✅
- 已完成，见「当前状态」。

### 1. 第一期：能读、能记（不产生模型费用）
设计依据：`docs/DESIGN.md` §3–§7.3。执行计划：`docs/plans/phase-1.md`（2026-12-21 确认并开始实施）。
进度（2026-12-22，未提交）已完成 T1 配置 v2、T2 契约 v2、T3 工作区与存储检索 v2，含存储边界、工作区身份、乱序记录、示例与检索的审查修复。
`make test` 通过 161 条测试，方法索引一致，公开发布检查无命中。实测在 10 个空工作区下重建索引，46 篇公共方法仅做 46 次类别解析。
真实数据仍是旧布局，T5 迁移之前 `search` 对真实数据无结果。下一步 T4（迁移命令与真实数据预览）。
- 契约升级到 v2：`repo` → `workspace`（物理路径键）；记忆与方法范围改为 `personal` / `workspace`；`apply` 不再写 Git。
- 工作区身份与存储布局（DESIGN §3、§4），含 `workspace.json`。
- 已有数据迁移（默认预览，`--allow-write` 执行，留回执）：仓库范围的记忆与方法按来源会话目录迁入工作区，找不到目录的归档；数据目录 `methods/staging/` 并入 `methods/personal/`；Git 中已有的公共方法不动。
- 钩子入口 `sn-experience hook <event> --host <h>`：会话开始最小注入、事件记录、会话记录 upsert；失败开放、时限短。
- MCP 服务 `sn-experience mcp`：检索、读取、记住、保存方法、工作区记录（DESIGN §7.2）。
- 适配层：`adapters/agent-plugin`（Claude Code 与 Codex 共用）、`adapters/pi`、`adapters/opencode`；附安装说明。hermes 在第二期前保持冻结。
- 各 wb-* 的 SKILL.md 人工补一句可选指引：sn 工具可用时先查本人偏好与相关个人方法。
- 方法归位（2026-12-21 已定，写 Git 的部分须过发布检查并经本人审阅）：
  - 暂存区 12 篇：`git-fast-forward-recovery`、`git-merge-preserve-local-commits`、`recover-managed-git-worktree-changes` → wb-git 公共方法；`execution-and-delivery` → wb-work 公共方法；`project-agents-template-and-generation` 改写为不依赖 `/hermes agents` 的按需方法，连同 hermes 包里的 `project-agents.template.md`、`project-agents.workflow.md` 迁入 wb-work（只在用户明确要求时生成或优化 AGENTS.md）；其余 7 篇转个人方法。
  - hermes 7 份 SKILL.md 正文（导入时标为待拆分，原文在归档快照）：documentation 要点整理成 wb-work 的一篇方法；operations 要点并入 `execution-and-delivery`；governance 正文与 3 篇方法只作设计参考（已在 `archive/design-input/`）；planning、research、engineering、investigation 四份逐条列出仍成立的要点，经本人审阅后并入对应 wb-* 的方法，不改 SKILL.md。
  - 个人方法 `legacy-project-memory-migration`（hermes 旧资产迁移）归档。
  - 导入时因不在 Git 仓库而跳过的 8 篇方法，按工作区身份补导入。
- 验收：四个工具各跑一次真实会话，确认注入可见、MCP 工具可调用、会话记录写入对应工作区；实测 OpenCode 是否重复加载 wb-*。

### 2. 第二期：自动沉淀
- 入口拆成两步，适配层只做第一步：
  - `sn-experience enqueue`：把会话事件按 host/session/cursor 幂等写入 `inbox/`，不调用模型，供钩子同步调用。
  - `sn-experience drain`：异步消费 inbox，合批、去重；先用便宜模型门控「本批有无值得学的内容」，有才调用 `propose`。
- `sn-experience propose`：调用 `snapshot` 取现状，经模型生成 ProposalPlan，再走 `validate` → `apply`；只写个人部分。
- snapshot 按证据检索裁剪，不整份交给模型。实测全量 snapshot 约 179KB（281 条记忆、58 篇方法，2026-12-19）。
- 模型调用经用户配置的外部命令（数据目录中配置；stdin 输入提示与输出 schema，stdout 输出 JSON）；prompt 与输出 schema 放在本仓库，不依赖 sn-runtime 或其它仓库（DESIGN D11）。
- 亲手输入认定：Pi 用 `input.source`；Claude 过滤 UserPromptSubmit 中的定时任务、子代理回报与其它会话消息；Codex 以 UserPromptSubmit 为准（先实测是否混入非本人输入）；OpenCode 区分 user 与 synthetic。
- hermes 退役：Pi 改用 `adapters/pi`，移除 hermes 安装来源（安装来源见 `~/.pi/agent/settings.json`）；正在运行的 Pi 会话需重启。
- 验收：用固定事件做端到端测试（预览、`--allow-write`、重复执行幂等、冲突回执、重复 enqueue 幂等、drain 中断后续行）。
- 完成后退役 Workbench 的 sn-finalize。

### 3. 第三期：增强
- `sn-experience promote`：个人方法经发布检查与本人审阅后写入公共部分（DESIGN §7.5）。
- 固定指令、状态、暂停与恢复命令：Claude 插件 commands、Pi `registerCommand`、OpenCode `command.transform`；Codex 用 Skill 或 CLI 代替。
- 跨工具会话全文检索。

### 4. 通用 Skill 清单 ✅ 已定
- 保留 7 个 wb-*（见「已定决策」与 DESIGN D10）；以后出现新的通用需求再评估，不为方法类别新建 Skill。

### 5. 慢层
- sn-training 定期合并、去重、校验个人方法有效性（`methods.inspect` 已有 basis 变化检测），给出值得 `promote` 的候选；SKILL.md 升级仍走评测与人工审阅。

### 6. Workbench 侧清理（等另一个会话提交主工作区改动后再做）
- 删除 `~/sinan/sn-workbench/skills/public/wb-*` 源码，更新引用它们的约 20 个测试与治理文件（`configs/skills.yaml`、`skills/index.json`、projection 配置等），改为消费 sn-experience。
- wb-* 的 `config/workbench.yaml` 迁到 sn-workbench（由其 `configs/skills.yaml` 装配），随后从本仓库删除。
- 退役 `skills/internal/sn-memory`（代码已并入引擎）与 sn-finalize（第二期后）；改造 sn-learning、sn-training 指向 `sn-experience`。
- 按 Workbench 的 `CLAUDE.md` 运行 validation_selector 选择的验证。

## 可选事项（需用户决定）

- 3 篇 houyi daemon 方法已归档（houyi 是多个 go-daemon 仓库的父目录，没有单一仓库身份），需要时可从快照恢复。

## 常用命令

```sh
make setup && make test                        # 环境与全部测试（含 privacy-check）
make install                                   # sn-experience 装到 PATH，供适配层调用
bin/sn-experience doctor                       # 配置与数据根检查
bin/sn-experience search --query <词> --cwd <仓库>
bin/sn-experience methods-index --check        # 全局方法索引一致性
bin/sn-experience privacy-check                # 公开发布检查（本机私有词表：数据目录/private-terms.txt）
bin/sn-experience project                      # 投影预览；--allow-write 执行
bin/sn-experience recover                      # 续行未完成回执
```

## 约束

- 本仓库是**公开**仓库：进 Git 的内容不得含本机绝对路径、内网主机、凭据或人名。`privacy-check` 按通用规则和本机 `private-terms.txt` 检查；发现新的私有词先登记到该文件。
- 只暂存本任务文件，不用 `git add --all`；提交与推送只在用户明确要求时执行。
