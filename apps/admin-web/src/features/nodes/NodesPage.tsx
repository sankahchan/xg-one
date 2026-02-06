import { Card, Chip, SectionTitle } from "@xg-one/ui-kit";
import { useTranslation } from "react-i18next";

import { mockNodes } from "@/app/mock";
import { useAsyncData } from "@/hooks/useAsyncData";
import { useClient } from "@/hooks/useClient";

export function NodesPage({ token }: { token: string }) {
  const { t } = useTranslation();
  const client = useClient(token);

  const { data, error } = useAsyncData(async () => client.listNodes(), [token], mockNodes);

  return (
    <div className="page-enter">
      <SectionTitle title={t("nodes.title")} subtitle={t("nodes.subtitle")} />
      {error ? <p className="error-text">{t("nodes.previewNotice")}</p> : null}

      <div className="node-grid">
        {data.map((node, index) => (
          <Card key={node.id} className="node-card" >
            <div className="node-head" style={{ animationDelay: `${index * 40}ms` }}>
              <h3>{node.name}</h3>
              <Chip
                label={node.status}
                tone={node.status === "online" ? "ok" : node.status === "degraded" ? "warn" : "bad"}
              />
            </div>
            <p>{node.host}</p>
            <div className="chip-row">
              {node.cores.map((core) => (
                <Chip key={`${core.core_type}-${core.version}`} label={`${core.core_type} ${core.version}`} />
              ))}
            </div>
            <div className="node-metrics">
              <div>
                <strong>36ms</strong>
                <span>{t("nodes.metrics.latency")}</span>
              </div>
              <div>
                <strong>0.7%</strong>
                <span>{t("nodes.metrics.drift")}</span>
              </div>
              <div>
                <strong>99.1%</strong>
                <span>{t("nodes.metrics.apply")}</span>
              </div>
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}
