import { createApiClient, isDemoDataAllowed } from "@asr-atlas/api-client";

export const mobileApiClient = createApiClient({
  baseUrl: process.env.EXPO_PUBLIC_API_BASE_URL,
  allowInsecureHttp: __DEV__,
});

export const mobileWebSocketBaseUrl = process.env.EXPO_PUBLIC_WS_BASE_URL;

export const demoDataEnabled = isDemoDataAllowed(__DEV__, process.env.EXPO_PUBLIC_ENABLE_DEMO_DATA);
