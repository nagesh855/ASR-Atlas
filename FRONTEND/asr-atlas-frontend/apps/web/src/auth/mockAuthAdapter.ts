import type { AuthSession, AuthUser, Permission, UserRole } from "@asr-atlas/shared-types";

const MOCK_SESSION_KEY = "asr-atlas.mock-session";

const rolePermissions: Record<UserRole, Permission[]> = {
  super_admin: [
    "dashboard:view",
    "assets:view",
    "assets:edit",
    "inspections:view",
    "inspections:create",
    "reviews:approve",
    "reports:view",
    "reports:export",
    "users:manage",
    "audit:view",
    "locations:view",
    "locations:manage",
    "infrastructure:view",
    "infrastructure:manage",
    "works:view",
    "works:manage",
    "contractors:view",
    "contractors:manage",
    "officers:view",
    "officers:manage",
    "grants:view",
    "grants:manage",
    "finance:view",
    "finance:manage",
    "reviews:view",
  ],
  district_officer: [
    "dashboard:view",
    "assets:view",
    "assets:edit",
    "inspections:view",
    "reviews:approve",
    "reports:view",
    "reports:export",
    "audit:view",
    "locations:view",
    "locations:manage",
    "infrastructure:view",
    "infrastructure:manage",
    "works:view",
    "works:manage",
    "contractors:view",
    "officers:view",
    "grants:view",
    "finance:view",
    "reviews:view",
  ],
  executive_engineer: [
    "dashboard:view",
    "assets:view",
    "assets:edit",
    "inspections:view",
    "reviews:approve",
    "reports:view",
    "reports:export",
    "locations:view",
    "infrastructure:view",
    "infrastructure:manage",
    "works:view",
    "works:manage",
    "contractors:view",
    "officers:view",
    "grants:view",
    "finance:view",
    "reviews:view",
  ],
  deputy_executive_engineer: [
    "dashboard:view",
    "assets:view",
    "assets:edit",
    "inspections:view",
    "reviews:approve",
    "reports:view",
    "locations:view",
    "infrastructure:view",
    "works:view",
    "contractors:view",
    "officers:view",
    "grants:view",
    "finance:view",
    "reviews:view",
  ],
  assistant_executive_engineer: [
    "dashboard:view",
    "assets:view",
    "inspections:view",
    "inspections:create",
    "reports:view",
    "locations:view",
    "infrastructure:view",
    "works:view",
    "contractors:view",
    "officers:view",
    "grants:view",
    "finance:view",
  ],
  assistant_engineer: [
    "dashboard:view",
    "assets:view",
    "inspections:view",
    "inspections:create",
    "reports:view",
    "locations:view",
    "infrastructure:view",
    "works:view",
  ],
  field_engineer: [
    "dashboard:view",
    "assets:view",
    "inspections:view",
    "inspections:create",
    "works:view",
    "infrastructure:view",
  ],
  authorized_viewer: [
    "dashboard:view",
    "assets:view",
    "inspections:view",
    "reports:view",
    "locations:view",
    "infrastructure:view",
    "works:view",
    "contractors:view",
    "officers:view",
    "grants:view",
    "finance:view",
    "reviews:view",
  ],
};

function roleForIdentifier(identifier: string): UserRole {
  const value = identifier.toLowerCase();
  if (value.includes("super")) return "super_admin";
  if (value.includes("district")) return "district_officer";
  if (value.includes("executive")) return "executive_engineer";
  if (value.includes("dee")) return "deputy_executive_engineer";
  if (value.includes("aee")) return "assistant_executive_engineer";
  if (value.includes("field")) return "field_engineer";
  if (value.includes("viewer")) return "authorized_viewer";
  return "assistant_engineer";
}

function displayNameForRole(role: UserRole): string {
  const names: Record<UserRole, string> = {
    super_admin: "Super Admin",
    district_officer: "District Officer",
    executive_engineer: "Executive Engineer",
    deputy_executive_engineer: "Deputy Executive Engineer",
    assistant_executive_engineer: "Assistant Executive Engineer",
    assistant_engineer: "Assistant Engineer",
    field_engineer: "Field Engineer",
    authorized_viewer: "Authorized Viewer",
  };
  return names[role];
}

function storageForRemember(remember: boolean): Storage {
  return remember ? localStorage : sessionStorage;
}

export const mockAuthAdapter = {
  async login(identifier: string, password: string, remember: boolean): Promise<AuthSession> {
    await new Promise((resolve) => window.setTimeout(resolve, 450));
    if (password === "invalid") throw new Error("The credentials could not be verified.");

    const role = roleForIdentifier(identifier);
    const user: AuthUser = {
      id: "mock-user-001",
      displayName: displayNameForRole(role),
      username: identifier,
      roles: [role],
      permissions: rolePermissions[role],
    };
    const session: AuthSession = {
      user,
      expiresAt: new Date(Date.now() + (remember ? 8 : 2) * 60 * 60 * 1000).toISOString(),
    };

    localStorage.removeItem(MOCK_SESSION_KEY);
    sessionStorage.removeItem(MOCK_SESSION_KEY);
    storageForRemember(remember).setItem(MOCK_SESSION_KEY, JSON.stringify(session));
    return session;
  },

  async getSession(): Promise<AuthSession | null> {
    const stored =
      localStorage.getItem(MOCK_SESSION_KEY) ?? sessionStorage.getItem(MOCK_SESSION_KEY);
    if (!stored) return null;
    try {
      const session = JSON.parse(stored) as AuthSession;
      if (new Date(session.expiresAt).getTime() <= Date.now()) {
        this.logout();
        return null;
      }
      return session;
    } catch {
      this.logout();
      return null;
    }
  },

  async logout(): Promise<void> {
    localStorage.removeItem(MOCK_SESSION_KEY);
    sessionStorage.removeItem(MOCK_SESSION_KEY);
  },

  async requestPasswordReset(identifier: string): Promise<void> {
    void identifier;
    await new Promise((resolve) => window.setTimeout(resolve, 350));
  },
};
