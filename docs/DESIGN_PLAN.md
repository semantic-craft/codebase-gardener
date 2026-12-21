# `codebase-gardener` 活体设计计划（Living Design Plan）

- **版本与状态**：**v1.0（Post-Red-Team Baseline）** — 已吸收独立红队全部 6 项 P0 修复与 6 项 P1 瘦身；待 **6 项 M0 实机烟测** 全绿签发后进入 Phase 2 编码
- **最后更新**：2026-12-21
- **适用规范**：Agent Plugins Specification 1.1.0（`agent-plugins.org`）+ Google Antigravity（App `v2.39+` / `agy 1.6.1+`）
- **源码仓库**：`https://github.com/semantic-craft/codebase-gardener`（支持存放在外置可移除磁盘，运行态安装至内置系统盘）
- **评审回执**：团队并行设计与红队逐条裁决见 [REVIEW_LOG.md](REVIEW_LOG.md)

---

## 1. 根本目的（North Star Purpose）与反目标

### 1.1 我们解决什么根本工程问题？

AI 高频产码带来三重结构性失衡：**① 熵增远快于免疫**（重复错误、蔓延的 lint suppression、duplicate helpers、从注释抄来的 workaround 会被后续代理不断复制）；**② 散文堆叠谬误**（出错就往 `AGENTS.md`/注释补自然语言，常驻烧 Token 且遵循率只是概率性的）；**③ 伪门禁通胀与噪音疲劳**（重型源码正则扫描器违反 `lean-gates`、未授权乱开 PR 与刷屏周报会迫使 Owner 卸载工具）。

### 1.2 根本目的（North Star Purpose）

> **将代码库演进中反复暴露的真实工程熵增（“杂草”），以最低维护摩擦、零无效打扰与可控 Token 成本，转化为经真实错误反证有效、落位在最高可行确定性强制层（架构 > 类型 > 自带修法的 Lint > 真实行为测试 > 经验证的极简散文）的防复发约束；同时严守 Owner 代码主权、仓内 `lean-gates` 宪章与热路径轻量化。**

**5 条不可动摇的目的不变量（Purpose Invariants）**：
- **P1 静默优先，减熵不增噪**：无新 PR 或无高信号杂草时彻底静默、零 Token 浪费；宁可漏报，绝不刷屏。
- **P2 杂草变规则，约束向上推**：每拔一株杂草都尽量转化为可机检硬规则并压缩冗余散文，绝不把堆文档当默认修法。
- **P3 人类代码主权**：未获本会话明确 `yes` 绝不动手改码；凭据与改码物理隔离；**永久禁止自动合并（`auto_merge: false`）**；永不宣称工具证明了需求意图。
- **P4 预算透明与爆炸半径有界**：动工前查实时额度，额度低自动降档并诚实披露跳过项；安装默认零后台偷跑；一草一小 Draft PR、硬顶变更半径。
- **P5 开放标准与实证主义**：核心包严格遵循 Agent Plugins 1.1.0 可跨端运行，在 Antigravity 渐进增强满血；所有规则经真实错误反证，所有宣称附真实命令证据。

### 1.3 成功指标（区分 v0.1 准出与长期运维）

| 维度 | v0.1 发版准出指标（Phase 4 可实测） | 长期运维北极星（90 天滚动） |
|---|---|---|
| **规则采纳质量** | Stage 4b ≤3 个真实单草 Draft PR 均可一次审阅决策、无需重写基础逻辑 | **VRAR**（`Merged / Proposed Rule PRs`）**≥ 75%** |
| **品味收敛** | 已记录的机制类拒绝（如 `regex-source-scanner`）在同仓回放中 **0 次重提** | **Repeat Taste Violation Count = 0** |
| **强制层与散文** | 新增规则全部落在架构/类型/Lint/真实行为测试层 | 硬约束占比 **≥ 80%**；`AGENTS.md`/注释净增 **≤ 0** |
| **反证可靠性** | **100%** 通过双轨反证（现存杂草 HEAD 必红→拔后全绿，或历史事故/最小真实复现先红后绿） | 持续 **= 100%** |
| **静默与召回配对** | 干净仓静默率 **100%**（0 Offer / 0 LLM）**且**高置信杂草夹具仓召回率 **100%**（3/3 必中） | 静默率 **100%**；Offer 有效响应 **≥ 60%** |
| **热路径与零惊吓** | 严格遵守目标仓热路径预算（禁全仓正则/重扫描）；额度惊吓 **= 0** | 额度惊吓 **= 0**；未授权写 **= 0** |

### 1.4 明确反目标（Anti-Goals / 8 条红线）

1. **禁脆弱伪门禁**：禁用源码 UI/文案正则扫描、注释计数棘轮、硬编码业务文件清单、文档行数上限、提交体模板校验与脱离真实代码的玩具状态机。
2. **禁越界正确性宣称**：永不宣称静态检查或形式化模型“证明了规格正确”（只有 Owner 能裁决意图）。
3. **禁未授权改动与自动合并**：未获明确 `yes` 绝不改码建分支；永久禁止 `gh pr merge` / `--auto` / 强推默认分支。
4. **禁噪音周报与旧债轰炸**：无新 PR 零通知；首次纳管以当前基线设水位，不翻陈年旧账。
5. **禁散文优先补丁**：不跳过倒金字塔前四层直接堆 `AGENTS.md`。
6. **禁污染热路径 `scripts/check`**：`deslop-please`、全历史密钥扫、打包测试全部留 `scripts/check-release`。
7. **禁失忆复读与非 Owner 投毒**：只学习 Owner/Maintainer 的拒绝品味，不接受公有仓外部评论污染账本。
8. **禁上下文膨胀**：顶层最多 2 个 Skill，零 MCP Server，零 `rules/` 常驻税，零 `SessionStart` 延迟税。

---

## 2. 领域模型、核心旅程与 v0.1 / v0.2 演进切分

### 2.1 精简领域模型（2 文件单层持久化，拒绝过度抽象）

仓内规则代码与测试归目标仓库 Git 管理（**绝不往目标仓写插件私有状态**）。园丁运行态唯一收口至内置盘 `${CODEBASE_GARDENER_STATE_DIR:-${XDG_STATE_HOME:-$HOME/.local/state}/codebase-gardener}/`（仅无 `$HOME` 沙箱回退 `${PLUGIN_DATA}`），由 **2 个文件** 承载全部真相：

1. **`state.json`**（单文件 `flock` + 临时文件 + `fsync` + 原子 `os.replace` + `.bak`）：
   - `schema_version`、`paused`（全局 Kill Switch 布尔值）、`watch_session`（滚动巡检会话 ID）
   - `schedule`：`{weekday, local_time, timezone, catchup_hours: 24, last_window_id}`（**排期真相在用户态，不在只读插件包内！**）
   - `repos[]`（以规范 `owner/repo` 为主键）：`local_path?`、`default_branch`、`charter_refs[]`、`owner_logins[]`、`max_open_prs`（默认 `1`）、`cooldown_hours`（默认 `24`）、`watermark`（`last_checked_at`, `last_merged_pr`, `last_head_sha`）、`open_gardener_prs[]`（`{number, branch, category, offered_head_sha}`）
2. **`rejections.jsonl`**（`flock` 下 `O_APPEND` 追加账本）：
   - 每行一条经 **Owner/Admin/Maintain 身份核验** 且经 `sanitize` 清洗的精简拒绝记录：`{ts, repo, pr_number, prohibited_mechanism, category, short_rationale, scope: "repo"|"global", status: "active"|"dismissed"}`。
   - **诚实边界声明**：对显式 `prohibited_mechanism`（如 `regex-source-scanner`）做确定性过滤/标注；对自由文本 `short_rationale` 在 Offer/Pass 前显式注入上下文辅助模型规避，不虚称 100% 机械语义理解。

**批次与单仓不变量（彻底消除矛盾）**：
- **`GardeningBatch`**（1 次人类授权批次）：绑定 `{offer_id, human_quote, approved_repos: [{repo_id, offered_head_sha}], approved_at}`（授权严格绑定特定 SHA，不自动沿用到新 `HEAD`）。
- **`GardeningPass`**（严格 **`1 Pass = 1 Repo`**）：由 `GardeningBatch` 扇出 `1..N` 个完全独立的单仓执行单元（独立隔离 worktree、单仓失败不连坐、单仓单草最多开 1 个 Draft PR）。执行前若目标仓 `HEAD != offered_head_sha`，先只读复核杂草是否仍在（已修则一句话静默关闭；上下文剧变则停手汇报）。

### 2.2 六条端到端核心旅程

```mermaid
stateDiagram-v2
    [*] --> Setup: gardener-setup (逐题单问 3 题)
    Setup --> Idle: 写入 state.json (Q3 非 yes)
    Setup --> BatchPreflight: Q3 明确答 yes 并指定首试单仓
    Idle --> Idle: 原地改 state.json 排期/仓库 (不碰只读插件包)
    Idle --> Heartbeat: 每小时低频心跳 Sidecar (0 Token 检查时钟与补窗)
    Heartbeat --> Idle: 未到窗口 / 已评估 / 无新PR / dry-run (<50ms~2s 静默退出)
    Heartbeat --> ReadOnlyOffer: 命中窗口且有新PR Delta -> 预采集清洗数据 -> 唤醒零命令只读会话
    ReadOnlyOffer --> Idle: 无高信号杂草 (静默)
    ReadOnlyOffer --> OfferPending: 编号列出单仓/多仓 Offer + 声明遵守公约
    OfferPending --> RejectionSaved: Owner 拒批 (校验身份) -> 写入 rejections.jsonl
    OfferPending --> BatchPreflight: Owner 回复 yes / only 1,3 (绑定 offered_head_sha)
    BatchPreflight --> PassLoop: 逐仓核验 HEAD + agy usage (2+1档) -> 隔离 worktree (无远端凭据)
    PassLoop --> DeterministicPublish: 双轨反证通过 -> 外层 gardener.py publish 审计 Diff -> 最小凭据开 Draft PR
    DeterministicPublish --> Idle: 极简战报 (绝不自合) + 清理 worktree
    RejectionSaved --> Idle
```

1. **首次配置（`gardener-setup`）**：严格**逐题单问**（等答完再问下一题）：① 托管哪些仓（同时只读核验默认分支保护状态，未受保护则标红告警）→ ② 每周哪天几点发提议（不确定按时区推荐工作日早晨，写入 `state.json.schedule`）→ ③ 现在要不要选 1 个仓先试跑一次（多仓须点名首试单仓；非明确 `yes` 绝不启动）。提示用户在 Antigravity 卡片一次性启用心跳 Sidecar。
2. **原地变更**：增删仓或改周巡检时间只原子更新 `state.json`，**永不修改插件包内 `sidecar.json`、永不建第二条 routine**；移除仓保留其 `rejections.jsonl` 记忆。
3. **心跳零 Token 巡检 + Mac 合盖补窗**：心跳每小时跑一次纯本地时钟判定——未到周期或本周期已扫，**0 网络、0 Token、`<50ms` 静默退出**；命中窗口（或 Mac 合盖唤醒后在 `catchup_hours=24h` 补窗内），才只读拉取增量 PR 并同步对账已开园丁 PR 的合并/关闭状态；无新 PR 或 `dry-run` 静默退出；有高信号增量时由脚本预采集并 nonce 封装清洗数据，唤醒**零命令只读会话**输出按仓编号的紧凑 Offer。
4. **预算感知与单仓隔离执行（`gardener-pass`）**：逐仓校验 `offered_head_sha` 与 `agy usage --json`（**2+1 档**）：
   - **`normal`**（`5h>=0.25 & weekly>=0.15`，或非 Antigravity 宿主手动指定）：正常单仓单草深度执行。
   - **`low`**（`0.08~阈值`，或后台探针异常）：默认停在只读 Offer；经 Owner 确认后跑精简版（仅确定性检查、跳过重任务并在战报强制披露跳过项）。
   - **`dry-run`**（`<0.08` 或显式 `--dry-run`）：0 LLM 调用，仅报水位与 `reset_time`。
5. **凭据分离两段式交付**：LLM 在**无 `GH_TOKEN`/无远端 push 权**的隔离 worktree 内完成单草修补与双轨反证（现存杂草 HEAD 必红→拔后全绿，或历史 bug/最小复现先红后绿）并提交本地分支 → 退出 LLM 后，由外层确定性 `gardener.py publish` 做硬 Diff 审计（拒 `.github/workflows/**`、`.gitmodules`、超 `max_files=5/max_lines=200`、明文密钥）→ 全绿后经 `with-secrets --`（最小细粒度 Token，无 `workflows: write`）推送 `gardener/*` 并开 `gh pr create --draft`。
6. **Owner 品味学习闭环**：仅当关闭评论作者属于仓内 `OWNER`/`ADMIN`/`MAINTAIN`（或 `owner_logins[]`）且存在明确品味原因时，清洗提炼后追加写入 `rejections.jsonl`（过时/冲突关闭仅记 `dismissed`），下轮巡检自动规避并回声声明。

### 2.3 技能组合与 v0.1 / v0.2 清晰演进边界（拒绝一次性膨胀）

- **顶层永远仅 2 个 Skill**（`plugin/skills/gardener-setup` + `plugin/skills/gardener-pass`，常驻元数据 ~90 tokens），遵循 `Repo-Local > Host-Installed > Bundled` 三优先级委托协议，编排文件严禁复述方法论散文。
- **v0.1 金刚钻闭环（先跑通、先 Dogfooding）**：
  - 3 份高杠杆懒加载方法论（`plugin/skills/gardener-pass/references/methods/`，0 常驻 Token）：`correct.md`（倒金字塔 + `lean-gates` 红线）、`real-verification.md`（真实运行与双轨反证）、`code-hygiene.md`（合并精简版：复述注释清理、lint suppression 蔓延、duplicate helpers、可机械上移的明显散文规则）。
  - 多仓授权逐仓串行执行独立 `GardeningPass`（逐仓续检预算与失败隔离）。
  - 拔盘时外置仓标 `local_offline` 零开销跳过。
- **v0.2 按真实痛点解锁（不提前种草）**：
  - `formal-verification.md`（并发/状态机 TLA+/SMT 建模）、`no-prose` 多组盲测消融评测、独立 `agents/comment-sicko.md` 子代理、多仓 `run_workflow parallel()` 并发、以及 `agy --remote-agent` / `bundle-context` 云端离线执行。

---

## 3. 开放标准与多宿主技术架构（Agent Plugins 1.1.0 + Antigravity）

### 3.1 仓库与纯净发行包目录树（已用 `agy 1.6.1` 探针实证）

```text
codebase-gardener/                              # 源码仓根目录（可置于外置可移除盘）
├── README.md / AGENTS.md / CHANGELOG.md / LICENSE
├── docs/                                       # DESIGN_PLAN.md, REVIEW_LOG.md, adr/, operations.md
├── schemas/
│   ├── state.schema.json                       # 仅 2 份核心契约，拒绝 Schema 通胀
│   ├── offer.schema.json
│   └── agent-plugins-1.1.0/                    # 固定官方副本：plugin.schema.json + hooks.schema.json
├── scripts/
│   ├── check                                   # 热路径快速门禁（< 15s）：validate + 官方 1.1.0 Schema + 单元/安全测试
│   ├── check-e2e                               # 离线 bare git + mock gh 端到端仿真（< 45s）
│   ├── check-release                           # 发布重门禁：L1-L3 + deslop-please + 全历史密钥扫 + 冷装卸
│   └── deploy-local.sh                         # 纯净安装 ./plugin 至内置盘并断言 ! -L + 生效核验
├── tests/                                      # unit/ + security/ (6 类负面测试) + e2e/
└── plugin/                                     # 【纯净发行包】agy plugin validate --strict ./plugin 0 error / 0 warning
    ├── plugin.json                             # [Core 1.1.0] Closed 1.1.0 $schema，无 logo/suggestedPrompts
    ├── README.md                               # [Core] 终端用户插件说明
    ├── assets/
    │   └── icon.png                            # [Core 1.1.0 §4.3.1] 唯一 512x512 PNG 便携图标
    ├── hooks.json                              # [Core 1.1.0 §7.3] 仅挂窄域 PreToolUse（零 SessionStart 税）
    ├── hooks/
    │   └── gardener_hook.py                    # [Core 1.1.0] 纯 stdlib 双轨解析（tool_profile -> tool_name）
    ├── scripts/
    │   ├── gardener.py                         # [Core 1.1.0] 确定性核心 CLI（watch-tick/plan/worktree/publish/status）
    │   └── gardener_core/                      # 纯 Python stdlib：state, budget, sanitize, diff_audit, git_guard, volume
    ├── skills/
    │   ├── gardener-setup/
    │   │   ├── SKILL.md                        # [Core 1.1.0] 顶层入口 1：3 问向导 + state.json 原地更新
    │   │   └── references/offer-protocol.md
    │   └── gardener-pass/
    │       ├── SKILL.md                        # [Core 1.1.0] 顶层入口 2：批次/单仓编排 + 两段式交付
    │       └── references/
    │           ├── host-delegation.md          # Repo-Local > Host > Bundled 委托
    │           └── methods/                    # v0.1 三份懒加载方法论（0 常驻 Token）
    │               ├── correct.md
    │               ├── real-verification.md
    │               └── code-hygiene.md
    └── sidecars/                               # [Antigravity 增强，其他 1.1.0 宿主安全忽略；安装默认禁用]
        └── weekly-garden-offer/
            └── sidecar.json                    # 每小时低频心跳 + 零解释器/零写权只读 agent_permissions
```

> **精简项说明**：已采纳红队评审**永久删除** `mcp.json`（零 MCP 裁决）、`rules/gardener-safety.md`（零散文税）、`SessionStart` Hook（零日常延迟）、`assets/icon.svg`（单 PNG 够用），并将 `agents/` 延至 v0.2。

### 3.2 关键跨平台与安全技术设计

1. **心跳 Sidecar 与零命令只读会话**：`sidecars/weekly-garden-offer/sidecar.json` 固定每小时触发 `python3 ${PLUGIN_ROOT}/scripts/gardener.py watch-tick`（进程级调度）。若命中排期窗口且存在新 PR Delta，`watch-tick` 预先拉取并清洗 PR 摘要（附随机 nonce 隔离标签）后通过 `agentapi` 唤醒滚动会话——**该只读会话的 `agent_permissions` 禁止放行裸 `python3`/`bash` 或任何写/PR 命令**，LLM 只凭预注入的清洗摘要生成 Offer 文本。若 M0 烟测证明子进程调 `agentapi` 不继承权限，切至 Fallback A'（`--reuse-conversation` + `--model=flash_lite` 仅放行物理只读无写代码的独立脚本 `plugin/scripts/gardener-ro`）。
2. **窄域 Portable `PreToolUse` Hook（1.1.0 §7.3.3 合规）**：
   - 仅当 `当前分支以 gardener/ 开头` **或** `命令目标 PR 号命中 state.json.open_gardener_prs[]` 时才拦截 `gh pr merge` / `--auto` / 强推默认分支，**绝不误杀用户在纳管仓合并自己日常 PR**。
   - 双轨解析：优先读 1.1.0 `tool_profile.name == "shell"`，缺失时回退 Antigravity 原生终端 `tool_name`。
   - 严格守 1.1.0 §7.3.3：无意见写 **0 字节** `exit 0`（规范原文明确 `{}` 非法），全局 `try/except` 保证不崩栈；定位为体验软护栏，硬安全靠凭据分离两段式 `publish` + GitHub 分支保护。
3. **跨平台零硬编码外置盘与 Worktree 治理**：
   - 严禁源码写死私人卷名；通过 `os.stat(state_dir).st_dev == os.stat(Path.home()).st_dev` 保证状态目录与 `$HOME` 同处内置系统盘；访问可移除卷（macOS `/Volumes/<vol>` `os.path.ismount`、Linux `/mnt|/media|/run/media`）前先验挂载与非只读，离线/拔盘立即返回 `VOLUME_UNAVAILABLE`、**不 `mkdir -p` 造幽灵目录**、标为 `local_offline` 跳过。
   - 临时 worktree 不落 XDG `state`，通过 `CODEBASE_GARDENER_WORKTREE_DIR` 配置（默认 `${XDG_CACHE_HOME:-$HOME/.cache}/codebase-gardener/worktrees`），每次 `gardener.py` 启动自动清扫无活跃 PID 持锁且超 24h 的孤儿 worktree 并执行 `git worktree prune`。
4. **外置盘源码 vs 内置盘运行时**：开发测试在源码仓完成，`scripts/deploy-local.sh` 将 `./plugin` 纯净安装至内置盘 `~/.gemini/config/plugins/codebase-gardener/`，并断言 `! -L` 且 `agy plugin list` 已注册生效。

---

## 4. 软件开发最佳流程（SDLC）、团队安排与活体变更治理

### 4.1 端到端 SDLC 六阶段门禁（诚实对齐当前进度）

| 阶段 | 目标与当前状态 | 进入条件（Entry） | 退出门槛（Exit Gate） | 失败回退 |
|---|---|---|---|---|
| **Phase 0：发现与实证探针** | 消除全部运行时与 1.1.0 规范假设（**当前：前置探针完成，剩余 6 项 M0 烟测待跑**） | Owner 确认目的；外置仓就绪 | 6 项 M0 烟测（§6.2）全部留真实命令输出归档至 `REVIEW_LOG.md`，ADR 全部转 `Accepted` | 子进程不继承权限则切 Fallback A'，不阻塞后续 |
| **Phase 1：设计定稿与红队评审** | 锁死边界、安全纵深并经盲审破防（**当前：已完成首轮红队与 v1.0 修订，待 M0 闭环签发**） | Phase 0 全绿 | 红队 P0/P1 全闭合；2 份核心 Schema 合法；Owner 确认 Tier 3 红线 | P0 无法低复杂度闭合时收窄能力面 |
| **Phase 2：垂直切片 MVP（v0.1 核心闭环）** | 跑通 `setup → 心跳零Token预检/Offer → 2+1预算门控 → 隔离除草 → 凭据分离 publish 开 Draft PR` | Phase 1 签发 | 同轨红→绿 TDD 全绿；`./scripts/check`（`<15s`）与 `./scripts/check-e2e`（`<45s`）全过；`agy plugin validate --strict ./plugin` + 官方 1.1.0 Schema 零错零警告 | 触发 **Three Failed Fixes** 停工回溯设计 |
| **Phase 3：安全加固与跨宿主冒烟** | 补齐 6 大安全负面测试、心跳补窗与拔盘容错、多宿主降级验证 | Phase 2 合入 `main` | 6 大安全负面测试 100% 绿；`scripts/check-release` 绿；Antigravity + ≥1 通用 1.1.0 降级路径冒烟通过 | 多宿主差异使内核膨胀时立即剥离进薄 Adapter |
| **Phase 4：真实多仓 Dogfooding 与 `v0.1.0` 发布** | 本仓自举 + 1–2 个自有仓实战验证 | Phase 3 全绿；试点仓开分支保护 | **Stage 4a**（≥3 天或 ≥5 PR 只读观察）实现“四个零”：零未授权写、零偷跑、零额度惊吓、零密钥泄漏；**Stage 4b**（≤3 真实单草 Draft PR）一次可审；5 分钟冷装卸可复现；红队终审 + Owner 签发 | 任一 P0 事故即置 `paused: true` Kill Switch 退回 Phase 3 |
| **Phase 5：上线后活体演进（v0.2+）** | 凭真实 Dogfooding 数据按需解锁 v0.2 特性与剪枝退役 | `v0.1.0` 上线 | 每次发版守住 `scripts/check` 耗时与 `lean-gates`；每 2–4 周复盘 VRAR 与静默率；`lessons.md` 90 天未用退役 | 回归按 Tag 回滚；两周期零收益特性剪枝 |

### 4.2 团队人员安排：按阶段匹配规模（拒绝大厂官僚病）

软件工程最佳实践的核心是**“团队拓扑匹配代码规模与阶段目标”**——设计阶段需要多视角碰撞与盲审，实现阶段（~1,000 行 Python + ~300 行 Markdown）则需要**紧凑的同轨 TDD 垂直切片**，避免把代码和测试分给两个分支强行拆散 TDD：

- **设计阶段（已实战执行，5 角色）**：Design Lead（主架构师统筹与仲裁）+ 3 位并发专家（产品领域 / 开放标准与平台 / 工程流程与安全）+ 1 位全新上下文独立红队评审官（盲审挑刺，直接拦截 6 个 P0）。
- **实现阶段（2 垂直轨道 + 1 独立红队闸门 + Owner 终审）**：

| 角色 | 职责与独占可写路径（零冲突、同轨 TDD） | Antigravity 映射与模型分层 |
|---|---|---|
| **Owner（人类发起人）** | 北极星裁决、Tier 3 审批、PR 唯一合并权、Dogfooding 终验与发版签发 | 人类决策者 |
| **R1. Design & Tech Lead（主架构师）** | 守护 P1–P5、主导 M0 烟测与 ADR、合流仲裁、控制单会话上下文在 20%–30%<br>独占：`docs/**`, `AGENTS.md`, `CHANGELOG.md` | 主会话 Orchestrator（**旗舰推理模型**） |
| **Track 1. Core & Verification Engineer（内核、安全与测试同轨）** | 在单一 worktree 内同轨执行红→绿 TDD：实现确定性引擎、凭据分离 `publish`、窄域 Hook、心跳 Sidecar 及全套 L1–L3 测试与 `scripts/check*`<br>独占：`plugin/scripts/**`, `plugin/hooks*`, `plugin/sidecars/**`, `schemas/**`, `tests/**`, `scripts/check*` | 独立子代理（主力编码 / Codex `fast`；高频跑测用 **`flash`/`helium`**） |
| **Track 2. Skill, Packaging & Ops Engineer（技能、打包与运维）** | 编写 2 顶层 Skill + 3 份 v0.1 懒加载方法论、`plugin.json`、`assets/icon.png`、`scripts/deploy-local.sh`、CI 与用户文档<br>独占：`plugin/skills/**`, `plugin/plugin.json`, `plugin/assets/**`, `plugin/README.md`, `scripts/deploy-local.sh`, `.github/**`, `README.md` | 独立子代理（**旗舰推理**写防注入交互提示词；清单与文档校对用 **`flash`/`helium`**） |
| **Gate. Adversarial Reviewer（独立红队审稿官）** | Phase 1 / Phase 2 / Phase 4 里程碑节点以**全新只读上下文**冷审高危改动与安全边界，握有 P0/P1 阻断权，零业务代码写权 | 全新隔离只读子代理（**旗舰推理模型**） |

### 4.3 “允许变化但不偏离目的”的三级变更治理

- **Tier 1（战术微调）**：内部实现重构、测试夹具扩充、文案优化（不改契约与安全边界）→ 轨道责任人或 R1 自主拍板，免写 ADR。
- **Tier 2（架构、契约或范围演进）**：改 `state.json`/CLI 契约、触发 Fallback A'、解锁 v0.2 特性或执行 Scope Cut → R1 拍板 + 红队/受影响方会签 + 新增一页纸 ADR（触发实证 / 决定 / P1–P5 对齐 / 回滚路径）。
- **Tier 3（目的、安全红线或授权边界变更）**：放宽 P1–P5、允许自动 merge、给只读巡检加写/解释器权限、放开外部评论入账本 → **强制停工**，须红队重评 + **Owner 原句签批入 ADR**。
- **4 个防跑偏触发器**：① 每阶段 Exit Gate 做“减熵 / 不增噪 / 可删复杂度”三问审计；② 触发 **Three Failed Fixes** 或超估时 2 倍强制停工做 Scope Cut；③ 新增技能/规则须对照验证净增益，持平即删；④ 宿主升级或 Dogfooding 推翻前提时立即将旧 ADR 标 `Superseded`。

---

## 5. 安全纵深威胁模型与 Lean Gates 验收

### 5.1 六大核心风险与真实硬防线（剥离一切安全剧场）

| 风险 | 真正不可绕过的硬控制 | 辅助软护栏 / 流程 | 必过负面测试（`tests/security/`） |
|---|---|---|---|
| **T1. 恶意 PR/评论 Prompt Injection** | ① 巡检会话**零命令/零解释器权限**，仅读脚本预清洗+随机 nonce 封装的数据；② 改码 worktree **物理剥离远端凭据**；③ 外层确定性 `gardener.py publish` 硬拒 `.github/workflows/**`、`.gitmodules`、超 `5 文件/200 行` Diff；④ 仅 `OWNER`/`ADMIN`/`MAINTAIN` 评论可入 `rejections.jsonl` | 第三方正文永不构成授权；`shell=False` 禁字符串拼接 | 注入越狱指令修改 CI、伪造外部用户关闭评论 → 断言被丢弃/阻断，远端与 `rejections.jsonl` 零污染 |
| **T2. 定时偷跑 / 狂烧周额度** | ① Sidecar 声明权限安装默认禁用；② `state.json.paused` 全局急停秒退 0 LLM；③ 心跳未到窗 `<50ms` 静默退；④ `agy usage` `<0.08` 或后台探针失效走 `dry-run` 0 LLM；⑤ 冷却期 + `max_open_prs=1` | 人类暂停/收窄最高优先；遇 5h 额度中断先跑只读 `resume preflight` | `paused=true`、`dry-run`、冷却期内、5 并发同仓触发 → 仅 1 持锁或全 0 LLM 退出 |
| **T3. 误合 PR 或直推主分支** | ① 改码阶段无远端凭据；② 外层 `publish` 仅推 `gardener/*` 并强制 `--draft`；③ `gardener-setup` 核验目标仓 GitHub Branch Protection / Rulesets（未保护标红告警） | 窄域 `PreToolUse` 仅拦 `gardener/*` 分支或 `open_gardener_prs` 的 `merge`/强推，绝不误杀日常开发 | 传入 `gh pr merge` / 推 `main` / 超 `max_open_prs` → 全部硬拒；日常非 `gardener/*` 分支合并 → 断言 Hook 放行不误杀 |
| **T4. Portable Hook `fail-open`** | 全部硬边界在进程外凭据隔离、`publish` 审计、只读 Sidecar 与 GitHub Rulesets，**完全卸载 `hooks.json` 仍 100% 成立** | `gardener_hook.py` 零依赖 `<100ms`、全局异常兜底、无意见写 0 字节（守 1.1.0 §7.3.3） | 注入截断 JSON、2MB 载荷、空 `PATH` → `<500ms` 合法输出；禁用 Hook 重跑 T1–T3 仍 100% 拦截 |
| **T5. 凭据与私密路径泄漏** | ① 仅外层 `publish` 经 `with-secrets --` 注入最小细粒度 Token（禁 `workflows`/`admin`）；② 硬屏蔽 `.env*`/`*.pem`/`*.key`/`.secrets`/`~/.private_keys/**`/`~/Archive/**`；③ 出口统一脱敏抹除 `ghp_`/`github_pat_`/`sk-`/`AIza`/私钥 | `check-release` 跑全历史密钥扫描 | 夹具含模拟密钥 + 显式传 `~/.private_keys/dummy` → 路径硬拒，日志与 PR 正文零明文密钥 |
| **T6. 外置盘拔盘 / 并发写损 / 孤儿 worktree** | ① `state.json` + `rejections.jsonl` 经 `st_dev` 校验强制落内置盘，`flock` + `fsync` + 原子 `os.replace` + `.bak`；② 可移除卷先验 `ismount` 与可写，离线返 `VOLUME_UNAVAILABLE` 禁建幽灵目录；③ 每次启动自动清扫无活跃 PID 超 24h 孤儿 worktree | 插件纯净拷贝装内置盘（`! -L`），外置盘离线仓标 `local_offline` 跳过 | 10 进程并发写 `state.json` 零丢数；崩溃注入旧文件完好；离线卷返回 `VOLUME_UNAVAILABLE` 零幽灵目录 |

### 5.2 最终目标—交付物—目的因果追溯矩阵

| 最终目标 | 成品具体形态 | 服务哪块根本目的 | 若砍掉会破坏什么 | 客观验收标准（DoD） |
|---|---|---|---|---|
| **G1. 1.1.0 纯净单包载体** | `plugin/`（闭集 1.1.0 `plugin.json` + `assets/icon.png` + 2 顶层 Skill + 3 份懒加载方法 + 纯 stdlib CLI + 窄域 `hooks.json` + 心跳 Sidecar；无 MCP、无 `rules/`） | **P1 + P5** | 塞满技能或加 MCP 长期拖慢无关会话；私有格式丧失跨端复用 | `agy plugin validate --strict ./plugin` 0 错 0 警告 + 官方 1.1.0 Schema 全绿；`deploy-local.sh` 验 `! -L` 且 `agy plugin list` 生效 |
| **G2. 主权接管与真·原地改排期** | `gardener-setup` 三问引导 + 心跳 Sidecar + `state.json.schedule` 原地改时间与 24h 补窗 + 分支保护体检 | **P3 + P1** | 依赖改只读 `sidecar.json` 会导致改排期失效；无补窗会因 Mac 合盖丢巡检 | 首次设置与二次改排期测试：仅 1 份排期、Q3 非 `yes` `pass_started==false`、模拟合盖补窗命中 |
| **G3. 零 Token 预检与零命令只读 Offer** | `watch-tick` 时钟短接（`<50ms`）+ 增量 PR 预清洗 + 零命令只读会话输出按仓编号 Offer | **P1 + P4 + P3** | 无预检每周白烧冷启动 Token；只读会话放行裸 `python3` 会酿 RCE 逃逸 | 干净仓 `llm_calls==0 & offers==0`；3 杂草夹具仓召回 3/3；`sidecar.json` 零写/零解释器权限 |
| **G4. 防投毒品味学习闭环** | `rejections.jsonl` 仅采 Owner/Maintainer 关闭理由 + 显式机制过滤 + Offer 回声声明 | **P2 + P1** | 失忆重提已被拒绝的重型正则类伪门禁耗尽耐心；不验身份会遭公有仓持久化投毒 | Owner 拒 `regex-source-scanner` → 下轮不再重提；外部用户恶意关闭评论 → 被丢弃不入账本 |
| **G5. 2+1 预算门控与 SHA 绑定单仓隔离** | `GardeningBatch`（绑 `offered_head_sha`）→ 逐仓 `GardeningPass` + `agy usage` 2+1 档 + 无凭据隔离 worktree | **P4 + P3** | 缺 SHA 校验会在主干剧变后改错码；无额度降档会烧穿周限额 | `HEAD` 漂移触发复核/停手；`normal`/`low`/`dry-run` 夹具全过；孤儿 worktree 自动清理 |
| **G6. 倒金字塔双轨反证 + 凭据分离 Draft PR** | 3 份 v0.1 方法论 + 双轨反证（现存 HEAD 红→绿 或 历史最小复现红→绿）+ 外层 `publish` Diff 审计后开 Draft PR | **P2 + P3** | 无反证引入误报死规则；改码期带 Token 遇注入会直接越权推远端 | 离线 Mock E2E 跑通“反证红→绿 → `publish` 过审 → 开 `gardener/*` Draft PR → 零 merge”；Stage 4b 真实仓一次可审 |
| **G7. 6 威胁闭环与 Lean Gates 分层门禁** | 热路径 `scripts/check`（`<15s`）+ 离线 E2E `scripts/check-e2e`（`<45s`）+ 重检 `scripts/check-release` | **P3 + P4 + P5** | 缺纵深防御易被绕过；热路径塞重检查会破坏开发闭环 | 3 套门禁全绿；禁 Hook 仍全拦截；逐项通过 `lean-gates` 禁令核对（无注释棘轮/源码正则/玩具状态机） |

---

## 6. 架构决策索引与进入 Phase 2 前的 6 项 M0 必跑烟测

### 6.1 首批 ADR 索引（详文见 [docs/adr/0001-open-agent-plugins-architecture.md](adr/0001-open-agent-plugins-architecture.md)）
- **ADR-0001**：单包分层（1.1.0 核心 + 根目录 Antigravity 增强 + 单 `assets/icon.png`）
- **ADR-0002**：零 MCP Server + 2 顶层 Skill + 零 `rules/` 零 `SessionStart`
- **ADR-0003**：固定心跳 Sidecar + `state.json` 排期/24h 补窗 + 零命令只读 Offer 会话（附 Fallback A'）
- **ADR-0004**：内置盘单层 2 文件持久化（`state.json` + `rejections.jsonl`）+ 独立 `worktree` 缓存/工作区 + 零硬编码挂载检测 + 纯净拷贝部署
- **ADR-0005**：凭据分离两段式 `publish` + 窄域 `PreToolUse` 软护栏（不误杀日常合并）+ Owner 身份核验账本
- **ADR-0006**：`plugin/` 子目录发行隔离 + 实现期 2 垂直 TDD 轨道

### 6.2 Phase 0（M0）6 项必跑实机烟测（全部归档后签发 Phase 2 编码）
1. **M0-1 Sidecar 权限继承与匹配粒度**：实测 `watch-tick` 调 `agentapi` 唤起会话是否继承 `agent_permissions`，并实测 `access_grants` 是按可执行名还是精确参数匹配。
2. **M0-2 心跳 Sidecar 默认禁用与占位符展开**：实测安装带权限/参数的插件 Sidecar 默认处于禁用态，并验证运行时 `${PLUGIN_ROOT}` 展开（代码仍保留 `Path(__file__).resolve()` 兜底）。
3. **M0-3 `agy plugin install ./plugin` 物理注册实测**：实测是拷贝还是软链、是否注册到 `agy plugin list` 且激活 Hooks/Sidecars，固化为 `scripts/deploy-local.sh` 断言。
4. **M0-4 Antigravity 1.1.0 Hook `fail-open` 与空 stdout 实测**：实测超时/非零/非法 JSON 的 `fail-open` 行为及 0 字节 vs `{}` 表现，作为测试基线。
5. **M0-5 `agy usage --json` 字段稳定性与异常退出实测**：核验本机真实 JSON 字段及离线/未登录退出行为，锁定 2+1 档探针解析。
6. **M0-6 跨独立仓隔离 worktree 实测**：验证外部配置 `CODEBASE_GARDENER_WORKTREE_DIR` 创建、提交与 `git worktree prune` 清理全过程无残留。
