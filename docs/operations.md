# 运行手册

## 安装和急停

从完整源码根目录运行 `./scripts/deploy-local.sh`。加 `--dry-run` 只校验并显示目标。仅在已独立校验时用 `SKIP_AGY_VALIDATE=1` 跳过前置校验，安装和登记检查仍需 `agy`。发布测试应使用临时 `HOME`。

以下命令在交互终端执行。先指向安装副本。需要急停时执行前两行，再核对 `paused`。

```sh
export PLUGIN_ROOT="$HOME/.gemini/config/plugins/codebase-gardener"
python3 "${PLUGIN_ROOT}/scripts/gardener.py" pause --on
python3 "${PLUGIN_ROOT}/scripts/gardener.py" status --json
```

暂停阻止新的巡检、准备和发布。另行停止在途任务并核对远端回执。确认恢复时运行 `python3 "${PLUGIN_ROOT}/scripts/gardener.py" pause --off`。

## 登记与排期

优先用 `gardener-setup`。也可替换示例中的仓库、路径、实际默认分支和 IANA 时区后执行

```sh
python3 "${PLUGIN_ROOT}/scripts/gardener.py" setup-repo --repo org/api \
  --local-path "$HOME/src/api" --default-branch main --max-open-prs 1 --cooldown-hours 24
python3 "${PLUGIN_ROOT}/scripts/gardener.py" setup-schedule \
  --weekday tue --time 09:00 --timezone Asia/Shanghai --catchup-hours 24
python3 "${PLUGIN_ROOT}/scripts/gardener.py" status --json
```

- 首次登记设水位，不追溯旧 PR。未填本地路径的仓库只能接收提议。检查 `branch_protected`，若为 `false`，请先保护默认分支。若为 `null`，保护状态未知。
- 复用同一命令原地改设置。移除用 `setup-repo --repo org/api --remove`，保留拒绝记录。
- 在 Antigravity App 审阅并一次性启用默认关闭的 **Weekly garden offer**。每小时心跳检查唯一的 `state.json.schedule`，合盖后可在 24 小时内补检。不要改 `sidecar.json`、全局配置或另建排期。
- 诊断到窗情况用 `python3 "${PLUGIN_ROOT}/scripts/gardener.py" watch-tick --no-dispatch --json`。到窗时可能查询 GitHub，预览不派发会话、不推进水位。改用 `--dry-run --json` 可在拉取增量前停止。未到窗或已处理时返回 `idle`。

## 授权、额度与交付

只读会话只看带 nonce 的摘要，PR 和评论均不能发号施令。将原提议和本人回复带到独立交互会话。一次授权绑定 `offer_id`、原话和每个选中仓库的 `offered_head_sha`。试跑只选一个仓库。分支变化后只读复核，仍需改动则重新提议。

每仓先运行 `python3 "${PLUGIN_ROOT}/scripts/gardener.py" budget`。正常档执行单项修复。低档须再次确认，只跑确定性检查并列出跳过项。预演档停止，报告 `reset_time`。任何档位都不能省略反证或仓内必跑检查。

外层控制器分两步交付。下列变量取自本次授权、准备结果和已审阅的 PR 标题及正文文件。两步之间必须完成隔离改码并结束改码进程。

1. 控制器先只读核对远端默认分支和提交与配置、授权一致，再执行准备。无法核实、发现漂移或返回 `head_drifted` 为真时停手。

   ```sh
   python3 "${PLUGIN_ROOT}/scripts/gardener.py" worktree prepare \
     --repo "$repo" --slug "$slug" --offered-sha "$offered_head_sha"
   ```

2. 只向无远端凭据、无推送权、不能调用凭据代理的工作进程开放隔离工作区。用当前缺陷或历史真实复现先红后绿，留下一个本地提交和干净工作区。外层复核授权后执行

   ```sh
   python3 "${PLUGIN_ROOT}/scripts/gardener.py" publish --repo "$repo" \
     --worktree-path "$worktree_path" --branch "$branch" --title "$title" \
     --body-file "$body_file" --max-files 5 --max-lines 200
   ```

加 `--dry-run` 只审计本地变更。正式发布由外层通过 `with-secrets` 获取最小权限凭据，仅推 `gardener/*` 并建 Draft PR。禁止改 CI、Hook、子模块或携带密钥。永不自动合并。失败时保留未发布提交，先核对远端分支和 PR，再决定是否重试。成功后核对 URL 和 `cleanup_pending`。仅在确认已发布或没有待保留工作时使用 `worktree cleanup --repo "$repo" --worktree-path "$worktree_path"`。

## 拒绝、存储与卸载

只有仓内 OWNER、ADMIN、MAINTAIN 或显式指定的 `--owner-login` 才能留下拒绝理由。可在关闭评论写明机制与原因，也可由本人运行

```sh
python3 "${PLUGIN_ROOT}/scripts/gardener.py" record-rejection --repo org/api \
  --mechanism regex-source-scanner --rationale "Use behavior tests instead" --pr 42 --scope repo
```

`--author` 必须匹配 `gh api user`。默认仅在该仓生效，明确要求跨仓时才用 `--scope global`。机制名可直接过滤，自由文本理由仍需判断。

- 状态默认在 `${XDG_STATE_HOME:-$HOME/.local/state}/codebase-gardener/`，可由 `CODEBASE_GARDENER_STATE_DIR` 指定同卷内置盘目录。备份 `state.json` 和 `rejections.jsonl`。状态损坏时暂停调度，保留原件，核对 `state.json.bak` 后再恢复。
- 临时工作区用 `CODEBASE_GARDENER_WORKTREE_DIR`，默认在 `${XDG_CACHE_HOME:-$HOME/.cache}/codebase-gardener/worktrees`，与状态分离。遇 `local_offline` 或 `VOLUME_UNAVAILABLE` 先恢复挂载，不手建替代目录。
- 卸载前暂停并关闭 Sidecar，核对未发布工作。运行 `agy plugin uninstall codebase-gardener` 并用 `agy plugin list --json` 确认。独立状态目录可供重装复用。
