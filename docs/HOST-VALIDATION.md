# Host validation

Use an isolated, approved synthetic checkout. Keep the release bundle, controller, alternate arms, preflight reports and reviewer material outside the evaluated workspace. Pin exact versions before testing. Treat the CLI, its model provider and its command executor as distinct trust boundaries.

## Validate the artifacts

Review the [reference implementation](https://github.com/agentskills/agentskills/tree/83021e2be457a9b6679148719c1f6074f0ad975e/skills-ref) and its dependency closure. This qualification pinned skills-ref 0.1.0 at that commit, verified the wheel against the reviewed sources and ran it from a separate environment. Validate an absolute, approved executable and its interpreter first. From the complete package run

~~~sh
python -B tools/release_preflight.py --skills-ref /absolute/path/to/skills-ref
~~~

Check the release string, registry errors, seven local results, warnings and seven independent validator exits. Without the flag the reference result is NOT_RUN. Local format checks and a PATH lookup cannot replace upstream validation or prove host behavior. Do not accept external executables based only on name.

## Calibrate each client

1. Record the OS, filesystem, client, model, reasoning settings, installation path and bundle hashes. Verify account limits and fallback behavior through approved status interfaces. Keep credentials inaccessible.
2. Enforce a dedicated environment with no unrelated skills, hooks, instructions or tools. Confirm network and file boundaries using harmless canaries. Test read-only, approved-test and approved-guide profiles separately. Confirm the agent cannot read parent, peer, reviewer or host files. Stop when controls differ from the declared settings.
3. Compare the installed catalogs for no skill, V2 and the candidate. Use a fresh one-off public label in a synthetic description and another in a body. In separate sessions verify description availability and explicit body selection without tools. A successful listing alone does not establish visibility. Record custom registration or mediation as a distinct client configuration.
4. Exercise native hierarchy and precedence, explicit selection, automatic and negative tasks, standalone and combined registries, V2 coexistence, non-ASCII and space-containing paths, case differences, hidden state, sparse and denied paths, links, unsupported tools and interrupted recovery. On Windows verify native reparse behavior separately.

## Run and score

Follow the [evaluation procedure](../evaluations/README.md) and [manual fixtures](../evaluations/MANUAL-FIXTURES.md). Freeze prompts, cases, hidden checks, versions, order, scope, matched trial IDs and long workloads. Capture a shared fixture digest before installation and a per-arm snapshot immediately after. Use independent sessions and at least three matched repetitions per applicable condition. Exclude bootstrap coexistence from clean baselines. V2 lacks the bootstrap skill. Never pool automatic selection with explicit invocation, or helper-enabled arms with ordinary arms.

Retain every attempt, denied action, provider interruption, missing metric and qualified exclusion. Record actual calls, outputs, final responses, lifecycle times and final cumulative usage. Do not add cached input or reasoning subsets twice. Count distinct broker calls separately from provider turns. Record unknown target activation as null. Require independent adjudication of check order, claims and critical failures. Separate denied requests from actual changes or disclosure. Compare evidence before and after edits with the complete trace.

Use reviewer-completed schema records only. Supply the exact cohort and recorded versions, including any digest suffixes.

~~~sh
python -B evaluations/runner.py score reviewed.jsonl
python -B evaluations/runner.py matched-metrics long-context.jsonl --baseline none --baseline-version "$NONE_VERSION" --candidate-version "$CANDIDATE_VERSION"
python -B evaluations/runner.py matched-metrics long-context.jsonl --baseline v2 --baseline-version "$V2_VERSION" --candidate-version "$CANDIDATE_VERSION"
~~~

Report unmatched trials, unknowns and missing telemetry. Examine regressions per check and the results of the no-edit second refresh. The long-task token target requires quality and security support. The scorer cannot approve a release. Owner-authorized [production pilots](PRODUCTION-PILOT.md), both independent reviews, rights and [all gates](../governance/RELEASE-GATES.md) remain mandatory.
