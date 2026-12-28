import { addItem } from "../cart/cart.mjs";

export function receipt(units) {
  const [accepted] = addItem([], units);
  return `Units = ${accepted}`;
}
