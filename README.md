# Codebase Gardener

**Phase 2/3 MVP · v0.1.0 · Agent Plugins 1.1.0**

Codebase Gardener 从新合并的 PR 中找反复出现的工程问题。比如两个调用方各自修补了超时换算，园丁会提议把换算收回同一个入口，再用原来的错误验证这条约束。没有可靠线索时保持静默。

## 开始使用

使用包含 `plugin/scripts/gardener.py` 的完整源码包。准备 Python 3.9+、Git、已登录的 GitHub CLI 和 [Antigravity CLI](https://antigravity.google/docs/getting-started/?tab=cli)。在仓库根目录运行

```sh
./scripts/deploy-local.sh --dry-run
./scripts/deploy-local.sh
```

1. 调用 `gardener-setup`，逐项选择仓库、每周提议时间和是否立即试跑一个仓库。首次登记从当前进度开始。
2. 如需自动巡检，在 Antigravity App 审阅并启用默认关闭的 **Weekly garden offer**。也可保留手动模式。
3. 收到编号提议后，回复 `yes` 同意全部可执行项，或用 `only 1, 3` 限定范围。独立交互会话中的 `gardener-pass` 逐仓核对授权、HEAD 和额度。每仓最多一个问题、一份 Draft PR。合并由你决定。

## 文档与开发

- [运行手册](docs/operations.md)涵盖暂停、排期、拒绝记录、隔离发布与卸载。
- [兼容性](docs/compatibility.md)说明宿主能力、手动路径与验证边界。
- [设计计划](docs/DESIGN_PLAN.md) · [架构决策](docs/adr/README.md) · [评审记录](docs/REVIEW_LOG.md) · [协作规约](AGENTS.md)

只有 `plugin/` 随包分发。两轨合流后，提交前跑 `./scripts/check` 和 `./scripts/check-e2e`，发版前另跑 `./scripts/check-release`。MVP 尚待真实仓库试用和发版签收。

灵感来自 Lauren Tan 的 `samwise` 与 `pstack`。
