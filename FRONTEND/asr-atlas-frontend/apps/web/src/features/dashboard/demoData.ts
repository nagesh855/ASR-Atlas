export interface DemoWork {
  id: string;
  name: string;
  mandal: string;
  department: string;
  grant: string;
  status: "Ongoing" | "Completed" | "Delayed";
  inspectionPending: boolean;
  attention: boolean;
  progress: number;
  updated: string;
}

export interface DemoActivity {
  id: string;
  label: string;
  location: string;
  time: string;
  tone: "blue" | "green" | "amber";
}

export interface DemoDashboardData {
  works: DemoWork[];
  activities: DemoActivity[];
}

export const demoDashboardData: DemoDashboardData = {
  works: [
    {
      id: "DEMO-001",
      name: "Demo road improvement",
      mandal: "Mandal 01 (demo)",
      department: "Roads (demo)",
      grant: "Grant A (demo)",
      status: "Ongoing",
      inspectionPending: true,
      attention: false,
      progress: 42,
      updated: "Today",
    },
    {
      id: "DEMO-002",
      name: "Demo school repair",
      mandal: "Mandal 02 (demo)",
      department: "Education (demo)",
      grant: "Grant B (demo)",
      status: "Delayed",
      inspectionPending: true,
      attention: true,
      progress: 27,
      updated: "Yesterday",
    },
    {
      id: "DEMO-003",
      name: "Demo water structure",
      mandal: "Mandal 03 (demo)",
      department: "Water (demo)",
      grant: "Grant A (demo)",
      status: "Ongoing",
      inspectionPending: false,
      attention: false,
      progress: 68,
      updated: "Yesterday",
    },
    {
      id: "DEMO-004",
      name: "Demo habitation access",
      mandal: "Mandal 04 (demo)",
      department: "Roads (demo)",
      grant: "Grant C (demo)",
      status: "Completed",
      inspectionPending: false,
      attention: false,
      progress: 100,
      updated: "2 days ago",
    },
    {
      id: "DEMO-005",
      name: "Demo community building",
      mandal: "Mandal 05 (demo)",
      department: "Buildings (demo)",
      grant: "Grant B (demo)",
      status: "Delayed",
      inspectionPending: true,
      attention: true,
      progress: 55,
      updated: "3 days ago",
    },
    {
      id: "DEMO-006",
      name: "Demo drainage work",
      mandal: "Mandal 06 (demo)",
      department: "Roads (demo)",
      grant: "Grant A (demo)",
      status: "Ongoing",
      inspectionPending: false,
      attention: false,
      progress: 76,
      updated: "3 days ago",
    },
    {
      id: "DEMO-007",
      name: "Demo clinic repair",
      mandal: "Mandal 07 (demo)",
      department: "Health (demo)",
      grant: "Grant C (demo)",
      status: "Completed",
      inspectionPending: true,
      attention: false,
      progress: 100,
      updated: "4 days ago",
    },
    {
      id: "DEMO-008",
      name: "Demo bridge maintenance",
      mandal: "Mandal 08 (demo)",
      department: "Roads (demo)",
      grant: "Grant B (demo)",
      status: "Ongoing",
      inspectionPending: false,
      attention: true,
      progress: 33,
      updated: "4 days ago",
    },
    {
      id: "DEMO-009",
      name: "Demo water access",
      mandal: "Mandal 09 (demo)",
      department: "Water (demo)",
      grant: "Grant A (demo)",
      status: "Delayed",
      inspectionPending: true,
      attention: false,
      progress: 19,
      updated: "5 days ago",
    },
    {
      id: "DEMO-010",
      name: "Demo school access path",
      mandal: "Mandal 10 (demo)",
      department: "Education (demo)",
      grant: "Grant C (demo)",
      status: "Ongoing",
      inspectionPending: false,
      attention: false,
      progress: 84,
      updated: "5 days ago",
    },
    {
      id: "DEMO-011",
      name: "Demo public building",
      mandal: "Mandal 11 (demo)",
      department: "Buildings (demo)",
      grant: "Grant B (demo)",
      status: "Completed",
      inspectionPending: false,
      attention: false,
      progress: 100,
      updated: "6 days ago",
    },
    {
      id: "DEMO-012",
      name: "Demo connecting road",
      mandal: "Mandal 01 (demo)",
      department: "Roads (demo)",
      grant: "Grant A (demo)",
      status: "Delayed",
      inspectionPending: true,
      attention: true,
      progress: 61,
      updated: "6 days ago",
    },
  ],
  activities: [
    {
      id: "ACT-001",
      label: "Inspection submitted",
      location: "Mandal 02 (demo)",
      time: "18 minutes ago",
      tone: "blue",
    },
    {
      id: "ACT-002",
      label: "Work status updated",
      location: "Mandal 04 (demo)",
      time: "1 hour ago",
      tone: "green",
    },
    {
      id: "ACT-003",
      label: "Review requested",
      location: "Mandal 05 (demo)",
      time: "3 hours ago",
      tone: "amber",
    },
    {
      id: "ACT-004",
      label: "Inspection pending",
      location: "Mandal 09 (demo)",
      time: "Yesterday",
      tone: "amber",
    },
  ],
};

export const demoMandals = Array.from(
  { length: 11 },
  (_, index) => `Mandal ${String(index + 1).padStart(2, "0")} (demo)`,
);

export function getDashboardData(): Promise<DemoDashboardData> {
  return new Promise((resolve) => {
    window.setTimeout(() => resolve(demoDashboardData), 180);
  });
}
