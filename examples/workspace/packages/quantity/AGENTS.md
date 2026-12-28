# Quantity policy

Follow the [workspace guide](../../AGENTS.md). [validateUnits](quantity.mjs) reads the public [maximum](limits.json). Only positive integers within that limit are accepted. Confirm both the [cart](../../apps/cart/cart.mjs) and [receipt](../../apps/receipt/receipt.mjs) when the limit changes.
