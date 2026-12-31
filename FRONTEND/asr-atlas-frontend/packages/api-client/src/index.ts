export {
  createApiClient,
  uploadMultipart,
  type ApiClientConfig,
  type MultipartRequest,
} from "./client";
export {
  ApiClientError,
  ApiContractUnavailableError,
  normalizeApiError,
  shouldRetryApiError,
  type ApiClientErrorKind,
} from "./errors";
export {
  normalizePageSelection,
  paginateItems,
  type PageResult,
  type PageSelection,
} from "./pagination";
export { isDemoDataAllowed } from "./runtimeMode";
export {
  createReconnectingWebSocket,
  type RealtimeConnectionStatus,
  type ReconnectingWebSocketOptions,
  type RealtimeSocket,
} from "./websocket";
export {
  createUnconfiguredService,
  type BackendModuleName,
  type UnconfiguredService,
} from "./services/contractStatus";
export { authenticationService } from "./services/authentication";
export { dashboardService } from "./services/dashboard";
export { gisService } from "./services/gis";
export { mandalsService } from "./services/mandals";
export { gramPanchayatsService } from "./services/gramPanchayats";
export { habitationsService } from "./services/habitations";
export { infrastructureService } from "./services/infrastructure";
export { workManagementService } from "./services/workManagement";
export { contractorsService } from "./services/contractors";
export { officersService } from "./services/officers";
export { financeService } from "./services/finance";
export { inspectionsService } from "./services/inspections";
export { reportsService } from "./services/reports";
export { notificationsService } from "./services/notifications";
export { reviewsService } from "./services/reviews";
export { auditService } from "./services/audit";
export { userManagementService } from "./services/userManagement";
