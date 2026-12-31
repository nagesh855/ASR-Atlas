export type SupportedLanguage = "te" | "en" | "hi";

export type AiComparisonCategory =
  "visible_progress" | "no_visible_change" | "possible_damage" | "cannot_compare";

export type UserRole =
  | "super_admin"
  | "district_officer"
  | "executive_engineer"
  | "deputy_executive_engineer"
  | "assistant_executive_engineer"
  | "assistant_engineer"
  | "field_engineer"
  | "authorized_viewer";

export type Permission =
  | "dashboard:view"
  | "assets:view"
  | "assets:edit"
  | "inspections:view"
  | "inspections:create"
  | "reviews:approve"
  | "reports:view"
  | "reports:export"
  | "users:manage"
  | "audit:view"
  | "locations:view"
  | "locations:manage"
  | "infrastructure:view"
  | "infrastructure:manage"
  | "works:view"
  | "works:manage"
  | "contractors:view"
  | "contractors:manage"
  | "officers:view"
  | "officers:manage"
  | "grants:view"
  | "grants:manage"
  | "finance:view"
  | "finance:manage"
  | "reviews:view";

export interface AuthUser {
  id: string;
  displayName: string;
  username: string;
  roles: UserRole[];
  permissions: Permission[];
}

export interface AuthSession {
  user: AuthUser;
  expiresAt: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  page: number;
  pageSize: number;
  total: number;
}
