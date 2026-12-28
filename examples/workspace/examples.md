# A shared limit changes

A shopper adds one item. Use Node.js 20 or newer from the workspace root and run `node --test tests/orders.test.mjs`. This local test uses synthetic input and no external services.

| ID | Requirement | Source | Expected result | Verification |
| --- | --- | --- | --- | --- |
| Q1 | Accept integer units from 1 through 5 | [validateUnits](packages/quantity/quantity.mjs) | Accept 1 and 5. Reject 0, 6, fractions and strings. | [Q1](tests/orders.test.mjs) |
| C1 | Preserve the cart on failure | [addItem](apps/cart/cart.mjs) | Reject 6 and leave the prior list unchanged. | [C1](tests/orders.test.mjs) |
| R1 | Format only an accepted item | [receipt](apps/receipt/receipt.mjs) | Return `Units = 5` for 5. Throw for 6. | [R1](tests/orders.test.mjs) |

If the [limit](packages/quantity/limits.json) changes, confirm the requirement with its owner. Review Q1, C1 and R1 before changing expected outcomes. A key-presence check cannot determine whether the approved limit is still 5. No external billing or delivery systems are exercised.
