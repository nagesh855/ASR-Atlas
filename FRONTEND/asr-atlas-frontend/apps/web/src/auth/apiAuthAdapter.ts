import type { AuthSession, Permission, UserRole } from "@asr-atlas/shared-types";
import { webApiClient } from "../api/runtime";
import { clearApiSession, getValidAccessToken, readApiSession, saveApiSession } from "./apiSession";

export interface AuthAdapter {
  login(identifier: string, password: string, remember: boolean): Promise<AuthSession>;
  getSession(): Promise<AuthSession | null>;
  logout(): Promise<void>;
  requestPasswordReset(identifier: string): Promise<void>;
}

interface TokenResponse {
  access_token: string;
  refresh_token: string;
  expires_in: number;
  token_type: string;
}

interface ApiUser {
  id: string;
  username: string;
  full_name: string;
  role_code: string;
  permissions: string[];
}

const roleCodes: UserRole[] = [
  "super_admin",
  "district_officer",
  "executive_engineer",
  "deputy_executive_engineer",
  "assistant_executive_engineer",
  "assistant_engineer",
  "field_engineer",
  "authorized_viewer",
];

const permissionMap: Record<string, Permission> = {
  "gis.read": "assets:view",
  "gis.import": "assets:edit",
  "gis.export": "reports:export",
  "works.read": "works:view",
  "works.create": "works:manage",
  "works.update": "works:manage",
  "contractors.read": "contractors:view",
  "contractors.create": "contractors:manage",
  "contractors.update": "contractors:manage",
  "officers.read": "officers:view",
  "officers.create": "officers:manage",
  "officers.update": "officers:manage",
  "finance.read": "finance:view",
  "finance.update": "finance:manage",
  "inspections.read": "inspections:view",
  "inspections.submit": "inspections:create",
  "reviews.read": "reviews:view",
  "reviews.decide": "reviews:approve",
  "reports.read": "reports:view",
  "users.read": "users:manage",
  "users.create": "users:manage",
  "users.update": "users:manage",
  "audit.read": "audit:view",
  "tracking.read": "locations:view",
  "tracking.submit": "locations:manage",
  "departments.read": "infrastructure:view",
  "departments.update": "infrastructure:manage",
  "water_jjm.read": "infrastructure:view",
  "water_jjm.update": "infrastructure:manage",
};

async function currentSession(expiresAt: string): Promise<AuthSession> {
  const { data } = await webApiClient.get<ApiUser>("/auth/me");
  const role = roleCodes.find((roleCode) => roleCode === data.role_code);
  if (!role) {
    throw new Error(`The API returned an unsupported role: ${data.role_code}`);
  }
  const permissions = [
    ...new Set(
      data.permissions
        .map((permission) => permissionMap[permission])
        .filter((permission): permission is Permission => permission !== undefined),
    ),
  ];
  return {
    user: {
      id: data.id,
      displayName: data.full_name,
      username: data.username,
      roles: [role],
      permissions,
    },
    expiresAt,
  };
}

export const apiAuthAdapter: AuthAdapter = {
  async login(identifier, password, remember): Promise<AuthSession> {
    const { data } = await webApiClient.post<TokenResponse>("/auth/login", {
      identifier,
      password,
    });
    saveApiSession(data, remember);
    try {
      return await currentSession(new Date(Date.now() + data.expires_in * 1000).toISOString());
    } catch (error) {
      clearApiSession();
      throw error;
    }
  },

  async getSession() {
    const saved = readApiSession();
    if (!saved) return null;
    await getValidAccessToken(import.meta.env.VITE_API_BASE_URL);
    const current = readApiSession();
    if (!current) return null;
    return currentSession(new Date(current.expiresAt).toISOString());
  },

  async logout(): Promise<void> {
    const saved = readApiSession();
    if (!saved) return;
    try {
      await webApiClient.post("/auth/logout", { refresh_token: saved.refreshToken });
    } finally {
      clearApiSession();
    }
  },

  async requestPasswordReset(identifier) {
    await webApiClient.post("/auth/password-reset/request", { identifier });
  },
};
