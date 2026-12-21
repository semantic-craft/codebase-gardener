# Push the rule upstream

Write the recurrence in one sentence. “When ___ reaches ___, users see ___.”
Name the cheapest place that sees every affected input and knows what is valid.
Find a legitimate neighbor that must remain allowed.

## Try in order. Stop at the first viable layer.

1. **Architecture** — remove the path to the mistake.
   - Route both callers through the existing owner of the invariant.
   - Delete the duplicate write or conversion. Close the old entry point.
   - Check alternate constructors, retries and imports for a second path.
2. **Types** — make the bad combination unrepresentable.
   - Separate units or split impossible flag combinations into variants.
   - Validate untyped input at the boundary. Keep the typed value downstream.
   - Compile the failing caller and a valid neighbor. Avoid casts as fixes.
3. **Lint with a repair** — reuse a compiler or parser that sees the construct.
   - Scope to the offending operation. Supply the safe replacement.
   - Exercise the real linter on a hit and a near miss.
   - Reject a rewrite that changes evaluation order or repeats side effects.
4. **Behavior test** — exercise the production path through a stable interface.
   - Use an observed input and independently known output or side effect.
   - Assert the consequence at the boundary a caller depends on.
5. **Minimal prose** — reserve for decisions requiring human judgment.
   - Check whether an existing rule already says it. Prefer one local pointer.
   - If only prose remains, report the gap. No prose-only rule PR in v0.1.

## Check cost and reach

- Name the higher layer you ruled out and its concrete cost or blind spot.
- Run the counterexample and valid neighbor through the chosen layer.
  A rule rejecting both is too broad. A rule missing the original is inert.
- Inspect the actual hot check before adding work. Time the same command
  before and after. Stay inside the repo budget. Reuse its test discovery.
- No regex over UI strings, prose or source layout. No comment-count ratchet,
  hardcoded file inventory, document line limit or commit-body template.
- No standalone imitation of production logic. Keep full history scans,
  packaging, cold installs and broad hygiene sweeps in release checks.
- Remove a superseded instruction only after showing equivalent coverage.
  Keep the reason for a non-obvious exception next to its owner.

If the viable layer crosses the patch cap, narrow to one proven path or stop.
Never distribute a single rule across several speculative PRs.
