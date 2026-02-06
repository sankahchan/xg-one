import { FormEvent, useEffect, useState } from "react";
import { Button, Card, Chip, SectionTitle } from "@xg-one/ui-kit";
import { useTranslation } from "react-i18next";
import type { Node } from "@xg-one/api-client";

import type { PermissionKey } from "@/app/access";
import { mockInbounds } from "@/app/mock";
import { useAsyncData } from "@/hooks/useAsyncData";
import { useClient } from "@/hooks/useClient";

type WizardState = {
  node_id: string;
  enabled: boolean;
  remark: string;
  protocol: string;
  listen_ip: string;
  port: number;
  total_traffic_gb: number;
  expires_at: string;
  authentication: string;
  client_id: string;
  client_secret: string;
  encryption: string;
  decryption: string;
  transport: string;
  ws_path: string;
  grpc_service: string;
  h2_path: string;
  host: string;
  proxy_protocol: boolean;
  http_obfuscation: boolean;
  sockopt: boolean;
  external_proxy: boolean;
  security: "none" | "tls" | "reality";
  tls_sni: string;
  tls_cipher_suites: string;
  tls_min_version: string;
  tls_max_version: string;
  tls_utls: string;
  tls_alpn: string;
  tls_allow_insecure: boolean;
  tls_reject_unknown_sni: boolean;
  tls_cert_mode: "path" | "content";
  tls_cert_file: string;
  tls_cert_content: string;
  tls_public_key_path: string;
  tls_private_key_path: string;
  tls_public_key_content: string;
  tls_private_key_content: string;
  tls_ocsp_stapling: number;
  tls_ech_key: string;
  tls_ech_config: string;
  tls_ech_force_query: string;
  reality_show: boolean;
  reality_xver: number;
  reality_utls: string;
  reality_dest: string;
  reality_server_name: string;
  reality_short_ids: string;
  reality_spiderx: string;
  reality_private_key: string;
  reality_public_key: string;
  reality_mldsa_seed: string;
  reality_mldsa_verify: string;
  sniffing: boolean;
  fallbacks: string;
};

const protocolOptions = [
  { value: "vless", label: "VLESS" },
  { value: "vmess", label: "VMess" },
  { value: "trojan", label: "Trojan" },
  { value: "shadowsocks", label: "Shadowsocks" },
  { value: "dokodemo-door", label: "Dokodemo-door" },
  { value: "socks", label: "SOCKS" },
  { value: "http", label: "HTTP" },
  { value: "wireguard", label: "WireGuard" },
  { value: "hysteria2", label: "Hysteria2" },
  { value: "tuic", label: "TUIC" },
];

const transportOptions = [
  { value: "tcp", label: "TCP (RAW)" },
  { value: "mkcp", label: "mKCP" },
  { value: "ws", label: "WebSocket" },
  { value: "grpc", label: "gRPC" },
  { value: "httpupgrade", label: "HttpUpgrade" },
  { value: "xhttp", label: "XHTTP" },
  { value: "h2", label: "HTTP/2" },
  { value: "quic", label: "QUIC" },
  { value: "udp", label: "UDP" },
];

const authOptions = [
  { value: "none", labelKey: "inbounds.options.authNone" },
  { value: "password", labelKey: "inbounds.options.authPassword" },
  { value: "tls", labelKey: "inbounds.options.authTls" },
];

const cipherOptions = [
  { value: "none", labelKey: "inbounds.options.cipherNone" },
  { value: "aes-128-gcm", labelKey: "inbounds.options.cipherAes" },
  { value: "chacha20-poly1305", labelKey: "inbounds.options.cipherChaCha" },
  { value: "x25519", labelKey: "inbounds.options.cipherX25519" },
  { value: "ml-kem-768", labelKey: "inbounds.options.cipherMlKem" },
];

const tlsVersionOptions = ["1.0", "1.1", "1.2", "1.3"];
const utlsOptions = ["chrome", "firefox", "safari", "ios", "android", "edge", "random"];
const echForceOptions = ["none", "force", "auto"];

const initialWizard: WizardState = {
  node_id: "",
  enabled: true,
  remark: "",
  protocol: "vless",
  listen_ip: "0.0.0.0",
  port: 443,
  total_traffic_gb: 0,
  expires_at: "",
  authentication: "none",
  client_id: "",
  client_secret: "",
  encryption: "none",
  decryption: "none",
  transport: "tcp",
  ws_path: "/ws",
  grpc_service: "xg",
  h2_path: "/",
  host: "",
  proxy_protocol: false,
  http_obfuscation: false,
  sockopt: false,
  external_proxy: false,
  security: "reality",
  tls_sni: "",
  tls_cipher_suites: "auto",
  tls_min_version: "1.2",
  tls_max_version: "1.3",
  tls_utls: "chrome",
  tls_alpn: "h3,h2,http/1.1",
  tls_allow_insecure: false,
  tls_reject_unknown_sni: false,
  tls_cert_mode: "path",
  tls_cert_file: "",
  tls_cert_content: "",
  tls_public_key_path: "",
  tls_private_key_path: "",
  tls_public_key_content: "",
  tls_private_key_content: "",
  tls_ocsp_stapling: 0,
  tls_ech_key: "",
  tls_ech_config: "",
  tls_ech_force_query: "none",
  reality_show: false,
  reality_xver: 0,
  reality_utls: "chrome",
  reality_dest: "",
  reality_server_name: "",
  reality_short_ids: "",
  reality_spiderx: "/",
  reality_private_key: "",
  reality_public_key: "",
  reality_mldsa_seed: "",
  reality_mldsa_verify: "",
  sniffing: true,
  fallbacks: "",
};

function generateKey(length = 24) {
  if (typeof crypto !== "undefined" && "getRandomValues" in crypto) {
    const bytes = new Uint8Array(length);
    crypto.getRandomValues(bytes);
    return Array.from(bytes, (byte) => byte.toString(16).padStart(2, "0"))
      .join("")
      .slice(0, length);
  }
  return Math.random().toString(36).slice(2, 2 + length);
}

function parseFallbacks(raw: string) {
  return raw
    .split("\n")
    .map((entry) => entry.trim())
    .filter(Boolean);
}

function parseCommaList(raw: string) {
  return raw
    .split(",")
    .map((entry) => entry.trim())
    .filter(Boolean);
}

function buildSettings(wizard: WizardState) {
  return {
    enabled: wizard.enabled,
    listen_ip: wizard.listen_ip,
    total_traffic_gb: wizard.total_traffic_gb,
    expires_at: wizard.expires_at || null,
    client: {
      authentication: wizard.authentication,
      id: wizard.client_id,
      secret: wizard.client_secret,
      encryption: wizard.encryption,
      decryption: wizard.decryption,
    },
    transport: {
      type: wizard.transport,
      ws: { path: wizard.ws_path, host: wizard.host },
      grpc: { service_name: wizard.grpc_service },
      h2: { path: wizard.h2_path },
    },
    security: {
      mode: wizard.security,
      tls: {
        sni: wizard.tls_sni,
        cipher_suites: parseCommaList(wizard.tls_cipher_suites),
        min_version: wizard.tls_min_version,
        max_version: wizard.tls_max_version,
        utls: wizard.tls_utls,
        alpn: parseCommaList(wizard.tls_alpn),
        allow_insecure: wizard.tls_allow_insecure,
        reject_unknown_sni: wizard.tls_reject_unknown_sni,
        cert: {
          mode: wizard.tls_cert_mode,
          file_path: wizard.tls_cert_file,
          content: wizard.tls_cert_content,
          public_key_path: wizard.tls_public_key_path,
          private_key_path: wizard.tls_private_key_path,
          public_key_content: wizard.tls_public_key_content,
          private_key_content: wizard.tls_private_key_content,
        },
        ocsp_stapling: wizard.tls_ocsp_stapling,
        ech: {
          key: wizard.tls_ech_key,
          config: wizard.tls_ech_config,
          force_query: wizard.tls_ech_force_query,
        },
      },
      reality: {
        show: wizard.reality_show,
        xver: wizard.reality_xver,
        utls: wizard.reality_utls,
        dest: wizard.reality_dest,
        server_name: wizard.reality_server_name,
        short_ids: parseCommaList(wizard.reality_short_ids),
        spiderx: wizard.reality_spiderx,
        private_key: wizard.reality_private_key,
        public_key: wizard.reality_public_key,
        mldsa65_seed: wizard.reality_mldsa_seed,
        mldsa65_verify: wizard.reality_mldsa_verify,
      },
    },
    fallbacks: parseFallbacks(wizard.fallbacks),
    toggles: {
      proxy_protocol: wizard.proxy_protocol,
      http_obfuscation: wizard.http_obfuscation,
      sockopt: wizard.sockopt,
      external_proxy: wizard.external_proxy,
      sniffing: wizard.sniffing,
    },
  };
}

export function InboundsPage({
  token,
  hasPermission,
}: {
  token: string;
  hasPermission: (permission: PermissionKey) => boolean;
}) {
  const { t } = useTranslation();
  const client = useClient(token);
  const canWriteInbounds = hasPermission("inbounds:write");
  const canApplyInbounds = hasPermission("inbounds:apply");
  const [wizard, setWizard] = useState(initialWizard);
  const [creating, setCreating] = useState(false);
  const [applyingInboundId, setApplyingInboundId] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const { data, error, setData } = useAsyncData(async () => client.listInbounds(), [token], mockInbounds);
  const { data: nodes, error: nodesError } = useAsyncData(
    async () => client.listNodes(),
    [token],
    [] as Node[],
  );

  useEffect(() => {
    if (!wizard.node_id && nodes.length > 0) {
      setWizard((previous) => ({ ...previous, node_id: nodes[0].id }));
    }
  }, [nodes, wizard.node_id]);

  useEffect(() => {
    const protocol = wizard.protocol;
    const desiredTransport =
      protocol === "wireguard"
        ? "udp"
        : protocol === "hysteria2" || protocol === "tuic"
          ? "quic"
          : undefined;
    if (desiredTransport && wizard.transport !== desiredTransport) {
      setWizard((previous) => ({ ...previous, transport: desiredTransport }));
    }
  }, [wizard.protocol, wizard.transport]);

  async function createInbound(event: FormEvent) {
    event.preventDefault();
    if (!canWriteInbounds) {
      setNotice(t("inbounds.notices.writeAccessDenied"));
      return;
    }
    if (!wizard.node_id) {
      setNotice(t("inbounds.notices.selectTargetNode"));
      return;
    }

    const settings = buildSettings(wizard);
    const inboundPayload = {
      node_id: wizard.node_id,
      name: wizard.remark.trim() || `${wizard.protocol}-${wizard.port}`,
      protocol: wizard.protocol,
      transport: wizard.transport,
      tls_mode: wizard.security,
      port: wizard.port,
      settings,
    };

    try {
      setCreating(true);
      const created = await client.createInbound(inboundPayload);
      setData([created, ...data]);
      setWizard((previous) => ({ ...initialWizard, node_id: previous.node_id }));
      setNotice(t("inbounds.notices.created"));
    } catch {
      const previewInbound = {
        id: `local-${Date.now()}`,
        ...inboundPayload,
      };
      setData([previewInbound, ...data]);
      setWizard((previous) => ({ ...initialWizard, node_id: previous.node_id }));
      setNotice(t("inbounds.notices.previewAdded"));
    } finally {
      setCreating(false);
    }
  }

  async function applyInbound(inboundId: string) {
    if (!canApplyInbounds) {
      setNotice(t("inbounds.notices.applyAccessDenied"));
      return;
    }

    try {
      setApplyingInboundId(inboundId);
      const response = await client.applyInbound(inboundId, "auto");
      setNotice(
        t("inbounds.notices.applied", {
          status: response.apply_result.status,
          core: response.apply_result.core ?? "auto",
        }),
      );
    } catch (requestError) {
      setNotice(requestError instanceof Error ? requestError.message : t("inbounds.notices.applyFailed"));
    } finally {
      setApplyingInboundId(null);
    }
  }

  function generateClientKeys() {
    setWizard((previous) => ({
      ...previous,
      client_id: generateKey(16),
      client_secret: generateKey(24),
    }));
  }

  function clearClientKeys() {
    setWizard((previous) => ({
      ...previous,
      client_id: "",
      client_secret: "",
    }));
  }

  function generateRealityKeys() {
    setWizard((previous) => ({
      ...previous,
      reality_private_key: generateKey(48),
      reality_public_key: generateKey(48),
      reality_short_ids: generateKey(8),
    }));
  }

  function clearRealityKeys() {
    setWizard((previous) => ({
      ...previous,
      reality_private_key: "",
      reality_public_key: "",
      reality_short_ids: "",
    }));
  }

  function generateEchCert() {
    setWizard((previous) => ({
      ...previous,
      tls_ech_key: generateKey(32),
      tls_ech_config: generateKey(32),
    }));
  }

  function clearEchCert() {
    setWizard((previous) => ({
      ...previous,
      tls_ech_key: "",
      tls_ech_config: "",
      tls_ech_force_query: "none",
    }));
  }

  function setCertFromPanel() {
    setWizard((previous) => ({
      ...previous,
      tls_cert_content: "-----BEGIN CERTIFICATE-----\n...\n-----END CERTIFICATE-----",
      tls_public_key_content: "-----BEGIN PUBLIC KEY-----\n...\n-----END PUBLIC KEY-----",
      tls_private_key_content: "-----BEGIN PRIVATE KEY-----\n...\n-----END PRIVATE KEY-----",
    }));
  }

  function generateMldsaSeed() {
    setWizard((previous) => ({
      ...previous,
      reality_mldsa_seed: generateKey(32),
      reality_mldsa_verify: generateKey(24),
    }));
  }

  function clearMldsaSeed() {
    setWizard((previous) => ({
      ...previous,
      reality_mldsa_seed: "",
      reality_mldsa_verify: "",
    }));
  }

  return (
    <div className="page-enter">
      <SectionTitle title={t("inbounds.title")} subtitle={t("inbounds.subtitle")} />
      {error ? <p className="error-text">{t("inbounds.notices.apiUnavailable")}</p> : null}
      {nodesError ? <p className="error-text">{t("inbounds.notices.nodesUnavailable")}</p> : null}
      {notice ? <p className="error-text">{notice}</p> : null}

      <div className="split-grid">
        <Card>
          <SectionTitle title={t("inbounds.wizard.title")} subtitle={t("inbounds.wizard.subtitle")} />
          <form className="inbound-form" onSubmit={createInbound}>
            <div className="inbound-section">
              <h4>{t("inbounds.sections.general")}</h4>
              <div className="inbound-grid">
                <label className="inline-toggle inbound-full">
                  <input
                    type="checkbox"
                    checked={wizard.enabled}
                    onChange={(event) => setWizard({ ...wizard, enabled: event.target.checked })}
                    disabled={!canWriteInbounds}
                  />
                  {t("inbounds.fields.enabled")}
                </label>
                <label>
                  {t("inbounds.fields.node")}
                  <select
                    className="xg-input"
                    value={wizard.node_id}
                    onChange={(event) => setWizard({ ...wizard, node_id: event.target.value })}
                    required
                    disabled={nodes.length === 0 || !canWriteInbounds}
                  >
                    {nodes.map((node) => (
                      <option key={node.id} value={node.id}>
                        {node.name}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  {t("inbounds.fields.remark")}
                  <input
                    className="xg-input"
                    value={wizard.remark}
                    onChange={(event) => setWizard({ ...wizard, remark: event.target.value })}
                    disabled={!canWriteInbounds}
                  />
                </label>
                <label>
                  {t("inbounds.fields.protocol")}
                  <select
                    className="xg-input"
                    value={wizard.protocol}
                    onChange={(event) => setWizard({ ...wizard, protocol: event.target.value })}
                    disabled={!canWriteInbounds}
                  >
                    {protocolOptions.map((option) => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  {t("inbounds.fields.listenIp")}
                  <input
                    className="xg-input"
                    value={wizard.listen_ip}
                    onChange={(event) => setWizard({ ...wizard, listen_ip: event.target.value })}
                    disabled={!canWriteInbounds}
                  />
                </label>
                <label>
                  {t("inbounds.fields.port")}
                  <input
                    className="xg-input"
                    type="number"
                    value={wizard.port}
                    onChange={(event) => setWizard({ ...wizard, port: Number(event.target.value) })}
                    disabled={!canWriteInbounds}
                  />
                </label>
                <label>
                  {t("inbounds.fields.totalTraffic")}
                  <input
                    className="xg-input"
                    type="number"
                    value={wizard.total_traffic_gb}
                    onChange={(event) => setWizard({ ...wizard, total_traffic_gb: Number(event.target.value) })}
                    disabled={!canWriteInbounds}
                  />
                </label>
                <label>
                  {t("inbounds.fields.expiration")}
                  <input
                    className="xg-input"
                    type="date"
                    value={wizard.expires_at}
                    onChange={(event) => setWizard({ ...wizard, expires_at: event.target.value })}
                    disabled={!canWriteInbounds}
                  />
                </label>
              </div>
            </div>

            <details className="inbound-section" open>
              <summary>{t("inbounds.sections.client")}</summary>
              <div className="inbound-grid">
                <label>
                  {t("inbounds.fields.authentication")}
                  <select
                    className="xg-input"
                    value={wizard.authentication}
                    onChange={(event) => setWizard({ ...wizard, authentication: event.target.value })}
                    disabled={!canWriteInbounds}
                  >
                    {authOptions.map((option) => (
                      <option key={option.value} value={option.value}>
                        {t(option.labelKey)}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  {t("inbounds.fields.clientId")}
                  <input
                    className="xg-input"
                    value={wizard.client_id}
                    onChange={(event) => setWizard({ ...wizard, client_id: event.target.value })}
                    disabled={!canWriteInbounds}
                  />
                </label>
                <label>
                  {t("inbounds.fields.clientSecret")}
                  <input
                    className="xg-input"
                    value={wizard.client_secret}
                    onChange={(event) => setWizard({ ...wizard, client_secret: event.target.value })}
                    disabled={!canWriteInbounds}
                  />
                </label>
                <label>
                  {t("inbounds.fields.decryption")}
                  <select
                    className="xg-input"
                    value={wizard.decryption}
                    onChange={(event) => setWizard({ ...wizard, decryption: event.target.value })}
                    disabled={!canWriteInbounds}
                  >
                    {cipherOptions.map((option) => (
                      <option key={option.value} value={option.value}>
                        {t(option.labelKey)}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  {t("inbounds.fields.encryption")}
                  <select
                    className="xg-input"
                    value={wizard.encryption}
                    onChange={(event) => setWizard({ ...wizard, encryption: event.target.value })}
                    disabled={!canWriteInbounds}
                  >
                    {cipherOptions.map((option) => (
                      <option key={option.value} value={option.value}>
                        {t(option.labelKey)}
                      </option>
                    ))}
                  </select>
                </label>
                <div className="inbound-actions inbound-full">
                  <Button type="button" tone="ghost" onClick={generateClientKeys} disabled={!canWriteInbounds}>
                    {t("inbounds.buttons.generateKeys")}
                  </Button>
                  <Button type="button" tone="ghost" onClick={clearClientKeys} disabled={!canWriteInbounds}>
                    {t("inbounds.buttons.clearKeys")}
                  </Button>
                </div>
                <label className="inbound-full">
                  {t("inbounds.fields.fallbacks")}
                  <textarea
                    className="xg-input"
                    rows={3}
                    value={wizard.fallbacks}
                    onChange={(event) => setWizard({ ...wizard, fallbacks: event.target.value })}
                    disabled={!canWriteInbounds}
                  />
                  <small className="inbound-help">{t("inbounds.help.fallbacks")}</small>
                </label>
              </div>
            </details>

            <details className="inbound-section" open>
              <summary>{t("inbounds.sections.transport")}</summary>
              <div className="inbound-grid">
                <label>
                  {t("inbounds.fields.transport")}
                  <select
                    className="xg-input"
                    value={wizard.transport}
                    onChange={(event) => setWizard({ ...wizard, transport: event.target.value })}
                    disabled={!canWriteInbounds}
                  >
                    {transportOptions.map((option) => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  {t("inbounds.fields.host")}
                  <input
                    className="xg-input"
                    value={wizard.host}
                    onChange={(event) => setWizard({ ...wizard, host: event.target.value })}
                    disabled={!canWriteInbounds}
                  />
                </label>
                <label>
                  {t("inbounds.fields.wsPath")}
                  <input
                    className="xg-input"
                    value={wizard.ws_path}
                    onChange={(event) => setWizard({ ...wizard, ws_path: event.target.value })}
                    disabled={!canWriteInbounds}
                  />
                </label>
                <label>
                  {t("inbounds.fields.grpcService")}
                  <input
                    className="xg-input"
                    value={wizard.grpc_service}
                    onChange={(event) => setWizard({ ...wizard, grpc_service: event.target.value })}
                    disabled={!canWriteInbounds}
                  />
                </label>
                <label>
                  {t("inbounds.fields.http2Path")}
                  <input
                    className="xg-input"
                    value={wizard.h2_path}
                    onChange={(event) => setWizard({ ...wizard, h2_path: event.target.value })}
                    disabled={!canWriteInbounds}
                  />
                </label>
                <div className="inbound-toggle-grid inbound-full">
                  <label className="inline-toggle">
                    <input
                      type="checkbox"
                      checked={wizard.proxy_protocol}
                      onChange={(event) => setWizard({ ...wizard, proxy_protocol: event.target.checked })}
                      disabled={!canWriteInbounds}
                    />
                    {t("inbounds.fields.proxyProtocol")}
                  </label>
                  <label className="inline-toggle">
                    <input
                      type="checkbox"
                      checked={wizard.http_obfuscation}
                      onChange={(event) => setWizard({ ...wizard, http_obfuscation: event.target.checked })}
                      disabled={!canWriteInbounds}
                    />
                    {t("inbounds.fields.httpObfuscation")}
                  </label>
                  <label className="inline-toggle">
                    <input
                      type="checkbox"
                      checked={wizard.sockopt}
                      onChange={(event) => setWizard({ ...wizard, sockopt: event.target.checked })}
                      disabled={!canWriteInbounds}
                    />
                    {t("inbounds.fields.sockopt")}
                  </label>
                  <label className="inline-toggle">
                    <input
                      type="checkbox"
                      checked={wizard.external_proxy}
                      onChange={(event) => setWizard({ ...wizard, external_proxy: event.target.checked })}
                      disabled={!canWriteInbounds}
                    />
                    {t("inbounds.fields.externalProxy")}
                  </label>
                </div>
              </div>
            </details>

            <details className="inbound-section" open>
              <summary>{t("inbounds.sections.security")}</summary>
              <div className="inbound-grid">
                <div className="inbound-full">
                  <div className="inbound-segment">
                    {(["none", "tls", "reality"] as const).map((mode) => (
                      <button
                        key={mode}
                        type="button"
                        className={wizard.security === mode ? "is-active" : ""}
                        onClick={() => setWizard({ ...wizard, security: mode })}
                        disabled={!canWriteInbounds}
                      >
                        {t(`inbounds.options.security${mode.charAt(0).toUpperCase()}${mode.slice(1)}`)}
                      </button>
                    ))}
                  </div>
                </div>

                {wizard.security === "tls" ? (
                  <>
                    <label>
                      {t("inbounds.fields.tlsSni")}
                      <input
                        className="xg-input"
                        value={wizard.tls_sni}
                        onChange={(event) => setWizard({ ...wizard, tls_sni: event.target.value })}
                        disabled={!canWriteInbounds}
                      />
                    </label>
                    <label>
                      {t("inbounds.fields.tlsCipherSuites")}
                      <input
                        className="xg-input"
                        value={wizard.tls_cipher_suites}
                        onChange={(event) => setWizard({ ...wizard, tls_cipher_suites: event.target.value })}
                        disabled={!canWriteInbounds}
                      />
                      <small className="inbound-help">{t("inbounds.help.tlsCipherSuites")}</small>
                    </label>
                    <label>
                      {t("inbounds.fields.tlsMinVersion")}
                      <select
                        className="xg-input"
                        value={wizard.tls_min_version}
                        onChange={(event) => setWizard({ ...wizard, tls_min_version: event.target.value })}
                        disabled={!canWriteInbounds}
                      >
                        {tlsVersionOptions.map((version) => (
                          <option key={version} value={version}>
                            {version}
                          </option>
                        ))}
                      </select>
                    </label>
                    <label>
                      {t("inbounds.fields.tlsMaxVersion")}
                      <select
                        className="xg-input"
                        value={wizard.tls_max_version}
                        onChange={(event) => setWizard({ ...wizard, tls_max_version: event.target.value })}
                        disabled={!canWriteInbounds}
                      >
                        {tlsVersionOptions.map((version) => (
                          <option key={version} value={version}>
                            {version}
                          </option>
                        ))}
                      </select>
                    </label>
                    <label>
                      {t("inbounds.fields.tlsUtls")}
                      <select
                        className="xg-input"
                        value={wizard.tls_utls}
                        onChange={(event) => setWizard({ ...wizard, tls_utls: event.target.value })}
                        disabled={!canWriteInbounds}
                      >
                        {utlsOptions.map((value) => (
                          <option key={value} value={value}>
                            {value}
                          </option>
                        ))}
                      </select>
                    </label>
                    <label>
                      {t("inbounds.fields.tlsAlpn")}
                      <input
                        className="xg-input"
                        value={wizard.tls_alpn}
                        onChange={(event) => setWizard({ ...wizard, tls_alpn: event.target.value })}
                        disabled={!canWriteInbounds}
                      />
                      <small className="inbound-help">{t("inbounds.help.alpn")}</small>
                    </label>
                    <div className="inbound-toggle-grid inbound-full">
                      <label className="inline-toggle">
                        <input
                          type="checkbox"
                          checked={wizard.tls_allow_insecure}
                          onChange={(event) => setWizard({ ...wizard, tls_allow_insecure: event.target.checked })}
                          disabled={!canWriteInbounds}
                        />
                        {t("inbounds.fields.tlsAllowInsecure")}
                      </label>
                      <label className="inline-toggle">
                        <input
                          type="checkbox"
                          checked={wizard.tls_reject_unknown_sni}
                          onChange={(event) => setWizard({ ...wizard, tls_reject_unknown_sni: event.target.checked })}
                          disabled={!canWriteInbounds}
                        />
                        {t("inbounds.fields.tlsRejectUnknownSni")}
                      </label>
                    </div>
                    <div className="inbound-full">
                      <div className="inbound-segment">
                        {(["path", "content"] as const).map((mode) => (
                          <button
                            key={mode}
                            type="button"
                            className={wizard.tls_cert_mode === mode ? "is-active" : ""}
                            onClick={() => setWizard({ ...wizard, tls_cert_mode: mode })}
                            disabled={!canWriteInbounds}
                          >
                            {t(`inbounds.options.certMode${mode === "path" ? "Path" : "Content"}`)}
                          </button>
                        ))}
                      </div>
                    </div>
                    {wizard.tls_cert_mode === "path" ? (
                      <>
                        <label>
                          {t("inbounds.fields.tlsCertFile")}
                          <input
                            className="xg-input"
                            value={wizard.tls_cert_file}
                            onChange={(event) => setWizard({ ...wizard, tls_cert_file: event.target.value })}
                            disabled={!canWriteInbounds}
                          />
                        </label>
                        <label>
                          {t("inbounds.fields.tlsPublicKeyPath")}
                          <input
                            className="xg-input"
                            value={wizard.tls_public_key_path}
                            onChange={(event) => setWizard({ ...wizard, tls_public_key_path: event.target.value })}
                            disabled={!canWriteInbounds}
                          />
                        </label>
                        <label>
                          {t("inbounds.fields.tlsPrivateKeyPath")}
                          <input
                            className="xg-input"
                            value={wizard.tls_private_key_path}
                            onChange={(event) => setWizard({ ...wizard, tls_private_key_path: event.target.value })}
                            disabled={!canWriteInbounds}
                          />
                        </label>
                      </>
                    ) : (
                      <>
                        <label className="inbound-full">
                          {t("inbounds.fields.tlsCertContent")}
                          <textarea
                            className="xg-input"
                            rows={3}
                            value={wizard.tls_cert_content}
                            onChange={(event) => setWizard({ ...wizard, tls_cert_content: event.target.value })}
                            disabled={!canWriteInbounds}
                          />
                        </label>
                        <label>
                          {t("inbounds.fields.tlsPublicKeyContent")}
                          <textarea
                            className="xg-input"
                            rows={2}
                            value={wizard.tls_public_key_content}
                            onChange={(event) => setWizard({ ...wizard, tls_public_key_content: event.target.value })}
                            disabled={!canWriteInbounds}
                          />
                        </label>
                        <label>
                          {t("inbounds.fields.tlsPrivateKeyContent")}
                          <textarea
                            className="xg-input"
                            rows={2}
                            value={wizard.tls_private_key_content}
                            onChange={(event) => setWizard({ ...wizard, tls_private_key_content: event.target.value })}
                            disabled={!canWriteInbounds}
                          />
                        </label>
                        <div className="inbound-actions inbound-full">
                          <Button
                            type="button"
                            tone="ghost"
                            onClick={setCertFromPanel}
                            disabled={!canWriteInbounds}
                          >
                            {t("inbounds.buttons.setCertFromPanel")}
                          </Button>
                        </div>
                      </>
                    )}
                    <label>
                      {t("inbounds.fields.tlsOcsp")}
                      <input
                        className="xg-input"
                        type="number"
                        value={wizard.tls_ocsp_stapling}
                        onChange={(event) => setWizard({ ...wizard, tls_ocsp_stapling: Number(event.target.value) })}
                        disabled={!canWriteInbounds}
                      />
                    </label>
                    <label>
                      {t("inbounds.fields.tlsEchKey")}
                      <input
                        className="xg-input"
                        value={wizard.tls_ech_key}
                        onChange={(event) => setWizard({ ...wizard, tls_ech_key: event.target.value })}
                        disabled={!canWriteInbounds}
                      />
                    </label>
                    <label>
                      {t("inbounds.fields.tlsEchConfig")}
                      <input
                        className="xg-input"
                        value={wizard.tls_ech_config}
                        onChange={(event) => setWizard({ ...wizard, tls_ech_config: event.target.value })}
                        disabled={!canWriteInbounds}
                      />
                    </label>
                    <label>
                      {t("inbounds.fields.tlsEchForceQuery")}
                      <select
                        className="xg-input"
                        value={wizard.tls_ech_force_query}
                        onChange={(event) => setWizard({ ...wizard, tls_ech_force_query: event.target.value })}
                        disabled={!canWriteInbounds}
                      >
                        {echForceOptions.map((option) => (
                          <option key={option} value={option}>
                            {option}
                          </option>
                        ))}
                      </select>
                    </label>
                    <div className="inbound-actions inbound-full">
                      <Button type="button" tone="ghost" onClick={generateEchCert} disabled={!canWriteInbounds}>
                        {t("inbounds.buttons.getNewEch")}
                      </Button>
                      <Button type="button" tone="ghost" onClick={clearEchCert} disabled={!canWriteInbounds}>
                        {t("inbounds.buttons.clear")}
                      </Button>
                    </div>
                  </>
                ) : null}

                {wizard.security === "reality" ? (
                  <>
                    <label className="inline-toggle inbound-full">
                      <input
                        type="checkbox"
                        checked={wizard.reality_show}
                        onChange={(event) => setWizard({ ...wizard, reality_show: event.target.checked })}
                        disabled={!canWriteInbounds}
                      />
                      {t("inbounds.fields.realityShow")}
                    </label>
                    <label>
                      {t("inbounds.fields.realityXver")}
                      <input
                        className="xg-input"
                        type="number"
                        value={wizard.reality_xver}
                        onChange={(event) => setWizard({ ...wizard, reality_xver: Number(event.target.value) })}
                        disabled={!canWriteInbounds}
                      />
                    </label>
                    <label>
                      {t("inbounds.fields.realityUtls")}
                      <select
                        className="xg-input"
                        value={wizard.reality_utls}
                        onChange={(event) => setWizard({ ...wizard, reality_utls: event.target.value })}
                        disabled={!canWriteInbounds}
                      >
                        {utlsOptions.map((value) => (
                          <option key={value} value={value}>
                            {value}
                          </option>
                        ))}
                      </select>
                    </label>
                    <label>
                      {t("inbounds.fields.realityDest")}
                      <input
                        className="xg-input"
                        value={wizard.reality_dest}
                        onChange={(event) => setWizard({ ...wizard, reality_dest: event.target.value })}
                        disabled={!canWriteInbounds}
                      />
                    </label>
                    <label>
                      {t("inbounds.fields.realityServerName")}
                      <input
                        className="xg-input"
                        value={wizard.reality_server_name}
                        onChange={(event) => setWizard({ ...wizard, reality_server_name: event.target.value })}
                        disabled={!canWriteInbounds}
                      />
                    </label>
                    <label>
                      {t("inbounds.fields.realityShortIds")}
                      <input
                        className="xg-input"
                        value={wizard.reality_short_ids}
                        onChange={(event) => setWizard({ ...wizard, reality_short_ids: event.target.value })}
                        disabled={!canWriteInbounds}
                      />
                      <small className="inbound-help">{t("inbounds.help.shortIds")}</small>
                    </label>
                    <label>
                      {t("inbounds.fields.realitySpiderX")}
                      <input
                        className="xg-input"
                        value={wizard.reality_spiderx}
                        onChange={(event) => setWizard({ ...wizard, reality_spiderx: event.target.value })}
                        disabled={!canWriteInbounds}
                      />
                    </label>
                    <label>
                      {t("inbounds.fields.realityPrivateKey")}
                      <input
                        className="xg-input"
                        value={wizard.reality_private_key}
                        onChange={(event) => setWizard({ ...wizard, reality_private_key: event.target.value })}
                        disabled={!canWriteInbounds}
                      />
                    </label>
                    <label>
                      {t("inbounds.fields.realityPublicKey")}
                      <input
                        className="xg-input"
                        value={wizard.reality_public_key}
                        onChange={(event) => setWizard({ ...wizard, reality_public_key: event.target.value })}
                        disabled={!canWriteInbounds}
                      />
                    </label>
                    <div className="inbound-actions inbound-full">
                      <Button type="button" tone="ghost" onClick={generateRealityKeys} disabled={!canWriteInbounds}>
                        {t("inbounds.buttons.getNewCert")}
                      </Button>
                      <Button type="button" tone="ghost" onClick={clearRealityKeys} disabled={!canWriteInbounds}>
                        {t("inbounds.buttons.clear")}
                      </Button>
                    </div>
                    <label>
                      {t("inbounds.fields.realityMldsaSeed")}
                      <input
                        className="xg-input"
                        value={wizard.reality_mldsa_seed}
                        onChange={(event) => setWizard({ ...wizard, reality_mldsa_seed: event.target.value })}
                        disabled={!canWriteInbounds}
                      />
                    </label>
                    <label>
                      {t("inbounds.fields.realityMldsaVerify")}
                      <input
                        className="xg-input"
                        value={wizard.reality_mldsa_verify}
                        onChange={(event) => setWizard({ ...wizard, reality_mldsa_verify: event.target.value })}
                        disabled={!canWriteInbounds}
                      />
                    </label>
                    <div className="inbound-actions inbound-full">
                      <Button type="button" tone="ghost" onClick={generateMldsaSeed} disabled={!canWriteInbounds}>
                        {t("inbounds.buttons.getNewSeed")}
                      </Button>
                      <Button type="button" tone="ghost" onClick={clearMldsaSeed} disabled={!canWriteInbounds}>
                        {t("inbounds.buttons.clear")}
                      </Button>
                    </div>
                  </>
                ) : null}
              </div>
            </details>

            <details className="inbound-section">
              <summary>{t("inbounds.sections.sniffing")}</summary>
              <div className="inbound-grid">
                <label className="inline-toggle">
                  <input
                    type="checkbox"
                    checked={wizard.sniffing}
                    onChange={(event) => setWizard({ ...wizard, sniffing: event.target.checked })}
                    disabled={!canWriteInbounds}
                  />
                  {t("inbounds.fields.sniffing")}
                </label>
              </div>
            </details>

            <Button type="submit" disabled={creating || nodes.length === 0 || !canWriteInbounds}>
              {creating ? t("inbounds.buttons.creating") : t("inbounds.buttons.create")}
            </Button>
          </form>
          {!canWriteInbounds ? <p className="error-text">{t("inbounds.notices.writeAccessDenied")}</p> : null}
        </Card>

        <Card>
          <SectionTitle title={t("inbounds.list.title")} subtitle={t("inbounds.list.subtitle")} />
          <div className="xg-table-wrap">
            <table className="xg-table">
              <thead>
                <tr>
                  <th>{t("inbounds.columns.name")}</th>
                  <th>{t("inbounds.columns.protocol")}</th>
                  <th>{t("inbounds.columns.port")}</th>
                  <th>{t("inbounds.columns.transport")}</th>
                  <th>{t("inbounds.columns.tls")}</th>
                  <th>{t("inbounds.columns.actions")}</th>
                </tr>
              </thead>
              <tbody>
                {data.map((inbound) => (
                  <tr key={inbound.id}>
                    <td>{inbound.name}</td>
                    <td>
                      <Chip label={inbound.protocol} />
                    </td>
                    <td>{inbound.port}</td>
                    <td>{inbound.transport}</td>
                    <td>{inbound.tls_mode}</td>
                    <td>
                      <Button
                        tone="ghost"
                        onClick={() => applyInbound(inbound.id)}
                        disabled={applyingInboundId === inbound.id || inbound.id.startsWith("local-") || !canApplyInbounds}
                      >
                        {applyingInboundId === inbound.id ? t("inbounds.buttons.applying") : t("inbounds.buttons.apply")}
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      </div>
    </div>
  );
}
