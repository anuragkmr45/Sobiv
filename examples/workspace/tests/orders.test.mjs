import test from "node:test";
import assert from "node:assert/strict";
import { validateUnits } from "../packages/quantity/quantity.mjs";
import { addItem } from "../apps/cart/cart.mjs";
import { receipt } from "../apps/receipt/receipt.mjs";

test("Q1 accepts both limits and rejects invalid quantities", () => {
  for (const n of [1, 5]) assert.equal(validateUnits(n), n);
  for (const n of [0, 6, 1.5, "1"]) assert.throws(() => validateUnits(n), RangeError);
});

test("C1 leaves the caller's list unchanged after rejection", () => {
  const cart = [2];
  assert.throws(() => addItem(cart, 6), RangeError);
  assert.deepEqual(cart, [2]);
});

test("R1 emits a receipt only after successful validation", () => {
  assert.equal(receipt(5), "Units = 5");
  assert.throws(() => receipt(6), RangeError);
});
