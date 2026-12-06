// React
import { useMemo } from "react";

// Third Party
import { BaseTable } from "aa-geuthur-react";
import { useTranslation } from "react-i18next";

// AA TaxSystem
import { useAccountHistory } from "@/Components/Payments/Hooks/useAccountHistory";
import { getAccountHistoryColumns } from "@/Components/Tables/accountHistoryColumns";

interface AccountHistoryTableProps {
  ownerId: number;
  /** Character of the account; without it the own account is shown. */
  characterId?: number | null;
  enabled?: boolean;
}

/** Ledger of a tax account: deductions, not deducted taxes and payments with balances. */
export function AccountHistoryTable({ ownerId, characterId = null, enabled = true }: AccountHistoryTableProps) {
  const { t } = useTranslation();
  const { data, isLoading, isError } = useAccountHistory(ownerId, characterId, enabled);
  const columns = useMemo(() => getAccountHistoryColumns({ t }), [t]);

  return (
    <BaseTable
      variant="light"
      data={data || []}
      columns={columns}
      isFetching={isLoading}
      isError={isError}
      emptyText={t("No account history found.")}
    />
  );
}

export default AccountHistoryTable;
