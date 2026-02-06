import { useEffect, useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { Button, Card, SectionTitle } from "@xg-one/ui-kit";

import type {
  BackupImportApplyResult,
  BackupImportPreview,
  ImportApplyResponse,
  ImportConflictStrategy,
  ImportPreviewResponse,
  ImportSource,
  AdminSessionRecord,
  RbacAdmin,
  RbacRole,
} from "@xg-one/api-client";
import { useAsyncData } from "@/hooks/useAsyncData";
import { useClient } from "@/hooks/useClient";
import type { ThemeMode } from "@/hooks/useTheme";
import type { PermissionKey } from "@/app/access";

const importSamples: Record<ImportSource, Record<string, unknown>> = {
  marzban: {
    users: [
      {
        username: "sample-marzban-user",
        email: "sample-marzban-user@example.com",
        data_limit: 1073741824,
        used_traffic: 123456789,
        proxies: { vless: { id: "uuid" } },
      },
    ],
    inbounds: [
      {
        name: "sample-vless",
        protocol: "vless",
        network: "tcp",
        tls: "reality",
        port: 443,
        settings: {},
      },
    ],
  },
  "3x-ui": {
    inbounds: [
      {
        remark: "sample-3xui",
        protocol: "vless",
        port: 8443,
        settings: JSON.stringify({
          clients: [
            {
              email: "sample-3x-user",
              enable: true,
              totalGB: 20,
              expiryTime: 1893456000000,
            },
          ],
        }),
        streamSettings: JSON.stringify({ network: "ws", security: "tls" }),
      },
    ],
  },
};

function toLocalDate(raw?: string | null) {
  if (!raw) return "-";
  return new Date(raw).toLocaleString();
}

export function SettingsPage({
  token,
  theme,
  onThemeChange,
  hasPermission,
}: {
  token: string;
  theme: ThemeMode;
  onThemeChange: (theme: ThemeMode) => void;
  hasPermission: (permission: PermissionKey) => boolean;
}) {
  const { t, i18n } = useTranslation();
  const client = useClient(token);
  const canReadTrust = hasPermission("nodes:read");
  const canRotateTrust = hasPermission("nodes:trust:rotate");
  const canReadRbac = hasPermission("rbac:read");
  const canWriteRbac = hasPermission("rbac:write");
  const canReadBackup = hasPermission("backup:read");
  const canWriteBackup = hasPermission("backup:write");
  const canPreviewImport = hasPermission("imports:preview");
  const canApplyImport = hasPermission("imports:apply");

  const [selectedNodeId, setSelectedNodeId] = useState("");
  const [validityDays, setValidityDays] = useState(30);
  const [trustNotice, setTrustNotice] = useState<string | null>(null);
  const [trustRefreshKey, setTrustRefreshKey] = useState(0);
  const [rotating, setRotating] = useState(false);
  const [rbacRefreshKey, setRbacRefreshKey] = useState(0);
  const [selectedRbacAdminId, setSelectedRbacAdminId] = useState("");
  const [selectedRoleIds, setSelectedRoleIds] = useState<string[]>([]);
  const [roleSaving, setRoleSaving] = useState(false);
  const [roleNotice, setRoleNotice] = useState<string | null>(null);

  const [importSource, setImportSource] = useState<ImportSource>("marzban");
  const [importPayloadText, setImportPayloadText] = useState(
    JSON.stringify(importSamples.marzban, null, 2),
  );
  const [importNodeName, setImportNodeName] = useState("import-node");
  const [importNodeHost, setImportNodeHost] = useState("127.0.0.1");
  const [importConflictStrategy, setImportConflictStrategy] = useState<ImportConflictStrategy>("skip");
  const [createMissingInbounds, setCreateMissingInbounds] = useState(true);
  const [protocolInboundMap, setProtocolInboundMap] = useState<Record<string, string>>({});
  const [importPreview, setImportPreview] = useState<ImportPreviewResponse | null>(null);
  const [importResult, setImportResult] = useState<ImportApplyResponse | null>(null);
  const [importNotice, setImportNotice] = useState<string | null>(null);
  const [importBusy, setImportBusy] = useState(false);
  const [sessionRefreshKey, setSessionRefreshKey] = useState(0);
  const [revokingSessionId, setRevokingSessionId] = useState<string | null>(null);
  const [revokingAllSessions, setRevokingAllSessions] = useState(false);
  const [sessionNotice, setSessionNotice] = useState<string | null>(null);
  const [backupPayloadText, setBackupPayloadText] = useState("");
  const [backupMode, setBackupMode] = useState<"merge" | "replace">("merge");
  const [backupPreview, setBackupPreview] = useState<BackupImportPreview | null>(null);
  const [backupResult, setBackupResult] = useState<BackupImportApplyResult | null>(null);
  const [backupNotice, setBackupNotice] = useState<string | null>(null);
  const [backupBusy, setBackupBusy] = useState(false);
  const [totpCode, setTotpCode] = useState("");
  const [totpNotice, setTotpNotice] = useState<string | null>(null);
  const [totpVerifying, setTotpVerifying] = useState(false);

  const payloadValidation = useMemo(() => {
    try {
      const parsed = JSON.parse(importPayloadText);
      if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
        return { valid: false, payload: null as Record<string, unknown> | null };
      }
      return { valid: true, payload: parsed as Record<string, unknown> };
    } catch {
      return { valid: false, payload: null as Record<string, unknown> | null };
    }
  }, [importPayloadText]);

  const targetConfigured = importNodeName.trim().length > 0 && importNodeHost.trim().length > 0;
  const mappedProtocols = importPreview
    ? importPreview.detected_protocols.filter(
        (protocol) =>
          (protocolInboundMap[protocol] ?? importPreview.suggested_protocol_map[protocol] ?? "").trim().length > 0,
      ).length
    : 0;
  const importWizardSteps = [
    {
      key: "configure",
      title: t("settings.importer.steps.configure"),
      status: targetConfigured ? "complete" : "active",
    },
    {
      key: "payload",
      title: t("settings.importer.steps.payload"),
      status: payloadValidation.valid ? "complete" : "warning",
    },
    {
      key: "preview",
      title: t("settings.importer.steps.preview"),
      status: importPreview ? "complete" : "pending",
    },
    {
      key: "apply",
      title: t("settings.importer.steps.apply"),
      status: importResult ? "complete" : importPreview ? "active" : "pending",
    },
  ] as const;

  const { data: nodes, error: nodesError } = useAsyncData(
    async () => (canReadTrust ? client.listNodes() : []),
    [token, canReadTrust],
    [],
  );

  useEffect(() => {
    if (!selectedNodeId && nodes.length > 0) {
      setSelectedNodeId(nodes[0].id);
    }
  }, [nodes, selectedNodeId]);

  const selectedNode = useMemo(
    () => nodes.find((node) => node.id === selectedNodeId) ?? null,
    [nodes, selectedNodeId],
  );

  const {
    data: trustState,
    loading: trustLoading,
    error: trustError,
  } = useAsyncData(
    async () => {
      if (!selectedNodeId || !canReadTrust) {
        return null;
      }
      return client.getNodeTrust(selectedNodeId);
    },
    [token, selectedNodeId, trustRefreshKey, canReadTrust],
    null,
  );

  const { data: rbacRoles, error: rbacRolesError } = useAsyncData(
    async () => (canReadRbac ? client.listRbacRoles() : []),
    [token, rbacRefreshKey, canReadRbac],
    [] as RbacRole[],
  );

  const { data: rbacAdmins, error: rbacAdminsError } = useAsyncData(
    async () => (canReadRbac ? client.listRbacAdmins() : []),
    [token, rbacRefreshKey, canReadRbac],
    [] as RbacAdmin[],
  );

  const { data: adminSessions, error: adminSessionsError, setData: setAdminSessions } = useAsyncData(
    async () => client.listAdminSessions(),
    [token, sessionRefreshKey],
    [] as AdminSessionRecord[],
  );

  useEffect(() => {
    if (!selectedRbacAdminId && rbacAdmins.length > 0) {
      setSelectedRbacAdminId(rbacAdmins[0].id);
    }
  }, [rbacAdmins, selectedRbacAdminId]);

  useEffect(() => {
    const selectedAdmin = rbacAdmins.find((admin) => admin.id === selectedRbacAdminId);
    if (!selectedAdmin) {
      setSelectedRoleIds([]);
      return;
    }
    setSelectedRoleIds(selectedAdmin.roles.map((role) => role.id));
  }, [selectedRbacAdminId, rbacAdmins]);

  useEffect(() => {
    setProtocolInboundMap({});
    setImportPreview(null);
    setImportResult(null);
  }, [
    importSource,
    importPayloadText,
    importNodeName,
    importNodeHost,
    importConflictStrategy,
    createMissingInbounds,
  ]);

  function updateLanguage(lang: "en" | "my") {
    localStorage.setItem("xg-lang", lang);
    i18n.changeLanguage(lang);
  }

  async function verifyTotpCode() {
    if (!totpCode.trim()) {
      setTotpNotice(t("settings.security.notices.missingCode"));
      return;
    }
    try {
      setTotpVerifying(true);
      const result = await client.verifyTotp(totpCode.trim());
      setTotpNotice(
        result.totp_enabled
          ? t("settings.security.notices.verifySuccess")
          : t("settings.security.notices.verifyDisabled"),
      );
    } catch (error) {
      setTotpNotice(error instanceof Error ? error.message : t("settings.security.notices.verifyFailed"));
    } finally {
      setTotpVerifying(false);
    }
  }

  function parseImportPayload(): Record<string, unknown> | null {
    if (!payloadValidation.valid || !payloadValidation.payload) {
      setImportNotice(t("settings.importer.notices.invalidJson"));
      return null;
    }
    return payloadValidation.payload;
  }

  function parseBackupPayload(): Record<string, unknown> | null {
    if (!backupPayloadText.trim()) {
      setBackupNotice(t("settings.backup.notices.emptyPayload"));
      return null;
    }
    try {
      const parsed = JSON.parse(backupPayloadText);
      if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
        setBackupNotice(t("settings.backup.notices.invalidJson"));
        return null;
      }
      return parsed as Record<string, unknown>;
    } catch {
      setBackupNotice(t("settings.backup.notices.invalidJson"));
      return null;
    }
  }

  function loadSamplePayload(source: ImportSource) {
    setImportSource(source);
    setImportPayloadText(JSON.stringify(importSamples[source], null, 2));
    setProtocolInboundMap({});
    setImportPreview(null);
    setImportResult(null);
    setImportNotice(null);
  }

  function toggleRoleSelection(roleId: string, checked: boolean) {
    if (checked) {
      setSelectedRoleIds((previous) => [...new Set([...previous, roleId])]);
      return;
    }
    setSelectedRoleIds((previous) => previous.filter((id) => id !== roleId));
  }

  function normalizedProtocolMap() {
    return Object.fromEntries(
      Object.entries(protocolInboundMap).filter(([, inboundId]) => inboundId.trim().length > 0),
    );
  }

  async function runImportPreview() {
    if (!canPreviewImport) {
      setImportNotice(t("settings.accessDenied"));
      return;
    }

    const payload = parseImportPayload();
    if (!payload) {
      return;
    }

    try {
      setImportBusy(true);
      const preview = await client.previewImport(importSource, {
        payload,
        default_node_name: importNodeName,
        default_node_host: importNodeHost,
        conflict_strategy: importConflictStrategy,
        create_missing_inbounds: createMissingInbounds,
        protocol_inbound_map: normalizedProtocolMap(),
      });
      setProtocolInboundMap((previous) => {
        const nextMap: Record<string, string> = {};
        for (const protocol of preview.detected_protocols) {
          nextMap[protocol] = previous[protocol] ?? preview.suggested_protocol_map[protocol] ?? "";
        }
        return nextMap;
      });
      setImportPreview(preview);
      setImportResult(null);
      setImportNotice(t("settings.importer.notices.previewReady"));
    } catch (error) {
      setImportNotice(error instanceof Error ? error.message : t("settings.importer.notices.previewFailed"));
    } finally {
      setImportBusy(false);
    }
  }

  async function runImportApply() {
    if (!canApplyImport) {
      setImportNotice(t("settings.accessDenied"));
      return;
    }
    if (!importPreview) {
      setImportNotice(t("settings.importer.notices.previewRequired"));
      return;
    }

    const payload = parseImportPayload();
    if (!payload) {
      return;
    }

    try {
      setImportBusy(true);
      const result = await client.applyImport(importSource, {
        payload,
        default_node_name: importNodeName,
        default_node_host: importNodeHost,
        conflict_strategy: importConflictStrategy,
        create_missing_inbounds: createMissingInbounds,
        protocol_inbound_map: normalizedProtocolMap(),
      });
      setImportResult(result);
      setImportNotice(t("settings.importer.notices.importCompleted"));
      setTrustRefreshKey((value) => value + 1);
    } catch (error) {
      setImportNotice(error instanceof Error ? error.message : t("settings.importer.notices.importFailed"));
    } finally {
      setImportBusy(false);
    }
  }

  async function rotateNodeCertificate() {
    if (!canRotateTrust) {
      setTrustNotice(t("settings.accessDenied"));
      return;
    }

    if (!selectedNodeId) {
      setTrustNotice(t("settings.trust.notices.selectNode"));
      return;
    }

    try {
      setRotating(true);
      await client.rotateNodeTrust(selectedNodeId, validityDays);
      setTrustNotice(t("settings.trust.notices.rotated"));
      setTrustRefreshKey((value) => value + 1);
    } catch (error) {
      setTrustNotice(error instanceof Error ? error.message : t("settings.trust.notices.rotateFailed"));
    } finally {
      setRotating(false);
    }
  }

  async function saveAdminRoles() {
    if (!canWriteRbac) {
      setRoleNotice(t("settings.accessDenied"));
      return;
    }

    if (!selectedRbacAdminId) {
      setRoleNotice(t("settings.rbac.notices.selectAdmin"));
      return;
    }

    try {
      setRoleSaving(true);
      await client.updateAdminRoles(selectedRbacAdminId, selectedRoleIds);
      setRoleNotice(t("settings.rbac.notices.updated"));
      setRbacRefreshKey((value) => value + 1);
    } catch (error) {
      setRoleNotice(error instanceof Error ? error.message : t("settings.rbac.notices.updateFailed"));
    } finally {
      setRoleSaving(false);
    }
  }

  async function revokeSession(sessionId: string) {
    try {
      setRevokingSessionId(sessionId);
      await client.revokeAdminSession(sessionId);
      setSessionNotice(t("settings.sessions.notices.revoked"));
      setAdminSessions((previous) =>
        previous.map((session) =>
          session.id === sessionId
            ? { ...session, revoked_at: new Date().toISOString(), is_current: session.is_current }
            : session,
        ),
      );
      setSessionRefreshKey((value) => value + 1);
    } catch (error) {
      setSessionNotice(error instanceof Error ? error.message : t("settings.sessions.notices.revokeFailed"));
    } finally {
      setRevokingSessionId(null);
    }
  }

  async function revokeAllSessions(keepCurrent: boolean) {
    try {
      setRevokingAllSessions(true);
      const result = await client.revokeAllAdminSessions(keepCurrent);
      setSessionNotice(
        keepCurrent
          ? t("settings.sessions.notices.revokedOthers", { count: result.revoked_count })
          : t("settings.sessions.notices.revokedAll", { count: result.revoked_count }),
      );
      setSessionRefreshKey((value) => value + 1);
      if (!keepCurrent) {
        window.setTimeout(() => window.location.reload(), 250);
      }
    } catch (error) {
      setSessionNotice(error instanceof Error ? error.message : t("settings.sessions.notices.revokeFailed"));
    } finally {
      setRevokingAllSessions(false);
    }
  }

  async function exportBackupSnapshot() {
    if (!canReadBackup) {
      setBackupNotice(t("settings.accessDenied"));
      return;
    }

    try {
      setBackupBusy(true);
      const snapshot = await client.exportBackup();
      const text = JSON.stringify(snapshot, null, 2);
      setBackupPayloadText(text);
      const blob = new Blob([text], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = `xg-one-backup-${new Date().toISOString().replaceAll(":", "-")}.json`;
      anchor.click();
      URL.revokeObjectURL(url);
      setBackupNotice(t("settings.backup.notices.exported"));
      setBackupPreview(null);
      setBackupResult(null);
    } catch (error) {
      setBackupNotice(error instanceof Error ? error.message : t("settings.backup.notices.exportFailed"));
    } finally {
      setBackupBusy(false);
    }
  }

  async function previewBackupImport() {
    if (!canWriteBackup) {
      setBackupNotice(t("settings.accessDenied"));
      return;
    }
    const payload = parseBackupPayload();
    if (!payload) return;

    try {
      setBackupBusy(true);
      const preview = await client.previewBackupImport(payload);
      setBackupPreview(preview);
      setBackupResult(null);
      setBackupNotice(t("settings.backup.notices.previewReady"));
    } catch (error) {
      setBackupNotice(error instanceof Error ? error.message : t("settings.backup.notices.previewFailed"));
    } finally {
      setBackupBusy(false);
    }
  }

  async function applyBackupImport() {
    if (!canWriteBackup) {
      setBackupNotice(t("settings.accessDenied"));
      return;
    }
    const payload = parseBackupPayload();
    if (!payload) return;

    try {
      setBackupBusy(true);
      const result = await client.applyBackupImport(payload, backupMode);
      setBackupResult(result);
      setBackupNotice(t("settings.backup.notices.importApplied"));
      setBackupPreview(null);
      setTrustRefreshKey((value) => value + 1);
      setRbacRefreshKey((value) => value + 1);
      setSessionRefreshKey((value) => value + 1);
    } catch (error) {
      setBackupNotice(error instanceof Error ? error.message : t("settings.backup.notices.importFailed"));
    } finally {
      setBackupBusy(false);
    }
  }

  return (
    <div className="page-enter">
      <SectionTitle title={t("settings.title")} subtitle={t("settings.subtitle")} />

      <div className="split-grid">
        <Card>
          <SectionTitle title={t("settings.appearance.title")} subtitle={t("settings.appearance.subtitle")} />
          <div className="settings-group">
            <div>
              <p>{t("settings.appearance.themeLabel")}</p>
              <div className="action-row">
                <Button tone={theme === "light" ? "primary" : "ghost"} onClick={() => onThemeChange("light")}>{t("theme.light")}</Button>
                <Button tone={theme === "dark" ? "primary" : "ghost"} onClick={() => onThemeChange("dark")}>{t("theme.dark")}</Button>
              </div>
            </div>
            <div>
              <p>{t("settings.appearance.languageLabel")}</p>
              <div className="action-row">
                <Button tone={i18n.language === "en" ? "primary" : "ghost"} onClick={() => updateLanguage("en")}>{t("language.english")}</Button>
                <Button tone={i18n.language === "my" ? "primary" : "ghost"} onClick={() => updateLanguage("my")}>{t("language.burmese")}</Button>
              </div>
            </div>
          </div>
        </Card>

        <Card>
          <SectionTitle title={t("settings.security.title")} subtitle={t("settings.security.subtitle")} />
          <div className="settings-group">
            <label>
              {t("settings.security.fields.totpCode")}
              <input
                className="xg-input"
                value={totpCode}
                onChange={(event) => setTotpCode(event.target.value)}
                placeholder={t("settings.security.fields.totpPlaceholder")}
                inputMode="numeric"
                autoComplete="one-time-code"
                maxLength={8}
              />
            </label>
            <div className="action-row">
              <Button tone="primary" onClick={verifyTotpCode} disabled={totpVerifying}>
                {totpVerifying ? t("settings.security.buttons.verifying") : t("settings.security.buttons.verify")}
              </Button>
            </div>
            {totpNotice ? <p className="error-text">{totpNotice}</p> : null}
          </div>
        </Card>

        <Card>
          <SectionTitle title={t("settings.trust.title")} subtitle={t("settings.trust.subtitle")} />

          <div className="settings-group">
            <label>
              {t("settings.trust.fields.node")}
              <select
                className="xg-input"
                value={selectedNodeId}
                onChange={(event) => setSelectedNodeId(event.target.value)}
                disabled={!canReadTrust || !nodes.length}
              >
                {nodes.map((node) => (
                  <option key={node.id} value={node.id}>{node.name}</option>
                ))}
              </select>
            </label>

            <label>
              {t("settings.trust.fields.validityDays")}
              <input
                className="xg-input"
                type="number"
                min={1}
                max={365}
                value={validityDays}
                onChange={(event) => setValidityDays(Number(event.target.value) || 30)}
                disabled={!canRotateTrust}
              />
            </label>

            <div className="action-row">
              <Button
                tone="primary"
                onClick={rotateNodeCertificate}
                disabled={rotating || !selectedNodeId || !canRotateTrust}
              >
                {rotating ? t("settings.trust.buttons.rotating") : t("settings.trust.buttons.rotate")}
              </Button>
              <Button
                tone="ghost"
                onClick={() => setTrustRefreshKey((value) => value + 1)}
                disabled={!canReadTrust || !selectedNodeId}
              >
                {t("settings.trust.buttons.refresh")}
              </Button>
            </div>

            {!canReadTrust ? <p className="error-text">{t("settings.accessDenied")}</p> : null}
            {trustNotice ? <p className="error-text">{trustNotice}</p> : null}
            {canReadTrust && nodesError ? <p className="error-text">{t("settings.trust.notices.nodesUnavailable")}</p> : null}
            {canReadTrust && trustError ? <p className="error-text">{t("settings.trust.notices.stateUnavailable")}</p> : null}

            {canReadTrust && selectedNode ? (
              <ul className="event-list">
                <li><span>{t("settings.trust.metrics.nodeHost")}</span><b>{selectedNode.host}</b><small>{selectedNode.status}</small></li>
                <li><span>{t("settings.trust.metrics.pinnedFingerprint")}</span><b>{trustState?.pinned_fingerprint ?? t("settings.trust.metrics.notPinned")}</b><small>{t("settings.trust.metrics.controlPlane")}</small></li>
                <li><span>{t("settings.trust.metrics.agentFingerprint")}</span><b>{trustLoading ? t("settings.trust.metrics.loading") : trustState?.agent_fingerprint ?? t("settings.trust.metrics.unavailable")}</b><small>{trustState?.agent_reachable ? t("settings.trust.metrics.reachable") : t("settings.trust.metrics.unreachable")}</small></li>
                <li><span>{t("settings.trust.metrics.certExpires")}</span><b>{toLocalDate(trustState?.agent_not_after)}</b><small>{t("settings.trust.metrics.agentCert")}</small></li>
                <li><span>{t("settings.trust.metrics.lastRotated")}</span><b>{toLocalDate(trustState?.last_rotated_at)}</b><small>{t("settings.trust.metrics.controlPlane")}</small></li>
              </ul>
            ) : null}
          </div>
        </Card>
      </div>

      {canReadRbac ? (
        <Card className="import-card">
          <SectionTitle title={t("settings.rbac.title")} subtitle={t("settings.rbac.subtitle")} />
          <div className="subscription-create-grid">
            <label>
              {t("settings.rbac.fields.admin")}
              <select
                className="xg-input"
                value={selectedRbacAdminId}
                onChange={(event) => setSelectedRbacAdminId(event.target.value)}
                disabled={!rbacAdmins.length}
              >
                {rbacAdmins.map((admin) => (
                  <option key={admin.id} value={admin.id}>
                    {admin.username}
                  </option>
                ))}
              </select>
            </label>
            <div className="format-picker">
              <span>{t("settings.rbac.fields.roles")}</span>
              <div className="format-options">
                {rbacRoles.map((role) => (
                  <label key={role.id} className="format-option">
                    <input
                      type="checkbox"
                      checked={selectedRoleIds.includes(role.id)}
                      onChange={(event) => toggleRoleSelection(role.id, event.target.checked)}
                      disabled={!canWriteRbac}
                    />
                    {role.name}
                  </label>
                ))}
              </div>
            </div>
            <div className="action-row">
              <Button
                tone="primary"
                onClick={saveAdminRoles}
                disabled={roleSaving || !selectedRbacAdminId || !canWriteRbac}
              >
                {roleSaving ? t("settings.rbac.buttons.saving") : t("settings.rbac.buttons.save")}
              </Button>
              <Button tone="ghost" onClick={() => setRbacRefreshKey((value) => value + 1)}>
                {t("settings.rbac.buttons.refresh")}
              </Button>
            </div>
          </div>
          {!canWriteRbac ? <p className="error-text">{t("settings.accessDenied")}</p> : null}
          {roleNotice ? <p className="error-text">{roleNotice}</p> : null}
          {rbacAdminsError ? <p className="error-text">{t("settings.rbac.notices.adminsUnavailable")}</p> : null}
          {rbacRolesError ? <p className="error-text">{t("settings.rbac.notices.rolesUnavailable")}</p> : null}
        </Card>
      ) : null}

      <Card className="import-card">
        <SectionTitle title={t("settings.sessions.title")} subtitle={t("settings.sessions.subtitle")} />
        <div className="action-row">
          <Button
            tone="primary"
            onClick={() => revokeAllSessions(true)}
            disabled={revokingAllSessions || !adminSessions.length}
          >
            {revokingAllSessions ? t("settings.sessions.buttons.revoking") : t("settings.sessions.buttons.revokeOthers")}
          </Button>
          <Button
            tone="danger"
            onClick={() => revokeAllSessions(false)}
            disabled={revokingAllSessions || !adminSessions.length}
          >
            {revokingAllSessions ? t("settings.sessions.buttons.revoking") : t("settings.sessions.buttons.revokeAll")}
          </Button>
          <Button tone="ghost" onClick={() => setSessionRefreshKey((value) => value + 1)}>
            {t("settings.sessions.buttons.refresh")}
          </Button>
        </div>
        {sessionNotice ? <p className="error-text">{sessionNotice}</p> : null}
        {adminSessionsError ? <p className="error-text">{t("settings.sessions.notices.loadFailed")}</p> : null}
        <ul className="event-list">
          {adminSessions.map((session) => (
            <li key={session.id}>
              <span>
                {session.user_agent || t("settings.sessions.metrics.unknownClient")}
              </span>
              <b>
                {session.is_current
                  ? t("settings.sessions.metrics.currentSession")
                  : session.revoked_at
                    ? t("settings.sessions.metrics.revokedSession")
                    : t("settings.sessions.metrics.activeSession")}
              </b>
              <small>
                {t("settings.sessions.metrics.lastSeen")}: {toLocalDate(session.last_seen_at)} | {session.ip_address || "-"}
              </small>
              <Button
                tone="danger"
                onClick={() => revokeSession(session.id)}
                disabled={!!session.revoked_at || revokingSessionId === session.id || session.is_current}
              >
                {revokingSessionId === session.id
                  ? t("settings.sessions.buttons.revoking")
                  : t("settings.sessions.buttons.revoke")}
              </Button>
            </li>
          ))}
          {!adminSessions.length ? (
            <li>
              <span>{t("settings.sessions.metrics.empty")}</span>
              <b>-</b>
              <small>-</small>
            </li>
          ) : null}
        </ul>
      </Card>

      {(canReadBackup || canWriteBackup) ? (
        <Card className="import-card">
          <SectionTitle title={t("settings.backup.title")} subtitle={t("settings.backup.subtitle")} />
          <div className="action-row">
            <Button tone="primary" onClick={exportBackupSnapshot} disabled={backupBusy || !canReadBackup}>
              {backupBusy ? t("settings.backup.buttons.working") : t("settings.backup.buttons.export")}
            </Button>
            <Button tone="ghost" onClick={previewBackupImport} disabled={backupBusy || !canWriteBackup}>
              {backupBusy ? t("settings.backup.buttons.working") : t("settings.backup.buttons.preview")}
            </Button>
            <Button tone="danger" onClick={applyBackupImport} disabled={backupBusy || !canWriteBackup}>
              {backupBusy ? t("settings.backup.buttons.working") : t("settings.backup.buttons.apply")}
            </Button>
          </div>

          <label>
            {t("settings.backup.fields.mode")}
            <select
              className="xg-input"
              value={backupMode}
              onChange={(event) => setBackupMode(event.target.value as "merge" | "replace")}
              disabled={!canWriteBackup}
            >
              <option value="merge">{t("settings.backup.options.merge")}</option>
              <option value="replace">{t("settings.backup.options.replace")}</option>
            </select>
          </label>

          <label>
            {t("settings.backup.fields.snapshotJson")}
            <textarea
              className="xg-input import-textarea"
              value={backupPayloadText}
              onChange={(event) => setBackupPayloadText(event.target.value)}
              rows={12}
              spellCheck={false}
              disabled={!canWriteBackup}
            />
          </label>

          {!canReadBackup && !canWriteBackup ? <p className="error-text">{t("settings.accessDenied")}</p> : null}
          {backupNotice ? <p className="error-text">{backupNotice}</p> : null}

          {backupPreview ? (
            <div className="import-result-grid">
              <div>
                <h4>{t("settings.backup.panels.preview")}</h4>
                <ul className="event-list">
                  <li><span>{t("settings.backup.metrics.profiles")}</span><b>{backupPreview.profiles_total}</b><small>{t("settings.backup.metrics.found")}</small></li>
                  <li><span>{t("settings.backup.metrics.users")}</span><b>{backupPreview.users_total}</b><small>{t("settings.backup.metrics.found")}</small></li>
                  <li><span>{t("settings.backup.metrics.nodes")}</span><b>{backupPreview.nodes_total}</b><small>{t("settings.backup.metrics.found")}</small></li>
                  <li><span>{t("settings.backup.metrics.inbounds")}</span><b>{backupPreview.inbounds_total}</b><small>{t("settings.backup.metrics.found")}</small></li>
                  <li><span>{t("settings.backup.metrics.assignments")}</span><b>{backupPreview.assignments_total}</b><small>{t("settings.backup.metrics.found")}</small></li>
                  <li><span>{t("settings.backup.metrics.subscriptions")}</span><b>{backupPreview.subscriptions_total}</b><small>{t("settings.backup.metrics.found")}</small></li>
                </ul>
              </div>
              <div>
                <h4>{t("settings.backup.panels.warnings")}</h4>
                <ul className="event-list">
                  {(backupPreview.warnings.length ? backupPreview.warnings : [t("settings.backup.notices.noWarnings")]).map((warning) => (
                    <li key={warning}><span>{t("settings.backup.metrics.notice")}</span><b>{warning}</b><small>{t("settings.backup.panels.preview")}</small></li>
                  ))}
                </ul>
              </div>
            </div>
          ) : null}

          {backupResult ? (
            <div className="import-result-grid">
              <div>
                <h4>{t("settings.backup.panels.applyResult")}</h4>
                <ul className="event-list">
                  <li><span>{t("settings.backup.metrics.profilesCreated")}</span><b>{backupResult.profiles_created}</b><small>{backupResult.mode}</small></li>
                  <li><span>{t("settings.backup.metrics.profilesUpdated")}</span><b>{backupResult.profiles_updated}</b><small>{backupResult.mode}</small></li>
                  <li><span>{t("settings.backup.metrics.usersCreated")}</span><b>{backupResult.users_created}</b><small>{backupResult.mode}</small></li>
                  <li><span>{t("settings.backup.metrics.usersUpdated")}</span><b>{backupResult.users_updated}</b><small>{backupResult.mode}</small></li>
                  <li><span>{t("settings.backup.metrics.nodesCreated")}</span><b>{backupResult.nodes_created}</b><small>{backupResult.mode}</small></li>
                  <li><span>{t("settings.backup.metrics.nodesUpdated")}</span><b>{backupResult.nodes_updated}</b><small>{backupResult.mode}</small></li>
                  <li><span>{t("settings.backup.metrics.inboundsCreated")}</span><b>{backupResult.inbounds_created}</b><small>{backupResult.mode}</small></li>
                  <li><span>{t("settings.backup.metrics.inboundsUpdated")}</span><b>{backupResult.inbounds_updated}</b><small>{backupResult.mode}</small></li>
                  <li><span>{t("settings.backup.metrics.assignmentsCreated")}</span><b>{backupResult.assignments_created}</b><small>{backupResult.mode}</small></li>
                  <li><span>{t("settings.backup.metrics.assignmentsUpdated")}</span><b>{backupResult.assignments_updated}</b><small>{backupResult.mode}</small></li>
                  <li><span>{t("settings.backup.metrics.subscriptionsCreated")}</span><b>{backupResult.subscriptions_created}</b><small>{backupResult.mode}</small></li>
                  <li><span>{t("settings.backup.metrics.subscriptionsUpdated")}</span><b>{backupResult.subscriptions_updated}</b><small>{backupResult.mode}</small></li>
                </ul>
              </div>
              <div>
                <h4>{t("settings.backup.panels.warnings")}</h4>
                <ul className="event-list">
                  {(backupResult.warnings.length ? backupResult.warnings : [t("settings.backup.notices.noWarnings")]).map((warning) => (
                    <li key={warning}><span>{t("settings.backup.metrics.notice")}</span><b>{warning}</b><small>{t("settings.backup.panels.applyResult")}</small></li>
                  ))}
                </ul>
              </div>
            </div>
          ) : null}
        </Card>
      ) : null}

      <Card className="import-card">
        <SectionTitle title={t("settings.importer.title")} subtitle={t("settings.importer.subtitle")} />

        <div className="import-stepper">
          {importWizardSteps.map((step, index) => (
            <div key={step.key} className={`import-step import-step--${step.status}`}>
              <span className="import-step__index">{index + 1}</span>
              <div className="import-step__content">
                <strong>{step.title}</strong>
                <small>{t(`settings.importer.stepStatus.${step.status}`)}</small>
              </div>
            </div>
          ))}
        </div>

        <div className="import-badges">
          <span className={`import-badge ${targetConfigured ? "is-success" : "is-muted"}`}>
            {targetConfigured
              ? t("settings.importer.badges.targetReady")
              : t("settings.importer.badges.targetMissing")}
          </span>
          <span className={`import-badge ${payloadValidation.valid ? "is-success" : "is-danger"}`}>
            {payloadValidation.valid
              ? t("settings.importer.badges.payloadValid")
              : t("settings.importer.badges.payloadInvalid")}
          </span>
          <span
            className={`import-badge ${
              importPreview ? (importPreview.port_conflicts.length ? "is-warning" : "is-success") : "is-muted"
            }`}
          >
            {importPreview
              ? t("settings.importer.badges.conflicts", { count: importPreview.port_conflicts.length })
              : t("settings.importer.badges.conflictsPending")}
          </span>
          <span className={`import-badge ${importPreview ? "is-info" : "is-muted"}`}>
            {importPreview
              ? t("settings.importer.badges.mapping", {
                  mapped: mappedProtocols,
                  total: importPreview.detected_protocols.length,
                })
              : t("settings.importer.badges.mappingPending")}
          </span>
        </div>

        <div className="import-controls-grid">
          <label>
            {t("settings.importer.fields.source")}
            <select
              className="xg-input"
              value={importSource}
              onChange={(event) => setImportSource(event.target.value as ImportSource)}
              disabled={!canPreviewImport}
            >
              <option value="marzban">{t("settings.importer.options.sourceMarzban")}</option>
              <option value="3x-ui">{t("settings.importer.options.source3xui")}</option>
            </select>
          </label>
          <label>
            {t("settings.importer.fields.targetNodeName")}
            <input
              className="xg-input"
              value={importNodeName}
              onChange={(event) => setImportNodeName(event.target.value)}
              disabled={!canPreviewImport}
            />
          </label>
          <label>
            {t("settings.importer.fields.targetNodeHost")}
            <input
              className="xg-input"
              value={importNodeHost}
              onChange={(event) => setImportNodeHost(event.target.value)}
              disabled={!canPreviewImport}
            />
          </label>
          <label>
            {t("settings.importer.fields.conflictStrategy")}
            <select
              className="xg-input"
              value={importConflictStrategy}
              onChange={(event) => setImportConflictStrategy(event.target.value as ImportConflictStrategy)}
              disabled={!canPreviewImport}
            >
              <option value="skip">{t("settings.importer.options.conflictSkip")}</option>
              <option value="renumber">{t("settings.importer.options.conflictRenumber")}</option>
              <option value="overwrite">{t("settings.importer.options.conflictOverwrite")}</option>
            </select>
          </label>
          <label className="inline-toggle import-toggle">
            <input
              type="checkbox"
              checked={createMissingInbounds}
              onChange={(event) => setCreateMissingInbounds(event.target.checked)}
              disabled={!canPreviewImport}
            />
            {t("settings.importer.fields.createMissingInbounds")}
          </label>
          <div className="action-row import-actions">
            <Button tone="ghost" onClick={() => loadSamplePayload(importSource)} disabled={!canPreviewImport}>
              {t("settings.importer.buttons.loadSample")}
            </Button>
            <Button tone="ghost" onClick={runImportPreview} disabled={importBusy || !canPreviewImport}>
              {importBusy ? t("settings.importer.buttons.working") : t("settings.importer.buttons.preview")}
            </Button>
            <Button
              tone="primary"
              onClick={runImportApply}
              disabled={
                importBusy ||
                !canApplyImport ||
                !targetConfigured ||
                !payloadValidation.valid ||
                !importPreview
              }
            >
              {importBusy ? t("settings.importer.buttons.working") : t("settings.importer.buttons.apply")}
            </Button>
          </div>
        </div>

        <label>
          {t("settings.importer.fields.exportJson")}
          <textarea
            className="xg-input import-textarea"
            value={importPayloadText}
            onChange={(event) => setImportPayloadText(event.target.value)}
            rows={14}
            spellCheck={false}
            disabled={!canPreviewImport}
          />
        </label>

        {!canPreviewImport ? <p className="error-text">{t("settings.accessDenied")}</p> : null}
        {importNotice ? <p className="error-text">{importNotice}</p> : null}

        {canPreviewImport && importPreview ? (
          <div className="import-result-grid">
            <div>
              <h4>{t("settings.importer.panels.preview")}</h4>
              <ul className="event-list">
                <li><span>{t("settings.importer.metrics.users")}</span><b>{importPreview.summary.users_total}</b><small>{t("settings.importer.metrics.detected")}</small></li>
                <li><span>{t("settings.importer.metrics.inbounds")}</span><b>{importPreview.summary.inbounds_total}</b><small>{t("settings.importer.metrics.detected")}</small></li>
                <li><span>{t("settings.importer.metrics.subscriptions")}</span><b>{importPreview.summary.subscriptions_hint}</b><small>{t("settings.importer.metrics.hinted")}</small></li>
                <li><span>{t("settings.importer.metrics.assignments")}</span><b>{importPreview.summary.assignable_relations}</b><small>{t("settings.importer.metrics.possible")}</small></li>
              </ul>
              <div className="import-map-block">
                <h4>{t("settings.importer.panels.protocolMapping")}</h4>
                {importPreview.detected_protocols.length ? (
                  <div className="import-map-grid">
                    {importPreview.detected_protocols.map((protocol) => {
                      const inboundOptions = importPreview.available_inbounds.filter(
                        (candidate) => candidate.protocol === protocol,
                      );
                      return (
                        <label key={protocol}>
                          {protocol.toUpperCase()}
                          <select
                            className="xg-input"
                            value={protocolInboundMap[protocol] ?? importPreview.suggested_protocol_map[protocol] ?? ""}
                            onChange={(event) =>
                              setProtocolInboundMap((current) => ({
                                ...current,
                                [protocol]: event.target.value,
                              }))
                            }
                          >
                            <option value="">{t("settings.importer.options.autoSelectByProtocol")}</option>
                            {inboundOptions.map((option) => (
                              <option key={option.id} value={option.id}>
                                {option.name} ({option.port})
                              </option>
                            ))}
                          </select>
                        </label>
                      );
                    })}
                  </div>
                ) : (
                  <p className="error-text">{t("settings.importer.notices.noProtocolsDetected")}</p>
                )}
              </div>
            </div>
            <div>
              <h4>{t("settings.importer.panels.warnings")}</h4>
              <ul className="event-list">
                {(importPreview.summary.warnings.length
                  ? importPreview.summary.warnings
                  : [t("settings.importer.notices.noWarnings")]).map((warning) => (
                  <li key={warning}><span>{t("settings.importer.metrics.notice")}</span><b>{warning}</b><small>{t("settings.importer.panels.preview")}</small></li>
                ))}
              </ul>
              <h4>{t("settings.importer.panels.portConflicts")}</h4>
              <ul className="event-list">
                {(importPreview.port_conflicts.length
                  ? importPreview.port_conflicts
                  : [t("settings.importer.notices.noPortConflicts")]).map((warning) => (
                  <li key={warning}><span>{t("settings.importer.metrics.port")}</span><b>{warning}</b><small>{t("settings.importer.metrics.targetNode")}</small></li>
                ))}
              </ul>
            </div>
          </div>
        ) : null}

        {canPreviewImport && importResult ? (
          <div className="import-result-grid">
            <div>
              <h4>{t("settings.importer.panels.applyResult")}</h4>
              <ul className="event-list">
                <li><span>{t("settings.importer.metrics.usersCreated")}</span><b>{importResult.users_created}</b><small>{importResult.source}</small></li>
                <li><span>{t("settings.importer.metrics.usersUpdated")}</span><b>{importResult.users_updated}</b><small>{importResult.node_id}</small></li>
                <li><span>{t("settings.importer.metrics.inboundsCreated")}</span><b>{importResult.inbounds_created}</b><small>{t("settings.importer.metrics.new")}</small></li>
                <li><span>{t("settings.importer.metrics.inboundsOverwritten")}</span><b>{importResult.inbounds_overwritten}</b><small>{t("settings.importer.metrics.conflicts")}</small></li>
                <li><span>{t("settings.importer.metrics.inboundsRenumbered")}</span><b>{importResult.inbounds_renumbered}</b><small>{t("settings.importer.metrics.conflicts")}</small></li>
                <li><span>{t("settings.importer.metrics.inboundsSkipped")}</span><b>{importResult.inbounds_skipped}</b><small>{t("settings.importer.metrics.existing")}</small></li>
                <li><span>{t("settings.importer.metrics.assignments")}</span><b>{importResult.assignments_created}</b><small>{t("settings.importer.metrics.linked")}</small></li>
                <li><span>{t("settings.importer.metrics.subscriptions")}</span><b>{importResult.subscriptions_created}</b><small>{t("settings.importer.metrics.created")}</small></li>
              </ul>
            </div>
            <div>
              <h4>{t("settings.importer.panels.warnings")}</h4>
              <ul className="event-list">
                {(importResult.warnings.length
                  ? importResult.warnings
                  : [t("settings.importer.notices.noWarnings")]).map((warning) => (
                  <li key={warning}><span>{t("settings.importer.metrics.notice")}</span><b>{warning}</b><small>{t("settings.importer.panels.apply")}</small></li>
                ))}
              </ul>
            </div>
          </div>
        ) : null}
      </Card>
    </div>
  );
}
