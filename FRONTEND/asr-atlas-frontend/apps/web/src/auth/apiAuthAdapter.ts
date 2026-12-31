import { authenticationService } from "@asr-atlas/api-client";
import type { AuthSession } from "@asr-atlas/shared-types";

export interface AuthAdapter {
  login(identifier: string, password: string, remember: boolean): Promise<AuthSession>;
  getSession(): Promise<AuthSession | null>;
  logout(): Promise<void>;
  requestPasswordReset(identifier: string): Promise<void>;
}

export const apiAuthAdapter: AuthAdapter = {
  async login(): Promise<AuthSession> {
    return authenticationService.requireContract();
  },

  async getSession() {
    return authenticationService.requireContract();
  },

  async logout(): Promise<void> {
    return authenticationService.requireContract();
  },

  async requestPasswordReset() {
    return authenticationService.requireContract();
  },
};
