import type { TFunction } from "i18next";

const exactLabels: Record<string, string> = {
  "Demo road improvement": "demo.work.roadImprovement",
  "Demo school repair": "demo.work.schoolRepair",
  "Demo water structure": "demo.work.waterStructure",
  "Demo habitation access": "demo.work.habitationAccess",
  "Demo community building": "demo.work.communityBuilding",
  "Demo drainage work": "demo.work.drainage",
  "Demo clinic repair": "demo.work.clinicRepair",
  "Demo bridge maintenance": "demo.work.bridgeMaintenance",
  "Demo water access": "demo.work.waterAccess",
  "Demo school access path": "demo.work.schoolAccess",
  "Demo public building": "demo.work.publicBuilding",
  "Demo connecting road": "demo.work.connectingRoad",
  "Demo school building": "demo.building.school",
  "Demo clinic building": "demo.building.clinic",
  "Demo access path": "demo.work.accessPath",
  "Habitation Alpha (demo)": "demo.habitation.alpha",
  "Habitation Bravo (demo)": "demo.habitation.bravo",
  "Habitation Charlie (demo)": "demo.habitation.charlie",
  "Habitation Delta (demo)": "demo.habitation.delta",
  "Roads (demo)": "demo.department.roads",
  "Education (demo)": "demo.department.education",
  "Water (demo)": "demo.department.water",
  "Health (demo)": "demo.department.health",
  "Buildings (demo)": "demo.department.buildings",
  "Unassigned (demo)": "demo.department.unassigned",
  "Connectivity (demo)": "demo.department.connectivity",
  "Grant A (demo)": "demo.grant.a",
  "Grant B (demo)": "demo.grant.b",
  "Grant C (demo)": "demo.grant.c",
  Ongoing: "status.ongoing",
  Completed: "status.completed",
  Delayed: "status.delayed",
  "Not applicable": "demo.notApplicable",
  Unknown: "common.unknown",
  Reported: "demo.doli.reported",
  "Not reported": "demo.doli.notReported",
  "Inspection submitted": "demo.activity.inspectionSubmitted",
  "Work status updated": "demo.activity.workStatusUpdated",
  "Review requested": "demo.activity.reviewRequested",
  "Inspection pending": "demo.activity.inspectionPending",
  "18 minutes ago": "demo.time.18Minutes",
  "1 hour ago": "demo.time.1Hour",
  "3 hours ago": "demo.time.3Hours",
  Yesterday: "demo.time.yesterday",
  Today: "demo.time.today",
  "2 days ago": "demo.time.2Days",
  "3 days ago": "demo.time.3Days",
  "4 days ago": "demo.time.4Days",
  "5 days ago": "demo.time.5Days",
  "6 days ago": "demo.time.6Days",
  "Not supplied; tracked separately from progress": "demo.handoverNotSupplied",
  "Administrative area (demo)": "demo.category.administrativeArea",
  "Gram Panchayat (demo)": "demo.category.gramPanchayat",
  "Connectivity signal (unverified demo)": "demo.category.connectivity",
  "Habitation (demo)": "demo.category.habitation",
  "Road (demo)": "demo.category.road",
  "Building (demo)": "demo.category.building",
  "Reference (demo)": "demo.status.reference",
  "Reference only (demo)": "demo.status.referenceOnly",
  "Pending (demo)": "demo.status.pending",
  "Draft (demo)": "demo.status.draft",
  "Approved (demo)": "demo.status.approved",
  "Changes requested (demo)": "demo.status.changesRequested",
  "Not linked": "demo.notLinked",
  "not supplied": "common.notProvided",
  "Demo fixture": "common.mockOnly",
  "Synthetic reference row; not an official mandal record.": "demo.detail.mandalReference",
  "Synthetic reference row; not an official Gram Panchayat record.": "demo.detail.gpReference",
  "Synthetic map feature; not an official infrastructure record.": "demo.detail.mapFeature",
  "Synthetic dashboard fixture. Financial, contractor and agreement facts are not supplied.":
    "demo.detail.workFixture",
  "Synthetic label only. No allocation or financial amount is available.":
    "demo.detail.grantFixture",
  "Synthetic queue item for interface demonstration only. No real submission or decision exists.":
    "demo.detail.reviewFixture",
  "Connectivity signal: {{signal}}; Doli status: {{status}}": "demo.detail.connectivityFixture",
};

export function translateDemoLabel(value: string, t: TFunction): string {
  const mandal = /^Mandal (\d{2}) \(demo\)$/.exec(value);
  if (mandal?.[1]) return t("demo.mandal", { number: mandal[1] });

  const gramPanchayat = /^GP (\d{2}) \(demo\)$/.exec(value);
  if (gramPanchayat?.[1]) return t("demo.gramPanchayat", { number: gramPanchayat[1] });

  const habitation = /^Habitation (\d{2}) \(demo\)$/.exec(value);
  if (habitation?.[1]) return t("demo.habitationNumbered", { number: habitation[1] });

  const roadSegment = /^Demo road segment (\d{2})$/.exec(value);
  if (roadSegment?.[1]) return t("demo.roadSegment", { number: roadSegment[1] });

  const connectivityLine = /^Demo connectivity line (\d+)$/.exec(value);
  if (connectivityLine?.[1]) return t("demo.connectivityLine", { number: connectivityLine[1] });

  const reviewItem = /^Demo review item for (DEMO-\d+)$/.exec(value);
  if (reviewItem?.[1]) return t("demo.reviewItem", { id: reviewItem[1] });

  const connectivityDetail =
    /^Suspected no-road indicator: (yes \(unverified demo signal\)|no \(demo signal\))\. Doli status: (.+)\.$/.exec(
      value,
    );
  if (connectivityDetail?.[1] && connectivityDetail[2]) {
    return t("demo.detail.connectivityFixture", {
      signal:
        connectivityDetail[1] === "yes (unverified demo signal)"
          ? t("demo.signal.suspected")
          : t("demo.signal.notSuspected"),
      status: translateDemoLabel(connectivityDetail[2], t),
    });
  }

  const key = exactLabels[value];
  return key ? t(key) : value;
}
