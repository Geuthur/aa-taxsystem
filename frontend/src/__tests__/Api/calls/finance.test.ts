// Third Party
import { beforeEach, describe, expect, it, vi } from 'vitest';

// AA TaxSystem
import { apiClient } from '@/Api/Api';
import { financeQueryKeys, loadFinanceReport } from '@/Api/calls/finance';

describe('financeQueryKeys', () => {
    it('provides the query key of the report per owner and period', () => {
        expect(financeQueryKeys.report(10, 12)).toEqual(['FinanceReport', 10, 12]);
    });
});

describe('loadFinanceReport', () => {
    beforeEach(() => {
        vi.restoreAllMocks();
    });

    it('calls the endpoint with owner and months and returns the data', async () => {
        // Test Data
        const response = { months: [] };
        vi.spyOn(apiClient, 'GET').mockResolvedValueOnce({
            data: response,
            error: undefined,
            response: new Response(),
        } as never);

        // Test Action
        const result = await loadFinanceReport(10, 6);

        // Expected Result
        expect(result).toEqual(response);
        expect(apiClient.GET).toHaveBeenCalledWith(
            '/taxsystem/api/owner/{owner_id}/manage/finance/',
            { params: { path: { owner_id: 10 }, query: { months: 6 } } },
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
        await expect(loadFinanceReport(1, 12)).rejects.toThrow('Permission Denied');
    });

    it('should throw the fixed text when the API sent no message', async () => {
        // Test Data
        vi.spyOn(apiClient, 'GET').mockResolvedValueOnce({
            data: undefined,
            error: {},
            response: new Response(),
        } as never);

        // Test Action & Expected Result
        await expect(loadFinanceReport(1, 12)).rejects.toThrow('Failed to load finance report');
    });
});
