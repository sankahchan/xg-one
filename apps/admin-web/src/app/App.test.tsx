import "@testing-library/jest-dom/vitest";
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { BrowserRouter } from "react-router-dom";

import App from "./App";
import "../i18n";

afterEach(() => {
  cleanup();
});

const originalResizeObserver = globalThis.ResizeObserver;
const originalFetch = globalThis.fetch;

const allPermissions = [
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

beforeAll(() => {
  class ResizeObserverMock {
    observe() {}
    unobserve() {}
    disconnect() {}
  }
  globalThis.ResizeObserver = ResizeObserverMock as typeof ResizeObserver;
});

beforeEach(() => {
  localStorage.clear();
  vi.restoreAllMocks();
});

afterAll(() => {
  globalThis.ResizeObserver = originalResizeObserver;
  globalThis.fetch = originalFetch;
});

describe("App", () => {
  it("shows login screen by default", () => {
    render(
      <BrowserRouter>
        <App />
      </BrowserRouter>,
    );
    expect(screen.getByText("XG-One Access")).toBeInTheDocument();
    expect(screen.queryByText("Preview mode")).not.toBeInTheDocument();
  });

  it("supports authenticated login and in-app navigation", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const url = typeof input === "string" ? input : input instanceof URL ? input.toString() : input.url;

        if (url.endsWith("/auth/login")) {
          return new Response(
            JSON.stringify({
              access_token: "test-access-token",
              refresh_token: "test-refresh-token",
              token_type: "bearer",
            }),
            { status: 200, headers: { "content-type": "application/json" } },
          );
        }

        if (url.endsWith("/auth/me")) {
          return new Response(
            JSON.stringify({
              id: "admin-1",
              username: "installer-admin",
              is_active: true,
              roles: ["owner"],
              permissions: allPermissions,
            }),
            { status: 200, headers: { "content-type": "application/json" } },
          );
        }

        if (url.includes("/users")) {
          return new Response(
            JSON.stringify({
              total: 1,
              items: [
                {
                  id: "u-1",
                  username: "alpha",
                  email: "alpha@example.com",
                  status: "active",
                  quota_bytes: 1_000_000_000,
                  used_bytes: 500_000_000,
                  tags: ["test"],
                },
              ],
            }),
            { status: 200, headers: { "content-type": "application/json" } },
          );
        }

        return new Response("{}", { status: 200, headers: { "content-type": "application/json" } });
      }),
    );

    render(
      <BrowserRouter>
        <App />
      </BrowserRouter>,
    );

    fireEvent.change(screen.getByLabelText("Username"), { target: { value: "installer-admin" } });
    fireEvent.change(screen.getByLabelText("Password"), { target: { value: "installer-password" } });
    fireEvent.click(screen.getByText("Sign in"));

    expect(await screen.findByText("Operations cockpit")).toBeInTheDocument();

    fireEvent.click(screen.getAllByText("Users")[0]);
    expect(await screen.findByText("Quota, expiry, and status control")).toBeInTheDocument();
  });
});
