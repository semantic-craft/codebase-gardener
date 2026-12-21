# 兼容性与验证边界

| 能力 | Antigravity | 其他 Agent Plugins 1.1.0 宿主 |
| --- | --- | --- |
| 发现 | 目标 App 2.39+，本地校验基线为 agy 1.6.1 | 从 `plugin/` 加载标准清单和两个技能，忽略不支持的扩展 |
| 定时 | 根目录 Sidecar 默认关闭，启用前检查只读会话无工具、解释器和写权限 | 无 Sidecar 时手动调用 `gardener-setup` 试跑，或先 `reconcile --repo <owner/name>` 同步已关闭 PR 名额后再运行 `gardener-pass`；到窗预览仍需可用的额度探针 |
| 额度 | `budget` 查询 `agy usage --json`，探针不可用时交互降至 low，后台降至 dry-run | 无探针时可由用户明确指定 `budget --tier-override normal`、`low` 或 `dry-run`，仅对该次查询生效，不改变 `watch-tick` 的后台判定 |
| Hook | `PreToolUse` 仅辅助防止误操作园丁分支或 PR | Portable Hook 为 fail-open，缺失或失败时仍须执行相同隔离和发布审计 |

## 运行条件

- 完整包需 Python 3.9+、系统 IANA 时区数据、POSIX 文件锁、Git 和可读取目标仓的 GitHub CLI。原生 Windows 未验证。没有命令执行能力的宿主只能阅读提议。
- 若普通终端没有 `PLUGIN_ROOT`，从任一技能目录执行 `python3 ../../scripts/gardener.py status --json`。请使用安装副本，避免拔盘后依赖源码目录。
- 只有能隔离改码进程、阻断远端凭据和推送权，并能在外层单独调用 `with-secrets` 的环境才可完整交付。否则停在只读提议。只读会话不得为此提权。
- 零工具会话无法自行加载[提议协议](../plugin/skills/gardener-setup/references/offer-protocol.md)。宿主需预先提供协议。若提议编号或 SHA 无法与原始数据核对，交互会话须重新展示映射并取得授权。
- 便携图标只有 `assets/icon.png`。agy 1.6.1 可能提示规格开关和 `no logo`，并显示通用图标。保持闭集清单和空的 `com.google.antigravity` 扩展。

## 验证范围

`agy plugin validate --strict --json ./plugin` 检查打包与组件发现。冷安装另验实体目录、卷与登记路径。两者都不能确认 App 已启用心跳、真实会话权限或远端交付。离线 E2E 使用本地 Git 和模拟服务。真实试点须另行确认，检查通过不能证明规格或作者意图。

详见[运行手册](operations.md)与[架构决策](adr/0001-open-agent-plugins-architecture.md)。
