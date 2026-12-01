import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { Card, ErrorText } from "../components/ui";
import { ApiError, api, currentCase } from "../lib/api";
import { useAuth } from "../lib/auth";
import type { CarePlan, CaseFile } from "../lib/types";

export function CarePlanPage() {
  const { t } = useTranslation();
  const { token } = useAuth();
  const [plan, setPlan] = useState<CarePlan | null>(null);
  const [missing, setMissing] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!token) return;
    currentCase(token)
      .then(async (caseFile: CaseFile) => {
        try {
          setPlan(await api<CarePlan>(`/cases/${caseFile.id}/care-plan`, {}, token));
        } catch (err) {
          if (err instanceof ApiError && err.status === 404) {
            setMissing(true);
            return;
          }
          setError(t("errorGeneric"));
        }
      })
      .catch(() => setMissing(true));
  }, [token, t]);

  if (missing) {
    return (
      <Card>
        <p>{t("plan.missing")}</p>
        <Link className="mt-3 inline-block font-semibold text-teal-dark" to="/">
          {t("plan.backHome")}
        </Link>
      </Card>
    );
  }

  if (!plan) {
    return error ? <ErrorText>{error}</ErrorText> : <p>{t("loading")}</p>;
  }

  return (
    <div className="mx-auto grid max-w-xl gap-4">
      <h1 className="font-display text-4xl text-teal-dark">{plan.title}</h1>
      <p className="text-sm text-muted">{t("plan.written", { language: t("lang." + plan.language) })}</p>
      <Card>
        <p className="text-sm uppercase tracking-wide text-muted">{t("plan.grade", { grade: plan.doctor_grade })}</p>
        <p className="mt-3 text-lg">{plan.summary}</p>
        {plan.doctor_note ? (
          <p className="mt-4 rounded-2xl bg-teal-soft p-3 text-sm">
            <span className="block font-semibold">{t("plan.note")}</span>
            {plan.doctor_note}
          </p>
        ) : null}
      </Card>
      {plan.exercises.length ? (
        <div className="grid gap-3">
          <h2 className="font-display text-2xl">{t("plan.exercises")}</h2>
          {plan.exercises.map((item) => (
            <Card key={item.id}>
              <h3 className="font-semibold">{item.name}</h3>
              <p className="mt-1">{item.detail}</p>
              <p className="mt-2 text-sm text-teal-dark">{item.dose}</p>
            </Card>
          ))}
        </div>
      ) : null}
      {plan.weight_guidance ? (
        <Card>
          <h2 className="font-display text-2xl">{t("plan.weight")}</h2>
          <p className="mt-2">{plan.weight_guidance}</p>
        </Card>
      ) : null}
      {plan.floor_sitting ? (
        <Card>
          <h2 className="font-display text-2xl">{t("plan.floor")}</h2>
          <p className="mt-2">{plan.floor_sitting}</p>
        </Card>
      ) : null}
      {plan.squatting ? (
        <Card>
          <h2 className="font-display text-2xl">{t("plan.squat")}</h2>
          <p className="mt-2">{plan.squatting}</p>
        </Card>
      ) : null}
      {plan.prayer ? (
        <Card>
          <h2 className="font-display text-2xl">{t("plan.prayer")}</h2>
          <p className="mt-2">{plan.prayer}</p>
        </Card>
      ) : null}
      <Card>
        <h2 className="font-display text-2xl">{t("plan.safety")}</h2>
        <p className="mt-2">{plan.safety}</p>
        <p className="mt-3 text-sm text-muted">{plan.disclaimer}</p>
      </Card>
    </div>
  );
}
