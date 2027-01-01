import { lazy, Suspense, useEffect, useRef, useState, type ReactNode } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { useTranslation } from "react-i18next";
import {
  BrowserRouter,
  Link,
  Navigate,
  Outlet,
  Route,
  Routes,
  useLocation,
  useNavigate,
} from "react-router-dom";
import type { Permission } from "@asr-atlas/shared-types";
import {
  auditService,
  contractorsService,
  dashboardService,
  financeService,
  gramPanchayatsService,
  habitationsService,
  infrastructureService,
  mandalsService,
  officersService,
  reportsService,
  notificationsService,
  userManagementService,
  type UnconfiguredService,
} from "@asr-atlas/api-client";
import { isSupportedLanguage, languageNames, supportedLanguages } from "@asr-atlas/i18n";
import {
  Breadcrumb,
  Button,
  DropdownMenu,
  EmptyState,
  FormField,
  Input,
  Sidebar,
  ToastProvider,
  TopNavigation,
  useToast,
} from "@asr-atlas/shared-ui";
import { demoDataEnabled } from "./api/runtime";
import { gisService } from "./api/gis";
import { inspectionApiService } from "./api/inspections";
import { reviewApiService } from "./api/reviews";
import { workApiService } from "./api/works";
import { atlasI18nRuntime } from "./i18n";
import { AuthProvider, useAuth } from "./auth/AuthContext";
import {
  forgotPasswordSchema,
  loginSchema,
  type ForgotPasswordValues,
  type LoginValues,
} from "./auth/schemas";
import { resourceConfig } from "./features/management/resourceConfig";
import type { ResourceId } from "./features/management/mockManagementApi";

const AtlasPage = lazy(() =>
  import("./features/atlas/AtlasPage").then((module) => ({ default: module.AtlasPage })),
);
const DashboardHome = lazy(() =>
  import("./features/dashboard/DashboardHome").then((module) => ({
    default: module.DashboardHome,
  })),
);
const ManagementPage = lazy(() =>
  import("./features/management/ManagementPages").then((module) => ({
    default: module.ManagementPage,
  })),
);
const WorkDetailPage = lazy(() =>
  import("./features/management/ManagementPages").then((module) => ({
    default: module.WorkDetailPage,
  })),
);
const ApprovalQueuePage = lazy(() =>
  import("./features/management/ManagementPages").then((module) => ({
    default: module.ApprovalQueuePage,
  })),
);
const InspectionsPage = lazy(() =>
  import("./features/management/ManagementPages").then((module) => ({
    default: module.InspectionsPage,
  })),
);
const NotificationsPage = lazy(() =>
  import("./features/notifications/NotificationsPage").then((module) => ({
    default: module.NotificationsPage,
  })),
);
const ReportsPage = lazy(() =>
  import("./features/reports/ReportsPage").then((module) => ({ default: module.ReportsPage })),
);

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { retry: 1, refetchOnWindowFocus: false },
  },
});

function Icon({ children }: { children: ReactNode }) {
  return (
    <svg aria-hidden="true" viewBox="0 0 24 24" fill="none">
      {children}
    </svg>
  );
}

const navigationIconPaths: Record<string, string> = {
  "/dashboard": "M3 3h8v8H3zM13 3h8v5h-8zM13 10h8v11h-8zM3 13h8v8H3z",
  "/atlas": "M3 6 9 3l6 3 6-3v15l-6 3-6-3-6 3zM9 3v15m6-12v15",
  "/mandals": "M3 21h18M5 21V7l7-4 7 4v14M9 21v-6h6v6M8 9h.01M16 9h.01",
  "/gram-panchayats":
    "M12 21s7-5.1 7-11a7 7 0 1 0-14 0c0 5.9 7 11 7 11Z M12 10a2 2 0 1 0 0-4 2 2 0 0 0 0 4Z",
  "/habitations": "M3 10.5 12 3l9 7.5M5 9v12h14V9M9 21v-7h6v7",
  "/roads": "M7 3 4 21m13-18 3 18M12 5v3m0 4v3m0 4v2",
  "/buildings": "M4 21V5l8-2v18m0-12h8v12M7 7h2m-2 4h2m-2 4h2m7-1h2m-2 4h2M2 21h20",
  "/works": "M4 7h16v14H4zM8 7V4h8v3M8 12h8m-8 4h5",
  "/contractors":
    "M16 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2m6-10a4 4 0 1 0 0-8 4 4 0 0 0 0 8Zm6-7a4 4 0 0 1 0 7m2 4h1a4 4 0 0 1 4 4v2",
  "/officers": "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8Zm-8 9a8 8 0 0 1 16 0m-3-11 2 2 4-4",
  "/grants": "M12 2v20m5-16H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6",
  "/finance": "M3 3v18h18M7 14l4-4 4 3 6-7",
  "/inspections": "M9 11l3 3L22 4M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11",
  "/review": "M9 12l2 2 4-4m5 2a8 8 0 1 1-16 0 8 8 0 0 1 16 0Z",
  "/reports": "M4 19V5m0 14h17M8 15l3-4 3 2 5-6",
  "/notifications": "M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9m-8 12h4",
  "/users":
    "M16 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2m6-10a4 4 0 1 0 0-8 4 4 0 0 0 0 8Zm9-5v6m3-3h-6",
  "/audit": "M12 8v4l3 2m6-2a9 9 0 1 1-18 0 9 9 0 0 1 18 0Z",
  "/settings":
    "M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8Zm0-6v3m0 14v3m10-10h-3M5 12H2m17.1-7.1L17 7m-10 10-2.1 2.1m14.2 0L17 17M7 7 4.9 4.9",
};

function GlobalSearch({ items }: { items: Array<{ label: string; href: string }> }) {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(false);
  const results = items
    .filter((item) => item.label.toLocaleLowerCase().includes(query.trim().toLocaleLowerCase()))
    .slice(0, 6);

  function goTo(href: string) {
    navigate(href);
    setQuery("");
    setOpen(false);
  }

  return (
    <div
      className="ds-global-search"
      onBlur={(event) => {
        if (!event.currentTarget.contains(event.relatedTarget as Node | null)) setOpen(false);
      }}
    >
      <svg aria-hidden="true" viewBox="0 0 24 24" fill="none">
        <circle cx="10.8" cy="10.8" r="6.8" stroke="currentColor" strokeWidth="1.8" />
        <path d="m16 16 5 5" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
      </svg>
      <input
        type="search"
        aria-label={t("header.search")}
        aria-controls="global-search-results"
        aria-expanded={open && query.trim().length > 0}
        placeholder={t("header.searchPlaceholder")}
        value={query}
        onChange={(event) => {
          setQuery(event.currentTarget.value);
          setOpen(true);
        }}
        onFocus={() => setOpen(true)}
        onKeyDown={(event) => {
          if (event.key === "Enter" && results[0]) {
            event.preventDefault();
            goTo(results[0].href);
          }
          if (event.key === "Escape") {
            setQuery("");
            setOpen(false);
          }
        }}
      />
      {open && query.trim() ? (
        <div id="global-search-results" className="ds-global-search__results">
          {results.length ? (
            results.map((item) => (
              <button key={item.href} type="button" onClick={() => goTo(item.href)}>
                {item.label}
              </button>
            ))
          ) : (
            <span className="ds-global-search__empty">{t("header.noResults")}</span>
          )}
        </div>
      ) : null}
    </div>
  );
}

function HeaderDateTime() {
  const { i18n, t } = useTranslation();
  const [now, setNow] = useState(() => new Date());

  useEffect(() => {
    const timer = window.setInterval(() => setNow(new Date()), 60_000);
    return () => window.clearInterval(timer);
  }, []);

  const language = i18n.resolvedLanguage ?? i18n.language;
  const locale = language === "te" ? "te-IN" : language === "hi" ? "hi-IN" : "en-IN";
  return (
    <time
      className="ds-header-datetime"
      dateTime={now.toISOString()}
      aria-label={t("header.dateTime")}
    >
      <span>{new Intl.DateTimeFormat(locale, { dateStyle: "medium" }).format(now)}</span>
      <span>
        {new Intl.DateTimeFormat(locale, { hour: "numeric", minute: "2-digit" }).format(now)}
      </span>
    </time>
  );
}

function LoginScreen() {
  const { t } = useTranslation();
  const notify = useToast();
  const { login, session, authError } = useAuth();
  const navigate = useNavigate();
  const [showPassword, setShowPassword] = useState(false);
  const [serverError, setServerError] = useState("");
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: { identifier: "", password: "", remember: false },
  });

  if (session) return <Navigate to="/dashboard" replace />;

  async function submit(values: LoginValues) {
    setServerError("");
    try {
      await login(values.identifier, values.password, values.remember);
      navigate("/dashboard", { replace: true });
    } catch (error) {
      setServerError(error instanceof Error ? error.message : t("common.error"));
    }
  }

  return (
    <main className="auth-shell">
      <section className="auth-brand" aria-label="ASR ATLAS">
        <div className="auth-brand__mark" aria-hidden="true">
          A
        </div>
        <div>
          <p>ITDA Paderu</p>
          <strong>ASR ATLAS</strong>
        </div>
      </section>
      <section className="auth-card" aria-labelledby="login-title">
        <div className="auth-language-control">
          <LanguageSelector onError={(message) => notify(message, "error")} />
        </div>
        <p className="auth-eyebrow">{t("auth.secureAccess")}</p>
        <h1 id="login-title">{t("auth.signInTitle")}</h1>
        <p className="auth-subtitle">{t("auth.subtitle")}</p>

        {serverError ? (
          <div className="auth-alert" role="alert">
            {serverError}
          </div>
        ) : null}
        {!serverError && authError ? (
          <div className="auth-alert" role="alert">
            {t(authError)}
          </div>
        ) : null}

        <form onSubmit={handleSubmit(submit)} noValidate>
          <FormField
            label={t("auth.identifier")}
            htmlFor="identifier"
            error={errors.identifier?.message ? t(errors.identifier.message) : undefined}
          >
            <Input
              id="identifier"
              autoComplete="username"
              placeholder={t("auth.identifierPlaceholder")}
              aria-invalid={Boolean(errors.identifier)}
              {...register("identifier")}
            />
          </FormField>

          <FormField
            label={t("auth.password")}
            htmlFor="password"
            error={errors.password?.message ? t(errors.password.message) : undefined}
          >
            <div className="auth-password">
              <Input
                id="password"
                type={showPassword ? "text" : "password"}
                autoComplete="current-password"
                placeholder={t("auth.passwordPlaceholder")}
                aria-invalid={Boolean(errors.password)}
                {...register("password")}
              />
              <button
                type="button"
                aria-label={t(showPassword ? "auth.hidePassword" : "auth.showPassword")}
                onClick={() => setShowPassword((value) => !value)}
              >
                {t(showPassword ? "auth.hidePassword" : "auth.showPassword")}
              </button>
            </div>
          </FormField>

          <div className="auth-options">
            <label>
              <input type="checkbox" {...register("remember")} />
              {t("auth.remember")}
            </label>
            <button
              type="button"
              className="auth-link"
              onClick={() => navigate("/forgot-password")}
            >
              {t("auth.forgotPassword")}
            </button>
          </div>

          <Button type="submit" className="auth-submit" disabled={isSubmitting}>
            {t(isSubmitting ? "auth.signingIn" : "auth.signIn")}
          </Button>
        </form>

        {demoDataEnabled ? (
          <p className="auth-mock-note">
            <strong>{t("common.mockOnly")}.</strong> {t("auth.mockNote")}
          </p>
        ) : (
          <p className="auth-mock-note">{t("auth.unavailable")}</p>
        )}
      </section>
    </main>
  );
}

function ForgotPasswordScreen() {
  const { t } = useTranslation();
  const notify = useToast();
  const [sent, setSent] = useState(false);
  const [serverError, setServerError] = useState("");
  const navigate = useNavigate();
  const { requestPasswordReset } = useAuth();
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<ForgotPasswordValues>({
    resolver: zodResolver(forgotPasswordSchema),
    defaultValues: { identifier: "" },
  });

  async function submit(values: ForgotPasswordValues) {
    setServerError("");
    try {
      await requestPasswordReset(values.identifier);
      setSent(true);
    } catch (error) {
      setServerError(error instanceof Error ? error.message : t("common.error"));
    }
  }

  return (
    <main className="auth-shell auth-shell--narrow">
      <section className="auth-card" aria-labelledby="forgot-title">
        <div className="auth-language-control">
          <LanguageSelector onError={(message) => notify(message, "error")} />
        </div>
        <p className="auth-eyebrow">{t("auth.accountRecovery")}</p>
        <h1 id="forgot-title">{t("auth.forgotTitle")}</h1>
        {sent ? (
          <>
            <div className="auth-alert auth-alert--success" role="status">
              {t("auth.recoverySent")}
            </div>
            <p className="auth-subtitle">
              {demoDataEnabled ? t("auth.mockRecovery") : t("auth.noRecovery")}
            </p>
          </>
        ) : (
          <>
            <p className="auth-subtitle">{t("auth.recoverySubtitle")}</p>
            {serverError ? (
              <div className="auth-alert" role="alert">
                {serverError}
              </div>
            ) : null}
            <form onSubmit={handleSubmit(submit)} noValidate>
              <FormField
                label={t("auth.identifier")}
                htmlFor="forgot-identifier"
                error={errors.identifier?.message ? t(errors.identifier.message) : undefined}
              >
                <Input
                  id="forgot-identifier"
                  autoComplete="username"
                  aria-invalid={Boolean(errors.identifier)}
                  {...register("identifier")}
                />
              </FormField>
              <Button type="submit" className="auth-submit" disabled={isSubmitting}>
                {t(isSubmitting ? "auth.submitting" : "auth.requestRecovery")}
              </Button>
            </form>
          </>
        )}
        <button type="button" className="auth-link auth-back" onClick={() => navigate("/login")}>
          {t("auth.backToSignIn")}
        </button>
      </section>
    </main>
  );
}

function ProtectedRoute({ permission }: { permission?: Permission }) {
  const { t } = useTranslation();
  const { session, loading, hasPermission } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <main className="auth-status">
        <div className="auth-spinner" aria-label={t("common.loading")} />
      </main>
    );
  }
  if (!session) return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  if (permission && !hasPermission(permission)) return <Navigate to="/unauthorized" replace />;
  return <Outlet />;
}

function StatusScreen({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action: ReactNode;
}) {
  const notify = useToast();
  return (
    <main className="auth-status">
      <div className="auth-status__language">
        <LanguageSelector onError={(message) => notify(message, "error")} />
      </div>
      <section className="auth-status__card">
        <div className="auth-status__icon" aria-hidden="true">
          !
        </div>
        <h1>{title}</h1>
        <p>{description}</p>
        {action}
      </section>
    </main>
  );
}

function UnauthorizedScreen() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  return (
    <StatusScreen
      title={t("auth.unauthorizedTitle")}
      description={t("auth.unauthorizedDescription")}
      action={<Button onClick={() => navigate("/dashboard")}>{t("auth.returnToDashboard")}</Button>}
    />
  );
}

function SessionExpiredScreen() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  return (
    <StatusScreen
      title={t("auth.sessionExpiredTitle")}
      description={t("auth.sessionExpiredDescription")}
      action={<Button onClick={() => navigate("/login")}>{t("auth.signInAgain")}</Button>}
    />
  );
}

const navItems: Array<{ label: string; href: string; permission?: Permission }> = [
  { label: "nav.overview", href: "/dashboard", permission: "dashboard:view" },
  { label: "nav.atlas", href: "/atlas", permission: "assets:view" },
  { label: "nav.mandals", href: "/mandals", permission: "locations:view" },
  {
    label: "nav.gramPanchayats",
    href: "/gram-panchayats",
    permission: "locations:view",
  },
  { label: "nav.habitations", href: "/habitations", permission: "locations:view" },
  { label: "nav.roads", href: "/roads", permission: "infrastructure:view" },
  { label: "nav.buildings", href: "/buildings", permission: "infrastructure:view" },
  { label: "nav.works", href: "/works", permission: "works:view" },
  { label: "nav.contractors", href: "/contractors", permission: "contractors:view" },
  { label: "nav.officers", href: "/officers", permission: "officers:view" },
  { label: "nav.grants", href: "/grants", permission: "grants:view" },
  { label: "nav.financials", href: "/finance", permission: "finance:view" },
  { label: "nav.inspections", href: "/inspections", permission: "inspections:view" },
  { label: "nav.review", href: "/review", permission: "reviews:view" },
  { label: "nav.reports", href: "/reports", permission: "reports:view" },
  { label: "nav.notifications", href: "/notifications" },
  { label: "nav.users", href: "/users", permission: "users:manage" },
  { label: "nav.audit", href: "/audit", permission: "audit:view" },
  { label: "nav.settings", href: "/settings" },
];

function LanguageSelector({ onError }: { onError?: (message: string) => void }) {
  const { t, i18n } = useTranslation();
  const currentLanguage = isSupportedLanguage(i18n.resolvedLanguage ?? i18n.language)
    ? (i18n.resolvedLanguage ?? i18n.language)
    : "en";

  function selectLanguage(value: string) {
    if (!isSupportedLanguage(value)) return;
    void atlasI18nRuntime
      .setLanguage(value)
      .catch(() => onError?.(t("settings.languageError")))
      .finally(() => {
        document.documentElement.lang = atlasI18nRuntime.i18n.resolvedLanguage ?? value;
      });
  }

  return (
    <label className="ds-language-select">
      <span className="sr-only">{t("language.label")}</span>
      <select
        aria-label={t("language.label")}
        value={currentLanguage}
        onChange={(event) => selectLanguage(event.currentTarget.value)}
      >
        {supportedLanguages.map((language) => (
          <option key={language} value={language}>
            {languageNames[language]}
          </option>
        ))}
      </select>
    </label>
  );
}

function DashboardLayout() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [theme, setTheme] = useState<"light" | "dark">("light");
  const menuButtonRef = useRef<HTMLButtonElement>(null);
  const { t, i18n } = useTranslation();
  const { session, logout, hasPermission } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const notify = useToast();

  useEffect(() => {
    document.documentElement.lang = i18n.resolvedLanguage ?? i18n.language;
  }, [i18n.language, i18n.resolvedLanguage]);

  function switchTheme() {
    const next = theme === "light" ? "dark" : "light";
    setTheme(next);
    document.documentElement.dataset.theme = next;
  }

  async function handleLogout() {
    await logout();
    navigate("/login", { replace: true });
  }

  function closeSidebar() {
    setSidebarOpen(false);
    menuButtonRef.current?.focus();
  }

  const visibleItems = navItems
    .filter((item) => !item.permission || hasPermission(item.permission))
    .map((item) => ({
      label: t(item.label),
      href: item.href,
      active:
        location.pathname === item.href ||
        (item.href === "/works" && location.pathname.startsWith("/works/")),
      icon: (
        <Icon>
          <path d={navigationIconPaths[item.href] ?? navigationIconPaths["/dashboard"]} />
        </Icon>
      ),
    }));
  const activeItem = visibleItems.find(
    (item) =>
      location.pathname === item.href ||
      (item.href === "/works" && location.pathname.startsWith("/works/")),
  );

  return (
    <div className={`ds-app ${sidebarCollapsed ? "is-sidebar-collapsed" : ""}`}>
      <Sidebar
        open={sidebarOpen}
        collapsed={sidebarCollapsed}
        items={visibleItems}
        onClose={closeSidebar}
      />
      <div className="ds-app__main">
        <TopNavigation
          title="ASR ATLAS"
          subtitle={t("common.officePaderu")}
          sidebarCollapsed={sidebarCollapsed}
          onCollapseToggle={() => setSidebarCollapsed((collapsed) => !collapsed)}
          menuExpanded={sidebarOpen}
          menuButtonRef={menuButtonRef}
          onMenuClick={() => setSidebarOpen(true)}
          actions={
            <>
              <GlobalSearch items={visibleItems} />
              <HeaderDateTime />
              <Link
                className="ds-notification-link"
                to="/notifications"
                aria-label={t("nav.notifications")}
                title={t("nav.notifications")}
              >
                <Icon>
                  <path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9m-8 12h4" />
                </Icon>
              </Link>
              <button
                type="button"
                className="ds-theme-toggle"
                aria-label={t("settings.themeToggle")}
                onClick={switchTheme}
              >
                {theme === "light" ? "☾" : "☀"}
              </button>
              <LanguageSelector onError={(message) => notify(message, "error")} />
              <DropdownMenu
                label={
                  <>
                    <span className="ds-user-avatar" aria-hidden="true">
                      {session?.user.displayName.slice(0, 2).toUpperCase()}
                    </span>
                    <span className="ds-user-name">{session?.user.displayName}</span>
                  </>
                }
              >
                <button
                  type="button"
                  className="ds-dropdown__item"
                  onClick={() => notify(t("profile.notAvailable"), "neutral")}
                >
                  {t("nav.profile")}
                </button>
                <button type="button" className="ds-dropdown__item" onClick={handleLogout}>
                  {t("nav.signOut")}
                </button>
              </DropdownMenu>
            </>
          }
        />
        <main className="ds-content">
          <Breadcrumb
            items={[
              { label: t("common.officePaderu"), href: "/dashboard" },
              { label: activeItem?.label ?? t("nav.overview") },
            ]}
          />
          <Outlet />
        </main>
      </div>
    </div>
  );
}

function DashboardPage() {
  const { t } = useTranslation();
  return demoDataEnabled ? (
    <DashboardHome />
  ) : (
    <ApiUnavailablePage title={t("nav.overview")} service={dashboardService} />
  );
}

function ApiUnavailablePage({ title, service }: { title: string; service: UnconfiguredService }) {
  const { t } = useTranslation();
  return (
    <>
      <div className="ds-page-heading">
        <div>
          <p className="ds-eyebrow">{t("common.apiUnavailable")}</p>
          <h1>{title}</h1>
        </div>
      </div>
      <section className="ds-card">
        <EmptyState
          title={t("api.moduleUnavailable", {
            module: t(`api.module.${service.moduleName}`),
          })}
          description={t("api.unavailableDescription")}
        />
      </section>
    </>
  );
}

function ContractBoundRoute({
  title,
  service,
  children,
}: {
  title: string;
  service:
    | UnconfiguredService
    | typeof gisService
    | typeof inspectionApiService
    | typeof reviewApiService
    | typeof workApiService;
  children: ReactNode;
}) {
  return demoDataEnabled || service.configured ? (
    <>{children}</>
  ) : (
    <ApiUnavailablePage title={title} service={service} />
  );
}

const serviceByResource: Record<
  ResourceId,
  | UnconfiguredService
  | typeof inspectionApiService
  | typeof reviewApiService
  | typeof workApiService
> = {
  mandals: mandalsService,
  "gram-panchayats": gramPanchayatsService,
  habitations: habitationsService,
  roads: infrastructureService,
  buildings: infrastructureService,
  works: workApiService,
  contractors: contractorsService,
  officers: officersService,
  grants: financeService,
  finance: financeService,
  reviews: reviewApiService,
};

function PermissionPage({
  title,
  permission,
  children,
}: {
  title: string;
  permission: Permission;
  children?: ReactNode;
}) {
  const { t } = useTranslation();
  const { hasPermission } = useAuth();
  if (!hasPermission(permission)) return <Navigate to="/unauthorized" replace />;
  if (children) return <>{children}</>;
  return (
    <>
      <div className="ds-page-heading">
        <div>
          <p className="ds-eyebrow">{t("common.apiUnavailable")}</p>
          <h1>{title}</h1>
        </div>
      </div>
      <section className="ds-card">
        <div style={{ padding: 24 }}>
          <p>{t("permission.description", { permission })}</p>
        </div>
      </section>
    </>
  );
}

function ResourceRoute({ resource }: { resource: ResourceId }) {
  const { t } = useTranslation();
  const { hasPermission } = useAuth();
  if (!hasPermission(resourceConfig[resource].permission)) {
    return <Navigate to="/unauthorized" replace />;
  }
  return (
    <ContractBoundRoute
      title={t(resourceConfig[resource].title)}
      service={serviceByResource[resource]}
    >
      <ManagementPage resource={resource} />
    </ContractBoundRoute>
  );
}

function SettingsPage() {
  const { t } = useTranslation();
  const { session } = useAuth();
  const notify = useToast();
  return (
    <section className="settings-page" aria-labelledby="settings-title">
      <div className="ds-page-heading">
        <div>
          <p className="ds-eyebrow">{t("nav.profile")}</p>
          <h1 id="settings-title">{t("settings.title")}</h1>
        </div>
      </div>
      <section className="ds-card settings-section">
        <h2>{t("settings.languageTitle")}</h2>
        <p>{t("settings.languageDescription")}</p>
        <LanguageSelector onError={(message) => notify(message, "error")} />
      </section>
      <section className="ds-card settings-section">
        <h2>{t("settings.profileTitle")}</h2>
        <p>{t("settings.profileDescription")}</p>
        {session ? (
          <dl className="settings-profile">
            <div>
              <dt>{t("auth.identifier")}</dt>
              <dd>{session.user.username}</dd>
            </div>
            <div>
              <dt>{t("nav.profile")}</dt>
              <dd>{session.user.displayName}</dd>
            </div>
          </dl>
        ) : null}
      </section>
    </section>
  );
}

export default function App() {
  const { t } = useTranslation();
  return (
    <ToastProvider>
      <QueryClientProvider client={queryClient}>
        <AuthProvider>
          <BrowserRouter>
            <Suspense
              fallback={
                <main className="auth-status" role="status" aria-live="polite">
                  <div className="auth-spinner" aria-hidden="true" />
                  <p>{t("common.loading")}</p>
                </main>
              }
            >
              <Routes>
                <Route path="/login" element={<LoginScreen />} />
                <Route path="/forgot-password" element={<ForgotPasswordScreen />} />
                <Route path="/unauthorized" element={<UnauthorizedScreen />} />
                <Route path="/session-expired" element={<SessionExpiredScreen />} />
                <Route element={<ProtectedRoute />}>
                  <Route element={<DashboardLayout />}>
                    <Route path="/" element={<Navigate to="/dashboard" replace />} />
                    <Route path="/dashboard" element={<DashboardPage />} />
                    <Route
                      path="/atlas"
                      element={
                        <PermissionPage title={t("nav.atlas")} permission="assets:view">
                          <ContractBoundRoute title={t("nav.atlas")} service={gisService}>
                            <AtlasPage />
                          </ContractBoundRoute>
                        </PermissionPage>
                      }
                    />
                    <Route path="/mandals" element={<ResourceRoute resource="mandals" />} />
                    <Route
                      path="/gram-panchayats"
                      element={<ResourceRoute resource="gram-panchayats" />}
                    />
                    <Route path="/habitations" element={<ResourceRoute resource="habitations" />} />
                    <Route path="/roads" element={<ResourceRoute resource="roads" />} />
                    <Route path="/buildings" element={<ResourceRoute resource="buildings" />} />
                    <Route path="/works" element={<ResourceRoute resource="works" />} />
                    <Route
                      path="/works/:workId"
                      element={
                        <PermissionPage title={t("management.workDetails")} permission="works:view">
                          <ContractBoundRoute
                            title={t("management.workDetails")}
                            service={workApiService}
                          >
                            <WorkDetailPage />
                          </ContractBoundRoute>
                        </PermissionPage>
                      }
                    />
                    <Route path="/contractors" element={<ResourceRoute resource="contractors" />} />
                    <Route path="/officers" element={<ResourceRoute resource="officers" />} />
                    <Route path="/grants" element={<ResourceRoute resource="grants" />} />
                    <Route path="/finance" element={<ResourceRoute resource="finance" />} />
                    <Route
                      path="/inspections"
                      element={
                        <PermissionPage title={t("nav.inspections")} permission="inspections:view">
                          <ContractBoundRoute
                            title={t("nav.inspections")}
                            service={inspectionApiService}
                          >
                            <InspectionsPage />
                          </ContractBoundRoute>
                        </PermissionPage>
                      }
                    />
                    <Route
                      path="/review"
                      element={
                        <PermissionPage title={t("nav.review")} permission="reviews:view">
                          <ContractBoundRoute title={t("nav.review")} service={reviewApiService}>
                            <ApprovalQueuePage />
                          </ContractBoundRoute>
                        </PermissionPage>
                      }
                    />
                    <Route
                      path="/reports"
                      element={
                        <PermissionPage title={t("reports.title")} permission="reports:view">
                          <ContractBoundRoute title={t("reports.title")} service={reportsService}>
                            <ReportsPage />
                          </ContractBoundRoute>
                        </PermissionPage>
                      }
                    />
                    <Route
                      path="/notifications"
                      element={
                        <ContractBoundRoute
                          title={t("notifications.title")}
                          service={notificationsService}
                        >
                          <NotificationsPage />
                        </ContractBoundRoute>
                      }
                    />
                    <Route path="/settings" element={<SettingsPage />} />
                    <Route
                      path="/users"
                      element={
                        <PermissionPage
                          title={t("api.module.user-management")}
                          permission="users:manage"
                        >
                          <ContractBoundRoute
                            title={t("api.module.user-management")}
                            service={userManagementService}
                          >
                            <PermissionPage
                              title={t("api.module.user-management")}
                              permission="users:manage"
                            />
                          </ContractBoundRoute>
                        </PermissionPage>
                      }
                    />
                    <Route
                      path="/audit"
                      element={
                        <PermissionPage title={t("nav.audit")} permission="audit:view">
                          <ContractBoundRoute title={t("nav.audit")} service={auditService}>
                            <PermissionPage title={t("nav.audit")} permission="audit:view" />
                          </ContractBoundRoute>
                        </PermissionPage>
                      }
                    />
                  </Route>
                </Route>
                <Route path="*" element={<Navigate to="/dashboard" replace />} />
              </Routes>
            </Suspense>
          </BrowserRouter>
        </AuthProvider>
      </QueryClientProvider>
    </ToastProvider>
  );
}
