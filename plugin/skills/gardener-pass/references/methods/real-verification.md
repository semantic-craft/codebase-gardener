# Prove a recurrence

Identify the command a maintainer can repeat, the faulty input, the expected
result and the observable failure. Record the base SHA and test environment.
Run the existing focused check first to distinguish prior failures.

## A · defect present at HEAD

1. Add one check in the repo's existing harness. Exercise the real caller.
   Derive the expectation from the contract, an incident or a known-good case.
2. Run it against unchanged production code at the offered SHA. Save the exit
   status and shortest diagnostic showing the targeted failure.
3. Confirm the failing path. Missing dependencies, syntax errors, a timeout
   in setup or a check that discovered zero tests do not count as red.
4. Apply the smallest fix. Rerun the identical command and input.
   Verify the new case was selected and a neighboring valid case still passes.

## B · defect already fixed, coverage missing

1. Locate the incident and faulty revision. Check that the regression remains
   possible and that no existing check already catches it.
2. In disposable isolated space reproduce the old behavior on that revision,
   or restore the smallest faulty change on the real path temporarily.
   Keep the offered base intact. Never reset the user's checkout.
3. Run the same new check there and observe the incident's signature.
   Remove the temporary fault. Verify the diff excludes the reproduction edit.
4. Rerun on the corrected path. An always-green case adds no evidence.
   If historical setup prevents comparison, report the gap and stop.

## Close the loop

- Type or lint rule? Run the actual compiler or linter. Require the intended
  diagnostic on the counterexample and clean output on the accepted case.
- Rendered result? Exercise the affected view and inspect the resulting image.
  State whether the check was offscreen or live.
- Fake only the unavailable external boundary. Keep production decisions,
  serialization and dispatch in the path. Never assert a mock's own behavior.
- Run the owning suite and required repo check. Read failures in full.
  Compare the final diff to the approved scope. Remove temporary artifacts.
- Report track, base, trigger, command, red diagnostic, green result and skips.
  Redact credentials, private paths and untrusted payloads from evidence.
- If required proof cannot run, preserve the work and report the blocker.
  Never represent unrun checks as passing or a passing check as proof of intent.
