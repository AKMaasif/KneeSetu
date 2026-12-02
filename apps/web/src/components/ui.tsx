import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import { applyLanguage } from "../i18n";
import { authedBlob } from "../lib/api";
import { useAuth } from "../lib/auth";

export function Mark({ className = "h-8 w-8" }: { className?: string }) {
  return (
    <svg viewBox="0 0 48 48" className={className} aria-hidden="true">
      <rect width="48" height="48" rx="14" fill="#0f5e59" />
      <path d="M8 30c6-12 10-12 16 0s10 12 16 0" fill="none" stroke="#f3efe6" strokeWidth="3" strokeLinecap="round" />
      <circle cx="24" cy="30" r="3" fill="#e7a08a" />
    </svg>
  );
}

export function LanguageSwitch() {
  const { i18n, t } = useTranslation();
  return (
    <label className="flex items-center gap-2 text-sm text-muted">
      <span className="sr-only">{t("language")}</span>
      <select
        className="rounded-full border border-line bg-card px-3 py-1.5 text-ink"
        value={i18n.language}
        onChange={(event) => applyLanguage(event.target.value)}
      >
        <option value="en">{t("lang.en")}</option>
        <option value="hi">{t("lang.hi")}</option>
        <option value="ar">{t("lang.ar")}</option>
      </select>
    </label>
  );
}

export function Shell() {
  const { t } = useTranslation();
  const { user, signOut } = useAuth();
  const navigate = useNavigate();
  return (
    <div className="min-h-screen">
      <div className="bg-teal-dark px-4 py-2 text-center text-sm text-teal-soft">{t("disclaimer")}</div>
      <header className="mx-auto flex max-w-5xl items-center justify-between gap-3 px-4 py-4">
        <Link to={user?.role === "doctor" ? "/doctor" : "/"} className="flex items-center gap-3">
          <Mark />
          <span>
            <span className="block font-display text-xl leading-none text-teal-dark">{t("appName")}</span>
            <span className="text-sm text-muted">{t("tagline")}</span>
          </span>
        </Link>
        <div className="flex items-center gap-2">
          <LanguageSwitch />
          {user ? (
            <button
              className="rounded-full px-3 py-1.5 text-sm text-teal-dark"
              onClick={() => {
                signOut();
                navigate("/login");
              }}
            >
              {t("signOut")}
            </button>
          ) : null}
        </div>
      </header>
      <main className="mx-auto max-w-5xl px-4 pb-16">
        <Outlet />
      </main>
      <footer className="mx-auto max-w-5xl px-4 pb-8 text-sm text-muted">{t("footer")}</footer>
    </div>
  );
}

export function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="block">
      <span className="mb-1.5 block text-sm font-semibold text-ink">{label}</span>
      {children}
    </label>
  );
}

export const inputClass =
  "w-full rounded-2xl border border-line bg-card px-4 py-3 text-ink shadow-sm outline-none";

export function PrimaryButton({
  children,
  type = "button",
  disabled,
  onClick,
}: {
  children: React.ReactNode;
  type?: "button" | "submit";
  disabled?: boolean;
  onClick?: () => void;
}) {
  return (
    <button
      type={type}
      disabled={disabled}
      onClick={onClick}
      className="rounded-full bg-teal px-5 py-3 font-semibold text-white disabled:opacity-50"
    >
      {children}
    </button>
  );
}

export function Choice({
  selected,
  children,
  onClick,
}: {
  selected: boolean;
  children: React.ReactNode;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`rounded-2xl border px-3 py-3 text-start text-sm ${
        selected ? "border-teal bg-teal text-white" : "border-line bg-card text-ink"
      }`}
    >
      {children}
    </button>
  );
}

export function Card({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return <section className={`rounded-3xl border border-line bg-card p-5 shadow-card ${className}`}>{children}</section>;
}

export function AuthedImage({ path, token, alt, className }: { path: string; token: string; alt: string; className?: string }) {
  const [url, setUrl] = useState<string | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    let active = true;
    let objectUrl = "";
    setFailed(false);
    setUrl(null);
    authedBlob(path, token)
      .then((next) => {
        if (!active) {
          URL.revokeObjectURL(next);
          return;
        }
        objectUrl = next;
        setUrl(next);
      })
      .catch(() => {
        if (active) setFailed(true);
      });
    return () => {
      active = false;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [path, token]);
  const frame = className ?? "w-full";
  if (failed) {
    return <div className={`grid min-h-48 place-items-center rounded-2xl bg-line text-sm text-muted ${frame}`}>{alt}</div>;
  }
  if (!url) {
    return <div className={`min-h-48 animate-pulse rounded-2xl bg-teal-soft ${frame}`} />;
  }
  return <img src={url} alt={alt} className={`h-full w-full rounded-2xl object-contain ${frame}`} />;
}

export function StepLink({ to, label, state }: { to: string; label: string; state: "done" | "current" | "todo" }) {
  const { t } = useTranslation();
  const tone =
    state === "current" ? "border-teal bg-teal text-white" : state === "done" ? "border-teal-soft bg-teal-soft text-teal-dark" : "border-line bg-card text-muted";
  return (
    <NavLink to={to} className={`flex items-center justify-between rounded-2xl border px-4 py-3 ${tone}`}>
      <span>{label}</span>
      <span className="text-xs uppercase tracking-wide">{state === "done" ? t("journey.stepsDone") : state === "current" ? "·" : ""}</span>
    </NavLink>
  );
}

export function ErrorText({ children }: { children: React.ReactNode }) {
  return <p className="text-sm text-clay">{children}</p>;
}
