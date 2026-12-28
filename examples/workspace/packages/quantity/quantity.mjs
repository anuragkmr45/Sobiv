import { readFileSync } from "node:fs";

const { maxUnits } = JSON.parse(readFileSync(new URL("./limits.json", import.meta.url), "utf8"));
if (!Number.isSafeInteger(maxUnits) || maxUnits < 1) throw new Error("Invalid quantity limit");

export function validateUnits(units) {
  if (!Number.isSafeInteger(units) || units < 1 || units > maxUnits) {
    throw new RangeError("Invalid quantity");
  }
  return units;
}
