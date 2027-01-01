import { beforeEach, describe, expect, it, vi } from "vitest";

const mockApi = vi.hoisted(() => ({ get: vi.fn(), post: vi.fn() }));
vi.mock("./runtime", () => ({ webApiClient: mockApi }));

import { acceptReview, getReviewPage, returnReview } from "./reviews";

function response(data: unknown) {
  return { data };
}

describe("backend review API", () => {
  beforeEach(() => {
    mockApi.get.mockReset();
    mockApi.post.mockReset();
  });

  it("requests the selected review page", async () => {
    mockApi.get.mockResolvedValueOnce(response({ items: [], total: 57, skip: 50, limit: 50 }));

    const result = await getReviewPage(2, 50);

    expect(result.total).toBe(57);
    expect(mockApi.get).toHaveBeenCalledWith("/reviews", {
      params: { skip: 50, limit: 50 },
      signal: undefined,
    });
  });

  it("posts an acceptance decision to the selected inspection", async () => {
    const decision = { id: "decision-1", decision: "accepted" };
    mockApi.post.mockResolvedValueOnce(response(decision));

    await expect(acceptReview("inspection/1")).resolves.toEqual(decision);
    expect(mockApi.post).toHaveBeenCalledWith("/reviews/inspection%2F1/accept", {});
  });

  it("posts a return reason and correction deadline without dropping either value", async () => {
    mockApi.post.mockResolvedValueOnce(response({ id: "decision-2" }));
    const deadline = "2026-10-03T12:30:00.000Z";

    await returnReview("inspection-2", "Add a missing site photo", deadline);

    expect(mockApi.post).toHaveBeenCalledWith("/reviews/inspection-2/return", {
      return_reason: "Add a missing site photo",
      correction_deadline: deadline,
    });
  });
});
