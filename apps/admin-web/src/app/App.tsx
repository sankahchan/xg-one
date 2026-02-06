import { Suspense, useEffect, useMemo } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { useTranslation } from "react-i18next";

import { navAccessRequirements } from "@/app/access";
import { AppShell } from "@/components/AppShell";
import { LoginCard } from "@/components/LoginCard";
import {
  DashboardPageLazy,
  InboundsPageLazy,
  NodesPageLazy,
  SettingsPageLazy,
  SubscriptionsPageLazy,
  UsersPageLazy,
  prefetchAllRoutes,
} from "@/app/routeLoaders";
import { useSession } from "@/hooks/useSession";
import { useTheme } from "@/hooks/useTheme";

export default function App() {
  const { t } = useTranslation();
  const { theme, setTheme } = useTheme();
  const session = useSession();
  const hasAnyPermission = session.hasAnyPermission;
  const allowedNavPaths = useMemo(() => {
    const paths = new Set<string>(["/", "/settings"]);
    Object.entries(navAccessRequirements).forEach(([path, permissions]) => {
      if (hasAnyPermission(permissions)) {
        paths.add(path);
      }
    });
    return [...paths];
  }, [hasAnyPermission]);

  useEffect(() => {
    if (!session.token || session.accessLoading) return;

    const idleGlobal = globalThis as typeof globalThis & {
      requestIdleCallback?: (cb: () => void, options?: { timeout?: number }) => number;
      cancelIdleCallback?: (id: number) => void;
    };

    if (typeof idleGlobal.requestIdleCallback === "function" && typeof idleGlobal.cancelIdleCallback === "function") {
      const callbackId = idleGlobal.requestIdleCallback(() => prefetchAllRoutes(), { timeout: 1500 });
      return () => idleGlobal.cancelIdleCallback?.(callbackId);
    }

    const timeoutId = setTimeout(() => prefetchAllRoutes(), 150);
    return () => clearTimeout(timeoutId);
  }, [session.accessLoading, session.token]);

  if (!session.token) {
    return (
      <LoginCard
        onLogin={session.login}
        loading={session.loading}
        error={session.error}
        onPreview={session.enterPreviewMode}
      />
    );
  }

  if (session.accessLoading) {
    return <p className="route-loading">{t("app.loadingAccess")}</p>;
  }

  return (
    <AppShell
      allowedPaths={allowedNavPaths}
      toolbar={
        <div className="toolbar-row">
          <p className="toolbar-title">{t("app.toolbar.secureOps")}</p>
          <div className="action-row">
            <button className="toolbar-chip" onClick={() => setTheme(theme === "light" ? "dark" : "light")}>
              {t("app.toolbar.themeMode", { mode: t(`theme.${theme}`) })}
            </button>
            <button className="toolbar-chip" onClick={session.logout}>{t("app.toolbar.logout")}</button>
          </div>
        </div>
      }
    >
      <Suspense fallback={<p className="route-loading">{t("app.loadingPage")}</p>}>
        <Routes>
          <Route path="/" element={<DashboardPageLazy />} />
          <Route
            path="/users"
            element={
              session.hasAnyPermission(["users:read"]) ? (
                <UsersPageLazy token={session.token} />
              ) : (
                <Navigate to="/" replace />
              )
            }
          />
          <Route
            path="/nodes"
            element={
              session.hasAnyPermission(["nodes:read"]) ? (
                <NodesPageLazy token={session.token} />
              ) : (
                <Navigate to="/" replace />
              )
            }
          />
          <Route
            path="/inbounds"
            element={
              session.hasAnyPermission(["inbounds:read"]) ? (
                <InboundsPageLazy token={session.token} hasPermission={session.hasPermission} />
              ) : (
                <Navigate to="/" replace />
              )
            }
          />
          <Route
            path="/subscriptions"
            element={
              session.hasAnyPermission(["subscriptions:read"]) ? (
                <SubscriptionsPageLazy token={session.token} hasPermission={session.hasPermission} />
              ) : (
                <Navigate to="/" replace />
              )
            }
          />
          <Route
            path="/settings"
            element={
              <SettingsPageLazy
                token={session.token}
                theme={theme}
                onThemeChange={setTheme}
                hasPermission={session.hasPermission}
              />
            }
          />
          <Route path="*" element={<DashboardPageLazy />} />
        </Routes>
      </Suspense>
    </AppShell>
  );
}
