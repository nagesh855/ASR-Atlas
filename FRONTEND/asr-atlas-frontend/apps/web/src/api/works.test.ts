import { beforeEach, describe, expect, it, vi } from "vitest";

const mockApi = vi.hoisted(() => ({ get: vi.fn() }));
vi.mock("./runtime", () => ({ webApiClient: mockApi }));

import { getWorkFile, getWorkPage } from "./works";

const work = {
  id: "work-1",
  work_code: "ASR-001",
  name: "Road repair",
  mandal_id: "mandal-1",
  gram_panchayat_id: null,
  habitation_id: null,
  department_id: "department-1",
  grant_id: null,
  assigned_officer_id: null,
  work_type: "road",
  status: "ongoing",
  sanction_amount: "1000.00",
  start_date: "2026-01-01",
  expected_completion_date: null,
  handover_status: "not_handed_over",
};

function response(data: unknown) {
  return { data };
}

describe("backend work API", () => {
  beforeEach(() => mockApi.get.mockReset());

  it("requests the selected page from the jurisdiction-scoped work endpoint", async () => {
    mockApi.get.mockResolvedValueOnce(response({ items: [work], total: 51, skip: 50, limit: 50 }));

    const result = await getWorkPage(2, 50);

    expect(result.total).toBe(51);
    expect(mockApi.get).toHaveBeenCalledWith("/works", {
      params: { skip: 50, limit: 50 },
      signal: undefined,
    });
  });

  it("loads backend work history without requesting finance for unauthorized viewers", async () => {
    mockApi.get
      .mockResolvedValueOnce(response(work))
      .mockResolvedValueOnce(response([]))
      .mockResolvedValueOnce(response([]))
      .mockResolvedValueOnce(response([]))
      .mockResolvedValueOnce(response([]));

    const result = await getWorkFile("work-1", false);

    expect(result.work.work_code).toBe("ASR-001");
    expect(result.progress).toEqual([]);
    expect(result.finance).toBeUndefined();
    expect(mockApi.get).toHaveBeenCalledTimes(5);
    expect(mockApi.get).not.toHaveBeenCalledWith("/finance/summary/work-1", expect.anything());
  });
});
