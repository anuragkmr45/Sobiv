import { validateUnits } from "../../packages/quantity/quantity.mjs";

export function addItem(cart, units) {
  return [...cart, validateUnits(units)];
}
