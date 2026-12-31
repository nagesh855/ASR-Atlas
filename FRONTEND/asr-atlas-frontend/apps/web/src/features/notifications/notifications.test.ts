import { describe, expect, it } from "vitest";
import {
  demoNotificationHistory,
  filterNotificationHistory,
  markAllNotificationsRead,
  setNotificationReadState,
} from "./notifications";

describe("notification history state", () => {
  it("filters read and unread records and changes a record's state", () => {
    const unread = filterNotificationHistory(demoNotificationHistory, "unread");
    expect(unread.length).toBeGreaterThan(0);
    expect(unread.every((item) => !item.read)).toBe(true);

    const firstUnread = unread[0];
    if (!firstUnread) throw new Error("The demo notification history should include unread items.");
    const updated = setNotificationReadState(demoNotificationHistory, firstUnread.id, true);
    expect(updated.find((item) => item.id === firstUnread.id)?.read).toBe(true);
    expect(demoNotificationHistory.find((item) => item.id === firstUnread.id)?.read).toBe(false);
  });

  it("marks the complete notification history as read", () => {
    expect(markAllNotificationsRead(demoNotificationHistory).every((item) => item.read)).toBe(true);
  });
});
