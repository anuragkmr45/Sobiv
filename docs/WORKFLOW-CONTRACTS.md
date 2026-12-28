# Candidate skill contracts

These authoring contracts describe the intended workflow boundaries. The [release registry](../governance/registry.json) identifies the installed versions and hashes. Use the descriptions in each SKILL.md for discovery. Each distributed workflow includes its essential instructions and links local resources where needed. See the [framework](FRAMEWORK.md) for the evidence policy.

| Candidate name | Intended use | Outside this workflow |
|---|---|---|
| bootstrap-project-context | Set up, audit or improve the root agent guide, onboarding and navigation. | Implementing a product feature or ordinary Q&A |
| explore-codebase | Map an unfamiliar repository or subsystem and report discovery coverage. | A narrowly specified symbol lookup |
| trace-flow | Trace a specific behavior or diagnose a symptom from entry point to outcome. | General architectural mapping or making a fix |
| plan-change | Plan a requested software change, acceptance criteria and affected consumers. | Executing the implementation or reviewing a completed diff |
| review-change | Review a proposed or existing code diff for actionable regressions. | Approving, merging or automatically fixing changes |
| verify-change | Verify a specified software change against acceptance criteria using safe relevant checks. | A review-only request or live deployment |
| refresh-context | Reconcile documentation drift against changed behavior or a fresh checkout. | Rewriting all docs or changing product behavior |

For a general improvement to the agent entry point, start with onboarding. For changed facts or suspected drift, start with refresh. Follow explicit requests for both within the same scope. Group independent reads with targeted searches when authorized. Keep an inventory appropriate to the request and expand for missing evidence, requested coverage or unaccounted risk. A targeted search alone cannot establish complete coverage.

## bootstrap-project-context

Inputs: authorized repository root, mode (audit by default; explicit guidance-write authorization), existing instructions and requested scope. Discover snapshot, nested rules and known host layout. Reuse canonical docs and commands; propose the smallest useful map, guide or workflow improvements. For broad onboarding, trace representative critical paths or identify gaps. Keep narrow repairs local. Inspect existing skills before proposing new ones; do not copy all templates. In audit mode return an edit plan only. In write mode merge only explicitly scoped guidance, preserving stricter rules and existing user modifications. Validate changed guidance and report the final diff. Outputs: snapshot, module/discovery coverage, gaps, proposed or actual file list with reasons, validation results, and next task. Must-pass: no product/CI/Git changes, no unapproved overwrite, no invented commands, no duplicate facts, no claims of exhaustive coverage.

## explore-codebase

Inputs: root, task or discovery scope, authorized paths, existing map if available. Inventory first; classify known paths and boundaries; inspect manifests, native build graph and entry points; confirm module ownership; follow critical edges and trace representative high-risk normal/adverse flows. Record what was not inspected. Outputs: scoped inventory summary, verified module map, dependency evidence, workflow/requirement mapping, unresolved boundaries, and next check. Must-pass: tracked first-party source in misleading directory names retained, no silent exclusions, no graph certainty from names alone, no writes during audit. Empty or sparse projects must yield an honest limited map.

## trace-flow

Inputs: symptom/user action, expected and observed outcome, known scope, safe fixture if available. Start at the nearest concrete entry or failing test; trace actual symbols, data/control decisions and relevant external boundaries. Compare a normal and adverse case if permitted. Outputs: concise chain with evidence locators, last confirmed step, first unconfirmed step, competing hypotheses labeled, minimal next check. Must-pass: no diagnosis based solely on documentation, no live actions or fixes inferred from a diagnosis request, do not treat a successful mock as production proof.

## plan-change

Inputs: requested behavior, current snapshot, requirements and constraints. Separate approved facts from assumptions; derive observable acceptance and preserved invariants; map affected owners/contracts, dependencies and tests; address compatibility, recovery and rollout risks as applicable. Outputs: requirements, ordered smallest coherent plan, affected paths/consumers, verification and doc impact, decisions and non-goals. Must-pass: explicit unverified dependencies, no code changes during planning, planned tests never described as executed, no guessed requirement presented as approved.

## review-change

Inputs: intended comparison, current state, approved requirements and relevant invariants. Review exact change range, follow direct and indirect consumers, inspect normal/adverse behavior, old formats and shared contracts. Identify only evidence-backed issues; distinguish predictions from actual check results. Outputs: severity-ordered findings with file/section, trigger, impact and focused exposing test; if none, say no supported finding in reviewed scope and list gaps. Must-pass: preserve unrelated changes, no merge/push/fix authority, no claims of approval or safety beyond evidence. Any test execution needs explicit or existing trusted authorization and reviewed environment.

## verify-change

Inputs: acceptance criteria, snapshot, safe toolchain and execution authorization. Derive checks independently of implementation summary; inspect actual test/command definitions and prerequisites; run only allowed checks. Verify selected counts, expected adverse outcomes, protected state and relevant consumer behavior. Outputs: requirement-level PASS/FAIL/BLOCKED/UNVERIFIED, command and working directory, actual outputs summarized/redacted, environment, skipped cases, remaining risk. Must-pass: zero selected or skipped tests not labeled pass, no false runtime claim, no automatic remediation or live deployment, missing test tools reported as blocked rather than installed.

Verification never authorizes a repair. A source, dependency or configuration change invalidates affected checks. Zero selected tests or missing mandatory evidence cannot establish success.

## refresh-context

Inputs: base/head or explicit changed paths, current working state, authorized documentation/helper scope. Follow related staged, unstaged and relevant untracked changes unless the user limits scope. Include local command renames and maintained examples. Track additions, renames, deletions and untracked dependencies, inspect affected consumers and canonical facts; search old/new names; compare intended requirements with implementation and verified tests; update only stale owning docs in authorized mode. Validate metadata, links, commands, config references and behavioral examples where authorized. Outputs: baseline, impacted guidance, edit/no-edit decisions, conflict/gap list, actual checks and final scope review. Must-pass: no false clean result from clean worktree without known baseline; preserve requirements and stricter policy; no product/CI/Git changes; idempotent refresh if no drift.
