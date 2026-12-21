# sn-experience

> 原名 sn-skills。

Pi、Claude Code、Codex、OpenCode 共用的通用 Skill 与经验沉淀底座。所有 AI 工具维护同一套 wb Skill：会话中沉淀的方法写回这些 Skill，记忆与仓库方法统一存放在用户级数据目录。

## 组成

| 目录 | 内容 |
| --- | --- |
| `skills/wb-*` | 7 个通用 Skill Source：wb-plan、wb-research、wb-work、wb-repo、wb-git、wb-instruction、wb-naming |
| `sn_experience/` | 经验沉淀底层：契约（`conf/schemas`）、存储、检索、发布与恢复；一次性 hermes 迁移在 `migrations/` |
| `configs/sn-experience.yaml` | 七类经验 → wb 主入口映射与数据目录默认值 |
| `adapters/`（规划中） | Pi 扩展、Claude hooks、Codex notify、OpenCode 插件 |

## 经验分类

| 类别 | 主入口 | 专项 Skill |
| --- | --- | --- |
| planning | wb-plan | wb-naming |
| research | wb-research | — |
| engineering | wb-work | — |
| investigation | wb-repo | — |
| documentation | wb-docs（planned） | wb-instruction |
| operations | wb-ops（planned） | wb-git |
| governance | sn-learning（planned） | — |

planned 入口创建前，其全局方法暂存在数据目录的 `methods/staging/`。

## 数据落点

- 全局方法：`skills/<entry>/references/methods/<topic>.md` + 生成的 `INDEX.md`，进 Git。
- 仓库方法、记忆、回执、检索库：`${SN_CLI_HOME:-~/.sn}/experience`（`SN_EXPERIENCE_HOME` 可整体覆盖），不进 Git。
- 仓库身份按规范化 Git 远端计算：同一远端的不同 clone、worktree 共享经验。
- 本机私有词表：数据目录下的 `private-terms.txt`（内网域名、人名等，每行一个），不进 Git。

## 写入流程

```
工具适配层 ──EvidenceBatch──▶ snapshot ──▶ 维护模型 ──ProposalPlan──▶ apply
                                                              │
                     版本 hash 校验 → 原子写入 → 回读 → 回执 → 检索镜像 / INDEX.md
```

模型只能提出记忆与方法的修改，结构上无法修改 SKILL.md 正文。写入 Skill Source（公开 Git）的方法额外经过发布检查：本机路径、内网 IP、内网域名后缀与本机私有词表，命中即跳过并写入回执。用户记忆只接受强认定的用户直接输入（Pi 扩展标记或 Claude hook 哈希）。中断后用 `recover` 按回执续行，不重新调用模型。

## 使用

```sh
make setup                                           # 创建 .venv 并安装
make install                                         # 把 sn-experience 以可编辑方式装到 PATH（uv tool）
make test                                            # 全部测试（含 privacy-check）
bin/sn-experience doctor                             # 配置、数据目录、schema
bin/sn-experience init --allow-write                 # 创建数据目录
bin/sn-experience snapshot --batch batch.json        # 给维护模型的当前状态
bin/sn-experience apply --plan plan.json --batch batch.json [--allow-write]
bin/sn-experience recover [--allow-write]
bin/sn-experience search --query "定向测试" --cwd <repo>
bin/sn-experience reindex [--allow-write]
bin/sn-experience methods-index [--check]
bin/sn-experience privacy-check [文件...]            # 公开发布检查，默认扫描仓库文件
bin/sn-experience import-hermes --plan --out plan.json --markdown plan.md
```

写命令不带 `--allow-write` 时只预览。契约示例见 `sn_experience/conf/examples/`。

## 路线

详细状态与交接见 `docs/ROADMAP.md`。

1. 底座与发布层（已完成）
2. hermes 迁移：清单审阅 → 导入 → wb-* 用户级投影
3. Pi：hermes 改造为薄扩展，调用本仓库
4. Claude hooks、MCP 检索；sn-workbench 改为使用方
5. Codex、OpenCode 接入
6. 慢层：反复验证的方法评测后升级进 SKILL.md
