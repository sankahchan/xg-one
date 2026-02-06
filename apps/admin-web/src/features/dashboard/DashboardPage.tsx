import { Card, Metric, SectionTitle } from "@xg-one/ui-kit";
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useTranslation } from "react-i18next";

import { dashboardSeries } from "@/app/mock";

export function DashboardPage() {
  const { t } = useTranslation();

  return (
    <div className="page-enter">
      <SectionTitle title={t("dashboard.title")} subtitle={t("dashboard.subtitle")} />
      <div className="kpi-grid">
        <Card><Metric label={t("dashboard.kpis.activeUsers")} value="1,284" delta="+8.2%" /></Card>
        <Card><Metric label={t("dashboard.kpis.onlineNodes")} value="11 / 12" delta="91.6%" /></Card>
        <Card><Metric label={t("dashboard.kpis.applySuccess")} value="99.3%" delta={t("dashboard.kpis.last24h")} /></Card>
        <Card><Metric label={t("dashboard.kpis.usageThroughput")} value="2.7 TB" delta={t("dashboard.kpis.today")} /></Card>
      </div>

      <div className="split-grid">
        <Card>
          <SectionTitle title={t("dashboard.charts.usageTrend")} subtitle={t("dashboard.charts.dailyAggregate")} />
          <div style={{ height: 260 }}>
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={dashboardSeries}>
                <defs>
                  <linearGradient id="usageFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="var(--xg-primary)" stopOpacity={0.7} />
                    <stop offset="95%" stopColor="var(--xg-primary)" stopOpacity={0.04} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--xg-border)" />
                <XAxis dataKey="day" stroke="var(--xg-text-muted)" />
                <YAxis stroke="var(--xg-text-muted)" />
                <Tooltip />
                <Area type="monotone" dataKey="usage" stroke="var(--xg-primary)" fill="url(#usageFill)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card>
          <SectionTitle title={t("dashboard.events.title")} subtitle={t("dashboard.events.subtitle")} />
          <ul className="event-list">
            <li><span>{t("dashboard.events.inboundApply")}</span><b>sg-edge-1 / vless-tcp-reality</b><small>{t("dashboard.events.time2m")}</small></li>
            <li><span>{t("dashboard.events.tokenRotated")}</span><b>user: gamma</b><small>{t("dashboard.events.time7m")}</small></li>
            <li><span>{t("dashboard.events.driftDetected")}</span><b>jp-edge-1 / singbox</b><small>{t("dashboard.events.time12m")}</small></li>
            <li><span>{t("dashboard.events.nodeRecovered")}</span><b>sg-edge-2 online</b><small>{t("dashboard.events.time22m")}</small></li>
          </ul>
        </Card>
      </div>
    </div>
  );
}
