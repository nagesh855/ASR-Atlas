import { useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { Button, EmptyState } from "@asr-atlas/shared-ui";
import { useToast } from "@asr-atlas/shared-ui";
import {
  demoNotificationHistory,
  filterNotificationHistory,
  markAllNotificationsRead,
  setNotificationReadState,
  type NotificationFilter,
  type NotificationRecord,
} from "./notifications";
import "./notifications.css";

export function NotificationsPage() {
  const { t } = useTranslation();
  const notify = useToast();
  const [notifications, setNotifications] = useState<NotificationRecord[]>(() =>
    demoNotificationHistory.map((notification) => ({ ...notification })),
  );
  const [filter, setFilter] = useState<NotificationFilter>("all");
  const visibleNotifications = useMemo(
    () => filterNotificationHistory(notifications, filter),
    [notifications, filter],
  );
  const unreadCount = notifications.filter((notification) => !notification.read).length;

  function toggleReadState(notification: NotificationRecord) {
    const nextReadState = !notification.read;
    setNotifications((current) =>
      setNotificationReadState(current, notification.id, nextReadState),
    );
    notify(t(nextReadState ? "notifications.markedRead" : "notifications.markedUnread"), "success");
  }

  function markAllRead() {
    setNotifications((current) => markAllNotificationsRead(current));
    notify(t("notifications.markedAllRead"), "success");
  }

  return (
    <section className="notification-page" aria-labelledby="notifications-title">
      <header className="ds-page-heading">
        <div>
          <p className="ds-eyebrow">{t("notifications.history")}</p>
          <h1 id="notifications-title">{t("notifications.title")}</h1>
          <p>{t("notifications.subtitle")}</p>
        </div>
        <Button
          type="button"
          variant="secondary"
          onClick={markAllRead}
          disabled={unreadCount === 0}
        >
          {t("notifications.markAllRead")}
        </Button>
      </header>

      <div className="notification-demo-notice" role="note">
        {t("notifications.demoNotice")}
      </div>
      <div className="notification-live-note" role="status">
        {t("notifications.liveUnavailable")}
      </div>

      <div className="notification-filters" aria-label={t("common.filter")}>
        {(["all", "unread", "read"] as const).map((item) => (
          <button
            aria-pressed={filter === item}
            className={`notification-filter ${filter === item ? "is-selected" : ""}`}
            key={item}
            onClick={() => setFilter(item)}
            type="button"
          >
            {t(`notifications.${item}`)}
            {item === "unread" ? ` (${unreadCount})` : ""}
          </button>
        ))}
      </div>

      <section className="ds-card notification-list" aria-label={t("notifications.history")}>
        {visibleNotifications.length === 0 ? (
          <EmptyState title={t("notifications.empty")} description={t("common.noData")} />
        ) : (
          visibleNotifications.map((notification) => (
            <article
              className={`notification-item ${notification.read ? "is-read" : "is-unread"}`}
              key={notification.id}
            >
              <div className="notification-item__content">
                <div className="notification-item__heading">
                  <h2>{t(notification.titleKey)}</h2>
                  {!notification.read ? (
                    <span className="notification-unread-badge">{t("notifications.unread")}</span>
                  ) : null}
                </div>
                <p>{t(notification.bodyKey)}</p>
                <span className="notification-item__kind">
                  {t(`notifications.${notification.kind}`)}
                </span>
                <time>{t("notifications.justNow")}</time>
              </div>
              <Button type="button" variant="ghost" onClick={() => toggleReadState(notification)}>
                {t(notification.read ? "notifications.markUnread" : "notifications.markRead")}
              </Button>
            </article>
          ))
        )}
      </section>
    </section>
  );
}
