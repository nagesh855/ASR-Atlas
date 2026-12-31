import { demoAtlasData } from "../atlas/atlasData";
import { demoDashboardData, demoMandals } from "../dashboard/demoData";

export type ResourceId =
  | "mandals"
  | "gram-panchayats"
  | "habitations"
  | "roads"
  | "buildings"
  | "works"
  | "contractors"
  | "officers"
  | "grants"
  | "finance"
  | "reviews";

export interface ManagedRecord {
  id: string;
  name: string;
  mandal: string;
  category: string;
  status: string;
  updated: string;
  detail: string;
  workId?: string;
  progress?: number;
}

export interface RecordInput {
  name: string;
  category: string;
}

const recordsByResource = new Map<ResourceId, ManagedRecord[]>();
let nextRecordNumber = 1;

function createSeedRecords(resource: ResourceId): ManagedRecord[] {
  switch (resource) {
    case "mandals":
      return demoMandals.map((name, index) => ({
        id: `DEMO-MANDAL-${String(index + 1).padStart(2, "0")}`,
        name,
        mandal: name,
        category: "Administrative area (demo)",
        status: "Reference (demo)",
        updated: "Demo fixture",
        detail: "Synthetic reference row; not an official mandal record.",
      }));
    case "gram-panchayats":
      return demoMandals.map((mandal, index) => ({
        id: `DEMO-GP-${String(index + 1).padStart(2, "0")}`,
        name: `GP ${String(index + 1).padStart(2, "0")} (demo)`,
        mandal,
        category: "Gram Panchayat (demo)",
        status: "Reference (demo)",
        updated: "Demo fixture",
        detail: "Synthetic reference row; not an official Gram Panchayat record.",
      }));
    case "habitations":
    case "roads":
    case "buildings": {
      const kind =
        resource === "habitations" ? "habitation" : resource === "roads" ? "road" : "building";
      return demoAtlasData.features
        .filter((feature) => feature.properties.kind === kind)
        .map(({ properties }) => ({
          id: properties.id,
          name: properties.name,
          mandal: properties.mandal,
          category:
            resource === "habitations"
              ? properties.suspectedNoRoad
                ? "Connectivity signal (unverified demo)"
                : "Habitation (demo)"
              : properties.kind === "road"
                ? "Road (demo)"
                : "Building (demo)",
          status: properties.workStatus,
          updated: "Demo fixture",
          detail:
            resource === "habitations"
              ? `Suspected no-road indicator: ${properties.suspectedNoRoad ? "yes (unverified demo signal)" : "no (demo signal)"}. Doli status: ${properties.doliStatus ?? "not supplied"}.`
              : "Synthetic map feature; not an official infrastructure record.",
        }));
    }
    case "works":
      return demoDashboardData.works.map((work) => ({
        id: work.id,
        name: work.name,
        mandal: work.mandal,
        category: work.department,
        status: work.status,
        updated: work.updated,
        detail:
          "Synthetic dashboard fixture. Financial, contractor and agreement facts are not supplied.",
        workId: work.id,
        progress: work.progress,
      }));
    case "contractors":
    case "officers":
    case "finance":
      return [];
    case "grants":
      return [...new Set(demoDashboardData.works.map((work) => work.grant))].map((name, index) => ({
        id: `DEMO-GRANT-${String(index + 1).padStart(2, "0")}`,
        name,
        mandal: "Not applicable",
        category: "Grant label (demo)",
        status: "Reference only (demo)",
        updated: "Demo fixture",
        detail: "Synthetic label only. No allocation or financial amount is available.",
      }));
    case "reviews":
      return demoDashboardData.works
        .filter((work) => work.attention)
        .map((work, index) => ({
          id: `DEMO-REVIEW-${String(index + 1).padStart(2, "0")}`,
          name: `Demo review item for ${work.id}`,
          mandal: work.mandal,
          category: "Human review queue (demo)",
          status: "Pending (demo)",
          updated: work.updated,
          detail:
            "Synthetic queue item for interface demonstration only. No real submission or decision exists.",
          workId: work.id,
        }));
  }
}

function recordsFor(resource: ResourceId): ManagedRecord[] {
  let records = recordsByResource.get(resource);
  if (!records) {
    records = createSeedRecords(resource);
    recordsByResource.set(resource, records);
  }
  return records;
}

export const mockManagementApi = {
  async list(resource: ResourceId): Promise<ManagedRecord[]> {
    return recordsFor(resource).map((record) => ({ ...record }));
  },

  async create(resource: ResourceId, input: RecordInput): Promise<ManagedRecord> {
    const record: ManagedRecord = {
      id: `DEMO-${resource.toUpperCase()}-${String(nextRecordNumber++).padStart(3, "0")}`,
      name: input.name,
      mandal: "Not supplied",
      category: input.category,
      status: resource === "reviews" ? "Pending (demo)" : "Draft (demo)",
      updated: "Created in this browser session (demo)",
      detail: "User-entered demo record; stored in memory only and not sent to a backend.",
    };
    recordsFor(resource).unshift(record);
    return { ...record };
  },

  async update(resource: ResourceId, id: string, input: RecordInput): Promise<ManagedRecord> {
    const records = recordsFor(resource);
    const index = records.findIndex((record) => record.id === id);
    const existing = records[index];
    if (!existing) throw new Error(`Demo record ${id} was not found.`);
    const updated: ManagedRecord = {
      ...existing,
      name: input.name,
      category: input.category,
      updated: "Updated in this browser session (demo)",
    };
    records[index] = updated;
    return { ...updated };
  },

  async remove(resource: ResourceId, id: string): Promise<void> {
    const records = recordsFor(resource);
    const index = records.findIndex((record) => record.id === id);
    if (index < 0) throw new Error(`Demo record ${id} was not found.`);
    records.splice(index, 1);
  },

  async decideReview(id: string, decision: "Approved (demo)" | "Changes requested (demo)") {
    const records = recordsFor("reviews");
    const record = records.find((item) => item.id === id);
    if (!record) throw new Error(`Demo review item ${id} was not found.`);
    record.status = decision;
    record.updated = "Decision recorded in this browser session (demo)";
  },

  resetForTests() {
    recordsByResource.clear();
    nextRecordNumber = 1;
  },
};

export function filterAndPaginateRecords(
  records: ManagedRecord[],
  search: string,
  category: string,
  status: string,
  page: number,
  pageSize = 5,
) {
  const normalizedSearch = search.trim().toLocaleLowerCase();
  const filtered = records.filter((record) => {
    const matchesSearch =
      !normalizedSearch ||
      [record.id, record.name, record.mandal, record.category, record.status]
        .join(" ")
        .toLocaleLowerCase()
        .includes(normalizedSearch);
    return (
      matchesSearch &&
      (category === "all" || record.category === category) &&
      (status === "all" || record.status === status)
    );
  });
  const pageCount = Math.max(1, Math.ceil(filtered.length / pageSize));
  const currentPage = Math.min(Math.max(page, 1), pageCount);
  const start = (currentPage - 1) * pageSize;
  return {
    items: filtered.slice(start, start + pageSize),
    total: filtered.length,
    page: currentPage,
    pageCount,
  };
}
