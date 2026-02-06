import type { Inbound, Node, User } from "@xg-one/api-client";

export const mockUsers: User[] = [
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
  {
    id: "u-3",
    username: "gamma",
    email: "gamma@example.com",
    status: "active",
    quota_bytes: 500_000_000_000,
    used_bytes: 142_000_000_000,
    tags: ["residential"],
  }
];

export const mockNodes: Node[] = [
  {
    id: "n-1",
    name: "sg-edge-1",
    host: "10.30.0.2",
    status: "online",
    cores: [
      { core_type: "xray", version: "1.8.24" },
      { core_type: "singbox", version: "1.10.2" }
    ],
  },
  {
    id: "n-2",
    name: "jp-edge-1",
    host: "10.30.0.3",
    status: "degraded",
    cores: [{ core_type: "xray", version: "1.8.24" }],
  },
];

export const mockInbounds: Inbound[] = [
  {
    id: "i-1",
    node_id: "n-1",
    name: "reality-main",
    protocol: "vless",
    transport: "tcp",
    tls_mode: "reality",
    port: 443,
  },
  {
    id: "i-2",
    node_id: "n-1",
    name: "tuic-fastlane",
    protocol: "tuic",
    transport: "quic",
    tls_mode: "tls",
    port: 8443,
  },
];

export const dashboardSeries = [
  { day: "Mon", usage: 180, active: 620 },
  { day: "Tue", usage: 220, active: 690 },
  { day: "Wed", usage: 250, active: 730 },
  { day: "Thu", usage: 230, active: 705 },
  { day: "Fri", usage: 320, active: 810 },
  { day: "Sat", usage: 290, active: 780 },
  { day: "Sun", usage: 270, active: 760 },
];
