// Third Party
import { formatIsk } from "aa-geuthur-react";
import type { BaseColumnDef } from "aa-geuthur-react";
import type { TFunction } from "i18next";
import { Badge } from "react-bootstrap";

// AA TaxSystem
import type { components } from "@/Api/OpenApi";
import { balanceClass } from "@/Components/Tables/balance";

export type AccountHistoryRow = components["schemas"]["AccountHistorySchema"];

/** Sign of the amount by entry type: +1 credit, -1 debit, 0 no change. */
export function accountHistorySign(row: AccountHistoryRow): number {
  switch (row.entry_type) {
    case "payment_credited":
      return 1;
    case "tax_deducted":
    case "payment_reversed":
      return -1;
    case "account_reset":
      return Math.sign(row.deposit_after - row.deposit_before);
    default:
      return 0;
  }
}

export function getAccountHistoryColumns({ t }: { t: TFunction }): BaseColumnDef<AccountHistoryRow>[] {
  return [
    {
      id: "date",
      header: t("Date"),
      accessorKey: "date",
      cell: ({ getValue }) => <span className="small text-muted">{String(getValue() || "—")}</span>,
    },
    {
      id: "entry_type",
      header: t("Type"),
      accessorKey: "entry_type_label",
      cell: ({ row }) => <Badge bg={row.original.color}>{row.original.entry_type_label}</Badge>,
    },
    {
      id: "amount",
      header: t("Amount"),
      accessorKey: "amount",
      cell: ({ row }) => {
        const sign = accountHistorySign(row.original);
        if (sign === 0 && row.original.entry_type === "tax_not_deducted") {
          return (
            <span className="fw-mono text-muted text-decoration-line-through">
              {formatIsk(row.original.amount)}
            </span>
          );
        }
        const color = sign > 0 ? "text-success" : sign < 0 ? "text-danger" : "text-light";
        const prefix = sign > 0 ? "+" : sign < 0 ? "−" : "";
        return (
          <span className={`fw-mono ${color}`}>
            {prefix}
            {formatIsk(row.original.amount)}
          </span>
        );
      },
    },
    {
      id: "deposit_before",
      header: t("Balance Before"),
      accessorKey: "deposit_before",
      cell: ({ getValue }) => <span className="fw-mono">{formatIsk(Number(getValue() || 0))}</span>,
    },
    {
      id: "deposit_after",
      header: t("Balance After"),
      accessorKey: "deposit_after",
      cell: ({ getValue }) => {
        const val = Number(getValue() || 0);
        return <span className={`fw-mono ${balanceClass(val)}`}>{formatIsk(val)}</span>;
      },
    },
    {
      id: "details",
      header: t("Details"),
      accessorFn: (row) => [row.reason_label, row.comment].filter(Boolean).join(" · "),
      cell: ({ getValue }) => <span>{String(getValue() || "—")}</span>,
    },
    {
      id: "performed_by",
      header: t("By"),
      accessorKey: "performed_by",
      cell: ({ getValue }) => <span className="small text-muted">{String(getValue() || "—")}</span>,
    },
  ];
}
