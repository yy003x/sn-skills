# sn-skills 协作约定

## 项目定位

sn-skills 是 Pi、Claude Code、Codex、OpenCode 共用的通用 Skill 与经验沉淀底座：

- `skills/wb-*`：唯一一套通用 Skill Source。每个 Skill 自包含，不依赖 sn-workbench 或本仓库的 Python 运行时。
- `sn_experience/`：经验沉淀底层（契约、存储、检索、学习快层）。各工具只把会话转换成 `EvidenceBatch/v1` 交给它。
- `adapters/`（P2 起）：各工具适配层，只做生命周期触发、标记用户直接输入和上下文注入，不实现存储与学习。

模型执行通过 sn-runtime 的公开入口 `sn-cli` 调用。sn-workbench 只作为使用方读取已安装的 wb-*，不持有其 Source。

## 数据归属

- 全局方法写入 `skills/<entry>/references/methods/`，进 Git。
- 仓库方法、记忆、证据队列、回执、检索库位于 `${SN_CLI_HOME:-~/.sn}/experience`（`SN_EXPERIENCE_HOME` 可整体覆盖），不进 Git。
- `~/.sn` 归 sn-runtime；本项目只读写其中的 `experience/` 子目录，不触碰其它内容。

## Skill 约束

- wb-* 的 SKILL.md 是唯一流程契约。自动沉淀（快层）只写方法 reference 和记忆，不修改 SKILL.md 正文、规则、权限或代码；SKILL.md 升级走慢层评测。
- 经验分类与入口映射只在 `configs/sn-experience.yaml` 维护；schema 中只出现宿主无关的类别 id。
- 每个 Skill 的测试必须能在 Skill 目录内独立运行。

## 开发与验证

- 环境：`make setup`（uv 创建 `.venv` 并以可编辑方式安装）；入口：`bin/sn-experience <command>`。
- 测试：`make test`（sn_experience 单元测试 + 各 Skill 自带测试）。
- 写命令默认只预览，`--allow-write` 才落盘；写入使用版本 hash 校验与回执，失败可按回执恢复，不重复调用模型。
- 修改前读取 `git status --short`，只暂存本任务文件，不使用 `git add --all`；提交与推送仅在用户明确要求时进行。
