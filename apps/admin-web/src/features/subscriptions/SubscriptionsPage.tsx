import { useEffect, useMemo, useState } from "react";
import { Button, Card, SectionTitle } from "@xg-one/ui-kit";
import { Copy, RefreshCw } from "lucide-react";
import { useTranslation } from "react-i18next";

import type { PermissionKey } from "@/app/access";
import type { SubscriptionRecord } from "@xg-one/api-client";
import { useAsyncData } from "@/hooks/useAsyncData";
import { useClient } from "@/hooks/useClient";

const formatOptions = ["v2rayn", "clash", "singbox"] as const;

type FormatFilter = "all" | (typeof formatOptions)[number];

function toLocalDate(value: string) {
  return new Date(value).toLocaleString();
}

export function SubscriptionsPage({
  token,
  hasPermission,
}: {
  token: string;
  hasPermission: (permission: PermissionKey) => boolean;
}) {
  const { t } = useTranslation();
  const client = useClient(token);
  const canWriteSubscriptions = hasPermission("subscriptions:write");

  const [filter, setFilter] = useState<FormatFilter>("all");
  const [includeRevoked, setIncludeRevoked] = useState(true);
  const [selectedUserId, setSelectedUserId] = useState("");
  const [selectedFormats, setSelectedFormats] = useState<string[]>([...formatOptions]);
  const [actionUserId, setActionUserId] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const {
    data: subscriptions,
    loading,
    error,
    setData: setSubscriptions,
  } = useAsyncData(
    async () => client.listSubscriptions(includeRevoked),
    [token, includeRevoked],
    [] as SubscriptionRecord[],
  );

  const { data: usersPayload, error: usersError } = useAsyncData(
    async () => client.listUsers(),
    [token],
    { total: 0, items: [] },
  );

  useEffect(() => {
    if (!selectedUserId && usersPayload.items.length > 0) {
      setSelectedUserId(usersPayload.items[0].id);
    }
  }, [selectedUserId, usersPayload.items]);

  const rows = useMemo(() => {
    if (filter === "all") return subscriptions;
    return subscriptions.filter((row) => row.formats_enabled.includes(filter));
  }, [filter, subscriptions]);

  async function refreshRows() {
    const nextRows = await client.listSubscriptions(includeRevoked);
    setSubscriptions(nextRows);
  }

  function toggleSelectedFormat(format: string, checked: boolean) {
    if (checked) {
      setSelectedFormats((previous) => [...new Set([...previous, format])]);
      return;
    }
    setSelectedFormats((previous) => previous.filter((value) => value !== format));
  }

  async function createOrRotateFromForm() {
    if (!canWriteSubscriptions) {
      setNotice(t("subscriptions.notices.writeAccessDenied"));
      return;
    }
    if (!selectedUserId || selectedFormats.length === 0) {
      setNotice(t("subscriptions.notices.selectUserAndFormat"));
      return;
    }

    try {
      setActionUserId(selectedUserId);
      await client.createOrRotateSubscription({
        user_id: selectedUserId,
        formats_enabled: selectedFormats,
      });
      await refreshRows();
      setNotice(t("subscriptions.notices.tokenUpdated"));
    } catch (requestError) {
      setNotice(requestError instanceof Error ? requestError.message : t("subscriptions.notices.updateFailed"));
    } finally {
      setActionUserId(null);
    }
  }

  async function rotateRow(row: SubscriptionRecord) {
    if (!canWriteSubscriptions) {
      setNotice(t("subscriptions.notices.writeAccessDenied"));
      return;
    }

    try {
      setActionUserId(row.user_id);
      await client.createOrRotateSubscription({
        user_id: row.user_id,
        formats_enabled: row.formats_enabled,
      });
      await refreshRows();
      setNotice(t("subscriptions.notices.rotatedForUser", { username: row.username }));
    } catch (requestError) {
      setNotice(requestError instanceof Error ? requestError.message : t("subscriptions.notices.rotationFailed"));
    } finally {
      setActionUserId(null);
    }
  }

  async function revokeRow(row: SubscriptionRecord) {
    if (!canWriteSubscriptions) {
      setNotice(t("subscriptions.notices.writeAccessDenied"));
      return;
    }

    try {
      setActionUserId(row.user_id);
      await client.revokeSubscription(row.user_id);
      await refreshRows();
      setNotice(t("subscriptions.notices.revokedForUser", { username: row.username }));
    } catch (requestError) {
      setNotice(requestError instanceof Error ? requestError.message : t("subscriptions.notices.revokeFailed"));
    } finally {
      setActionUserId(null);
    }
  }

  async function copyPrimaryUrl(row: SubscriptionRecord) {
    if (!row.urls.length) {
      setNotice(t("subscriptions.notices.noUrl"));
      return;
    }
    try {
      await navigator.clipboard.writeText(row.urls[0]);
      setNotice(t("subscriptions.notices.copiedForUser", { username: row.username }));
    } catch {
      setNotice(t("subscriptions.notices.clipboardUnavailable"));
    }
  }

  return (
    <div className="page-enter">
      <SectionTitle title={t("subscriptions.title")} subtitle={t("subscriptions.subtitle")} />
      <Card>
        <div className="subscription-create-grid">
          <label>
            {t("subscriptions.fields.user")}
            <select
              className="xg-input"
              value={selectedUserId}
              onChange={(event) => setSelectedUserId(event.target.value)}
              disabled={usersPayload.items.length === 0 || !canWriteSubscriptions}
            >
              {usersPayload.items.map((user) => (
                <option key={user.id} value={user.id}>
                  {user.username}
                </option>
              ))}
            </select>
          </label>
          <div className="format-picker">
            <span>{t("subscriptions.fields.formats")}</span>
            <div className="format-options">
              {formatOptions.map((format) => (
                <label key={format} className="format-option">
                  <input
                    type="checkbox"
                    checked={selectedFormats.includes(format)}
                    onChange={(event) => toggleSelectedFormat(format, event.target.checked)}
                    disabled={!canWriteSubscriptions}
                  />
                  {format}
                </label>
              ))}
            </div>
          </div>
          <Button tone="primary" onClick={createOrRotateFromForm} disabled={!canWriteSubscriptions}>
            {t("subscriptions.buttons.createRotate")}
          </Button>
        </div>

        <div className="subscription-toolbar">
          <label>
            {t("subscriptions.fields.formatFilter")}
            <select className="xg-input" value={filter} onChange={(e) => setFilter(e.target.value as FormatFilter)}>
              <option value="all">{t("subscriptions.options.all")}</option>
              <option value="v2rayn">v2rayN</option>
              <option value="clash">Clash</option>
              <option value="singbox">Sing-box</option>
            </select>
          </label>
          <label className="inline-toggle">
            <input
              type="checkbox"
              checked={includeRevoked}
              onChange={(event) => setIncludeRevoked(event.target.checked)}
            />
            {t("subscriptions.fields.includeRevoked")}
          </label>
        </div>

        {loading ? <p>{t("subscriptions.loading")}</p> : null}
        {error ? <p className="error-text">{t("subscriptions.notices.apiUnavailable")}</p> : null}
        {usersError ? <p className="error-text">{t("subscriptions.notices.usersUnavailable")}</p> : null}
        {!canWriteSubscriptions ? <p className="error-text">{t("subscriptions.notices.writeAccessDenied")}</p> : null}
        {notice ? <p className="error-text">{notice}</p> : null}

        <div className="xg-table-wrap">
          <table className="xg-table">
            <thead>
              <tr>
                <th>{t("subscriptions.columns.user")}</th>
                <th>{t("subscriptions.columns.token")}</th>
                <th>{t("subscriptions.columns.formats")}</th>
                <th>{t("subscriptions.columns.updated")}</th>
                <th>{t("subscriptions.columns.status")}</th>
                <th>{t("subscriptions.columns.actions")}</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.user_id}>
                  <td>{row.username}</td>
                  <td><code>{row.token}</code></td>
                  <td>{row.formats_enabled.join(", ")}</td>
                  <td>{toLocalDate(row.updated_at)}</td>
                  <td>{row.revoked_at ? t("subscriptions.status.revoked") : t("subscriptions.status.active")}</td>
                  <td>
                    <div className="action-row">
                      <Button tone="ghost" onClick={() => copyPrimaryUrl(row)}>
                        <Copy size={14} /> {t("subscriptions.buttons.copyUrl")}
                      </Button>
                      <Button
                        tone="primary"
                        onClick={() => rotateRow(row)}
                        disabled={actionUserId === row.user_id || !!error || !canWriteSubscriptions}
                      >
                        <RefreshCw size={14} /> {t("subscriptions.buttons.rotate")}
                      </Button>
                      <Button
                        tone="danger"
                        onClick={() => revokeRow(row)}
                        disabled={actionUserId === row.user_id || !!error || !!row.revoked_at || !canWriteSubscriptions}
                      >
                        {t("subscriptions.buttons.revoke")}
                      </Button>
                    </div>
                  </td>
                </tr>
              ))}
              {!rows.length && !loading ? (
                <tr>
                  <td colSpan={6}>{t("subscriptions.empty")}</td>
                </tr>
              ) : null}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
