export type NotificationKind =
  | "assignment"
  | "inspectionReminder"
  | "reviewRequest"
  | "approvalUpdate"
  | "delayedWork"
  | "system";

export interface NotificationRecord {
  id: string;
  kind: NotificationKind;
  titleKey: `notifications.${NotificationKind}`;
  bodyKey: `notifications.body.${"assignment" | "inspection" | "review" | "approval" | "delay" | "system"}`;
  read: boolean;
}

export type NotificationFilter = "all" | "unread" | "read";

export const demoNotificationHistory: NotificationRecord[] = [
  {
    id: "demo-notice-001",
    kind: "assignment",
    titleKey: "notifications.assignment",
    bodyKey: "notifications.body.assignment",
    read: false,
  },
  {
    id: "demo-notice-002",
    kind: "inspectionReminder",
    titleKey: "notifications.inspectionReminder",
    bodyKey: "notifications.body.inspection",
    read: false,
  },
  {
    id: "demo-notice-003",
    kind: "reviewRequest",
    titleKey: "notifications.reviewRequest",
    bodyKey: "notifications.body.review",
    read: true,
  },
  {
    id: "demo-notice-004",
    kind: "approvalUpdate",
    titleKey: "notifications.approvalUpdate",
    bodyKey: "notifications.body.approval",
    read: true,
  },
  {
    id: "demo-notice-005",
    kind: "delayedWork",
    titleKey: "notifications.delayedWork",
    bodyKey: "notifications.body.delay",
    read: false,
  },
  {
    id: "demo-notice-006",
    kind: "system",
    titleKey: "notifications.system",
    bodyKey: "notifications.body.system",
    read: true,
  },
];

export function filterNotificationHistory(
  notifications: readonly NotificationRecord[],
  filter: NotificationFilter,
): NotificationRecord[] {
  if (filter === "all") return [...notifications];
  return notifications.filter((notification) => notification.read === (filter === "read"));
}

export function setNotificationReadState(
  notifications: readonly NotificationRecord[],
  id: string,
  read: boolean,
): NotificationRecord[] {
  return notifications.map((notification) =>
    notification.id === id ? { ...notification, read } : notification,
  );
}

export function markAllNotificationsRead(
  notifications: readonly NotificationRecord[],
): NotificationRecord[] {
  return notifications.map((notification) => ({ ...notification, read: true }));
}
