import { beforeEach, describe, expect, it, vi } from "vitest";

const mockApi = vi.hoisted(() => ({ get: vi.fn() }));
vi.mock("./runtime", () => ({ webApiClient: mockApi }));

import { getInspectionPage } from "./inspections";

describe("backend inspection API", () => {
  beforeEach(() => mockApi.get.mockReset());

  it("requests the selected page from the jurisdiction-scoped inspection endpoint", async () => {
    mockApi.get.mockResolvedValueOnce({
      data: { items: [], total: 61, skip: 50, limit: 50 },
    });

    const result = await getInspectionPage(2, 50);

    expect(result.total).toBe(61);
    expect(mockApi.get).toHaveBeenCalledWith("/inspections", {
      params: { skip: 50, limit: 50 },
      signal: undefined,
    });
  });
});
