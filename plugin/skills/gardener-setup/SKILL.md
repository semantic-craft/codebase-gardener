---
name: gardener-setup
description: Set up Codebase Gardener, add or remove repositories, change the weekly offer time, pause or resume.
---

# Gardener setup

For a scheduled Offer, use only the supplied [offer protocol](references/offer-protocol.md).
Run **zero commands** in that session. The steps below are interactive setup only.

Start with `python3 "${PLUGIN_ROOT}/scripts/gardener.py" status --json`.
Plain shell with no `PLUGIN_ROOT`? From this skill's directory use
`python3 ../../scripts/gardener.py status --json`. Use that prefix throughout.
For an existing setup, go straight to the requested change.

## Ask, one at a time

Wait for each answer before asking the next question. Resolve missing details
one at a time. Never infer consent from installation or a repository list.

1. **which repos should i garden?**

   Resolve each `owner/name`, its actual default branch and, if available,
   the local checkout. Check branch protection read-only. For each new repo run

   ```sh
   python3 "${PLUGIN_ROOT}/scripts/gardener.py" setup-repo --repo "$repo" \
     --local-path "$checkout" --default-branch "$branch" --max-open-prs 1 --cooldown-hours 24
   ```

   Omit `--local-path` if absent (offers only). Repeat `--owner-login` only
   for explicitly designated maintainers. Report each saved repo and branch.
   Flag `branch_protected: false` as **🔴 UNPROTECTED**. Flag null as **unknown**.
   Recommend protection before a trial. Verify the enrollment watermark.
   Start here. Never offer old PRs retroactively.

2. **which day and time should the weekly offer go out?**

   If unsure, suggest Tuesday 09:00 in the user's timezone. Confirm the
   IANA zone and local time. Use `mon` through `sun` and 24-hour `HH:MM`.

   ```sh
   python3 "${PLUGIN_ROOT}/scripts/gardener.py" setup-schedule --weekday "$day" \
     --time "$time" --timezone "$zone" --catchup-hours 24
   ```

   Read back the single `state.json.schedule`. A sleeping Mac can catch up
   within 24 hours. Tell the user to review and enable the bundled **Weekly
   garden offer** heartbeat Sidecar once in Antigravity App. Disabled by default.
   Leave it off if the Offer session would have command or write access.

3. **want a one-time gardening pass now?**

   Show the eligible Q1 repos with current default-branch HEADs and a unique
   trial offer_id. Explain the scope (one local pass, at most one draft PR).
   Stop unless the user explicitly answers `yes`. If Q1 covered multiple repos,
   ask which single repo to trial first and wait for one choice.
   Hand the offer_id, selected repo_id, displayed full offered_head_sha and
   exact replies to `gardener-pass`. Missing checkout or SHA? Resolve it and
   ask again on the new snapshot. Never use a trial to approve future passes.

## Change in place

- Add or update via `setup-repo` with only the requested options.
  Remove via `setup-repo --repo "$repo" --remove`. Keep the rejection history.
- Replace the time via `setup-schedule` above. Pause via `pause --on`,
  resume via `pause --off`. Verify with `status --json`.
- Update `state.json` through the CLI only. Never add a second schedule,
  edit `sidecar.json` or touch `~/.gemini/config/config.json`.
