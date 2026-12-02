import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { Card, ErrorText, PrimaryButton } from "../components/ui";
import { api, currentCase } from "../lib/api";
import { useAuth } from "../lib/auth";
import type { CaseFile } from "../lib/types";

export function ChairStand() {
  const { t } = useTranslation();
  const { token } = useAuth();
  const [caseFile, setCaseFile] = useState<CaseFile | null>(null);
  const [phase, setPhase] = useState<"ready" | "run" | "done">("ready");
  const [count, setCount] = useState(0);
  const [remain, setRemain] = useState(30);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!token) return;
    currentCase(token).then(setCaseFile).catch(() => setError(t("errorGeneric")));
  }, [token, t]);

  useEffect(() => {
    if (phase !== "run") return;
    const started = Date.now();
    const id = window.setInterval(() => {
      const left = Math.max(0, 30 - (Date.now() - started) / 1000);
      setRemain(left);
      if (left <= 0) {
        setPhase("done");
        window.clearInterval(id);
      }
    }, 100);
    return () => window.clearInterval(id);
  }, [phase]);

  async function save() {
    if (!token || !caseFile) return;
    setBusy(true);
    setError("");
    try {
      const saved = await api<CaseFile>(
        `/cases/${caseFile.id}/chair-stand`,
        { method: "POST", body: JSON.stringify({ repetitions: count }) },
        token,
      );
      setCaseFile(saved);
    } catch {
      setError(t("errorGeneric"));
    } finally {
      setBusy(false);
    }
  }

  const chair = caseFile?.chair_stand;
  const progress = ((30 - remain) / 30) * 360;

  return (
    <div className="mx-auto grid max-w-xl gap-4">
      <h1 className="font-display text-4xl text-teal-dark">{t("chair.title")}</h1>
      {chair ? (
        <Card>
          <p className="font-display text-3xl" dir="ltr">
            {t("chair.result", { count: chair.repetitions })}
          </p>
          <p className="mt-2 text-lg">{t("band." + chair.band)}</p>
          {chair.norm_low !== null && chair.norm_high !== null ? (
            <p className="mt-2 text-sm text-muted" dir="ltr">
              {t("chair.range", { low: chair.norm_low, high: chair.norm_high })}
            </p>
          ) : null}
          <p className="mt-2 text-sm">{t("source." + chair.source)}</p>
          <p className="mt-3">{t("chair.again")}</p>
          {caseFile?.screening?.recommendation !== "urgent_referral" ? (
            <Link className="mt-4 inline-block" to="/upload">
              <PrimaryButton>{t("chair.toXray")}</PrimaryButton>
            </Link>
          ) : null}
        </Card>
      ) : (
        <Card>
          <p>{t("chair.lead")}</p>
          <p className="mt-3 text-sm text-clay">{t("chair.safety")}</p>
          <div className="mt-6 flex flex-col items-center gap-4">
            <div className="timer" style={{ background: `conic-gradient(#0f5e59 ${progress}deg, #e3d8c6 0deg)` }}>
              <div className="timer-face">
                <span className="font-display text-5xl" dir="ltr">
                  {Math.ceil(remain)}
                </span>
              </div>
            </div>
            <p className="text-sm uppercase tracking-wide text-muted">
              {t("chair.stands")}: <span dir="ltr">{count}</span>
            </p>
            {phase === "ready" ? (
              <PrimaryButton
                onClick={() => {
                  setCount(0);
                  setRemain(30);
                  setPhase("run");
                }}
              >
                {t("chair.start")}
              </PrimaryButton>
            ) : null}
            {phase === "run" ? (
              <button
                type="button"
                className="h-28 w-full rounded-3xl bg-clay text-2xl font-semibold text-white"
                onClick={() => setCount((value) => value + 1)}
              >
                {t("chair.tap")}
              </button>
            ) : null}
            {phase === "done" ? (
              <div className="grid gap-2 text-center">
                <p className="font-display text-2xl">{t("chair.done")}</p>
                <PrimaryButton disabled={busy} onClick={save}>
                  {t("chair.save")}
                </PrimaryButton>
              </div>
            ) : null}
          </div>
        </Card>
      )}
      {error ? <ErrorText>{error}</ErrorText> : null}
    </div>
  );
}
