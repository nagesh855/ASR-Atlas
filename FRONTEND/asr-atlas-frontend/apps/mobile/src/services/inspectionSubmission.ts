import type { SqliteInspectionStore } from "../data/inspectionStore";
import type { NewInspectionRecord } from "../domain/inspection";

export interface PhotoStorage {
  persistTemporaryPhoto(sourceUri: string, inspectionId: string): Promise<string>;
  remove(uri: string): Promise<void>;
}

export type InspectionDraft = Omit<NewInspectionRecord, "photoUri"> & {
  temporaryPhotoUri: string;
};

export async function saveInspectionOffline(
  store: SqliteInspectionStore,
  photoStorage: PhotoStorage,
  draft: InspectionDraft,
): Promise<void> {
  if (!draft.id || draft.id !== draft.idempotencyKey) {
    throw new Error("Inspection UUID and idempotency key must match.");
  }
  const { temporaryPhotoUri, ...recordData } = draft;
  const photoUri = await photoStorage.persistTemporaryPhoto(temporaryPhotoUri, draft.id);
  const record: NewInspectionRecord = {
    ...recordData,
    photoUri,
  };

  try {
    await store.insert(record);
  } catch (error) {
    try {
      await photoStorage.remove(photoUri);
    } catch (cleanupError) {
      const originalMessage =
        error instanceof Error ? error.message : "The inspection could not be saved.";
      const cleanupMessage =
        cleanupError instanceof Error
          ? cleanupError.message
          : "The captured photo could not be removed.";
      throw new Error(`${originalMessage} ${cleanupMessage}`);
    }
    throw error;
  }
}
