# Cart

Use the [workspace checks](../../AGENTS.md). [addItem](cart.mjs) calls the [shared validator](../../packages/quantity/quantity.mjs) before constructing the new list. Preserve the original list on rejection. The [receipt](../receipt/receipt.mjs) depends on this behavior.
