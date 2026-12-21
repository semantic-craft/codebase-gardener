# Codebase Gardener

Turn recurring mistakes in merged PRs into small, tested fixes. Each approved
pass can produce one draft PR. You decide whether to merge.

1. Ask **gardener-setup** to register your GitHub repositories and local
   checkouts. Choose a weekly time and timezone. Enrollment starts today.
   A one-time trial requires an explicit `yes` and one repository.
2. For scheduled offers, review and enable **Weekly garden offer** once in
   Antigravity App. It starts disabled. Without a Sidecar, use manual setup
   and trials. No credible recurrence means no message.
3. Reply `yes` to accept all actionable rows or `only 1, 3` to select a subset.
   Continue with **gardener-pass** in a separate interactive session with the
   original offer and approval. A changed HEAD needs fresh approval.

Use Python 3.9+, Git and authenticated GitHub CLI. Coding requires a local
checkout and a worker isolated from remote credentials. Only the external
publisher uses `with-secrets` for a draft PR. No automatic merge.

Ask **gardener-setup** to reschedule, remove a repo, pause or resume.
From this installed plugin directory you can also run

```sh
python3 scripts/gardener.py status --json
python3 scripts/gardener.py pause --on
python3 scripts/gardener.py pause --off
```

Settings and owner rejections live under `~/.local/state/codebase-gardener/`
by default. Keep that directory on the same volume as your home directory.
