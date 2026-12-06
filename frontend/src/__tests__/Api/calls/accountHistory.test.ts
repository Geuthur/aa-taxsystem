// Third Party
import { beforeEach, describe, expect, it, vi } from 'vitest';

// AA TaxSystem
import { apiClient } from '@/Api/Api';
import { accountHistoryQueryKeys, loadAccountHistory } from '@/Api/calls/accountHistory';

const ok = (data: unknown) =>
    vi.spyOn(apiClient, 'GET').mockResolvedValueOnce({
        data,
        error: undefined,
        response: new Response(),
    } as never);

describe('accountHistoryQueryKeys', () => {
    it('provides the query key with owner and character', () => {
        expect(accountHistoryQueryKeys.history(10, 2001)).toEqual(['AccountHistory', 10, 2001]);
        expect(accountHistoryQueryKeys.history(10, null)).toEqual(['AccountHistory', 10, null]);
    });
});

describe('loadAccountHistory', () => {
    beforeEach(() => {
        vi.restoreAllMocks();
    });

    it('should load the own account history without character', async () => {
        // Test Data
        ok([]);

        // Test Action
        const result = await loadAccountHistory(10);

        // Expected Result
        expect(result).toEqual([]);
        expect(apiClient.GET).toHaveBeenCalledWith(
            '/taxsystem/api/owner/{owner_id}/account-history/',
            { params: { path: { owner_id: 10 }, query: {} } },
        );
    });

    it('should pass the character as query parameter', async () => {
        // Test Data
        ok([]);

        // Test Action
        await loadAccountHistory(10, 2001);

        // Expected Result
        expect(apiClient.GET).toHaveBeenCalledWith(
            '/taxsystem/api/owner/{owner_id}/account-history/',
            { params: { path: { owner_id: 10 }, query: { character_id: 2001 } } },
        );
    });

    it('should throw the message of the API when the request fails', async () => {
        // Test Data
        vi.spyOn(apiClient, 'GET').mockResolvedValueOnce({
            data: undefined,
            error: { error: 'Permission Denied' },
            response: new Response(),
        } as never);

        // Test Action & Expected Result
        await expect(loadAccountHistory(10)).rejects.toThrow('Permission Denied');
    });

    it('should throw the fixed text when the API sent no message', async () => {
        // Test Data
        vi.spyOn(apiClient, 'GET').mockResolvedValueOnce({
            data: undefined,
            error: {},
            response: new Response(),
        } as never);

        // Test Action & Expected Result
        await expect(loadAccountHistory(10)).rejects.toThrow('Failed to load account history');
    });
});
