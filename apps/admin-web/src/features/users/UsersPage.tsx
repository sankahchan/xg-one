import { useMemo, useState } from "react";
import { Chip, SectionTitle } from "@xg-one/ui-kit";
import { useTranslation } from "react-i18next";

import { mockUsers } from "@/app/mock";
import { useAsyncData } from "@/hooks/useAsyncData";
import { useClient } from "@/hooks/useClient";
import { useDebouncedValue } from "@/hooks/useDebouncedValue";

function bytesToGb(value: number) {
  return `${(value / 1_000_000_000).toFixed(1)} GB`;
}

export function UsersPage({ token }: { token: string }) {
  const { t } = useTranslation();
  const client = useClient(token);
  const [search, setSearch] = useState("");
  const debouncedSearch = useDebouncedValue(search, 220);

  const { data, loading, error } = useAsyncData(
    async () => {
      const response = await client.listUsers(debouncedSearch);
      return response.items;
    },
    [token, debouncedSearch],
    mockUsers,
  );

  const rows = useMemo(
    () =>
      data.filter((row) => row.username.toLowerCase().includes(debouncedSearch.toLowerCase())),
    [data, debouncedSearch],
  );

  return (
    <div className="page-enter">
      <SectionTitle
        title={t("users.title")}
        subtitle={t("users.subtitle")}
        right={
          <input
            className="xg-input"
            placeholder={t("users.searchPlaceholder")}
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />
        }
      />

      <div className="xg-table-wrap">
        {loading ? <p>{t("users.loading")}</p> : null}
        {error ? <p className="error-text">{t("users.previewNotice")}</p> : null}
        <table className="xg-table">
          <thead>
            <tr>
              <th>{t("users.columns.username")}</th>
              <th>{t("users.columns.status")}</th>
              <th>{t("users.columns.quota")}</th>
              <th>{t("users.columns.used")}</th>
              <th>{t("users.columns.tags")}</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((user, index) => (
              <tr key={user.id} style={{ animationDelay: `${index * 40}ms` }} className="stagger-row">
                <td>{user.username}</td>
                <td>
                  <Chip
                    label={user.status}
                    tone={user.status === "active" ? "ok" : user.status === "suspended" ? "warn" : "bad"}
                  />
                </td>
                <td>{bytesToGb(user.quota_bytes)}</td>
                <td>{bytesToGb(user.used_bytes)}</td>
                <td>
                  <div className="chip-row">
                    {user.tags.map((tag) => (
                      <Chip key={tag} label={tag} />
                    ))}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
