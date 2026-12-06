// Third Party
import { useQuery } from "@tanstack/react-query";

// AA TaxSystem
import { accountHistoryQueryKeys, loadAccountHistory } from "@/Api/calls/accountHistory";

/**
 * Loads the account history of the own account, or with `characterId` of the
 * account of that character (disabled until an owner is set).
 */
export function useAccountHistory(
  ownerId: number,
  characterId: number | null = null,
  enabled = true,
) {
  return useQuery({
    queryKey: accountHistoryQueryKeys.history(ownerId, characterId),
    queryFn: () => loadAccountHistory(ownerId, characterId),
    enabled: enabled && ownerId > 0,
  });
}
