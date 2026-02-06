import "@testing-library/jest-dom/vitest";
import { afterAll, afterEach, beforeAll, describe, expect, it } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { BrowserRouter } from "react-router-dom";

import App from "./App";
import "../i18n";

afterEach(() => {
  cleanup();
});

const originalResizeObserver = globalThis.ResizeObserver;

beforeAll(() => {
  class ResizeObserverMock {
    observe() {}
    unobserve() {}
    disconnect() {}
  }
  globalThis.ResizeObserver = ResizeObserverMock as typeof ResizeObserver;
});

afterAll(() => {
  globalThis.ResizeObserver = originalResizeObserver;
});

describe("App", () => {
  it("shows login screen by default", () => {
    render(
      <BrowserRouter>
        <App />
      </BrowserRouter>,
    );
    expect(screen.getByText("XG-One Access")).toBeInTheDocument();
  });

  it("supports preview login and in-app navigation", async () => {
    render(
      <BrowserRouter>
        <App />
      </BrowserRouter>,
    );

    fireEvent.click(screen.getByText("Preview mode"));
    expect(await screen.findByText("Operations cockpit")).toBeInTheDocument();

    fireEvent.click(screen.getAllByText("Users")[0]);
    expect(await screen.findByText("Quota, expiry, and status control")).toBeInTheDocument();

    fireEvent.click(screen.getAllByText("Settings")[0]);
    expect(await screen.findByText("Migration Importer")).toBeInTheDocument();
  });
});
