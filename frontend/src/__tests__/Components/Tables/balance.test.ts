// Third Party
import { describe, expect, it } from "vitest";

// AA TaxSystem
import { balanceClass } from "@/Components/Tables";

describe("balanceClass", () => {
  it("should be green for a positive balance", () => {
    expect(balanceClass(1)).toBe("text-success");
  });

  it("should be red for a negative balance", () => {
    expect(balanceClass(-1)).toBe("text-danger");
  });

  it("should be neutral for zero", () => {
    expect(balanceClass(0)).toBe("text-light");
  });
});
