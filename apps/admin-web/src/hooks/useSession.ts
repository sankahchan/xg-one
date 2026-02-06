import { useCallback, useEffect, useMemo, useState } from "react";
import type { CurrentAdmin } from "@xg-one/api-client";

import { allPermissionKeys, type PermissionKey } from "@/app/access";
import { useClient } from "./useClient";

const previewAdmin: CurrentAdmin = {
  id: "preview-admin",
  username: "preview-admin",
  is_active: true,
  roles: ["owner"],
  permissions: [...allPermissionKeys],
};

export function useSession() {
  const [token, setToken] = useState<string | undefined>(() => localStorage.getItem("xg-token") || undefined);
  const [refreshToken, setRefreshToken] = useState<string | undefined>(
    () => localStorage.getItem("xg-refresh-token") || undefined,
  );
  const [admin, setAdmin] = useState<CurrentAdmin | null>(null);
  const [loading, setLoading] = useState(false);
  const [accessLoading, setAccessLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const client = useClient(token);

  useEffect(() => {
    if (token) {
      localStorage.setItem("xg-token", token);
    } else {
      localStorage.removeItem("xg-token");
    }
  }, [token]);

  useEffect(() => {
    if (refreshToken) {
      localStorage.setItem("xg-refresh-token", refreshToken);
    } else {
      localStorage.removeItem("xg-refresh-token");
    }
  }, [refreshToken]);

  useEffect(() => {
    let active = true;

    if (!token) {
      setAdmin(null);
      setAccessLoading(false);
      return () => {
        active = false;
      };
    }

    if (token === "preview-token") {
      setAdmin(previewAdmin);
      setAccessLoading(false);
      return () => {
        active = false;
      };
    }

    setAccessLoading(true);
    client
      .getCurrentAdmin()
      .then((profile) => {
        if (active) {
          setAdmin(profile);
          setError(null);
        }
      })
      .catch(async (err) => {
        const message = err instanceof Error ? err.message : "Session expired";
        const shouldTryRefresh =
          !!refreshToken &&
          /token|not authenticated|credentials/i.test(message);

        if (!active) {
          return;
        }

        if (!shouldTryRefresh) {
          setAdmin(null);
          setToken(undefined);
          setRefreshToken(undefined);
          setError(message);
          return;
        }

        try {
          const refreshed = await client.refresh(refreshToken);
          if (!active) return;
          client.setToken(refreshed.access_token);
          setToken(refreshed.access_token);
          setRefreshToken(refreshed.refresh_token);
          const profile = await client.getCurrentAdmin();
          if (!active) return;
          setAdmin(profile);
          setError(null);
        } catch (refreshError) {
          if (!active) return;
          setAdmin(null);
          setToken(undefined);
          setRefreshToken(undefined);
          setError(refreshError instanceof Error ? refreshError.message : "Session expired");
        }
      })
      .finally(() => {
        if (active) {
          setAccessLoading(false);
        }
      });

    return () => {
      active = false;
    };
  }, [client, token, refreshToken]);

  async function login(username: string, password: string) {
    setLoading(true);
    setError(null);
    try {
      const auth = await client.login(username, password);
      setToken(auth.access_token);
      setRefreshToken(auth.refresh_token);
      setAdmin(null);
      return true;
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to login");
      return false;
    } finally {
      setLoading(false);
    }
  }

  function logout() {
    if (refreshToken && token && token !== "preview-token") {
      void client.logout(refreshToken).catch(() => undefined);
    }
    setToken(undefined);
    setRefreshToken(undefined);
    setAdmin(null);
  }

  function enterPreviewMode() {
    setToken("preview-token");
    setRefreshToken(undefined);
    setAdmin(previewAdmin);
    setError(null);
  }

  const permissionSet = useMemo(() => new Set(admin?.permissions ?? []), [admin]);

  const hasPermission = useCallback(
    (permission: PermissionKey) => permissionSet.has(permission),
    [permissionSet],
  );

  const hasAnyPermission = useCallback(
    (permissions: PermissionKey[]) => permissions.some((permission) => permissionSet.has(permission)),
    [permissionSet],
  );

  return {
    token,
    admin,
    login,
    logout,
    loading,
    accessLoading,
    error,
    enterPreviewMode,
    hasPermission,
    hasAnyPermission,
  };
}
