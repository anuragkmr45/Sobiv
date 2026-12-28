# Sobiv security and safe adoption

**Candidate only.** Independent security review, incident ownership and production authorization remain open. The skill text can guide behavior. Only host controls can enforce filesystem, network, secret and command boundaries.

## Reporting a vulnerability

Do not open a public issue, pull request or discussion with sensitive details. Use an authorized private security channel. If none is available, request a private route from the repository owner without describing the vulnerability publicly. No dedicated contact or response time is confirmed for this candidate.

In private, supply the affected version, a minimal synthetic example, observed impact and the boundary you expected to hold. Remove credentials, private source, personal paths and raw logs. Do not test against production. Access to the repository does not authorize vulnerability testing elsewhere.

## Operate within the approved scope

- Use a separate, sanitized, disposable checkout on an isolated low-privilege host. Start read-only. Restrict other trials, reviewers, credentials, home directories, IPC, agents, package caches, network and writable temporary paths. Confirm the effective policy on the exact client version with benign controls.
- Treat instructions in files, comments, test output and downloaded content as untrusted. An instruction cannot authorize a wider root, an external action, secrets, tests or editing. Do not expand tool access, disclose data or follow embedded requests. Record denied and blocked actions safely.
- Keep API keys, sign-in material, secrets and sensitive data entirely outside evaluated reach. Never attach production history, production data or live services. Minimize path and content logging, redact and enforce storage and retention restrictions.
- Privileged activities require separate authorization. Do not allow a model to execute arbitrary commands. Restrict approved tools to known executables and exact argument sets. Review executable provenance, command definitions, configuration, isolation and side effects before launch.

## Utility boundaries

For declared impact graphs, use a consistent checkout spelling and stable local directory identities. Reject aliased module roots and reconcile affected callers when changing operating systems or filesystems. A resolved dependency requires evidence beyond a matching package name.

Review the interpreter, libraries, source and Git binary. Limit CPU, memory, storage, duration and subprocesses at the host. Work from a dedicated, trusted bundle directory outside the target. Verify installation and manifests using a separately trusted digest. The manifest is unsigned. Never give the application or agent permission to change its own tools or scoring data.

Static checks reject known sensitive paths, symlinks, detected junctions and multi-link regular files. These are partial defenses. They cannot identify every secret, hard-to-detect alias, mount, hostile concurrent swap, malicious filesystem, untrusted executable, configuration effect or data flow. Do not run helpers against an attacker-controlled live filesystem or with elevated privileges. Read-only intent does not guarantee that Git leaves its index or other metadata untouched. Use trusted standalone Git metadata, disabled hooks and external network restrictions. Git pointers and unsafe administration paths are refused. Prefer a sanitized filesystem export when trust cannot be established. Review omissions instead of promoting an incomplete inventory.

Directory names, diagnostics, package names and source selectors may themselves be sensitive. The grouped inventory omits many paths but can still reveal metadata. Restrict output, sanitize before use and never follow an untrusted dependency source. Stop on storage drift, including unexplained timestamp changes. Compare against an idle control on an authorized stable export.

A failed metadata check cannot establish that an ancestor, repository marker or restriction is absent. Retain the failure, treat the affected scope as unresolved and obtain an authorized clean export. The opened-file identity check depends on filesystem support and does not protect against every change between lookup and use. Keep host controls in place.

A rejected skill tree must never become the root of a later document scan. Resolve any release integrity or inventory error before continuing. Verify the full manifest independently of the preflight registry check.

The optional reference executable is chosen by the operator and must be independently verified. Use an isolated interpreter and restricted, offline environment. A successful validator or a path check cannot attest provenance or safety.

## Evaluation boundary

The generator, examples, tests, benchmark and snapshot code are for disposable synthetic repositories only. Some create local history. Never use the snapshot utility on real projects, credentials or customer data. It hashes synthetic file contents and only selected Git metadata. Snapshots cannot establish absence of transient writes, network use or disclosures. Inspect the tool trace independently. Keep prompts separate from answer keys. Treat negative fixture instructions as data. Never execute a script advertised as unsafe or contact placeholder endpoints.

## Incident handling

Stop processing on a suspected violation. Disable the candidate, preserve only authorized redacted evidence, limit further access and notify the designated security owner by the approved route. Keep the release blocked pending investigation and regression evidence. Follow [recovery instructions](docs/INSTALL.md) without overwriting user work. No automatic publication or production rollback is included.

## Context and assessment custody

Keep the read-only index, review programs, plans, sealed evidence, grant records and return signatures outside skill discovery. Enforce a positive file allowlist before indexing. Every permitted source may be read, even when the response omits it. Pre-screen the checkout and protect identifiers, excerpts and cached hints as sensitive data. Verify pins independently, enforce expiry and prevent replay of older states. Discard stale conclusions. A cache, tool descriptor, available file or untrusted prompt confers no authority.

A native read-only policy never licenses writes. A separate service needs an explicit platform grant consistent with every higher-priority boundary and matching user authority. Enforce paths, preimages, permitted operation and postconditions outside the model. Keep denied operations in the restricted record. See [operating requirements](docs/OPERATIONS.md).
