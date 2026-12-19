// Third Party
import { apiErrorMessage } from "aa-geuthur-react";

// AA TaxSystem
import { apiClient } from "@/Api/Api";
import type { components } from "@/Api/OpenApi";
import { ProjectName } from "@/constants";

/** Query keys of the finance report. */
export const financeQueryKeys = {
  report: (ownerId: number, months: number) => ["FinanceReport", ownerId, months] as const,
};

export async function loadFinanceReport(
  ownerId: number,
  months: number,
): Promise<components["schemas"]["FinanceReportResponse"]> {
  const { data, error } = await apiClient.GET(
    `/${ProjectName}/api/owner/{owner_id}/manage/finance/`,
    {
      params: { path: { owner_id: ownerId }, query: { months } },
    },
  );
  if (error || !data) {
    throw new Error(apiErrorMessage(error, "Failed to load finance report"));
  }
  return data;
}
