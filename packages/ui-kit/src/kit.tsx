import type { PropsWithChildren, ReactNode } from "react";
import clsx from "clsx";

export function Card({ children, className }: PropsWithChildren<{ className?: string }>) {
  return <section className={clsx("xg-card", className)}>{children}</section>;
}

export function Button({
  children,
  tone = "primary",
  type = "button",
  onClick,
  disabled = false,
}: PropsWithChildren<{
  tone?: "primary" | "ghost" | "danger";
  type?: "button" | "submit";
  onClick?: () => void;
  disabled?: boolean;
}>) {
  return (
    <button
      type={type}
      className={clsx("xg-button", `xg-button--${tone}`)}
      onClick={onClick}
      disabled={disabled}
    >
      {children}
    </button>
  );
}

export function Chip({ label, tone = "neutral" }: { label: string; tone?: "neutral" | "ok" | "warn" | "bad" }) {
  return <span className={clsx("xg-chip", `xg-chip--${tone}`)}>{label}</span>;
}

export function Metric({ label, value, delta }: { label: string; value: string; delta?: string }) {
  return (
    <div className="xg-metric">
      <p className="xg-metric__label">{label}</p>
      <p className="xg-metric__value">{value}</p>
      {delta ? <p className="xg-metric__delta">{delta}</p> : null}
    </div>
  );
}

export function SectionTitle({ title, subtitle, right }: { title: string; subtitle?: string; right?: ReactNode }) {
  return (
    <div className="xg-section-title">
      <div>
        <h2>{title}</h2>
        {subtitle ? <p>{subtitle}</p> : null}
      </div>
      {right}
    </div>
  );
}
