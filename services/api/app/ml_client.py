from __future__ import annotations

import httpx

from app.config import settings


class GradingError(Exception):
    pass


class HttpGrader:
    def grade_file(self, filename: str, content: bytes, content_type: str) -> dict:
        url = settings.ml_url.rstrip("/") + "/v1/grade"
        try:
            response = httpx.post(
                url,
                files={"file": (filename, content, content_type or "application/octet-stream")},
                timeout=60.0,
            )
        except httpx.HTTPError as exc:
            raise GradingError("The grading service is not reachable") from exc
        if response.status_code >= 500:
            raise GradingError("The grading service failed")
        if response.status_code == 400:
            return {
                "demo_mode": True,
                "model_version": None,
                "kl_grade": None,
                "confidence": None,
                "probabilities": None,
                "low_confidence": True,
                "heatmap_kind": None,
                "quality_ok": False,
                "quality_issues": ["unreadable"],
                "preview_png_base64": None,
                "heatmap_png_base64": None,
                "disclaimer": "The file could not be read as an image.",
            }
        response.raise_for_status()
        return response.json()


_grader: HttpGrader | object = HttpGrader()


def get_grader():
    return _grader


def set_grader(grader) -> None:
    global _grader
    _grader = grader
