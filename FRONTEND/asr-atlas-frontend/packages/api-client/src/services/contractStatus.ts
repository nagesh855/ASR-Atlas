import { ApiContractUnavailableError } from "../errors";

export type BackendModuleName =
  | "authentication"
  | "dashboard"
  | "gis"
  | "mandals"
  | "gram-panchayats"
  | "habitations"
  | "infrastructure"
  | "work-management"
  | "contractors"
  | "officers"
  | "finance"
  | "inspections"
  | "reports"
  | "notifications"
  | "reviews"
  | "audit"
  | "user-management";

export interface UnconfiguredService {
  readonly moduleName: BackendModuleName;
  readonly configured: false;
  requireContract(): never;
}

export function createUnconfiguredService(moduleName: BackendModuleName): UnconfiguredService {
  return {
    moduleName,
    configured: false,
    requireContract() {
      throw new ApiContractUnavailableError(moduleName);
    },
  };
}
