// Third Party
import { keepPreviousData, useQuery } from "@tanstack/react-query";

// AA TaxSystem
import { financeQueryKeys, loadFinanceReport } from "@/Api/calls/finance";

/** Loads the finance report of an owner for the last `months` calendar months. */
export function useFinanceReport(ownerId: number, months: number) {
  return useQuery({
    queryKey: financeQueryKeys.report(ownerId, months),
    queryFn: () => loadFinanceReport(ownerId, months),
    enabled: ownerId > 0,
    // Keep the report (and the period select) on screen while another period loads
    placeholderData: keepPreviousData,
  });
}
