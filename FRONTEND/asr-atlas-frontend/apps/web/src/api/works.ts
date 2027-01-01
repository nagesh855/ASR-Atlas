import { webApiClient } from "./runtime";

export interface WorkRecord {
  id: string;
  work_code: string;
  name: string;
  mandal_id: string;
  gram_panchayat_id: string | null;
  habitation_id: string | null;
  department_id: string;
  grant_id: string | null;
  assigned_officer_id: string | null;
  work_type: string;
  status: string;
  sanction_amount: string | number;
  start_date: string | null;
  expected_completion_date: string | null;
  handover_status: string;
}

export interface WorkProgressRecord {
  id: string;
  work_id: string;
  progress_date: string;
  physical_progress_percent: string | number;
  physical_progress_description: string | null;
  is_100_percent_complete: boolean;
}

export interface WorkExtensionRecord {
  id: string;
  work_id: string;
  extension_reference: string;
  original_expected_completion_date: string;
  revised_expected_completion_date: string;
  reason: string;
  approved_by: string | null;
  approved_at: string | null;
}

export interface WorkBottleneckRecord {
  id: string;
  work_id: string;
  bottleneck_type: string;
  description: string;
  status: string;
  identified_at: string;
  resolved_at: string | null;
}

export interface WorkActionRecord {
  id: string;
  work_id: string;
  action_owner_user_id: string | null;
  action_owner_name: string | null;
  action_description: string;
  deadline: string;
  status: string;
  completed_at: string | null;
}

interface WorkPage {
  items: WorkRecord[];
  total: number;
  skip: number;
  limit: number;
}

export interface FinancialSummary {
  work_id: string;
  sanction_amount: string | number;
  sanction_record_total: string | number;
  agreement_amount_total: string | number;
  bill_amount_total: string | number;
  net_passed_amount_total: string | number;
  certified_payment_total: string | number;
  pending_certified_payment: string | number;
  uncertified_claim_total: string | number;
  expenditure: string | number;
  financial_progress_percent: string | number;
}

export interface SanctionRecord {
  id: string;
  work_id: string;
  sanction_number: string;
  sanction_date: string;
  sanction_amount: string | number;
  source_reference: string | null;
}

export interface AgreementRecord {
  id: string;
  work_id: string;
  contractor_id: string;
  agreement_number: string;
  agreement_date: string;
  agreement_amount: string | number;
}

export interface BillRecord {
  id: string;
  work_id: string;
  bill_number: string;
  bill_date: string;
  bill_amount: string | number;
  status: string;
  net_passed_amount: string | number | null;
  certified_bill_status: string;
  certified_at: string | null;
}

export interface PaymentRecord {
  id: string;
  bill_id: string;
  payment_reference: string;
  certified_amount: string | number;
  certified_date: string;
}

export interface UncertifiedClaimRecord {
  id: string;
  work_id: string;
  claim_reference: string;
  claim_amount: string | number;
  claim_date: string;
  description: string | null;
  status: string;
}

export interface WorkFile {
  work: WorkRecord;
  progress: WorkProgressRecord[];
  extensions: WorkExtensionRecord[];
  bottlenecks: WorkBottleneckRecord[];
  actions: WorkActionRecord[];
  finance?: {
    summary: FinancialSummary;
    sanctions: SanctionRecord[];
    agreements: AgreementRecord[];
    bills: Array<{ bill: BillRecord; payments: PaymentRecord[] }>;
    claims: UncertifiedClaimRecord[];
  };
}

export async function getWorkPage(
  page: number,
  pageSize: number,
  signal?: AbortSignal,
): Promise<WorkPage> {
  const { data } = await webApiClient.get<WorkPage>("/works", {
    params: { skip: (page - 1) * pageSize, limit: pageSize },
    signal,
  });
  return data;
}

async function listAll<T>(
  path: string,
  params: Record<string, string | number>,
  signal?: AbortSignal,
): Promise<T[]> {
  const pageSize = 200;
  const items: T[] = [];
  for (let skip = 0; ; skip += pageSize) {
    const { data } = await webApiClient.get<T[]>(path, {
      params: { ...params, skip, limit: pageSize },
      signal,
    });
    items.push(...data);
    if (data.length < pageSize) return items;
  }
}

export async function getWorkFile(
  workId: string,
  includeFinance: boolean,
  signal?: AbortSignal,
): Promise<WorkFile> {
  const { data: work } = await webApiClient.get<WorkRecord>(
    `/works/${encodeURIComponent(workId)}`,
    { signal },
  );
  const [progress, extensions, bottlenecks, actions] = await Promise.all([
    webApiClient
      .get<WorkProgressRecord[]>(`/works/${encodeURIComponent(workId)}/progress`, { signal })
      .then((response) => response.data),
    webApiClient
      .get<WorkExtensionRecord[]>(`/works/${encodeURIComponent(workId)}/extensions`, { signal })
      .then((response) => response.data),
    webApiClient
      .get<WorkBottleneckRecord[]>(`/works/${encodeURIComponent(workId)}/bottlenecks`, { signal })
      .then((response) => response.data),
    webApiClient
      .get<WorkActionRecord[]>(`/works/${encodeURIComponent(workId)}/actions`, { signal })
      .then((response) => response.data),
  ]);

  if (!includeFinance) return { work, progress, extensions, bottlenecks, actions };

  const workParams = { work_id: workId };
  const [summaryResponse, sanctions, agreements, bills, claims] = await Promise.all([
    webApiClient.get<FinancialSummary>(`/finance/summary/${encodeURIComponent(workId)}`, {
      signal,
    }),
    listAll<SanctionRecord>("/finance/sanctions", workParams, signal),
    listAll<AgreementRecord>("/finance/agreements", workParams, signal),
    listAll<BillRecord>("/finance/bills", workParams, signal),
    listAll<UncertifiedClaimRecord>("/finance/claims", workParams, signal),
  ]);
  const billPayments = await Promise.all(
    bills.map(async (bill) => ({
      bill,
      payments: await listAll<PaymentRecord>("/finance/payments", { bill_id: bill.id }, signal),
    })),
  );

  return {
    work,
    progress,
    extensions,
    bottlenecks,
    actions,
    finance: {
      summary: summaryResponse.data,
      sanctions,
      agreements,
      bills: billPayments,
      claims,
    },
  };
}

export const workApiService = {
  moduleName: "work-management" as const,
  configured: true as const,
  requireContract(): void {},
};
