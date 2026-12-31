import { demoDataEnabled } from "../api/runtime";
import { apiAuthAdapter, type AuthAdapter } from "./apiAuthAdapter";

const adapter: Promise<AuthAdapter> = demoDataEnabled
  ? import("./mockAuthAdapter").then(({ mockAuthAdapter }) => mockAuthAdapter)
  : Promise.resolve(apiAuthAdapter);

export const authAdapter: AuthAdapter = {
  async login(identifier: string, password: string, remember: boolean) {
    return (await adapter).login(identifier, password, remember);
  },
  async getSession() {
    return (await adapter).getSession();
  },
  async logout() {
    return (await adapter).logout();
  },
  async requestPasswordReset(identifier: string) {
    return (await adapter).requestPasswordReset(identifier);
  },
};
