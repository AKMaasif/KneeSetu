import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { Card, inputClass } from "../components/ui";
import { doctorQueue } from "../lib/api";
import { useAuth } from "../lib/auth";
import type { CaseSummary } from "../lib/types";

const FILTERS = ["", "urgent", "awaiting_review", "approved", "referred"];

export function DoctorList() {
  const { t } = useTranslation();
  const { token } = useAuth();
  const [rows, setRows] = useState<CaseSummary[]>([]);
  const [status, setStatus] = useState("");
  const [query, setQuery] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    if (!token) return;
    doctorQueue(token, { status, q: query })
      .then((body) => setRows(body.cases))
      .catch(() => setError(t("errorGeneric")));
  }, [token, status, query, t]);

  return (
    <div className="grid gap-4">
      <div>
        <h1 className="font-display text-4xl text-teal-dark">{t("doctor.title")}</h1>
        <p className="mt-2 max-w-2xl text-lg text-muted">{t("doctor.lead")}</p>
      </div>
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
        <input
          className={inputClass}
          placeholder={t("doctor.search")}
          value={query}
          onChange={(event) => setQuery(event.target.value)}
        />
        <div className="flex flex-wrap gap-2">
          {FILTERS.map((item) => (
            <button
              key={item || "all"}
              type="button"
              className={`rounded-full px-3 py-1.5 text-sm ${status === item ? "bg-teal text-white" : "bg-card text-ink"}`}
              onClick={() => setStatus(item)}
            >
              {item ? t("status." + item) : t("doctor.all")}
            </button>
          ))}
        </div>
      </div>
      {error ? <p className="text-clay">{error}</p> : null}
      {rows.length === 0 ? <Card>{t("doctor.empty")}</Card> : null}
      <div className="grid gap-3">
        {rows.map((row) => (
          <Link key={row.id} to={`/doctor/${row.id}`} className="rounded-3xl border border-line bg-card p-4 shadow-card">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <h2 className="font-display text-2xl">{row.patient.name}</h2>
                <p className="text-sm text-muted">
                  {t("lang." + row.patient.language)} · {t("status." + row.status)}
                </p>
              </div>
              <div className="text-end text-sm">
                {row.risk_level ? <p>{t("risk." + row.risk_level)}</p> : null}
                {row.demo_mode ? <p className="text-clay">{t("doctor.demoBadge")}</p> : null}
                <p>
                  {t("doctor.ai")}: {row.ai_grade ?? "–"}
                </p>
                {row.doctor_grade !== null ? (
                  <p>
                    {t("doctor.yourGrade")}: {row.doctor_grade}
                  </p>
                ) : null}
              </div>
            </div>
            {row.red_flags.length ? (
              <p className="mt-2 text-sm text-clay">{row.red_flags.map((flag) => t("flags." + flag)).join(" · ")}</p>
            ) : null}
          </Link>
        ))}
      </div>
    </div>
  );
}
