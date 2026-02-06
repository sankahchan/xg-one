import { useMemo } from "react";

import { XGOneClient } from "@xg-one/api-client";

export function useClient(token?: string) {
  return useMemo(() => {
    const baseUrl = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1";
    const client = new XGOneClient(baseUrl, token);
    return client;
  }, [token]);
}
