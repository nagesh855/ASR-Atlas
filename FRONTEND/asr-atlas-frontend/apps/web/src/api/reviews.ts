import { webApiClient } from "./runtime";

export interface ReviewDecisionRecord {
  id: string;
  inspection_id: string;
  comparison_id: string | null;
  reviewer_user_id: string;
  decision: string;
  comments: string | null;
  return_reason: string | null;
  correction_deadline: string | null;
  reviewer_comments: string | null;
  review_status: string;
  created_at: string;
}

export interface ReviewAiSummary {
  id: string;
  result_category: string;
  explanation: string | null;
  provider: string;
  model_version: string | null;
  comparison_at: string;
  viewpoint_match: boolean | null;
  previous_image_id: string | null;
  current_image_id: string;
}

export interface ReviewRecord {
  inspection_id: string;
  inspection_uuid: string;
  work_id: string;
  inspector_user_id: string;
  review_status: string;
  correction_deadline: string | null;
  accepted_at: string | null;
  returned_at: string | null;
  resubmission_of_inspection_id: string | null;
  resubmission_count: number;
  device_timestamp: string;
  server_receipt_at: string;
  remarks: string | null;
  visible_progress: boolean | null;
  no_visible_progress_reason: string | null;
  previous_inspection_id: string | null;
  previous_inspection_uuid: string | null;
  previous_device_timestamp: string | null;
  ai_comparison: ReviewAiSummary | null;
  decisions: ReviewDecisionRecord[];
}

interface ReviewPage {
  items: ReviewRecord[];
  total: number;
  skip: number;
  limit: number;
}

export async function getReviewPage(
  page: number,
  pageSize: number,
  signal?: AbortSignal,
): Promise<ReviewPage> {
  const { data } = await webApiClient.get<ReviewPage>("/reviews", {
    params: { skip: (page - 1) * pageSize, limit: pageSize },
    signal,
  });
  return data;
}

export async function acceptReview(
  inspectionId: string,
  reviewerComments?: string,
): Promise<ReviewDecisionRecord> {
  const { data } = await webApiClient.post<ReviewDecisionRecord>(
    `/reviews/${encodeURIComponent(inspectionId)}/accept`,
    reviewerComments ? { reviewer_comments: reviewerComments } : {},
  );
  return data;
}

export async function returnReview(
  inspectionId: string,
  returnReason: string,
  correctionDeadline: string,
  reviewerComments?: string,
): Promise<ReviewDecisionRecord> {
  const { data } = await webApiClient.post<ReviewDecisionRecord>(
    `/reviews/${encodeURIComponent(inspectionId)}/return`,
    {
      return_reason: returnReason,
      correction_deadline: correctionDeadline,
      ...(reviewerComments ? { reviewer_comments: reviewerComments } : {}),
    },
  );
  return data;
}

export const reviewApiService = {
  moduleName: "reviews" as const,
  configured: true as const,
  requireContract(): void {},
};
