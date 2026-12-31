import type { InspectionTransport } from "./inspectionSync";
import { inspectionsService } from "@asr-atlas/api-client";

export const apiInspectionTransport: InspectionTransport = {
  async submit() {
    return inspectionsService.requireContract();
  },
};
