import { FormEvent, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { Card, ErrorText, Field, PrimaryButton, inputClass } from "../components/ui";
import { ApiError, login } from "../lib/api";
import { useAuth } from "../lib/auth";

const DEMOS = [
  { email: "priya@kneesetu.demo", label: "Priya Nair", hint: "English" },
  { email: "asha@kneesetu.demo", label: "आशा शर्मा", hint: "हिन्दी" },
  { email: "layla@kneesetu.demo", label: "ليلى حسن", hint: "العربية" },
  { email: "doctor@kneesetu.demo", label: "Dr. Meera Fernando", hint: "doctor" },
];

export function Login() {
  const { t } = useTranslation();
  const { user, setSession } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("priya@kneesetu.demo");
  const [password, setPassword] = useState("demo-kneesetu");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  if (user) {
    return <Navigate to={user.role === "doctor" ? "/doctor" : "/"} replace />;
  }

  async function submit(event?: FormEvent) {
    event?.preventDefault();
    setBusy(true);
    setError("");
    try {
      const session = await login(email, password);
      setSession(session.token, session.user);
      navigate(session.user.role === "doctor" ? "/doctor" : "/");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("errorGeneric"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto grid max-w-xl gap-6">
      <div>
        <h1 className="font-display text-4xl text-teal-dark">{t("login.title")}</h1>
        <p className="mt-2 text-lg text-muted">{t("login.lead")}</p>
      </div>
      <Card>
        <form className="grid gap-4" onSubmit={submit}>
          <Field label={t("email")}>
            <input className={inputClass} value={email} onChange={(event) => setEmail(event.target.value)} autoComplete="username" />
          </Field>
          <Field label={t("password")}>
            <input className={inputClass} type="password" value={password} onChange={(event) => setPassword(event.target.value)} autoComplete="current-password" />
          </Field>
          {error ? <ErrorText>{error}</ErrorText> : null}
          <PrimaryButton type="submit" disabled={busy}>
            {t("signIn")}
          </PrimaryButton>
        </form>
      </Card>
      <Card>
        <h2 className="font-display text-2xl">{t("demoAccounts")}</h2>
        <p className="mt-1 text-sm text-muted">{t("demoPassword")}</p>
        <div className="mt-4 grid gap-2">
          {DEMOS.map((demo) => (
            <button
              key={demo.email}
              type="button"
              className="flex items-center justify-between rounded-2xl border border-line px-4 py-3 text-start hover:border-teal"
              onClick={() => {
                setEmail(demo.email);
                setPassword("demo-kneesetu");
              }}
            >
              <span>
                <span className="block font-semibold">{demo.label}</span>
                <span className="text-sm text-muted">{demo.email}</span>
              </span>
              <span className="text-sm text-teal-dark">{demo.hint === "doctor" ? t("doctorAccount") : demo.hint}</span>
            </button>
          ))}
        </div>
      </Card>
      <p>
        {t("needAccount")} <Link className="font-semibold text-teal-dark" to="/register">{t("register")}</Link>
      </p>
    </div>
  );
}
