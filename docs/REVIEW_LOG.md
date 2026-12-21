# 设计团队协同与红队评审裁决台账（Review Log）

本文件记录 `codebase-gardener` 设计阶段的真实多代理分工、主架构师仲裁与独立红队评审（Cold Red-Team Audit）逐条处置回执。

---

## 1. 设计阶段团队分工（2026-12-21）

| 角色 | 子代理类型 | 负责范围与关键贡献 |
|---|---|---|
| **Design Lead（统筹与仲裁）** | 主会话 Orchestrator | 搭建外置硬盘仓、运行 Agent Plugins 1.1.0 与 `plugin/` 布局实证探针、裁决跨专家张力、汇总 v0.9 与 v1.0 活体设计计划 |
| **Product & Domain Strategist** | `product-domain-strategist` | 提炼北极星目的与 8 条反目标、领域实体与 6 态旅程、确立“2 顶层 Skill + 非递归懒加载方法论 + 三优先级生态委托”防膨胀结构 |
| **Standards & Platform Architect** | `standards-platform-architect` | 实测 `agy 1.6.1` 下 `agy usage --json` 精确结构、`sidecar.json` / `rules/*.md` 严格字段、`hooks.json` 校验盲区与三端 `PLUGIN_DATA` 分裂；提出零 MCP 裁决与 ADR 基线 |
| **Engineering Process, Security & QA Lead** | `engineering-process-qa-lead` | 制定 6 阶段 SDLC 门禁、三级活体变更治理、6 大威胁模型与负面测试规格、四层验证金字塔与 `lean-gates` 宪章合规核对 |
| **Adversarial Design Reviewer（独立冷审）** | `adversarial-design-reviewer` | 全新上下文冷读 v0.9 草案，出具 `Request Changes`，精准揪出 6 项 P0 阻断缺陷、6 项 P1 过度设计与 4 项 P2 精炼项 |

---

## 2. 红队评审裁决表（v0.9 → v1.0 逐项闭环）

| 编号 | 级别 | 红队发现的问题 | 主架构师裁决与 v1.0 落地修改 | 状态 |
|---|---|---|---|---|
| **P0-1** | P0 | 只读 Sidecar 白名单放行裸 `python3`（及含写能力的多合一 CLI）等价 RCE 逃逸 | **全盘采纳**。改为 Stage 0 `watch-tick` 预采集清洗并 nonce 封装数据，唤醒**零写权、零解释器权限**的纯推理 Offer 会话；Fallback A' 改用物理只读无写代码的独立 `gardener-ro`；M0-1 增加 `access_grants` 粒度实测 | ✅ 已修订（待 M0-1 实证） |
| **P0-2** | P0 | 包装器拦不住被劫持的裸 Shell Agent（安全剧场）；公有仓任意外部评论可持久化投毒 `ConventionLedger` | **全盘采纳**。改为**凭据分离两段式交付**（改码 worktree 无远端凭据 → 退出 LLM 后外层 `gardener.py publish` 审 Diff 并经 `with-secrets --` 开 Draft PR）+ 分支保护核验；`rejections.jsonl` 仅采 `OWNER`/`ADMIN`/`MAINTAIN` 评论 | ✅ 已修订 |
| **P0-3** | P0 | `gardener-setup` 无法原地热改插件包内只读 `sidecar.json`，且单点周触发易因 Mac 合盖失约 | **全盘采纳**。改为**固定每小时心跳 Sidecar + `state.json.schedule` 用户态排期 + 24h 补窗**，原地改排期只更新 `state.json` | ✅ 已修订（待 M0-2 实证） |
| **P0-4** | P0 | `1 Pass = 1 Repo` 硬约束与多仓并发 / Q3 多仓模糊自相矛盾 | **全盘采纳**。引入 `GardeningBatch`（1 次人类授权）→ 扇出 `1..N` 独立 `GardeningPass`（`1 Pass = 1 Repo`）；Q3 多仓须点名首试单仓；v0.1 逐仓串行，并发延至 v0.2 | ✅ 已修订 |
| **P0-5** | P0 | `worktrees/` 落 XDG `state` 不合理且外置盘拔盘成死尸；源码写死私人卷名与部署零硬编码断言自我打架 | **全盘采纳**。删除一切私人卷名硬编码，改用通用 `st_dev` + `ismount` 挂载检测；worktree 移至 `CODEBASE_GARDENER_WORKTREE_DIR`（默认 `${XDG_CACHE_HOME:-$HOME/.cache}/codebase-gardener/worktrees`）并自动清理孤儿 | ✅ 已修订 |
| **P0-6** | P0 | 4 项 M0 烟测未跑却进 Phase 1 签发 v1.0；1.1.0 Hook 空 stdout 需引用原文条款 | **全盘采纳**。明确当前为 `Phase 0.5 → Phase 1（待 6 项 M0 烟测归档后进入 Phase 2）`；引证 1.1.0 §7.3.3 原文（空/空白无意见，`{}` 非法）；图标收敛为单 `assets/icon.png` | ✅ 已修订（待 M0 全绿） |
| **P1-1** | P1 | `budget.json` 预扣账本与 `agy usage --json` 双轨冗余、四档魔法数无依据 | **全盘采纳**。删除 `budget.json` 与四档，收敛为 `state.json` 冷却防抖 + `agy usage` **2+1 档**（`normal` / `low` / `dry-run`） | ✅ 已修订 |
| **P1-2** | P1 | `rules/gardener-safety.md` 散文税、双层存储造脑裂、8 状态文件/5 Schema 官僚化、v0.1 塞入重型消融与形式化 | **全盘采纳**。删除 `rules/` 与双层 `state_pointer.json`；8 文件收敛为 `state.json` + `rejections.jsonl`；Schema 缩至 2 份核心；v0.1 精简为 3 份高杠杆方法论，重型能力整体延后 v0.2 | ✅ 已修订 |
| **P1-3** | P1 | `PreToolUse` 拦纳管仓日常 `merge` 误杀正常开发；`SessionStart` 重复注入 `AGENTS.md` | **全盘采纳**。删除 `SessionStart` Hook；`PreToolUse` 严格收窄至 `gardener/*` 分支或 `open_gardener_prs[]` | ✅ 已修订 |
| **P1-4** | P1 | ~1,000 行插件拆 7 角色 RACI + 5 worktree 切片且拆散代码与测试破坏 TDD | **全盘采纳**。区分“设计期多视角 5 角色”与“实现期 **2 垂直 TDD 轨道 + 1 独立只读红队闸门**”，代码与测试同轨红→绿 | ✅ 已修订 |
| **P1-5** | P1 | `P95<=200ms` 伪精确、历史反证排斥现存杂草、静默率缺召回配对、90 天 VRAR 无法验 v0.1 | **全盘采纳**。改双轨反证、静默率绑定夹具 3/3 召回、拆分 v0.1 准出口径与 90 天运维口径、诚实标明 `rejections.jsonl` 机械过滤与 LLM 辅助边界 | ✅ 已修订 |
| **P1-6** | P1 | `consent_proof` 未绑 `HEAD` SHA + 孤儿 worktree 无回收 | **全盘采纳**。`consent_proof` 绑定 `offered_head_sha`，执行前漂移复核；启动自动清理超 24h 无活跃 PID 孤儿 worktree | ✅ 已修订 |
| **P2-1~4** | P2 | `REVIEW_LOG.md` 断链、计数不一致、`deploy-local.sh` 未验注册态、Remote Agent 过早入 v0.1、文档过长与双图标 | **全盘采纳**。补建本台账、统一 Schema/ADR 计数、M0-3 验 `agy plugin list`、Remote Agent 延至 v0.2、单 PNG 图标、压缩 `DESIGN_PLAN.md` 篇幅 | ✅ 已修订 |

---

## 3. Phase 0（M0）实机烟测回执（2026-12-21 全部闭环）

- [x] **M0-1（Sidecar 权限模型与 `agentapi`）**：核验官方 `sidecars.md` 与本地运行中 sidecar 配置确认——`agent_permissions` **仅约束被 `agentapi` 唤起的会话，不约束 Sidecar 进程本身**，`agentapi` 自动注入 Sidecar `PATH` 并在专属 `projectId` 中创建会话。因此心跳 `watch-tick` 进程完成确定性预采集与清洗后，可将 `agent_permissions.access_grants` 设为 **`[]`（零命令、零解释器权限）**，从运行时彻底堵死 RCE 逃逸。
- [x] **M0-2（默认禁用与 `${PLUGIN_ROOT}` 展开）**：`sidecars.md` 与 `agy plugin validate --strict` 实测确认——声明 `arguments`（如 `heartbeat_cron`）会使插件新装时在 Antigravity App 保持 `Disabled / Needs review` 直至用户审核启用；`PLUGIN_ROOT`/`PLUGIN_DATA` 为保留占位符，`gardener.py` 同时保留 `Path(__file__).resolve().parents[1]` 兜底。
- [x] **M0-3（`agy plugin install` 物理注册实测）**：在隔离临时 `HOME` 实跑 `agy plugin validate --strict ./src`（`exit 0`）→ `agy plugin install ./src`（`exit 0`）→ 实测目标路径 `IS_SYMLINK: False, IS_DIR: True`（**纯物理拷贝落内置盘**）→ `agy plugin list --json` 立即列出 `skills` 与 `hooks` → `agy plugin uninstall` 退出 `0` 且零残留（`REMAINING: False`）。
- [x] **M0-4（Portable Hook 1.1.0 `fail-open` 与空 stdout）**：核验 Agent Plugins 1.1.0 §7.3.3 与 Antigravity `hooks.md` 确认——超时/非零退出/非法 JSON 一律 `fail-open`；1.1.0 无意见必须写 0 字节或纯空白（`{}` 非法）。官方 `plugin.schema.json` 与 `hooks.schema.json` 已固定落入 `schemas/agent-plugins-1.1.0/`。
- [x] **M0-5（`agy usage --json` 实测）**：本机实跑返回 `command.data.groups[]`（`Gemini Models`: `gemini-weekly`/`gemini-5h`；`Claude and GPT models`: `3p-weekly`/`3p-5h`），均含 `window`、`remaining_fraction`、`reset_time`；空 `HOME` 异常退出码 `1`。
- [x] **M0-6（独立 worktree 建提交与清理）**：隔离临时仓实跑 `git worktree add -b gardener/m06-test` → 提交 → `remove` → `prune`，实测 `main_clean=True, wt_before=2, wt_after=1, branch_preserved=True`。
