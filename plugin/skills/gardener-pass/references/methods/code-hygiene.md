# Find the shared cause

Start with the offered PR and one other occurrence. Follow both callers into
production. Identify the same failure they can cause. Similar spelling alone
does not justify a patch. Pick one family below.

## Duplicate helpers

- Compare accepted inputs, empty values, units, ordering, errors and side effects.
  Write down the first input on which the helpers disagree.
- Decide whether that difference is required. Preserve distinct contracts.
  If uncertain, leave the helpers separate.
- For the same contract, select the owner already used by both layers.
  Reproduce the divergent behavior through the faulty caller.
- Move only the shared decision. Exercise both callers and the distinguishing
  input. Delete the redundant path once callers agree.
- Stop if sharing requires a new dependency cycle or a mode flag per caller.

## Spreading lint suppressions

- Inspect the original diagnostic, introduction diff and nearest unsuppressed
  case. Run the real checker with the narrow suppression temporarily removed.
- Confirm the diagnostic predicts an actual defect or broken invariant.
  Respect intentional boundaries such as generated code or vendor APIs.
- Repair the source of the warning once. Remove only covered suppressions.
  Recheck with the normal configuration and exercise the affected behavior.
- Never weaken the project rule, blanket-ignore a directory or cap the
  suppression count. Leave intentional exceptions and their reasons intact.

## Repeated workaround or prose rule

- Trace the warning back to its incident. Identify what becomes observable
  if someone forgets the instruction. Check for an existing guard first.
- Move a mechanical obligation to the common boundary. For example, centralize
  conversion of seconds to milliseconds and test a nonzero asymmetric value.
- Prove the original mistake fails there. Check every changed caller for
  double application and preserve already-normalized inputs.
- Delete only commentary made redundant by the new constraint. Retain why,
  compatibility windows, ownership, licensing and removal conditions.
- Ignore narration-only churn. No comment quotas or text-matching gates.

## Keep the patch reviewable

Return one pair of occurrences, one failing case and one preventive rule.
Exclude opportunistic renames, broad formatting, generated churn and unrelated
cleanup. If a repeated symptom has different causes, narrow to one or stop.
