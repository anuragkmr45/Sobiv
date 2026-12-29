# Sobiv

Seven skills for coding agents working in existing repositories. Follow a failure to its source, find the code that already owns a rule, and check a change against the requirements that matter.

**Latest development candidate · 3.0.0-rc9 · Stable release on HOLD**

Use this candidate in isolated local projects.

A passing command, a matching function name and a plausible explanation each leave questions open. Sobiv gives an agent a procedure for connecting claims to files, callers, tests and known gaps. Pick the workflow you need. There is no required sequence.

## Quick start

**Install all seven in one command.** In a verified Sobiv checkout or full kit, set `PROJECT` to the physical absolute path of an existing, authorized scratch project outside the kit. The installer refuses occupied names. No Node.js, account or network is needed.

`python3 -ISB tools/install.py "${PROJECT:?Set PROJECT first}" --all`

### Try one skill on the cart example

From a verified checkout or complete archive, create a disposable copy of the shopping-cart example. These macOS commands use Python 3.12 or 3.14 and leave your global agent configuration alone.

```sh
PROJECT=$(mktemp -d "${TMPDIR:?}/sobiv.XXXXXXXX") && PROJECT=$(cd "$PROJECT" && pwd -P) || exit 1
cp -R examples/workspace/. "$PROJECT/"
python3 -ISB tools/install.py "$PROJECT" --skill trace-flow
python3 -ISB tools/install.py "$PROJECT" --skill trace-flow --check
printf 'Demo project  %s\n' "$PROJECT"
```

Open the printed project path in an isolated client. [Check the active catalog](docs/INSTALL.md#check-discovery) before using it. Installation alone does not activate a skill.

> `$trace-flow` Why does a receipt work for five units and fail for six? Find the shared rule, both callers and the relevant tests. Identify what is still unknown. Do not edit files or run project code.

**Illustrative investigation.** [`receipt`](examples/workspace/apps/receipt/receipt.mjs) calls [`addItem`](examples/workspace/apps/cart/cart.mjs). The [validator](examples/workspace/packages/quantity/quantity.mjs) reads a [maximum of five](examples/workspace/packages/quantity/limits.json). Six raises `RangeError` before a receipt can be formatted. The [tests](examples/workspace/tests/orders.test.mjs) also check that rejection leaves the original cart unchanged. Nothing in this example establishes how a live service responds.

[Walk through the evidence and try other prompts](examples/README.md). If you only need the configured number, read `limits.json` directly.

## Choose a skill

| Ask for | Skill | What to expect |
| --- | --- | --- |
| A clearer starting point | [bootstrap-project-context](skills/bootstrap-project-context/SKILL.md) | Existing guidance, nested rules and specific gaps |
| An owner or reusable implementation | [explore-codebase](skills/explore-codebase/SKILL.md) | Source locations, dependencies and missing edges |
| A failure investigation | [trace-flow](skills/trace-flow/SKILL.md) | Expected and failing paths, first divergence and next check |
| A change plan | [plan-change](skills/plan-change/SKILL.md) | Constraints, reuse options, affected callers and acceptance checks |
| Review of a patch | [review-change](skills/review-change/SKILL.md) | Concrete regressions, triggers and consequences |
| Evidence for acceptance | [verify-change](skills/verify-change/SKILL.md) | Results, failed or skipped checks and remaining uncertainty |
| Guidance that matches the code | [refresh-context](skills/refresh-context/SKILL.md) | Confirmed drift and narrowly scoped corrections when authorized |

Each folder contains instructions and, where needed, a small linked resource. The client selects a skill or accepts an explicit request. The agent uses the repository evidence it is allowed to inspect. [Optional local utilities](docs/TOOL-GUIDE.md) can check metadata, links and dependency hints. The skills work as standalone Markdown without a service, plugin or package installation.

## Installation and compatibility

For a clean seven-skill trial, run the following from the kit root.

```sh
PROJECT=$(mktemp -d "${TMPDIR:?}/sobiv.XXXXXXXX") && PROJECT=$(cd "$PROJECT" && pwd -P) || exit 1
python3 -ISB tools/install.py "$PROJECT" --all
python3 -ISB tools/install.py "$PROJECT" --all --check
```

See [installation, upgrades and removal](docs/INSTALL.md) for portable copies and explicit Codex registration. The [Skills CLI](docs/INSTALL.md#skills-cli) worked from a local source but can overwrite existing skills. GitHub installation and skills.sh indexing are unverified.

| Capability | Evidence for this candidate |
| --- | --- |
| Seven standalone workflows | Implemented. Registry, linked resources and official format checks passed. |
| Local staging and recovery | Tested on macOS 26.5.2, Apple Silicon, with CPython 3.12.12 and 3.14.2. |
| Codex 0.178.0 and 0.180.0 | Both listed one and seven explicitly registered skills in isolated checks. Automatic selection remains unverified. |
| Automatic activation, debugging, code quality and reuse | Unverified in RC9 agent tasks. Other clients and operating systems remain unqualified. |
| Token efficiency | No RC9 measurement against native Codex or V2. No savings claim. |
| `implement-change` | Experimental preview kept outside this repository and the installed catalog. |

## Status and limitations

Use Sobiv for isolated development. The [release gates](governance/RELEASE-GATES.md) and [roadmap](ROADMAP.md) cover the evidence needed for broader use.

## Security and permissions

Use a sanitized disposable checkout. Start read-only. Setup and refresh need explicit permission for guidance edits. Verification needs separate permission to run checks. Diagnosis, planning, review and verification grant no repair authority. Product editing is a separate operation. Enforce access and network limits in the host. See [security guidance](SECURITY.md).

## Documentation and contributions

- [Product and engineering handbook](docs/HANDBOOK.md) covers workflows, examples, evidence and limitations.
- [Workflow contracts](docs/WORKFLOW-CONTRACTS.md) and [context management](docs/CONTEXT.md) describe how to scope work.
- [Contributing](CONTRIBUTING.md) covers tests, packaging and change review. See the [changelog](CHANGELOG.md) and [release gates](governance/RELEASE-GATES.md).

## License

Sobiv is available under the [MIT License](LICENSE). Keep the copyright and permission notice with copies or substantial portions, including redistributed skills.
