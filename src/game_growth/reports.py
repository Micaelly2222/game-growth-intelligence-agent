"""Relatórios em disco. Todo relatório nasce como rascunho e só uma pessoa pode aprovar."""

import json
from datetime import datetime
from pathlib import Path

DRAFT = "draft"
APPROVED = "approved"


class ReportStore:
    def __init__(self, folder: str | Path):
        self._folder = Path(folder)

    def save(self, result: dict, now: datetime) -> Path:
        self._folder.mkdir(parents=True, exist_ok=True)
        report = {**result, "status": DRAFT, "created_at": now.isoformat(), "reviewed_by": None}
        return self._write(report)

    def approve(self, app_id: int, reviewer: str) -> dict:
        if not reviewer.strip():
            raise ValueError("a reviewer name is required")
        report = self.load(app_id)
        report |= {"status": APPROVED, "reviewed_by": reviewer.strip()}
        self._write(report)
        return report

    def load(self, app_id: int) -> dict:
        return json.loads(self._path(app_id).read_text(encoding="utf-8"))

    def all(self) -> list[dict]:
        files = sorted(self._folder.glob("*.json"), key=lambda p: int(p.stem))
        return [json.loads(p.read_text(encoding="utf-8")) for p in files]

    def _write(self, report: dict) -> Path:
        path = self._path(report["app_id"])
        text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
        path.write_text(text, encoding="utf-8")
        return path

    def _path(self, app_id: int) -> Path:
        return self._folder / f"{int(app_id)}.json"
