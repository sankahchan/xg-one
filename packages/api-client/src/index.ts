export type User = {
  id: string;
  username: string;
  email?: string | null;
  status: string;
  quota_bytes: number;
  used_bytes: number;
  tags: string[];
};

export type Node = {
  id: string;
  name: string;
  host: string;
  status: string;
  cores: Array<{ core_type: string; version: string }>;
};

export type Inbound = {
  id: string;
  node_id: string;
  name: string;
  protocol: string;
  transport: string;
  tls_mode: string;
  port: number;
  settings?: Record<string, unknown>;
};

export type InboundApplyResponse = {
  validation: { ok: boolean; errors?: string[] };
  apply_result: { status: string; core?: string; bundle_hash?: string };
  signature: string;
  signed_payload: Record<string, unknown>;
};

export type Profile = {
  id: string;
  name: string;
  core_type: string;
  protocol: string;
  preset_key: string;
};

export type NodeTrustState = {
  node_id: string;
  node_name: string;
  pinned_fingerprint?: string | null;
  last_rotated_at?: string | null;
  agent_reachable: boolean;
  agent_fingerprint?: string | null;
  agent_serial?: string | null;
  agent_not_after?: string | null;
  message?: string | null;
};

export type NodeTrustRotateResult = {
  node_id: string;
  previous_fingerprint?: string | null;
  new_fingerprint: string;
  agent_serial: string;
  agent_not_after: string;
  rotated_at: string;
};

export type RbacRole = {
  id: string;
  name: string;
  description: string;
  is_system: boolean;
  permissions: string[];
};

export type RbacAdmin = {
  id: string;
  username: string;
  is_active: boolean;
  roles: Array<{ id: string; name: string }>;
};

export type CurrentAdmin = {
  id: string;
  username: string;
  is_active: boolean;
  roles: string[];
  permissions: string[];
};

export type AuthStatus = {
  username: string;
  totp_enabled: boolean;
};

export type AdminSessionRecord = {
  id: string;
  user_agent?: string | null;
  ip_address?: string | null;
  created_at: string;
  last_seen_at: string;
  expires_at: string;
  revoked_at?: string | null;
  is_current: boolean;
};

export type BackupSnapshot = {
  version: number;
  created_at: string;
  profiles: Array<Record<string, unknown>>;
  users: Array<Record<string, unknown>>;
  nodes: Array<Record<string, unknown>>;
  inbounds: Array<Record<string, unknown>>;
  assignments: Array<Record<string, unknown>>;
  subscriptions: Array<Record<string, unknown>>;
};

export type BackupImportPreview = {
  profiles_total: number;
  users_total: number;
  nodes_total: number;
  inbounds_total: number;
  assignments_total: number;
  subscriptions_total: number;
  warnings: string[];
};

export type BackupImportApplyResult = {
  mode: "merge" | "replace";
  profiles_created: number;
  profiles_updated: number;
  users_created: number;
  users_updated: number;
  nodes_created: number;
  nodes_updated: number;
  inbounds_created: number;
  inbounds_updated: number;
  assignments_created: number;
  assignments_updated: number;
  subscriptions_created: number;
  subscriptions_updated: number;
  warnings: string[];
};

export type ImportSource = "marzban" | "3x-ui";
export type ImportConflictStrategy = "skip" | "renumber" | "overwrite";

export type ImportRequest = {
  payload: Record<string, unknown>;
  default_node_name: string;
  default_node_host: string;
  conflict_strategy?: ImportConflictStrategy;
  create_missing_inbounds?: boolean;
  protocol_inbound_map?: Record<string, string>;
};

export type ImportPreviewResponse = {
  summary: {
    source: ImportSource;
    users_total: number;
    inbounds_total: number;
    subscriptions_hint: number;
    assignable_relations: number;
    warnings: string[];
  };
  sample_users: Array<Record<string, unknown>>;
  sample_inbounds: Array<Record<string, unknown>>;
  detected_protocols: string[];
  available_inbounds: Array<{
    id: string;
    name: string;
    protocol: string;
    port: number;
  }>;
  suggested_protocol_map: Record<string, string>;
  port_conflicts: string[];
};

export type ImportApplyResponse = {
  source: ImportSource;
  node_id: string;
  users_created: number;
  users_updated: number;
  inbounds_created: number;
  inbounds_overwritten: number;
  inbounds_renumbered: number;
  inbounds_skipped: number;
  assignments_created: number;
  subscriptions_created: number;
  warnings: string[];
};

export type SubscriptionRecord = {
  id: string;
  user_id: string;
  username: string;
  token: string;
  formats_enabled: string[];
  revoked_at?: string | null;
  updated_at: string;
  urls: string[];
};

export type SubscriptionWriteResult = {
  id: string;
  user_id: string;
  token: string;
  formats_enabled: string[];
  revoked_at?: string | null;
};

export class XGOneClient {
  constructor(private readonly baseUrl: string, private token?: string) {}

  setToken(token: string) {
    this.token = token;
  }

  private async request<T>(path: string, init?: RequestInit): Promise<T> {
    const response = await fetch(`${this.baseUrl}${path}`, {
      ...init,
      headers: {
        "Content-Type": "application/json",
        ...(this.token ? { Authorization: `Bearer ${this.token}` } : {}),
        ...(init?.headers ?? {}),
      },
    });

    const raw = await response.text();

    if (!response.ok) {
      let message = raw || `Request failed: ${response.status}`;
      if (raw) {
        try {
          const parsed = JSON.parse(raw) as { detail?: unknown; message?: unknown };
          if (typeof parsed.detail === "string") {
            message = parsed.detail;
          } else if (typeof parsed.message === "string") {
            message = parsed.message;
          }
        } catch {
          // Response was not JSON. Keep plain text body as error message.
        }
      }
      throw new Error(message);
    }

    if (response.status === 204) {
      return undefined as T;
    }

    if (!raw) {
      return undefined as T;
    }

    return JSON.parse(raw) as T;
  }

  login(username: string, password: string, otp?: string) {
    return this.request<{ access_token: string; refresh_token: string }>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password, otp }),
    });
  }

  refresh(refreshToken: string) {
    return this.request<{ access_token: string; refresh_token: string }>("/auth/refresh", {
      method: "POST",
      body: JSON.stringify({ refresh_token: refreshToken }),
    });
  }

  getCurrentAdmin() {
    return this.request<CurrentAdmin>("/auth/me");
  }

  verifyTotp(otp: string) {
    return this.request<AuthStatus>("/auth/totp/verify", {
      method: "POST",
      body: JSON.stringify({ otp }),
    });
  }

  listAdminSessions(includeRevoked = true, limit = 100) {
    const params = new URLSearchParams();
    params.set("include_revoked", includeRevoked ? "true" : "false");
    params.set("limit", String(limit));
    return this.request<AdminSessionRecord[]>(`/auth/sessions?${params.toString()}`);
  }

  revokeAdminSession(sessionId: string) {
    return this.request<{ message: string }>(`/auth/sessions/${sessionId}/revoke`, {
      method: "POST",
    });
  }

  revokeAllAdminSessions(keepCurrent = true) {
    return this.request<{ revoked_count: number; message: string }>("/auth/sessions/revoke-all", {
      method: "POST",
      body: JSON.stringify({ keep_current: keepCurrent }),
    });
  }

  logout(refreshToken: string) {
    return this.request<{ message: string }>("/auth/logout", {
      method: "POST",
      body: JSON.stringify({ refresh_token: refreshToken }),
    });
  }

  listUsers(search = "") {
    const params = new URLSearchParams();
    if (search) params.set("search", search);
    return this.request<{ total: number; items: User[] }>(`/users?${params.toString()}`);
  }

  createUser(payload: Omit<User, "id">) {
    return this.request<User>("/users", { method: "POST", body: JSON.stringify(payload) });
  }

  listNodes() {
    return this.request<Node[]>("/nodes");
  }

  listInbounds() {
    return this.request<Inbound[]>("/inbounds");
  }

  createInbound(payload: Omit<Inbound, "id">) {
    return this.request<Inbound>("/inbounds", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  applyInbound(inboundId: string, coreType = "auto") {
    const params = new URLSearchParams();
    params.set("core_type", coreType);
    return this.request<InboundApplyResponse>(`/inbounds/${inboundId}/apply?${params.toString()}`, {
      method: "POST",
    });
  }

  listProfiles() {
    return this.request<Profile[]>("/profiles");
  }

  listAudit() {
    return this.request<Array<Record<string, unknown>>>("/audit");
  }

  exportBackup() {
    return this.request<BackupSnapshot>("/backup/export");
  }

  previewBackupImport(snapshot: Record<string, unknown>) {
    return this.request<BackupImportPreview>("/backup/import/preview", {
      method: "POST",
      body: JSON.stringify({ snapshot }),
    });
  }

  applyBackupImport(snapshot: Record<string, unknown>, mode: "merge" | "replace" = "merge") {
    return this.request<BackupImportApplyResult>("/backup/import/apply", {
      method: "POST",
      body: JSON.stringify({ snapshot, mode }),
    });
  }

  getNodeTrust(nodeId: string) {
    return this.request<NodeTrustState>(`/nodes/${nodeId}/trust`);
  }

  rotateNodeTrust(nodeId: string, validityDays = 30) {
    return this.request<NodeTrustRotateResult>(`/nodes/${nodeId}/trust/rotate`, {
      method: "POST",
      body: JSON.stringify({ validity_days: validityDays }),
    });
  }

  listRbacRoles() {
    return this.request<RbacRole[]>("/rbac/roles");
  }

  listRbacAdmins() {
    return this.request<RbacAdmin[]>("/rbac/admins");
  }

  updateAdminRoles(adminId: string, roleIds: string[]) {
    return this.request<RbacAdmin>(`/rbac/admins/${adminId}/roles`, {
      method: "PATCH",
      body: JSON.stringify({ role_ids: roleIds }),
    });
  }

  previewImport(source: ImportSource, payload: ImportRequest) {
    return this.request<ImportPreviewResponse>(`/import/${source}/preview`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  applyImport(source: ImportSource, payload: ImportRequest) {
    return this.request<ImportApplyResponse>(`/import/${source}/apply`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  listSubscriptions(includeRevoked = true) {
    return this.request<SubscriptionRecord[]>(`/subscriptions?include_revoked=${includeRevoked}`);
  }

  createOrRotateSubscription(payload: { user_id: string; formats_enabled: string[] }) {
    return this.request<SubscriptionWriteResult>("/subscriptions", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  revokeSubscription(userId: string) {
    return this.request<{ message: string }>(`/subscriptions/${userId}/revoke`, { method: "POST" });
  }
}
