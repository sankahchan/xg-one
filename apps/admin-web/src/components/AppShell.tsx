import { Bell, Gauge, Network, RadioTower, Settings, ShieldCheck, Users } from "lucide-react";
import { NavLink } from "react-router-dom";
import { useTranslation } from "react-i18next";
import type { ReactNode } from "react";
import { prefetchRoute } from "@/app/routeLoaders";

const navItems = [
  { path: "/", key: "dashboard", icon: Gauge },
  { path: "/users", key: "users", icon: Users },
  { path: "/nodes", key: "nodes", icon: Network },
  { path: "/inbounds", key: "inbounds", icon: RadioTower },
  { path: "/subscriptions", key: "subscriptions", icon: ShieldCheck },
  { path: "/settings", key: "settings", icon: Settings },
];

export function AppShell({
  children,
  toolbar,
  allowedPaths,
}: {
  children: ReactNode;
  toolbar?: ReactNode;
  allowedPaths?: string[];
}) {
  const { t } = useTranslation();
  const visibleNavItems = navItems.filter((item) => !allowedPaths || allowedPaths.includes(item.path));

  return (
    <div className="shell">
      <aside className="shell__sidebar">
        <div className="brand">
          <div className="brand__mark">XG</div>
          <div>
            <h1>{t("brand")}</h1>
            <p>{t("tagline")}</p>
          </div>
        </div>
        <nav>
          {visibleNavItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.path}
                to={item.path}
                className={({ isActive }) => `nav-link ${isActive ? "is-active" : ""}`}
                end={item.path === "/"}
                onMouseEnter={() => prefetchRoute(item.path)}
                onFocus={() => prefetchRoute(item.path)}
                onTouchStart={() => prefetchRoute(item.path)}
              >
                <Icon size={18} />
                <span>{t(`nav.${item.key}`)}</span>
              </NavLink>
            );
          })}
        </nav>
        <div className="sidebar-alert">
          <Bell size={14} />
          <span>{t("app.shell.secureChannelActive")}</span>
        </div>
      </aside>

      <main className="shell__content">
        <header className="shell__toolbar">{toolbar}</header>
        <section className="shell__panel">{children}</section>
      </main>

      <nav className="shell__mobile-nav">
        {visibleNavItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.path}
              to={item.path}
              className={({ isActive }) => `mobile-nav-link ${isActive ? "active" : ""}`}
              end={item.path === "/"}
              onMouseEnter={() => prefetchRoute(item.path)}
              onFocus={() => prefetchRoute(item.path)}
              onTouchStart={() => prefetchRoute(item.path)}
            >
              <Icon size={18} />
              <span>{t(`nav.${item.key}`)}</span>
            </NavLink>
          );
        })}
      </nav>
    </div>
  );
}
