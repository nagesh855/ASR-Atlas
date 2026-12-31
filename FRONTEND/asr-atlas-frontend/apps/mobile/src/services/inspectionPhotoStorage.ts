import * as FileSystem from "expo-file-system/legacy";
import type { PhotoStorage } from "./inspectionSubmission";

export const inspectionPhotoStorage: PhotoStorage = {
  async persistTemporaryPhoto(sourceUri, inspectionId) {
    if (!FileSystem.documentDirectory) {
      throw new Error(
        "The device document directory is unavailable; the inspection photo was not saved.",
      );
    }
    const directory = `${FileSystem.documentDirectory}inspections/`;
    const directoryInfo = await FileSystem.getInfoAsync(directory);
    if (!directoryInfo.exists) {
      await FileSystem.makeDirectoryAsync(directory, { intermediates: true });
    }
    const destination = `${directory}${inspectionId}.jpg`;
    await FileSystem.copyAsync({ from: sourceUri, to: destination });
    return destination;
  },

  async remove(uri) {
    await FileSystem.deleteAsync(uri, { idempotent: true });
  },
};
