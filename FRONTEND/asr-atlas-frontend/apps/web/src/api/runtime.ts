import { createApiClient, isDemoDataAllowed } from "@asr-atlas/api-client";
import { getValidAccessToken } from "../auth/apiSession";

export const webApiClient = createApiClient({
  baseUrl: import.meta.env.VITE_API_BASE_URL,
  allowInsecureHttp: import.meta.env.DEV,
  prepareRequest: async (config) => {
    if (
      config.url?.startsWith("/auth/login") ||
      config.url?.startsWith("/auth/logout") ||
      config.url?.startsWith("/auth/password-reset")
    ) {
      return config;
    }
    const token = await getValidAccessToken(import.meta.env.VITE_API_BASE_URL);
    if (token) config.headers.set("Authorization", `Bearer ${token}`);
    return config;
  },
});

export const demoDataEnabled = isDemoDataAllowed(
  import.meta.env.DEV,
  import.meta.env.VITE_ENABLE_DEMO_DATA,
);
