import * as Crypto from "expo-crypto";
import { CameraView, useCameraPermissions } from "expo-camera";
import * as Location from "expo-location";
import { StatusBar } from "expo-status-bar";
import { useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { translateDemoLabel } from "@asr-atlas/i18n";
import {
  ActivityIndicator,
  Image,
  KeyboardAvoidingView,
  Linking,
  Modal,
  Platform,
  Pressable,
  SafeAreaView,
  ScrollView,
  StyleSheet,
  View,
} from "react-native";
import { LanguagePicker } from "../../components/LanguagePicker";
import { MobileText as Text } from "../../components/MobileText";
import { MobileTextInput as TextInput } from "../../components/MobileTextInput";
import type { SqliteInspectionStore } from "../../data/inspectionStore";
import type {
  AssignedWork,
  InspectionRecord,
  LocationCaptureStatus,
  ProgressObservation,
} from "../../domain/inspection";
import { demoAssignedWorks, getErrorMessage } from "../../domain/inspection";
import { cameraPermissionView, captureCurrentLocation } from "../../services/deviceCapture";
import type { NetworkStatus } from "../../services/inspectionSync";
import { inspectionPhotoStorage } from "../../services/inspectionPhotoStorage";
import { saveInspectionOffline } from "../../services/inspectionSubmission";

const colors = {
  background: "#f3f6f8",
  panel: "#ffffff",
  text: "#17313b",
  muted: "#5b7079",
  border: "#d8e2e6",
  brand: "#176b87",
  brandDark: "#124f65",
  green: "#23744f",
  greenSoft: "#e5f3ea",
  amber: "#7b5a19",
  amberSoft: "#fff4d6",
  red: "#9a3029",
  redSoft: "#fce8e6",
};

type MobileScreen = "works" | "work-detail" | "inspection" | "offline" | "sync";

interface CapturedPhoto {
  uri: string;
  width: number;
  height: number;
  capturedAt: string;
}

interface GPSCapture {
  status: LocationCaptureStatus;
  latitude: number | null;
  longitude: number | null;
  accuracyMeters: number | null;
  capturedAt: string | null;
  error: string | null;
}

function ActionButton({
  title,
  onPress,
  variant = "primary",
  disabled = false,
}: {
  title: string;
  onPress: () => void;
  variant?: "primary" | "secondary" | "danger";
  disabled?: boolean;
}) {
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityState={{ disabled }}
      disabled={disabled}
      onPress={onPress}
      style={({ pressed }) => [
        styles.button,
        variant === "secondary" && styles.buttonSecondary,
        variant === "danger" && styles.buttonDanger,
        disabled && styles.buttonDisabled,
        pressed && !disabled && styles.buttonPressed,
      ]}
    >
      <Text style={[styles.buttonText, variant === "secondary" && styles.buttonSecondaryText]}>
        {title}
      </Text>
    </Pressable>
  );
}

function Notice({
  children,
  tone = "info",
}: {
  children: string;
  tone?: "info" | "warning" | "error" | "success";
}) {
  const noticeStyle =
    tone === "warning"
      ? styles.noticeWarning
      : tone === "error"
        ? styles.noticeError
        : tone === "success"
          ? styles.noticeSuccess
          : styles.noticeInfo;
  return (
    <View accessibilityRole="alert" style={[styles.notice, noticeStyle]}>
      <Text style={styles.noticeText}>{children}</Text>
    </View>
  );
}

function Panel({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <View style={styles.panel}>
      <Text style={styles.panelTitle}>{title}</Text>
      {children}
    </View>
  );
}

function DemoNotice() {
  const { t } = useTranslation();
  return <Notice tone="warning">{t("mobile.demoNotice")}</Notice>;
}

function LoginScreen({ onSignIn }: { onSignIn: (name: string) => void }) {
  const { t } = useTranslation();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  function submit() {
    const name = username.trim();
    if (name.length < 2 || password.length < 1) {
      setError(t("mobile.credentialsRequired"));
      return;
    }
    setError("");
    setPassword("");
    onSignIn(name);
  }

  return (
    <KeyboardAvoidingView
      style={styles.loginShell}
      behavior={Platform.OS === "ios" ? "padding" : undefined}
    >
      <ScrollView contentContainerStyle={styles.loginContent} keyboardShouldPersistTaps="handled">
        <View style={styles.brandRow}>
          <View style={styles.brandMark}>
            <Text style={styles.brandMarkText}>A</Text>
          </View>
          <View>
            <Text style={styles.eyebrow}>{t("mobile.fieldOperations")}</Text>
            <Text style={styles.brand}>ASR ATLAS</Text>
          </View>
        </View>
        <View style={styles.panel}>
          <Text style={styles.title}>{t("mobile.loginTitle")}</Text>
          <Text style={styles.bodyText}>{t("mobile.accessTools")}</Text>
          {error ? <Notice tone="error">{error}</Notice> : null}
          <Text style={styles.inputLabel}>{t("mobile.username")}</Text>
          <TextInput
            accessibilityLabel={t("mobile.username")}
            autoCapitalize="none"
            autoComplete="username"
            onChangeText={setUsername}
            placeholder={t("mobile.enterUsername")}
            style={styles.input}
            value={username}
          />
          <Text style={styles.inputLabel}>{t("auth.password")}</Text>
          <TextInput
            accessibilityLabel={t("auth.password")}
            autoCapitalize="none"
            autoComplete="password"
            onChangeText={setPassword}
            onSubmitEditing={submit}
            placeholder={t("mobile.enterPassword")}
            secureTextEntry
            style={styles.input}
            value={password}
          />
          <ActionButton title={t("mobile.continue")} onPress={submit} />
          <Text style={styles.helperText}>{t("mobile.mockSignIn")}</Text>
          <LanguagePicker />
        </View>
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

function AssignedWorksScreen({ onOpenWork }: { onOpenWork: (work: AssignedWork) => void }) {
  const { t } = useTranslation();
  return (
    <ScrollView contentContainerStyle={styles.screenContent}>
      <Text style={styles.title}>{t("mobile.assignedWorks")}</Text>
      <Text style={styles.bodyText}>{t("mobile.worksOnDevice")}</Text>
      <DemoNotice />
      {demoAssignedWorks.map((work) => (
        <Pressable
          accessibilityRole="button"
          key={work.id}
          onPress={() => onOpenWork(work)}
          style={({ pressed }) => [styles.workCard, pressed && styles.buttonPressed]}
        >
          <View style={styles.rowBetween}>
            <Text style={styles.workName}>{translateDemoLabel(work.name, t)}</Text>
            <Text style={[styles.statusPill, work.status === "Delayed" && styles.statusDelayed]}>
              {t(`status.${work.status.toLowerCase()}`)}
            </Text>
          </View>
          <Text style={styles.bodyText}>{work.id}</Text>
          <Text style={styles.bodyText}>
            {translateDemoLabel(work.mandal, t)} · {translateDemoLabel(work.department, t)}
          </Text>
          <Text style={styles.progressText}>
            {t("mobile.progressDemo", { progress: work.progress })}
          </Text>
          <Text style={styles.linkText}>{t("mobile.openDetails")}</Text>
        </Pressable>
      ))}
      <Text style={styles.helperText}>{t("mobile.assignmentsUnavailable")}</Text>
    </ScrollView>
  );
}

function WorkDetailsScreen({
  work,
  onStartInspection,
}: {
  work: AssignedWork;
  onStartInspection: () => void;
}) {
  const { t } = useTranslation();
  return (
    <ScrollView contentContainerStyle={styles.screenContent}>
      <Text style={styles.eyebrow}>{t("mobile.openWork")}</Text>
      <Text style={styles.title}>{translateDemoLabel(work.name, t)}</Text>
      <DemoNotice />
      <Panel title={t("mobile.workSummary")}>
        <InfoRow label={t("mobile.workId")} value={work.id} />
        <InfoRow label={t("dashboard.mandal")} value={translateDemoLabel(work.mandal, t)} />
        <InfoRow label={t("mobile.department")} value={translateDemoLabel(work.department, t)} />
        <InfoRow label={t("mobile.workStatus")} value={t(`status.${work.status.toLowerCase()}`)} />
        <InfoRow
          label={t("dashboard.workProgress")}
          value={t("mobile.progressDemo", { progress: work.progress })}
        />
        <InfoRow label={t("mobile.handover")} value={t("mobile.notSupplied")} />
      </Panel>
      <Notice>{t("mobile.progressHandoverNote")}</Notice>
      <ActionButton title={t("mobile.startInspection")} onPress={onStartInspection} />
    </ScrollView>
  );
}

function InfoRow({ label, value }: { label: string; value: string }) {
  return (
    <View style={styles.infoRow}>
      <Text style={styles.infoLabel}>{label}</Text>
      <Text style={styles.infoValue}>{value}</Text>
    </View>
  );
}

function FreshCameraModal({
  visible,
  previousPhotoUri,
  onClose,
  onCaptured,
}: {
  visible: boolean;
  previousPhotoUri?: string;
  onClose: () => void;
  onCaptured: (photo: CapturedPhoto) => void;
}) {
  const { t } = useTranslation();
  const [permission, requestPermission] = useCameraPermissions();
  const [cameraReady, setCameraReady] = useState(false);
  const [capturing, setCapturing] = useState(false);
  const [cameraError, setCameraError] = useState("");
  const camera = useRef<CameraView>(null);
  const permissionView = cameraPermissionView(
    permission ? { granted: permission.granted, canAskAgain: permission.canAskAgain } : null,
  );

  async function capture() {
    if (!camera.current || !cameraReady) return;
    setCapturing(true);
    setCameraError("");
    try {
      const picture = await camera.current.takePictureAsync({ quality: 0.85 });
      if (!picture) throw new Error(t("mobile.cameraNoImage"));
      onCaptured({
        uri: picture.uri,
        width: picture.width,
        height: picture.height,
        capturedAt: new Date().toISOString(),
      });
    } catch (error) {
      setCameraError(t("mobile.cameraFailure", { message: getErrorMessage(error) }));
    } finally {
      setCapturing(false);
    }
  }

  return (
    <Modal
      animationType="slide"
      onRequestClose={onClose}
      presentationStyle="fullScreen"
      visible={visible}
    >
      <SafeAreaView style={styles.cameraShell}>
        <View style={styles.cameraHeader}>
          <Text style={[styles.panelTitle, styles.cameraTitle]}>{t("mobile.liveCamera")}</Text>
          <ActionButton title={t("mobile.close")} onPress={onClose} variant="secondary" />
        </View>
        <Text style={[styles.helperText, styles.cameraHelperText]}>
          {t("mobile.officialCameraOnly")}
        </Text>
        {permissionView.state === "checking" ? (
          <View style={styles.centerState}>
            <ActivityIndicator color={colors.brand} />
            <Text style={styles.bodyText}>{t("mobile.checkingCamera")}</Text>
          </View>
        ) : permissionView.state === "denied" ? (
          <View style={styles.centerState}>
            <Notice tone="error">{t("mobile.cameraRequired")}</Notice>
            {permissionView.canAskAgain ? (
              <ActionButton
                title={t("mobile.allowCamera")}
                onPress={() => {
                  setCameraError("");
                  void requestPermission().catch((error: unknown) =>
                    setCameraError(
                      t("mobile.cameraPermissionRequestFailure", {
                        message: getErrorMessage(error),
                      }),
                    ),
                  );
                }}
              />
            ) : (
              <ActionButton
                title={t("mobile.openDeviceSettings")}
                onPress={() => {
                  void Linking.openSettings().catch((error: unknown) =>
                    setCameraError(
                      t("mobile.openSettingsFailure", { message: getErrorMessage(error) }),
                    ),
                  );
                }}
                variant="secondary"
              />
            )}
          </View>
        ) : (
          <>
            <View style={styles.cameraFrame}>
              <CameraView
                facing="back"
                onMountError={(event) => {
                  setCameraReady(false);
                  setCameraError(t("mobile.cameraStartFailure", { message: event.message }));
                }}
                onCameraReady={() => setCameraReady(true)}
                ref={camera}
                style={StyleSheet.absoluteFill}
              />
              {previousPhotoUri ? (
                <View pointerEvents="none" style={styles.previousPhotoOverlay}>
                  <Image
                    resizeMode="cover"
                    source={{ uri: previousPhotoUri }}
                    style={StyleSheet.absoluteFill}
                  />
                </View>
              ) : null}
            </View>
            {previousPhotoUri ? (
              <Text style={[styles.helperText, styles.cameraHelperText]}>
                {t("mobile.previousPhotoOverlay")}
              </Text>
            ) : (
              <Text style={[styles.helperText, styles.cameraHelperText]}>
                {t("mobile.noPreviousPhoto")}
              </Text>
            )}
            <ActionButton
              title={capturing ? t("mobile.capturing") : t("mobile.captureFresh")}
              disabled={!cameraReady || capturing}
              onPress={() => void capture()}
            />
          </>
        )}
        {cameraError ? <Notice tone="error">{cameraError}</Notice> : null}
      </SafeAreaView>
    </Modal>
  );
}

function OfflineRecordsScreen({ records }: { records: InspectionRecord[] }) {
  const { t } = useTranslation();
  return (
    <ScrollView contentContainerStyle={styles.screenContent}>
      <Text style={styles.title}>{t("mobile.offlineRecords")}</Text>
      <Text style={styles.bodyText}>{t("mobile.offlineDescription")}</Text>
      {records.length === 0 ? (
        <Panel title={t("mobile.noSavedInspections")}>
          <Text style={styles.bodyText}>{t("mobile.savedAppearHere")}</Text>
        </Panel>
      ) : (
        records.map((record) => (
          <View key={record.id} style={styles.workCard}>
            <View style={styles.rowBetween}>
              <Text style={styles.workName}>{translateDemoLabel(record.workName, t)}</Text>
              <Text
                style={[
                  styles.statusPill,
                  record.status === "failed" && styles.statusFailed,
                  record.status === "synced" && styles.statusSynced,
                ]}
              >
                {t(`mobile.${record.status}`)}
              </Text>
            </View>
            <Text style={styles.bodyText}>{record.workId}</Text>
            <Text style={styles.bodyText}>{t("mobile.inspectionId", { id: record.id })}</Text>
            <Text style={styles.bodyText}>
              {t("mobile.inspectionTimestamp", { timestamp: record.deviceTimestamp })}
            </Text>
            {record.lastError ? <Notice tone="error">{record.lastError}</Notice> : null}
          </View>
        ))
      )}
    </ScrollView>
  );
}

function SyncDashboard({
  records,
  networkStatus,
  syncing,
  syncError,
  onSync,
}: {
  records: InspectionRecord[];
  networkStatus: NetworkStatus;
  syncing: boolean;
  syncError: string;
  onSync: () => Promise<void>;
}) {
  const { t } = useTranslation();
  const [retryError, setRetryError] = useState("");
  const counts = {
    pending: records.filter((record) => record.status === "pending").length,
    syncing: records.filter((record) => record.status === "syncing").length,
    synced: records.filter((record) => record.status === "synced").length,
    failed: records.filter((record) => record.status === "failed").length,
  };
  const networkLabels: Record<NetworkStatus, string> = {
    checking: t("mobile.checkingConnection"),
    online: t("mobile.online"),
    offline: t("mobile.offline"),
    unknown: t("mobile.connectionUnknown"),
  };

  async function retry() {
    setRetryError("");
    try {
      await onSync();
    } catch (error) {
      setRetryError(getErrorMessage(error));
    }
  }

  return (
    <ScrollView contentContainerStyle={styles.screenContent}>
      <Text style={styles.title}>{t("mobile.synchronization")}</Text>
      <Text style={styles.bodyText}>
        {t("mobile.connectionPrefix", { status: networkLabels[networkStatus] })}
      </Text>
      <DemoNotice />
      <Panel title={t("mobile.inspectionQueue")}>
        <InfoRow label={t("mobile.pending")} value={String(counts.pending)} />
        <InfoRow label={t("mobile.syncing")} value={String(counts.syncing)} />
        <InfoRow label={t("mobile.synced")} value={String(counts.synced)} />
        <InfoRow label={t("mobile.failed")} value={String(counts.failed)} />
      </Panel>
      <Notice tone="error">{t("mobile.noSyncContract")}</Notice>
      {syncError ? <Notice tone="error">{syncError}</Notice> : null}
      {retryError ? <Notice tone="error">{retryError}</Notice> : null}
      <ActionButton
        title={syncing ? t("mobile.syncingNow") : t("mobile.syncRetry")}
        disabled={syncing || networkStatus !== "online" || counts.pending + counts.failed === 0}
        onPress={() => void retry()}
      />
      <Panel title={t("mobile.pushNotifications")}>
        <Text style={styles.bodyText}>{t("mobile.fcmUnavailable")}</Text>
      </Panel>
    </ScrollView>
  );
}

function FieldInspectionScreen({
  store,
  work,
  onSaved,
  onCancel,
}: {
  store: SqliteInspectionStore;
  work: AssignedWork;
  onSaved: () => void;
  onCancel: () => void;
}) {
  const { t } = useTranslation();
  const [cameraOpen, setCameraOpen] = useState(false);
  const [photo, setPhoto] = useState<CapturedPhoto | null>(null);
  const [gps, setGps] = useState<GPSCapture>({
    status: "not_attempted",
    latitude: null,
    longitude: null,
    accuracyMeters: null,
    capturedAt: null,
    error: null,
  });
  const [gpsBusy, setGpsBusy] = useState(false);
  const [remarks, setRemarks] = useState("");
  const [observation, setObservation] = useState<ProgressObservation | null>(null);
  const [noProgressReason, setNoProgressReason] = useState("");
  const [validationError, setValidationError] = useState("");
  const [saveError, setSaveError] = useState("");
  const [saving, setSaving] = useState(false);
  const [inspectionId] = useState(() => Crypto.randomUUID());

  async function captureGPS() {
    setGpsBusy(true);
    setGps({
      status: "acquiring",
      latitude: null,
      longitude: null,
      accuracyMeters: null,
      capturedAt: null,
      error: null,
    });
    try {
      const result = await captureCurrentLocation({
        async requestPermission() {
          const permission = await Location.requestForegroundPermissionsAsync();
          return { granted: permission.granted, canAskAgain: permission.canAskAgain };
        },
        servicesEnabled: () => Location.hasServicesEnabledAsync(),
        async getCurrentPosition() {
          const position = await Location.getCurrentPositionAsync({
            accuracy: Location.Accuracy.High,
          });
          return {
            latitude: position.coords.latitude,
            longitude: position.coords.longitude,
            accuracy: position.coords.accuracy,
            timestamp: position.timestamp,
          };
        },
      });
      setGps(result);
    } catch (error) {
      setGps({
        status: "unavailable",
        latitude: null,
        longitude: null,
        accuracyMeters: null,
        capturedAt: null,
        error: t("mobile.gpsFailure", { message: getErrorMessage(error) }),
      });
    } finally {
      setGpsBusy(false);
    }
  }

  async function openLocationSettings() {
    try {
      await Linking.openSettings();
    } catch (error) {
      setGps((current) => ({
        ...current,
        error: t("mobile.locationSettingsFailure", { message: getErrorMessage(error) }),
      }));
    }
  }

  async function save() {
    setValidationError("");
    setSaveError("");
    if (!photo) {
      setValidationError(t("mobile.capturePhotoRequired"));
      return;
    }
    if (!observation) {
      setValidationError(t("mobile.selectObservation"));
      return;
    }
    if (remarks.trim().length < 3) {
      setValidationError(t("mobile.enterRemarksValidation"));
      return;
    }
    if (observation === "no_visible_progress" && noProgressReason.trim().length < 3) {
      setValidationError(t("mobile.enterNoProgressReason"));
      return;
    }

    setSaving(true);
    try {
      await saveInspectionOffline(store, inspectionPhotoStorage, {
        id: inspectionId,
        idempotencyKey: inspectionId,
        workId: work.id,
        workName: work.name,
        temporaryPhotoUri: photo.uri,
        photoWidth: photo.width,
        photoHeight: photo.height,
        photoCapturedAt: photo.capturedAt,
        previousPhotoUri: work.previousPhotoUri ?? null,
        latitude: gps.latitude,
        longitude: gps.longitude,
        accuracyMeters: gps.accuracyMeters,
        locationCapturedAt: gps.capturedAt,
        locationStatus: gps.status,
        locationError: gps.error,
        remarks: remarks.trim(),
        progressObservation: observation,
        noVisibleProgressReason:
          observation === "no_visible_progress" ? noProgressReason.trim() : null,
        deviceTimestamp: new Date().toISOString(),
      });
      onSaved();
    } catch (error) {
      setSaveError(t("mobile.saveOfflineFailure", { message: getErrorMessage(error) }));
    } finally {
      setSaving(false);
    }
  }

  return (
    <>
      <ScrollView contentContainerStyle={styles.screenContent} keyboardShouldPersistTaps="handled">
        <Text style={styles.eyebrow}>{t("mobile.fieldInspection", { id: work.id })}</Text>
        <Text style={styles.title}>{translateDemoLabel(work.name, t)}</Text>
        <DemoNotice />
        <Panel title={t("mobile.previousComparison")}>
          {work.previousPhotoUri ? (
            <Image
              accessibilityLabel={t("mobile.previousInspectionPhoto")}
              resizeMode="cover"
              source={{ uri: work.previousPhotoUri }}
              style={styles.previousPhotoCard}
            />
          ) : (
            <Text style={styles.bodyText}>{t("mobile.noPreviousPhoto")}</Text>
          )}
          <Text style={styles.helperText}>{t("mobile.previousPhotoOverlayHint")}</Text>
        </Panel>
        <Panel title={t("mobile.currentPhoto")}>
          {photo ? (
            <>
              <Image
                accessibilityLabel={t("mobile.currentPhoto")}
                resizeMode="cover"
                source={{ uri: photo.uri }}
                style={styles.currentPhoto}
              />
              <InfoRow
                label={t("mobile.imageDimensions")}
                value={`${photo.width} × ${photo.height}`}
              />
              <InfoRow label={t("mobile.deviceCaptureTime")} value={photo.capturedAt} />
            </>
          ) : (
            <Text style={styles.bodyText}>{t("mobile.freshPhotoRequired")}</Text>
          )}
          <Text style={styles.helperText}>{t("mobile.cameraOnly")}</Text>
          <ActionButton
            title={photo ? t("mobile.retakePhoto") : t("mobile.openCamera")}
            onPress={() => setCameraOpen(true)}
          />
        </Panel>
        <Panel title={t("mobile.gpsInformation")}>
          <InfoRow label={t("mobile.locationStatus")} value={t(`mobile.gpsStatus.${gps.status}`)} />
          <InfoRow
            label={t("mobile.latitude")}
            value={gps.latitude === null ? t("common.notAvailable") : String(gps.latitude)}
          />
          <InfoRow
            label={t("mobile.longitude")}
            value={gps.longitude === null ? t("common.notAvailable") : String(gps.longitude)}
          />
          <InfoRow
            label={t("mobile.gpsAccuracy")}
            value={
              gps.accuracyMeters === null ||
              !Number.isFinite(gps.accuracyMeters) ||
              gps.accuracyMeters < 0
                ? t("mobile.accuracyUnknown")
                : `±${gps.accuracyMeters.toFixed(1)} m`
            }
          />
          <InfoRow
            label={t("mobile.gpsTimestamp")}
            value={gps.capturedAt ?? t("mobile.notCaptured")}
          />
          {gps.error ? <Notice tone="error">{gps.error}</Notice> : null}
          {gps.status === "denied" ? (
            <ActionButton
              title={t("mobile.openDeviceSettings")}
              onPress={() => void openLocationSettings()}
              variant="secondary"
            />
          ) : null}
          {gps.status === "not_attempted" ? <Notice>{t("mobile.gpsNotCaptured")}</Notice> : null}
          <ActionButton
            title={gpsBusy ? t("mobile.acquiringGps") : t("mobile.captureGps")}
            disabled={gpsBusy}
            onPress={() => void captureGPS()}
            variant="secondary"
          />
        </Panel>
        <Panel title={t("mobile.visibleProgress")}>
          <View style={styles.choiceRow}>
            <ChoiceButton
              title={t("mobile.visibleProgressObserved")}
              selected={observation === "visible_progress"}
              onPress={() => setObservation("visible_progress")}
            />
            <ChoiceButton
              title={t("mobile.noVisibleProgress")}
              selected={observation === "no_visible_progress"}
              onPress={() => setObservation("no_visible_progress")}
            />
          </View>
          {observation === "no_visible_progress" ? (
            <>
              <Text style={styles.inputLabel}>{t("mobile.noProgressReason")}</Text>
              <TextInput
                accessibilityLabel={t("mobile.noProgressReason")}
                multiline
                onChangeText={setNoProgressReason}
                placeholder={t("mobile.describeReason")}
                style={[styles.input, styles.multilineInput]}
                value={noProgressReason}
              />
            </>
          ) : null}
          <Text style={styles.inputLabel}>{t("mobile.remarks")}</Text>
          <TextInput
            accessibilityLabel={t("mobile.remarks")}
            multiline
            onChangeText={setRemarks}
            placeholder={t("mobile.enterRemarks")}
            style={[styles.input, styles.multilineInput]}
            value={remarks}
          />
          {validationError ? <Notice tone="error">{validationError}</Notice> : null}
          {saveError ? <Notice tone="error">{saveError}</Notice> : null}
          {gps.status !== "captured" || gps.accuracyMeters === null ? (
            <Notice tone="warning">{t("mobile.gpsUnknownWarning")}</Notice>
          ) : null}
          <ActionButton
            title={saving ? t("mobile.savingOffline") : t("mobile.saveInspection")}
            disabled={saving || gpsBusy}
            onPress={() => void save()}
          />
          <ActionButton
            title={t("mobile.cancelInspection")}
            onPress={onCancel}
            variant="secondary"
          />
        </Panel>
      </ScrollView>
      <FreshCameraModal
        visible={cameraOpen}
        previousPhotoUri={work.previousPhotoUri}
        onClose={() => setCameraOpen(false)}
        onCaptured={(captured) => {
          setPhoto(captured);
          setCameraOpen(false);
        }}
      />
    </>
  );
}

function ChoiceButton({
  title,
  selected,
  onPress,
}: {
  title: string;
  selected: boolean;
  onPress: () => void;
}) {
  return (
    <Pressable
      accessibilityRole="radio"
      accessibilityState={{ checked: selected }}
      onPress={onPress}
      style={[styles.choice, selected && styles.choiceSelected]}
    >
      <Text style={[styles.choiceText, selected && styles.choiceTextSelected]}>{title}</Text>
    </Pressable>
  );
}

export function FieldEngineerApp({
  store,
  storageError,
  records,
  networkStatus,
  syncing,
  syncError,
  onAuthenticationChange,
  onInspectionSaved,
  onSyncNow,
}: {
  store: SqliteInspectionStore | null;
  storageError: string;
  records: InspectionRecord[];
  networkStatus: NetworkStatus;
  syncing: boolean;
  syncError: string;
  onAuthenticationChange: (authenticated: boolean) => void;
  onInspectionSaved: () => void;
  onSyncNow: () => Promise<void>;
}) {
  const { t } = useTranslation();
  const [fieldEngineerName, setFieldEngineerName] = useState("");
  const [screen, setScreen] = useState<MobileScreen>("works");
  const [selectedWork, setSelectedWork] = useState<AssignedWork | null>(null);
  if (!fieldEngineerName) {
    return (
      <>
        <StatusBar style="dark" />
        <SafeAreaView style={styles.appShell}>
          <LoginScreen
            onSignIn={(name) => {
              setFieldEngineerName(name);
              onAuthenticationChange(true);
            }}
          />
        </SafeAreaView>
      </>
    );
  }

  function openWork(work: AssignedWork) {
    setSelectedWork(work);
    setScreen("work-detail");
  }

  let content: React.ReactNode;
  if (screen === "works") {
    content = <AssignedWorksScreen onOpenWork={openWork} />;
  } else if (screen === "work-detail" && selectedWork) {
    content = (
      <WorkDetailsScreen
        work={selectedWork}
        onStartInspection={() => {
          setScreen("inspection");
        }}
      />
    );
  } else if (screen === "inspection" && selectedWork) {
    content = store ? (
      <FieldInspectionScreen
        key={`${selectedWork.id}-${screen}`}
        store={store}
        work={selectedWork}
        onSaved={() => {
          onInspectionSaved();
          setScreen("offline");
        }}
        onCancel={() => setScreen("work-detail")}
      />
    ) : (
      <Notice tone="error">{storageError || t("mobile.storageUnavailable")}</Notice>
    );
  } else if (screen === "offline") {
    content = <OfflineRecordsScreen records={records} />;
  } else if (screen === "sync") {
    content = (
      <SyncDashboard
        records={records}
        networkStatus={networkStatus}
        syncing={syncing}
        syncError={syncError}
        onSync={onSyncNow}
      />
    );
  } else {
    content = <AssignedWorksScreen onOpenWork={openWork} />;
  }

  return (
    <>
      <StatusBar style="dark" />
      <SafeAreaView style={styles.appShell}>
        <View style={styles.appHeader}>
          <View>
            <Text style={styles.eyebrow}>ASR ATLAS · {t("mobile.fieldEngineerRole")}</Text>
            <Text style={styles.headerName}>{fieldEngineerName}</Text>
          </View>
          <Pressable
            accessibilityRole="button"
            onPress={() => {
              setFieldEngineerName("");
              setScreen("works");
              setSelectedWork(null);
              onAuthenticationChange(false);
            }}
            style={styles.signOutButton}
          >
            <Text style={styles.signOutText}>{t("mobile.signOut")}</Text>
          </Pressable>
        </View>
        <View style={styles.languageBar}>
          <LanguagePicker />
        </View>
        {storageError ? <Notice tone="error">{storageError}</Notice> : null}
        <View style={styles.mainContent}>{content}</View>
        <View accessibilityRole="tablist" style={styles.tabBar}>
          <TabButton
            title={t("mobile.worksTab")}
            selected={screen === "works" || screen === "work-detail" || screen === "inspection"}
            onPress={() => setScreen("works")}
          />
          <TabButton
            title={t("mobile.offlineTab", { count: records.length })}
            selected={screen === "offline"}
            onPress={() => setScreen("offline")}
          />
          <TabButton
            title={t("mobile.syncTab")}
            selected={screen === "sync"}
            onPress={() => setScreen("sync")}
          />
        </View>
      </SafeAreaView>
    </>
  );
}

function TabButton({
  title,
  selected,
  onPress,
}: {
  title: string;
  selected: boolean;
  onPress: () => void;
}) {
  return (
    <Pressable
      accessibilityRole="tab"
      accessibilityState={{ selected }}
      onPress={onPress}
      style={[styles.tab, selected && styles.tabSelected]}
    >
      <Text style={[styles.tabText, selected && styles.tabTextSelected]}>{title}</Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  appShell: { flex: 1, backgroundColor: colors.background },
  loginShell: { flex: 1 },
  loginContent: { flexGrow: 1, justifyContent: "center", padding: 20, gap: 16 },
  screenContent: { padding: 16, gap: 14, paddingBottom: 30 },
  brandRow: { flexDirection: "row", alignItems: "center", gap: 12, marginBottom: 10 },
  brandMark: {
    width: 44,
    height: 44,
    borderRadius: 9,
    backgroundColor: colors.green,
    alignItems: "center",
    justifyContent: "center",
  },
  brandMarkText: { color: "#fff", fontSize: 20, fontWeight: "800" },
  eyebrow: { color: colors.brand, fontSize: 11, fontWeight: "800", letterSpacing: 0.7 },
  brand: { color: colors.text, fontSize: 20, fontWeight: "800", marginTop: 2 },
  title: { color: colors.text, fontSize: 23, lineHeight: 29, fontWeight: "800" },
  headerName: { color: colors.text, fontSize: 15, fontWeight: "700", marginTop: 3 },
  bodyText: { color: colors.muted, fontSize: 13, lineHeight: 19 },
  helperText: { color: colors.muted, fontSize: 11, lineHeight: 16, marginTop: 6 },
  panel: {
    backgroundColor: colors.panel,
    borderColor: colors.border,
    borderWidth: 1,
    borderRadius: 10,
    padding: 15,
    gap: 10,
  },
  panelTitle: { color: colors.text, fontSize: 15, fontWeight: "800", marginBottom: 2 },
  inputLabel: { color: colors.text, fontSize: 12, fontWeight: "700", marginTop: 4 },
  input: {
    minHeight: 44,
    borderColor: colors.border,
    borderWidth: 1,
    borderRadius: 7,
    backgroundColor: colors.panel,
    color: colors.text,
    paddingHorizontal: 11,
    paddingVertical: 9,
    fontSize: 14,
  },
  multilineInput: { minHeight: 90, textAlignVertical: "top" },
  button: {
    minHeight: 46,
    justifyContent: "center",
    alignItems: "center",
    paddingHorizontal: 14,
    paddingVertical: 10,
    borderRadius: 8,
    backgroundColor: colors.brand,
    marginTop: 4,
  },
  buttonSecondary: { backgroundColor: colors.panel, borderColor: colors.border, borderWidth: 1 },
  buttonDanger: { backgroundColor: colors.red },
  buttonDisabled: { opacity: 0.48 },
  buttonPressed: { opacity: 0.82 },
  buttonText: { color: "#fff", fontSize: 14, fontWeight: "800" },
  buttonSecondaryText: { color: colors.brandDark },
  notice: { borderRadius: 8, padding: 11, borderWidth: 1 },
  noticeInfo: { backgroundColor: "#eaf3f6", borderColor: "#c7dfe8" },
  noticeWarning: { backgroundColor: colors.amberSoft, borderColor: "#ebd99e" },
  noticeError: { backgroundColor: colors.redSoft, borderColor: "#e9c0bc" },
  noticeSuccess: { backgroundColor: colors.greenSoft, borderColor: "#c2e1ce" },
  noticeText: { color: colors.text, fontSize: 12, lineHeight: 17 },
  workCard: {
    backgroundColor: colors.panel,
    borderColor: colors.border,
    borderWidth: 1,
    borderRadius: 10,
    padding: 14,
    gap: 8,
  },
  workName: { flex: 1, color: colors.text, fontSize: 15, lineHeight: 20, fontWeight: "800" },
  rowBetween: { flexDirection: "row", alignItems: "flex-start", gap: 9 },
  statusPill: {
    overflow: "hidden",
    borderRadius: 20,
    backgroundColor: colors.greenSoft,
    color: colors.green,
    paddingHorizontal: 9,
    paddingVertical: 5,
    fontSize: 10,
    fontWeight: "800",
  },
  statusDelayed: { backgroundColor: colors.amberSoft, color: colors.amber },
  statusFailed: { backgroundColor: colors.redSoft, color: colors.red },
  statusSynced: { backgroundColor: colors.greenSoft, color: colors.green },
  progressText: { color: colors.text, fontSize: 12, fontWeight: "700" },
  linkText: { color: colors.brand, fontSize: 12, fontWeight: "800", marginTop: 4 },
  infoRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "flex-start",
    gap: 12,
    paddingVertical: 7,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: colors.border,
  },
  infoLabel: { flex: 1, color: colors.muted, fontSize: 12 },
  infoValue: { flex: 1.2, color: colors.text, fontSize: 12, fontWeight: "600", textAlign: "right" },
  choiceRow: { flexDirection: "row", gap: 8 },
  choice: {
    flex: 1,
    minHeight: 45,
    justifyContent: "center",
    alignItems: "center",
    padding: 8,
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: 8,
    backgroundColor: colors.panel,
  },
  choiceSelected: { borderColor: colors.brand, backgroundColor: "#e9f3f6" },
  choiceText: { color: colors.text, fontSize: 11, fontWeight: "700", textAlign: "center" },
  choiceTextSelected: { color: colors.brandDark },
  currentPhoto: { width: "100%", height: 200, borderRadius: 8, backgroundColor: colors.background },
  previousPhotoCard: {
    width: "100%",
    height: 150,
    borderRadius: 8,
    backgroundColor: colors.background,
  },
  cameraShell: { flex: 1, padding: 16, backgroundColor: "#101a1e", gap: 12 },
  cameraTitle: { color: "#f1f5f6" },
  cameraHelperText: { color: "#d2dde0" },
  cameraHeader: { flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  cameraFrame: {
    flex: 1,
    minHeight: 320,
    overflow: "hidden",
    borderRadius: 9,
    backgroundColor: "#25343a",
  },
  previousPhotoOverlay: { ...StyleSheet.absoluteFillObject, opacity: 0.22 },
  centerState: { flex: 1, justifyContent: "center", alignItems: "stretch", gap: 14 },
  appHeader: {
    minHeight: 62,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingHorizontal: 16,
    borderBottomWidth: 1,
    borderBottomColor: colors.border,
    backgroundColor: colors.panel,
  },
  languageBar: { paddingHorizontal: 12, paddingVertical: 6, backgroundColor: colors.panel },
  signOutButton: { padding: 9 },
  signOutText: { color: colors.brand, fontSize: 12, fontWeight: "800" },
  mainContent: { flex: 1 },
  tabBar: {
    minHeight: 58,
    flexDirection: "row",
    justifyContent: "space-around",
    borderTopWidth: 1,
    borderTopColor: colors.border,
    backgroundColor: colors.panel,
    paddingHorizontal: 4,
  },
  tab: { minWidth: 80, justifyContent: "center", alignItems: "center", paddingHorizontal: 8 },
  tabSelected: { borderTopWidth: 3, borderTopColor: colors.brand },
  tabText: { color: colors.muted, fontSize: 11, fontWeight: "700" },
  tabTextSelected: { color: colors.brand, fontWeight: "800" },
});
