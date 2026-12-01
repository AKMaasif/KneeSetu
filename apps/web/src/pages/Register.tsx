import { FormEvent, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { Card, ErrorText, Field, PrimaryButton, inputClass } from "../components/ui";
import { ApiError, register } from "../lib/api";
import { useAuth } from "../lib/auth";

export function Register() {
  const { t, i18n } = useTranslation();
  const { user, setSession } = useAuth();
  const navigate = useNavigate();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const language = i18n.language === "hi" || i18n.language === "ar" ? i18n.language : "en";

  if (user) {
    return <Navigate to={user.role === "doctor" ? "/doctor" : "/"} replace />;
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const session = await register({ name, email, password, language });
      setSession(session.token, session.user);
      navigate("/");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("errorGeneric"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto grid max-w-xl gap-4">
      <h1 className="font-display text-4xl text-teal-dark">{t("registerPage.title")}</h1>
      <p className="text-muted">{t("registerPage.lead")}</p>
      <Card>
        <form className="grid gap-4" onSubmit={submit}>
          <Field label={t("name")}>
            <input className={inputClass} value={name} onChange={(event) => setName(event.target.value)} required />
          </Field>
          <Field label={t("email")}>
            <input className={inputClass} value={email} onChange={(event) => setEmail(event.target.value)} required />
          </Field>
          <Field label={t("password")}>
            <input className={inputClass} type="password" minLength={8} value={password} onChange={(event) => setPassword(event.target.value)} required />
          </Field>
          <p className="text-sm text-muted">
            {t("registerPage.languageHint")}: {t(`lang.${language}`)}
          </p>
          {error ? <ErrorText>{error}</ErrorText> : null}
          <PrimaryButton type="submit" disabled={busy}>
            {t("register")}
          </PrimaryButton>
        </form>
      </Card>
      <p>
        {t("haveAccount")} <Link className="font-semibold text-teal-dark" to="/login">{t("signIn")}</Link>
      </p>
    </div>
  );
}
