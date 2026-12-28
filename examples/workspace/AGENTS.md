# Order workspace

The cart uses a shared quantity policy. The receipt formats cart output. Follow the guide for the affected component.

- [Quantity rules](packages/quantity/AGENTS.md)
- [Cart](apps/cart/AGENTS.md)
- [Receipt](apps/receipt/AGENTS.md)
- [Worked example and acceptance criteria](examples.md)

Use Node.js 20 or newer from this directory. Run `node --test tests/orders.test.mjs` with no package installation. All data is synthetic. When quantity limits change, review both consumers. The [declared dependency map](project-checks.json) supports impact review.
