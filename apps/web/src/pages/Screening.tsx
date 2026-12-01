import { useEffect, useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { Card, Choice, ErrorText, Field, PrimaryButton, inputClass } from "../components/ui";
import { ApiError, currentCase, openCase } from "../lib/api";
import { useAuth } from "../lib/auth";
import type { CaseFile } from "../lib/types";

type ScaleKey = "pain_week" | "pain_walk" | "pain_stairs" | "pain_rising" | "stiffness_after_rest" | "difficulty_squat" | "difficulty_kneel" | "difficulty_walk";

type FormState = {
  consent: boolean;
  age: string;
  sex: "" | "female" | "male" | "other";
  height_cm: string;
  weight_kg: string;
  pain_week: number | null;
  pain_walk: number | null;
  pain_stairs: number | null;
  pain_rising: number | null;
  stiffness_minutes: string;
  stiffness_after_rest: number | null;
  crepitus: boolean | null;
  swelling: number | null;
  bony_tenderness: boolean | null;
  difficulty_squat: number | null;
  difficulty_kneel: number | null;
  difficulty_walk: number | null;
  giving_way: boolean | null;
  red_fever: boolean | null;
  red_sudden_swelling: boolean | null;
  red_injury: boolean | null;
  red_night_pain: boolean | null;
  red_cannot_bear_weight: boolean | null;
};

const EMPTY: FormState = {
  consent: false,
  age: "",
  sex: "",
  height_cm: "",
  weight_kg: "",
  pain_week: null,
  pain_walk: null,
  pain_stairs: null,
  pain_rising: null,
  stiffness_minutes: "",
  stiffness_after_rest: null,
  crepitus: null,
  swelling: null,
  bony_tenderness: null,
  difficulty_squat: null,
  difficulty_kneel: null,
  difficulty_walk: null,
  giving_way: null,
  red_fever: null,
  red_sudden_swelling: null,
  red_injury: null,
  red_night_pain: null,
  red_cannot_bear_weight: null,
};

export function Screening() {
  const { t } = useTranslation();
  const { token } = useAuth();
  const [step, setStep] = useState(0);
  const [form, setForm] = useState<FormState>(EMPTY);
  const [caseFile, setCaseFile] = useState<CaseFile | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!token) return;
    currentCase(token)
      .then(setCaseFile)
      .catch(async (err: unknown) => {
        if (err instanceof ApiError && err.status === 404 && token) {
          setCaseFile(await openCase(token));
        }
      });
  }, [token]);

  const bmi = useMemo(() => {
    const height = Number(form.height_cm);
    const weight = Number(form.weight_kg);
    if (!height || !weight) return null;
    return Math.round((weight / (height / 100) ** 2) * 10) / 10;
  }, [form.height_cm, form.weight_kg]);

  if (caseFile?.screening) {
    const screening = caseFile.screening;
    return (
      <div className="mx-auto grid max-w-xl gap-4">
        <h1 className="font-display text-4xl text-teal-dark">{t("screen.resultTitle")}</h1>
        <Card>
          <p className="text-sm uppercase tracking-wide text-muted">{t("risk." + screening.risk_level)}</p>
          <p className="mt-2 text-lg">{t("rec." + screening.recommendation)}</p>
          <p className="mt-3 text-sm text-muted">{t("screen.resultPoints", { points: screening.points })}</p>
          <div className="mt-3 flex flex-wrap gap-2">
            {screening.factors.map((factor) => (
              <span key={factor.code} className="rounded-full bg-teal-soft px-3 py-1 text-sm text-teal-dark">
                {t("factors." + factor.code)} · {factor.points}
              </span>
            ))}
          </div>
          {screening.acr_pattern ? <p className="mt-3 text-sm">{t("screen.pattern")}</p> : null}
        </Card>
        {screening.recommendation === "urgent_referral" ? (
          <Card className="border-clay bg-clay-soft">
            <h2 className="font-display text-2xl">{t("journey.urgentTitle")}</h2>
            <p className="mt-2">{t("journey.urgentBody")}</p>
            <ul className="mt-3 list-disc ps-5">
              {screening.red_flags.map((flag) => (
                <li key={flag}>{t("flags." + flag)}</li>
              ))}
            </ul>
          </Card>
        ) : (
          <Link to="/chair">
            <PrimaryButton>{t("screen.nextChair")}</PrimaryButton>
          </Link>
        )}
      </div>
    );
  }

  function patch(partial: Partial<FormState>) {
    setForm((current) => ({ ...current, ...partial }));
  }

  function ready(): boolean {
    if (step === 0) return form.consent;
    if (step === 1) return Boolean(form.age && form.sex && form.height_cm && form.weight_kg);
    if (step === 2) return [form.pain_week, form.pain_walk, form.pain_stairs, form.pain_rising].every((item) => item !== null);
    if (step === 3) return form.stiffness_minutes !== "" && form.stiffness_after_rest !== null && form.crepitus !== null && form.swelling !== null && form.bony_tenderness !== null;
    if (step === 4) return [form.difficulty_squat, form.difficulty_kneel, form.difficulty_walk].every((item) => item !== null) && form.giving_way !== null;
    return [form.red_fever, form.red_sudden_swelling, form.red_injury, form.red_night_pain, form.red_cannot_bear_weight].every((item) => item !== null);
  }

  async function next() {
    if (!ready()) {
      setError(t("checkForm"));
      return;
    }
    setError("");
    if (step < 5) {
      setStep(step + 1);
      return;
    }
    if (!token || !caseFile) return;
    setBusy(true);
    try {
      const response = await fetch(`/api/cases/${caseFile.id}/screening`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
        body: JSON.stringify({
          consent: true,
          age: Number(form.age),
          sex: form.sex,
          height_cm: Number(form.height_cm),
          weight_kg: Number(form.weight_kg),
          pain_week: form.pain_week,
          pain_walk: form.pain_walk,
          pain_stairs: form.pain_stairs,
          pain_rising: form.pain_rising,
          stiffness_minutes: Number(form.stiffness_minutes),
          stiffness_after_rest: form.stiffness_after_rest,
          crepitus: form.crepitus,
          swelling: form.swelling,
          bony_tenderness: form.bony_tenderness,
          difficulty_squat: form.difficulty_squat,
          difficulty_kneel: form.difficulty_kneel,
          difficulty_walk: form.difficulty_walk,
          giving_way: form.giving_way,
          red_fever: form.red_fever,
          red_sudden_swelling: form.red_sudden_swelling,
          red_injury: form.red_injury,
          red_night_pain: form.red_night_pain,
          red_cannot_bear_weight: form.red_cannot_bear_weight,
        }),
      });
      if (!response.ok) {
        throw new Error("bad");
      }
      setCaseFile((await response.json()) as CaseFile);
    } catch {
      setError(t("errorGeneric"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto grid max-w-xl gap-4">
      <p className="text-sm text-muted">
        {step + 1} / 6
      </p>
      <h1 className="font-display text-4xl text-teal-dark">{t("screen.title")}</h1>
      <Card>
        {step === 0 ? (
          <div className="grid gap-4">
            <h2 className="font-display text-2xl">{t("screen.consentTitle")}</h2>
            <Choice selected={form.consent} onClick={() => patch({ consent: !form.consent })}>
              {t("screen.consent")}
            </Choice>
          </div>
        ) : null}
        {step === 1 ? (
          <div className="grid gap-4">
            <h2 className="font-display text-2xl">{t("screen.about")}</h2>
            <Field label={t("screen.age")}>
              <input className={inputClass} inputMode="numeric" value={form.age} onChange={(event) => patch({ age: event.target.value })} />
            </Field>
            <div className="grid gap-2">
              <span className="text-sm font-semibold">{t("screen.sex")}</span>
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
                {(["female", "male", "other"] as const).map((sex) => (
                  <Choice key={sex} selected={form.sex === sex} onClick={() => patch({ sex })}>
                    {t("sex." + sex)}
                  </Choice>
                ))}
              </div>
            </div>
            <Field label={t("screen.height")}>
              <input className={inputClass} inputMode="decimal" value={form.height_cm} onChange={(event) => patch({ height_cm: event.target.value })} />
            </Field>
            <Field label={t("screen.weight")}>
              <input className={inputClass} inputMode="decimal" value={form.weight_kg} onChange={(event) => patch({ weight_kg: event.target.value })} />
            </Field>
            {bmi ? (
              <p className="text-sm text-muted">
                {t("bmi")} {bmi}
              </p>
            ) : null}
          </div>
        ) : null}
        {step === 2 ? (
          <div className="grid gap-5">
            <h2 className="font-display text-2xl">{t("screen.pain")}</h2>
            <Scale name="pain_week" value={form.pain_week} onChange={(value) => patch({ pain_week: value })} />
            <Scale name="pain_walk" value={form.pain_walk} onChange={(value) => patch({ pain_walk: value })} />
            <Scale name="pain_stairs" value={form.pain_stairs} onChange={(value) => patch({ pain_stairs: value })} />
            <Scale name="pain_rising" value={form.pain_rising} onChange={(value) => patch({ pain_rising: value })} />
          </div>
        ) : null}
        {step === 3 ? (
          <div className="grid gap-5">
            <h2 className="font-display text-2xl">{t("screen.stiffness")}</h2>
            <Field label={t("screen.questions.stiffness_minutes")}>
              <input className={inputClass} inputMode="numeric" value={form.stiffness_minutes} onChange={(event) => patch({ stiffness_minutes: event.target.value })} />
            </Field>
            <Scale name="stiffness_after_rest" value={form.stiffness_after_rest} onChange={(value) => patch({ stiffness_after_rest: value })} />
            <YesNo label={t("screen.questions.crepitus")} value={form.crepitus} onChange={(value) => patch({ crepitus: value })} />
            <div className="grid gap-2">
              <p className="font-semibold">{t("screen.questions.swelling")}</p>
              <div className="grid grid-cols-2 gap-2">
                {[0, 1, 2, 3].map((value) => (
                  <Choice key={value} selected={form.swelling === value} onClick={() => patch({ swelling: value })}>
                    {t(`swell.${value}`)}
                  </Choice>
                ))}
              </div>
            </div>
            <YesNo label={t("screen.questions.bony_tenderness")} value={form.bony_tenderness} onChange={(value) => patch({ bony_tenderness: value })} />
          </div>
        ) : null}
        {step === 4 ? (
          <div className="grid gap-5">
            <h2 className="font-display text-2xl">{t("screen.function")}</h2>
            <Scale name="difficulty_squat" value={form.difficulty_squat} onChange={(value) => patch({ difficulty_squat: value })} />
            <Scale name="difficulty_kneel" value={form.difficulty_kneel} onChange={(value) => patch({ difficulty_kneel: value })} />
            <Scale name="difficulty_walk" value={form.difficulty_walk} onChange={(value) => patch({ difficulty_walk: value })} />
            <YesNo label={t("screen.questions.giving_way")} value={form.giving_way} onChange={(value) => patch({ giving_way: value })} />
          </div>
        ) : null}
        {step === 5 ? (
          <div className="grid gap-5">
            <h2 className="font-display text-2xl">{t("screen.safety")}</h2>
            <YesNo label={t("screen.questions.red_fever")} value={form.red_fever} onChange={(value) => patch({ red_fever: value })} />
            <YesNo label={t("screen.questions.red_sudden_swelling")} value={form.red_sudden_swelling} onChange={(value) => patch({ red_sudden_swelling: value })} />
            <YesNo label={t("screen.questions.red_injury")} value={form.red_injury} onChange={(value) => patch({ red_injury: value })} />
            <YesNo label={t("screen.questions.red_night_pain")} value={form.red_night_pain} onChange={(value) => patch({ red_night_pain: value })} />
            <YesNo label={t("screen.questions.red_cannot_bear_weight")} value={form.red_cannot_bear_weight} onChange={(value) => patch({ red_cannot_bear_weight: value })} />
          </div>
        ) : null}
      </Card>
      {error ? <ErrorText>{error}</ErrorText> : null}
      <div className="flex gap-3">
        {step > 0 ? (
          <button type="button" className="rounded-full px-5 py-3 text-teal-dark" onClick={() => setStep(step - 1)}>
            {t("back")}
          </button>
        ) : null}
        <PrimaryButton disabled={busy} onClick={next}>
          {step === 5 ? t("submit") : t("continue")}
        </PrimaryButton>
      </div>
    </div>
  );
}

function Scale({ name, value, onChange }: { name: ScaleKey; value: number | null; onChange: (value: number) => void }) {
  const { t } = useTranslation();
  return (
    <div className="grid gap-2">
      <p className="font-semibold">{t(`screen.questions.${name}`)}</p>
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-5">
        {[0, 1, 2, 3, 4].map((score) => (
          <Choice key={score} selected={value === score} onClick={() => onChange(score)}>
            {t(`scale.${score}`)}
          </Choice>
        ))}
      </div>
    </div>
  );
}

function YesNo({ label, value, onChange }: { label: string; value: boolean | null; onChange: (value: boolean) => void }) {
  const { t } = useTranslation();
  return (
    <div className="grid gap-2">
      <p className="font-semibold">{label}</p>
      <div className="grid grid-cols-2 gap-2">
        <Choice selected={value === true} onClick={() => onChange(true)}>
          {t("yes")}
        </Choice>
        <Choice selected={value === false} onClick={() => onChange(false)}>
          {t("no")}
        </Choice>
      </div>
    </div>
  );
}
