# ADR-0001 ~ ADR-0006：首批核心架构决策基线（v1.0 Post-Red-Team）

- **状态**：**Accepted**（已经独立红队评审修订，且 Phase 0 全部 6 项 M0 烟测已于 2026-12-21 归档通过）
- **日期**：2026-12-21
- **关联文档**：`docs/DESIGN_PLAN.md`、`docs/REVIEW_LOG.md`

> 进入 Phase 2 编码后，任何 Tier 2/3 架构演进以独立递增文件（`0007-*.md` 起）追加，旧决定仅标 `Superseded` 不覆写历史。

---

## ADR-0001：单包分层架构（Agent Plugins 1.1.0 核心 + 根目录 Antigravity 增强）
1. **触发实证**：本机 `agy 1.6.1` 探针确认 1.1.0 模式下 Antigravity 仅从插件根目录发现 `sidecars/`（及未来 `agents/`），`com.google.antigravity/` 子目录下发现数为 0；`extensions["com.google.antigravity"]` 放 `logo`/`suggestedPrompts` 报 `--strict` warning；1.1.0 §4.3.1 规定便携图标仅保证 PNG 支持。
2. **决策**：单包同时含 1.1.0 便携核心（`plugin.json`、唯一 512×512 `assets/icon.png`、`skills/`、`hooks.json`、`scripts/`）与根目录 `sidecars/`（其他 1.1.0 客户端按 §4.2/§11.3 安全忽略）。舍弃：私有 Antigravity 格式、双包拆分、冗余 `assets/icon.svg`。
3. **目的对齐**：同时满足 P5 跨端开放标准与 Antigravity 满血体验，接受 `agy` 1 条无害 `no logo` note。
4. **推翻条件**：Antigravity 支持从 `com.google.antigravity/` 发现 `sidecars/`/`agents/` 并弃用根目录时迁移。

## ADR-0002：零 MCP、2 顶层 Skill、零 `rules/` 与零 `SessionStart`
1. **触发实证**：stdio MCP 为每个无关会话无条件注入 1,500–2,500 tool schema tokens；平铺 60+ `pstack` 技能污染全会话元数据；红队 P1-2/P1-3 指出 `rules/gardener-safety.md` 与 `SessionStart` 会对所有日常开发会话征收持续散文税与延迟税。
2. **决策**：不提供 `mcp.json`，全部确定性能力收拢为纯 stdlib `plugin/scripts/gardener.py`；顶层仅暴露 `gardener-setup` + `gardener-pass` 2 个 Skill（v0.1 懒加载 3 份核心方法论，v0.2 按痛点扩展）；彻底删除 `rules/` 与 `SessionStart` Hook。
3. **目的对齐**：践行 P1 零日常噪音与 `no-prose` 原则。
4. **推翻条件**：未来服务无 Shell 权限的纯云端宿主或需常驻语义索引时重评 `mcp.json`。

## ADR-0003：固定心跳 Sidecar + `state.json` 排期/补窗 + 零命令只读 Offer 会话
1. **触发实证**：红队 P0-1 指出只读 Sidecar 放行裸 `python3` 等价 RCE；P0-3 指出插件内 `sidecar.json` 为只读发行文件，`gardener-setup` 无法原地热改其 cron，且每周单点触发易因 Mac 合盖失约。
2. **决策**：`sidecar.json` 固定每小时触发确定性 `watch-tick`（无到窗/已评估 `<50ms` 静默退，0 网络 0 Token；支持 24h 合盖补窗）；排期真相存 `state.json.schedule`，`gardener-setup` 随时原地原子更新；有新 PR Delta 时脚本预先拉取并清洗封装摘要，唤醒**零写权、零解释器权限**的只读会话纯推理输出 Offer。若 M0-1 证明子进程调 `agentapi` 不继承权限，切至 Fallback A'（仅放行物理只读无写代码的独立 `plugin/scripts/gardener-ro`）。
3. **目的对齐**：同时实现 P1 零噪音、P3 真只读与 P4 成本可控。
4. **推翻条件**：Antigravity 原生支持运行时热改插件排期与 `precondition_command` 时简化。

## ADR-0004：内置盘单层 2 文件持久化 + 独立 Worktree + 跨平台挂载检测 + 拷贝部署
1. **触发实证**：本机实测 Antigravity Desktop / CLI / Sidecar 使用 3 套不同 `plugin_data` 目录；红队 P0-5/P1-1/P1-2 指出双层存储+`state_pointer.json` 反而制造脑裂、`budget.json`/`conventions.json` 冗余、`worktrees/` 不应落 XDG `state`、源码写死外置卷名会自杀式触发部署断言且违背跨平台规范。
2. **决策**：全部业务状态收拢为内置盘单层目录（`~/.local/state/codebase-gardener/`，仅无 `$HOME` 沙箱回退 `${PLUGIN_DATA}`）的 **2 个文件**：`state.json`（原子替换）+ `rejections.jsonl`（追加）；通过 `st_dev` 与通用可移除卷 `ismount` 检测替代私人卷名硬编码；临时 worktree 落 `CODEBASE_GARDENER_WORKTREE_DIR`（默认 `${XDG_CACHE_HOME:-$HOME/.cache}/codebase-gardener/worktrees`）并自动清扫超 24h 孤儿；`deploy-local.sh` 纯净安装 `./plugin` 至内置盘并断言 `! -L`。
3. **目的对齐**：服务 P4 拔盘/并发韧性与 P5 跨宿主一致状态。
4. **推翻条件**：Antigravity 统一三端 `PLUGIN_DATA` 且 1.1.0 保证 Skill Shell 注入并承诺卸载保留用户偏好时再评估收敛。

## ADR-0005：凭据分离两段式 `publish` + 窄域 `PreToolUse` + Owner 身份核验账本
1. **触发实证**：红队 P0-2/P1-3 指出单纯包装器拦不住被 Prompt Injection 劫持的裸 Shell Agent、公有仓未验评论者身份会导致持久化投毒、宽泛 `PreToolUse` 会误杀用户在纳管仓合并自己的日常 PR；1.1.0 §7.3.2 规定 Portable Hook 为 `fail-open`。
2. **决策**：LLM 改码在**无远端凭据**的隔离 worktree 进行，结束后由外层确定性 `gardener.py publish` 审 Diff（拒 CI/Hook/密钥/超限）再经 `with-secrets --`（最小细粒度 Token，无 `workflows: write`）开 `gardener/*` Draft PR；`rejections.jsonl` 仅采 `OWNER`/`ADMIN`/`MAINTAIN` 关闭评论；`PreToolUse` 仅作用于 `gardener/*` 分支或 `open_gardener_prs`，绝不干涉日常开发。
3. **目的对齐**：剥离安全剧场，真正守死 P3 人类主权与 P4 爆炸半径。
4. **推翻条件**：宿主提供内核级命令沙箱策略引擎且可完全替代外层凭据分离时再评估简化。

## ADR-0006：`plugin/` 子目录发行隔离 + 实现期 2 垂直 TDD 轨道
1. **触发实证**：本机探针证实根 `AGENTS.md` 触发 `agy plugin validate --strict` warning；红队 P1-4 指出 ~1,000 行插件拆 7 角色 5 worktree 且分离代码与测试会破坏红→绿 TDD。
2. **决策**：纯净发行包独立于 `plugin/`（`agy plugin validate --strict ./plugin` 0 错 0 警告）；实现期收敛为 **Core（代码+测试同轨 TDD）+ Skill/Ops** 两条垂直轨道 + 里程碑独立只读红队审稿。
3. **目的对齐**：服务 P5 严格规范合规与高效高质量交付。
4. **推翻条件**：若渠道强制裸 GitHub 根 URL 直装，由 Release CI 自动投影至发行分支/zip；若代码规模突破万行再扩充并发轨道。
