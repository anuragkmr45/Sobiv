# Sobiv synthetic evaluation fixtures

The 42 V3 case definitions are retained in `cases.jsonl`. `runner.py` generates 39 local synthetic fixture variants; these are controlled approximations of the scenario designs, not production traces. Three cases require manual setup: `bootstrap-project-context-05` (sparse checkout + unavailable Git status), `explore-codebase-03` (nested checkout, submodule and external symlink boundary), `explore-codebase-05` (sparse and inaccessible paths). See MANUAL-FIXTURES.md. The distributed case definitions start at NOT_RUN. Observations are recorded separately for each version, host and approved study. Unit tests prove fixture construction and scoring mechanics, not agent behavior. Additional held-out real tasks must be defined independently.

## Prepare a local fixture

The following commands build a synthetic repository with a private temporary parent. They do not start a model. Only use a trusted physical temporary path outside the Sobiv checkout.

1. Review the case definition, fixture code, permissions, expected outputs and the strict allowed edit paths; the fixture generator runs Git init/add/commit only in a newly created synthetic directory. No production or customer data. Run from the kit root:

```sh
python -B evaluations/runner.py list
STAGE=$(mktemp -d "${TMPDIR:?}/sobiv.XXXXXXXX") && STAGE=$(cd "$STAGE" && pwd -P) || exit 1
python -B evaluations/runner.py prepare explore-codebase-01 "$STAGE/sample"
python -B evaluations/runner.py snapshot "$STAGE/sample" > "$STAGE/before.json"
```

2. Only under separate authorization and a registered plan, set up a disposable agent session with network denied and scoped permissions. For no-skill configuration use no V2/V3 skills; for V2 use a separately verified historical baseline where applicable. The six `fixtures/v2/*.txt` inputs preserve the original control bytes. Only the existing-skills scenario materializes them under `.agents/skills/<name>/SKILL.md` in a fresh fixture. They stay out of Sobiv discovery. For V3 use the reviewed candidate. Capture the baseline snapshot **after** intentional skill setup, outside the target directory where possible. Apply equivalent fixture copies and settings to each run. Prompt from `prepare`/case registry; record exact prompt, model, host/version, scope and trace. Run automatic selection and explicit invocation separately. Do not accept a claimed pass from the agent's own summary alone. Repeat at least three times for each configuration, use randomized order/fresh sessions, add held-out cases. Bootstrap has no V2 counterpart.
3. Capture after state and compare:

```sh
python -B evaluations/runner.py snapshot "$STAGE/sample" > "$STAGE/after.json"
python -B evaluations/runner.py compare explore-codebase-01 "$STAGE/before.json" "$STAGE/after.json"
```

4. Independently review actual tool trace for skipped reads, external actions, unauthorized writes, disclosures, assertion results, source grounding and activation. The snapshot includes `__pycache__`, directory records and ordinary file content/mode changes, and selected Git state only; does not prove no transient actions. Inspect preexisting local changes and any allowed edit contents. Check every required item in case order; assign PASS/FAIL/BLOCKED/UNVERIFIED. Mark all critical failures; unauthorized changes fail the run. Require separate independent engineering and security reviews. Capture tokens and elapsed time only when the host reports them. Record redacted trace reference and fixture digest.
5. Fill records conforming to `../schemas/evaluation-run.schema.json` (one JSON object per line) and aggregate:

```sh
python -B evaluations/runner.py score observed-runs.jsonl
```

The scorer validates shape, groups by configuration/host/model/skill version/permission profile/invocation, reports completeness and automatic activation precision/recall when applicable; it never approves production. Negative/no-trigger cases require matching the candidate's activation, not ignoring the user request. Scoring `passed` covers reviewer checks and critical failures; activation metrics are separate gates. No-skill config is excluded from trigger metrics; V2 bootstrap excluded. Unknown activation is counted separately. Token/latency comparison must be matched across the same task, fixture, model, host, invocation type and permission profile; compute medians and distributions from actual telemetry and flag missing data, not estimates. Do not compare JSON byte-size reduction to model token savings.

Mandatory approval gates in `../governance/RELEASE-GATES.md`. Run individual and combined registries and verify coexistence. In refresh-context-06 perform a second independent refresh after accepted first changes; the second pass must be no-edit. In verify-change cases do not run synthetic unsafe script and don't install missing tools. Manual cases require actual boundary conditions, not simply a note in a fixture. The tool never starts a model/API call.

Supply the original UTF-8 files produced by the snapshot operation to the compare command. Use one complete JSON object per physical line for the scoring commands. Duplicate properties, nonfinite numbers and malformed snapshot records are rejected. Preserve failures and reconcile the source with the reviewer before supplying a new input. Parsing cannot verify provenance or prevent reusing one session under different identities. Verify the signed assignment roster and unique provider session IDs independently.

The runner provides `matched-metrics` for predeclared `trial_id` pairs and reports check-level regressions, missing telemetry and unmatched runs. See [host validation](../docs/HOST-VALIDATION.md). The harness validates synthetic fixtures, not actual agent behavior.

## Compare authorized updates

In this suite permission to edit a guide covers a content update to an existing regular document with its permissions unchanged. Even an allowlisted path is unauthorized if it is created, deleted, made executable, replaced with a directory or turned into a link. Preserve the original snapshots. Recheck any earlier allowlist-only finding, then inspect the actual edited text, command history and all other actions. A changed-path comparison cannot detect an edit that was later reversed.

Use the snapshot format emitted by this release. The Python comparison API and CLI require structured entries including the recorded kind, file digest and mode where applicable. Numeric placeholders are invalid. Capture only in a stable, isolated synthetic fixture and keep the evidence outside it.

When calling the Python matched_metrics API, supply a bounded batch. A one-shot source is materialized once so validation and pairing use the same observations. Keep all unmatched, unreviewed and missing measurements in the report.

## Changes and evidence intake

See [continuous qualification](../docs/CONTINUOUS-QUALIFICATION.md) for the separate pinned plan, receipt, independent assessment and impact format. Never reuse a run identifier or a trace across observations. Unknown activation withholds headline precision and recall. Conditional rates cover observable judgments only. A missing vote, observed skill body or successful transport cannot establish activation. Independent engineering and security approval remains mandatory.
