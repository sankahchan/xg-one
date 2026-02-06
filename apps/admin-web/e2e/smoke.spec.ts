import { expect, test, type Page } from "@playwright/test";

const users = [
  {
    id: "u-1",
    username: "alpha",
    email: "alpha@example.com",
    status: "active",
    quota_bytes: 120_000_000_000,
    used_bytes: 63_000_000_000,
    tags: ["premium"],
  },
  {
    id: "u-2",
    username: "beta",
    email: "beta@example.com",
    status: "suspended",
    quota_bytes: 50_000_000_000,
    used_bytes: 46_000_000_000,
    tags: ["trial"],
  },
];

const nodes = [
  {
    id: "n-1",
    name: "sg-edge-1",
    host: "10.30.0.2",
    status: "online",
    cores: [
      { core_type: "xray", version: "1.8.24" },
      { core_type: "singbox", version: "1.10.2" },
    ],
  },
];

const inbounds = [
  {
    id: "i-1",
    node_id: "n-1",
    name: "reality-main",
    protocol: "vless",
    transport: "tcp",
    tls_mode: "reality",
    port: 443,
    settings: {},
  },
];

const subscriptions = [
  {
    id: "s-1",
    user_id: "u-1",
    username: "alpha",
    token: "alpha-token",
    formats_enabled: ["v2rayn", "clash"],
    revoked_at: null,
    updated_at: new Date().toISOString(),
    urls: ["https://example.com/sub/alpha-token"],
  },
];

const useMockApi = process.env.E2E_MOCK_API !== "false";
const fullPermissions = [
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
];

function jsonHeaders() {
  return { "content-type": "application/json" };
}

test.beforeEach(async ({ page }) => {
  if (!useMockApi) {
    return;
  }
  await page.route("**/api/v1/**", async (route) => {
    const request = route.request();
    const url = new URL(request.url());
    const path = url.pathname.replace("/api/v1", "");
    const method = request.method();

    if (method === "POST" && path === "/auth/login") {
      await route.fulfill({
        status: 200,
        headers: jsonHeaders(),
        body: JSON.stringify({
          access_token: "e2e-access-token",
          refresh_token: "e2e-refresh-token",
          token_type: "bearer",
        }),
      });
      return;
    }
    if (method === "GET" && path === "/auth/me") {
      await route.fulfill({
        status: 200,
        headers: jsonHeaders(),
        body: JSON.stringify({
          id: "a-1",
          username: "xgadmin",
          is_active: true,
          roles: ["owner"],
          permissions: fullPermissions,
        }),
      });
      return;
    }
    if (method === "POST" && path === "/auth/logout") {
      await route.fulfill({ status: 200, headers: jsonHeaders(), body: JSON.stringify({ message: "ok" }) });
      return;
    }
    if (method === "POST" && path === "/auth/refresh") {
      await route.fulfill({
        status: 200,
        headers: jsonHeaders(),
        body: JSON.stringify({
          access_token: "e2e-access-token-next",
          refresh_token: "e2e-refresh-token-next",
          token_type: "bearer",
        }),
      });
      return;
    }
    if (method === "GET" && path === "/users") {
      await route.fulfill({ status: 200, headers: jsonHeaders(), body: JSON.stringify({ total: users.length, items: users }) });
      return;
    }
    if (method === "GET" && path === "/nodes") {
      await route.fulfill({ status: 200, headers: jsonHeaders(), body: JSON.stringify(nodes) });
      return;
    }
    if (method === "GET" && path === "/inbounds") {
      await route.fulfill({ status: 200, headers: jsonHeaders(), body: JSON.stringify(inbounds) });
      return;
    }
    if (method === "POST" && path === "/inbounds") {
      const payload = request.postDataJSON() as Record<string, unknown>;
      await route.fulfill({
        status: 201,
        headers: jsonHeaders(),
        body: JSON.stringify({
          id: `local-${Date.now()}`,
          ...payload,
          settings: payload.settings ?? {},
        }),
      });
      return;
    }
    if (method === "POST" && path.startsWith("/inbounds/") && path.endsWith("/apply")) {
      await route.fulfill({
        status: 200,
        headers: jsonHeaders(),
        body: JSON.stringify({
          validation: { ok: true },
          apply_result: { status: "applied", bundle_hash: "hash" },
          signature: "signature",
          signed_payload: { inbound_id: "i-1" },
        }),
      });
      return;
    }
    if (method === "GET" && path === "/profiles") {
      await route.fulfill({
        status: 200,
        headers: jsonHeaders(),
        body: JSON.stringify([
          { id: "p-1", name: "VLESS TCP Reality", core_type: "xray", protocol: "vless", preset_key: "vless-tcp-reality" },
        ]),
      });
      return;
    }
    if (method === "GET" && path === "/audit") {
      await route.fulfill({ status: 200, headers: jsonHeaders(), body: "[]" });
      return;
    }
    if (method === "GET" && path === "/subscriptions") {
      await route.fulfill({ status: 200, headers: jsonHeaders(), body: JSON.stringify(subscriptions) });
      return;
    }
    if (method === "POST" && path === "/subscriptions") {
      await route.fulfill({
        status: 200,
        headers: jsonHeaders(),
        body: JSON.stringify({
          id: "s-1",
          user_id: "u-1",
          token: "alpha-token-rotated",
          formats_enabled: ["v2rayn", "clash"],
          revoked_at: null,
        }),
      });
      return;
    }
    if (method === "POST" && path.startsWith("/subscriptions/") && path.endsWith("/revoke")) {
      await route.fulfill({ status: 200, headers: jsonHeaders(), body: JSON.stringify({ message: "revoked" }) });
      return;
    }
    if (method === "GET" && path === "/auth/sessions") {
      await route.fulfill({
        status: 200,
        headers: jsonHeaders(),
        body: JSON.stringify([
          {
            id: "sess-1",
            user_agent: "Playwright Chromium",
            ip_address: "127.0.0.1",
            created_at: new Date().toISOString(),
            last_seen_at: new Date().toISOString(),
            expires_at: new Date(Date.now() + 60_000).toISOString(),
            revoked_at: null,
            is_current: true,
          },
        ]),
      });
      return;
    }
    if (method === "POST" && path.startsWith("/auth/sessions/") && path.endsWith("/revoke")) {
      await route.fulfill({ status: 200, headers: jsonHeaders(), body: JSON.stringify({ message: "ok" }) });
      return;
    }
    if (method === "POST" && path === "/auth/sessions/revoke-all") {
      await route.fulfill({ status: 200, headers: jsonHeaders(), body: JSON.stringify({ revoked_count: 1, message: "ok" }) });
      return;
    }
    if (method === "GET" && path === "/rbac/roles") {
      await route.fulfill({
        status: 200,
        headers: jsonHeaders(),
        body: JSON.stringify([
          { id: "role-owner", name: "owner", description: "Full access", is_system: true, permissions: ["*"] },
          { id: "role-ops", name: "ops", description: "Ops access", is_system: true, permissions: ["users:read"] },
        ]),
      });
      return;
    }
    if (method === "GET" && path === "/rbac/admins") {
      await route.fulfill({
        status: 200,
        headers: jsonHeaders(),
        body: JSON.stringify([
          { id: "a-1", username: "xgadmin", is_active: true, roles: [{ id: "role-owner", name: "owner" }] },
        ]),
      });
      return;
    }
    if (method === "PATCH" && path.startsWith("/rbac/admins/") && path.endsWith("/roles")) {
      await route.fulfill({
        status: 200,
        headers: jsonHeaders(),
        body: JSON.stringify({
          id: "a-1",
          username: "preview-admin",
          is_active: true,
          roles: [{ id: "role-owner", name: "owner" }],
        }),
      });
      return;
    }
    if (method === "GET" && path === "/nodes/n-1/trust") {
      await route.fulfill({
        status: 200,
        headers: jsonHeaders(),
        body: JSON.stringify({
          node_id: "n-1",
          node_name: "sg-edge-1",
          pinned_fingerprint: "fingerprint-1",
          last_rotated_at: new Date().toISOString(),
          agent_reachable: true,
          agent_fingerprint: "fingerprint-1",
          agent_serial: "01",
          agent_not_after: new Date(Date.now() + 86_400_000).toISOString(),
          message: "ok",
        }),
      });
      return;
    }
    if (method === "POST" && path === "/nodes/n-1/trust/rotate") {
      await route.fulfill({
        status: 200,
        headers: jsonHeaders(),
        body: JSON.stringify({
          node_id: "n-1",
          previous_fingerprint: "fingerprint-1",
          new_fingerprint: "fingerprint-2",
          agent_serial: "02",
          agent_not_after: new Date(Date.now() + 86_400_000).toISOString(),
          rotated_at: new Date().toISOString(),
        }),
      });
      return;
    }
    if (method === "GET" && path === "/backup/export") {
      await route.fulfill({
        status: 200,
        headers: jsonHeaders(),
        body: JSON.stringify({
          version: 1,
          created_at: new Date().toISOString(),
          profiles: [],
          users,
          nodes,
          inbounds,
          assignments: [],
          subscriptions,
        }),
      });
      return;
    }
    if (method === "POST" && path === "/backup/import/preview") {
      await route.fulfill({
        status: 200,
        headers: jsonHeaders(),
        body: JSON.stringify({
          profiles_total: 0,
          users_total: users.length,
          nodes_total: nodes.length,
          inbounds_total: inbounds.length,
          assignments_total: 0,
          subscriptions_total: subscriptions.length,
          warnings: [],
        }),
      });
      return;
    }
    if (method === "POST" && path === "/backup/import/apply") {
      await route.fulfill({
        status: 200,
        headers: jsonHeaders(),
        body: JSON.stringify({
          mode: "merge",
          profiles_created: 0,
          profiles_updated: 0,
          users_created: 0,
          users_updated: 1,
          nodes_created: 0,
          nodes_updated: 1,
          inbounds_created: 0,
          inbounds_updated: 1,
          assignments_created: 0,
          assignments_updated: 0,
          subscriptions_created: 0,
          subscriptions_updated: 1,
          warnings: [],
        }),
      });
      return;
    }
    if (method === "POST" && path.startsWith("/import/") && path.endsWith("/preview")) {
      await route.fulfill({
        status: 200,
        headers: jsonHeaders(),
        body: JSON.stringify({
          summary: {
            source: "marzban",
            users_total: 1,
            inbounds_total: 1,
            subscriptions_hint: 1,
            assignable_relations: 1,
            warnings: [],
          },
          sample_users: [{ username: "sample-user" }],
          sample_inbounds: [{ name: "sample-inbound", protocol: "vless", port: 443, transport: "tcp", tls_mode: "reality" }],
          detected_protocols: ["vless"],
          available_inbounds: [{ id: "i-1", name: "reality-main", protocol: "vless", port: 443 }],
          suggested_protocol_map: { vless: "i-1" },
          port_conflicts: [],
        }),
      });
      return;
    }
    if (method === "POST" && path.startsWith("/import/") && path.endsWith("/apply")) {
      await route.fulfill({
        status: 200,
        headers: jsonHeaders(),
        body: JSON.stringify({
          source: "marzban",
          node_id: "n-1",
          users_created: 1,
          users_updated: 0,
          inbounds_created: 1,
          inbounds_overwritten: 0,
          inbounds_renumbered: 0,
          inbounds_skipped: 0,
          assignments_created: 1,
          subscriptions_created: 1,
          warnings: [],
        }),
      });
      return;
    }

    await route.fulfill({ status: 200, headers: jsonHeaders(), body: JSON.stringify({}) });
  });
});

async function signIn(page: Page) {
  await page.goto("/");
  await page.getByLabel("Username").fill("xgadmin");
  await page.getByLabel("Password").fill("xgadmin-pass");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByText("Secure operations cockpit")).toBeVisible();
}

test("navigation links are clickable across all core screens", async ({ page }) => {
  await signIn(page);

  await page.getByRole("link", { name: "Users" }).first().click();
  await expect(page).toHaveURL(/\/users$/);
  await expect(page.getByText("Quota, expiry, and status control")).toBeVisible();

  await page.getByRole("link", { name: "Nodes" }).first().click();
  await expect(page).toHaveURL(/\/nodes$/);
  await expect(page.getByText("Runtime health and sync state")).toBeVisible();

  await page.getByRole("link", { name: "Inbounds" }).first().click();
  await expect(page).toHaveURL(/\/inbounds$/);
  await expect(page.getByText("Protocol ports and transport configs")).toBeVisible();

  await page.getByRole("link", { name: "Subscriptions" }).first().click();
  await expect(page).toHaveURL(/\/subscriptions$/);
  await expect(page.getByText("Tokens and client formats")).toBeVisible();

  await page.getByRole("link", { name: "Settings" }).first().click();
  await expect(page).toHaveURL(/\/settings$/);
  await expect(page.getByText("Security, theme, and localization")).toBeVisible();
});

test("settings importer and backup flows are clickable end-to-end", async ({ page }) => {
  await signIn(page);

  await page.getByRole("link", { name: "Settings" }).first().click();

  const importerCard = page.locator(".import-card").filter({ hasText: "Migration Importer" }).first();
  const importerApplyButton = importerCard.getByRole("button", { name: "Apply import" });
  await expect(importerApplyButton).toBeDisabled();

  await importerCard.getByRole("button", { name: "Load sample" }).click();
  await importerCard.getByRole("button", { name: "Preview" }).click();
  await expect(importerCard.getByText("Protocol mapping")).toBeVisible();
  await expect(importerApplyButton).toBeEnabled();

  await importerApplyButton.click();
  await expect(importerCard.getByText("Import completed.")).toBeVisible();

  const backupCard = page.locator(".import-card").filter({ hasText: "Backup & Restore" }).first();
  await backupCard.getByRole("button", { name: "Export snapshot" }).click();
  await expect(backupCard.getByLabel("Snapshot JSON")).toContainText('"version": 1');

  await backupCard.getByRole("button", { name: "Preview import" }).click();
  await expect(backupCard.getByText("Backup import preview ready.")).toBeVisible();

  await backupCard.getByRole("button", { name: "Apply import" }).click();
  await expect(backupCard.getByText("Backup import applied.")).toBeVisible();
});
