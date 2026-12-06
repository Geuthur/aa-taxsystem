// React
import { useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";

// Third Party
import { BaseSectionHeader, BaseTable } from "aa-geuthur-react";
import { ArrowLeft } from "lucide-react";
import { Card, Nav } from "react-bootstrap";
import { useTranslation } from "react-i18next";

// AA TaxSystem
import type { components } from "@/Api/OpenApi";
import { SearchInput } from "@/Components/Base/SearchInput";
import { AccountHistoryTable } from "@/Components/Payments/AccountHistoryTable";
import { useMyPayments } from "@/Components/Payments/Hooks";
import { getPaymentColumns } from "@/Components/Tables";
import { useTableSearchState } from "@/Hooks/useTaxsystemState";

type MyPaymentRow = components["schemas"]["PaymentSchema"];

export function MyPaymentsPage() {
  const { t } = useTranslation();
  const { ownerId } = useParams<{ ownerId: string }>();
  const numericOwnerId = Number(ownerId || 0);

  const [search, setSearch] = useTableSearchState("myPaymentSearch");
  const [activeTab, setActiveTab] = useState<"payments" | "history">("payments");

  const { data: payments, isLoading, isError } = useMyPayments(numericOwnerId);

  const filteredPayments = useMemo(() => {
    if (!payments) return [];
    if (!search) return payments;
    const q = search.toLowerCase();
    return payments.filter(
      (p) =>
        p.reason?.toLowerCase().includes(q) ||
        p.division_name?.toLowerCase().includes(q),
    );
  }, [payments, search]);

  const columns = useMemo(
    () =>
      getPaymentColumns<MyPaymentRow>({
        t,
        showCharacter: false,
        showReviser: true,
      }),
    [t],
  );

  return (
    <Card className="border-0 bg-transparent">
      <BaseSectionHeader name={t("My Invoices & Payments")}>
        <Link to="/" className="btn btn-sm btn-secondary d-flex align-items-center gap-1">
          <ArrowLeft size={14} />
          {t("Overview")}
        </Link>
      </BaseSectionHeader>

      <div className="mt-3 p-3 aa-panel rounded">
        <Nav variant="tabs" className="mb-3">
          <Nav.Item>
            <Nav.Link active={activeTab === "payments"} onClick={() => setActiveTab("payments")}>
              {t("Payments")}
            </Nav.Link>
          </Nav.Item>
          <Nav.Item>
            <Nav.Link active={activeTab === "history"} onClick={() => setActiveTab("history")}>
              {t("Account History")}
            </Nav.Link>
          </Nav.Item>
        </Nav>

        {activeTab === "history" ? (
          <AccountHistoryTable ownerId={numericOwnerId} />
        ) : (
          <>
            <div className="d-flex justify-content-between align-items-center mb-3">
              <SearchInput
                value={search}
                onChange={setSearch}
                placeholder={t("Filter by division or reason…")}
              />
            </div>

            <BaseTable
              data={filteredPayments}
              columns={columns}
              isFetching={isLoading}
              isError={isError}
              emptyText={t("No payments found.")}
              variant="light"
            />
          </>
        )}
      </div>
    </Card>
  );
}

export default MyPaymentsPage;
