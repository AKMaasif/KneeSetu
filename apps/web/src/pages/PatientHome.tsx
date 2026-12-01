import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { Card, ErrorText, PrimaryButton, StepLink } from "../components/ui";
import { ApiError, currentCase, openCase } from "../lib/api";
import { useAuth } from "../lib/auth";
import type { CaseFile } from "../lib/types";

export function PatientHome() {
  const { t } = useTranslation();
  const { token, user } = useAuth();
  const [caseFile, setCaseFile] = useState<CaseFile | null>(null);
  const [missing, setMissing] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!token) return;
    currentCase(token)
      .then((item) => {
        setCaseFile(item);
        setMissing(false);
      })
      .catch((err: unknown) => {
        if (err instanceof ApiError && err.status === 404) {
          setMissing(true);
          return;
        }
        setError(t("errorGeneric"));
      });
  }, [token, t]);

  async function start() {
    if (!token) return;
    setBusy(true);
    try {
      const opened = await openCase(token);
      setCaseFile(opened);
      setMissing(false);
    } catch {
      setError(t("errorGeneric"));
    } finally {
      setBusy(false);
    }
  }

  const step = caseFile?.next_step;
  const order = ["screening", "chair", "upload", "waiting", "plan"] as const;
  function stateFor(name: string): "done" | "current" | "todo" {
    if (!step) return "todo";
    if (step === "urgent") return name === "screening" ? "current" : "todo";
    if (step === "referred") return name === "plan" ? "current" : name === "waiting" ? "done" : "done";
    const currentIndex = order.indexOf(step as (typeof order)[number]);
    const index = order.indexOf(name as (typeof order)[number]);
    if (name === "waiting" && (step === "plan" || step === "referred")) return "done";
    if (index < 0) return "todo";
    if (currentIndex < 0) return "todo";
    if (index < currentIndex) return "done";
    if (index === currentIndex) return "current";
    return "todo";
  }

  return (
    <div className="mx-auto grid max-w-xl gap-5">
      <div>
        <h1 className="font-display text-4xl text-teal-dark">{t("journey.hello", { name: user?.name ?? "" })}</h1>
        <p className="mt-2 text-lg text-muted">{t("journey.lead")}</p>
      </div>
      {error ? <ErrorText>{error}</ErrorText> : null}
      {missing ? (
        <Card>
          <PrimaryButton disabled={busy} onClick={start}>
            {t("journey.start")}
          </PrimaryButton>
        </Card>
      ) : null}
      {caseFile ? (
        <>
          {caseFile.screening ? (
            <Card>
              <p className="text-sm uppercase tracking-wide text-muted">{t("risk." + caseFile.screening.risk_level)}</p>
              <p className="mt-2 text-lg">{t("rec." + caseFile.screening.recommendation)}</p>
            </Card>
          ) : null}
          {step === "urgent" ? (
            <Card className="border-clay bg-clay-soft">
              <h2 className="font-display text-2xl">{t("journey.urgentTitle")}</h2>
              <p className="mt-2">{t("journey.urgentBody")}</p>
            </Card>
          ) : null}
          {step === "waiting" ? (
            <Card>
              <p>{t("journey.waiting")}</p>
            </Card>
          ) : null}
          {step === "referred" ? (
            <Card>
              <p>{t("journey.referred")}</p>
              <Link className="mt-3 inline-block font-semibold text-teal-dark" to="/plan">
                {t("journey.openPlan")}
              </Link>
            </Card>
          ) : null}
          {step === "plan" ? (
            <Link to="/plan">
              <PrimaryButton>{t("journey.openPlan")}</PrimaryButton>
            </Link>
          ) : null}
          <div className="grid gap-2">
            <StepLink to="/screen" label={t("journey.screening")} state={stateFor("screening")} />
            <StepLink to="/chair" label={t("journey.chair")} state={stateFor("chair")} />
            <StepLink to="/upload" label={t("journey.upload")} state={stateFor("upload")} />
            <StepLink to="/" label={t("journey.doctor")} state={stateFor("waiting")} />
            <StepLink to="/plan" label={t("journey.plan")} state={stateFor("plan")} />
          </div>
        </>
      ) : null}
    </div>
  );
}
