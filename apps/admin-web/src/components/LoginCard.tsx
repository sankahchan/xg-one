import { FormEvent, useState } from "react";
import { Button, Card } from "@xg-one/ui-kit";
import { useTranslation } from "react-i18next";

export function LoginCard({
  onLogin,
  loading,
  error,
  onPreview,
}: {
  onLogin: (username: string, password: string) => Promise<boolean>;
  loading: boolean;
  error: string | null;
  onPreview: () => void;
}) {
  const { t } = useTranslation();
  const [username, setUsername] = useState("admin");
  const [password, setPassword] = useState("admin123");

  async function submit(event: FormEvent) {
    event.preventDefault();
    await onLogin(username, password);
  }

  return (
    <div className="login-wrap">
      <Card className="login-card">
        <h2>{t("login.title")}</h2>
        <p>{t("login.subtitle")}</p>
        <form onSubmit={submit} className="login-form">
          <label>
            {t("login.username")}
            <input className="xg-input" value={username} onChange={(e) => setUsername(e.target.value)} />
          </label>
          <label>
            {t("login.password")}
            <input
              className="xg-input"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </label>
          {error ? <p className="error-text">{error}</p> : null}
          <div className="action-row">
            <Button type="submit">{loading ? t("login.signingIn") : t("login.signIn")}</Button>
            <Button type="button" tone="ghost" onClick={onPreview}>{t("login.previewMode")}</Button>
          </div>
        </form>
      </Card>
    </div>
  );
}
