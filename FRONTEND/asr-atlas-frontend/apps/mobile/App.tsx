import { useCallback, useEffect, useRef, useState } from "react";
import {
  ActivityIndicator,
  SafeAreaView,
  StyleSheet,
  Text as NativeText,
  View,
} from "react-native";
import { I18nextProvider, useTranslation } from "react-i18next";
import { useFonts } from "expo-font";
import NotoSansTelugu_400Regular from "@expo-google-fonts/noto-sans-telugu/400Regular/NotoSansTelugu_400Regular.ttf";
import NotoSansTelugu_700Bold from "@expo-google-fonts/noto-sans-telugu/700Bold/NotoSansTelugu_700Bold.ttf";
import NotoSansDevanagari_400Regular from "@expo-google-fonts/noto-sans-devanagari/400Regular/NotoSansDevanagari_400Regular.ttf";
import NotoSansDevanagari_700Bold from "@expo-google-fonts/noto-sans-devanagari/700Bold/NotoSansDevanagari_700Bold.ttf";
import { LanguagePicker } from "./src/components/LanguagePicker";
import { MobileText as Text } from "./src/components/MobileText";
import { openInspectionStore } from "./src/data/openInspectionStore";
import type { SqliteInspectionStore } from "./src/data/inspectionStore";
import type { InspectionRecord } from "./src/domain/inspection";
import { FieldEngineerApp } from "./src/features/field/FieldEngineerApp";
import { expoNetworkMonitor } from "./src/services/expoNetworkMonitor";
import { demoDataEnabled } from "./src/api/runtime";
import { apiInspectionTransport } from "./src/services/apiInspectionTransport";
import { createInspectionSyncCoordinator, type NetworkStatus } from "./src/services/inspectionSync";
import { mobileI18nRuntime } from "./src/i18n";

export default function App() {
  const [fontsLoaded, fontError] = useFonts({
    NotoSansTelugu_400Regular,
    NotoSansTelugu_700Bold,
    NotoSansDevanagari_400Regular,
    NotoSansDevanagari_700Bold,
  });

  if (!fontsLoaded && !fontError) {
    return (
      <SafeAreaView style={styles.loadingState}>
        <ActivityIndicator color="#176b87" />
        <NativeText>{mobileI18nRuntime.i18n.t("mobile.loadingFonts")}</NativeText>
      </SafeAreaView>
    );
  }

  if (fontError) {
    return (
      <SafeAreaView style={styles.errorState}>
        <NativeText accessibilityRole="alert">
          {mobileI18nRuntime.i18n.t("mobile.fontLoadFailure", {
            message: fontError.message,
          })}
        </NativeText>
      </SafeAreaView>
    );
  }

  return (
    <I18nextProvider i18n={mobileI18nRuntime.i18n}>
      {demoDataEnabled ? <DevelopmentFieldApp /> : <ContractUnavailableScreen />}
    </I18nextProvider>
  );
}

function ContractUnavailableScreen() {
  const { t } = useTranslation();
  return (
    <SafeAreaView style={styles.container}>
      <View style={styles.errorState}>
        <Text style={styles.errorTitle}>{t("mobile.fieldAppUnavailable")}</Text>
        <Text style={styles.errorText}>{t("mobile.backendUnavailable")}</Text>
        <LanguagePicker />
      </View>
    </SafeAreaView>
  );
}

function DevelopmentFieldApp() {
  const { t } = useTranslation();
  const [store, setStore] = useState<SqliteInspectionStore | null>(null);
  const [records, setRecords] = useState<InspectionRecord[]>([]);
  const [storageError, setStorageError] = useState("");
  const [networkStatus, setNetworkStatus] = useState<NetworkStatus>("checking");
  const [syncing, setSyncing] = useState(false);
  const [syncError, setSyncError] = useState("");
  const [authenticated, setAuthenticated] = useState(false);
  const syncCoordinator = useRef<ReturnType<typeof createInspectionSyncCoordinator> | null>(null);

  useEffect(() => {
    let active = true;
    void openInspectionStore()
      .then(async (openedStore) => {
        if (!active) return;
        setStore(openedStore);
        setRecords(await openedStore.listAll());
      })
      .catch((error: unknown) => {
        if (active) {
          setStorageError(
            error instanceof Error
              ? t("mobile.offlineDatabaseFailure", { message: error.message })
              : t("mobile.offlineDatabaseFailure", { message: t("common.error") }),
          );
        }
      });
    return () => {
      active = false;
    };
  }, [t]);

  const refreshRecords = useCallback(async () => {
    if (!store) return;
    try {
      setRecords(await store.listAll());
      setStorageError("");
    } catch (error) {
      setStorageError(
        error instanceof Error
          ? t("mobile.readOfflineFailure", { message: error.message })
          : t("mobile.readOfflineFailure", { message: t("common.error") }),
      );
    }
  }, [store, t]);

  useEffect(() => {
    if (!store || !authenticated) return;
    const coordinator = createInspectionSyncCoordinator({
      repository: store,
      network: expoNetworkMonitor,
      transport: apiInspectionTransport,
      onNetworkStatus: setNetworkStatus,
      onSyncingChange: (value) => {
        setSyncing(value);
        if (value) setSyncError("");
      },
      onRecordsChange: () => void refreshRecords(),
      onError: setSyncError,
    });
    syncCoordinator.current = coordinator;
    const stop = coordinator.start();
    return () => {
      stop();
      if (syncCoordinator.current === coordinator) syncCoordinator.current = null;
    };
  }, [store, authenticated, refreshRecords]);

  const syncNow = useCallback(async () => {
    const coordinator = syncCoordinator.current;
    if (!coordinator) throw new Error(t("mobile.noSyncReady"));
    if (networkStatus !== "online") throw new Error(t("mobile.notOnline"));
    setSyncError("");
    await coordinator.syncNow();
    await refreshRecords();
  }, [networkStatus, refreshRecords, t]);

  const saveCompleted = useCallback(() => {
    void refreshRecords();
    if (networkStatus === "online") {
      void syncCoordinator.current?.syncNow().catch((error: unknown) => {
        setSyncError(error instanceof Error ? error.message : t("mobile.retryFailure"));
      });
    }
  }, [networkStatus, refreshRecords, t]);

  return (
    <SafeAreaView style={styles.container}>
      {storageError && !store ? (
        <View style={styles.errorState}>
          <Text style={styles.errorTitle}>{t("mobile.offlineDatabaseUnavailable")}</Text>
          <Text style={styles.errorText}>{storageError}</Text>
          <Text style={styles.errorText}>{t("mobile.storageNotReady")}</Text>
        </View>
      ) : !store ? (
        <View style={styles.loadingState}>
          <ActivityIndicator color="#176b87" />
          <Text style={styles.loadingText}>{t("mobile.preparingStorage")}</Text>
        </View>
      ) : (
        <FieldEngineerApp
          store={store}
          storageError={storageError}
          records={records}
          networkStatus={networkStatus}
          syncing={syncing}
          syncError={syncError}
          onAuthenticationChange={setAuthenticated}
          onSyncNow={syncNow}
          onInspectionSaved={saveCompleted}
        />
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: "#f3f6f8" },
  loadingState: { flex: 1, justifyContent: "center", alignItems: "center", gap: 12, padding: 24 },
  loadingText: { color: "#17313b", fontSize: 13, textAlign: "center" },
  errorState: { flex: 1, justifyContent: "center", padding: 24, gap: 12 },
  errorTitle: { color: "#9a3029", fontSize: 18, fontWeight: "800" },
  errorText: { color: "#5b7079", fontSize: 13, lineHeight: 19 },
});
