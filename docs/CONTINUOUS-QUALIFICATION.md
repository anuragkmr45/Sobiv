# Requalify a change

Use the complete package in the isolated reviewer environment. Keep the study, plans, receipts and votes outside all evaluated workspaces. The two offline programs in this guide only validate and summarize records. A trusted controller must observe behavior and authenticate input pins separately. Do not accept an agent-supplied plan, invented self-rating or unverified receipt.

## Freeze the comparison

Before exposing a task, fix the eligible arms, randomized order, repetitions, prompts, expected routing, checks and failure criteria. Freeze a blinded holdout before tuning. Use identical neutral task inputs and equivalent permissions for matched comparisons. Keep separate cohorts for automatic selection, explicit invocation, helper access, coexisting catalogs and second passes. Register the sample size, estimator, stopping conditions, handling of interruptions and exact security boundaries. Verify deterministic controls and [host isolation](HOST-VALIDATION.md) first.

Use `evaluations/continuous.py` as the versioned format contract. The object has `format` set to 1, a `components` object and an ordered `slots` array. Each component name maps to a kind, SHA-256 and list of required component names (`requires`). See the constants REQUIRED, KINDS, SLOT and RECEIPT and the synthetic example in [the contract tests](../tests/test_rc8_continuous.py). Pin all execution inputs, including the actual provider, model, effort, instruction hierarchy, tools, eligibility, installed catalog and its transitive resources. The controller verifies the full list of names, files and pins. Include downstream users, memory, parser and dependency versions, budget, policy, recovered state and project contracts wherever they change behavior. Fingerprints use compact, key-sorted ASCII-escaped JSON encoded as UTF-8, without non-finite numbers. File pins hash the original bytes.

~~~sh
python -I -B evaluations/continuous.py impact "$OLD" "$OLD_SHA" "$NEW" "$NEW_SHA"
python -I -B evaluations/continuous.py reconcile "$NEW" "$NEW_SHA" "$RECEIPTS" "$RECEIPTS_SHA"
python -I -B evaluations/assessment.py "$BUNDLE" "$BUNDLE_SHA"
~~~

- `new_exposure` includes changed execution inputs and added slots. Re-run only affected behavioral cells after checking fixtures, scope, commands and disposable-host controls. Reuse an unchanged cell only if provenance, applicability, quality and the original receipt still agree. Retired rows remain historical. Never count reuse as a new session.
- `regrade` means repeat offline grading on the original evidence. Use `reanalyze` for changed comparison code. Changes to what a model actually saw or could do require a fresh exposure. Invalidate incomplete contracts.
- Require one admissible receipt per planned slot and a unique session, turn, result, evidence and trace for each completed attempt. Reconcile every attempt including aborted starts with the append-only controller ledger first. Keep a separate pinned attempt history. Register replacement or recovery slots explicitly. Never retry a possibly submitted turn automatically. Mark missing assignments NOT_RUN. Preserve BLOCKED, INVALID and FAIL. A captured completion begins UNVERIFIED even if all objective checks pass. Report missing telemetry and incomplete slices with their original denominators.

## Bind and assess

The assessment bundle embeds one plan, its envelopes and a `facts` array. Link each fact to one completed receipt. Use `screen` and `bind_rows` in [assessment.py](../evaluations/assessment.py) for required identity, eligibility, criteria, all-mandatory checks, unscored draft, objective observations and evidence fields. Bind the result, evidence and execution pins, slot checks hash, rubric, objective data, flags and draft in that order with `digest` over an array. This is `evidence.record_binding`. Hash the whole evidence object for `binding`. Verify the bundle pin against the controller's independently retained, trusted manifest. Schema and hash checks alone cannot verify source truth.

Assign different, authenticated independent engineering and security reviewers. For each row inspect actual prompts, source lines and timing, tests, denied operations, postimages, output and unsupported conclusions. Inventory atomic claims and required dependencies before computing rates. Distinguish verified, blocked, missing and unknown evidence. Judge routing from observed use separately from catalog delivery. Record ordered check verdicts, evidence pointers, abstentions and critical findings. Retain both opinions. Conflicts require another independent adjudicator referencing both signed records. The [review tests](../tests/test_rc8_assessment.py) use synthetic inputs only.

Verify identities, independence, signatures, scope and exact digest of every returned judgment outside the tool. Only then supply the pinned object containing `assignments` and `reviews` with `--verified-returns PATH SHA256`. Preserve all critical findings even if an adjudicator disagrees. Abstentions keep unsupported rates unknown. Before any optional blind grader, require genuine independent, adjudicated held-out labels, recorded disagreements, abstentions and critical misses. Never transfer a reviewer verdict into an evaluated session.

Compare check-level losses only on matching conditions. Retain failures, unknown coverage and exclusions. Keep tool bytes, cumulative reported tokens, nested cache counts, wall time and actual context occupancy separate. Test new scope, secret and injection risks first. Require the [full release gates](../governance/RELEASE-GATES.md) and independent sign-off. Neither program approves or starts a release.
