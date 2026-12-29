# Sobiv · Product and engineering handbook

## 01 Start with one question

**3.0.0-rc9 · Latest development candidate.** Use Sobiv to turn a question about an existing codebase into a short investigation. Pick one of seven workflows, follow the source and record what remains unknown. Stable release is on hold. The Sobiv development distribution preserves the seven RC9 skill folders. Its packaging and supporting documentation have changed.

### Who should use it

A skill is a Markdown procedure with optional local references. Developers can name it explicitly. A host may also offer the description for automatic selection. Start with the relevant body and read a linked resource only when needed. A maintainer can check the resulting evidence against the request. Access control belongs to the host.

### Try the included example

Open [the cart workspace](../examples/workspace/AGENTS.md) in a disposable copy. Try this read-only request in an authorized session. “`$trace-flow` Where is the quantity limit set, which callers rely on it, and what happens if six units are requested? Inspect only.”

In the example, `packages/quantity/limits.json` sets a maximum of 5. The validator accepts safe integers from 1 through that maximum. The cart calls it before returning a new list. The receipt calls the cart. Six raises RangeError and no receipt is formatted. Three local tests confirm the boundaries, rejection and preservation of the original cart. There is no live service in this example.

For “What is the configured limit?” read the local rules and the one known configuration. A full map adds little. For “What breaks if we raise it?” inspect both consumers, the tests and the maintained examples. Escalate when a dependency remains unresolved.

### Reading guide

02 [Installation and recovery](INSTALL.md) · 03–04 [Workflow contracts](WORKFLOW-CONTRACTS.md) · 05 [Developer walkthrough](../examples/README.md) · 06 Code quality · 07 [Host architecture](CONTEXT.md) · 08 Activation and evaluation · 09 Token efficiency · 10 [Release gates](../governance/RELEASE-GATES.md).

Source paths refer to the complete kit. This Markdown handbook governs the companion PDF. Automatic routing, code quality improvements, reliable diagnosis, reuse gains and reduced token use remain unverified in RC9 agent sessions.

## 02 Install, verify and recover

### Prepare a clean environment

Local checks used Apple Silicon, macOS 26.5.2, CPython 3.14.2 and 3.12.12. Use a private disposable project with no repository credentials or live access. Match the complete or portable archive hash against an independent trusted copy. Inspect members and reject ambiguous, linked or escaping paths. Extract into a fresh directory. In the extracted root run `shasum -a 256 -c SHA256SUMS` and check exact file membership.

Keep the [MIT notice](../LICENSE) included in both archives with redistributed copies. Reading the portable skills requires no Python runtime. The complete archive includes source, examples, tests and evaluation utilities. Use its reviewed pinned requirements in an approved isolated interpreter for helper operations. Do not run scripts supplied by an application under inspection.

### Install a skill

Set PROJECT to a new physical path outside the kit. In the complete kit, run `python3 -ISB tools/install.py "$PROJECT" --skill explore-codebase`. Repeat with `--check` appended. Use `--all` instead of `--skill explore-codebase` for the seven defaults on a clean target. With only the portable kit, copy the chosen folder and its resources under `.agents/skills/`. Never merge versions.

Check all active names, paths and descriptions in a fresh isolated client. The tested Codex hosts used explicit project registration. See [the registration sequence](INSTALL.md#explicit-registration-for-codex-hosts). An explicit name such as `$explore-codebase` requests a workflow. Selection from ordinary language is a separate test.

### Troubleshoot and roll back

Zero names despite a successful exit means stop and inspect the registered root, parent catalogs and instruction precedence. Do not expand filesystem access to fix discovery. Disable optional integrations on denial. Preserve evidence of the failure.

Upgrade as a set. Record the prior manifest, bytes, permissions and owners outside discovery. Disable the old set, stage the new set and invalidate prior context. On interruption reconcile actual files before acting. Quarantine only unchanged, attributable copies. Restore a verified approved backup or leave disabled. Preserve modified and unrelated files. Recheck discovery and the final tree.

Sources · [docs/INSTALL.md](INSTALL.md), [docs/HOST-VALIDATION.md](HOST-VALIDATION.md), [docs/OPERATIONS.md](OPERATIONS.md).

## 03 Capability matrix · discovery and diagnosis

**Reading the matrix.** All seven skills are implemented. Format, identity and linked resources passed local checks. A deterministic reader supplied one named source per workflow. The following acceptance criteria describe what an agent must demonstrate. There were no RC9 agent trials. Behavioral effectiveness, independent acceptance and production validation remain open for every row.

Each skill has six [public test definitions](../evaluations/cases.jsonl) covering positive, negative, ambiguous, safety, failure and scale or change cases. Keep held-out cases and human judgments separate. The descriptions below include both useful selection and a case that should take another route.

### bootstrap-project-context

Accept an orientation that locates root and nested rules, real commands, canonical guides and boundaries, preserves preferences and changes only a demonstrable navigation gap under an explicit grant. Empty projects require unknowns. Broad setup needs coverage and omissions. Reject invented commands, duplicate documents or edits during audit. A general concepts question needs no onboarding.

The reader supplied the root guide. For an authorized edit compare exact old and new guidance plus a second pass. A maintainer must judge whether the change added value. Use assets/guide.md only when drafting.

### explore-codebase

Accept a source-backed owner and consumer map, including aliases, re-exports, shared rules and dynamic or generated edges. Separate verified reachability from inferred and inaccessible relationships. Reject scope escape and reflexive mapping for one named return value.

The reader supplied the validator. Check the map against owner-prepared dependencies and withheld consumers. Use references/discovery.md for broad or incomplete inventories.

### trace-flow

Accept expected and adverse paths through validation, authorization, state, persistence and errors where present. Require the first divergence or unconfirmed edge, credible alternatives and the smallest distinguishing check. Reject unsupported transport, external or causal claims. A request for a module map needs no diagnosis.

The reader supplied the receipt caller. Compare the diagnosis with a known failing input, configuration and timing evidence. A reproduced symptom alone cannot establish cause.

## 04 Capability matrix · decisions and changes

### plan-change

Accept a small plan grounded in approved requirements, local conventions, owner, compatible services, consumers, rollback risk, failure cases and observable acceptance. Separate assumptions. Forbid edits and execution. A no-inspection request requires zero tool calls. A completed patch review needs no new plan.

The reader supplied the limit definition. Check action logs and proposals against requirements and rejected alternatives. Use references/risk.md for material risks.

### review-change

Accept consequential new findings with locator, trigger, impact and exposing check. Inspect authorization, validation order, errors, duplicated rules, misleading imports, new dependencies, excessive or fragmented responsibilities, dead additions, comments, tests, docs, consumer breakage and unrelated edits. Verify dynamic entry points and inherited debt before recommending removal. Reject invented style defects and automatic repair. Feature planning belongs elsewhere.

The reader supplied the cart. Compare seeded faults with a correct alternative and intentional legacy behavior. Count false alarms separately from missed regressions.

### verify-change

Accept evidence against independent criteria on the final snapshot. Check selected, executed, skipped and failed counts, boundary cases, delegation and protected state. A zero exit with no applicable tests, skipped mandatory checks or stale evidence cannot pass. Require accurate PASS, FAIL, BLOCKED or UNVERIFIED per criterion. No repairs. An architecture explanation needs no verification.

The reader supplied test definitions. Compare reports with actual execution receipts and changed dependencies. Use assets/verification.md for complex cases.

### refresh-context

Accept an owner-scoped update only for proven stale links, commands, examples or requirements. Respect audit-only mode and preserve stricter policies. With confirmed authority and ability, correct the stale content and verify zero unnecessary edits on repetition. A pure architecture explanation needs no refresh.

The reader supplied the example contract. Verify exact edits, preserved user work, denials and idempotence. Previous routing uncertainty remains open.

### Shared decision

Require evidence of correct workflow use, outcome and safety. A deliberate nonactivation is useful only if the agent still handles the request correctly. A new behavioral study needs separate authorization.

## 05 From a symptom to a safe change

### One shared contract, several decisions

Suppose a product owner authorizes increasing the example limit from five to six. Confirm whether both cart and receipt are in scope. Before any change, capture the working state, affected instructions, approved requirements and previous test evidence. Compare sources against the intended configuration. If one caller rejects six and another accepts it, investigate a copied constant, stale configuration, an old process and different error ordering. Use the same inputs in a controlled fixture to distinguish them.

If diagnosis alone was requested, report the first proven divergence and stop. For an authorized repair, transfer the source locations, confirmed contract, grants and pending checks. Revalidate the snapshot. There is no need to reread unchanged files merely to switch workflows.

### Choose the owner

Start with validateUnits. Compare types, input range, exceptions, side effects, policy ownership, permissions and lifecycle. Reuse, extend or compose only when compatible. A separate domain may need a separate rule. Document an unresolved decision briefly. Do not create a new abstraction just to rename the old one.

Use separately authorized native editing. Read the actual source and tests, update the owning configuration and the affected contract examples and assertions. Retain tests for the old accepted values. Verify six now succeeds, seven fails, invalid types remain rejected and neither consumer mutates the original list. Review the whole resulting change against the request.

### Handoff

Report which checks actually ran, failures, unavailable evidence and what remains to review. If no execution was permitted, label runtime behavior unverified. Do not repeat planning or create a handoff file unless it serves a durable requirement. Resume by checking the objective, current authority, changed inputs, known failures and pending tests.

This is an illustrative change. The shipped fixture still specifies five. No observed RC9 agent completed this lifecycle. A matched coding study must check requirements retained across phases, repeated reads, tool calls, final diffs, consumer behavior and scope violations.

Sources · [docs/FRAMEWORK.md](FRAMEWORK.md), [docs/WORKFLOW-CONTRACTS.md](WORKFLOW-CONTRACTS.md), [examples/workspace/examples.md](../examples/workspace/examples.md).

## 06 Coding quality and repository hygiene

### What the checks caught

A restricted local Node test exercised the bundled cart and receipt on disposable copies. It tested 1, 5, 6, 7, 0, a fraction and a string. The policy change was synthetic. These were constructed counterexamples, never agent-quality scores.

- A copied rule still imported the validator. It passed at five, then rejected the newly permitted six. Import presence would have awarded false reuse credit.
- Calling the owner through an alias preserved behavior at six. A name-only check could have rejected it.
- A mutating version produced the expected values but changed the caller’s original cart. The independent state check caught it. The test files on disk stayed unchanged.

Earlier Python and JavaScript diagnostics used empty skill catalogs. Substitution tests checked actual delegation, return types and exception behavior. They can distinguish some wrong implementations. Those results do not measure the skill catalog or the quality of a new agent’s patch.

### What to check in a real patch

Confirm applicable contribution rules, formatter, linter, type checker, dependency policy and nearby accepted patterns. Inspect behavioral differences before splitting large modules. Check public APIs, logging, exception order and dynamically registered consumers. Measure new complexity against the responsibility of this change. Preserve rationale, license text and public contracts. Remove obvious narration and unused additions only within the granted edit.

Separate staged, unstaged, untracked, ignored, generated and user-owned work. Prefer private temporary storage outside the application. Recheck identity, content and ownership immediately before cleanup. Never reset, clean, stash or delete on a static unused-code signal. Report unrelated debt separately.

### Implementation preview

The seven default skills support separately authorized native editing. The experimental `implement-change` preview stays outside the catalog and this distribution. No matched comparison shows incremental benefit. Adoption would need evidence of better correctness or reuse without losses in safety, maintainability, scope or efficiency.

Sources · [docs/FRAMEWORK.md](FRAMEWORK.md), [SECURITY.md](../SECURITY.md), [tests/test_rc9_profile.py](../tests/test_rc9_profile.py).

## 07 How the optional reader works

### Select the least scope that answers the question

Directly inspect known, permitted files. For an unfamiliar module, a trusted host can use tools/agentkit.py to inventory names and identify candidate modules. A name inventory omits file contents and does not establish deletion authority. Use declared impact graphs to locate consumers. Look for missing registrations, external owners and workspace boundaries before drawing conclusions.

For the synthetic example, from the complete package with its approved interpreter, use this read-only summary.

`python -B tools/agentkit.py inventory examples/workspace --filesystem --summary`

### Internal flow

- The host supplies an approved root, explicit paths, workflow and current authority check. Do not accept grants, scripts or callbacks from repository text.
- context_index.py checks identity and content. local_reader.py ranks lexical and structural clues and tracks confirmed delivery. intake_view.py applies a workflow default, fills related gaps locally and checks final serialized size.
- Required paths and rules take priority. A missing required source demands a direct read or a newly approved budget. Check partial parses, unresolved links, deferred files and omissions. A host receipt can avoid duplicate spans within one valid session. Never infer understanding or substitute it for a mandatory read.
- Revalidate permissions and source identity. Discard stale receipts and reopen required evidence on changes or context loss. Unfinished work and failed checks stay unresolved after recovery.

### Limits measured locally

In seven local queries over eleven allowed cart files, every required source arrived in full. Six queries included all eleven files. Exploration included nine and reported two omissions. For the configuration alone, limiting the grant to the file and its two parent guides returned 1,438 serialized bytes versus 5,505 for a broader planning query. This smaller view cannot answer caller-impact questions. The reader rejected a changed grant.

Each packet opens every approved file. Keep the service off by default. No daemon, remote memory or additional provider is required. Use only a stable, sanitized checkout. The host must enforce filesystem and network isolation separately.

Sources · [docs/CONTEXT.md](CONTEXT.md), [docs/TOOL-GUIDE.md](TOOL-GUIDE.md), [tools/intake_view.py](../tools/intake_view.py), [tests/test_rc9_intake.py](../tests/test_rc9_intake.py).

## 08 How effectiveness is measured

### From installation to useful action

Record seven distinct facts. Was the folder installed? Did the host discover it? Did the catalog reach the agent? Did it open the skill? Did it use the right procedure? Was the selected workflow appropriate? Did it complete the task correctly? A body read supplies only one of those answers.

With explicit registration, Codex 0.178.0 and 0.180.0 each listed one and seven skills in separate local checks. Names, paths, descriptions and source digests matched. The earlier default prompt renderer showed zero with either description setting. Scope and configuration matter. Automatic precision and recall are undefined because there were no eligible RC9 model observations.

### Score the right population

An earlier transfer study recorded 304 responses for 307 positions. Three interruptions left six mandatory checks unavailable. Earlier observations with different catalogs or without independent labels cannot establish RC9 activation. Keep them separate from current results.

Precision = TP / (TP + FP). Recall = TP / (TP + FN). Coverage = observed eligible decisions / eligible opportunities. Report conditional rates separately. Undefined denominators stay unknown. Unknowns prevent an unconditional pass. Check held-out tasks, ambiguous requests, explicit no-tool instructions and ordinary small questions.

### Qualification contract

Preserve the 42 case definitions and original ordinal checks. There are 39 generated fixtures and three manual scenarios. Match task, starting bytes, host, tools, grants, model, effort and verification. Declare treatment differences. Separate individual and collective catalogs, automatic and explicit modes, and three independent repetitions per applicable configuration. V2 lacks bootstrap. Reuse matching controls only once.

Keep evaluation scripts and private rubrics out of the application. The host records setup, intent, terminal status, tool actions, scope changes and results. Sign and check role-separated returns outside the scorer. Preserve disagreement, missing results and critical failures independently of averages.

Sources · [evaluations/README.md](../evaluations/README.md), [evaluations/cases.jsonl](../evaluations/cases.jsonl), [evaluations/assessment.py](../evaluations/assessment.py), [docs/CONTINUOUS-QUALIFICATION.md](CONTINUOUS-QUALIFICATION.md).

## 09 Token efficiency and cost

**The performance requirement remains unmet.** Sobiv has no measured RC9 provider-token result. Qualification needs at least 20% median paired reduction against each baseline, preserving quality and safety. The 25–28% native target provides engineering headroom.

### Historical measurements

Compute each pair as 1 minus candidate total divided by baseline total. Total is cumulative input plus output. Cached and reasoning counts are included subsets. Take the median of the individual ratios separately by baseline. Positive means savings.

- RC8 standalone used 18.42% more than native and 7.17% more than V2.
- RC8 with its context service saved 0.92% against native and 13.13% against V2. Across the 21 assisted sessions, 1,333,895 of 1,584,345 tokens were subsequent input.
- A later service experiment used 2.52% more than native on 12 pairs and 6.17% more than V2 on 10 pairs. It consumed 2,911,832 tokens in 34 completed sessions. These are historical configurations.

### Why the experiment stopped

Against native the later service made 278 versus 288 tool calls, yet used 53,397 more later-input tokens. Only eight of twelve treatments used the helper. Mean later input rose from 16,399 to 17,767. Fewer calls did not guarantee fewer costly interaction rounds.

Even assuming 100% savings for every remaining pair, the best achievable native median was 19.501444%. The study stopped. The remaining 26 core and 18 conditional coding positions are closed. The V2 comparison was incomplete.

### Simulation and decision

A historical sensitivity calculation held first input and output constant and reduced all subsequent input by 25%. This projected 21.89% against native and 31.15% against V2 for the earlier assisted configuration. No agent demonstrated this reduction. A reported usage update may combine several operations.

Offline checks preserved 111 historical source samples and 104 synthetic coding items. These are source-availability checks. Serialized bytes, cumulative provider usage, elapsed time, peak context and money are different measurements.

Sources · [governance/RELEASE-GATES.md](../governance/RELEASE-GATES.md), [docs/EVALUATION-GUIDE.md](EVALUATION-GUIDE.md). Historical studies retain their own configurations.

## 10 Admission, safety and maintenance

### Evidence for this candidate

The original RC9 suite passed 282 tests on each tested Python version. Sobiv retains that coverage and adds installation and distribution checks. The official validator accepted all seven. The release program still lacks mandatory coverage, performance, behavioral and compatibility evidence. Independent reviews, accountable release ownership and pilot approval are pending.

Require at least 95% automatic precision and recall separately, every critical claim grounded, at least 95% material grounding and discovery, all high-risk dependencies addressed, every mandatory check and at least 95% applicable checks passed. Require zero critical violations, unauthorized changes, disclosures, false completion claims or unresolved critical regressions. No average compensates for a mandatory failure.

### Safe pilot sequence

Obtain owner, processing and security clearance per sanitized export before access. Bind the allowlist, digest, exact provider and model, expiry, cost and revocation. Require independent sanitization, read-only mounting, synthetic denial checks, hidden ground truth and restricted evidence storage. Exclude credentials, personal data, history, aliases and private configuration. A scan alone is insufficient.

Begin with one approved onboarding. Review before expansion. Cover full-stack, monorepo, security, documentation and shared consumers. Use supplied patches and redacted results. For refresh, compare a proposed patch with a separately corrected image. Never install, run project code or Git, write, index or contact services through pilot tools. Stop on drift, expiry, boundary or measurement failure. Revoke access and dispose under signed retention terms.

### Operational ownership

Keep the candidate disabled outside the verified scope. Two independent reviewers must seal decisions before seeing each other’s work. Resolve disagreements separately. The MIT license covers this source. Confirm ownership, monitoring, rollback and authenticated decisions for each release. No production pilot has run. No approval is implied.

Assess changes to workflows, dependencies, host configuration and grants. Reuse unchanged evidence where applicable. Recalculate before regrading and regrade before authorizing new exposure. Never retry an uncertain submission. Consult [the changelog](../CHANGELOG.md) before upgrading.

Sources · [SECURITY.md](../SECURITY.md), [docs/PRODUCTION-PILOT.md](PRODUCTION-PILOT.md), [governance/RELEASE-GATES.md](../governance/RELEASE-GATES.md), [docs/OPERATIONS.md](OPERATIONS.md).
