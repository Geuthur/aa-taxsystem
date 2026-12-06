// Third Party
import { render, screen } from "@testing-library/react";
import type { TFunction } from "i18next";
import { describe, expect, it } from "vitest";

// AA TaxSystem
import { accountHistorySign, getAccountHistoryColumns } from "@/Components/Tables";
import type { AccountHistoryRow } from "@/Components/Tables";

const mockT = ((key: string) => key) as unknown as TFunction;

const makeEntry = (overrides: Partial<AccountHistoryRow> = {}): AccountHistoryRow => ({
  history_id: 1,
  date: "2026-12-01 12:00:00",
  entry_type: "tax_deducted",
  entry_type_label: "Tax Deducted",
  color: "danger",
  reason: "",
  reason_label: "",
  amount: 1000,
  deposit_before: 1500,
  deposit_after: 500,
  payment_id: null,
  performed_by: "System",
  comment: "",
  ...overrides,
});

const renderCell = (id: string, entry: AccountHistoryRow) => {
  const column = getAccountHistoryColumns({ t: mockT }).find((c) => c.id === id);
  const cell = column?.cell as (ctx: unknown) => React.ReactNode;
  return render(<>{cell({ getValue: () => undefined, row: { original: entry } })}</>);
};

describe("accountHistorySign", () => {
  it("should be negative for deductions and reversals", () => {
    expect(accountHistorySign(makeEntry())).toBe(-1);
    expect(accountHistorySign(makeEntry({ entry_type: "payment_reversed" }))).toBe(-1);
  });

  it("should be positive for credited payments", () => {
    expect(accountHistorySign(makeEntry({ entry_type: "payment_credited" }))).toBe(1);
  });

  it("should be zero for not deducted taxes", () => {
    expect(accountHistorySign(makeEntry({ entry_type: "tax_not_deducted" }))).toBe(0);
  });

  it("should follow the balance change for a reset", () => {
    const reset = makeEntry({ entry_type: "account_reset", deposit_before: -3000, deposit_after: 0 });
    expect(accountHistorySign(reset)).toBe(1);
  });
});

describe("getAccountHistoryColumns", () => {
  it("should show a deduction as negative amount", () => {
    renderCell("amount", makeEntry());
    expect(screen.getByText(/−/).className).toContain("text-danger");
  });

  it("should strike through a not deducted tax", () => {
    const { container } = renderCell("amount", makeEntry({ entry_type: "tax_not_deducted" }));
    expect(container.querySelector(".text-decoration-line-through")).not.toBeNull();
  });

  it("should show the type label as badge", () => {
    renderCell("entry_type", makeEntry());
    expect(screen.getByText("Tax Deducted")).toBeTruthy();
  });
});
