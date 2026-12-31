import type { Permission } from "@asr-atlas/shared-types";
import type { ResourceId } from "./mockManagementApi";

interface ResourceConfig {
  title: string;
  singular: string;
  description: string;
  permission: Permission;
  managePermission: Permission;
  emptyTitle: string;
  emptyDescription: string;
}

export const resourceConfig: Record<ResourceId, ResourceConfig> = {
  mandals: {
    title: "Mandal management",
    singular: "mandal",
    description: "Browse administrative-area reference records.",
    permission: "locations:view",
    managePermission: "locations:manage",
    emptyTitle: "No mandal records",
    emptyDescription: "No mandal records are available in this demonstration.",
  },
  "gram-panchayats": {
    title: "Gram Panchayat management",
    singular: "Gram Panchayat",
    description: "Browse Gram Panchayat reference records by mandal.",
    permission: "locations:view",
    managePermission: "locations:manage",
    emptyTitle: "No Gram Panchayat records",
    emptyDescription: "No Gram Panchayat records are available in this demonstration.",
  },
  habitations: {
    title: "Habitation management",
    singular: "habitation",
    description: "View habitation and explicitly unverified connectivity signals.",
    permission: "locations:view",
    managePermission: "locations:manage",
    emptyTitle: "No habitation records",
    emptyDescription: "No habitation records are available in this demonstration.",
  },
  roads: {
    title: "Road infrastructure monitoring",
    singular: "road record",
    description: "Review synthetic road-layer records; they do not represent real infrastructure.",
    permission: "infrastructure:view",
    managePermission: "infrastructure:manage",
    emptyTitle: "No road records",
    emptyDescription: "No road features are available in this demonstration.",
  },
  buildings: {
    title: "Building and structure monitoring",
    singular: "building record",
    description:
      "Review synthetic building-layer records; they do not represent real infrastructure.",
    permission: "infrastructure:view",
    managePermission: "infrastructure:manage",
    emptyTitle: "No building records",
    emptyDescription: "No building features are available in this demonstration.",
  },
  works: {
    title: "Work management",
    singular: "work",
    description: "Browse synthetic work-summary records and open their detail views.",
    permission: "works:view",
    managePermission: "works:manage",
    emptyTitle: "No work records",
    emptyDescription: "No work records are available in this demonstration.",
  },
  contractors: {
    title: "Contractor management",
    singular: "contractor record",
    description:
      "Contractor details are not populated until an approved backend contract is available.",
    permission: "contractors:view",
    managePermission: "contractors:manage",
    emptyTitle: "No contractor records supplied",
    emptyDescription:
      "No contractor identities are included in the mock data. Real contractor details must come from the backend.",
  },
  officers: {
    title: "Officer management",
    singular: "officer record",
    description:
      "Officer details are not populated until an approved backend contract is available.",
    permission: "officers:view",
    managePermission: "officers:manage",
    emptyTitle: "No officer records supplied",
    emptyDescription:
      "No officer identities are included in the mock data. Real officer details must come from the backend.",
  },
  grants: {
    title: "Grant management",
    singular: "grant label",
    description: "Synthetic grant labels only; no allocation values are provided.",
    permission: "grants:view",
    managePermission: "grants:manage",
    emptyTitle: "No grant records",
    emptyDescription: "No grant labels are available in this demonstration.",
  },
  finance: {
    title: "Financial management",
    singular: "financial record",
    description:
      "Financial figures are intentionally omitted because no backend data contract is available.",
    permission: "finance:view",
    managePermission: "finance:manage",
    emptyTitle: "No financial data supplied",
    emptyDescription:
      "Sanction amounts, expenditure, bills, certified payments and pending payments are not fabricated. Connect an approved backend contract to display these values.",
  },
  reviews: {
    title: "Review and approval dashboard",
    singular: "review item",
    description: "Review actions are demo-only and do not send decisions to a backend.",
    permission: "reviews:view",
    managePermission: "reviews:approve",
    emptyTitle: "No review items",
    emptyDescription: "No review items are available in this demonstration.",
  },
};
