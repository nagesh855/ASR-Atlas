import * as Network from "expo-network";
import type { NetworkMonitor, NetworkStatus } from "./inspectionSync";

function networkStatus(isConnected: boolean | null, isInternetReachable: boolean | null) {
  if (isConnected === false || isInternetReachable === false) return "offline";
  if (isConnected === true && isInternetReachable === true) return "online";
  return "unknown";
}

export const expoNetworkMonitor: NetworkMonitor = {
  async getStatus(): Promise<NetworkStatus> {
    const state = await Network.getNetworkStateAsync();
    return networkStatus(state.isConnected ?? null, state.isInternetReachable ?? null);
  },

  subscribe(listener) {
    const subscription = Network.addNetworkStateListener((state) => {
      listener(networkStatus(state.isConnected ?? null, state.isInternetReachable ?? null));
    });
    return () => subscription.remove();
  },
};
