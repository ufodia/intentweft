# Review protocol

## Finding contract

Write each material finding with:

1. The violated or threatened requirement and its origin.
2. Source anchors and observed facts.
3. A realistic trigger, the affected party, and the consequence.
4. Severity and confidence, assessed independently.
5. The smallest coherent correction.
6. A check that would establish resolution and its current execution status.

Do not report a generic best practice as an observed defect. Combine findings with the same root cause and correction. Surface material problems even when fewer than three findings exist. A clean control case should produce no invented defect.

## Severity

| Level | Consequence under the stated scenario |
| --- | --- |
| Critical | Credible severe, widespread, or irreversible harm such as destructive loss or broad unauthorized access. Explain exposure and prerequisites. |
| High | A core requirement fails with substantial user, financial, privacy, or operational impact. |
| Medium | Bounded incorrect behavior or recoverable operational impact. |
| Low | Minor consequence, maintenance issue, or small ambiguity with a concrete cost. |

Do not infer likelihood from severity. State prerequisites and exposure in words rather than assigning a fabricated percentage.

## Confidence

- `confirmed`: directly demonstrated by inspected evidence or a relevant reproduction. Specify whether confirmation is static or runtime.
- `inferred`: the causal path is supported but a condition or execution remains unverified.
- `unknown`: available evidence cannot establish the claim. Prefer an unknown item over a dramatic defect assertion.

## Status and acceptance

Use `open` until the issue is addressed. Use `resolved` only with fresh evidence relevant to the fix. Use `accepted` only for a risk explicitly accepted by an authorized user, linking that decision with `acceptance_source_ids` in JSON. Reference the statement or decision document that records acceptance; a successful command is not a user's risk acceptance. Agent preference is not risk acceptance. Report accepted risks visibly; their acceptance does not make the underlying behavior correct. An unmet requirement still prevents a ready verdict until the requirement is explicitly revised or met.

Keep an open finding with `unknown` confidence in the insufficient-evidence category unless another supported blocker already requires action. Its severity describes the possible consequence, not an established failure.

## Required and optional checks

Treat checks as required unless their omission cannot change the scoped conclusion. A required `not-run` check blocks readiness even when other checks passed. An optional `not-run` check must state why it is outside the evidence needed for this conclusion. Any relevant failed check still requires action, including one originally described as optional. Do not relabel a necessary production check as optional merely to obtain a ready verdict.

When a shared package changes, trace the affected behavior through direct and transitive consumers, including unchanged apps. Check actual imports and generated inputs against declared dependencies. For removed edges, inspect the previous graph too. Match the required consumers to the executed tests and verify which package each test resolved. A cached result counts only if its inputs cover the candidate change. For example, a passing app test using yesterday's formatter leaves today's date display unverified. Rerun against the candidate when authorized or mark the missing check `not-run`. [Matthew Blode's monorepo guidance](https://github.com/mblode/agent-skills/blob/84b523af28655c6b197c67b655218b0b2ac0930c/skills/agent-ready-repo/references/monorepo.md)

When a required test moves or is removed, trace its active invocation through scripts, task targets, or workflows, including callers outside the diff. Resolve the working directory and test selector. When authorized, run the affected entry point and check which cases actually executed. Record a confirmed dangling path as a finding. If a test was replaced, check that the caller reaches the replacement and that the replacement still exercises the requirement. Keep configuration validation and unrelated suite results scoped to what they checked. [Gstack's test-runner reference check](https://github.com/garrytan/gstack/commit/7d9e9d6b0aa59fbf57486e671e243f8534232026)

When a test is decisive and its ability to catch a concrete requirement failure is unclear, replay it against known-good behavior and one deliberate requirement violation in a disposable fixture. Keep the test invocation and the relevant setup fixed. Verify that the targeted assertion passes for the good case and fails for the intended violation. A setup error, unrelated crash, or missing assertion leaves its sensitivity unverified. If the violating control passes, record a gap in test coverage and assess the actual candidate with its own evidence. [Gstack's targeted test coverage check](https://github.com/garrytan/gstack/commit/e29d8e457d9c2267f433fef2b63363c408e0bd4f)

When a decisive test substitutes a dependency, trace the responses, errors, or side effects that affect its assertion to an independent current source, such as the applicable interface contract, an authorized recording, or a contract test. If a relevant discrepancy is found, replay the same input with a contract-faithful fixture when possible. For example, a provider that acknowledges a queued job has not confirmed completion. If fidelity remains unknown, report the test result for the fixture and leave the dependency-specific claim unverified. [Matt Pocock's test-double example](https://github.com/mattpocock/skills/commit/5bcbabacf49c8158152a05ce361e0b5b846dd888)

## Verify a replacement against a reference

Use this procedure for a migration or replacement whose compatibility requirements depend on a working reference. Identify where the requirement is agreement with that reference and where a product promise or invariant needs its own check. A known old defect can recur in the replacement.

1. Record the exact reference and candidate builds, the environment or fixture versions that affect the outcome, and the comparison code or rule. Name required paths, input groups, and allowed differences before seeing results. Save separate evidence for a moving reference when its revision changes.
2. Qualify the comparison with two disposable controls. One pair should agree. In the other, change one requirement-relevant value and verify that the comparator reports the difference at the intended step. If an ignored field or tolerance hides the control, revise the comparison before interpreting matches.
3. Replay the same safe input and starting state. When a dependency varies, replay one authorized synthetic or recorded reply into both paths and compare what each path sent to that dependency separately when it matters. Compare durable effects such as file creation, delivery, or ledger entries at their destination using isolated test storage. Separate live traffic, access, and mutating actions from the verification request.
4. For each required group, report eligible pairs, matches, mismatches, skipped pairs, and errors. Give the reason for each exclusion and point to the first meaningful divergence. Recheck downstream after correcting an earlier mismatch. Use `not-run` or an explicit unknown for unavailable required evidence. An established violation still supports `needs-action`.

For example, a replacement thumbnail exporter must preserve dimensions and create one saved record even when a job retries. Both exporters can return the same image and generate duplicate records. Compare the image properties for the agreed inputs, reject a deliberately swapped dimension in the comparison control, then count records by job ID in disposable storage. A single record on an ordinary run supports that case. A missing retry run leaves the retry requirement unknown. Two records on a retry demonstrate the violation even when the reference has the same defect.

The framework is informed by the pinned [verification-methodology skill](https://github.com/magnus919/agent-skills/blob/13a9d2cf7fa17099b6cd2c620eb777d840d38734/verification-methodology/references/live-reference-verification.md) and [Anthropic's migration report](https://www.anthropic.com/research/migrating-api-to-rust).

## Replay competing events

Use this when a retry, timeout or delayed response can affect newer work. Derive a small rule from the requirement before inspecting outputs. For example, after two searches, only the latest query may supply the visible results. Model that with a query ID and expected result independently of the implementation.

1. Identify which events can actually change order. Respect guaranteed ordering. Start each replay from the same isolated state and control time with an injected clock or explicit timestamps. Include the exact deadline when relevant.
2. Run the ordinary order and a competing order. Compare the observable result or side effect to the rule after **each** step. An older response can briefly replace the current results even when a later refresh makes both final screens identical.
3. Keep the shortest reproducing sequence, times and first expected versus actual difference. When fixing the issue, replay that sequence on both revisions and retain a passing control. Report any untested ordering as a coverage limit when material. A missing test alone cannot establish a defect.

Method inspired by [gstack's stateful review guidance](https://github.com/garrytan/gstack/commit/890dfcdb87724eff75b8e1b2b189b6480f550830).

### Check whether the retry exercised duplicate handling

For a lost reply after a write, trace the first commit, reply loss, retry and receiver decision under the same operation ID. Identify where duplicates must be suppressed. If a client canceled the retry upstream, the receiver check is `not-run`. A gap in the trace leaves arrival unknown. Neither case proves receiver behavior.

Compare durable effects for that ID immediately and once all related work has settled under the documented contract. A pending worker makes an early single record inconclusive. A second forbidden effect establishes a failure even if later cleanup restores the count. Use isolated data for any authorized replay.

Adapted independently from Magnus Hedemark's checks for [retry coverage](https://github.com/magnus919/agent-skills/commit/a68447e456b801378bd12a40e831a2a7fd9554bd) and [late effects](https://github.com/magnus919/agent-skills/commit/e8a795e07b99eec34920543f0316028e5235cd33).

## Verify the effect of a scheduled job

Identify the schedule, job revision, effect required by policy, and furthest destination you can inspect. For an authorized replay, use the normal scheduled entry point, synthetic data, and an isolated destination. Confirm the destination before starting and fix the clock if timing changes eligibility. Derive the expected destinations and counts from the approved policy and fixture independently of the job's output.

Check the preview for visible content, the run receipt for execution, and the destination records for the required effect. Where identity or count matters, compare both. An observed discrepancy fails the effect check. If the destination is unavailable, mark the effect check `not-run` and its requirement `unknown`. In a read-only review, use existing authorized evidence and record which boundary it reaches.

For example, a scheduled digest should go to two opted-in teams once each. The scheduler succeeds and the preview renders. The test destination shows one copy for the first team and one for an opted-out team, so the count matches while delivery eligibility fails. Check the same fixture after a repair and confirm that both opted-in teams still receive one copy each in the test destination.

This procedure was informed by the [scheduled verification example](https://github.com/magnus919/agent-skills/blob/987cb938b3872d93393bf16eee5d7400f932e3de/verification-methodology/references/evidence-standards.md#worked-example-a-scheduled-reminder-dry-run).

## Match release checks to a GitHub revision

Use only permitted read-only evidence for non-mobile projects. Respect restrictions on hosted jobs. Never start, repeat or cancel a run to fill an evidence gap.

1. Identify the required jobs, repository, workflow, event, ref and full SHA that policy expects to be tested. A pull request's merge revision can differ from its branch tip. Match all applicable fields.
2. If a commit search is empty, check a recorded run ID or inspect a bounded set of recent runs for that workflow. Reject unrelated successes. Record the search boundary. If access, pagination or conflicting records leave the applicable run uncertain, keep the check unresolved.
3. For each required workflow, trace attempts by run ID and number. A partial rerun replaces results for jobs it repeats, including downstream jobs that run again. Carry forward an earlier pass only for a required job demonstrably unaffected in that same run. Never fill a gap with an unrelated run. Cite the attempt and result for each required job.

A current required failure warrants `needs-action`. Missing or pending evidence leaves its requirement `unknown` and cannot erase a separate failure. Passing checks alone say nothing about publication.

See [GitHub's rerun behavior](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/re-run-workflows-and-jobs). The fallback check was inspired by [gstack's late-indexing case](https://github.com/garrytan/gstack/commit/59263ffc4d11dcf310d05dd54c3241515fd312a7).

## Check a JUnit report

When a check relies on a local JUnit XML report, confirm its revision, job, test selection and attempt. Run the helper against a stable copy with an explicit project root.

```sh
python -I -B "<skill-dir>/scripts/evidence.py" junit test-results/junit.xml --root .
```

The helper counts each named test case once across nested suites. Compare its SHA-256 with the retained file source. The JSON omits names and logs. Inspect the original privately to identify the assertions behind a requirement.

- `all_reported_passed` exits 0. Check that the intended tests appear in this report before crediting a requirement. A filter can leave a perfectly green subset.
- `review` exits 1. Check for skipped or missing cases, retry markers, unknown outcomes and inconsistent totals. Record an unexecuted required check as `not-run` and keep its requirement unknown. Explain any legitimate optional skips.
- `failures` exits 1. Retain observed failures and errors even if a counter says zero. `retried` overlaps the outcome counts. Check the runner's attempt history before interpreting a retry.

One UTF-8 JUnit file up to 8 MiB is supported, with unqualified `testsuite` or `testsuites` elements. Extension fields and suite totals differ across runners. Positive disabled counts need review. Unsupported structures, DTDs, invalid files or missing JSON leave the check unverified. No tests are run. The command does not edit the assessment.

The case-level comparison was inspired by [Testland QA's JUnit analysis](https://github.com/testland/qa/blob/cfa6817f796fccdc1e7e70aecf3233a848ff83e5/plugins/qa-test-reporting/skills/junit-xml-analysis/SKILL.md) (MIT). See also [Surefire retry markers](https://maven.apache.org/surefire/maven-surefire-plugin/examples/rerun-failing-tests.html).

## Check a tracked build output

Trace the packaging or delivery entry point to the exact artifact users will receive. Include that artifact in the review when its behavior matters, even if its path is absent from the diff. Record the candidate snapshot, generation inputs, and relevant toolchain. Use the authorized build procedure to regenerate into a disposable location while preserving the reviewed artifact.

For deterministic output, compare the regenerated and delivered bytes or hashes before omitting a generated diff from manual inspection. Review the relevant inputs, generation rules, and packaging separately. For variable output, identify the expected variance and check the required content or behavior on the deliverable itself. When the necessary comparison cannot run, leave that criterion unverified.

For example, the release packages an offline appointments page. The policy changed the booking window from 30 days to 12. The tracked page is unchanged and still displays 30. A clean build from the candidate inputs produces a 12-day page, exposing a delivery mismatch even though the source change is correct.

This check was informed by [gstack's generated-artifact verification](https://github.com/garrytan/gstack/commit/1463be9bdaca5e9c7f9123bf0901f97de93819a5).

## Scope by mode

For preflight, evaluate the proposal and exposed integration points. Do not imply that unimplemented behavior ran. For review, inspect the requested diff or document and dependent paths required to assess it. For verify, revisit the actual correction and nearby regression boundaries. For handoff, preserve source provenance and next actions without re-auditing the entire project.

Stop broadening when each material requirement has evidence or an explicit unknown, findings have actionable resolution steps, and remaining access limits are stated. Expand only where a discovered dependency changes the conclusion.

### Choose the Git snapshot

Start with the target the user named. For a commit range or pull request, identify the base and target revisions. For a proposed commit, check the staged patch with `git diff --cached`. For a review of current work, inventory the authorized paths with `git status --short --untracked-files=all`. Check the staged patch with `git diff --cached`, the unstaged patch with `git diff`, and relevant untracked files by reading them directly. Stay within the requested scope and inspect ignored files only when specifically authorized and relevant.

If both the index and working tree change the same file, attach findings to the version that contains the behavior. Record the base and the inspected states. For index evidence, cite the staged blob or retain the inspected command output as an execution source. A working-tree fingerprint describes the bytes on disk.

For example, the committed export configuration sets three retry attempts. The index changes it to zero and an unstaged edit restores three. A combined `git diff HEAD` shows neither edit. A proposed-commit review catches the indexed value. A current-work review also checks an untracked retry configuration for the new export route if that file belongs to the change.

This check was informed by the [code-review working-tree update](https://github.com/mattpocock/skills/commit/793bb190af8077b579b3d0e1b6dcfc5f41c21f6f).

#### Review a session spanning several commits

When the user asks about the whole session, use its recorded starting revision and final tip. An explicit range or staged-only request takes precedence. Confirm ancestry before using `git log --oneline BASE..TIP` to inventory the range and `git diff BASE TIP` to check the net change. Substitute verified revisions. Reconcile commits with the session record, separating concurrent work and any remaining in-scope edits. A clean status or a final documentation commit can hide an earlier implementation change.

Trace findings to the first relevant change and check whether they still hold at the reviewed tip. Record a reverted defect as historical unless it left an observable effect. If history was rewritten or the start is missing, use recorded commit or patch evidence and name the coverage gap. Avoid guessing the boundary from time, author or the last commit.

Inspired by [Matt Pocock's session review update](https://github.com/mattpocock/skills/commit/830563b137a12139f022e76a3cdea95617620e44).
