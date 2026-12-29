// Third Party
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { formatCompactNumber } from "aa-geuthur-react";
import { beforeEach, describe, expect, it, vi } from "vitest";

// AA TaxSystem
import * as financeCalls from "@/Api/calls/finance";
import type { FinanceReportResponse } from "@/Api/schema";
import { FinanceTab } from "@/Components/OwnerManage/Tabs/FinanceTab";

vi.mock("react-apexcharts", () => ({ default: () => <div data-testid="chart" /> }));

vi.mock("@/Api/calls/finance", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/Api/calls/finance")>();
  return { ...actual, loadFinanceReport: vi.fn() };
});

const report: FinanceReportResponse = {
  owner: { owner_id: 98000001, owner_name: "Test Corp", owner_type: "corporation" },
  wallet_visible: true,
  data_since: "2025-01-01T00:00:00Z",
  total_balance: 7000,
  months: [
    { month: "2026-11", income: 1000, expenses: 300, net: 700, tax_collected: 0, tax_due: 0 },
    { month: "2026-12", income: 1300, expenses: 400, net: 900, tax_collected: 300, tax_due: 1000 },
  ],
  categories: [
    { category: "market", income: 200, expenses: 400 },
    { category: "bounties", income: 1500, expenses: 0 },
  ],
  divisions: [
    { name: "Main", balance: 5000, net: 900 },
    { name: "2. Division", balance: 2000, net: -100 },
  ],
  tax_accounts: [
    { status: "paid", accounts: 1, deposit: 1500 },
    { status: "unpaid", accounts: 2, deposit: -200 },
    { status: "tax_free", accounts: 0, deposit: 0 },
    { status: "inactive", accounts: 1, deposit: -50 },
  ],
  outstanding: 200,
  outstanding_accounts: 2,
};

const renderComponent = () => {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={queryClient}>
      <FinanceTab ownerId={98000001} />
    </QueryClientProvider>,
  );
};

describe("FinanceTab", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("should show the due tax and the outstanding accounts", async () => {
    // Test Data
    vi.mocked(financeCalls.loadFinanceReport).mockResolvedValue(report);

    // Test Action
    renderComponent();

    // Expected Result
    expect(await screen.findByText("Finance Report")).toBeInTheDocument();
    expect(screen.getByText(/Due in /)).toBeInTheDocument();
    expect(screen.getAllByText(/^-200/).length).toBeGreaterThan(0);
    expect(screen.getByText("2 account(s) with a negative deposit")).toBeInTheDocument();
    expect(screen.getByTestId("chart")).toBeInTheDocument();
    expect(financeCalls.loadFinanceReport).toHaveBeenCalledWith(98000001, 12);
  });

  it("should sort categories by income and list divisions with total", async () => {
    // Test Data
    vi.mocked(financeCalls.loadFinanceReport).mockResolvedValue(report);

    // Test Action
    renderComponent();

    // Expected Result
    const bounties = await screen.findByText("Bounties");
    const market = screen.getByText("Market");
    expect(bounties.compareDocumentPosition(market) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(screen.getByText("Main")).toBeInTheDocument();
    expect(screen.getByText("Total")).toBeInTheDocument();
    expect(screen.getByText("In arrears")).toBeInTheDocument();
  });

  it("should load the report again for another period", async () => {
    // Test Data
    vi.mocked(financeCalls.loadFinanceReport).mockResolvedValue(report);
    renderComponent();
    const select = await screen.findByLabelText("Period");

    // Test Action
    await userEvent.selectOptions(select, "6");

    // Expected Result
    expect(financeCalls.loadFinanceReport).toHaveBeenLastCalledWith(98000001, 6);
  });

  it("should total the figures over the period and name the share of the current month", async () => {
    // Test Data
    vi.mocked(financeCalls.loadFinanceReport).mockResolvedValue(report);

    // Test Action
    renderComponent();

    // Expected Result
    const net = (await screen.findByText("Net result")).parentElement as HTMLElement;
    expect(within(net).getByText("Nov 26 – Dec 26")).toBeInTheDocument();
    expect(within(net).getByRole("heading")).toHaveTextContent(formatCompactNumber(1600, "ISK"));
    expect(within(net).getByText(`of which Dec 26: ${formatCompactNumber(900, "ISK")}`)).toBeInTheDocument();
    const outstanding = screen.getByText("Outstanding").parentElement as HTMLElement;
    expect(within(outstanding).getByText("Current state")).toBeInTheDocument();
  });

  it("should not repeat the current month when it is the whole period", async () => {
    // Test Data
    vi.mocked(financeCalls.loadFinanceReport).mockResolvedValue({ ...report, months: report.months.slice(-1) });

    // Test Action
    renderComponent();

    // Expected Result
    const net = (await screen.findByText("Net result")).parentElement as HTMLElement;
    expect(within(net).getByText("Dec 26")).toBeInTheDocument();
    expect(screen.queryByText(/^of which/)).not.toBeInTheDocument();
  });

  it("should show only the tax figures when the wallet is not visible", async () => {
    // Test Data
    vi.mocked(financeCalls.loadFinanceReport).mockResolvedValue({
      ...report,
      wallet_visible: false,
      divisions: [],
      categories: [],
    });

    // Test Action
    renderComponent();

    // Expected Result
    expect(await screen.findByText(/only shown to users who can manage that corporation/)).toBeInTheDocument();
    expect(screen.queryByTestId("chart")).not.toBeInTheDocument();
    expect(screen.queryByText("Wallet divisions")).not.toBeInTheDocument();
    expect(screen.getByText("In arrears")).toBeInTheDocument();
  });

  it("should show the error message of the API", async () => {
    // Test Data
    vi.mocked(financeCalls.loadFinanceReport).mockRejectedValue(new Error("Permission Denied"));

    // Test Action
    renderComponent();

    // Expected Result
    expect(await screen.findByText("Permission Denied")).toBeInTheDocument();
  });
});
