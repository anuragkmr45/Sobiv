# Sobiv

Seven standalone skills for coding agents working in existing repositories. Trace a failure, find the code that owns a rule and check a patch against real requirements.

**3.0.0-rc9 · Isolated local development · Stable release on HOLD**

[Install Sobiv](#quick-start) | [Choose a skill](#choose-a-skill) | [Handbook](docs/HANDBOOK.md)

## Why does the cart accept five units and reject six?

**Illustrative request**

> `$trace-flow` Why does the cart accept five units and reject six? Trace the rule through its callers and tests. Flag any gaps in the evidence. Do not edit files or run project code.

![Five parcels fit within the limit. A sixth crosses the line and raises RangeError.](docs/assets/cart-flow.svg)

[`receipt`](examples/workspace/apps/receipt/receipt.mjs) → [`addItem`](examples/workspace/apps/cart/cart.mjs) → [`validateUnits`](examples/workspace/packages/quantity/quantity.mjs) → [`limits.json`](examples/workspace/packages/quantity/limits.json)

`validateUnits` accepts safe integers from one through `maxUnits`, currently **5**. `receipt(5)` returns `Units = 5`. Six throws `RangeError` before the receipt is formatted.

The [three tests](examples/workspace/tests/orders.test.mjs) cover the boundary, the unchanged cart after rejection and the receipt. Reading them cannot certify a test run or predict a live service’s response.

[Browse the example](examples/README.md) or [see what changes if the limit moves](examples/workspace/examples.md). The CLI installs skills only. To try the example locally, use a disposable copy of [the cart workspace](examples/workspace/AGENTS.md).

## Quick start

With Node.js, npm and Git, open a **clean, authorized scratch project**. The Skills CLI can overwrite same-name skills. `npx` can download and execute packages, and the CLI may send telemetry. Review [network and opt-out options](docs/INSTALL.md#skills-cli) first.

```sh
npx skills add anuragkmr45/Sobiv
```

Select **all seven Sobiv skills**, **Codex** and **project scope**. [Check discovery](docs/INSTALL.md#check-discovery) in a fresh client. For offline use, the [Python installer](docs/INSTALL.md#install-one-skill-or-all-seven) works from a verified kit and refuses occupied names.

## Choose a skill

Pick one question. For a simple lookup, open the known file directly.

| Question about the cart | Skill |
| --- | --- |
| Where should a new contributor start, and which local rules apply? | [bootstrap-project-context](skills/bootstrap-project-context/SKILL.md) |
| Which validator can I reuse, and who calls it? | [explore-codebase](skills/explore-codebase/SKILL.md) |
| Where does the six-unit request first fail? | [trace-flow](skills/trace-flow/SKILL.md) |
| If six becomes valid, what must change and what must stay compatible? | [plan-change](skills/plan-change/SKILL.md) |
| Does this patch duplicate validation or mutate the caller’s cart? | [review-change](skills/review-change/SKILL.md) |
| Do the results cover both limits, rejection and state preservation? | [verify-change](skills/verify-change/SKILL.md) |
| Which examples or diagrams still show the old limit? | [refresh-context](skills/refresh-context/SKILL.md) |

Each skill is a Markdown procedure with optional resources. The agent follows permitted sources through callers and tests, then reports evidence and gaps. [Optional local utilities](docs/TOOL-GUIDE.md) check metadata, links and dependency hints. No service or fixed sequence is required.

## Evidence and limits

| Capability | Current evidence |
| --- | --- |
| Seven default skills | Format, resource and package checks passed. All seven appeared in the [skills.sh directory](https://www.skills.sh/anuragkmr45/sobiv) and search on 30 December 2026. |
| Installation and discovery | GitHub install checked with Skills CLI 1.13.0 on macOS 26.5.2, Apple Silicon. Codex 0.178.0 and 0.180.0 listed explicitly registered skills. See [tested configurations](docs/INSTALL.md#what-you-need). |
| Automatic selection and task outcomes | Unverified for RC9, including debugging, coding quality and reuse. Other clients and platforms remain unqualified. |
| Token savings | Unmeasured for RC9 against native Codex and V2. |
| Implementation guidance | Experimental. No implementation skill ships in this catalog. |

## Permissions and further reading

Start read-only in a sanitized project. Enforce permissions in the host. Guidance edits and test execution each need authorization. Diagnosis, planning, review and verification grant no repair rights. Product changes require separate permission.

- [Security](SECURITY.md) · [Workflow contracts](docs/WORKFLOW-CONTRACTS.md) · [Context management](docs/CONTEXT.md)
- [Upgrades and removal](docs/INSTALL.md#upgrade-remove-and-roll-back) · [Changelog](CHANGELOG.md)
- [Release gates](governance/RELEASE-GATES.md) · [Roadmap](ROADMAP.md)

## Support Sobiv

> 🧡 **All seven skills are free and ad-free.**
>
> [Sponsor Sobiv on GitHub →](https://github.com/sponsors/anuragkmr45)
>
> Voluntary contributions help maintain the tests, keep the guides current and check compatibility with new Codex versions.
>
> Found an edge case like `5` vs `6`? [Contribute a small regression test or a documentation fix →](CONTRIBUTING.md)

[MIT License](LICENSE). Include the copyright and permission notice with copies or substantial portions, including redistributed skills.
