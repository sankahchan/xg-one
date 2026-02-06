import { lazy } from "react";

type Loader = () => Promise<unknown>;

const importDashboard = () => import("@/features/dashboard/DashboardPage");
const importUsers = () => import("@/features/users/UsersPage");
const importNodes = () => import("@/features/nodes/NodesPage");
const importInbounds = () => import("@/features/inbounds/InboundsPage");
const importSubscriptions = () => import("@/features/subscriptions/SubscriptionsPage");
const importSettings = () => import("@/features/settings/SettingsPage");

const routePrefetchLoaders: Record<string, Loader> = {
  "/": importDashboard,
  "/users": importUsers,
  "/nodes": importNodes,
  "/inbounds": importInbounds,
  "/subscriptions": importSubscriptions,
  "/settings": importSettings,
};

export const DashboardPageLazy = lazy(() =>
  importDashboard().then((module) => ({ default: module.DashboardPage })),
);

export const UsersPageLazy = lazy(() =>
  importUsers().then((module) => ({ default: module.UsersPage })),
);

export const NodesPageLazy = lazy(() =>
  importNodes().then((module) => ({ default: module.NodesPage })),
);

export const InboundsPageLazy = lazy(() =>
  importInbounds().then((module) => ({ default: module.InboundsPage })),
);

export const SubscriptionsPageLazy = lazy(() =>
  importSubscriptions().then((module) => ({ default: module.SubscriptionsPage })),
);

export const SettingsPageLazy = lazy(() =>
  importSettings().then((module) => ({ default: module.SettingsPage })),
);

export function prefetchRoute(path: string) {
  const loader = routePrefetchLoaders[path];
  if (!loader) return;
  void loader();
}

export function prefetchAllRoutes() {
  Object.values(routePrefetchLoaders).forEach((loader) => {
    void loader();
  });
}
