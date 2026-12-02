from __future__ import annotations

import base64
from pathlib import Path

from fastapi import HTTPException

from app.config import settings


def data_root() -> Path:
    root = Path(settings.data_dir)
    root.mkdir(parents=True, exist_ok=True)
    return root


def case_dir(case_id: str) -> Path:
    path = data_root() / case_id
    path.mkdir(parents=True, exist_ok=True)
    return path


def write_bytes(relative: str, content: bytes) -> None:
    path = safe_path(relative)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)


def write_png_b64(relative: str, payload: str | None) -> bool:
    if not payload:
        return False
    try:
        raw = base64.b64decode(payload, validate=True)
    except Exception:
        return False
    if not raw.startswith(b"\x89PNG"):
        return False
    write_bytes(relative, raw)
    return True


def safe_path(relative: str) -> Path:
    root = data_root().resolve()
    path = (root / relative).resolve()
    if path != root and root not in path.parents:
        raise HTTPException(status_code=404, detail="File not found")
    return path
