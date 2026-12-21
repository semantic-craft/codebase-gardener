# AGENTS.md — codebase-gardener

仅保留静态门禁无法替代的仓内硬规约。完整活体设计见 `docs/DESIGN_PLAN.md`。

## 不可动摇的工程红线

1. **规范与发行包隔离**：可分发插件包严格位于 `plugin/`，遵循 **Agent Plugins 1.1.0**（`$schema: https://agent-plugins.org/schemas/1.1.0/*`）。开发文档、测试、门禁脚本放在仓库根 `docs/`、`tests/`、`schemas/`、`scripts/`，严禁混入 `plugin/`。
2. **安全底线（Tier 3，放宽须 Owner 原句签批）**：
   - 定时心跳 Sidecar 唤起的巡检会话**永久零写权、零解释器执行权**（严禁在 `agent_permissions` 放行裸 `python3`/`bash`/`gh pr create`/`git push`/`gh pr merge`）。
   - 改码阶段与远端凭据物理隔离：LLM 在无 `GH_TOKEN`/无 push 权的隔离 worktree 内仅提交本地分支，由外层确定性 `gardener.py publish` 通过 diff 审计后再凭最小权限 Token 推 `gardener/*` 并开 `--draft` PR；**`auto_merge` 永久为 `false`**。
   - 仅采集仓内 `OWNER`/`ADMIN`/`MAINTAIN`（或显式 `owner_logins[]`）的关闭评论进入 `rejections.jsonl`，严防公有仓持久化投毒。
   - Portable `hooks.json` 在 1.1.0 下为 `fail-open`，仅作窄域防呆软护栏（绝不拦截用户日常非 `gardener/*` 分支合并）。
3. **跨平台零硬编码与内置盘运行**：源码严禁硬编码私人卷名；通过通用挂载点与 `st_dev` 校验确保状态目录落于与 `$HOME` 同卷的内置盘（`~/.local/state/codebase-gardener/`）；本地安装须纯净拷贝至 `~/.gemini/config/plugins/`（`! -L`）。临时 worktree 落于 `CODEBASE_GARDENER_WORKTREE_DIR`（默认 `${XDG_CACHE_HOME:-$HOME/.cache}/codebase-gardener/worktrees`），绝不塞进 XDG `state`。
4. **Lean Gates 宪章**：热路径 `scripts/check` 控制在 `<15s`；禁用注释计数棘轮、源码 UI/文案正则扫描、硬编码业务文件清单、文档行数上限、提交体模板校验与未执行真实代码的玩具状态机；重检查归 `scripts/check-release`。
5. **同轨 TDD 与实证门禁**：核心代码与对应测试在同一 worktree 同轨先红后绿；所有完成宣称必须附本会话真实运行命令输出。
