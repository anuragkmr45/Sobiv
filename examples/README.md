# Why five units work and six fail

A receipt and a shopping cart share a quantity policy. Start at the [workspace guide](workspace/AGENTS.md), follow the local guides for the [receipt](workspace/apps/receipt/AGENTS.md), [cart](workspace/apps/cart/AGENTS.md) and [quantity package](workspace/packages/quantity/AGENTS.md), and keep the investigation read-only.

## Trace the rejection

> `$trace-flow` Investigate why five units are accepted and six fail. Identify the shared validation rule, affected callers, relevant tests and remaining uncertainty. Do not edit files or execute project code.

**Illustrative evidence from the source.** This walkthrough describes the fixture. It is not a recorded agent response.

1. [`receipt(units)`](workspace/apps/receipt/receipt.mjs) calls `addItem([], units)`. The string is formatted only if that call returns.
2. [`addItem(cart, units)`](workspace/apps/cart/cart.mjs) builds a new list with the validated quantity. It never appends to the caller's list.
3. [`validateUnits`](workspace/packages/quantity/quantity.mjs) checks for a safe integer from one through [`maxUnits`](workspace/packages/quantity/limits.json), inclusive. The configured maximum is loaded when the module initializes. With six, the upper-bound check rejects the request.
4. The exception propagates through both callers. Five produces `Units = 5`. Six raises `RangeError`. This fixture has no HTTP handler or live checkout to inspect. A deployed status code or retry policy remains unknown.

## Check the contract

See the [original Q1, C1 and R1 criteria](workspace/examples.md) for both boundaries, rejection and state preservation.

Read [the three tests](workspace/tests/orders.test.mjs) first. For a **separately authorized local check**, run the following from `examples/workspace`, or from the root of its disposable copy. The example declares Node.js 20 or later. Local validation used 24.12.0. No package installation is needed.

```sh
node --test tests/orders.test.mjs
```

Expect three executed, three passed and no skipped or failed tests. A read-only diagnosis should report what the tests specify and leave execution unverified. If a requirement changes, confirm its owner and check both consumers before updating assertions.

## Try a different question

Use the minimum workflow that answers the request. The following are illustrative prompts. Supply any patch, comparison or execution report they require separately.

| Goal | Request |
| --- | --- |
| Onboard | `$bootstrap-project-context` Audit how a new contributor finds the quantity rules and test command. Preserve accurate instructions. No edits. |
| Explore | `$explore-codebase` Map the order workspace. Which package owns validation, which callers rely on it, and which relationships are only inferred? |
| Find reusable behavior | `$explore-codebase` Is there a compatible validator for a new checkout entry point? Compare accepted types, errors and policy ownership before suggesting another helper. |
| Plan | `$plan-change` Suppose the maximum becomes six. Outline the smallest change, preserved behavior, affected consumers and boundary checks. No edits or execution. |
| Review | `$review-change` Review the supplied diff for copied limits and cart mutation. Show an input that would expose each defect. Do not repair it. |
| Verify | `$verify-change` Check Q1, C1 and R1 against the supplied test report and current source. Flag stale, missing and skipped evidence. Do not run commands or edit. |
| Refresh | `$refresh-context` Audit the approved rename against links and examples. Report only confirmed drift and leave files unchanged. |

For “What number is in `limits.json`?”, open that file directly. For “Which callers would a limit change affect?”, inspect the sources and tests. An accepted quantity alone cannot prove that the shared implementation is still used.

## Prefer a Python example?

[Parcel Count](demo/AGENTS.md) totals a small CSV. Follow the [disputed row](demo/trace-total.md) through its parser and check that bad input produces no partial total.
