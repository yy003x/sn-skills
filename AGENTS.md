# sn-experience 协作约定

## 项目定位

sn-experience（原名 sn-skills）是 Pi、Claude Code、Codex、OpenCode 共用的通用 Skill 与经验沉淀底座：

- `skills/wb-*`：唯一一套通用 Skill Source。每个 Skill 自包含，不依赖 sn-workbench 或本仓库的 Python 运行时。
- `sn_experience/`：经验沉淀底层（契约、存储、检索、学习快层）。各工具只把会话转换成 `EvidenceBatch/v1` 交给它。一次性迁移代码在 `sn_experience/migrations/`，引擎运行路径不依赖它。
- `adapters/`（P2 起）：各工具适配层，只做生命周期触发、标记用户直接输入和上下文注入，不实现存储与学习。

**依赖方向**：sn-experience 是最底层仓库，不依赖任何其它仓库（代码、环境变量、配置都不引用）；sn-runtime、sn-workbench、各工具适配层等只能依赖它的公开入口（CLI、MCP、契约）。需要模型时通过用户配置的外部命令调用，不内置对 sn-runtime 的依赖（DESIGN D11）。sn-workbench 只作为使用方读取已安装的 wb-*，不持有其 Source。

目标设计见 `docs/DESIGN.md`（跨工具协作层：公共部分 / 个人部分、工作区笔记、各工具接入点）；剩余落地计划与交接状态见 `docs/ROADMAP.md`。接手后续工作前先读这两份，完成一项就更新 ROADMAP。

## 数据归属

- 公共方法位于 `skills/<entry>/references/methods/`，进 Git，只经本人审阅（`promote`）更新；自动流程只写个人部分（数据目录），从不写 Git。过渡期：第一期实施前现有 `apply` 仍会把 global 方法写进 Git，不要对真实数据执行 global 范围的 `apply --allow-write`。
- 仓库方法、记忆、证据队列、回执、检索库位于 `~/.sn/experience`（`SN_EXPERIENCE_HOME` 可整体覆盖），不进 Git。
- 本项目只读写 `~/.sn/experience/`，不触碰 `~/.sn` 下其它目录（属于其它项目）。
- 本仓库公开：进 Git 的内容不得含本机绝对路径、内网主机、凭据或人名。具体的内网域名、人名等登记在本机数据目录的 `private-terms.txt`（每行一个词，不进 Git）；写入 Skill Source 的方法与 `privacy-check` 都按它和通用规则拦截。

## Skill 约束

- wb-* 的 SKILL.md 是唯一流程契约。自动沉淀（快层）只写方法 reference 和记忆，不修改 SKILL.md 正文、规则、权限或代码；SKILL.md 升级走慢层评测。
- 经验分类与入口映射只在 `configs/sn-experience.yaml` 维护；schema 中只出现宿主无关的类别 id。
- 每个 Skill 的测试必须能在 Skill 目录内独立运行。

### Skill 目录规范

由 `sn_experience/tests/test_skill_layout.py` 检查；新增顶层类型时先改本节和该测试。

- 顶层只允许：`SKILL.md`、`tests/`、`references/`、`scripts/`、`schemas/`、`assets/`、`prompts/`、`config/`、`agents/`（宿主 UI 元数据，如 `agents/openai.yaml`）、`stages.yaml`、`routing.yaml`。
- frontmatter 的 `name` 与目录名一致；`description` 不超过 1024 字符。
- 必须在 `configs/sn-experience.yaml` 登记为主入口或专项 Skill。
- 不得 import `sn_experience`；`make test` 用不含本仓库依赖的解释器（`SKILL_PY`，默认 `python3`）在 Skill 目录内运行其测试。
- `config/workbench.yaml` 是 sn-workbench 的治理元数据，过渡期保留，Workbench 侧清理时迁出（`docs/ROADMAP.md` 第 6 项）。

## 开发与验证

- 环境：`make setup`（uv 创建 `.venv` 并以可编辑方式安装）；仓库内入口：`bin/sn-experience <command>`。
- 安装：`make install`（`uv tool install --editable`）把 `sn-experience` 装到 PATH；各工具适配层只调用 PATH 上的 `sn-experience`，不硬编码仓库路径。
- 测试：`make test`（sn_experience 单元测试 + 各 Skill 自带测试 + 方法索引一致性 + `privacy-check`）；CI 见 `.github/workflows/test.yml`。
- 写命令默认只预览，`--allow-write` 才落盘；写入使用版本 hash 校验与回执，失败可按回执恢复，不重复调用模型。
- 远端：`origin` 的拉取与推送都走内网 GitLab，推送时同步推到 GitHub 公开镜像；不从 GitHub 拉取。
- 修改前读取 `git status --short`，只暂存本任务文件，不使用 `git add --all`；提交与推送仅在用户明确要求时进行。
