// Third Party
import { apiErrorMessage } from "aa-geuthur-react";

// AA TaxSystem
import { apiClient } from "@/Api/Api";
import type { components } from "@/Api/OpenApi";
import { ProjectName } from "@/constants";

/** Query keys of the account history (ledger) of a tax account. */
export const accountHistoryQueryKeys = {
  history: (ownerId: number, characterId: number | null) =>
    ["AccountHistory", ownerId, characterId] as const,
};

/**
 * Loads the account history of the own account, or with `characterId`
 * the history of the account of that character.
 */
export async function loadAccountHistory(
  ownerId: number,
  characterId: number | null = null,
): Promise<components["schemas"]["AccountHistorySchema"][]> {
  const { data, error } = await apiClient.GET(
    `/${ProjectName}/api/owner/{owner_id}/account-history/`,
    {
      params: {
        path: { owner_id: ownerId },
        query: characterId ? { character_id: characterId } : {},
      },
    },
  );
  if (error || !data) {
    throw new Error(apiErrorMessage(error, "Failed to load account history"));
  }
  return data;
}
