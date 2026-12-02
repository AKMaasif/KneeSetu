import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Card, ErrorText } from "../components/ui";
import { api, currentCase } from "../lib/api";
import { useAuth } from "../lib/auth";
import type { CaseFile } from "../lib/types";

export function Upload() {
  const { t } = useTranslation();
  const { token } = useAuth();
  const [caseFile, setCaseFile] = useState<CaseFile | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!token) return;
    currentCase(token).then(setCaseFile).catch(() => setError(t("errorGeneric")));
  }, [token, t]);

  async function send(file: File) {
    if (!token || !caseFile) return;
    setBusy(true);
    setError("");
    try {
      const body = new FormData();
      body.append("file", file);
      const saved = await api<CaseFile>(`/cases/${caseFile.id}/images`, { method: "POST", body }, token);
      setCaseFile(saved);
    } catch (err) {
      setError(err instanceof Error ? err.message : t("errorGeneric"));
    } finally {
      setBusy(false);
    }
  }

  const latest = caseFile?.images[caseFile.images.length - 1];
  const urgent = caseFile?.screening?.recommendation === "urgent_referral";

  return (
    <div className="mx-auto grid max-w-xl gap-4">
      <h1 className="font-display text-4xl text-teal-dark">{t("upload.title")}</h1>
      <Card>
        <p>{t("upload.lead")}</p>
        <label className="mt-4 block cursor-pointer rounded-2xl border border-dashed border-teal bg-teal-soft px-4 py-8 text-center font-semibold text-teal-dark">
          {busy ? t("upload.sending") : t("upload.pick")}
          <input
            className="sr-only"
            type="file"
            accept="image/jpeg,image/png,.jpg,.jpeg,.png,.dcm,.dicom,application/dicom"
            disabled={busy || !caseFile}
            onChange={(event) => {
              const file = event.target.files?.[0];
              if (file) void send(file);
              event.target.value = "";
            }}
          />
        </label>
      </Card>
      {latest ? (
        <Card>
          <p className="font-semibold">{t("grading." + latest.grading_status)}</p>
          {latest.quality_issues.length ? (
            <ul className="mt-2 list-disc ps-5 text-clay">
              {latest.quality_issues.map((issue) => (
                <li key={issue}>{t("quality." + issue)}</li>
              ))}
            </ul>
          ) : null}
          {latest.quality_ok ? <p className="mt-3">{urgent ? t("upload.skipped") : t("upload.withDoctor")}</p> : <p className="mt-3">{t("upload.retake")}</p>}
          <p className="mt-3 text-sm text-muted">{t("upload.another")}</p>
        </Card>
      ) : null}
      {error ? <ErrorText>{error}</ErrorText> : null}
    </div>
  );
}
