import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useParams } from "react-router-dom";
import { AuthedImage, Card, Choice, ErrorText, PrimaryButton, inputClass } from "../components/ui";
import { api, doctorCase, planPreview } from "../lib/api";
import { useAuth } from "../lib/auth";
import type { CarePlan, CaseFile } from "../lib/types";

const ANSWER_KEYS = [
  "pain_week",
  "pain_walk",
  "pain_stairs",
  "pain_rising",
  "stiffness_minutes",
  "stiffness_after_rest",
  "crepitus",
  "swelling",
  "bony_tenderness",
  "difficulty_squat",
  "difficulty_kneel",
  "difficulty_walk",
  "giving_way",
  "red_fever",
  "red_sudden_swelling",
  "red_injury",
  "red_night_pain",
  "red_cannot_bear_weight",
];

export function DoctorReview() {
  const { caseId = "" } = useParams();
  const { t } = useTranslation();
  const { token } = useAuth();
  const [caseFile, setCaseFile] = useState<CaseFile | null>(null);
  const [grade, setGrade] = useState(2);
  const [notes, setNotes] = useState("");
  const [summary, setSummary] = useState("");
  const [weight, setWeight] = useState("");
  const [floor, setFloor] = useState("");
  const [squat, setSquat] = useState("");
  const [prayer, setPrayer] = useState("");
  const [preview, setPreview] = useState<CarePlan | null>(null);
  const [heat, setHeat] = useState(false);
  const [imageIndex, setImageIndex] = useState(0);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!token || !caseId) return;
    doctorCase(token, caseId)
      .then((item) => {
        setCaseFile(item);
        setImageIndex(Math.max(0, item.images.length - 1));
        if (item.review) setGrade(item.review.grade);
      })
      .catch(() => setError(t("errorGeneric")));
  }, [token, caseId, t]);

  useEffect(() => {
    if (!token || !caseId || caseFile?.review) return;
    planPreview(token, caseId, grade)
      .then((plan) => {
        setPreview(plan);
        setSummary(plan.summary);
        setWeight(plan.weight_guidance);
        setFloor(plan.floor_sitting);
        setSquat(plan.squatting);
        setPrayer(plan.prayer);
      })
      .catch(() => setError(t("errorGeneric")));
  }, [token, caseId, grade, caseFile?.review, t]);

  async function decide(decision: "approve" | "refer") {
    if (!token || !caseFile) return;
    setBusy(true);
    setError("");
    try {
      const saved = await api<CaseFile>(
        `/doctor/cases/${caseFile.id}/decision`,
        {
          method: "POST",
          body: JSON.stringify({
            grade,
            notes,
            decision,
            summary,
            weight_guidance: weight,
            floor_sitting: floor,
            squatting: squat,
            prayer,
          }),
        },
        token,
      );
      setCaseFile(saved);
    } catch (err) {
      setError(err instanceof Error ? err.message : t("errorGeneric"));
    } finally {
      setBusy(false);
    }
  }

  if (!caseFile || !token) {
    return error ? <ErrorText>{error}</ErrorText> : <p>{t("loading")}</p>;
  }

  const image = caseFile.images[imageIndex];
  const screening = caseFile.screening;

  return (
    <div className="grid gap-4">
      <Link className="text-sm font-semibold text-teal-dark" to="/doctor">
        {t("doctor.title")}
      </Link>
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="font-display text-4xl text-teal-dark">{caseFile.patient.name}</h1>
          <p className="text-muted">
            {t("lang." + caseFile.patient.language)} · {t("status." + caseFile.status)}
          </p>
        </div>
      </div>
      {screening?.red_flags.length ? (
        <Card className="border-clay bg-clay-soft">
          <h2 className="font-display text-2xl">{t("journey.urgentTitle")}</h2>
          <p className="mt-2">{screening.red_flags.map((flag) => t("flags." + flag)).join(" · ")}</p>
        </Card>
      ) : null}
      {screening ? (
        <Card>
          <h2 className="font-display text-2xl">{t("doctor.screening")}</h2>
          <p className="mt-2">
            {screening.age} {t("years")} · {t("sex." + screening.sex)} · {t("bmi")} {screening.bmi}
          </p>
          <p className="mt-1 font-semibold">{t("risk." + screening.risk_level)}</p>
          <p className="mt-1">{t("rec." + screening.recommendation)}</p>
          <div className="mt-3 flex flex-wrap gap-2">
            {screening.factors.map((factor) => (
              <span key={factor.code} className="rounded-full bg-teal-soft px-3 py-1 text-sm">
                {t("factors." + factor.code)} +{factor.points}
              </span>
            ))}
          </div>
          <dl className="mt-4 grid gap-2 text-sm">
            {ANSWER_KEYS.map((key) => (
              <div key={key} className="grid gap-1 border-t border-line py-2 sm:grid-cols-2">
                <dt>{t("screen.questions." + key)}</dt>
                <dd className="font-semibold">{formatAnswer(key, screening.answers[key], t)}</dd>
              </div>
            ))}
          </dl>
        </Card>
      ) : null}
      <Card>
        <h2 className="font-display text-2xl">{t("doctor.chair")}</h2>
        {caseFile.chair_stand ? (
          <>
            <p className="mt-2 text-lg" dir="ltr">
              {caseFile.chair_stand.repetitions} / {caseFile.chair_stand.duration_seconds}s
            </p>
            <p>{t("band." + caseFile.chair_stand.band)}</p>
            <p className="text-sm text-muted">{t("source." + caseFile.chair_stand.source)}</p>
          </>
        ) : (
          <p className="mt-2">{t("doctor.noChair")}</p>
        )}
      </Card>
      <Card>
        <h2 className="font-display text-2xl">{t("doctor.film")}</h2>
        {image ? (
          <div className="mt-3 grid gap-3">
            {caseFile.images.length > 1 ? (
              <div className="flex gap-2">
                {caseFile.images.map((item, index) => (
                  <button key={item.id} type="button" className="text-sm text-teal-dark" onClick={() => setImageIndex(index)}>
                    {index + 1}
                  </button>
                ))}
              </div>
            ) : null}
            {image.demo_mode ? (
              <p className="rounded-2xl bg-clay-soft p-3 text-sm text-ink">{t("doctor.demoWarn")}</p>
            ) : null}
            {image.low_confidence && image.ai_grade !== null && image.ai_grade !== undefined ? (
              <p className="text-sm text-clay">{t("doctor.lowConfidence")}</p>
            ) : null}
            <div className="relative mx-auto w-full max-w-md">
              <AuthedImage path={image.preview_url} token={token} alt={image.filename} />
              {heat && image.heatmap_url ? (
                <AuthedImage
                  path={image.heatmap_url}
                  token={token}
                  alt={t("doctor.showHeat")}
                  className="pointer-events-none absolute inset-0 h-full w-full rounded-2xl object-fill"
                />
              ) : null}
            </div>
            {image.heatmap_url ? (
              <button type="button" className="text-sm font-semibold text-teal-dark" onClick={() => setHeat((value) => !value)}>
                {heat ? t("doctor.hideHeat") : t("doctor.showHeat")}
              </button>
            ) : null}
            {image.heatmap_kind ? <p className="text-sm text-muted">{t("doctor.heatKind." + image.heatmap_kind)}</p> : null}
            <p>
              {t("doctor.ai")}: {image.ai_grade ?? t("doctor.none")}
              {image.ai_confidence != null ? ` · ${Math.round(image.ai_confidence * 100)}%` : ""}
            </p>
            <p className="text-sm">{t("grading." + image.grading_status)}</p>
            {image.disclaimer ? <p className="text-sm text-muted">{image.disclaimer}</p> : null}
            {image.ai_probabilities ? (
              <div>
                <p className="text-sm font-semibold">{t("doctor.probabilities")}</p>
                <div className="mt-2 grid grid-cols-5 gap-1 text-center text-xs" dir="ltr">
                  {image.ai_probabilities.map((value, index) => (
                    <div key={index}>
                      <div className="mx-auto w-full rounded bg-teal-soft" style={{ height: `${8 + value * 64}px` }} />
                      <div>KL {index}</div>
                      <div>{Math.round(value * 100)}</div>
                    </div>
                  ))}
                </div>
              </div>
            ) : null}
          </div>
        ) : (
          <p className="mt-2">{t("doctor.noImage")}</p>
        )}
      </Card>
      {caseFile.review ? (
        <Card>
          <h2 className="font-display text-2xl">{t("doctor.closed")}</h2>
          <p className="mt-2">
            {t("kl." + caseFile.review.grade + ".title")}: {t("kl." + caseFile.review.grade + ".text")}
          </p>
          <p className="mt-2">{caseFile.care_plan?.summary}</p>
        </Card>
      ) : (
        <Card>
          <h2 className="font-display text-2xl">{t("doctor.yourGrade")}</h2>
          <div className="mt-3 grid gap-2">
            {[0, 1, 2, 3, 4].map((value) => (
              <Choice key={value} selected={grade === value} onClick={() => setGrade(value)}>
                <span className="font-semibold">{t(`kl.${value}.title`)}</span>
                <span className="mt-1 block text-sm">{t(`kl.${value}.text`)}</span>
              </Choice>
            ))}
          </div>
          <label className="mt-4 block">
            <span className="mb-1 block text-sm font-semibold">{t("doctor.notes")}</span>
            <textarea className={inputClass} rows={3} value={notes} onChange={(event) => setNotes(event.target.value)} />
          </label>
          <h3 className="mt-6 font-display text-xl">{t("doctor.planEdit")}</h3>
          <p className="text-sm text-muted">{t("lang." + (preview?.language ?? caseFile.patient.language))}</p>
          <label className="mt-3 block">
            <span className="mb-1 block text-sm font-semibold">{t("doctor.summary")}</span>
            <textarea className={inputClass} rows={4} value={summary} onChange={(event) => setSummary(event.target.value)} />
          </label>
          <label className="mt-3 block">
            <span className="mb-1 block text-sm font-semibold">{t("plan.weight")}</span>
            <textarea className={inputClass} rows={3} value={weight} onChange={(event) => setWeight(event.target.value)} />
          </label>
          <label className="mt-3 block">
            <span className="mb-1 block text-sm font-semibold">{t("plan.floor")}</span>
            <textarea className={inputClass} rows={3} value={floor} onChange={(event) => setFloor(event.target.value)} />
          </label>
          <label className="mt-3 block">
            <span className="mb-1 block text-sm font-semibold">{t("plan.squat")}</span>
            <textarea className={inputClass} rows={3} value={squat} onChange={(event) => setSquat(event.target.value)} />
          </label>
          <label className="mt-3 block">
            <span className="mb-1 block text-sm font-semibold">{t("plan.prayer")}</span>
            <textarea className={inputClass} rows={3} value={prayer} onChange={(event) => setPrayer(event.target.value)} />
          </label>
          {preview ? (
            <ul className="mt-4 grid gap-2 text-sm">
              {preview.exercises.map((item) => (
                <li key={item.id}>
                  <span className="font-semibold">{item.name}.</span> {item.dose}
                </li>
              ))}
            </ul>
          ) : null}
          <div className="mt-5 flex flex-wrap gap-3">
            <PrimaryButton disabled={busy} onClick={() => decide("approve")}>
              {t("doctor.approve")}
            </PrimaryButton>
            <button type="button" className="rounded-full border border-clay px-5 py-3 text-clay" disabled={busy} onClick={() => decide("refer")}>
              {t("doctor.refer")}
            </button>
          </div>
        </Card>
      )}
      {caseFile.corrections.length ? (
        <Card>
          <h2 className="font-display text-2xl">{t("doctor.corrections")}</h2>
          <ul className="mt-2 grid gap-2 text-sm">
            {caseFile.corrections.map((item) => (
              <li key={item.id}>{t("doctor.correctionLine", { from: item.ai_grade ?? "–", to: item.doctor_grade })}</li>
            ))}
          </ul>
        </Card>
      ) : null}
      <Card>
        <h2 className="font-display text-2xl">{t("doctor.audit")}</h2>
        <ol className="mt-3 grid gap-2 text-sm">
          {caseFile.audit.map((event) => (
            <li key={event.id} className="border-t border-line py-2">
              <span className="font-semibold">{event.action}</span>
              <span className="text-muted"> · {event.actor_name}</span>
              <span className="block text-xs text-muted" dir="ltr">
                {event.created_at}
              </span>
            </li>
          ))}
        </ol>
      </Card>
      {error ? <ErrorText>{error}</ErrorText> : null}
    </div>
  );
}

function formatAnswer(key: string, value: string | number | boolean | undefined, t: (key: string) => string) {
  if (value === undefined) return "–";
  if (typeof value === "boolean") return value ? t("yes") : t("no");
  if (key === "swelling") return t(`swell.${value}`);
  if (key === "stiffness_minutes") return String(value);
  if (typeof value === "number") return t(`scale.${value}`);
  return String(value);
}
