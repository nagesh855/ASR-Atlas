import { createApiClient, isDemoDataAllowed } from "@asr-atlas/api-client";

export const webApiClient = createApiClient({
  baseUrl: import.meta.env.VITE_API_BASE_URL,
  allowInsecureHttp: import.meta.env.DEV,
});

export const demoDataEnabled = isDemoDataAllowed(
  import.meta.env.DEV,
  import.meta.env.VITE_ENABLE_DEMO_DATA,
);
