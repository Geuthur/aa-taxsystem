// React
import { useMemo, useState } from "react";

// Third Party
import { formatCompactNumber, formatIsk } from "aa-geuthur-react";
import type { ApexOptions } from "apexcharts";
import { BarChart3 } from "lucide-react";
import Chart from "react-apexcharts";
import { Alert, Card, Col, Form, ProgressBar, Row, Spinner, Table } from "react-bootstrap";
import { useTranslation } from "react-i18next";

// AA TaxSystem
import type { FinanceMonthSchema } from "@/Api/schema";
import { useFinanceReport } from "@/Components/OwnerManage/Hooks";
import { balanceClass } from "@/Components/Tables";

interface FinanceTabProps {
  ownerId: number;
}

const PERIODS = [3, 6, 12, 24] as const;

const COLORS = { income: "#3d8bfd", expenses: "#e8833a", net: "#75d39c" };

/** Month "YYYY-MM" as short label in the user's language, e.g. "Dec 26". */
function monthLabel(month: string, language: string): string {
  return new Date(`${month}-01T00:00:00Z`).toLocaleDateString(language, {
    month: "short",
    year: "2-digit",
    timeZone: "UTC",
  });
}

/** Compact ISK amount, also for negative values (e.g. "-1.2B ISK"). */
function formatAmount(value: number, withUnit = true): string {
  const unit = withUnit ? "ISK" : undefined;
  return value < 0 ? `-${formatCompactNumber(-value, unit)}` : formatCompactNumber(value, unit);
}

/** Change from the previous to the current value in percent, or null without a base. */
function changePercent(current: number, previous: number): number | null {
  if (!previous) return null;
  return Math.round(((current - previous) / Math.abs(previous)) * 100);
}

interface KpiProps {
  label: string;
  value: string;
  valueClass?: string;
  hint?: string;
}

function Kpi({ label, value, valueClass = "text-light", hint }: KpiProps) {
  return (
    <div className="p-2 h-100 rounded bg-black bg-opacity-25 border border-secondary text-center">
      <div className="text-muted small mb-1">{label}</div>
      <h4 className={`fw-bold mb-0 ${valueClass}`}>{value}</h4>
      {hint && <div className="text-muted small mt-1">{hint}</div>}
    </div>
  );
}

export function FinanceTab({ ownerId }: FinanceTabProps) {
  const { t, i18n } = useTranslation();
  const [months, setMonths] = useState<number>(12);
  const { data: report, isLoading, isError, error } = useFinanceReport(ownerId, months);

  const categoryLabels: Record<string, string> = {
    bounties: t("Bounties"),
    ess: t("ESS"),
    donations: t("Donations & taxes"),
    market: t("Market"),
    contracts: t("Contracts"),
    industry: t("Industry"),
    structures: t("Structures & fees"),
    rewards: t("Rewards & goals"),
    transfers: t("Transfers"),
    other: t("Other"),
  };

  const statusLabels: Record<string, string> = {
    paid: t("Paid up"),
    unpaid: t("In arrears"),
    tax_free: t("Tax-free group"),
    inactive: t("Inactive / deactivated"),
  };

  const chartMonths: FinanceMonthSchema[] = useMemo(() => report?.months ?? [], [report?.months]);

  const chartOptions = useMemo<ApexOptions>(
    () => ({
      chart: { type: "bar", toolbar: { show: false }, background: "transparent" },
      colors: [COLORS.income, COLORS.expenses, COLORS.net],
      stroke: { width: [0, 0, 3], curve: "straight" },
      plotOptions: { bar: { columnWidth: "60%", borderRadius: 3 } },
      xaxis: { categories: chartMonths.map((m) => monthLabel(m.month, i18n.language)) },
      yaxis: { labels: { formatter: (value: number) => formatAmount(value, false) } },
      tooltip: { shared: true, intersect: false, y: { formatter: (value: number) => formatIsk(value) } },
      dataLabels: { enabled: false },
      legend: { position: "top", horizontalAlign: "right" },
      theme: { mode: "dark" },
    }),
    [chartMonths, i18n.language],
  );

  const chartSeries = useMemo(
    () => [
      { name: t("Income"), type: "bar", data: chartMonths.map((m) => m.income) },
      { name: t("Expenses"), type: "bar", data: chartMonths.map((m) => m.expenses) },
      { name: t("Net"), type: "line", data: chartMonths.map((m) => m.net) },
    ],
    [chartMonths, t],
  );

  if (isLoading) {
    return (
      <div className="text-center py-5">
        <Spinner animation="border" variant="primary" />
      </div>
    );
  }

  if (isError || !report) {
    return (
      <Alert variant="danger" className="mt-3">
        {error instanceof Error ? error.message : t("Failed to load finance report")}
      </Alert>
    );
  }

  const current = report.months[report.months.length - 1];
  const previous = report.months.length > 1 ? report.months[report.months.length - 2] : undefined;
  const incomeChange = previous ? changePercent(current.income, previous.income) : null;
  const expensesChange = previous ? changePercent(current.expenses, previous.expenses) : null;
  const periodNet = report.months.reduce((sum, m) => sum + m.net, 0);
  const divisionsNet = report.divisions.reduce((sum, d) => sum + d.net, 0);
  const totalIncome = report.categories.reduce((sum, c) => sum + c.income, 0);
  const categories = [...report.categories].sort((a, b) => b.income - a.income);
  const currentLabel = monthLabel(current.month, i18n.language);

  const changeHint = (change: number | null) =>
    change === null ? t("No previous month") : t("{{change}}% vs previous month", { change: change > 0 ? `+${change}` : change });

  return (
    <div className="mt-3 d-flex flex-column gap-3">
      <Card className="bg-dark border-secondary shadow-sm">
        <Card.Header className="d-flex flex-wrap align-items-center justify-content-between gap-2 border-secondary py-2 bg-transparent">
          <h6 className="mb-0 text-light fw-bold d-flex align-items-center gap-2">
            <BarChart3 size={18} className="text-primary" />
            {t("Finance Report")}
          </h6>
          <div className="d-flex align-items-center gap-3">
            {report.data_since && (
              <span className="text-muted small">
                {t("Wallet data since {{date}}", { date: new Date(report.data_since).toLocaleDateString(i18n.language) })}
              </span>
            )}
            <Form.Select
              size="sm"
              aria-label={t("Period")}
              value={months}
              onChange={(e) => setMonths(Number(e.target.value))}
              style={{ width: "auto" }}
            >
              {PERIODS.map((p) => (
                <option key={p} value={p}>
                  {t("Last {{count}} months", { count: p })}
                </option>
              ))}
            </Form.Select>
          </div>
        </Card.Header>
        <Card.Body className="p-3">
          <Row className="g-3">
            {report.wallet_visible && (
              <>
                <Col xs={12} sm={6} xl>
                  <Kpi
                    label={t("Income · {{month}}", { month: currentLabel })}
                    value={formatAmount(current.income)}
                    valueClass="text-info"
                    hint={changeHint(incomeChange)}
                  />
                </Col>
                <Col xs={12} sm={6} xl>
                  <Kpi
                    label={t("Expenses · {{month}}", { month: currentLabel })}
                    value={formatAmount(current.expenses)}
                    valueClass="text-warning"
                    hint={changeHint(expensesChange)}
                  />
                </Col>
                <Col xs={12} sm={6} xl>
                  <Kpi
                    label={t("Net result · {{month}}", { month: currentLabel })}
                    value={formatAmount(current.net)}
                    valueClass={balanceClass(current.net)}
                    hint={t("Period: {{value}}", { value: formatAmount(periodNet) })}
                  />
                </Col>
              </>
            )}
            <Col xs={12} sm={6} xl>
              <Kpi
                label={t("Tax collected · {{month}}", { month: currentLabel })}
                value={formatAmount(current.tax_collected)}
                hint={
                  current.tax_due > 0
                    ? t("Due: {{value}}", { value: formatAmount(current.tax_due) })
                    : t("No tax due this month")
                }
              />
            </Col>
            <Col xs={12} sm={6} xl>
              <Kpi
                label={t("Outstanding")}
                value={formatAmount(-report.outstanding)}
                valueClass={balanceClass(-report.outstanding)}
                hint={t("{{count}} account(s) in arrears", { count: report.outstanding_accounts })}
              />
            </Col>
          </Row>
        </Card.Body>
      </Card>

      {report.wallet_visible ? (
        <Row className="g-3">
          <Col xs={12} xl={8}>
            <Card className="bg-dark border-secondary h-100 p-3">
              <h6 className="mb-2">{t("Income vs expenses per month")}</h6>
              <Chart options={chartOptions} series={chartSeries} type="line" height={360} />
            </Card>
          </Col>
          <Col xs={12} xl={4}>
            <Card className="bg-dark border-secondary h-100 p-3">
              <h6 className="mb-3">{t("Income and expenses by category")}</h6>
              {categories.length === 0 ? (
                <div className="text-muted small">{t("No wallet data in this period.")}</div>
              ) : (
                <div className="d-flex flex-column gap-2">
                  {categories.map((category) => {
                    const share = totalIncome > 0 ? Math.round((category.income / totalIncome) * 100) : 0;
                    return (
                      <div key={category.category}>
                        <div className="d-flex justify-content-between small mb-1">
                          <span>{categoryLabels[category.category] ?? category.category}</span>
                          <span className="text-muted">
                            {formatAmount(category.income)} · {share}%
                            {category.expenses > 0 && (
                              <span className="text-danger ms-2" title={t("Expenses")}>
                                -{formatAmount(category.expenses)}
                              </span>
                            )}
                          </span>
                        </div>
                        <ProgressBar now={share} variant="primary" style={{ height: 8 }} aria-label={categoryLabels[category.category]} />
                      </div>
                    );
                  })}
                </div>
              )}
            </Card>
          </Col>
        </Row>
      ) : (
        <Alert variant="info" className="mb-0">
          {t("The wallet of the holding corporation is only shown to users who can manage that corporation.")}
        </Alert>
      )}

      <Row className="g-3">
        <Col xs={12} lg={6}>
          <Card className="bg-dark border-secondary h-100 p-3">
            <h6 className="mb-2">{t("Tax accounts")}</h6>
            <Table variant="dark" size="sm" className="mb-0 align-middle">
              <thead>
                <tr>
                  <th scope="col">{t("Status")}</th>
                  <th scope="col" className="text-end">{t("Accounts")}</th>
                  <th scope="col" className="text-end">{t("Deposit")}</th>
                </tr>
              </thead>
              <tbody>
                {report.tax_accounts.map((bucket) => (
                  <tr key={bucket.status}>
                    <th scope="row" className="fw-normal">{statusLabels[bucket.status]}</th>
                    <td className="text-end">{bucket.accounts}</td>
                    <td className={`text-end ${balanceClass(bucket.deposit)}`}>
                      {formatAmount(bucket.deposit)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </Table>
          </Card>
        </Col>
        {report.wallet_visible && (
          <Col xs={12} lg={6}>
            <Card className="bg-dark border-secondary h-100 p-3">
              <h6 className="mb-2">{t("Wallet divisions")}</h6>
              <Table variant="dark" size="sm" className="mb-0 align-middle">
                <thead>
                  <tr>
                    <th scope="col">{t("Division")}</th>
                    <th scope="col" className="text-end">{t("Balance")}</th>
                    <th scope="col" className="text-end">{t("Net · {{month}}", { month: currentLabel })}</th>
                  </tr>
                </thead>
                <tbody>
                  {report.divisions.map((division) => (
                    <tr key={division.name}>
                      <th scope="row" className="fw-normal">{division.name}</th>
                      <td className="text-end">{formatAmount(division.balance)}</td>
                      <td className={`text-end ${balanceClass(division.net)}`}>
                        {formatAmount(division.net)}
                      </td>
                    </tr>
                  ))}
                </tbody>
                <tfoot>
                  <tr>
                    <th scope="row">{t("Total")}</th>
                    <td className="text-end fw-bold">{formatAmount(report.total_balance)}</td>
                    <td className={`text-end fw-bold ${balanceClass(divisionsNet)}`}>
                      {formatAmount(divisionsNet)}
                    </td>
                  </tr>
                </tfoot>
              </Table>
            </Card>
          </Col>
        )}
      </Row>
    </div>
  );
}

export default FinanceTab;
