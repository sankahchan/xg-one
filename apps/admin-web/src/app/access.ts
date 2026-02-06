export const allPermissionKeys = [
  "users:read",
  "users:write",
  "nodes:read",
  "nodes:write",
  "nodes:sync",
  "nodes:trust:rotate",
  "inbounds:read",
  "inbounds:write",
  "inbounds:apply",
  "profiles:read",
  "profiles:write",
  "subscriptions:read",
  "subscriptions:write",
  "imports:preview",
  "imports:apply",
  "usage:read",
  "audit:read",
  "backup:read",
  "backup:write",
  "rbac:read",
  "rbac:write",
] as const;

export type PermissionKey = (typeof allPermissionKeys)[number];

export const navAccessRequirements: Record<string, PermissionKey[]> = {
  "/users": ["users:read"],
  "/nodes": ["nodes:read"],
  "/inbounds": ["inbounds:read"],
  "/subscriptions": ["subscriptions:read"],
};
